#!/usr/bin/env python3
"""Extract paragraph-aligned source text and inline image positions from an EPUB.

Usage:
    python3 extract_sections.py BOOK.epub WORKDIR

Outputs:
    WORKDIR/src/section-XXXX.txt
    WORKDIR/meta.json
    WORKDIR/image_manifest.json

Each src file contains the section title on line 1, followed by one paragraph
per line. Every block element with text becomes a line (p, h1-h6, div, li,
td, blockquote, ...). Italic text is marked {i}...{/i}; bold text is marked
{b}...{/b}; scene breaks remain ***. Every <img> and <svg> in the body is
recorded in meta.json with the paragraph index used by build_epub.py, wherever
it sits (inside <p>, <div>, <figure>, or directly in <body>).

Self-check: the visible text of each section is compared with what was
extracted. If any text would be lost, the script prints LOSS lines and exits 3.
"""
import sys, os, re, json, html, hashlib, zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from epub_html import (decode_doc, SKIP_FILE_RE, HEADINGS, body_of, extract_blocks,  # noqa: E402
                       visible_tokens, line_tokens, missing_tokens, plain, norm)

# Before Python 3.15, Windows pipes default to the ANSI code page, so “ ” → and
# other report characters would be garbled or crash the script. Always UTF-8.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8', errors='replace')

NS = {
    'opf': 'http://www.idpf.org/2007/opf',
    'dc': 'http://purl.org/dc/elements/1.1/',
}
IMG_EXT = ('.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg')


def section_id(name, fallback):
    base = os.path.basename(name)
    m = re.search(r'(\d{3,4})', base)
    return m.group(1).zfill(4) if m else f'x{fallback:04d}'


def unique_id(sid, used):
    if sid not in used:
        return sid
    if sid.startswith('x'):
        n = int(sid[1:])
        while f'x{n:04d}' in used:
            n += 1
        return f'x{n:04d}'
    n = int(sid)
    while f'{n:04d}' in used:
        n += 1
    return f'{n:04d}'


def main():
    if any(a in ('-h', '--help') for a in sys.argv[1:]):
        print(__doc__)
        sys.exit(0)
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    epub, work = sys.argv[1], sys.argv[2]
    os.makedirs(os.path.join(work, 'src'), exist_ok=True)

    z = zipfile.ZipFile(epub)
    opf_name = next((n for n in z.namelist() if n.endswith('.opf')), None)
    if not opf_name:
        raise SystemExit('OPF not found')

    opf = ET.fromstring(z.read(opf_name))
    base = os.path.dirname(opf_name)
    manifest = {
        item.get('id'): item.get('href')
        for item in opf.findall('.//opf:manifest/opf:item', NS)
    }
    spine = [i.get('idref') for i in opf.findall('.//opf:spine/opf:itemref', NS)]

    # Pass 1: parse every candidate document.
    docs = []
    for idx, idref in enumerate(spine, 1):
        href = manifest.get(idref)
        if not href:
            continue
        name = os.path.normpath(os.path.join(base, unquote(href))).replace('\\', '/')
        if not name.lower().endswith(('.html', '.xhtml', '.htm')):
            continue
        if SKIP_FILE_RE.match(os.path.basename(name)):
            continue
        raw = decode_doc(z.read(name))
        body = body_of(raw)
        if not body:
            continue
        title_m = re.search(r'<title[^>]*>(.*?)</title>', raw, re.S | re.I)
        title = ''
        if title_m:
            title = re.sub(r'<[^>]+>', '', title_m.group(1))
            title = html.unescape(title).replace('\xa0', ' ')
            title = re.sub(r'\s+', ' ', title).strip()
        lines, images = extract_blocks(body)
        docs.append((idx, name, title, body, lines, images))

    # Many EPUBs reuse the book title (or "Unknown") as <title> in every file.
    # Such a title cannot name a chapter, so the first heading is used instead.
    title_counts = Counter(norm(d[2]) for d in docs if d[2])

    sections = []
    losses = []
    used = set()
    for idx, name, title, body, lines, images in docs:
        if not lines:
            continue
        first = lines[0]
        first_plain = plain(first['text'])
        shared_title = not title or title_counts[norm(title)] > 1
        title_removed = False
        if shared_title and first['tag'] in HEADINGS:
            title = first_plain
            lines = lines[1:]
            title_removed = True
        elif title and norm(first_plain) == norm(title):
            # The body repeats <title> as a heading. Image indices are already
            # in title-inclusive coordinates in this case.
            lines = lines[1:]
            title_removed = True
        if not title:
            title = os.path.basename(name)
        if not lines:
            continue

        if not title_removed:
            # build_epub.py generates a title heading. A leading image
            # (index 0) stays before that heading; later images shift by one to
            # keep their text-relative position in the generated section.
            for im in images:
                if im['index'] > 0:
                    im['index'] += 1

        content = [title] + [l['text'] for l in lines]

        # Self-check against an independent view of the visible text.
        gaps = missing_tokens(visible_tokens(body), line_tokens(content))

        sid = unique_id(section_id(name, idx), used)
        used.add(sid)
        outname = f'section-{sid}.txt'
        with open(os.path.join(work, 'src', outname), 'w', encoding='utf-8') as f:
            f.write('\n'.join(content) + '\n')
        sections.append({
            'id': sid,
            'file': name,
            'title': title,
            'paragraphs': len(content),
            # True: line 1 of src/id is the heading in the body. False: the
            # title exists only in <title>/TOC and has no body paragraph.
            'title_in_body': title_removed,
            'images': images,
        })
        print(f'{outname}: {len(content)} paragraf, {len(images)} gambar')
        for gap in gaps:
            losses.append(f'LOSS {outname} ({name}): "{gap[:120]}"')

    image_manifest = {}
    for n in z.namelist():
        if n.lower().endswith(IMG_EXT):
            data = z.read(n)
            image_manifest[n] = {
                'sha256': hashlib.sha256(data).hexdigest(),
                'bytes': len(data),
            }
    with open(os.path.join(work, 'meta.json'), 'w', encoding='utf-8') as f:
        json.dump({'sections': sections, 'opf': opf_name}, f,
                  ensure_ascii=False, indent=1)
    with open(os.path.join(work, 'image_manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(image_manifest, f, ensure_ascii=False, indent=1)
    print(f'images: {len(image_manifest)}')
    if losses:
        print(f'\nWARNING: {len(losses)} text fragment(s) not captured:')
        for line in losses:
            print(line)
        sys.exit(3)


if __name__ == '__main__':
    main()
