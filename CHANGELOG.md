# Changelog

## 1.1.0 — 2026-12-14

Diuji pada satu light novel penuh (14 bab, ±51 ribu kata, 18 section), dari ekstraksi sampai EPUB final dan TXT per chapter.

### Perbaikan bug

- **Ekstraktor (`extract_sections.py`)**
  - Menangkap teks di semua elemen blok (`<div>`, `<li>`, `<td>`, `<blockquote>`, …), bukan hanya `<p>`/heading.
  - Mencatat `<img>`/`<svg>` di mana pun posisinya.
  - Memakai heading pertama sebagai judul jika `<title>` sama di banyak file.
  - Membandingkan hasilnya dengan teks yang terlihat di sumber: teks yang hilang dilaporkan sebagai `LOSS` (kode keluar 3).
- **Builder (`build_epub.py`)**
  - Mengganti teks *in-place*: tag blok, class, `id`, wrapper, gambar, dan SVG tetap di tempatnya. Dulu body dibangun ulang dari template.
  - Link dalam paragraf (`<a href>`, `<a id>`) ditempatkan ulang di sekitar teks yang sama.
  - `<br/>` di judul bab dipertahankan.
  - Hanya gambar ber-`height:100%` yang dinormalkan; atribut lain dan logo tidak disentuh.
  - `*…*` tidak lagi diubah menjadi italic. Teks sensor seperti “C*ptain C*smo” dulu kehilangan bintangnya.
  - Label TOC/NCX diganti sekali jalan dan hanya di halaman non-section, sehingga `docTitle` NCX tidak lagi terduplikasi dan prosa bab tidak tersentuh.
  - `<guide><reference title>` di OPF ikut diterjemahkan (Sampul, Daftar Isi).
  - Build berhenti tanpa menulis EPUB jika jumlah baris, penanda `{i}`/`{b}`, atau dokumen sumber tidak cocok.
  - Folder `build/` dihapus setelah build; pakai `--keep-build` untuk menyimpannya.
- **Validator (`validate_epub.py`)**: membandingkan output langsung dengan EPUB sumber, yaitu file, gambar per XHTML, link `<a href>`, fragmen `#id` (NCX/TOC/catatan kaki), dan kelengkapan teks `src/`. Bug ekstraktor atau builder tidak bisa lagi menyembunyikan kehilangan data. Validator juga memeriksa `glossary.json` bila ada.
- **`extract_chapters.py`**
  - “Extra Chapter” menjadi `ekstra-XX.txt`, bukan selingan atau slug.
  - `daftar-isi.txt`: kolom rata, angka ribuan bertitik (5.880), durasi selalu “X mnt Y dtk”, dan total “N bagian”, bukan “N chapter”.

### Script baru

| Script | Fungsi | Sifat |
|---|---|---|
| `epub_html.py` | Parser blok bersama untuk ekstraktor, builder, dan validator | modul |
| `check_alignment.py` | Jumlah baris, penanda, dan posisi scene break `src` vs `id` | gate |
| `check_terms.py` | `glossary.json`: `keep` / `translate` / `forbidden` | gate (`--strict`) |
| `check_pov.py` | Sudut pandang narasi per section; narator “I” yang berubah jadi nama tokoh/“mereka” | gate (`--strict`) |
| `final_check.py` | Bukti akhir: ZIP, metadata, NCX `docTitle`, hash gambar, `<img>`, TXT, glosarium | gate |
| `qa_report.py` | Angka, `?`/`!`, petik `“`/`‘` per baris, kapital pembuka bab, rasio panjang, sisa bahasa Inggris | warning |
| `check_pronouns.py` | Pergantian subjek he↔she yang jadi “dia” tanpa nama | warning |
| `check_literal.py` | Terjemahan terlalu harfiah (kiasan dan struktur kaku) | warning |
| `check_register.py` | Pronomina dialog per tokoh (aku/saya/kau/kamu/Anda/-ku/-mu/ku-) dengan aturan di `register.json` | warning |
| `apply_fixes.py` | Menerapkan temuan audit per baris (`--dry-run`), dicatat ke `audit/applied-fixes.md` | alat |

### Dokumentasi

- `references/qa-scripts.md`: cara membaca setiap laporan QA.
- `references/terminology-workflow.md` dan `references/glossary-template.md`: alur keputusan istilah, nama diri, dan gelar.
- `references/audit-checklist.md`, yang kini juga memuat:
  - register dan sapaan per tokoh;
  - petik EYD V, angka, italic, dan kapital pembuka;
  - judul bab di semua tempat (NCX, `<title>`, Daftar Isi, TXT);
  - nama dan julukan, termasuk salah ketik sumber;
  - kekerabatan.
- `SKILL.md`: langkah glosarium (2a), QA tambahan (4a), audit target untuk perubahan istilah, dan pelajaran 11–18.
- `tests/test_pipeline.py`: dari 1 menjadi 9 suite (ekstraksi edge case, builder in-place, deteksi kehilangan data, POV, qa_report, pronomina, harfiah, register).
