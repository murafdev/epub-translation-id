# QA Tambahan — Cara Pakai

Semua script memakai standard library dan bisa dijalankan dari mana saja.

## 1. `check_alignment.py`

```bash
python scripts/check_alignment.py WORK
```

- Membandingkan `WORK/src/section-*.txt` dan `WORK/id/section-*.txt`.
- Memeriksa jumlah baris, baris kosong, newline akhir, pasangan `{i}/{/i}` dan `{b}/{/b}`, sarang marker, serta posisi `***`.
- Menulis `WORK/alignment.txt`.
- Exit 1 jika ada section gagal.

## 2. `qa_report.py`

```bash
python scripts/qa_report.py WORK
python scripts/qa_report.py WORK --strict
```

- Laporan heuristik: angka, `?`/`!`, jumlah petik pembuka `“` dan `‘` per baris, pembuka bab berhuruf kapital (“A FEW DAYS LATER I went” → “BEBERAPA HARI KEMUDIAN aku pergi”; di buku uji, 8 dari 14 bab sempat kehilangan kapitalnya), rasio panjang, kepadatan kata fungsi Inggris, tanda kutip lurus, dan judul Inggris yang tersisa.
- Petik: `“…”` untuk ucapan dan istilah/sebutan di narasi, `‘…’` hanya untuk kutipan di dalam kutipan (EYD V). Temuan `“ 1 vs 0` + `‘ 0 vs 1` di baris yang sama berarti “…” sumber berubah menjadi ‘…’ (di buku uji terjadi di 8 baris).
- Menulis `WORK/qa-report.txt`.
- Flag tidak otomatis berarti salah; periksa terhadap sumber. `--strict` membuat exit 1 jika ada flag.
- Masalah struktural (file hilang, jumlah baris, baris kosong, tanpa newline akhir, jumlah marker beda, `{i}`/`{b}` tidak seimbang dalam satu baris) dihitung di baris `structural problems` **dan** di `TOTAL flagged items`. Jika `structural problems` > 0, perbaiki dulu; `check_alignment.py` dan builder akan gagal.
- Nomor baris = posisi baris di file (baris kosong ikut dihitung), jadi bisa langsung dipakai untuk `apply_fixes.py`.

## 3. `check_terms.py`

```bash
python scripts/check_terms.py WORK
python scripts/check_terms.py WORK --strict
python scripts/check_terms.py WORK --glossary path/to/glossary.json
```

- Membaca `WORK/glossary.json` (opsional).
- `keep`: nama diri harus muncul dan tidak boleh `-nya/-ku/-mu`.
- `translate`: jika istilah sumber muncul, sumber harus hilang dan target harus muncul. Entri yang tidak muncul di buku dilewati.
- `forbidden`: tidak boleh muncul.
- Menulis `WORK/term-consistency.txt`.
- `--strict` exit 1 jika ada warning.

## 3a. `check_pov.py`

```bash
python scripts/check_pov.py WORK
python scripts/check_pov.py WORK --strict
python scripts/check_pov.py WORK --section 0015
```

- Hanya memeriksa **narasi**: dialog “...” (termasuk dialog multi-paragraf tanpa kutip penutup) dan `{i}pikiran{/i}` diabaikan.
- **Tabel per section:** persentase baris narasi berorang pertama di sumber vs terjemahan, plus kelas POV (orang pertama / orang ketiga / campuran). Pakai tabel ini untuk **memverifikasi panduan gaya** sebelum menerjemahkan (jalankan setelah `id/` berisi salinan `src/`, atau baca kolom sumber saja).
- **POV-HILANG [KUAT]:** narator “I/we/us” di sumber diganti nama tokoh atau “mereka” di terjemahan. Hampir pasti salah. `--strict` exit 1.
- **POV-HILANG / POV-TAMBAH (lemah):** sumber punya narator orang pertama tetapi terjemahan tidak (atau sebaliknya). Sering sah karena subjek dilesapkan (“I bet” → “pasti”); tinjau terhadap sumber.
- Orang pertama Indonesia dikenali dari aku/saya/kami/kita, klitik `ku-` (kurasa, kulihat), dan `-ku` (kepadaku, negeriku), dengan pengecualian kata dasar (kuda, kurang, buku, berperilaku).
- Menulis `WORK/pov-report.txt`.

## 3b. `check_pronouns.py`

```bash
python scripts/check_pronouns.py WORK
python scripts/check_pronouns.py WORK --section 0006
```

