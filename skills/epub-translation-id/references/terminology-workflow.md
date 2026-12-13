# Alur Istilah, Nama Diri, dan Glosarium

Dokumen ini menjelaskan cara menjaga nama diri dan mengambil keputusan istilah tanpa mencampur bahasa. Tidak ada istilah buku tertentu yang ditanam di skill; semua aturan berasal dari `work/glossary.json`.

## Dua lapisan glosarium

1. **`work/glossary.json`** — untuk mesin/validator.
2. **`docs/GLOSSARY.md`** — untuk manusia: penjelasan, lembar keputusan, dan catatan.

Keduanya harus sinkron. Jika berbeda, `docs/GLOSSARY.md` adalah sumber keputusan; perbarui JSON setelah memilih.

## Skema `glossary.json`

```json
{
  "keep": ["ExampleName", "ExamplePlace"],
  "translate": {
    "Example Title": "Judul Contoh",
    "Example Style": "Aliran Contoh"
  },
  "forbidden": ["Terjemahan Salah", "Bentuk Tidak Baku"]
}
```

- **keep** — nama diri yang wajib tetap. Validator memeriksa keberadaannya dan menolak bentuk berimbuhan `-nya`, `-ku`, `-mu`.
- **translate** — pasangan sumber → target. Jika istilah sumber muncul, validator memeriksa bahwa sumber sudah hilang dan target muncul. Jika istilah sumber tidak muncul di buku, entri dianggap tidak terpakai dan dilewati.
- **forbidden** — varian lama/salah yang tidak boleh muncul.
- Semua bagian opsional; jika `glossary.json` tidak ada, validator melewati pemeriksaan glosarium.

## Aturan nama diri

- Pertahankan ejaan, kapitalisasi, dan tanda hubung persis seperti sumber.
- Jangan menambahkan `-nya`, `-ku`, `-mu`, atau awalan seperti `si/sang` pada nama diri.
- Untuk kepemilikan, gunakan frasa: “milik ExampleName”, “bagi ExampleName”.
- Jika nama diri muncul dalam judul turunan, jangan menerjemahkan bagian namanya.
- Nama diri tidak boleh diterjemahkan sebagian. “ExampleName” bukan “NamaContoh”.

## Keputusan gelar/judul

Gelar ilahi, kerajaan, tempur, dan kelompok bisa dipilih **Tetap** atau **Terjemahkan**. Untuk setiap keputusan:

1. Catat di `docs/GLOSSARY.md` (kolom Keputusan).
2. Catat istilah turunannya di kolom Dependensi.
3. Perbarui `glossary.json`:
   - Jika **Tetap**, masukkan ke `keep`.
   - Jika **Terjemahkan**, masukkan pasangan sumber → target ke `translate`.
4. Perbarui terjemahan dan seluruh istilah turunan.
5. Audit target baris yang berubah; jangan hanya find/replace.

Contoh dependensi: jika “Example God” dipilih Tetap, maka “Example God Style” dan “Example God Armor” harus mengikuti pilihan yang sama agar tidak campur bahasa.

## Alur perubahan istilah

1. **Backup** EPUB/TXT versi sebelumnya ke `archive/`.
2. Ubah `docs/GLOSSARY.md` dan `work/glossary.json`.
3. Terapkan perubahan ke `work/id/section-*.txt` (bisa dengan `apply_fixes.py`).
4. Jalankan audit target:
   - semua baris yang mengandung istilah berubah;
   - bandingkan dengan sumber;
   - periksa grammar, pronomina, dan anteseden;
   - pastikan tidak ada bentuk berimbuhan.
5. Jalankan:

```bash
python scripts/check_alignment.py WORK
python scripts/check_terms.py WORK --strict
python scripts/qa_report.py WORK
```

6. Build ulang, lalu validasi:

```bash
python scripts/build_epub.py SOURCE.epub WORK OUTPUT.epub
python scripts/validate_epub.py SOURCE.epub OUTPUT.epub WORK
python scripts/final_check.py SOURCE.epub OUTPUT.epub --workdir WORK --chapters CHAPTERS
```

7. Ekstrak ulang TXT, perbarui laporan, dan simpan bukti.
8. Jika ada perubahan makna, ulangi audit sampai tidak ada temuan pasti.

## Kapan audit penuh diperlukan?

- **Audit target** cukup untuk perubahan nama diri/istilah yang tidak mengubah struktur, asalkan semua baris terdampak diperiksa.
- **Audit penuh** diperlukan jika perubahan menyentuh dialog, pronomina, negasi, atau banyak baris sekaligus.

## Larangan

- Jangan menaruh aturan khusus buku di dalam script skill. Semua kekhususan ada di `glossary.json`/`docs/GLOSSARY.md` milik proyek.
- Jangan mengubah teks yang tercetak di dalam gambar; gambar dipertahankan byte-identik.
- Jangan mengklaim konsistensi tanpa menjalankan `check_terms.py` dan `final_check.py`.
