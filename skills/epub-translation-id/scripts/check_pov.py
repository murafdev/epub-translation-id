#!/usr/bin/env python3
"""Check narrative point of view (POV) between source and translation.

Usage:
    python check_pov.py WORKDIR [--strict] [--section XXXX]

Reads WORKDIR/src/section-*.txt (English) and WORKDIR/id/section-*.txt
(Indonesian), looks only at NARRATION (dialogue in “...” and thoughts in
{i}...{/i} are removed), and reports:

1. Per section: the share of narration lines in first person, in the source
   and in the translation, and a POV class (orang pertama / orang ketiga /
   campuran). Use this table to VERIFY a style guide's POV claims: the source
   decides, not the guide.
2. Per line:
   - POV-HILANG: the source narration is first person (I/me/we/us...), but
     the translated narration has no first-person word (aku/saya/kami/kita,
     -ku). Typical cause: a POV switch inside a chapter "corrected" to third
     person ("Around us" -> "Di sekitar mereka", "I surmised" -> "dugaan
     Arlen").
   - POV-TAMBAH: the source narration has no first person, but the
     translation does.

   A POV-HILANG flag is STRONG (KUAT) when the translation put a character
   name or "mereka" where the source had the first-person narrator; that is
   almost always a real error.

This is a heuristic. Indonesian often drops the subject ("I bet" can become
"pasti"), so review the other flags against the source. Writes
WORKDIR/pov-report.txt. With --strict, exits 1 when STRONG flags exist.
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

# "I" must stay case-sensitive (lower-case "i" is not a pronoun); the other
# pronouns are matched in any case, including "WE WERE" in drop-cap openings.
EN_I = re.compile(r"\bI\b|\bI[’'](?:d|m|ll|ve)\b")
EN_OTHER = re.compile(r"\b(?:me|my|mine|myself|we|us|our|ours|ourselves)\b", re.I)
EN_GROUP = re.compile(r"\b(?:we|us|our|ours|ourselves)\b", re.I)
ID_FIRST = re.compile(r"\b(?:aku|saya|kami|kita|daku|gue|gw)\b", re.I)
ID_THEY = re.compile(r"\bmereka\b", re.I)
# Whole words ending in "ku" that are not the clitic -ku. Exact words only:
# a suffix match would also hide real clitics ("kepadaku" ends in "daku",
# "menyapaku" in "paku", "kepalaku" in "laku").
KU_WORDS_NOT = set('''
    buku laku berlaku perilaku berperilaku selaku pelaku melaku diperlakukan
    kuku saku suku paku beku membeku kaku baku pikuk hiruk-pikuk daku tengku
'''.split())
# Root words starting with "ku" that are not the clitic ku-. A word matches a
# root only as the root itself or root + suffix ("kurangnya"), never as a mere
# prefix: "kurasa" is ku+rasa, not "kuras"; "kulihat" is ku+lihat, not "kuli".
ROOT_SUFFIXES = ('', 'nya', 'lah', 'kah', 'pun', 'an', 'i', 'kan', 'mu', 'ku',
                 'annya', 'inya', 'kannya')
KU_ROOTS_NOT = (
    'kuat', 'kuda', 'kurang', 'kuning', 'kunci', 'kulit', 'kuasa', 'kubur',
    'kuno', 'kumpul', 'kutuk', 'kursi', 'kue', 'kuliah', 'kupu', 'kuil', 'kuali',
    'kurus', 'kuping', 'kuku', 'kumis', 'kuota', 'kutub', 'kuantitas',
    'kualitas', 'kubu', 'kucing', 'kudeta', 'kumuh', 'kuncup', 'kurir',
    'kursus', 'kurva', 'kuyup', 'kubis', 'kukus', 'kuman', 'kumbang', 'kuntum',
    'kungfu', 'kubah', 'kuas', 'kuah', 'kuak', 'kucur', 'kuli', 'kulkas',
    'kuncir', 'kunjung', 'kupas', 'kuras', 'kurung', 'kusut', 'kutu', 'kutip',
    'kurban', 'kurikulum', 'kuartal', 'kubik', 'kuitansi', 'kumal', 'kuasai')
MIN_WORDS = 4


def narration(line):
    """Remove dialogue and italic thoughts; keep narration only."""
    line = re.sub(r'\{i\}.*?\{/i\}', ' ', line)
    line = re.sub(r'“[^”]*”', ' ', line)
    # Multi-paragraph speech: an opening quote without a closing one.
    if '“' in line:
        line = line[:line.index('“')]
    line = re.sub(r'"[^"]*"', ' ', line)
    return re.sub(r'\{/?[ib]\}', '', line)


def en_first(text):
    return bool(EN_I.search(text) or EN_OTHER.search(text))


def id_first(text):
    if ID_FIRST.search(text):
        return True
    for word in re.findall(r"[^\W\d_]+", text.lower()):
        if (len(word) >= 5 and word.endswith('ku')
                and word not in KU_WORDS_NOT):
            return True          # -ku: negeriku, untukku
        if (len(word) >= 5 and word.startswith('ku')
                and not root_form(word, KU_ROOTS_NOT)):
            return True          # ku-: kurasa, kudengar, kulihat
    return False


def root_form(word, roots):
    return any(word.startswith(r) and word[len(r):] in ROOT_SUFFIXES
               for r in roots)


def caps(text):
    return re.findall(r"\b[A-Z][a-z]+(?:-[A-Z]?[a-z]+)?\b", text)


def strong_reason(na, nb, names):
    """Why a POV-HILANG flag is strong: the translation put a name or
    "mereka" where the source had a first-person narrator."""
    for name in names:
        # A name already in the source sentence (also as part of a word:
        # "Roman" -> "Roma") is a translation, not a replaced narrator.
        if name.lower() in na.lower():
            continue
        if caps(nb).count(name) > 0:
            return f'nama “{name}” menggantikan narator'
    # More "mereka" than source they/them/their: one of them replaced we/us.
    they_en = len(re.findall(r'\b(?:they|them|their|theirs|themselves)\b', na, re.I))
    if EN_GROUP.search(na) and len(ID_THEY.findall(nb)) > they_en:
        return '“mereka” menggantikan “we/us/our”'
    return ''


def words(text):
    return re.findall(r"[^\W\d_]+", text)


def classify(share, lines):
    if lines < 5:
        return '-'
    if share >= 0.25:
        return 'orang pertama' if share >= 0.5 else 'campuran'
    return 'orang ketiga' if share < 0.08 else 'campuran'


def read_lines(path):
    with open(path, encoding='utf-8') as handle:
        return [line.rstrip('\n') for line in handle if line.strip()]


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('workdir', help='workspace containing src/ and id/')
    parser.add_argument('--strict', action='store_true',
                        help='exit 1 when line flags exist')
    parser.add_argument('--section', help='only this section id, e.g. 0015')
    args = parser.parse_args()
    work = args.workdir
    require_sections(work, 'src', 'id')

    table = [f'{"section":18s} {"narasi":>6s} {"EN 1st":>7s} {"ID 1st":>7s}  '
             f'{"POV sumber":14s} {"POV terjemahan":14s} judul']
    flags, strong = [], []
    pattern = f'section-{args.section}.txt' if args.section else 'section-*.txt'
    for src_path in sorted(glob.glob(os.path.join(work, 'src', pattern))):
        name = os.path.basename(src_path)
        id_path = os.path.join(work, 'id', name)
        if not os.path.exists(id_path):
            continue
        src, trans = read_lines(src_path), read_lines(id_path)
        # Character names: capitalised words that occur in the source.
        names = {w for w in caps(' '.join(src)) if len(w) > 2} - {
            'The', 'And', 'But', 'She', 'Her', 'His', 'They', 'Then', 'That',
            'This', 'What', 'When', 'There', 'Lady', 'Lord', 'Sir', 'Miss',
            'Master', 'King', 'Queen', 'God', 'Demon'}
        n_lines = en_count = id_count = 0
        for no, (a, b) in enumerate(zip(src[1:], trans[1:]), 2):
            na, nb = narration(a), narration(b)
            if len(words(na)) < MIN_WORDS:
                continue
            n_lines += 1
            ea, ib = en_first(na), id_first(nb)
            en_count += ea
            id_count += ib
            where = f'{name}:{no}\n    EN: {a[:220]}\n    ID: {b[:220]}'
            if ea and not ib:
                reason = strong_reason(na, nb, names)
                if reason:
                    strong.append(f'POV-HILANG [KUAT: {reason}]  {where}')
                else:
                    flags.append(f'POV-HILANG  {where}')
            elif ib and not ea:
                flags.append(f'POV-TAMBAH  {where}')
        es = en_count / n_lines if n_lines else 0
        ids = id_count / n_lines if n_lines else 0
        title = trans[0][:40] if trans else ''
        mark = '  <-- beda' if classify(es, n_lines) != classify(ids, n_lines) else ''
        table.append(f'{name:18s} {n_lines:6d} {es:7.0%} {ids:7.0%}  '
                     f'{classify(es, n_lines):14s} {classify(ids, n_lines):14s} '
                     f'{title}{mark}')

    report = ['POV per section (hanya narasi; dialog dan {i}pikiran{/i} diabaikan)', '']
    report += table
    report += ['', f'Temuan KUAT: {len(strong)} (narator diganti nama/“mereka”; '
               'hampir pasti salah POV)', '']
    report += strong
    report += ['', f'Temuan lain: {len(flags)} (heuristik; subjek “aku” sering '
               'sah dilesapkan — tinjau terhadap sumber)', '']
    report += flags
    text = '\n'.join(report)
    with open(os.path.join(work, 'pov-report.txt'), 'w', encoding='utf-8') as handle:
        handle.write(text + '\n')
    print(text)
    return 1 if (args.strict and strong) else 0


if __name__ == '__main__':
    sys.exit(main())