- Masalahnya: “he” dan “she” sama-sama menjadi “dia/ia”. Kesalahan khas bukan “dia” beruntun untuk satu tokoh, tetapi **pergantian tokoh** yang di sumber hanya ditandai gender pronomina: “…,” she said. He took her hand → “…,” katanya. **Dia** mengambil tangannya (pembaca mengira tokoh perempuan tadi).
- Cara kerja (hanya narasi; teks dalam “…” diabaikan): gender tiap nama ditebak dari pronomina he/she pertama setelah nama di kalimat sumber (suara mayoritas, ≥3 bukti). Lalu tiap kalimat sumber yang subjeknya pronomina bergender **berbeda** dari subjek kalimat sebelumnya dicek: jika kalimat terjemahan yang sejajar memakai dia/ia **sebelum** nama/deskriptor (“pria itu”, “gadis itu”, “lawannya”, “sang …”), ditandai. Jumlah kalimat beda → penjajaran proporsional, ditandai “(perkiraan)”.
- **Warning saja, tidak pernah gate.** Kebanyakan temuan jelas dari konteks (nama disebut di kalimat yang sama, paragraf dibuka tokoh yang sudah fokus). Di buku uji: 34 temuan → 1 perlu diperbaiki; cek ini menangkap 4 dari 6 kesalahan yang sebelumnya ditemukan manual.
- Tidak terdeteksi: klitik `-nya` yang ambigu, pergantian di **tengah** kalimat (“serangan Kaela tak berpengaruh, jadi **dia** tidak perlu bertahan”), dan dua tokoh bergender sama. Tetap butuh audit B1.
- Perbaikan: nama atau deskriptor yang ada di konteks; jangan menambah gender yang tidak ada di sumber.
- Menulis `WORK/pronoun-report.txt`. `--strict` exit 1 bila ada temuan (untuk dipakai manual, bukan di build).

## 3c. `check_literal.py`

```bash
python scripts/check_literal.py WORK
python scripts/check_literal.py WORK --section 0009
```

- **KIASAN** (sumber + terjemahan): ungkapan kiasan Inggris yang makna kata-per-katanya muncul di terjemahan: vibe → getaran, sunny → cerah, headshot → tembakan, kill time → membunuh waktu, break the ice → es, out of the blue → biru, made a face → membuat wajah, weirdly/oddly + sifat → “terang aneh”, cool (bunyi) → dingin, dan lain-lain. Hanya pasangan yang jarang sah yang dimasukkan; “kid → anak” atau “dead → mati” sengaja tidak, karena hampir selalu benar.
- **KAKU** (terjemahan saja): “yang mana”, “di mana” sebagai kata sambung setelah kata benda (“tempat di mana”) — **bukan** pertanyaan tak langsung (“tahu di mana”, “entah di mana”) —, “jatuh tertidur”, “mengambil tempat”, “tidak bisa menahan diri untuk tidak”, “tidak ada cara”, “pada titik ini”, “membuat wajah”, “memberi tatapan”, “menggelengkan kepalanya”, “adalah” + kata sifat, “Itu adalah …” di awal kalimat. Tiap temuan membawa saran.
- **Warning saja.** Di buku uji: 18 temuan awal → 9 baris diperbaiki setelah pola diperketat; sisa 2 sah (“Apa tidak ada cara …?”, “Tidak ada cara bertarung yang pengecut”).
- Idiom yang tidak ada di daftar tetap butuh membaca (audit-checklist C2). Tambahkan pasangan baru ke `KIASAN` bila menemukan pola berulang.
- Menulis `WORK/literal-report.txt`.

## 3d. `check_register.py`

```bash
python scripts/check_register.py WORK
python scripts/check_register.py WORK --section 0015
python scripts/check_register.py WORK --register path/lain.json
```

- **Penutur** ditebak dari sumber Inggris: `“…,” Mira said`, `said Mira`, `Mira said, “…`, `“…,” I said` (→ `narrator`), `“…,” she said` (→ nama perempuan terakhir yang disebut **sebelum** atribusi, di luar kutipan; jadi pada “…,” he asked, turning to Doran, Doran tidak dianggap penutur; ditandai “(perkiraan: he/she)” karena nama terakhir sering hanya topik pembicaraan, mis. Varek). Baris kutipan tanpa atribusi yang menyusul kutipan lain diberi penutur dua baris sebelumnya dan ditandai “(perkiraan: bergantian)”.
- **Tabel**: hitungan aku, saya, kau, kamu, Anda, -ku, -mu, ku- per tokoh (≥3 baris). Lihat sekilas apakah seorang tokoh melenceng dari panduan gaya.
- **CAMPUR**: satu ucapan memakai “saya” bersama aku/-ku/ku- atau kau/-mu (“Maksudku, saya …”, “saya juga kakakmu. Maukah kau …”). Hanya untuk tokoh **tanpa** aturan: campuran orang pertama selalu salah, sedangkan “saya + kau” bisa disengaja (mis. tokoh tua yang angkuh). Setelah diputuskan, catat di `register.json`; sejak itu tokoh tersebut hanya diperiksa dengan aturannya.
- **ATURAN**: pelanggaran `WORK/register.json`:

