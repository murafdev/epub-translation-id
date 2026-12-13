#!/usr/bin/env python3
"""Validate a translated EPUB against its source.

Usage:
    python3 validate_epub.py SOURCE.epub OUTPUT.epub WORKDIR

Checks include ZIP/mimetype integrity, XML parsing, OPF manifest/spine,
SHA-256 identity of every image, internal links, image counts and positions,
paragraph alignment, and suspicious untranslated English paragraphs.

Checks against the SOURCE EPUB itself (not only meta.json), so an extractor or
builder bug cannot hide data loss:
- every source file still exists in the output;
- each XHTML document references the same images (<img src>, SVG <image>);
- each XHTML document keeps its <a href> links;
- every link fragment that resolved in the source (NCX, TOC, footnotes) still
  resolves in the output;
- src/section-*.txt captures all visible text of its source document;
- spine documents with text were extracted (unless skipped by design);
- translated sections have exactly meta.json's number of text blocks.
"""
import sys, os, re, json, html, hashlib, zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from epub_html import (decode_doc, SKIP_FILE_RE, body_of, visible_tokens,  # noqa: E402
                       line_tokens, missing_tokens, image_refs, element_ids,
                       link_targets, extract_blocks, title_in_body)

# Before Python 3.15, Windows pipes default to the ANSI code page, so “ ” → and
# other report characters would be garbled or crash the script. Always UTF-8.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8', errors='replace')

XHTML_EXT = ('.html', '.xhtml', '.htm')

NS = {
    'opf': 'http://www.idpf.org/2007/opf',
    'dc': 'http://purl.org/dc/elements/1.1/',
}
IMG_EXT = ('.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg')
ENG = set(
    'the and that with from this have will your you not are was were for but '
    'what would could should there their they them then than when where which '
    'while who whom whose why how all any both each few more most other some '
    'such only own same so too very can just now into over after before about '
    'under again further once here because until during above below between '
    'through without within along across behind beyond upon against among around'.split())


def section_layout(body, section, source_body):
    """(text block count, image indices) of an output section, converted to
    meta.json coordinates ([title] + lines)."""
    lines, images = extract_blocks(body)
    in_body = section.get('title_in_body')
    if in_body is None:
        # meta.json from an older extractor: decide on the untranslated
        # source document, where the heading still matches meta's title.
        src_lines, _ = extract_blocks(source_body)
        in_body = title_in_body(src_lines, section['title'])
    if in_body:
        return len(lines), [im['index'] for im in images]
    # meta.json counts a title line that is not in the body; images after the
    # first text line are shifted by one in meta.json.
    return len(lines) + 1, [im['index'] + (1 if im['index'] > 0 else 0)
                            for im in images]


def term_count(text, term):
    return len(re.findall(r'(?<!\w)' + re.escape(term) + r'(?!\w)', text))


def load_glossary(work):
    path = os.path.join(work, 'glossary.json')
    if not os.path.exists(path):
        return None
    return json.load(open(path, encoding='utf-8'))


def body_blocks(raw):
    """Return visible text blocks from the body, excluding head/scripts."""
    raw = re.sub(r'<head\b.*?</head>', ' ', raw, flags=re.S | re.I)
    raw = re.sub(r'<(script|style)\b.*?</\1>', ' ', raw, flags=re.S | re.I)
    raw = re.sub(r'</(?:p|h[1-6]|li|div|td|tr|blockquote)>', '\n', raw, flags=re.I)
    raw = re.sub(r'<br\s*/?>', ' ', raw, flags=re.I)
    text = html.unescape(re.sub(r'<[^>]+>', ' ', raw)).replace('\xa0', ' ')
    for line in text.splitlines():
        line = ' '.join(line.split())
        if line:
            yield line


