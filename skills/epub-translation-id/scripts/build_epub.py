#!/usr/bin/env python3
"""Build an Indonesian EPUB from a source EPUB and paragraph-aligned translations.

Usage:
    python3 build_epub.py SOURCE.epub WORKDIR OUTPUT.epub [--keep-build]

The source is unpacked into WORKDIR/build, edited there, and zipped into
OUTPUT.epub. WORKDIR/build is deleted afterwards (also when the build fails);
pass --keep-build to keep it for inspection, e.g. rendering with WeasyPrint.

WORKDIR must contain:
    meta.json              (from extract_sections.py)
    id/section-XXXX.txt    (translated title + one paragraph per line)

Optional:
    src/section-XXXX.txt   (checked against the source document before building)
    auxiliary.json         {"English phrase": "Frasa Indonesia", ...}
    metadata.json          {"title": "...", "creator": "...", "identifier": "..."}

The translation is written IN PLACE: each source document is walked with the
same rules as extract_sections.py, and only the text of each line is
replaced. Every tag, class, id, wrapper, image and SVG stays exactly where it
was. Links inside a paragraph (<a href>, <a id>) are re-wrapped around the
same text in the translation; if that text is not found, a warning is printed
and validate_epub.py will report the lost link.

The build stops without writing OUTPUT.epub when a translation has the wrong
number of lines, unbalanced {i}/{b} markers, or when the source document no
longer matches src/.
"""
import sys, os, re, json, html, shutil, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from epub_html import decode_doc, extract_blocks, plain, norm  # noqa: E402

# Before Python 3.15, Windows pipes default to the ANSI code page, so “ ” → and
# other report characters would be garbled or crash the script. Always UTF-8.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8', errors='replace')

SENT_OPEN, SENT_CLOSE, SENT_END = '', '', ''


def esc(s):
    return html.escape(s, quote=False)


def markers_ok(line):
    stack = []
    for m in re.finditer(r'\{(/)?([ib])\}', line):
        if m.group(1):
            if not stack or stack[-1] != m.group(2):
                return False
            stack.pop()
        else:
            stack.append(m.group(2))
    return not stack


def place_kept(text, kept, warn):
    """Insert sentinels around the translated text of each kept link.

    The candidate occurrence closest to the link's relative position in the
    source line is chosen; occurrences may not overlap.
    """
    chosen = []
    for n, k in enumerate(kept):
        needle = k['text']
        cands = [m.start() for m in re.finditer(re.escape(needle), text)]
        cands = [c for c in cands
                 if all(c + len(needle) <= a or c >= b for a, b, _ in chosen)]
        if not cands and k.get('whole') and not chosen:
            chosen.append((0, len(text), n))
            continue
        if not cands:
            warn(f'link text {needle!r} not found in translation; '
                 f'{k["open"]} dropped')
            continue
        size = max(len(text), 1)
        best = min(cands, key=lambda c: abs(c / size - k['pos']))
        chosen.append((best, best + len(needle), n))
    for a, b, n in sorted(chosen, reverse=True):
        text = (text[:a] + f'{SENT_OPEN}{n}{SENT_END}' + text[a:b]
                + f'{SENT_CLOSE}{n}{SENT_END}' + text[b:])
    return text


def render(line, text, warn):
    """Markup for one translated line, replacing line['start']:line['end']."""
    s = place_kept(text, line.get('kept', []), warn)
    s = esc(s)
    s = (s.replace('{i}', '<em>').replace('{/i}', '</em>')
         .replace('{b}', '<strong>').replace('{/b}', '</strong>'))
    if line.get('br_colon'):
        s = re.sub(r':\s*', ':<br/>', s, count=1)
    kept = line.get('kept', [])
    s = re.sub(SENT_OPEN + r'(\d+)' + SENT_END,
               lambda m: kept[int(m.group(1))]['open'], s)
    s = re.sub(SENT_CLOSE + r'(\d+)' + SENT_END,
               lambda m: f'</{kept[int(m.group(1))]["name"]}>', s)
    return ''.join(line.get('prefix', [])) + s + ''.join(line.get('suffix', []))


def read_lines(path):
    with open(path, encoding='utf-8') as f:
        return [l.rstrip('\n').strip() for l in f if l.strip()]


