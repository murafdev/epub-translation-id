"""Shared guard for the QA scripts.

A QA script pointed at the wrong folder used to report “0 problems” and exit 0,
which looks exactly like a pass. Every script now calls require_sections()
first: a missing WORKDIR, or one without section files, is an error (exit 2).
"""
import glob
import os
import sys


def require_sections(work, *subdirs):
    """Exit 2 unless every WORKDIR/<subdir> holds at least one section-*.txt."""
    if not os.path.isdir(work):
        sys.stderr.write(f'error: WORKDIR not found: {work}\n')
        sys.exit(2)
    for sub in subdirs or ('src', 'id'):
        if not glob.glob(os.path.join(work, sub, 'section-*.txt')):
            sys.stderr.write(
                f'error: no section-*.txt in {os.path.join(work, sub)}; '
                'is WORKDIR the folder that holds src/ and id/?\n')
            sys.exit(2)