def main():
    if any(a in ('-h', '--help') for a in sys.argv[1:]):
        print(__doc__)
        sys.exit(0)
    if len(sys.argv) != 4:
        print(__doc__)
        sys.exit(1)
    source, output, work = sys.argv[1], sys.argv[2], sys.argv[3]
    z = zipfile.ZipFile(output)
    o = zipfile.ZipFile(source)
    issues = []
    report = []

    # ZIP and mimetype
    bad_zip = z.testzip()
    if bad_zip:
        issues.append(f'ZIP corrupt: {bad_zip}')
    names = z.namelist()
    if not names or names[0] != 'mimetype':
        issues.append('mimetype is not first entry')
    elif z.getinfo('mimetype').compress_type != zipfile.ZIP_STORED:
        issues.append('mimetype is compressed')
    if 'mimetype' in names and z.read('mimetype') != b'application/epub+zip':
        issues.append('mimetype content wrong')

    # XML parse
    for n in names:
        if n.endswith(('.html', '.xhtml', '.opf', '.ncx', '.xml')):
            try:
                ET.fromstring(z.read(n))
            except Exception as e:
                issues.append(f'XML parse error {n}: {e}')

    # OPF metadata, manifest and spine
    opf_name = next((n for n in names if n.endswith('.opf')), None)
    if not opf_name:
        issues.append('OPF not found')
    else:
        opf = ET.fromstring(z.read(opf_name))
        lang = opf.find('.//dc:language', NS)
        if lang is None or lang.text != 'id':
            issues.append('dc:language is not id')
        base = os.path.dirname(opf_name)
        manifest = {
            item.get('id'): item.get('href')
            for item in opf.findall('.//opf:manifest/opf:item', NS)
        }
        for idref in [i.get('idref') for i in opf.findall('.//opf:spine/opf:itemref', NS)]:
            if idref not in manifest:
                issues.append(f'spine idref missing from manifest: {idref}')
        for href in manifest.values():
            target = os.path.normpath(
                os.path.join(base, unquote(href))).replace('\\', '/')
            if target not in names:
                issues.append(f'manifest item missing from archive: {href}')

    # Images: compare every image file in the archive by SHA-256.
    def imgs(zz):
        return {n: hashlib.sha256(zz.read(n)).hexdigest()
                for n in zz.namelist() if n.lower().endswith(IMG_EXT)}
    a, b = imgs(o), imgs(z)
    if set(a) != set(b):
        issues.append(f'image file set differs: missing={sorted(set(a)-set(b))}, '
                      f'extra={sorted(set(b)-set(a))}')
    for n in sorted(set(a) & set(b)):
        if a[n] != b[n]:
            issues.append(f'image changed: {n}')
    report.append(f'images: {len(b)}; identical to source: {a == b}')

    # Internal links and image references
    names_set = set(names)
    for n in names:
        if n.endswith(('.html', '.xhtml')):
            t = decode_doc(z.read(n))
            for m in re.finditer(r'(?:src|href)="([^"#]+)(?:#[^"]*)?"', t):
                target = os.path.normpath(
                    os.path.join(os.path.dirname(n), unquote(m.group(1)))).replace('\\', '/')
                if target not in names_set and not m.group(1).startswith(
                        ('http', 'mailto', 'data:', 'tel:')):
                    issues.append(f'broken link {n}: {m.group(1)}')

    # --- Source-vs-output structure (independent of meta.json) -------------
    src_names = o.namelist()
    missing_files = sorted(set(src_names) - names_set)
    if missing_files:
        issues.append(f'files missing from output: {missing_files[:12]}')

    def read(zz, n):
        return decode_doc(zz.read(n))

    src_docs = {n: read(o, n) for n in src_names if n.lower().endswith(XHTML_EXT)}
    out_docs = {n: read(z, n) for n in names if n.lower().endswith(XHTML_EXT)}
    ref_checked = 0
    for n, src_doc in src_docs.items():
        if n not in out_docs:
            continue
        a_refs = image_refs(body_of(src_doc) or src_doc, n)
        b_refs = image_refs(body_of(out_docs[n]) or out_docs[n], n)
        ref_checked += sum(a_refs.values())
        lost = a_refs - b_refs
        if lost:
            issues.append(f'{n}: image references lost vs source: '
                          f'{sorted(lost.elements())}')
        added = b_refs - a_refs
        if added:
            issues.append(f'{n}: image references added vs source: '
                          f'{sorted(added.elements())}')
        a_links = link_targets(src_doc, n, external=True)
        b_links = link_targets(out_docs[n], n, external=True)
        lost_links = a_links - b_links
        if lost_links:
            sample = [f'{t}#{f}' if f else t for (t, f) in lost_links][:6]
            issues.append(f'{n}: {sum(lost_links.values())} link(s) lost vs '
                          f'source, e.g. {sample}')
    report.append(f'image references compared with source: {ref_checked}')

    # Link fragments that resolved in the source must still resolve.
    src_ids = {n: element_ids(d) for n, d in src_docs.items()}
    out_ids = {n: element_ids(d) for n, d in out_docs.items()}
    link_sources = dict(src_docs)
    for n in src_names:
        if n.endswith('.ncx'):
            link_sources[n] = read(o, n)
    broken_frags = set()
    frag_checked = 0
    for n, doc in link_sources.items():
        for (target, frag) in link_targets(doc, n):
            if not frag or frag not in src_ids.get(target, ()):
                continue
            frag_checked += 1
            if frag not in out_ids.get(target, ()):
                broken_frags.add(f'{target}#{frag} (linked from {n})')
    if broken_frags:
        issues.append(f'link targets (id) lost vs source: {len(broken_frags)}')
        for item in sorted(broken_frags)[:12]:
            issues.append(f'  {item}')
    report.append(f'link fragments checked: {frag_checked}')

    # Image counts and positions per translated section.
    meta = json.load(open(os.path.join(work, 'meta.json'), encoding='utf-8'))
    positions_checked = 0
    extracted_files = {s['file'] for s in meta['sections']}
    for section in meta['sections']:
        n = section['file']
        if n not in names_set:
            continue
        t = decode_doc(z.read(n))
        text_count, positions = section_layout(
            body_of(t), section, body_of(src_docs.get(n, '')))
        expected_pos = [int(im['index']) for im in section.get('images', [])]
        if len(positions) != len(expected_pos):
            issues.append(f'{n}: image count {len(positions)}, '
                          f'expected {len(expected_pos)}')
        elif positions != expected_pos:
            issues.append(f'{n}: img positions {positions}, expected {expected_pos}')
        positions_checked += len(expected_pos)

        # A translated section must contain exactly one text block per line.
        if os.path.exists(os.path.join(work, 'id', f'section-{section["id"]}.txt')):
            if text_count != section['paragraphs']:
                issues.append(f'{n}: {text_count} text blocks in output, '
                              f'expected {section["paragraphs"]}')

        # Extraction coverage: src/ must hold all visible source text.
        src_txt = os.path.join(work, 'src', f'section-{section["id"]}.txt')
        if n in src_docs and os.path.exists(src_txt):
            lines = [l for l in open(src_txt, encoding='utf-8') if l.strip()]
            gaps = missing_tokens(visible_tokens(body_of(src_docs[n])),
                                  line_tokens(lines))
            for gap in gaps:
                issues.append(f'{n}: source text missing from '
                              f'src/section-{section["id"]}.txt: "{gap[:120]}"')

    # Spine documents with text that were never extracted.
    try:
        src_opf_name = next(x for x in src_names if x.endswith('.opf'))
        src_opf = ET.fromstring(o.read(src_opf_name))
        src_base = os.path.dirname(src_opf_name)
        src_manifest = {i.get('id'): i.get('href')
                        for i in src_opf.findall('.//opf:manifest/opf:item', NS)}
        for ref in src_opf.findall('.//opf:spine/opf:itemref', NS):
            href = src_manifest.get(ref.get('idref'))
            if not href:
                continue
            n = os.path.normpath(os.path.join(
                src_base, unquote(href))).replace('\\', '/')
            if (n in extracted_files or n not in src_docs
                    or SKIP_FILE_RE.match(os.path.basename(n))):
                continue
            words = visible_tokens(body_of(src_docs[n]))
            if words:
                issues.append(f'{n}: spine document has {len(words)} words of '
                              f'text but no section in meta.json')
    except StopIteration:
        pass

        # The builder must remove legacy height="100%" sizing.
        for m in re.finditer(r'<img\b[^>]*>', t, re.I):
            tag = m.group(0)
            if re.search(r'height\s*=\s*["\']?100%', tag, re.I) or \
               re.search(r'height\s*:\s*100%', tag, re.I):
                issues.append(f'{n}: image still uses height:100%')

    # Paragraph counts: src, id, and meta must agree.
    for section in meta['sections']:
        sid = section['id']
        id_path = os.path.join(work, 'id', f'section-{sid}.txt')
        src_path = os.path.join(work, 'src', f'section-{sid}.txt')
        if not os.path.exists(id_path):
            continue
        id_lines = [l for l in open(id_path, encoding='utf-8') if l.strip()]
        if len(id_lines) != section['paragraphs']:
            issues.append(f'section {sid}: id has {len(id_lines)} lines, '
                          f'expected {section["paragraphs"]}')
        if os.path.exists(src_path):
            src_lines = [l for l in open(src_path, encoding='utf-8') if l.strip()]
            if len(src_lines) != len(id_lines):
                issues.append(f'section {sid}: src {len(src_lines)} lines, '
                              f'id {len(id_lines)} lines')

    # English function words, checked per visible paragraph.
    english_hits = []
    for n in names:
        if not n.endswith(('.html', '.xhtml')):
            continue
        t = decode_doc(z.read(n))
        for block in body_blocks(t):
            ws = re.findall(r"[A-Za-z][A-Za-z'’-]+", block.lower())
            if len(ws) < 10:
                continue
            ratio = sum(1 for w in ws if w in ENG) / len(ws)
            if ratio > 0.15:
                english_hits.append((n, ratio, block[:160]))
    if english_hits:
        issues.append(f'possible untranslated English paragraphs: {len(english_hits)}')
        for n, ratio, preview in english_hits[:12]:
            issues.append(f'  {n} ({ratio:.0%}): {preview}')

    # Optional per-book glossary checks. If work/glossary.json exists, verify
    # that proper names are kept, translated terms are present, and forbidden
    # variants are absent. This is generic: no book-specific terms are built in.
    glossary = load_glossary(work)
    if glossary:
        visible = '\n'.join(
            html.unescape(re.sub(r'<[^>]+>', ' ',
                                 decode_doc(z.read(n))))
            for n in names if n.endswith(('.html', '.xhtml')))
        keep = glossary.get('keep', [])
        translate = glossary.get('translate', {})
        forbidden = glossary.get('forbidden', [])
        for term in keep:
            count = term_count(visible, term)
            if count == 0:
                issues.append(f'glossary keep term missing: {term}')
            for suffix in ('-nya', '-ku', '-mu'):
                bad = term + suffix
                if bad in visible:
                    issues.append(f'glossary keep term inflected: {bad}')
        for source, target in translate.items():
            source_count = term_count(visible, source)
            target_count = term_count(visible, target)
            # Only require the target when the source actually occurs. A
            # per-book glossary may list terms that this volume never uses.
            if source_count:
                issues.append(
                    f'glossary source term still present: {source} ({source_count})')
                if target_count == 0:
                    issues.append(f'glossary target missing: {target}')
        for term in forbidden:
            count = term_count(visible, term)
            if count:
                issues.append(f'glossary forbidden term present: {term} ({count})')
        report.append(
            f'glossary: keep={len(keep)}, translate={len(translate)}, '
            f'forbidden={len(forbidden)}')
    else:
        report.append('glossary: none (skipped)')

    # Report
    report.append(f'entries: {len(names)}')
    report.append(f'image tags: {sum(len(re.findall(rb"<img", z.read(n))) for n in names if n.endswith((".html", ".xhtml")))}')
    report.append(f'image positions checked: {positions_checked}')
    report.append(f'English-suspect paragraphs: {len(english_hits)}')
    report.append(f'issues: {len(issues)}')
    for i in issues:
        report.append(' - ' + i)

    text = '\n'.join(report)
    open(os.path.join(work, 'validation.txt'), 'w', encoding='utf-8').write(text + '\n')
    print(text)
    if issues:
        sys.exit(2)


if __name__ == '__main__':
    main()
