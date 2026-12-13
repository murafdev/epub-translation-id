#!/usr/bin/env python3
"""Flag likely over-literal translation from English.

Usage:
    python check_literal.py WORKDIR [--strict] [--section XXXX]

Two kinds of flags:

1. KAKU (Indonesian side only): structures copied from English, e.g.
   “yang mana”, relative “di mana”, “jatuh tertidur”, “mengambil tempat”,
   “Itu adalah …” at the start of a sentence, “menggelengkan kepalanya”,
   “membuat wajah”, “memberi tatapan”. Each flag carries a suggestion.

2. KIASAN (source + translation): an English figurative expression whose
   word-for-word meaning shows up in the translation, e.g. “vibe” →
   “getaran”, “scored a headshot” → “tembakan”, “break the ice” → “es”,
   “weirdly bright” → “terang aneh”. Only pairs that are rarely innocent are
   listed; words such as “kid” → “anak” or “dead” → “mati” are left out on
   purpose because they are almost always correct.

This is a review aid, not a gate: some flags are fine in context (a
character's stiff speech, a deliberate pun). Idioms that are not on the list
are only found by reading (audit-checklist.md, section C2).

Writes WORKDIR/literal-report.txt. With --strict, exits 1 when flags exist.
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

# (label, Indonesian pattern, suggestion). Patterns are case-insensitive
# unless the label starts with "^" (sentence-initial, case-sensitive).
KAKU = [
    ('yang mana', r'\byang mana\b(?![^.!?]*\?)', 'pakai “yang”, atau pecah kalimat'),
    # Relative “where” after a noun or a comma. Indirect questions (“tahu di
    # mana”, “entah di mana”) are normal Indonesian and are not matched.
    ('di mana (kata sambung)',
     r'(?:\b(?:tempat|ruangan|ruang|kamar|rumah|kota|desa|negeri|negara|dunia|'
     r'daerah|wilayah|benua|saat|waktu|masa|situasi|keadaan|kondisi|titik|posisi|'
     r'tahap)|,) di mana\b(?![- ](?:mana|pun|saja))(?![^.!?…]*\?)',
     'pakai “tempat …”, “yang”, “saat …”, atau pecah kalimat'),
    ('jatuh tertidur', r'\bjatuh tertidur\b', '“tertidur”'),
    ('mengambil tempat', r'\bmengambil tempat\b', '“berlangsung” / “terjadi”'),
    ('tidak bisa menahan … untuk', r'\btidak (?:bisa|dapat) menahan (?:diri )?untuk\b',
     '“mau tak mau …” / “tak kuasa menahan …”'),
    ('tidak ada cara', r'\btidak ada cara\b', '“mustahil …” / “tak mungkin …”'),
    ('pada titik ini', r'\bpada titik ini\b', '“sekarang” / “saat ini” / “sampai sini”'),
    ('di atas itu', r'\bdi atas (?:itu|semua itu),', '“selain itu” / “lagi pula”'),
    ('lebih dari senang', r'\blebih dari (?:senang|bahagia|bersedia)\b', '“dengan senang hati”'),
    ('dalam rangka untuk', r'\bdalam rangka untuk\b', '“untuk”'),
    ('membuat akal / rasa', r'\bmembuat (?:akal|rasa)\b', '“masuk akal”'),
    ('membuat wajah', r'\bmembuat (?:\w+ )?(?:wajah|muka)\b', '“memasang wajah …” / “mengernyit” / “raut wajahnya …”'),
    ('memberi tatapan', r'\bmember(?:i|ikan)(?:ku|nya|mu)? (?:sebuah )?tatapan\b', '“menatap …” / “melirik …”'),
    ('mengambil napas', r'\bmengambil (?:sebuah |satu )?napas\b', '“menarik napas”'),
    ('-nya pada gerak tubuh',
     r'\b(?:menggelengkan|menganggukkan|mengangkat|menundukkan|memiringkan) (?:kepala|bahu)nya\b',
     '“menggeleng” / “mengangguk” / “mengangkat bahu” / “menunduk”'),
    ('adalah + sifat',
     r'\badalah (?:sangat |begitu |cukup |terlalu )?(?:kuat|lemah|cantik|benar|baik|buruk|penting|jelas|sulit|mudah|aneh|lucu|marah|senang|sedih)\b',
     'buang “adalah” sebelum kata sifat'),
    ('^Itu/Ini adalah di awal kalimat', r'(?:^|[.!?…”]\s+)(?:Itu|Ini) adalah\b',
     '“Itulah …” / “Inilah …”, atau buang “adalah”'),
]

# (label, English pattern, Indonesian literal pattern, suggestion)
KIASAN = [
    ('vibe → getaran', r'\bvibes?\b', r'\bgetaran\b', '“kesan”, “suasana”, “aura”'),
    ('sunny → cerah', r'\bsunny\b', r'\bcerah\b', '“ceria”, “berseri-seri” (untuk orang)'),
    ('headshot → tembakan', r'\bheadshots?\b', r'\btembakan\b', '“kena telak”, “tepat sasaran”'),
    ('kill time → membunuh waktu', r'\bkill(?:ing|ed)? (?:some )?time\b', r'\bmembunuh waktu\b',
     '“mengisi waktu”, “menghabiskan waktu”'),
    ('break the ice → es', r'\bbreak(?:ing)? the ice\b', r'\bes\b', '“mencairkan suasana”'),
    ('piece of cake → kue', r'\bpiece of cake\b', r'\bkue\b', '“gampang sekali”'),
    ('cold feet → kaki', r'\bcold feet\b', r'\bkaki\b', '“ragu”, “ciut nyali”'),
    ('over the moon → bulan', r'\bover the moon\b', r'\bbulan\b', '“bahagia bukan main”'),
    ('same page → halaman', r'\bon the same page\b', r'\bhalaman\b', '“sepaham”'),
    ('same boat → perahu', r'\bin the same boat\b', r'\b(?:perahu|kapal)\b', '“senasib”'),
    ('out of the blue → biru', r'\bout of the blue\b', r'\bbiru\b', '“tiba-tiba”, “tanpa angin tanpa hujan”'),
    ('long shot → tembakan', r'\ba long shot\b', r'\btembakan\b', '“peluangnya tipis”'),
    ('spill the beans → kacang', r'\bspill(?:ed|ing)? the beans\b', r'\bkacang\b', '“membocorkan rahasia”'),
    ('beat around the bush → semak', r'\bbeat(?:ing)? around the bush\b', r'\bsemak\b', '“berbelit-belit”'),
    ('under the weather → cuaca', r'\bunder the weather\b', r'\bcuaca\b', '“kurang enak badan”'),
    ('pull … leg → kaki', r'\bpull(?:ing|ed)? (?:my|your|his|her|their) leg\b', r'\bkaki\b', '“bercanda”, “mengerjai”'),
    ('arm and a leg → lengan', r'\b(?:cost\w*|pay\w*|charg\w*|for) an arm and a leg\b', r'\blengan\b', '“mahal sekali”'),
    ('bite the bullet → peluru', r'\bbit(?:e|ing) the bullet\b', r'\bpeluru\b', '“menguatkan hati”'),
    ('head over heels → kepala/tumit', r'\bhead over heels\b', r'\b(?:tumit|kepala)\b', '“tergila-gila”'),
    ('elephant in the room → gajah', r'\belephant in the room\b', r'\bgajah\b', '“masalah yang dihindari semua orang”'),
    ('weirdly/oddly + sifat → “sifat aneh”',
     r'\b(?:weirdly|oddly|strangely) \w+', r'\b(?:terasa|tampak|terlihat|jadi|begitu) \w+ (?:aneh|ganjil)\b',
     '“… secara janggal”, “anehnya …”'),
    ('cool (bunyi/keren) → dingin', r'\bcool (?:metallic|sound|ring|clang|clink|tone)\b|\b(?:so|pretty|really|that’s) cool\b',
     r'\b(?:dingin|sejuk)\b', 'bunyi: “nyaring”, “jernih”; pujian: “keren”'),
    ('made a face → membuat wajah', r'\bmade a face\b|\bmaking a face\b', r'\bmembuat (?:\w+ )?wajah\b',
     '“memasang wajah …”, “mengernyit”'),
]


def snippet(text, m, pad=70):
    a, b = max(0, m.start() - pad), min(len(text), m.end() + pad)
    return ('…' if a else '') + text[a:b] + ('…' if b < len(text) else '')


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('workdir', help='workspace containing src/ and id/')
    parser.add_argument('--strict', action='store_true', help='exit 1 when flags exist')
    parser.add_argument('--section', help='only this section id, e.g. 0015')
    args = parser.parse_args()
    work = args.workdir
    require_sections(work, 'src', 'id')
    pattern = f'section-{args.section}.txt' if args.section else 'section-*.txt'

    kaku = [(label, re.compile(p, 0 if label.startswith('^') else re.I), hint)
            for label, p, hint in KAKU]
    kiasan = [(label, re.compile(en, re.I), re.compile(idp, re.I), hint)
              for label, en, idp, hint in KIASAN]
    flags_kaku, flags_kiasan = [], []
    words = 0
    for id_path in sorted(glob.glob(os.path.join(work, 'id', pattern))):
        name = os.path.basename(id_path)
        with open(id_path, encoding='utf-8') as handle:
            trans = handle.read().splitlines()
        src_path = os.path.join(work, 'src', name)
        src = []
        if os.path.exists(src_path):
            with open(src_path, encoding='utf-8') as handle:
                src = handle.read().splitlines()
        for no, t in enumerate(trans, 1):
            words += len(t.split())
            for label, rx, hint in kaku:
                for m in rx.finditer(t):
                    flags_kaku.append(f'{name}:{no}  [{label.lstrip("^")}] → {hint}\n'
                                      f'    ID: {snippet(t, m)}')
            s = src[no - 1] if no <= len(src) else ''
            for label, en_rx, id_rx, hint in kiasan:
                me = en_rx.search(s)
                mi = id_rx.search(t) if me else None
                if me and mi:
                    flags_kiasan.append(f'{name}:{no}  [{label}] → {hint}\n'
                                        f'    EN: {snippet(s, me)}\n'
                                        f'    ID: {snippet(t, mi)}')

    report = ['Terjemahan terlalu harfiah (heuristik; baca tiap temuan terhadap sumber)',
              f'kata terjemahan: {words}', '',
              f'KIASAN diterjemahkan harfiah: {len(flags_kiasan)}', '']
    report += flags_kiasan
    report += ['', f'Struktur KAKU dari bahasa Inggris: {len(flags_kaku)}', '']
    report += flags_kaku
    text = '\n'.join(report)
    with open(os.path.join(work, 'literal-report.txt'), 'w', encoding='utf-8') as handle:
        handle.write(text + '\n')
    print(text)
    return 1 if (args.strict and (flags_kaku or flags_kiasan)) else 0


if __name__ == '__main__':
    sys.exit(main())
