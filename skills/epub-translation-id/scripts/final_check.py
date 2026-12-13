#!/usr/bin/env python3
"""Final evidence check for a translated EPUB.

Usage:
    python final_check.py SOURCE.epub OUTPUT.epub [--workdir WORKDIR]
                          [--chapters CHAPTERS_DIR]

Checks ZIP/mimetype, OPF metadata, NCX docTitle, image hashes, image tags,
chapter TXT count, and optional glossary counts. Writes
WORKDIR/final-check.txt when --workdir is given.
"""
import argparse
import glob
import hashlib
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from epub_html import decode_doc  # noqa: E402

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


def image_hashes(path):
    z = zipfile.ZipFile(path)
    hashes = {n: hashlib.sha256(z.read(n)).hexdigest()
              for n in z.namelist() if n.lower().endswith(IMG_EXT)}
    z.close()
    return hashes


def term_count(text, term):
    return len(re.findall(r'(?<!\w)' + re.escape(term) + r'(?!\w)', text))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('output')
    parser.add_argument('--workdir', default=None)
    parser.add_argument('--chapters', default=None)
    args = parser.parse_args()
    failures = []
    lines = []

    def check(label, ok, detail=''):
        lines.append(f'{"PASS" if ok else "FAIL"}  {label}' + (f': {detail}' if detail else ''))
        if not ok:
            failures.append(label)

    try:
        with zipfile.ZipFile(args.output) as z:
            names = z.namelist()
            bad = z.testzip()
            check('zip integrity', bad is None, str(bad))
            first = z.infolist()[0] if z.infolist() else None
            check('mimetype first', first is not None and first.filename == 'mimetype')
            check('mimetype stored', first is not None and first.compress_type == zipfile.ZIP_STORED)
            check('mimetype content',
                  'mimetype' in names and
                  z.read('mimetype') == b'application/epub+zip')
            lines.append(f'entries: {len(names)}')

            opf_name = next((n for n in names if n.endswith('.opf')), None)
            if opf_name:
                opf = ET.fromstring(z.read(opf_name))
                title = opf.find('.//dc:title', NS)
                lang = opf.find('.//dc:language', NS)
                ident = opf.find('.//dc:identifier', NS)
                lines.append(f'dc:title: {title.text if title is not None else "-"}')
                lines.append(f'dc:language: {lang.text if lang is not None else "-"}')
                lines.append(f'dc:identifier: {ident.text if ident is not None else "-"}')
                check('dc:language id', lang is not None and lang.text == 'id')
            else:
                check('OPF present', False)

            ncx_name = next((n for n in names if n.endswith('.ncx')), None)
            if ncx_name:
                ncx = decode_doc(z.read(ncx_name))
                match = re.search(r'<docTitle>\s*<text>(.*?)</text>', ncx, re.S)
                doc_title = match.group(1) if match else '-'
                lines.append(f'ncx docTitle: {doc_title}')
                if opf_name:
                    opf_title = opf.find('.//dc:title', NS)
                    if opf_title is not None:
                        check('NCX docTitle matches OPF',
                              doc_title == opf_title.text)
            else:
                lines.append('ncx docTitle: -')

            text = '\n'.join(decode_doc(z.read(n))
                             for n in names if n.endswith(('.html', '.xhtml')))
            img_tags = sum(len(re.findall(rb'<img\b', z.read(n)))
                           for n in names if n.endswith(('.html', '.xhtml')))
            lines.append(f'img tags: {img_tags}')
    except Exception as exc:
        check('output readable', False, str(exc))
        text = ''

    try:
        source_imgs = image_hashes(args.source)
        output_imgs = image_hashes(args.output)
        check('image hashes identical', source_imgs == output_imgs,
              f'{len(output_imgs)} images')
        lines.append(f'images: {len(output_imgs)}; identical: {source_imgs == output_imgs}')
    except Exception as exc:
        check('image hash check', False, str(exc))

    if args.chapters:
        txt = [p for p in glob.glob(os.path.join(args.chapters, '*.txt'))
               if os.path.basename(p) != 'daftar-isi.txt']
        lines.append(f'chapter txt files: {len(txt)}')
        check('chapter TXT present', bool(txt), str(len(txt)))

    if args.workdir:
        glossary_path = os.path.join(args.workdir, 'glossary.json')
        if os.path.exists(glossary_path):
            import json
            glossary = json.load(open(glossary_path, encoding='utf-8'))
            for term in glossary.get('keep', []):
                count = term_count(text, term)
                lines.append(f'glossary keep {term}: {count}')
                check(f'glossary keep present: {term}', count > 0)
            for source, target in glossary.get('translate', {}).items():
                src = term_count(text, source)
                tgt = term_count(text, target)
                lines.append(f'glossary translate {source} -> {target}: {src}/{tgt}')
                if src:
                    check(f'glossary source absent: {source}', False)
                    check(f'glossary target present: {target}', tgt > 0)
                elif tgt:
                    lines.append(
                        f'PASS  glossary source absent: {source} '
                        f'(target present: {tgt})')
                else:
                    lines.append(f'PASS  glossary source absent: {source} (unused)')
            for term in glossary.get('forbidden', []):
                count = term_count(text, term)
                lines.append(f'glossary forbidden {term}: {count}')
                check(f'glossary forbidden absent: {term}', count == 0)
        text_out = '\n'.join(lines)
        open(os.path.join(args.workdir, 'final-check.txt'), 'w',
             encoding='utf-8').write(text_out + '\n')

    print('\n'.join(lines))
    if failures:
        print(f'\nFAILURES: {len(failures)}')
        return 1
    print('\nALL CHECKS PASSED')
    return 0


if __name__ == '__main__':
    sys.exit(main())
