#!/usr/bin/env python3
"""Check a translation against a per-book glossary.

Usage:
    python check_terms.py WORKDIR [--glossary PATH] [--strict]

The glossary JSON is optional. Schema:

    {
      "keep": ["ProperName", "AnotherName"],
      "translate": {"Source Title": "Terjemahan Judul"},
      "forbidden": ["Old Translation", "Bentuk Salah"]
    }

- keep: must appear in the translation and must not be inflected with
  -nya/-ku/-mu.
- translate: the source term should be gone and the target should appear.
- forbidden: must not appear.

Reads WORKDIR/id/section-*.txt, writes WORKDIR/term-consistency.txt.
With --strict, exits 1 when warnings exist.
"""
import argparse
import glob
import json
import os
import re
import sys
from qa_common import require_sections  # noqa: E402

# Before Python 3.15, Windows pipes default to the ANSI code page, so “ ” → and
# other report characters would be garbled or crash the script. Always UTF-8.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8', errors='replace')


def term_count(text, term):
    return len(re.findall(r'(?<!\w)' + re.escape(term) + r'(?!\w)', text))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workdir', help='workspace containing id/')
    parser.add_argument('--glossary', default=None,
                        help='default: WORKDIR/glossary.json')
    parser.add_argument('--strict', action='store_true',
                        help='exit 1 when warnings exist')
    args = parser.parse_args()
    work = args.workdir
    require_sections(work, 'id')
    glossary_path = args.glossary or os.path.join(work, 'glossary.json')
    if not os.path.exists(glossary_path):
        text = f'glossary not found: {glossary_path}'
        print(text)
        open(os.path.join(work, 'term-consistency.txt'), 'w',
             encoding='utf-8').write(text + '\n')
        # --strict is a gate: a missing glossary must not look like a pass.
        return 2 if args.strict else 0

    glossary = json.load(open(glossary_path, encoding='utf-8'))
    keep = glossary.get('keep', [])
    translate = glossary.get('translate', {})
    forbidden = glossary.get('forbidden', [])
    texts = {}
    for path in sorted(glob.glob(os.path.join(work, 'id', 'section-*.txt'))):
        texts[os.path.basename(path)] = open(path, encoding='utf-8').read()
    all_text = '\n'.join(texts.values())

    lines = []
    warnings = 0
    for term in keep:
        count = term_count(all_text, term)
        if count == 0:
            lines.append(f'keep term missing: {term}')
            warnings += 1
        for suffix in ('-nya', '-ku', '-mu'):
            bad = term + suffix
            if bad in all_text:
                lines.append(f'keep term inflected: {bad}')
                warnings += 1
    for source, target in translate.items():
        source_count = term_count(all_text, source)
        target_count = term_count(all_text, target)
        # A per-book glossary may list terms that this volume never uses.
        # Only require the target when the source actually occurs.
        if source_count:
            lines.append(f'source term still present: {source} ({source_count})')
            warnings += 1
            if target_count == 0:
                lines.append(f'target missing: {target}')
                warnings += 1
    for term in forbidden:
        count = term_count(all_text, term)
        if count:
            lines.append(f'forbidden term present: {term} ({count})')
            warnings += 1

    lines.append(f'\nTOTAL warnings: {warnings}')
    text = '\n'.join(lines)
    open(os.path.join(work, 'term-consistency.txt'), 'w',
         encoding='utf-8').write(text + '\n')
    print(text)
    return 1 if (args.strict and warnings) else 0


if __name__ == '__main__':
    sys.exit(main())
