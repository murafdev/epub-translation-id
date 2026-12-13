#!/usr/bin/env python3
"""End-to-end smoke test for the epub-translation-id scripts.

Creates a tiny synthetic EPUB (no copyrighted content), runs the full pipeline,
and asserts image preservation, TOC translation, cover fallback, validation,
and chapter extraction.
"""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
PY = sys.executable


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_fixture(base):
    src = base / "fixture-src"
    write(src / "mimetype", "application/epub+zip")
    write(src / "META-INF/container.xml", """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
""")
    write(src / "OEBPS/content.opf", """<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="BookId">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:title>Mini Book</dc:title>
    <dc:language>en</dc:language>
    <dc:identifier id="BookId">urn:uuid:mini</dc:identifier>
  </metadata>
  <manifest>
    <item id="cover" href="Text/CoverPage.html" media-type="application/xhtml+xml"/>
    <item id="toc" href="Text/TableOfContents.html" media-type="application/xhtml+xml"/>
    <item id="ch1" href="Text/chapter1.html" media-type="application/xhtml+xml"/>
    <item id="ch2" href="Text/chapter2.html" media-type="application/xhtml+xml"/>
    <item id="ch3" href="Text/chapter3.html" media-type="application/xhtml+xml"/>
    <item id="extra" href="Text/extra.html" media-type="application/xhtml+xml"/>
    <item id="about" href="Text/about.html" media-type="application/xhtml+xml"/>
    <item id="jln" href="Text/jln.html" media-type="application/xhtml+xml"/>
    <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>
    <item id="css" href="Styles/styles.css" media-type="text/css"/>
    <item id="coverimg" href="Images/cover.jpg" media-type="image/jpeg"/>
    <item id="pic" href="Images/pic.png" media-type="image/png"/>
  </manifest>
  <spine toc="ncx">
    <itemref idref="cover"/>
    <itemref idref="toc"/>
    <itemref idref="ch1"/>
    <itemref idref="ch2"/>
    <itemref idref="ch3"/>
    <itemref idref="extra"/>
    <itemref idref="about"/>
    <itemref idref="jln"/>
  </spine>
  <guide>
    <reference type="cover" title="Cover" href="Text/CoverPage.html"/>
    <reference type="toc" title="Table of Contents" href="Text/TableOfContents.html"/>
  </guide>
</package>
""")
    write(src / "OEBPS/toc.ncx", """<?xml version="1.0" encoding="UTF-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head/><docTitle><text>Mini Book</text></docTitle>
  <navMap>
    <navPoint id="n1" playOrder="1"><navLabel><text>Chapter 1: Start</text></navLabel><content src="Text/chapter1.html"/></navPoint>
    <navPoint id="n2" playOrder="2"><navLabel><text>Chapter 2: End</text></navLabel><content src="Text/chapter2.html"/></navPoint>
  </navMap>
</ncx>
""")
    write(src / "OEBPS/Text/CoverPage.html", """<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:xlink="http://www.w3.org/1999/xlink">
<head><title>Cover</title></head>
<body><svg xmlns="http://www.w3.org/2000/svg" version="1.1" width="100%" height="100%">
<image xlink:href="../Images/cover.jpg" width="100%" height="100%"/>
</svg></body></html>
""")
    write(src / "OEBPS/Text/TableOfContents.html", """<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Table of Contents</title></head>
<body><h1>Table of Contents</h1>
<p><a href="chapter1.html">Chapter 1: Start</a></p>
<p><a href="chapter2.html">Chapter 2: End</a></p>
</body></html>
""")
    write(src / "OEBPS/Text/chapter1.html", """<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Chapter 1: Start</title></head>
<body>
<h1>Chapter 1: Start</h1>
<p>The morning was cold.</p>
<p><img src="../Images/pic.png" alt=""/></p>
<p>She opened the door.</p>
<p>The Moon-God watched the Storm God.</p>
<p>She was <i>very</i> <b>sure</b>.</p>
<p>***</p>
<p>Then she left.</p>
</body></html>
""")
    write(src / "OEBPS/Text/chapter2.html", """<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Chapter 2: End</title></head>
<body><h1>Chapter 2: End</h1><p>That was the end.</p></body></html>
""")
    # No visible title heading in the body: image index must still line up
    # after the generated title heading.
    write(src / "OEBPS/Text/chapter3.html", """<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Chapter 3: Extra</title></head>
<body>
<p>First part.</p>
<p><img src="../Images/pic.png" alt=""/></p>
<p>Second part.</p>
</body></html>
""")
    write(src / "OEBPS/Text/extra.html", """<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Extra Chapter: Bonus</title></head>
<body><p>Bonus scene.</p></body></html>
""")
    write(src / "OEBPS/Text/about.html", """<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><title>About the Author</title></head>
<body><h1>About the Author</h1><p>The author lives in a small town.</p></body></html>
""")
    write(src / "OEBPS/Text/jln.html", """<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml"><head><title>jln</title></head>
<body><p>Download all your Fav Light Novels from <a href="https://www.justlightnovels.com/">Just Light Novels</a></p></body></html>
""")
    write(src / "OEBPS/Styles/styles.css", "body { font-family: serif; }\n")
    (src / "OEBPS/Images").mkdir(parents=True, exist_ok=True)
    (src / "OEBPS/Images/cover.jpg").write_bytes(b"fake-jpeg-bytes")
    (src / "OEBPS/Images/pic.png").write_bytes(b"fake-png-bytes")

    epub = base / "mini.epub"
    with zipfile.ZipFile(epub, "w") as z:
        z.write(src / "mimetype", "mimetype", compress_type=zipfile.ZIP_STORED)
        for p in sorted(src.rglob("*")):
            if p.is_file() and p.name != "mimetype":
                z.write(p, p.relative_to(src).as_posix(),
                        compress_type=zipfile.ZIP_DEFLATED)
    return epub