def build_section(section, work, build_dir, errors, warnings):
    sid = section['id']
    where = f'section {sid} ({section["file"]})'
    trans = read_lines(os.path.join(work, 'id', f'section-{sid}.txt'))
    if not trans:
        errors.append(f'{where}: translation is empty')
        return None
    if len(trans) != section['paragraphs']:
        errors.append(f'{where}: id has {len(trans)} lines, '
                      f'expected {section["paragraphs"]}')
        return None
    for no, line in enumerate(trans, 1):
        if not markers_ok(line):
            errors.append(f'{where}: line {no}: unbalanced {{i}}/{{b}} markers')
            return None

    path = os.path.join(build_dir, section['file'])
    if not os.path.exists(path):
        errors.append(f'{where}: source document missing')
        return None
    doc = open(path, encoding='utf-8').read()
    bm = re.search(r'<body\b[^>]*>', doc, re.I)
    be = re.search(r'</body\s*>', doc[bm.end():], re.I) if bm else None
    if not (bm and be):
        errors.append(f'{where}: no <body> in source document')
        return None
    b0, b1 = bm.end(), bm.end() + be.start()
    body = doc[b0:b1]

    lines, _images = extract_blocks(body)
    in_body = section.get('title_in_body')
    if in_body is None:   # meta.json from an older extractor
        in_body = bool(lines) and norm(plain(lines[0]['text'])) == norm(section['title'])
    body_trans = trans if in_body else trans[1:]
    if len(lines) != len(body_trans):
        errors.append(f'{where}: source document has {len(lines)} text blocks, '
                      f'translation needs {len(body_trans)}; re-run '
                      f'extract_sections.py into a new workdir and compare')
        return None

    src_path = os.path.join(work, 'src', f'section-{sid}.txt')
    if os.path.exists(src_path):
        src = read_lines(src_path)
        src_body = src if in_body else src[1:]
        for k, (line, expected) in enumerate(zip(lines, src_body)):
            same = (norm(plain(line['text'])) == norm(plain(expected))
                    if (in_body and k == 0) else line['text'] == expected)
            if not same:
                errors.append(f'{where}: line {k + 1 + (0 if in_body else 1)} '
                              f'of src/ does not match the source document')
                return None

    pieces = []
    for k, (line, text) in enumerate(zip(lines, body_trans)):
        lineno = k + 1 + (0 if in_body else 1)
        warn = lambda msg, n=lineno: warnings.append(f'{where}: line {n}: {msg}')
        pieces.append((line['start'], line['end'], render(line, text, warn)))
    for start, end, markup in reversed(pieces):
        body = body[:start] + markup + body[end:]
    doc = doc[:b0] + body + doc[b1:]

    title = plain(trans[0])
    if re.search(r'<title\b', doc, re.I):
        doc = re.sub(r'<title[^>]*>.*?</title>', lambda m: f'<title>{esc(title)}</title>',
                     doc, count=1, flags=re.S | re.I)
    else:
        doc = re.sub(r'</head\s*>', lambda m: f'<title>{esc(title)}</title></head>',
                     doc, count=1, flags=re.I)
    doc = set_html_lang(doc)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(doc)
    return title


def set_html_lang(doc):
    m = re.search(r'<html\b[^>]*>', doc, re.I)
    if not m:
        return doc
    tag = m.group(0)
    if re.search(r'xml:lang\s*=', tag, re.I):
        tag = re.sub(r'xml:lang\s*=\s*"[^"]*"', 'xml:lang="id"', tag, flags=re.I)
    else:
        tag = tag[:-1] + ' xml:lang="id">'
    tag = re.sub(r'\slang\s*=\s*"[^"]*"', ' lang="id"', tag, flags=re.I)
    return doc[:m.start()] + tag + doc[m.end():]


def label_replacer(mapping):
    """Single-pass replacement of plain-text labels inside text nodes.

    One combined regex, longest key first, so a replaced value is never
    scanned again (no "(Edisi Indonesia) (Edisi Indonesia)") and a short
    label cannot eat part of a longer title.
    """
    keys = sorted((k for k in mapping if k), key=len, reverse=True)
    if not keys:
        return lambda markup: markup
    pattern = re.compile('|'.join(re.escape(k) for k in keys))

    def apply(markup):
        parts = re.split(r'(<[^>]*>)', markup)
        for n, part in enumerate(parts):
            if part.startswith('<') or not part:
                continue
            text = html.unescape(part)
            if pattern.search(text):
                parts[n] = esc(pattern.sub(lambda m: mapping[m.group(0)], text))
        return ''.join(parts)
    return apply


