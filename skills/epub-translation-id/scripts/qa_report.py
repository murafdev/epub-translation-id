#!/usr/bin/env python3
"""Report likely paragraph-alignment and language problems.

Usage:
    python qa_report.py WORKDIR [--strict]

Reads WORKDIR/src/section-*.txt and WORKDIR/id/section-*.txt, then writes
WORKDIR/qa-report.txt. The report is heuristic: review every flag against the
source. With --strict, exit 1 when flags exist.

Structural problems (missing file, line count, blank lines, missing trailing
newline, marker count mismatch, unbalanced {i}/{b} on a line) are counted both
in "structural problems" and in the total. Line numbers are 1-based positions
in the files, blank lines included.

Checks include line counts, numbers, question/exclamation marks, unusual
length ratios, English function-word density, straight quotes, and leftover
English titles.
"""
import argparse
import glob
import os
import re
import sys
from qa_common import require_sections  # noqa: E402

# Before Python 3.15, Windows pipes default to the ANSI code page, so “ ” → and
# other report characters would be garbled or crash the script. Always UTF-8.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8', errors='replace')

ENG = set(
    'the and that with from this have will your you not are was were for but '
    'what would could should there their they them then than when where which '
    'while who whom whose why how all any both each few more most other some '
    'such only own same so too very can just now into over after before about '
    'under again further once here because until during above below between '
    'through without within along across behind beyond upon against among around'.split())
ENGLISH_TITLES = ('Master ', 'Lady ', 'Miss ', 'Sir ', 'Lord ',
                  'Your Majesty', 'Your Highness', 'Chapter ', 'Interlude ',
                  'Newsletter')


def read_raw(path):
    with open(path, encoding='utf-8', newline='') as handle:
        return handle.read()


def markers_balanced(line):
    """Same rule as build_epub.markers_ok: {i}/{b} properly nested per line."""
    stack = []
    for m in re.finditer(r'\{(/)?([ib])\}', line):
        if m.group(1):
            if not stack or stack[-1] != m.group(2):
                return False
            stack.pop()
        else:
            stack.append(m.group(2))
    return not stack


def numbers(text):
    return sorted(re.findall(r'\d+(?:[.,]\d+)*', text))


def words(text):
    return re.findall(r"[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ'’-]+", text.lower())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workdir', help='workspace containing src/ and id/')
    parser.add_argument('--strict', action='store_true',
                        help='exit 1 when any flag is found')
    args = parser.parse_args()
    work = args.workdir
    require_sections(work, 'src', 'id')
    src_dir = os.path.join(work, 'src')
    id_dir = os.path.join(work, 'id')
    report = []
    issues = 0       # every flag, structural ones included
    structural = 0   # flags that break alignment/building, not heuristics

    for src_path in sorted(glob.glob(os.path.join(src_dir, 'section-*.txt'))):
        name = os.path.basename(src_path)
        id_path = os.path.join(id_dir, name)
        if not os.path.exists(id_path):
            report.append(f'{name}: MISSING')
            issues += 1
            structural += 1
            continue
        # Keep blank lines in place so reported line numbers match the files.
        src = read_raw(src_path).splitlines()
        raw = read_raw(id_path)
        trans = raw.splitlines()
        local = []

        def hard(message):
            nonlocal issues, structural
            local.append(message)
            issues += 1
            structural += 1

        if len(src) != len(trans):
            hard(f'line count {len(src)} vs {len(trans)}')
        blanks = [i + 1 for i, line in enumerate(trans) if not line.strip()]
        if blanks:
            hard(f'blank line(s): {blanks[:10]}')
        if raw and not raw.endswith('\n'):
            hard('no trailing newline')
        for marker in ('{i}', '{/i}', '{b}', '{/b}', '***'):
            a = sum(line.count(marker) for line in src)
            b = sum(line.count(marker) for line in trans)
            if a != b:
                hard(f'{marker} {a} vs {b}')
        for i, line in enumerate(trans):
            if not markers_balanced(line):
                hard(f'line {i+1}: unbalanced {{i}}/{{b}} markers')
        for marker in ENGLISH_TITLES:
            if marker in '\n'.join(trans):
                local.append(f'leftover English title: {marker!r}')
                issues += 1
        if any('"' in line for line in trans):
            local.append('straight double quote present (use “...”)')
            issues += 1

        limit = min(len(src), len(trans))
        for i in range(limit):
            s, t = src[i], trans[i]
            if not s.strip() or not t.strip():
                continue
            if numbers(s) != numbers(t):
                local.append(f'line {i+1}: numbers {numbers(s)} vs {numbers(t)}')
                issues += 1
            # chapter/section lead-in in capitals (“A FEW DAYS LATER I went…”):
            # the translation should open in capitals too
            if re.match(r'(?:[AI]\s+)?(?:[A-Z’\']*[A-Z]{2,}[A-Z’\']*\s+){2}', s) and not re.match(r'\W*[A-Z]{2,}\w*\s', t):
                local.append(f'line {i+1}: lead-in capitals in source, not in translation')
                issues += 1
            # opening quotes: “ for speech and terms, ‘ only for a quote inside a
            # quote (EYD). A different count usually means “…” became ‘…’ or
            # a quote was dropped. (’ is also the apostrophe, so only ‘ is counted.)
            for punct in ('?', '!', '“', '‘'):
                a, b = s.count(punct), t.count(punct)
                if a != b:
                    local.append(f'line {i+1}: {punct} {a} vs {b}')
                    issues += 1
            sw, tw = len(words(s)), len(words(t))
            if sw >= 8 and tw:
                ratio = tw / sw
                if ratio < 0.55 or ratio > 2.1:
                    local.append(
                        f'line {i+1}: length ratio {ratio:.2f} ({sw}->{tw})')
                    issues += 1
            if sw >= 10:
                ratio = sum(1 for w in words(t) if w in ENG) / max(1, tw)
                if ratio > 0.16:
                    local.append(
                        f'line {i+1}: English density {ratio:.0%}: {t[:100]}')
                    issues += 1
        if local:
            report.append(f'{name}:')
            report.extend('  - ' + item for item in local[:40])
            if len(local) > 40:
                report.append(f'  ... {len(local)-40} more')

    report.append(f'\nstructural problems: {structural}'
                  + ('  <-- fix these first; check_alignment.py will fail'
                     if structural else ''))
    report.append(f'TOTAL flagged items: {issues}')
    text = '\n'.join(report)
    open(os.path.join(work, 'qa-report.txt'), 'w', encoding='utf-8').write(text + '\n')
    print(text)
    return 1 if (args.strict and issues) else 0


if __name__ == '__main__':
    sys.exit(main())
