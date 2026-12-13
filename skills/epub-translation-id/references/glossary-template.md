# Glosarium — Templat

**<Judul Buku> — Edisi Indonesia**

Ganti semua teks dalam `<...>`. Dokumen ini adalah sumber keputusan manusia; mesin membaca `work/glossary.json`.

## Cara pakai

| Kolom | Arti |
|---|---|
| **Sumber** | Istilah asli edisi Inggris. |
| **Dipakai** | Padanan di EPUB/TXT. |
| **Keputusan** | `✅ TETAP`, `☐ Tetap / ☐ Terjemahkan`, atau `✅ final`. |
| **Dependensi** | Istilah turunan yang ikut berubah. |

- Nama diri tidak diinfleksikan (`-nya`, `-ku`, `-mu`).
- Jika keputusan berubah, perbarui `work/glossary.json` dan istilah turunannya.

## 1. Keputusan final

| Sumber | Dipakai | Status | Catatan |
|---|---|---|---|
| `<ProperName>` | `<ProperName>` | ✅ TETAP | Jangan diterjemahkan. |
| `<term>` | `<target>` | ✅ final | `<catatan>` |

## 2. Lembar keputusan gelar/judul

> Ganti `☐` menjadi `☑` pada pilihan yang diinginkan.

### A. Dewa / kekuatan tertinggi

| No | Sumber | Dipakai sekarang | Keputusan | Dependensi |
|---:|---|---|---|---|
| 1 | `<Source God>` | `<Target>` | ☐ Tetap ☐ Terjemahkan | `<istilah turunan>` |
| 2 | `<Source God>` | `<Target>` | ☐ Tetap ☐ Terjemahkan | `<istilah turunan>` |

### B. Raja/ratu/penguasa

| No | Sumber | Dipakai sekarang | Keputusan | Dependensi |
|---:|---|---|---|---|
| 3 | `<Source King>` | `<Target>` | ☐ Tetap ☐ Terjemahkan | `<istilah turunan>` |
| 4 | `<Source King>` | `<Target>` | ☐ Tetap ☐ Terjemahkan | `<istilah turunan>` |

### C. Gelar tempur/aliran

| No | Sumber | Dipakai sekarang | Keputusan | Dependensi |
|---:|---|---|---|---|
| 5 | `<Source Rank>` | `<Target>` | ☐ Tetap ☐ Terjemahkan | `<istilah turunan>` |
| 6 | `<Source Style>` | `<Target>` | ☐ Tetap ☐ Terjemahkan | `<istilah turunan>` |

### D. Kelompok/formasi

| No | Sumber | Dipakai sekarang | Keputusan | Dependensi |
|---:|---|---|---|---|
| 7 | `<Source Group>` | `<Target>` | ☐ Tetap ☐ Terjemahkan | `<istilah turunan>` |
| 8 | `<Source Group>` | `<Target>` | ☐ Tetap ☐ Terjemahkan | `<istilah turunan>` |

## 3. Nama tokoh — wajib tetap

| Sumber | Dipakai | Catatan |
|---|---|---|
| `<Name>` | `<Name>` | `<peran>` |
| `<Name>` | `<Name>` | `<peran>` |

## 4. Tempat/negeri

| Sumber | Dipakai | Catatan |
|---|---|---|
| `<Place>` | `<Place>` | — |
| `<Place>` | `<Target Place>` | — |

## 5. Gelar/sapaan

| Sumber | Dipakai |
|---|---|
| `<Title Name>` | `<Target Title>` |
| `<Honorific>` | `<Target Honorific>` |

## 6. Istilah khusus

| Sumber | Dipakai | Catatan |
|---|---|---|
| `<Term>` | `<Target>` | — |
| `<Term>` | `<Target>` | — |

## 7. Ungkapan/idiom

| Sumber | Dipakai |
|---|---|
| `<Idiom>` | `<Padanan>` |

## 8. Onomatope/seruan

| Sumber | Dipakai |
|---|---|
| `<Sound>` | `<Padanan>` |

## 9. Judul bab

| Sumber | Dipakai |
|---|---|
| `<Chapter 1: ...>` | `<Bab 1: ...>` |

## 10. Catatan konsistensi

- `<Nama diri>` selalu `<bentuk tetap>`; jangan `<bentuk salah>`.
- `<Istilah>` = `<target>`; jangan `<varian>`.
- Jika gelar dipilih **Tetap**, ubah juga istilah turunan di kolom Dependensi.
- Perbarui `work/glossary.json` setiap kali dokumen ini berubah.
