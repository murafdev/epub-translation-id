#!/usr/bin/env python3
"""Check paragraph alignment, line counts, and inline markers.

Usage:
    python check_alignment.py WORKDIR

Reads WORKDIR/src/section-*.txt and WORKDIR/id/section-*.txt.
Writes WORKDIR/alignment.txt and exits 1 if any section fails.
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


def read_lines(path):
    with open(path, encoding='utf-8') as handle:
        return [line.rstrip('\n') for line in handle if line.strip()]


def markers_ok(line):
    depth = 0
    for match in re.finditer(r'\{(/)?([ib])\}', line):
        if match.group(1):
            depth -= 1
            if depth < 0:
                return False
        else:
            depth += 1
            if depth > 1:
                return False
    return depth == 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workdir', help='workspace containing src/ and id/')
    args = parser.parse_args()
    work = args.workdir
    require_sections(work, 'src', 'id')
    src_dir = os.path.join(work, 'src')
    id_dir = os.path.join(work, 'id')
    report = []
    failures = 0

    for src_path in sorted(glob.glob(os.path.join(src_dir, 'section-*.txt'))):
        name = os.path.basename(src_path)
        id_path = os.path.join(id_dir, name)
        if not os.path.exists(id_path):
            report.append(f'MISSING  {name}')
            failures += 1
            continue
        src = read_lines(src_path)
        trans = read_lines(id_path)
        problems = []
        if len(src) != len(trans):
            problems.append(f'lines src={len(src)} id={len(trans)}')
        raw = open(id_path, encoding='utf-8').read()
        if any(not line.strip() for line in raw.splitlines()):
            problems.append('blank line present')
        if raw and not raw.endswith('\n'):
            problems.append('no trailing newline')
        for marker in ('{i}', '{/i}', '{b}', '{/b}'):
            a = sum(line.count(marker) for line in src)
            b = sum(line.count(marker) for line in trans)
            if a != b:
                problems.append(f'{marker} {a} vs {b}')
        for number, line in enumerate(trans, 1):
            if not markers_ok(line):
                problems.append(f'line {number}: marker nesting')
                break
        src_breaks = [i for i, line in enumerate(src) if line.strip() == '***']
        id_breaks = [i for i, line in enumerate(trans) if line.strip() == '***']
        if src_breaks != id_breaks:
            problems.append(f'scene break positions src={src_breaks} id={id_breaks}')
        if problems:
            failures += 1
            report.append(f'FAIL     {name}: ' + '; '.join(problems))
        else:
            report.append(f'OK       {name}: {len(trans)} lines')

    # A translation with no source (renamed or stray file) would never be built.
    src_names = {os.path.basename(p) for p in glob.glob(os.path.join(src_dir, 'section-*.txt'))}
    for id_path in sorted(glob.glob(os.path.join(id_dir, 'section-*.txt'))):
        if os.path.basename(id_path) not in src_names:
            report.append(f'ORPHAN   {os.path.basename(id_path)}: no matching src/ file')
            failures += 1

    report.append(f'\n{failures} problem(s)')
    text = '\n'.join(report)
    open(os.path.join(work, 'alignment.txt'), 'w', encoding='utf-8').write(text + '\n')
    print(text)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
