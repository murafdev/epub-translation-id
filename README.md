# epub-translation-id

[![test](https://github.com/murafdev/epub-translation-id/actions/workflows/test.yml/badge.svg)](https://github.com/murafdev/epub-translation-id/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/murafdev/epub-translation-id)](https://github.com/murafdev/epub-translation-id/releases)

Agent Skill untuk menerjemahkan EPUB / light novel ke bahasa Indonesia. Gambar, posisi paragraf, dan struktur EPUB tetap utuh, dan hasilnya diperiksa otomatis sebelum jadi.

Bisa dipakai di Claude Code, OpenCode, Codex, Cursor, Gemini CLI, dan agent lain yang mendukung Agent Skills.

## Instalasi

```bash
npx skills add murafdev/epub-translation-id -g -y
```

Selesai. Agent yang terpasang di komputermu dideteksi otomatis. Buka sesi baru agar skill terbaca.

<details>
<summary>Tanpa Node.js / npx</summary>

```bash
git clone https://github.com/murafdev/epub-translation-id.git
cd epub-translation-id
./install.sh
```

`install.sh` juga mendeteksi agent otomatis. Opsi lain: `./install.sh --help`.
</details>

Update: `npx skills update epub-translation-id` · Hapus: `npx skills remove epub-translation-id -g`

## Cara pakai

Kirim EPUB ke agent, lalu minta:

> Terjemahkan EPUB ini ke bahasa Indonesia dengan skill epub-translation-id.

Hasilnya:
- `buku-ID.epub`: EPUB terjemahan dengan semua gambar di tempat aslinya;
- `chapters/`: satu file TXT per bab, ditambah `daftar-isi.txt` berisi estimasi durasi TTS;
- laporan validasi dan QA sebagai bukti.

Butuh Python 3.8+. Alur manual tanpa agent ada di [INSTRUCTIONS.md](INSTRUCTIONS.md).

## Yang dijaga skill ini

- **Struktur:** satu paragraf sumber = satu paragraf terjemahan. Gambar, link, class, dan scene break tidak bergeser.
- **Validasi terhadap EPUB sumber:** hash gambar, link, kelengkapan teks, XML/OPF/NCX, dan sisa bahasa Inggris.
- **Kualitas bahasa:** glosarium istilah, sudut pandang narasi, pergantian dia/ia, terjemahan terlalu harfiah, dan register dialog per tokoh (aku/saya/kau/Anda).
- **Audit berulang** sampai tidak ada kesalahan makna, dengan catatan sebelum → sesudah.

Riwayat perubahan: [CHANGELOG.md](CHANGELOG.md).

## English

An Agent Skill that translates EPUB light novels into Indonesian while keeping images, paragraph alignment, and EPUB structure intact, with automated validation and QA reports. Install with `npx skills add murafdev/epub-translation-id -g -y`, then ask your agent to translate an EPUB with `epub-translation-id`.

## Lisensi

MIT. Terjemahkan hanya karya yang kamu punya haknya; skill ini tidak membuka DRM.