def run(*args):
    cmd = [PY, *map(str, args)]
    print("+", " ".join(map(str, args)))
    subprocess.run(cmd, check=True)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_lines(path):
    return [line for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def make_book(base, chapters, ncx_src="Text/c1.html"):
    """Build a small EPUB from {filename: xhtml body markup with <title>}."""
    src = base / "book-src"
    write(src / "mimetype", "application/epub+zip")
    write(src / "META-INF/container.xml", """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>
""")
    items = "\n".join(
        f'<item id="c{i}" href="Text/{name}" media-type="application/xhtml+xml"/>'
        for i, name in enumerate(chapters, 1))
    refs = "\n".join(f'<itemref idref="c{i}"/>' for i in range(1, len(chapters) + 1))
    write(src / "OEBPS/content.opf", f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="B">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:title>Edge Book</dc:title><dc:language>en</dc:language>
    <dc:identifier id="B">urn:uuid:edge</dc:identifier>
  </metadata>
  <manifest>
{items}
<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>
<item id="p" href="Images/p.png" media-type="image/png"/>
<item id="o" href="Images/orn.png" media-type="image/png"/>
  </manifest>
  <spine toc="ncx">{refs}</spine>
</package>
""")
    write(src / "OEBPS/toc.ncx", f"""<?xml version="1.0" encoding="UTF-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head/><docTitle><text>Edge Book</text></docTitle>
  <navMap><navPoint id="n1" playOrder="1"><navLabel><text>One</text></navLabel>
  <content src="{ncx_src}"/></navPoint></navMap>
</ncx>
""")
    for name, markup in chapters.items():
        write(src / "OEBPS/Text" / name, f"""<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:xlink="http://www.w3.org/1999/xlink">
{markup}
</html>
""")
    (src / "OEBPS/Images").mkdir(parents=True, exist_ok=True)
    (src / "OEBPS/Images/p.png").write_bytes(b"png-p")
    (src / "OEBPS/Images/orn.png").write_bytes(b"png-o")
    epub = base / "edge.epub"
    with zipfile.ZipFile(epub, "w") as z:
        z.write(src / "mimetype", "mimetype", compress_type=zipfile.ZIP_STORED)
        for p in sorted(src.rglob("*")):
            if p.is_file() and p.name != "mimetype":
                z.write(p, p.relative_to(src).as_posix(),
                        compress_type=zipfile.ZIP_DEFLATED)
    return epub


def run_rc(*args):
    """Run a script and return (exit code, stdout)."""
    r = subprocess.run([PY, *map(str, args)], capture_output=True, text=True,
                       encoding="utf-8")
    return r.returncode, r.stdout


def copy_as_translation(work):
    """Write id/ files identical to src/ (structure-only tests)."""
    for p in (work / "src").glob("section-*.txt"):
        write(work / "id" / p.name, p.read_text(encoding="utf-8"))


def test_extraction_edge_cases():
    """Text and images outside <p>, SVG, shared <title>, nested formatting."""
    with tempfile.TemporaryDirectory(prefix="epub-skill-edge-") as td:
        base = Path(td)
        epub = make_book(base, {
            # <title> is the book title in every file (Calibre-style).
            "c1.html": """<head><title>Edge Book</title></head><body>
<h1 id="h">Chapter 1: Doors</h1>
<p>Alpha text.</p>
<div class="illus"><img src="../Images/p.png" alt=""/></div>
<ul><li>A list item.</li></ul>
<div class="letter">A letter in a div.</div>
<table><tr><td>Cell text.</td></tr></table>
<blockquote>Quoted line.</blockquote>
<p><span style="font-style: italic">Very <i>nested</i> italic</span> end.</p>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><image xlink:href="../Images/orn.png"/><text>svg label</text></svg>
<p>Omega.</p>
<img src="../Images/orn.png" alt=""/>
</body>""",
            "c2.html": """<head><title>Edge Book</title></head><body>
<h2>Chapter 2: Walls</h2><p>Second.</p></body>""",
        })
        work = base / "work"
        rc, out = run_rc(SCRIPTS / "extract_sections.py", epub, work)
        assert rc == 0, out
        meta = json.loads((work / "meta.json").read_text(encoding="utf-8"))
        titles = [s["title"] for s in meta["sections"]]
        assert titles == ["Chapter 1: Doors", "Chapter 2: Walls"], titles
        s1 = meta["sections"][0]
        lines = read_lines(work / "src" / f"section-{s1['id']}.txt")
        assert lines == [
            "Chapter 1: Doors", "Alpha text.", "A list item.",
            "A letter in a div.", "Cell text.", "Quoted line.",
            "{i}Very nested italic{/i} end.", "Omega.",
        ], lines
        assert [im["index"] for im in s1["images"]] == [2, 7, 8], s1["images"]
        assert s1["images"][0]["tag"].startswith('<div class="illus">')
        assert "<svg" in s1["images"][1]["tag"]
        assert "svg label" not in "\n".join(lines)

        copy_as_translation(work)
        out_epub = base / "out.epub"
        run(SCRIPTS / "build_epub.py", epub, work, out_epub)
        rc, report = run_rc(SCRIPTS / "validate_epub.py", epub, out_epub, work)
        assert "image references lost" not in report, report
        assert "source text missing" not in report, report
        assert rc == 0 and "issues: 0" in report, report


def test_utf16_source():
    """An EPUB 2 chapter stored as UTF-16 is extracted, built and validated."""
    with tempfile.TemporaryDirectory(prefix="epub-skill-utf16-") as td:
        base = Path(td)
        epub = make_book(base, {
            "c1.html": """<head><title>Chapter 1: Café</title></head><body>
<p>Chapter 1: Café</p>
<p>“Naïve,” she said.</p>
</body>""",
        })
        # Re-pack with the chapter encoded as UTF-16 (BOM + declaration).
        recoded = base / "utf16.epub"
        with zipfile.ZipFile(epub) as zin, zipfile.ZipFile(recoded, "w") as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename.endswith("c1.html"):
                    data = (data.decode("utf-8")
                            .replace('encoding="utf-8"', 'encoding="utf-16"')
                            .encode("utf-16"))
                zout.writestr(item, data)
        work = base / "work"
        rc, log = run_rc(SCRIPTS / "extract_sections.py", recoded, work)
        assert rc == 0 and "LOSS" not in log, log
        sid = json.loads((work / "meta.json").read_text(encoding="utf-8"))["sections"][0]["id"]
        src = (work / "src" / f"section-{sid}.txt").read_text(encoding="utf-8")
        assert "“Naïve,” she said." in src, src
        write(work / "id" / f"section-{sid}.txt", "Bab 1: Kafe\n“Naif,” katanya.\n")
        out_epub = base / "out.epub"
        rc, log = run_rc(SCRIPTS / "build_epub.py", recoded, work, out_epub)
        assert rc == 0 and "converted to UTF-8" in log, log
        with zipfile.ZipFile(out_epub) as z:
            h = z.read("OEBPS/Text/c1.html").decode("utf-8")
        assert "“Naif,” katanya." in h and 'encoding="utf-8"' in h, h
        rc, log = run_rc(SCRIPTS / "validate_epub.py", recoded, out_epub, work)
        assert rc == 0, log
        # --help is not an error.
        for name in ("build_epub.py", "extract_sections.py", "validate_epub.py"):
            assert run_rc(SCRIPTS / name, "--help")[0] == 0, name


def test_builder_in_place():
    """Translation replaces text only; tags, ids, links and images survive."""
    with tempfile.TemporaryDirectory(prefix="epub-skill-build-") as td:
        base = Path(td)
        epub = make_book(base, {
            "c1.html": """<head><title>Chapter 1: Doors</title></head><body>
<div class="wrap">
<p class="P_T" id="t"><span style="font-weight: bold">Chapter 1:<br/>Doors</span></p>
<p class="P_Prose" id="p1"><span style="font-size: 1em">He said C*ptain C*smo twice.</span></p>
<p class="P_Prose">See <a href="https://example.com/x">example.com</a> now<a id="fnref1" href="c1.html#fn1">1</a>.</p>
<p class="P_Prose">Text <span style="font-style: italic">tilted</span> here<a id="anchor-only"></a>.</p>
<p class="note" id="fn1">Note one.</p>
<p class="P_Prose"><a href="https://example.com/news">Sign up now!</a></p>
<p><img src="../Images/p.png" height="100%" style="height: 100%;" class="big" alt=""/></p>
<p><img src="../Images/orn.png" class="orn" alt="*"/></p>
</div></body>""",
        }, ncx_src="Text/c1.html#t")
        work = base / "work"
        run(SCRIPTS / "extract_sections.py", epub, work)
        sid = json.loads((work / "meta.json").read_text(encoding="utf-8"))["sections"][0]["id"]
        good = ("Bab 1: Pintu\n"
                "Dia berkata C*ptain C*smo dua kali.\n"
                "Lihat example.com sekarang1.\n"
                "Teks {i}miring{/i} di sini.\n"
                "Catatan satu.\n"
                "Daftar sekarang!\n")
        write(work / "id" / f"section-{sid}.txt", good)
        out_epub = base / "out.epub"
        rc, log = run_rc(SCRIPTS / "build_epub.py", epub, work, out_epub)
        assert rc == 0 and "WARNING" not in log, log
        assert not (work / "build").exists(), "scratch build/ left behind"
        with zipfile.ZipFile(out_epub) as z:
            h = z.read("OEBPS/Text/c1.html").decode()
        assert '<div class="wrap">' in h, h
        assert ('<p class="P_T" id="t"><span style="font-weight: bold">'
                'Bab 1:<br/>Pintu</span></p>') in h, h
        # Asterisks are text, not italics; the wrapper span is kept.
        assert ('<p class="P_Prose" id="p1"><span style="font-size: 1em">'
                'Dia berkata C*ptain C*smo dua kali.</span></p>') in h, h
        assert 'Lihat <a href="https://example.com/x">example.com</a> sekarang' in h, h
        assert '<a id="fnref1" href="c1.html#fn1">1</a>.' in h, h
        assert '<a id="anchor-only"></a>Teks <em>miring</em> di sini.' in h, h
        assert '<p class="note" id="fn1">Catatan satu.</p>' in h, h
        assert '<title>Bab 1: Pintu</title>' in h, h
        # A link that is the whole paragraph wraps the whole translation.
        assert ('<p class="P_Prose"><a href="https://example.com/news">'
                'Daftar sekarang!</a></p>') in h, h
        big = re.search(r'<img[^>]*p\.png[^>]*>', h).group(0)
        assert 'class="big"' in big and "100%" not in big.replace("width: 100%", "").replace("max-width: 100%", ""), big
        assert '<img src="../Images/orn.png" class="orn" alt="*"/>' in h, h
        rc, report = run_rc(SCRIPTS / "validate_epub.py", epub, out_epub, work)
        assert rc == 0 and "issues: 0" in report, report

        # Link text missing from the translation: warning, then validator fails.
        write(work / "id" / f"section-{sid}.txt",
              good.replace("Lihat example.com", "Lihat situsnya"))
        rc, log = run_rc(SCRIPTS / "build_epub.py", epub, work, out_epub)
        assert rc == 0 and "link text 'example.com' not found" in log, log
        rc, report = run_rc(SCRIPTS / "validate_epub.py", epub, out_epub, work)
        assert rc == 2 and "link(s) lost vs source" in report, report

        # Wrong line count or unbalanced markers: build stops, no output.
        out2 = base / "out2.epub"
        write(work / "id" / f"section-{sid}.txt", good + "Baris tambahan.\n")
        rc, log = run_rc(SCRIPTS / "build_epub.py", epub, work, out2)
        assert rc == 1 and "expected 6" in log and not out2.exists(), log
        write(work / "id" / f"section-{sid}.txt", good.replace("{/i}", ""))
        rc, log = run_rc(SCRIPTS / "build_epub.py", epub, work, out2)
        assert rc == 1 and "unbalanced" in log and not out2.exists(), log
        assert not (work / "build").exists(), "build/ left behind after failure"

        # --keep-build keeps the unpacked copy (e.g. for WeasyPrint).
        write(work / "id" / f"section-{sid}.txt", good)
        rc, log = run_rc(SCRIPTS / "build_epub.py", epub, work, out2, "--keep-build")
        assert rc == 0 and out2.exists(), log
        assert (work / "build" / "OEBPS" / "Text" / "c1.html").exists(), log


def test_validator_detects_loss():
    """Tampered output/src must fail validation even when meta.json agrees."""
    with tempfile.TemporaryDirectory(prefix="epub-skill-loss-") as td:
        base = Path(td)
        epub = make_book(base, {
            "c1.html": """<head><title>Chapter 1</title></head><body>
<h1>Chapter 1</h1>
<p>Alpha.<a href="c2.html#fn1">1</a></p>
<p><img src="../Images/p.png" alt=""/></p>
<p>Beta.</p>
</body>""",
            "c2.html": """<head><title>Chapter 2</title></head><body>
<h1>Chapter 2</h1><p id="fn1">Footnote.</p></body>""",
        }, ncx_src="Text/c2.html#fn1")
        work = base / "work"
        run(SCRIPTS / "extract_sections.py", epub, work)
        copy_as_translation(work)
        out_epub = base / "out.epub"
        run(SCRIPTS / "build_epub.py", epub, work, out_epub)

        # The in-place builder keeps the footnote link and its target id.
        rc, report = run_rc(SCRIPTS / "validate_epub.py", epub, out_epub, work)
        assert rc == 0, report
        assert "link fragments checked: 2" in report, report

        def tamper(name, pattern, repl=b""):
            out = base / f"tampered-{len(list(base.glob('tampered-*')))}.epub"
            with zipfile.ZipFile(out_epub) as zin, zipfile.ZipFile(out, "w") as zout:
                for info in zin.infolist():
                    data = zin.read(info.filename)
                    if info.filename == name:
                        data = re.sub(pattern, repl, data)
                    zout.writestr(info, data)
            return run_rc(SCRIPTS / "validate_epub.py", epub, out, work)

        # Image removed from the output while meta.json still lists it.
        rc, report = tamper("OEBPS/Text/c1.html", rb"<img\b[^>]*>")
        assert rc == 2 and "image references lost vs source" in report, report
        # Footnote link removed (text kept).
        rc, report = tamper("OEBPS/Text/c1.html", rb"<a\b[^>]*>(.*?)</a>", rb"\1")
        assert rc == 2 and "link(s) lost vs source" in report, report
        # Footnote target id removed: NCX and the link no longer resolve.
        rc, report = tamper("OEBPS/Text/c2.html", rb' id="fn1"')
        assert rc == 2 and "OEBPS/Text/c2.html#fn1" in report, report

        # A src file missing source text must be reported.
        sid = json.loads((work / "meta.json").read_text(encoding="utf-8"))["sections"][0]["id"]
        src_file = work / "src" / f"section-{sid}.txt"
        src_file.write_text(src_file.read_text(encoding="utf-8")
                            .replace("Beta.", "Gamma."), encoding="utf-8")
        rc, report = run_rc(SCRIPTS / "validate_epub.py", epub, out_epub, work)
        assert 'source text missing from' in report and '"beta"' in report, report


def test_check_pov():
    """A narrator replaced by a name or "mereka" is a strong POV flag; a
    dropped subject is only a weak flag; ku-/-ku clitics count as first person."""
    with tempfile.TemporaryDirectory(prefix="epub-skill-pov-") as td:
        work = Path(td)
        write(work / "src" / "section-0001.txt",
              "Chapter 1\n"
              "Kaela raised her sword and stared down the demon king.\n"
              "Around us, her guards were wailing as loudly as possible.\n"
              "It was part of being immortal, I surmised after a long while.\n"
              "I guess the guards had seen this happen many times before.\n"
              "I looked at the sky, and Kaela looked at me with a grin.\n")
        write(work / "id" / "section-0001.txt",
              "Bab 1\n"
              "Kaela mengangkat pedangnya dan menatap tajam raja iblis itu.\n"
              "Di sekitar mereka, para pengawalnya meratap sekeras-kerasnya.\n"
              "Itu bagian dari keabadian, begitulah dugaan Arlen setelah lama.\n"
              "Mungkin para pengawal sudah sering melihat hal ini.\n"
              "Kulihat langit, dan Kaela menatapku sambil menyeringai.\n")
        # Arlen must be a known name in the source for the strong rule.
        src = (work / "src" / "section-0001.txt").read_text(encoding="utf-8")
        write(work / "src" / "section-0001.txt", src + "Arlen sighed.\n")
        write(work / "id" / "section-0001.txt",
              (work / "id" / "section-0001.txt").read_text(encoding="utf-8")
              + "Arlen menghela napas.\n")
        rc, out = run_rc(SCRIPTS / "check_pov.py", work, "--strict")
        assert rc == 1, out
        assert "Temuan KUAT: 2" in out, out
        assert "[KUAT: “mereka” menggantikan “we/us/our”]  section-0001.txt:3" in out, out
        assert "[KUAT: nama “Arlen” menggantikan narator]  section-0001.txt:4" in out, out
        assert "POV-HILANG  section-0001.txt:5" in out, out       # weak only
        assert "section-0001.txt:6" not in out, out              # kulihat/-ku


def test_check_pronouns():
    """A he/she subject switch rendered as a bare “dia” is flagged; the same
    switch with a name is not."""
    with tempfile.TemporaryDirectory(prefix="epub-skill-pron-") as td:
        work = Path(td)
        write(work / "src" / "section-0001.txt",
              "Chapter 1\n"
              "Kaela raised her sword. Bram lowered his head.\n"
              "Kaela looked at her blade. Bram shook his head.\n"
              "Kaela sighed and she sat down. Bram frowned and he left.\n"
              "“Fine,” she said. Bram took her hand.\n"
              "“Fine,” she said. He took her hand and kissed it.\n")
        write(work / "id" / "section-0001.txt",
              "Bab 1\n"
              "Kaela mengangkat pedangnya. Bram menundukkan kepala.\n"
              "Kaela memandang bilahnya. Bram menggeleng.\n"
              "Kaela mendesah lalu duduk. Bram mengernyit lalu pergi.\n"
              "“Baiklah,” katanya. Bram mengambil tangannya.\n"
              "“Baiklah,” katanya. Dia mengambil tangannya dan menciumnya.\n")
        rc, out = run_rc(SCRIPTS / "check_pronouns.py", work)
        assert rc == 0, out                                   # warning-only
        assert "ditandai (terjemahan memakai dia/ia sebelum nama/deskriptor): 1" in out, out
        assert "section-0001.txt:6  wanita → pria" in out, out
        assert "section-0001.txt:5" not in out, out           # named: fine
        rc, _ = run_rc(SCRIPTS / "check_pronouns.py", work, "--strict")
        assert rc == 1


def test_check_literal():
    """Calques and literal idioms are flagged; normal usage is not."""
    with tempfile.TemporaryDirectory(prefix="epub-skill-lit-") as td:
        work = Path(td)
        write(work / "src" / "section-0001.txt",
              "Chapter 1\n"
              "That vibe made me nervous.\n"
              "The house where we lived was small.\n"
              "Nobody knew where he was.\n"
              "The kid was dead tired.\n"
              "It made the room seem weirdly bright.\n")
        write(work / "id" / "section-0001.txt",
              "Bab 1\n"
              "Getaran itu membuatku gugup.\n"
              "Rumah di mana kami tinggal, yang mana kecil itu, sudah tua.\n"
              "Tidak ada yang tahu di mana dia berada.\n"
              "Anak itu lelah sekali.\n"
              "Ruangan itu terasa terang aneh.\n")
        rc, out = run_rc(SCRIPTS / "check_literal.py", work)
        assert rc == 0, out                                    # warning-only
        assert "section-0001.txt:2  [vibe → getaran]" in out, out
        assert "section-0001.txt:3  [di mana (kata sambung)]" in out, out
        assert "section-0001.txt:3  [yang mana]" in out, out
        assert "section-0001.txt:4" not in out, out            # indirect question
        assert "section-0001.txt:5" not in out, out            # kid → anak is fine
        assert "section-0001.txt:6  [weirdly/oddly" in out, out
        rc, _ = run_rc(SCRIPTS / "check_literal.py", work, "--strict")
        assert rc == 1


def test_check_register():
    """Speaker rules from register.json are enforced, saya + kau is flagged,
    the listener named after “he asked” is not taken for the speaker, and
    guesses from alternating dialogue are kept apart."""
    with tempfile.TemporaryDirectory(prefix="epub-skill-reg-") as td:
        work = Path(td)
        write(work / "src" / "section-0001.txt",
              "Chapter 1\n"
              "Lorn smiled and he nodded. Lorn laughed and he waved. Lorn sat and he ate.\n"
              "“Are you sure?” Mira asked.\n"
              "“I am,” I said.\n"
              "“Then you can go,” said Doran.\n"
              "“Did you like it?” he asked, turning to Doran.\n"
              "“Please, take it,” Doran said.\n"
              "“Fine,” I said.\n"
              "“I am grateful.”\n")
        write(work / "id" / "section-0001.txt",
              "Bab 1\n"
              "Lorn tersenyum dan mengangguk. Lorn tertawa dan melambai. Lorn duduk dan makan.\n"
              "“Kau yakin?” tanya Mira.\n"
              "“Ya,” kataku.\n"
              "“Kalau begitu kau boleh pergi,” kata Doran.\n"
              "“Kau suka?” tanyanya, menoleh ke Doran.\n"
              "“Silakan, saya mohon kau terima,” kata Doran.\n"
              "“Baik,” kataku.\n"
              "“Aku berterima kasih.”\n")
        rc, out = run_rc(SCRIPTS / "check_register.py", work)
        assert rc == 0, out                                    # no rules: table + CAMPUR only
        assert "tokoh tanpa aturan): 1" in out, out
        assert "section-0001.txt:7  Doran: saya + kau" in out, out
        assert "tidak ada register.json" in out, out
        write(work / "register.json",
              '{"narrator": "Arlen", "speakers": {'
              '"Mira": {"forbid": ["kau"], "note": "aku/kamu"},'
              '"Doran": {"forbid": ["aku", "kau", "-ku", "-mu"], "note": "saya/Anda"}}}')
        rc, out = run_rc(SCRIPTS / "check_register.py", work)
        assert rc == 0, out                                    # warning-only
        assert "ATURAN register.json dilanggar: 3" in out, out
        assert "section-0001.txt:3  Mira: memakai kau (harus aku/kamu)" in out, out
        assert "section-0001.txt:5  Doran: memakai kau" in out, out
        assert "section-0001.txt:7  Doran: memakai kau" in out, out
        assert "section-0001.txt:6" not in out, out            # Lorn speaks, Doran listens
        assert "section-0001.txt:9  Doran (perkiraan: bergantian): memakai aku" in out, out
        assert ": 1\n" in out.split("penutur perkiraan")[1][:160], out
        rc, _ = run_rc(SCRIPTS / "check_register.py", work, "--strict")
        assert rc == 1


def test_qa_wrong_workdir():
    """A wrong or empty WORKDIR is an error, never a silent “0 problems”."""
    scripts = ["check_alignment.py", "check_terms.py", "check_pov.py", "qa_report.py",
               "check_pronouns.py", "check_literal.py", "check_register.py"]
    with tempfile.TemporaryDirectory(prefix="epub-skill-empty-") as td:
        for name in scripts:
            rc, _ = run_rc(SCRIPTS / name, td)
            assert rc == 2, (name, rc)
            rc, _ = run_rc(SCRIPTS / name, Path(td) / "missing")
            assert rc == 2, (name, rc)
        # Sections present but no glossary: --strict fails, plain run passes.
        work = Path(td)
        write(work / "id" / "section-0001.txt", "Judul\nTeks.\n")
        assert run_rc(SCRIPTS / "check_terms.py", work, "--strict")[0] == 2
        assert run_rc(SCRIPTS / "check_terms.py", work)[0] == 0
        # A translation file with no source is reported.
        write(work / "src" / "section-0001.txt", "Title\nText.\n")
        write(work / "id" / "section-0002.txt", "Judul\nTeks.\n")
        rc, out = run_rc(SCRIPTS / "check_alignment.py", work)
        assert rc == 1 and "ORPHAN   section-0002.txt" in out, out


def test_qa_report_structural():
    """Structural problems are counted in the total, and line numbers stay
    true to the file even when a blank line is present."""
    with tempfile.TemporaryDirectory(prefix="epub-skill-qa-") as td:
        work = Path(td)
        write(work / "src" / "section-0001.txt",
              "Chapter 1\nShe had {i}two{/i} swords.\nIs that so?\nYes.\n")
        write(work / "id" / "section-0001.txt",
              "Bab 1\nIa punya {i}dua pedang.\nBegitukah?\nYa.\n")
        rc, out = run_rc(SCRIPTS / "qa_report.py", work)
        assert rc == 0, out                                   # warning-only
        assert "{/i} 1 vs 0" in out, out
        assert "line 2: unbalanced {i}/{b} markers" in out, out
        assert "line 2: numbers" not in out, out              # no digits
        assert "structural problems: 2" in out, out
        assert "TOTAL flagged items: 2" in out, out
        rc, _ = run_rc(SCRIPTS / "qa_report.py", work, "--strict")
        assert rc == 1

        write(work / "id" / "section-0001.txt",
              "Bab 1\n\nIa punya {i}dua{/i} pedang.\nBegitukah\n")
        rc, out = run_rc(SCRIPTS / "qa_report.py", work)
        assert "blank line(s): [2]" in out, out
        assert "line count 4 vs 4" not in out, out
        # line 3 of the file is compared with line 3 of the source:
        assert "line 3: ? 1 vs 0" in out, out
        assert "structural problems: 1" in out, out

        write(work / "src" / "section-0001.txt",
              "Chapter 1\nThey called him “boss.”\nIs that so?\nYes.\n")
        write(work / "id" / "section-0001.txt",
              "Bab 1\nMereka memanggilnya ‘bos’.\nBegitukah?\nYa.\n")
        rc, out = run_rc(SCRIPTS / "qa_report.py", work)
        assert "line 2: “ 1 vs 0" in out, out                 # “…” became ‘…’
        assert "line 2: ‘ 0 vs 1" in out, out

        write(work / "src" / "section-0001.txt",
              "Chapter 1\nA FEW DAYS LATER I left.\nWE WERE THERE at dawn.\nYes.\n")
        write(work / "id" / "section-0001.txt",
              "Bab 1\nBEBERAPA HARI KEMUDIAN aku pergi.\nKami ada di sana saat fajar.\nYa.\n")
        rc, out = run_rc(SCRIPTS / "qa_report.py", work)
        assert "line 3: lead-in capitals in source, not in translation" in out, out
        assert "line 2: lead-in" not in out, out


def test_pipeline():
    with tempfile.TemporaryDirectory(prefix="epub-skill-test-") as td:
        base = Path(td)
        epub = make_fixture(base)
        work = base / "work"

        run(SCRIPTS / "extract_sections.py", epub, work)
        meta = json.loads((work / "meta.json").read_text(encoding="utf-8"))
        by_title = {s["title"]: s for s in meta["sections"]}
        assert set(by_title) == {
            "Chapter 1: Start", "Chapter 2: End", "Chapter 3: Extra",
            "Extra Chapter: Bonus", "About the Author"
        }, by_title.keys()
        ch1 = by_title["Chapter 1: Start"]
        assert len(ch1["images"]) == 1
        assert ch1["images"][0]["index"] == 2, ch1["images"]
        ch3 = by_title["Chapter 3: Extra"]
        assert len(ch3["images"]) == 1
        assert ch3["images"][0]["index"] == 2, ch3["images"]

        ids = {
            ch1["id"]: """Bab 1: Awal
Pagi itu dingin.
Dia membuka pintu.
Moon-God mengamati Dewa Badai.
Dia {i}sangat{/i} {b}yakin{/b}.
***
Lalu dia pergi.
""",
            by_title["Chapter 2: End"]["id"]: """Bab 2: Akhir
Itulah akhirnya.
""",
            by_title["Chapter 3: Extra"]["id"]: """Bab 3: Tambahan
Bagian pertama.
Bagian kedua.
""",
            by_title["Extra Chapter: Bonus"]["id"]: """Bab Ekstra: Bonus
Adegan bonus.
""",
            by_title["About the Author"]["id"]: """Tentang Penulis
Penulis tinggal di kota kecil.
""",
        }
        for sid, text in ids.items():
            write(work / "id" / f"section-{sid}.txt", text)

        write(work / "metadata.json", json.dumps({
            "title": "Mini Book (Edisi Indonesia)",
            "creator": "Tester",
            "identifier": "urn:uuid:mini-id",
        }))
        write(work / "auxiliary.json", json.dumps({
            "Mini Book": "Mini Book (Edisi Indonesia)",
        }))
        write(work / "glossary.json", json.dumps({
            "keep": ["Moon-God"],
            "translate": {
                "Storm God": "Dewa Badai",
                "Sword Saint": "Santo Pedang",
            },
        }))
        write(base / "fixes.json", json.dumps([{
            "section": ch1["id"],
            "line": 2,
            "old": "Pagi itu dingin.",
            "new": "Pagi itu sangat dingin.",
            "reason": "test targeted fix",
        }]))
        run(SCRIPTS / "apply_fixes.py", work, base / "fixes.json")
        assert len(read_lines(work / "id" / f"section-{ch1['id']}.txt")) == 7
        assert "Pagi itu sangat dingin." in (
            work / "id" / f"section-{ch1['id']}.txt").read_text(encoding="utf-8")

        run(SCRIPTS / "check_alignment.py", work)
        assert "0 problem(s)" in (work / "alignment.txt").read_text(encoding="utf-8")
        run(SCRIPTS / "qa_report.py", work)
        assert "TOTAL flagged items: 0" in (work / "qa-report.txt").read_text(encoding="utf-8")
        run(SCRIPTS / "check_terms.py", work, "--strict")
        assert "TOTAL warnings: 0" in (work / "term-consistency.txt").read_text(encoding="utf-8")

        out = base / "out.epub"
        run(SCRIPTS / "build_epub.py", epub, work, out)
        run(SCRIPTS / "validate_epub.py", epub, out, work)
        report = (work / "validation.txt").read_text(encoding="utf-8")
        assert "issues: 0" in report, report
        assert "image positions checked: 2" in report, report

        # Images must be byte-identical.
        with zipfile.ZipFile(epub) as src, zipfile.ZipFile(out) as dst:
            for name in ("OEBPS/Images/cover.jpg", "OEBPS/Images/pic.png"):
                assert src.read(name) == dst.read(name), name
            cover = dst.read("OEBPS/Text/CoverPage.html").decode()
            assert "<img" in cover
            assert "Sampul" in cover
            toc = dst.read("OEBPS/Text/TableOfContents.html").decode()
            assert "Bab 1: Awal" in toc and "Bab 2: Akhir" in toc
            jln = dst.read("OEBPS/Text/jln.html").decode()
            assert "Unduh semua novel ringan favoritmu dari" in jln
            ch1_html = dst.read("OEBPS/Text/chapter1.html").decode()
            assert "<em>sangat</em>" in ch1_html
            assert "<strong>yakin</strong>" in ch1_html
            opf = dst.read("OEBPS/content.opf").decode()
            assert "<dc:language>id</dc:language>" in opf
            assert 'title="Sampul"' in opf and 'title="Daftar Isi"' in opf
            assert 'title="Cover"' not in opf and 'title="Table of Contents"' not in opf
            assert "<dc:title>Mini Book (Edisi Indonesia)</dc:title>" in opf
            ncx = dst.read("OEBPS/toc.ncx").decode()
            assert ("<docTitle><text>Mini Book (Edisi Indonesia)</text></docTitle>"
                    in ncx)
            assert "(Edisi Indonesia) (Edisi Indonesia)" not in ncx

        chapters = base / "chapters"
        run(SCRIPTS / "extract_chapters.py", out, work, chapters)
        bab1 = (chapters / "bab-01.txt").read_text(encoding="utf-8")
        assert bab1.startswith("Bab 1: Awal\n\nPagi itu sangat dingin.")
        assert "Perkiraan durasi TTS" not in bab1
        assert "\n\n***\n\n" in bab1
        assert "Dia sangat yakin." in bab1
        assert (chapters / "bab-02.txt").exists()
        bab3 = (chapters / "bab-03.txt").read_text(encoding="utf-8")
        assert bab3.startswith("Bab 3: Tambahan\n\nBagian pertama.")
        assert "Perkiraan durasi TTS" not in bab3
        ekstra = (chapters / "ekstra-01.txt").read_text(encoding="utf-8")
        assert ekstra.startswith("Bab Ekstra: Bonus\n\nAdegan bonus.")
        assert "Perkiraan durasi TTS" not in ekstra
        assert not (chapters / "tentang-penulis.txt").exists()
        index = (chapters / "daftar-isi.txt").read_text(encoding="utf-8")
        assert "Perkiraan durasi TTS: 140 kata/menit" in index
        assert "bab-01.txt" in index
        assert "ekstra-01.txt" in index
        assert "Total: 4 bagian" in index
        assert "chapter" not in index
        # Columns line up even when file names differ in length.
        rows = [l for l in index.splitlines() if " kata | " in l and not l.startswith("Total")]
        assert len({l.index(" | ") for l in rows}) == 1, rows

        # Custom WPM affects the index, not the chapter TXT.
        chapters_wpm = base / "chapters-wpm"
        run(SCRIPTS / "extract_chapters.py", out, work, chapters_wpm, "--wpm", "120")
        assert "Perkiraan durasi TTS: 120 kata/menit" in (
            chapters_wpm / "daftar-isi.txt").read_text(encoding="utf-8")
        assert "Perkiraan durasi TTS" not in (
            chapters_wpm / "bab-01.txt").read_text(encoding="utf-8")

        chapters_plain = base / "chapters-plain"
        run(SCRIPTS / "extract_chapters.py", out, work, chapters_plain,
            "--no-duration")
        plain = (chapters_plain / "bab-01.txt").read_text(encoding="utf-8")
        assert plain.startswith("Bab 1: Awal\n\nPagi itu sangat dingin.")
        assert "Perkiraan durasi TTS" not in (
            chapters_plain / "daftar-isi.txt").read_text(encoding="utf-8")

        # Without meta.json, the same story chapters must be found.
        chapters2 = base / "chapters2"
        run(SCRIPTS / "extract_chapters.py", out, chapters2)
        assert (chapters2 / "bab-01.txt").exists()
        assert (chapters2 / "bab-02.txt").exists()
        assert (chapters2 / "bab-03.txt").exists()
        assert (chapters2 / "ekstra-01.txt").exists()

        run(SCRIPTS / "final_check.py", epub, out,
            "--workdir", work, "--chapters", chapters)
        final = (work / "final-check.txt").read_text(encoding="utf-8")
        assert "PASS  image hashes identical" in final
        assert "PASS  NCX docTitle matches OPF" in final

        print("OK: synthetic EPUB pipeline passed")


def main():
    test_pipeline()
    test_extraction_edge_cases()
    print("OK: extraction edge cases passed")
    test_builder_in_place()
    print("OK: in-place builder passed")
    test_validator_detects_loss()
    print("OK: validator loss detection passed")
    test_check_pov()
    print("OK: POV check passed")
    test_qa_report_structural()
    print("OK: qa_report structural counting passed")
    test_check_pronouns()
    print("OK: pronoun switch check passed")
    test_check_literal()
    print("OK: literal translation check passed")
    test_check_register()
    print("OK: register check passed")
    test_qa_wrong_workdir()
    print("OK: wrong workdir is an error")
    test_utf16_source()
    print("OK: UTF-16 source EPUB")


if __name__ == "__main__":
    main()
