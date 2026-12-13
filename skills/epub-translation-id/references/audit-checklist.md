# Checklist Audit Terjemahan

Gunakan checklist ini setelah draf pertama selesai. Audit dilakukan per kelompok chapter, bukan hanya sekali di akhir.

## A. Audit paragraf

Untuk setiap paragraf:
- [ ] Subjek dan objek benar.
- [ ] Pronomina “dia/ia/mereka” merujuk pada orang yang sama dengan sumber.
- [ ] Negasi tidak terbalik (tidak/bukan/belum/tanpa).
- [ ] Modalitas benar: harus, perlu, bisa, mungkin, pasti, seharusnya.
- [ ] Sebab-akibat benar: karena, sehingga, jadi, lalu.
- [ ] Tidak ada informasi yang hilang atau ditambahkan.
- [ ] Idiom diterjemahkan sesuai maksud, bukan kata per kata.
- [ ] Nama, gelar, angka, dan tempat tidak berubah.
- [ ] Dialog tetap milik penutur yang benar.

## B. Audit kalimat

- [ ] Pecah kalimat sumber dan terjemahan; bandingkan jumlah klausa utama.
- [ ] Pertanyaan tetap pertanyaan; perintah tetap perintah; ejekan tetap ejekan.
- [ ] “If anything” → malah/sebaliknya, bukan “kalau ada”.
- [ ] “If nothing else” → setidaknya.
- [ ] “Must have” → pasti, bukan mungkin.
- [ ] “Would I?” → apakah aku akan melakukannya, bukan haruskah.
- [ ] “Getting the boot” → diusir, bukan ditendang.
- [ ] “Settle the score” → menyelesaikan perhitungan lama.
- [ ] “Make good on an investment” → mendapatkan imbal hasil.
- [ ] “Talked myself up” → membanggakan diri.
- [ ] “You do!” → kau memang …, bukan sekadar hinaan.
- [ ] “Mid-thirties” → pertengahan tiga puluhan.
- [ ] “One another again” → bertemu lagi, bukan saling menguntungkan.
- [ ] “Never see one another again” tidak diterjemahkan menjadi “tidak saling menguntungkan”.

## B1. Pronomina dan gender

- [ ] Setiap “dia/ia” punya anteseden jelas dalam 1–2 kalimat.
- [ ] Jika ada lebih dari satu karakter, gunakan nama/deskriptor, bukan rangkaian “dia”.
- [ ] “he/she” tidak dipaksa menjadi gender yang tidak ada di sumber.
- [ ] “-nya” yang ambigu diganti nama atau frasa yang jelas.
- [ ] Atribusi dialog jelas penuturnya.
- [ ] Setiap temuan `check_pronouns.py` sudah dibaca bersama kalimat sebelumnya. Pola paling rawan: kalimat sebelumnya bersubjek tokoh A, kalimat berikutnya di sumber berganti ke tokoh B lewat “he/she”, terjemahan menulis “Dia …”.
- [ ] Pergantian tokoh di tengah kalimat (tidak terdeteksi script): “serangan **Kaela** tidak berpengaruh, jadi **dia** tidak perlu bertahan” → “jadi **pria itu** …”.

## B2. Sudut pandang (POV)

- [ ] `check_pov.py --strict` tanpa temuan KUAT; temuan lemah sudah ditinjau.
- [ ] Tabel POV per section cocok dengan panduan gaya. Jika berbeda, **sumber yang benar**: perbaiki panduannya, lalu audit bab terkait.
- [ ] Narator “I/we/us” tidak diganti nama tokoh atau “mereka”; “aku/kami” tetap ada di narasi orang pertama.
- [ ] Peralihan POV di tengah bab (orang ketiga → narator “aku”, atau sebaliknya) dipertahankan persis di baris yang sama dengan sumber.
- [ ] Narasi orang ketiga tidak tiba-tiba memakai “aku” (kecuali di dialog atau `{i}pikiran{/i}`).

## B3. Register dialog per tokoh

