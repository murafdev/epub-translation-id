#!/usr/bin/env python3
"""Flag a bare “dia/ia” where the source switches between he and she.

Usage:
    python check_pronouns.py WORKDIR [--strict] [--section XXXX]

Indonesian has one third-person singular pronoun (dia/ia) for “he” and “she”.
The typical error is not many “dia” in a row for one person: it is a SWITCH
of person that the English signals only by the pronoun's gender:

    “I would be happy for your aid,” she said.  He took her hand…
    → “…,” katanya.  Dia mengambil tangannya…   (reader: Selene; source: Doran)

Method (narration only; text inside “…” is ignored):

1. Book-wide, infer each character name's gender from the first he/she
   pronoun after the name in the same English sentence (majority vote).
2. Walk the English sentences in order, tracking the gender of the last
   person mentioned (name or pronoun), across paragraph boundaries.
3. When an English sentence's first person-reference is a he/she pronoun
   whose gender differs from the last person mentioned, the subject has
   switched. If the aligned Indonesian sentence uses dia/ia BEFORE any name
   or descriptor (“pria itu”, “gadis itu”, “lawannya”…), flag it.

Sentences are aligned by position; when the counts differ, alignment is
proportional and the flag is marked “(perkiraan)”. Clitic -nya and
same-gender ambiguity (two women) are not detected. This is a review aid:
read each flag against the source and add a name or descriptor where the
reader could pick the wrong person; never add a gender the source lacks.

Writes WORKDIR/pronoun-report.txt. Warning only; with --strict, exits 1 when
flags exist.
"""
import argparse
import collections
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

EN_PRON = re.compile(r"\b(he|him|his|himself|she|her|hers|herself)\b", re.I)
MALE = {'he', 'him', 'his', 'himself'}
ID_PRON = re.compile(r"\b(?:dia|ia|dirinya)\b", re.I)
DESCRIPTOR = re.compile(
    r"\b(?:(?:pria|lelaki|laki-laki|wanita|perempuan|gadis|pemuda|pemudi|"
    r"bocah|anak|nenek|kakek|orang|sosok|kesatria|pendekar|penyihir|"
    r"raja|ratu|putri|pangeran|dayang|pelayan|penjaga|pengawal)(?:\s+\w+)?\s+itu"
    r"|(?:lawan|ibu|ayah|suami|istri|kakak|adik|putra|putri|majikan|"
    r"guru|murid|bos)nya|sang\s+\w+)\b", re.I)
CAPS = re.compile(r"\b[A-Z][a-z][\w’'-]*")
STOP = set('''
    The And But She Her His They Then That This What When There Lady Lord Sir
    Miss Master King Queen God Demon Well Yes Not Was Had For With Even Still
    Maybe Now Just Huh Hmm Hey Okay Right Why How Who Where Its It’s Our Your
    Chapter Mom Dad Big Brother Sister Great North South East West Kingdom
    Realm Continent Clan Style School Empire Mister Madam Chairman Boss Sword
    Water Death Dragon Fighting Ogre Immortal Lady Lord After Before While
    Although Because Since Once Instead Apparently Actually Anyway Besides
'''.split())
QUOTE = re.compile(r'“[^”]*(?:”|$)')
MARKER = re.compile(r'\{/?[ib]\}')
SENT = re.compile(r'(?<=[.!?…])\s+(?=[^a-z])')


def narration(line):
    return MARKER.sub('', QUOTE.sub(' ', line))


def sentences(text):
    return [s for s in SENT.split(text.strip()) if re.search(r'\w', s)]


def norm_name(word):
    return re.sub(r'[’\']s$', '', word)


def en_events(sentence, genders):
    """Ordered (position, gender-or-None, kind) of person references."""
    events = []
    for m in EN_PRON.finditer(sentence):
        events.append((m.start(), 'M' if m.group(1).lower() in MALE else 'F', 'pron'))
    for m in CAPS.finditer(sentence):
        name = norm_name(m.group(0))
        if name in genders:
            events.append((m.start(), genders[name], 'name'))
    return sorted(events)


