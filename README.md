# epub-translation-id

[![test](https://github.com/murafdev/epub-translation-id/actions/workflows/test.yml/badge.svg)](https://github.com/murafdev/epub-translation-id/actions/workflows/test.yml)

Agent Skill for translating EPUB / light novels into Indonesian while preserving images, paragraph alignment, and EPUB structure.

Works with OpenCode, Claude Code, Codex, Cursor, Gemini CLI, and other Agent Skills hosts.

## Install

**Copy this to your agent:**

```text
Install the `epub-translation-id` Agent Skill from https://github.com/murafdev/epub-translation-id with `npx skills add murafdev/epub-translation-id --skill epub-translation-id -g -a <your-agent> --copy -y`, choosing the correct agent flag (`claude-code`, `opencode`, `codex`, `cursor`, or `gemini-cli`), then verify it appears in your skill list.
```

### Manual install

Clone the repo and copy the skill to your host directory:

```bash
git clone https://github.com/murafdev/epub-translation-id.git
cd epub-translation-id

# Choose one:
DEST="$HOME/.config/opencode/skills"   # OpenCode
# DEST="$HOME/.claude/skills"          # Claude Code
# DEST="$HOME/.agents/skills"          # Codex / universal
# DEST="$HOME/.cursor/skills"          # Cursor
# DEST="$HOME/.gemini/skills"          # Gemini CLI

mkdir -p "$DEST"
cp -R skills/epub-translation-id "$DEST/"
```

For project scope, use `.opencode/skills`, `.claude/skills`, `.agents/skills`, or `.gemini/skills` in your repository.

## Features

- Paragraph-aligned translation with paragraph-count validation.
- All images preserved byte-identical; inline images reinserted at the correct paragraph.
- Responsive images and SVG cover fallback.
- Context, sentence, and independent chapter audits.
- In-place builder: block tags, classes, ids, links, images, and SVG stay exactly where they were.
- EPUB validation against the source EPUB: XML/OPF/NCX, manifest/spine, image hashes/positions, links and `#id` fragments, text completeness, and leftover English.
- Glossary gate (`glossary.json`: keep / translate / forbidden).
- QA reports: alignment, POV, pronoun switches, overly literal phrasing, per-character dialogue register, punctuation and number drift.
- Line-level fix tool with dry run and an audit log.
- Clean chapter TXT export; TTS duration only in `daftar-isi.txt`.

See [CHANGELOG.md](CHANGELOG.md).

## Usage

Ask your agent:

> Use `epub-translation-id` to translate this EPUB into Indonesian. Preserve every image and paragraph position, audit the translation, build and validate the EPUB, then extract chapters to TXT.

Manual workflow: [INSTRUCTIONS.md](INSTRUCTIONS.md).

## Structure

```text
README.md
INSTRUCTIONS.md
skills/epub-translation-id/
  SKILL.md
  agents/openai.yaml
  references/
  scripts/
  tests/
```

## License

MIT. See [LICENSE](LICENSE).

---

## Bahasa Indonesia

Agent Skill untuk menerjemahkan EPUB / light novel ke bahasa Indonesia tanpa merusak gambar, posisi paragraf, dan struktur EPUB.

Mendukung OpenCode, Claude Code, Codex, Cursor, Gemini CLI, dan host Agent Skills lain.

**Instalasi:** lihat bagian [Install](#install).

### Fitur

- Terjemahan selaras paragraf dengan validasi jumlah paragraf.
- Semua gambar dipertahankan identik; gambar inline dikembalikan ke posisi yang benar.
- Gambar responsif dan fallback cover SVG.
- Audit konteks, kalimat, dan chapter independen.
- Builder in-place: tag blok, class, id, link, gambar, dan SVG tetap di tempatnya.
- Validasi EPUB terhadap EPUB sumber: XML/OPF/NCX, manifest/spine, hash/posisi gambar, link dan fragmen `#id`, kelengkapan teks, dan sisa bahasa Inggris.
- Gate glosarium (`glossary.json`: keep / translate / forbidden).
- Laporan QA: keselarasan, POV, pergantian pronomina, terjemahan terlalu harfiah, register dialog per tokoh, serta pergeseran tanda baca dan angka.
- Alat perbaikan per baris dengan dry run dan log audit.
- TXT chapter bersih; durasi TTS hanya di `daftar-isi.txt`.

Lihat [CHANGELOG.md](CHANGELOG.md).

### Cara pakai

Minta agent:

> Gunakan `epub-translation-id` untuk menerjemahkan EPUB ini ke bahasa Indonesia. Pertahankan semua gambar dan posisi paragraf, audit terjemahan, bangun dan validasi EPUB, lalu ekstrak chapter ke TXT.

Alur manual: [INSTRUCTIONS.md](INSTRUCTIONS.md).

### Lisensi

MIT. Lihat [LICENSE](LICENSE).
