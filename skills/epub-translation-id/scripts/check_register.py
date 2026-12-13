#!/usr/bin/env python3
"""Check each character's speech register (aku/kau vs saya/Anda vs aku/kamu).

Usage:
    python check_register.py WORKDIR [--register FILE] [--strict] [--section XXXX]

The speaker of every line with dialogue is resolved from the English source
(“…,” Mira said / said Mira / Mira said, “… / “…,” I said → the narrator).
“…,” she said is given the last female name mentioned before the attribution
and marked “(perkiraan: he/she)”: in narration-heavy scenes the last name
mentioned is often a topic, not the speaker. A line without attribution that
directly follows a resolved quote line is given the speaker two lines back
and marked “(perkiraan: bergantian)”. Every quote on a line is counted for
that line's speaker.

Output:

1. A table of pronoun use per speaker (aku, saya, kau, kamu, Anda, -ku, -mu)
   for speakers with at least 3 resolved lines, so drift is visible at a
   glance.
2. CAMPUR: one line of dialogue that mixes “saya” with aku/-ku/ku- or
   kau/-mu (“Maksudku, saya …”, “saya juga kakakmu. Maukah kau …”), for
   speakers without a rule. Mixing the first person is always an error;
   “saya + kau” can be a deliberate register: decide, then record it in
   register.json, after which only the rule is checked for that speaker.
3. ATURAN: violations of WORKDIR/register.json (or --register FILE), for
   example:

    {
      "narrator": "Arlen",
      "narrator_overrides": [
        {"section": "0018", "speaker": "Tobin"},
        {"section": "0005", "from": 120, "to": 215, "speaker": "Hanna"}
      ],
      "speakers": {
        "Mira":   {"forbid": ["kau"], "note": "aku/kamu"},
        "Doran": {"forbid": ["aku", "kau", "-ku", "-mu"], "note": "saya/Anda"}
      }
    }

   forbid tokens: aku, kau, kamu, saya, Anda, -ku (suffix: untukku,
   padaku), -mu (suffix: untukmu, kakakmu), ku- (proclitic: kuharap,
   kusiapkan; only a fixed list of common verbs to avoid “kuat”, “kuda”).

This is a review aid, not a gate: resolution is heuristic, a speaker can
switch register on purpose (anger, mockery, quoting someone), and spells or
quoted letters are counted like speech. Read each flag against the source.

Rule violations on lines whose speaker is “perkiraan” are listed separately
and do not count for --strict.

Writes WORKDIR/register-report.txt. With --strict, exits 1 when CAMPUR or
ATURAN flags (with an attributed speaker) exist.
"""
import argparse
import collections
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_pronouns import infer_genders  # noqa: E402
from qa_common import require_sections  # noqa: E402

# Before Python 3.15, Windows pipes default to the ANSI code page, so “ ” → and
# other report characters would be garbled or crash the script. Always UTF-8.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8', errors='replace')

VERBS = (r'(?:said|asked|shouted|yelled|replied|answered|muttered|murmured|whispered|exclaimed|cried|called|added|'
         r'continued|snapped|demanded|insisted|declared|admitted|explained|mumbled|grumbled|interjected|protested|'
         r'repeated|went on|growled|roared|sighed|laughed|chuckled|groaned|announced|offered|suggested|pressed|urged|'
         r'stammered|stuttered|blurted|retorted|countered|noted|observed|mused|pointed out|told|teased|scolded|'
         r'whimpered|breathed|hissed|squeaked|wailed|sobbed|chimed in|cut in|piped up|spoke up|responded|agreed|'
         r'concluded|began|started|ventured|prompted|warned|reassured|reported|corrected|clarified|confirmed)')
TITLE = r'(?:Lady |Lord |Sir |Miss |Master |Mister |Madam )'
NAME = r'(' + TITLE + r'?[A-Z][a-z]+|I|he|she)'
ATTR = [re.compile(r'[,!?…—]”\s+' + NAME + r' (?:\w+ )?' + VERBS + r'\b'),
        re.compile(r'[,!?…—]”\s+' + VERBS + r' ' + NAME + r'\b'),
        re.compile(r'(?:^|[.!?…]\s+)' + NAME + r' (?:\w+ ){0,2}' + VERBS + r'[^“”]{0,60}?[,:.]\s*“')]
NOT_NAMES = {'The', 'Then', 'But', 'And', 'So', 'Well', 'Yes', 'No', 'Oh', 'Ah', 'It', 'That', 'This',
             'There', 'What', 'When', 'If', 'Even', 'Still', 'Now', 'Just'}
