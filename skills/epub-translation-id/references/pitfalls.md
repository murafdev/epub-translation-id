# Jebakan yang sudah terbukti

Setiap butir berasal dari kesalahan nyata saat skill ini dipakai. Ringkasan satu baris ada di `SKILL.md`.

1. **Gambar hilang saat regenerasi HTML.** Builder yang hanya menyalin paragraf akan membuang `<img>`. Selalu simpan peta `indeks paragraf → tag gambar` dan sisipkan kembali.
2. **`height="100%"` membuat gambar tidak tampil** di sebagian reader. Gunakan lebar responsif dan `height:auto`.
3. **Cover SVG tidak tampil** di reader EPUB2 tertentu. Sediakan fallback `<img>`.
4. **Paragraf bergeser** membuat gambar dan scene break salah tempat. Jangan mengubah jumlah baris.
5. **Terjemahan harfiah idiom** sering membalik makna. Baca konteks dan cari padanan Indonesia.
6. **“If anything”, “must have”, “would I”, “getting the boot”, “settle the score”** adalah jebakan umum. Periksa modalitas dan idiom.
7. **Nama/pronoun** bisa berubah rujukan. Jika sumber menyebut “he” untuk kakek, jangan menjadi “dia” yang ambigu. Gunakan nama atau deskriptor yang jelas.
8. **Halaman tambahan sering terlupa.** About the Author, Newsletter, afterword, dan halaman promosi tetap harus diterjemahkan; validator akan menandainya sebagai paragraf Inggris.
9. **Watermark bukan chapter.** Baris seperti “Download all your Fav Light Novels from Just Light Novels” tidak punya section sendiri. Tangani lewat `auxiliary.json` atau padanan bawaan builder.
10. **Jangan mengklaim selesai tanpa bukti.** Tunjukkan hasil validasi dan sampel teks.
11. **`docTitle` NCX bisa terduplikasi** jika replacement diterapkan dua kali dan nilai baru mengandung nilai lama. Builder 1.1.0 mengambil `docTitle` dari `metadata.json`; jangan menambal manual tanpa memeriksa ulang.
12. **Nama diri bisa terinfleksi.** “Nama-nya”, “Nama-ku”, atau “Nama-mu” adalah kesalahan; gunakan “milik Nama”/“bagi Nama”.
13. **“Extra Chapter” bisa salah menjadi selingan/slug.** Gunakan `ekstra-XX.txt`; cek `EXTRA_RE` jika pola judul buku berbeda.
14. **Perubahan istilah tanpa audit target** bisa menyisakan bentuk lama atau merusak grammar. Audit semua baris terdampak.
15. **Tanpa backup**, perubahan istilah besar sulit dibandingkan/dikembalikan. Simpan `archive/<book>-vN.epub` sebelum rebuild.
16. **Teks link ikut diterjemahkan.** Jika seluruh paragraf bukan link, teks link (URL, nomor catatan kaki) harus tetap muncul di terjemahan; kalau tidak, builder tidak bisa menempatkan ulang link dan validator gagal.
17. **Tanda bintang bukan italic.** “C*ptain C*smo” adalah teks sensor. Builder lama mengubah `*...*` menjadi italic dan menghapus bintangnya; builder sekarang hanya mengenal `{i}`/`{b}`.
18. **Panduan gaya yang salah menghasilkan kesalahan sistematis.** Panduan yang keliru menyebut bab campuran sebagai “orang ketiga” membuat penerjemah mengganti “Around us… I surmised” menjadi “Di sekitar mereka… dugaan Arlen”. Semua pemeriksaan bentuk tetap lulus; hanya `check_pov.py` atau audit makna yang menangkapnya.