def fix_img(m):
    """Remove height:100% sizing (hides images in some readers); keep all
    other attributes, so ornaments, logos and classes are untouched."""
    tag = m.group(0)
    if not (re.search(r'\sheight\s*=\s*["\']?100%', tag, re.I)
            or re.search(r'height\s*:\s*100%', tag, re.I)):
        return tag
    tag = re.sub(r'\sheight\s*=\s*(["\']?)100%\1', '', tag, flags=re.I)
    responsive = 'width: 100%; max-width: 100%; height: auto; display: block; margin: 0 auto;'

    def fix_style(sm):
        st = re.sub(r'height\s*:\s*100%\s*;?', '', sm.group(2), flags=re.I).strip()
        if st and not st.endswith(';'):
            st += ';'
        return f' style={sm.group(1)}{(st + " " + responsive).strip()}{sm.group(1)}'
    if re.search(r'\sstyle\s*=', tag, re.I):
        return re.sub(r'\sstyle\s*=\s*(["\'])(.*?)\1', fix_style, tag,
                      count=1, flags=re.I | re.S)
    return re.sub(r'\s*/?>$', lambda e: f' style="{responsive}"' + e.group(0), tag)


def all_files(build, suffixes):
    for root, dirs, files in os.walk(build):
        dirs.sort()
        for f in sorted(files):
            if f.lower().endswith(suffixes):
                yield os.path.join(root, f)


def set_metadata(doc, tag, value):
    value = esc(str(value))
    pattern = rf'<{re.escape(tag)}(\s[^>]*)?>.*?</{re.escape(tag)}\s*>'
    if re.search(pattern, doc, re.S | re.I):
        return re.sub(
            pattern,
            lambda m: f'<{tag}{m.group(1) or ""}>{value}</{tag}>',
            doc, count=1, flags=re.S | re.I)
    return doc.replace('</metadata>', f'<{tag}>{value}</{tag}>\n</metadata>', 1)


def set_doc_title(doc, title):
    """Replace the NCX docTitle text without duplicating an existing suffix."""
    pattern = r'<docTitle>\s*<text>.*?</text>\s*</docTitle>'
    if re.search(pattern, doc, re.S | re.I):
        return re.sub(
            pattern,
            lambda m: f'<docTitle><text>{esc(str(title))}</text></docTitle>',
            doc, count=1, flags=re.S | re.I)
    return doc


def normalise_encoding(build):
    """Rewrite non-UTF-8 XHTML/OPF/NCX (EPUB 2 allows UTF-16 or a declared
    encoding) as UTF-8, so every later step can read and write UTF-8 only."""
    for p in all_files(build, ('.html', '.xhtml', '.htm', '.ncx', '.opf')):
        data = open(p, 'rb').read()
        try:
            data.decode('utf-8')
            continue
        except UnicodeDecodeError:
            pass
        text = decode_doc(data).lstrip('﻿')
        text = re.sub(r'(<\?xml[^>]*?encoding\s*=\s*)(["\'])[A-Za-z0-9._-]+\2',
                      r'\1\2utf-8\2', text, count=1)
        open(p, 'w', encoding='utf-8', newline='').write(text)
        print(f'converted to UTF-8: {os.path.relpath(p, build)}')


def main():
    if any(a in ('-h', '--help') for a in sys.argv[1:]):
        print(__doc__)
        sys.exit(0)
    args = [a for a in sys.argv[1:] if a != '--keep-build']
    keep = len(args) != len(sys.argv) - 1
    if len(args) != 3:
        print(__doc__)
        sys.exit(1)
    source, work, out_epub = args
    build = os.path.join(work, 'build')
    if os.path.isdir(build):
        shutil.rmtree(build)
    os.makedirs(build)
    try:
        run(source, work, out_epub, build)
    finally:
        # The unpacked copy is only scratch space. Remove it on success and on
        # failure, unless asked to keep it for inspection (e.g. WeasyPrint).
        if keep:
            print(f'kept build folder: {build}')
        else:
            shutil.rmtree(build, ignore_errors=True)