- [ ] Panduan gaya punya tabel register untuk tokoh utama **dan** tokoh pendukung yang sering bicara (aku/kau, aku/kamu, saya/Anda). Yang belum diputuskan ditanyakan, jangan ditebak.
- [ ] Register yang sudah diputuskan dicatat di `WORK/register.json`, lalu `check_register.py` dijalankan; temuan ATURAN dan CAMPUR sudah dibaca terhadap sumber (penuturnya benar?).
- [ ] Tidak ada ucapan yang mencampur “saya” dengan “aku/-ku/ku-” (“Maksudku, saya …”), dan “saya + kau/-mu” hanya dipakai tokoh yang memang diputuskan begitu (“saya juga kakakmu. Maukah kau …” salah untuk Doran).
- [ ] Sapaan konsisten per hubungan, bukan per kata Inggris: “my master” untuk majikan (Varek) = “tuan(ku)”, untuk guru (Mira, Rhea) = “Guru”; “the boss” yang menunjuk satu orang tertentu ditulis kapital (“Bos”) di seluruh buku.
- [ ] Saat mengganti register, ubah semua bentuknya: kau → Anda, -mu → “… Anda” (untukmu → untuk Anda, kakakmu → kakak Anda), aku/-ku → saya (padaku → kepada saya, Kuharap → Saya harap, kusiapkan → saya siapkan), kau → kamu (bentuk -mu tetap).
- [ ] Hanya bagian kutipan milik tokoh itu yang diubah; kutipan tokoh lain di baris yang sama dibiarkan.
- [ ] Sapaan kepada orang tua tidak memakai “kau/kamu”: “Bu, kau membuatku malu” → “Ibu membuatku malu”.
- [ ] Tabel di `register-report.txt` dibaca sekilas: tokoh yang angkanya bercampur (mis. saya 5, kau 9) perlu keputusan, bukan perbaikan diam-diam.

## C. Audit nama dan istilah

Buat daftar istilah tetap untuk buku yang sedang diterjemahkan. Contoh kategori (sesuaikan dengan dunia dan gaya buku):

| Sumber | Terjemahan | Catatan |
|---|---|---|
| demon | iblis | konsisten di seluruh buku |
| beastfolk | beastfolk | pertahankan istilah |
| magic armor | armor sihir | |
| mercenary band | kelompok tentara bayaran | |
| church | gereja | |
| holy country | negara suci | |
| temple knights | ksatria kuil | |
| blessed child | anak terberkati | |
| nama tempat | tetap | jangan diterjemahkan tanpa alasan |
| nama tokoh | tetap | jangan diterjemahkan tanpa alasan |

Jangan memaksakan istilah dari buku lain. Periksa variasi ejaan nama tokoh/tempat: buat daftar sendiri dan pastikan satu nama hanya punya satu ejaan.

## C1. Glosarium dan nama diri

- [ ] `work/glossary.json` ada dan sinkron dengan `docs/GLOSSARY.md`.
- [ ] Istilah `keep` muncul sesuai ejaan sumber.
- [ ] Nama diri tidak diberi `-nya`/`-ku`/`-mu` secara langsung; jika perlu, pakai tanda hubung sesuai EYD V (`Mira-ku`, bukan `Miraku`).
- [ ] Istilah `translate` tidak menyisakan sumber lama dan targetnya muncul.
- [ ] Istilah `forbidden` tidak muncul.
- [ ] Keputusan gelar/judul dicatat, termasuk istilah turunannya.
- [ ] Perubahan istilah sudah melalui audit target semua baris terdampak.
- [ ] `check_terms.py --strict` tidak melaporkan warning.

## C2. Terlalu harfiah

Jalankan `check_literal.py`, lalu baca tiap temuan. Script hanya mengenal daftarnya; saat membaca, cari juga pola di bawah.

**Kiasan → makna dasar** (cek sumbernya; jika kiasan, cari padanan maknanya):