```json
{
  "narrator": "Arlen",
  "narrator_overrides": [
    {"section": "0018", "speaker": "Tobin"},
    {"section": "0005", "from": 120, "to": 215, "speaker": "Hanna"}
  ],
  "speakers": {
    "Mira":   {"forbid": ["kau"], "note": "aku/kamu"},
    "Doran": {"forbid": ["aku", "kau", "-ku", "-mu", "ku-"], "note": "saya/Anda"}
  }
}
```

  Token `forbid`: `aku`, `kau`, `kamu`, `saya`, `Anda`, `-ku` (untukku, Mira-ku), `-mu` (untukmu, kakakmu), `ku-` (daftar tetap kata kerja umum: kuharap, kurasa, kusiapkan, … — bukan semua kata berawalan “ku”). Pelanggaran pada baris berpenutur “perkiraan” dicantumkan terpisah dan tidak dihitung `--strict`.
- **Warning saja.** Atribusi “he/she” bisa menunjuk tokoh yang salah bila beberapa tokoh sejenis kelamin baru disebut; baca sumbernya sebelum mengubah. Perubahan register yang disengaja (marah, mengejek, mengutip orang lain) dibiarkan. Mantra dan surat ikut terhitung.
- Daftar “perkiraan” tetap perlu dibaca: di buku uji, satu pelanggaran nyata (“…,” he replied) hanya muncul di sana.
- Di buku uji: 5 tokoh di `register.json`; setelah 74 perbaikan, ATURAN bernama 0, perkiraan 17 (semuanya salah tebak penutur).
- Menulis `WORK/register-report.txt`.

## 4. `apply_fixes.py`

```bash
python scripts/apply_fixes.py WORK FIXES.json --dry-run
python scripts/apply_fixes.py WORK FIXES.json
```

Format `FIXES.json`:

```json
[
  {"section": "0005", "line": 84, "old": "teks lama", "new": "teks baru", "reason": "alasan"}
]
```

- `old` harus muncul tepat satu kali di baris tersebut.
- Jumlah baris tidak berubah.
- Log ditulis ke `WORK/audit/applied-fixes.md`.
- Gaya newline file (LF/CRLF) dipertahankan.
- Selalu jalankan `--dry-run` dulu, dan backup `id/` sebelum menerapkan.

## 5. `final_check.py`

```bash
python scripts/final_check.py SOURCE.epub OUTPUT.epub --workdir WORK --chapters CHAPTERS
```

- Memeriksa ZIP, `mimetype`, OPF, `dc:language`, NCX `docTitle`, hash gambar, jumlah `<img>`, jumlah TXT, dan glosarium (jika ada).
- Menulis `WORK/final-check.txt`.
- Exit 1 jika ada pemeriksaan gagal.

## Urutan yang disarankan

```bash
python scripts/check_alignment.py WORK
python scripts/qa_report.py WORK
python scripts/check_terms.py WORK --strict
python scripts/check_pov.py WORK --strict
python scripts/check_pronouns.py WORK          # warning; baca temuannya
python scripts/check_literal.py WORK           # warning; baca temuannya
python scripts/check_register.py WORK          # warning; baca temuannya
python scripts/build_epub.py SOURCE.epub WORK OUTPUT.epub
python scripts/validate_epub.py SOURCE.epub OUTPUT.epub WORK
python scripts/extract_chapters.py OUTPUT.epub WORK CHAPTERS
python scripts/final_check.py SOURCE.epub OUTPUT.epub --workdir WORK --chapters CHAPTERS
```

Catatan:
- `final_check.py --chapters` dijalankan **setelah** `extract_chapters.py`; sebelum itu folder chapter belum ada dan pemeriksaan TXT pasti gagal.
- `qa_report.py`, `check_pronouns.py`, `check_literal.py`, dan `check_register.py` bersifat warning; `check_alignment.py`, `check_terms.py --strict`, `check_pov.py --strict` (hanya temuan KUAT), `validate_epub.py`, dan `final_check.py` adalah gate.
- Semua script ini hanya memeriksa bentuk (dan POV secara heuristik). Kesalahan makna, idiom, dan register yang tidak tercatat di `register.json` tetap butuh audit semantik (SKILL.md langkah 5).
- `validate_epub.py` membaca `glossary.json` jika ada; tanpa file itu, pemeriksaan glosarium dilewati.