def run(source, work, out_epub, build):
    meta = json.load(open(os.path.join(work, 'meta.json'), encoding='utf-8'))
    with zipfile.ZipFile(source) as z:
        z.extractall(build)
    normalise_encoding(build)

    translated, translated_files, errors, warnings = {}, set(), [], []
    for section in meta['sections']:
        id_path = os.path.join(work, 'id', f"section-{section['id']}.txt")
        if not os.path.exists(id_path):
            continue
        title = build_section(section, work, build, errors, warnings)
        if title:
            translated[section['title']] = title
            translated_files.add(os.path.normpath(
                os.path.join(build, section['file'])))

    for w in warnings:
        print('WARNING', w)
    if errors:
        for e in errors:
            print('ERROR', e)
        print(f'\nBuild stopped: {len(errors)} error(s). {out_epub} was NOT written.')
        sys.exit(1)

    # Labels used on auxiliary pages and in the TOC/NCX. Extend this map (or
    # auxiliary.json) for books with different front/back matter.
    common_labels = {
        'Color Inserts': 'Sisipan Berwarna',
        'Title Page': 'Halaman Judul',
        'Copyrights and Credits': 'Hak Cipta dan Kredit',
        'Table of Contents Page': 'Halaman Daftar Isi',
        'Table of Contents': 'Daftar Isi',
        'Character Design Concepts': 'Konsep Desain Karakter',
        'About the Author:': 'Tentang Penulis:',
        'About the Author': 'Tentang Penulis',
        'Newsletter': 'Buletin',
    }
    # Applied only to an exact <title>, so generic words cannot corrupt prose.
    title_labels = {
        'Cover': 'Sampul',
        'Copyright': 'Hak Cipta',
        'jln': 'Iklan',
    }
    # Promotional lines that are not part of a translatable section file.
    aux_replacements = {
        'Download all your Fav Light Novels from': 'Unduh semua novel ringan favoritmu dari',
        'Download all your favorite Light Novels from': 'Unduh semua novel ringan favoritmu dari',
    }
    aux_path = os.path.join(work, 'auxiliary.json')
    if os.path.exists(aux_path):
        aux_replacements.update(json.load(open(aux_path, encoding='utf-8')))

    replacements = {}
    replacements.update(translated)
    replacements.update(common_labels)
    replacements.update(aux_replacements)
    replace_labels = label_replacer(replacements)

    # Labels are replaced only where labels live: text nodes of documents that
    # were not translated as sections (TOC, nav, image pages, promo pages) and
    # NCX <text> elements. Translated chapters are never touched here.
    for p in all_files(build, ('.html', '.xhtml', '.htm', '.ncx')):
        t = open(p, encoding='utf-8').read()
        if p.lower().endswith('.ncx'):
            t = re.sub(r'(<text\b[^>]*>)(.*?)(</text>)',
                       lambda m: m.group(1) + replace_labels(m.group(2)) + m.group(3),
                       t, flags=re.S | re.I)
        elif os.path.normpath(p) not in translated_files:
            bm = re.search(r'<body\b[^>]*>', t, re.I)
            if bm:
                t = t[:bm.end()] + replace_labels(t[bm.end():])
            t = re.sub(r'(<title\b[^>]*>)(.*?)(</title>)',
                       lambda m: m.group(1) + replace_labels(m.group(2)) + m.group(3),
                       t, count=1, flags=re.S | re.I)
            for old, new in title_labels.items():
                t = re.sub(rf'<title[^>]*>\s*{re.escape(old)}\s*</title>',
                           f'<title>{esc(new)}</title>', t, flags=re.I)
        t = t.replace('xml:lang="en"', 'xml:lang="id"')
        open(p, 'w', encoding='utf-8').write(t)

    # Metadata language, plus optional title/creator/identifier overrides.
    opf_path = next(all_files(build, ('.opf',)), None)
    if opf_path:
        t = open(opf_path, encoding='utf-8').read()
        t = re.sub(r'<dc:language[^>]*>[^<]*</dc:language>',
                   '<dc:language>id</dc:language>', t)
        # <guide><reference title="Table of Contents"/>: some readers show this
        # label in their “go to” menu, so translate it like the NCX labels.
        guide_labels = dict(replacements)
        guide_labels.update(title_labels)

        def guide_title(m):
            old = html.unescape(m.group(2))
            new = guide_labels.get(old.strip(), old)
            return m.group(1) + html.escape(new, quote=True) + m.group(3)
        t = re.sub(r'(<reference\b[^>]*\btitle=")([^"]*)(")', guide_title, t, flags=re.I)
        meta_path = os.path.join(work, 'metadata.json')
        if os.path.exists(meta_path):
            data = json.load(open(meta_path, encoding='utf-8'))
            for key, tag in [('title', 'dc:title'), ('creator', 'dc:creator'),
                             ('identifier', 'dc:identifier')]:
                if data.get(key):
                    t = set_metadata(t, tag, data[key])
            ncx_path = next(all_files(build, ('.ncx',)), None)
            if data.get('title') and ncx_path:
                ncx = open(ncx_path, encoding='utf-8').read()
                ncx = set_doc_title(ncx, data['title'])
                open(ncx_path, 'w', encoding='utf-8').write(ncx)
        open(opf_path, 'w', encoding='utf-8').write(t)

    # Fix height:100% images and add page breaks around chapter illustrations.
    for p in all_files(build, ('.html', '.xhtml', '.htm')):
        t = open(p, encoding='utf-8').read()
        t2 = re.sub(r'<img\b[^>]*>', fix_img, t)
        t2 = re.sub(
            r'<p class="([^"]*PAGEBREAK[^"]*)"((?:(?!style=)[^>])*)>(\s*<span[^>]*>\s*<img)',
            lambda m: f'<p class="{m.group(1)}" style="page-break-before: always; page-break-after: always;"{m.group(2)}>{m.group(3)}',
            t2)
        if t2 != t:
            open(p, 'w', encoding='utf-8').write(t2)

    # Cover fallback: replace an SVG wrapper containing an image with a plain
    # responsive <img>, because EPUB2 readers often cannot render SVG covers.
    # Only touch pages that look like a cover, not inline SVG illustrations.
    for p in all_files(build, ('.html', '.xhtml', '.htm')):
        t = open(p, encoding='utf-8').read()
        base = os.path.basename(p).lower()
        if 'cover' not in base and not re.search(
                r'<title[^>]*>\s*(cover|sampul)\s*</title>', t, re.I):
            continue
        m = re.search(r'<svg\b.*?</svg>', t, re.S | re.I)
        if not m or '<image' not in m.group(0).lower():
            continue
        src = re.search(r'(?:xlink:)?href="([^"]+)"', m.group(0), re.I)
        if not src:
            continue
        fallback = (
            '<div style="text-align:center;padding:0;margin:0;">'
            f'<img alt="Sampul" src="{src.group(1)}" '
            'style="width:100%;max-width:100%;height:auto;display:block;margin:0 auto;"/>'
            '</div>')
        t = t[:m.start()] + fallback + t[m.end():]
        t = re.sub(r'<title[^>]*>.*?</title>', '<title>Sampul</title>',
                   t, count=1, flags=re.S | re.I)
        open(p, 'w', encoding='utf-8').write(t)

    # Package EPUB: mimetype first, uncompressed, with the exact required bytes.
    out_dir = os.path.dirname(os.path.abspath(out_epub))
    os.makedirs(out_dir, exist_ok=True)
    # Write to a temporary file first, so a failure while zipping never leaves
    # the previous EPUB deleted or a half-written one in its place.
    tmp_epub = out_epub + '.part'
    with zipfile.ZipFile(tmp_epub, 'w') as z:
        z.writestr('mimetype', b'application/epub+zip',
                   compress_type=zipfile.ZIP_STORED)
        for root, dirs, files in os.walk(build):
            dirs.sort()
            files.sort()
            for f in files:
                p = os.path.join(root, f)
                arc = os.path.relpath(p, build).replace('\\', '/')
                if arc == 'mimetype':
                    continue
                z.write(p, arc, compress_type=zipfile.ZIP_DEFLATED)
    os.replace(tmp_epub, out_epub)
    print(f'written {out_epub} ({os.path.getsize(out_epub)} bytes)')
    print(f'sections translated: {len(translated)}')
    if warnings:
        print(f'warnings: {len(warnings)} (see above)')


if __name__ == '__main__':
    main()