| Sumber | Harfiah (hindari) | Padanan |
|---|---|---|
| vibe(s) | getaran | kesan, suasana, aura |
| looking sunny (orang) | tampak cerah | berseri-seri, ceria |
| scored a headshot | mencetak tembakan di kepala | kena telak, tepat sasaran |
| made a face that said … | membuat wajah yang mengatakan | raut wajahnya jelas berkata … |
| imagination ran wild | imajinasi berkeliaran liar | imajinasi melayang ke mana-mana |
| weirdly bright | terang aneh | silau secara janggal, anehnya terang |
| a cool metallic clang | bunyi logam dingin | bunyi logam yang nyaring |
| vows made in a storm… | sumpah saat badai… | janji saat genting cepat terlupakan… |
| break the ice / out of the blue / kill time | es / biru / membunuh waktu | mencairkan suasana / tiba-tiba / mengisi waktu |

**Struktur salinan Inggris:**

| Kaku | Wajar |
|---|---|
| tempat **di mana** aku bisa melihat | tempat aku bisa melihat |
| rumah **yang mana** kecil | rumah yang kecil |
| tidak bisa menahan diri untuk tidak merasa tegang | mau tak mau merasa tegang |
| Tidak ada cara membedakan mereka. | Mustahil membedakan mereka. |
| **Itu adalah** kuda-kuda Aliran Dewa Utara. | **Itulah** kuda-kuda Aliran Dewa Utara. |
| Dia **adalah** kuat. | Dia kuat. |
| jatuh tertidur / mengambil tempat | tertidur / berlangsung |
| menggelengkan kepalanya | menggeleng |
| memberinya tatapan tajam | menatapnya tajam |

- [ ] `check_literal.py` sudah dijalankan; temuan KIASAN dan KAKU sudah dibaca terhadap sumber.
- [ ] Paragraf yang punya satu temuan dibaca utuh: kalimat harfiah sering berkelompok (di buku uji, satu paragraf punya tiga).
- [ ] “di mana” sebagai pertanyaan tak langsung (“tidak tahu di mana dia”) dibiarkan; itu wajar.

## D. Audit teknis

- [ ] Jumlah baris `src` = jumlah baris `id` untuk setiap section.
- [ ] Penanda `{i}...{/i}` dan `{b}...{/b}` tidak hilang atau berubah pasangan.
- [ ] Italic: jumlah span `{i}` per baris sama dengan sumber; penekanan satu kata jatuh pada padanan yang memikul makna (“What {i}were{/i} you talking about?” → “Apa yang {i}tadi{/i} kau bicarakan?”), bukan diperlebar ke seluruh frasa. Keanehan penanda di sumber (span berisi tanda baca saja, `{i} {/i}`) ikut dipertahankan.
- [ ] Pembuka bab/bagian yang di sumber berhuruf kapital (“WE WERE IN THE Gaslow Territory”) juga dibuka dengan kapital di terjemahan, sepanjang padanannya (“KAMI BERADA DI Wilayah Gaslow”).
- [ ] Petik mengikuti sumber: “…” untuk ucapan, kutipan dalam pikiran, dan istilah di narasi; ‘…’ hanya untuk kutipan dalam kutipan. Penekanan yang di sumber hanya miring tidak diberi petik tambahan. (`qa_report.py` membandingkan jumlah “ dan ‘ per baris.)
- [ ] Angka dan bilangan: semua angka sumber terbawa (digit maupun kata, termasuk “all three” → “ketiganya/bertiga”); satuan sumber (metrik) dipertahankan; nama perang ber-ordinal ditulis kapital (Perang Manusia-Iblis Pertama, Perang Iblis Besar Pertama).
- [ ] Jumlah `<img>` di XHTML final = sumber.
- [ ] Setiap gambar inline berada di indeks paragraf yang benar (dicek validator).
- [ ] Hash gambar final = hash asli.
- [ ] Tidak ada gambar yang masih memakai `height:100%`.
- [ ] Semua XHTML/XML valid.
- [ ] Semua link internal ada.
- [ ] `mimetype` adalah entri pertama dan tidak dikompresi.
- [ ] Cover tampil (bukan SVG kosong).
- [ ] Tidak ada gambar yang hanya ada di folder tetapi tidak direferensikan.
- [ ] `validate_epub.py` keluar dengan kode 0 dan `validation.txt` tidak berisi issue.
- [ ] TOC/NCX memakai judul terjemahan.
- [ ] `docTitle` NCX sama dengan `dc:title` dan tidak terduplikasi.
- [ ] Label halaman gambar (Color Inserts, Title Page, Copyrights, Character Design) sudah diterjemahkan.
- [ ] “Extra Chapter” menjadi `ekstra-XX.txt`, bukan selingan/slug.
- [ ] `final_check.py` lolos.

