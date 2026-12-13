#!/usr/bin/env python3
"""Apply line-level audit fixes to translated section files.

Usage:
    python apply_fixes.py WORKDIR FIXES.json [--dry-run]

FIXES.json is a list of objects:

    {"section": "0005", "line": 84, "old": "...", "new": "...", "reason": "..."}

Each replacement must occur exactly once in the specified line. The line count
is never changed. Applied fixes are logged to WORKDIR/audit/applied-fixes.md.
"""
import argparse
import datetime
import json
import os
import sys

# Before Python 3.15, Windows pipes default to the ANSI code page, so “ ” → and
# other report characters would be garbled or crash the script. Always UTF-8.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8', errors='replace')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workdir', help='workspace containing id/')
    parser.add_argument('fixes', help='JSON list of fixes')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    work = args.workdir
    fixes = json.load(open(args.fixes, encoding='utf-8'))
    log_dir = os.path.join(work, 'audit')
    os.makedirs(log_dir, exist_ok=True)
    applied = []
    errors = []

    for fix in fixes:
        section = str(fix['section'])
        line_no = int(fix['line'])
        old = fix['old']
        new = fix['new']
        path = os.path.join(work, 'id', f'section-{section}.txt')
        if not os.path.exists(path):
            errors.append(f'{section}: file missing')
            continue
        raw = open(path, encoding='utf-8', newline='').read()
        newline = '\r\n' if '\r\n' in raw else '\n'   # keep the file's style
        lines = raw.splitlines()
        if not 1 <= line_no <= len(lines):
            errors.append(f'{section}: line {line_no} out of range')
            continue
        line = lines[line_no - 1]
        count = line.count(old)
        if count != 1:
            errors.append(f'{section}:{line_no}: old text occurs {count} times')
            continue
        lines[line_no - 1] = line.replace(old, new, 1)
        if not args.dry_run:
            with open(path, 'w', encoding='utf-8', newline='') as handle:
                handle.write(newline.join(lines) + newline)
        applied.append((section, line_no, old, new, fix.get('reason', '')))

    print(f'{"DRY RUN — " if args.dry_run else ""}applied: {len(applied)}; '
          f'errors: {len(errors)}')
    for error in errors:
        print('ERROR', error)
    if applied and not args.dry_run:
        log_path = os.path.join(log_dir, 'applied-fixes.md')
        with open(log_path, 'a', encoding='utf-8') as handle:
            handle.write('\n## Applied '
                         + datetime.datetime.now().isoformat(timespec='seconds')
                         + '\n\n')
            handle.write('| Section | Baris | Sebelum | Sesudah | Alasan |\n')
            handle.write('|---|---:|---|---|---|\n')
            for section, line_no, old, new, reason in applied:
                handle.write(f'| {section} | {line_no} | {old} | {new} | '
                             f'{reason} |\n')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