QUOTE = re.compile(r'“([^”]*)(?:”|$)')

# words that merely end in -ku / -mu or start with ku- and are not pronouns
KU_STOP = {'aku', 'buku', 'laku', 'saku', 'suku', 'kuku', 'paku', 'siku', 'liku', 'sendiku', 'beku', 'kaku',
           'peku', 'pelaku', 'berlaku', 'perilaku', 'tingkahlaku', 'membeku', 'terpaku', 'selaku', 'tengku', 'mengaku',
           'diaku', 'pengaku', 'kepaku', 'kalbu'}
MU_STOP = {'kamu', 'ilmu', 'jamu', 'temu', 'bertemu', 'menemu', 'ketemu', 'semu', 'ramu', 'tamu', 'meramu',
           'jemu', 'menjamu', 'pertemu', 'bersemu', 'ditemu'}
KU_VERBS = ('kuharap', 'kurasa', 'kulihat', 'kupikir', 'kukira', 'kusiapkan', 'kutahu', 'kubilang', 'kudengar',
            'kuberikan', 'kubuat', 'kubawa', 'kuambil', 'kujaga', 'kuingat', 'kuminta', 'kupastikan', 'kulakukan',
            'kuserahkan', 'kutunggu', 'kubantu', 'kucari', 'kubunuh', 'kukatakan', 'kuurus', 'kuakui', 'kujanjikan')

TOKENS = {
    'aku': re.compile(r'\baku\b', re.I),
    'saya': re.compile(r'\bsaya\b', re.I),
    'kau': re.compile(r'\bkau\b', re.I),
    'kamu': re.compile(r'\bkamu\b', re.I),
    'Anda': re.compile(r'\bAnda\b'),
}
WORD = re.compile(r"[A-Za-z]+(?:-[A-Za-z]+)*")


def suffix_hits(text, suffix, stop):
    hits = []
    for w in WORD.findall(text):
        low = w.lower()
        if low.endswith('-' + suffix):          # Mira-ku, Tuhan-mu
            hits.append(w)
        elif low.endswith(suffix) and len(low) > len(suffix) + 2 and low not in stop \
                and not low.endswith(('ilmu', 'temu', 'jamu', 'tamu')):
            hits.append(w)
    return hits


def count(text):
    c = {k: len(rx.findall(text)) for k, rx in TOKENS.items()}
    c['-ku'] = len(suffix_hits(text, 'ku', KU_STOP))
    c['-mu'] = len(suffix_hits(text, 'mu', MU_STOP))
    c['ku-'] = sum(1 for w in WORD.findall(text) if w.lower().startswith(KU_VERBS))
    return c


def load_rules(path):
    if not path or not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def narrator_for(rules, sec, line):
    for o in rules.get('narrator_overrides', []):
        if o.get('section') != sec:
            continue
        if line >= o.get('from', 0) and line <= o.get('to', 10 ** 9):
            return o['speaker']
    return rules.get('narrator', 'Narator')


def strip_title(name):
    return re.sub('^' + TITLE, '', name)