## E. Audit akhir

- [ ] Tidak ada sisa kata fungsi Inggris yang tidak disengaja.
- [ ] About the Author, Newsletter, afterword, dan halaman teks tambahan sudah diterjemahkan.
- [ ] Halaman promosi/watermark sudah diterjemahkan lewat `auxiliary.json` atau padanan bawaan.
- [ ] Tidak ada paragraf kosong atau duplikat yang tidak berasal dari sumber.
- [ ] Tidak ada scene break yang hilang.
- [ ] Nama tokoh tanpa varian ejaan; salah ketik sumber (mis. Oersted) dinormalkan ke ejaan glosarium. Julukan “X the Y” / “X of the Y” → “X si Y” seragam. Nama yang disisipkan menggantikan he/she dicek ke konteks EN.
- [ ] Jumlah chapter dan judul sesuai.
- [ ] Judul bab sama persis di: baris judul `id/`, NCX navPoint, `<title>` tiap XHTML, tautan di halaman Daftar Isi, baris pertama TXT, dan `daftar-isi.txt`.
- [ ] `<guide><reference title>` di OPF ikut diterjemahkan (Sampul, Daftar Isi); `build_epub.py` melakukannya dengan label yang sama dengan NCX.
- [ ] File TXT per chapter bisa dibuka dan berisi teks lengkap.
- [ ] Perkiraan durasi TTS hanya ada di `daftar-isi.txt`, bukan di TXT chapter.
- [ ] Total durasi di `daftar-isi.txt` masuk akal untuk kecepatan `--wpm` yang dipakai.
- [ ] Laporan validasi, alignment, QA, terms, dan final-check ditulis.
- [ ] Backup versi sebelumnya disimpan jika ada perubahan besar.

## F. Checklist ringkas gambar dan bahasa

### Gambar

- [ ] Semua file gambar asli ada di EPUB final.
- [ ] Hash setiap gambar sama dengan asli.
- [ ] Jumlah `<img>` di XHTML sama dengan sumber.
- [ ] Gambar inline ada di antara paragraf yang benar, bukan hanya di folder.
- [ ] Cover tampil (bukan hanya SVG yang tidak didukung reader).
- [ ] Color insert, front matter, character design, dan logo ada.
- [ ] Tidak ada gambar yang terpotong/tersembunyi karena `height:100%` tanpa lebar.

### Bahasa

- [ ] EYD V: ejaan, tanda baca, huruf kapital, kata depan, partikel.
- [ ] Dialog memakai tanda kutip dan koma yang tepat.
- [ ] Istilah konsisten di seluruh buku.
- [ ] Nama tokoh/tempat tidak berubah-ubah.
- [ ] Nama diri tidak diinfleksikan (`-nya`, `-ku`, `-mu`).
- [ ] `work/glossary.json` dan `docs/GLOSSARY.md` sinkron.
- [ ] `check_terms.py --strict` tidak melaporkan warning.
- [ ] Tidak ada terjemahan literal yang mengubah maksud.
- [ ] Tidak ada kalimat yang hanya enak dibaca tetapi bertentangan dengan sumber.
- [ ] About the Author, Newsletter, afterword, dan halaman teks tambahan sudah diterjemahkan.
- [ ] Label TOC/NCX dan halaman gambar (Color Inserts, Title Page, dst.) sudah diterjemahkan.
- [ ] Halaman promosi/watermark tidak menyisakan kalimat Inggris (lihat `auxiliary.json`).