def infer_genders(all_src):
    votes = collections.defaultdict(collections.Counter)
    for line in all_src:
        for sentence in sentences(narration(line)):
            prons = [(m.start(), m.group(1).lower()) for m in EN_PRON.finditer(sentence)]
            for m in CAPS.finditer(sentence):
                name = norm_name(m.group(0))
                if name in STOP or len(name) < 3:
                    continue
                after = [p for pos, p in prons if pos > m.start()]
                if after:
                    votes[name]['M' if after[0] in MALE else 'F'] += 1
    genders = {}
    for name, count in votes.items():
        (g, n), = count.most_common(1)
        if n >= 3 and n / sum(count.values()) >= 0.75:
            genders[name] = g
    return genders


def id_first_is_bare(sentence, names):
    """True when a dia/ia comes before any name or descriptor."""
    pron = ID_PRON.search(sentence)
    if not pron:
        return False
    for name in names:
        m = re.search(rf'\b{re.escape(name)}\b', sentence)
        if m and m.start() < pron.start():
            return False
    d = DESCRIPTOR.search(sentence)
    return not (d and d.start() < pron.start())


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('workdir', help='workspace containing src/ and id/')
    parser.add_argument('--strict', action='store_true',
                        help='exit 1 when flags exist')
    parser.add_argument('--section', help='only this section id, e.g. 0015')
    args = parser.parse_args()
    work = args.workdir
    require_sections(work, 'src', 'id')

    pairs = []
    for src_path in sorted(glob.glob(os.path.join(work, 'src', 'section-*.txt'))):
        name = os.path.basename(src_path)
        id_path = os.path.join(work, 'id', name)
        if os.path.exists(id_path):
            with open(src_path, encoding='utf-8') as a, open(id_path, encoding='utf-8') as b:
                pairs.append((name, a.read().splitlines(), b.read().splitlines()))
    genders = infer_genders(line for _, src, _ in pairs for line in src)
    names = sorted(genders, key=len, reverse=True)

    flags = []
    switches = 0
    for name, src, trans in pairs:
        if args.section and name != f'section-{args.section}.txt':
            continue
        # `last` is the gender of the SUBJECT (first person mentioned) of the
        # previous narration sentence that mentions anyone: readers carry the
        # subject forward, not an object at the end of the sentence. A
        # dialogue-only line resets it.
        last = None
        for no, (a, b) in enumerate(zip(src, trans), 1):
            if no == 1:
                last = None
                continue
            es, ids = sentences(narration(a)), sentences(narration(b))
            if not es:
                last = None
                continue
            for i, sentence in enumerate(es):
                events = en_events(sentence, genders)
                if not events:
                    continue
                pos, g, kind = events[0]
                if kind == 'pron' and last and g != last:
                    switches += 1
                    if ids:
                        exact = len(es) == len(ids)
                        j = i if exact else min(len(ids) - 1, round(i * len(ids) / len(es)))
                        if id_first_is_bare(ids[j], names):
                            flags.append((name, no, last, g, sentence, ids[j], exact))
                last = events[0][1]

    label = {'M': 'pria', 'F': 'wanita'}
    report = [
        'Pronomina he/she → dia/ia: pergantian subjek tanpa nama',
        '',
        f'nama dengan gender terdeteksi: {len(genders)}',
        f'pergantian subjek he↔she di narasi sumber: {switches}',
        f'ditandai (terjemahan memakai dia/ia sebelum nama/deskriptor): {len(flags)}',
        '',
        'Baca tiap temuan bersama kalimat sebelumnya. Jika pembaca bisa mengira',
        'tokoh sebelumnya, ganti dia/ia dengan nama atau deskriptor.',
        '',
    ]
    for name, no, prev, g, en, idt, exact in flags:
        report.append(f'{name}:{no}  {label[prev]} → {label[g]}'
                      + ('' if exact else '  (perkiraan)'))
        report.append(f'    EN: {en.strip()[:220]}')
        report.append(f'    ID: {idt.strip()[:220]}')
        report.append('')
    text = '\n'.join(report)
    with open(os.path.join(work, 'pronoun-report.txt'), 'w', encoding='utf-8') as handle:
        handle.write(text + '\n')
    print(text)
    return 1 if (args.strict and flags) else 0


if __name__ == '__main__':
    sys.exit(main())