def resolve(sec, src, rules, genders):
    """Return {line_no: (speaker, approx)} for lines containing a quote."""
    spk, recent = {}, []
    for i, s in enumerate(src, 1):
        names_here = [strip_title(n) for n in re.findall(r'\b' + TITLE + r'?[A-Z][a-z]+', s)]
        names_here = [n for n in names_here if n in genders]
        if '“' in s:
            who, approx = None, False
            for rx in ATTR:
                for m in rx.finditer(s):
                    f = strip_title(m.group(1))
                    if f == 'I':
                        who = narrator_for(rules, sec, i)
                    elif f in ('he', 'she'):
                        # only names already mentioned before the attribution, outside quotes:
                        # in “…,” he asked, turning to Doran, Doran is the listener
                        g = 'M' if f == 'he' else 'F'
                        before = QUOTE.sub(' ', s[:m.start() + 1])
                        before = [strip_title(n) for n in re.findall(r'\b' + TITLE + r'?[A-Z][a-z]+', before)]
                        cand = [n for n in reversed(recent + before) if genders.get(n) == g]
                        who = cand[0] if cand else None
                        approx = 'he/she'
                    elif f not in NOT_NAMES:
                        who = f
                    if who or f in ('he', 'she'):
                        break
                if who:
                    break
            if not who and i > 2 and src[i - 2].lstrip().startswith('“') and spk.get(i - 2):
                who, approx = spk[i - 2][0], 'bergantian'
            spk[i] = (who, approx) if who else None
        recent = (recent + names_here)[-8:]
    return {k: v for k, v in spk.items() if v}


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('workdir', help='workspace containing src/ and id/')
    parser.add_argument('--register', help='rules file (default WORKDIR/register.json, optional)')
    parser.add_argument('--strict', action='store_true', help='exit 1 when CAMPUR or ATURAN flags exist')
    parser.add_argument('--section', help='only this section id, e.g. 0015')
    args = parser.parse_args()
    work = args.workdir
    require_sections(work, 'src', 'id')
    rules = load_rules(args.register or os.path.join(work, 'register.json'))
    speakers_rules = rules.get('speakers', {})

    pairs = []
    for src_path in sorted(glob.glob(os.path.join(work, 'src', 'section-*.txt'))):
        name = os.path.basename(src_path)
        id_path = os.path.join(work, 'id', name)
        if not os.path.exists(id_path):
            continue
        with open(src_path, encoding='utf-8') as handle:
            src = handle.read().splitlines()
        with open(id_path, encoding='utf-8') as handle:
            trans = handle.read().splitlines()
        pairs.append((name, name[len('section-'):-len('.txt')], src, trans))
    genders = infer_genders(line for _, _, src, _ in pairs for line in src)

    table = collections.defaultdict(collections.Counter)
    lines_per = collections.Counter()
    campur, aturan, aturan_approx = [], [], []
    for name, sec, src, trans in pairs:
        if args.section and sec != args.section:
            continue
        for no, (who, approx) in sorted(resolve(sec, src, rules, genders).items()):
            if no > len(trans):
                continue
            quotes = QUOTE.findall(trans[no - 1])
            if not quotes:
                continue
            speech = ' | '.join(quotes)
            c = count(speech)
            table[who].update({k: v for k, v in c.items() if v})
            lines_per[who] += 1
            tag = f' (perkiraan: {approx})' if approx else ''
            rule = speakers_rules.get(who)
            mixed = [k for k in ('aku', '-ku', 'ku-', 'kau', '-mu') if c[k]]
            # a speaker with a rule is judged by the rule alone: “saya + kau” is a
            # deliberate register for some characters (e.g. a cold, aloof lord)
            if c['saya'] and mixed and not rule:
                campur.append(f'{name}:{no}  {who}{tag}: saya + ' + '/'.join(mixed)
                              + f'\n    ID: {speech[:220]}')
            if rule:
                bad = [k for k in rule.get('forbid', []) if c.get(k)]
                if bad:
                    note = f' (harus {rule["note"]})' if rule.get('note') else ''
                    (aturan_approx if approx else aturan).append(
                        f'{name}:{no}  {who}{tag}: memakai {", ".join(bad)}{note}'
                        f'\n    EN: {src[no - 1][:220]}\n    ID: {speech[:220]}')

    cols = ['aku', 'saya', 'kau', 'kamu', 'Anda', '-ku', '-mu', 'ku-']
    report = ['Register dialog per tokoh (heuristik; speaker ditebak dari atribusi sumber bahasa Inggris)', '',
              'Tabel pemakaian pronomina (tokoh dengan ≥3 baris dialog):',
              f'  {"tokoh":<14}{"baris":>6}' + ''.join(f'{c:>7}' for c in cols)]
    for who, n in lines_per.most_common():
        if n < 3:
            continue
        report.append(f'  {who:<14}{n:>6}' + ''.join(f'{table[who][c]:>7}' for c in cols))
    report += ['', f'CAMPUR (saya bercampur aku/-ku/ku-/kau/-mu dalam satu ucapan; '
                   f'tokoh tanpa aturan): {len(campur)}', '']
    report += campur
    if speakers_rules:
        report += ['', f'ATURAN register.json dilanggar: {len(aturan)}', '']
        report += aturan
        report += ['', f'ATURAN, penutur perkiraan (atribusi hanya “he/she” atau dialog bergantian; '
                       f'cek dulu siapa yang bicara): {len(aturan_approx)}', '']
        report += aturan_approx
    else:
        report += ['', 'ATURAN: tidak ada register.json; hanya tabel dan CAMPUR yang diperiksa.']
    text = '\n'.join(report)
    with open(os.path.join(work, 'register-report.txt'), 'w', encoding='utf-8') as handle:
        handle.write(text + '\n')
    print(text)
    return 1 if (args.strict and (campur or aturan)) else 0


if __name__ == '__main__':
    sys.exit(main())
