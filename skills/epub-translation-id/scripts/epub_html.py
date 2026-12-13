#!/usr/bin/env python3
"""Shared XHTML helpers for the epub-translation-id scripts (stdlib only).

- extract_blocks(): walk a <body> and return one text line per block element
  plus every image (<img> or <svg>) with the text index it precedes. Any block
  element counts (p, h1-h6, div, li, td, blockquote, ...). Each line also
  carries the exact source range of its text, so build_epub.py can replace the
  text in place and keep every tag, class, id, link and image around it.
- visible_tokens()/missing_tokens(): an independent, regex-based view of the
  visible text, used to prove that nothing was lost during extraction.
- image_refs()/element_ids()/link_targets(): structural facts used by the
  validator to compare the output EPUB directly against the source EPUB.
- decode_doc(): decode an XHTML/XML file that may not be UTF-8 (EPUB 2
  allows UTF-16 and a declared encoding).
"""
import codecs
import difflib
import html
import os
import re
from collections import Counter
from urllib.parse import unquote

# Spine files that are never translated as sections. Anchored so a chapter
# named "chapter-3-the-title.html" is not skipped.
SKIP_FILE_RE = re.compile(
    r'^(toc|tableofcontents|contents|cover|coverpage|titlepage|nav|jln|copyright)\b',
    re.I)

BLOCK_TAGS = frozenset('''
    address article aside blockquote caption center dd details dialog div dl
    dt fieldset figcaption figure footer form h1 h2 h3 h4 h5 h6 header hgroup
    hr li main nav ol p pre section summary table tbody td tfoot th thead tr ul
'''.split())
HEADINGS = frozenset(('h1', 'h2', 'h3', 'h4', 'h5', 'h6'))
SKIPPED_CONTENT = ('script', 'style')
INLINE_MARK = {'i': 'i', 'em': 'i', 'b': 'b', 'strong': 'b'}
OPEN = {'i': '\x01', 'b': '\x03'}
CLOSE = {'i': '\x02', 'b': '\x04'}
DEFAULT_IMAGE_P_CLASS = 'P_TEXTBODY_CENTERALIGN_PAGEBREAK'
MARKER_RE = re.compile(r'\{/?[ib]\}')

TOKEN_RE = re.compile(
    r'<!--.*?-->|<!\[CDATA\[.*?\]\]>|<[?!][^>]*>|</?[A-Za-z][^>]*>|[^<]+|<',
    re.S)
TAG_RE = re.compile(r'<(/?)\s*([A-Za-z][\w:.-]*)(.*?)(/?)\s*>$', re.S)
ATTR_RE = re.compile(r'([\w:.-]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\')')


XML_ENCODING_RE = re.compile(rb'^\s*<\?xml[^>]*?encoding\s*=\s*["\']([A-Za-z0-9._-]+)["\']')


def decode_doc(data):
    """Decode XHTML/XML bytes: BOM first, then UTF-16 without BOM, then the
    encoding in the XML declaration, else UTF-8. Never drops text silently:
    undecodable bytes become U+FFFD, which the LOSS/validator checks will see."""
    for bom, enc in ((codecs.BOM_UTF8, 'utf-8-sig'),
                     (codecs.BOM_UTF16_LE, 'utf-16'), (codecs.BOM_UTF16_BE, 'utf-16')):
        if data.startswith(bom):
            return data.decode(enc, 'replace')
    if data[:2] == b'<\x00':
        return data.decode('utf-16-le', 'replace')
    if data[:2] == b'\x00<':
        return data.decode('utf-16-be', 'replace')
    m = XML_ENCODING_RE.match(data)
    enc = m.group(1).decode('ascii') if m else 'utf-8'
    try:
        return data.decode(enc)
    except (LookupError, UnicodeDecodeError):
        return data.decode('utf-8', 'replace')


def body_of(raw):
    """Return the inner markup of <body>, or '' when there is no body."""
    m = re.search(r'<body\b[^>]*>', raw, re.I)
    if not m:
        return ''
    end = re.search(r'</body\s*>', raw[m.end():], re.I)
    return raw[m.end():m.end() + end.start()] if end else raw[m.end():]


def plain(text):
    """Line text without {i}/{b} markers and with collapsed spaces."""
    return re.sub(r'\s+', ' ', MARKER_RE.sub('', text)).strip()


def norm(text):
    return re.sub(r'[\W_]+', '', text.lower())


def title_in_body(lines, title):
    """True when the first body line is the section title (same rule as the
    extractor uses to drop a repeated heading)."""
    return bool(lines) and bool(norm(title)) and \
        norm(plain(lines[0]['text'])) == norm(title)


def _finish(raw):
    # Empty marker pairs ("{i} {/i}") are kept on purpose: earlier versions
    # emitted them, and translations already aligned to those src files must
    # keep matching marker counts.
    text = re.sub(r'\s+', ' ', raw.replace('\xa0', ' ')).strip()
    if not re.sub(r'[\x01-\x04\s]', '', text):
        return ''
    return (text.replace('\x01', '{i}').replace('\x02', '{/i}')
            .replace('\x03', '{b}').replace('\x04', '{/b}'))


def _parse_tag(tok):
    m = TAG_RE.match(tok)
    if not m:
        return None
    closing, name, rest, selfc = m.groups()
    attrs = {}
    for a in ATTR_RE.finditer(rest):
        val = a.group(2) if a.group(2) is not None else a.group(3)
        attrs[a.group(1).lower()] = html.unescape(val)
    return bool(closing), name.lower(), attrs, bool(selfc)


def _is_kept(name, attrs):
    """Inline elements whose tag must survive translation: links and anchors."""
    return name == 'a' or 'id' in attrs


def _layout(recs, src):
    """Compute the replaceable range of one line and what must be re-emitted.

    recs are the inline records (data, inline tags, br, images) between two
    block boundaries. Returns a dict with start/end (the slice of src that the
    translation replaces), prefix (images, empty anchors: re-emitted before the
    text), kept (links with text, re-wrapped around the same text in the
    translation), suffix (tags opened/closed across the block boundary) and
    br_colon (title written as "Chapter 1:<br/>Name").
    """
    def ws(r):
        return r['kind'] == 'data' and not r['text'].strip()

    lo, hi = 0, len(recs)
    while True:
        while lo < hi and ws(recs[lo]):
            lo += 1
        while hi > lo and ws(recs[hi - 1]):
            hi -= 1
        first = recs[lo] if lo < hi else None
        # Keep a styling wrapper that encloses the whole line, e.g.
        # <span style="font-size: 1em">TEXT</span>.
        if (first and hi - lo >= 2 and first['kind'] == 'open'
                and not first['mark'] and not first['kept']):
            depth, match = 0, None
            for k in range(lo, hi):
                r = recs[k]
                if r['name'] == first['name'] and r['kind'] == 'open':
                    depth += 1
                elif r['name'] == first['name'] and r['kind'] == 'close':
                    depth -= 1
                    if depth == 0:
                        match = k
                        break
            if match == hi - 1:
                lo, hi = lo + 1, hi - 1
                continue
        break
    sel = recs[lo:hi]
    if not sel:
        return None

    stack, pairs, unmatched_close, unmatched_open = [], {}, [], []
    for k, r in enumerate(sel):
        if r['kind'] == 'open':
            stack.append(k)
        elif r['kind'] == 'close':
            for q in range(len(stack) - 1, -1, -1):
                if sel[stack[q]]['name'] == r['name']:
                    pairs[stack[q]] = k
                    unmatched_open.extend(stack[q + 1:])
                    del stack[q:]
                    break
            else:
                unmatched_close.append(k)
    unmatched_open.extend(stack)
    unmatched_open.sort()

    total = sum(len(r['text']) for r in sel if r['kind'] == 'data') or 1
    prefix, kept, covered, seen = [], [], set(), 0
    for k, r in enumerate(sel):
        if r['kind'] == 'data':
            if k not in covered:
                seen += len(r['text'])
            continue
        if k in covered:
            continue
        if r['kind'] == 'open' and r['kept'] and k in pairs:
            c = pairs[k]
            inner = sel[k + 1:c]
            text = ' '.join(''.join(x['text'] for x in inner
                                    if x['kind'] == 'data').split())
            if text:
                line_text = ' '.join(''.join(
                    x['text'] for x in sel if x['kind'] == 'data').split())
                kept.append({'open': r['raw'], 'name': r['name'], 'text': text,
                             'pos': seen / total,
                             # The link is the whole line: wrap the whole
                             # translated line even when its text changed.
                             'whole': text == line_text})
                # Images inside a link cannot follow the link; keep them.
                prefix.extend(x['raw'] for x in inner if x['kind'] == 'img')
                seen += sum(len(x['text']) for x in inner if x['kind'] == 'data')
            else:
                prefix.append(src[r['start']:sel[c]['end']])
            covered.update(range(k + 1, c + 1))
        elif r['kind'] == 'self' and r['kept']:
            prefix.append(r['raw'])
        elif r['kind'] == 'img':
            prefix.append(r['raw'])

    start, end = sel[0]['start'], sel[-1]['end']
    return {
        'start': start,
        'end': end,
        'prefix': prefix,
        'kept': kept,
        'suffix': ([sel[k]['raw'] for k in unmatched_close]
                   + [sel[k]['raw'] for k in unmatched_open]),
        'br_colon': bool(re.search(r':\s*(?:<[^>]+>\s*)*<br\b',
                                   src[start:end], re.I)),
    }


class _Walker:
    def __init__(self, src):
        self.src = src
        self.lines = []
        self.images = []
        self.blocks = []     # stack of (tag, attrs)
        self.inline = []     # stack of (tag, mark or None)
        self.marks = {'i': 0, 'b': 0}
        self.buf = []
        self.buf_tag = None
        self.recs = []

    def flush(self):
        open_marks = [m for m in ('i', 'b') if self.marks[m]]
        raw = ''.join(self.buf) + ''.join(CLOSE[m] for m in reversed(open_marks))
        text = _finish(raw)
        if text:
            line = {'text': text, 'tag': self.buf_tag or 'body'}
            layout = _layout(self.recs, self.src)
            if layout:
                line.update(layout)
            self.lines.append(line)
        # Formatting that spans a block boundary continues in the next line.
        self.buf = [OPEN[m] for m in open_marks]
        self.buf_tag = None
        self.recs = []

    def image(self, raw, start, end):
        blk = self.blocks[-1] if self.blocks else None
        if blk and blk[0] == 'p':
            cls = blk[1].get('class') or DEFAULT_IMAGE_P_CLASS
            tag = f'<p class="{html.escape(cls)}"><span>{raw}</span></p>'
        elif blk and blk[1].get('class'):
            tag = f'<div class="{html.escape(blk[1]["class"])}">{raw}</div>'
        else:
            tag = f'<div>{raw}</div>'
        # An image inside a text block is anchored before that block's text.
        self.images.append({'index': len(self.lines), 'tag': tag})
        self.recs.append({'kind': 'img', 'name': 'img', 'raw': raw,
                          'start': start, 'end': end, 'mark': None,
                          'kept': False})

    def _open_mark(self, mark):
        if self.marks[mark] == 0:
            self.buf.append(OPEN[mark])
        self.marks[mark] += 1

    def _close_mark(self, mark):
        if self.marks[mark] > 0:
            self.marks[mark] -= 1
            if self.marks[mark] == 0:
                self.buf.append(CLOSE[mark])

    def run(self):
        src = self.src
        toks = [(m.start(), m.end(), m.group(0)) for m in TOKEN_RE.finditer(src)]
        i = 0
        while i < len(toks):
            s, e, tok = toks[i]
            i += 1
            parsed = _parse_tag(tok) if tok[:1] == '<' and len(tok) > 1 else None
            if parsed is None:
                if tok.startswith('<![CDATA['):
                    text = tok[9:-3]
                elif tok.startswith(('<!', '<?')):
                    continue
                else:
                    text = html.unescape(tok)
                if text.strip() and self.buf_tag is None:
                    self.buf_tag = self.blocks[-1][0] if self.blocks else 'body'
                self.buf.append(text)
                self.recs.append({'kind': 'data', 'name': '', 'text': text,
                                  'raw': tok, 'start': s, 'end': e,
                                  'mark': None, 'kept': False})
                continue

            closing, name, attrs, selfc = parsed
            if name == 'svg' and not closing:
                end = e
                if not selfc:
                    depth = 1
                    while i < len(toks) and depth:
                        p = _parse_tag(toks[i][2]) if toks[i][2][:1] == '<' else None
                        if p and p[1] == 'svg' and not p[3]:
                            depth += -1 if p[0] else 1
                        end = toks[i][1]
                        i += 1
                self.image(src[s:end], s, end)
                continue
            if name in SKIPPED_CONTENT and not closing and not selfc:
                while i < len(toks):
                    p = _parse_tag(toks[i][2]) if toks[i][2][:1] == '<' else None
                    i += 1
                    if p and p[0] and p[1] == name:
                        break
                continue
            if name in BLOCK_TAGS:
                self.flush()
                if closing:
                    for k in range(len(self.blocks) - 1, -1, -1):
                        if self.blocks[k][0] == name:
                            del self.blocks[k:]
                            break
                elif not selfc and name != 'hr':
                    self.blocks.append((name, attrs))
                continue
            if name == 'br':
                self.buf.append(' ')
                self.recs.append({'kind': 'br', 'name': 'br', 'raw': tok,
                                  'start': s, 'end': e, 'mark': None,
                                  'kept': False})
                continue
            if name == 'img':
                if not closing:
                    self.image(tok, s, e)
                continue
            rec = {'name': name, 'raw': tok, 'start': s, 'end': e,
                   'mark': None, 'kept': False}
            if selfc:
                rec.update(kind='self', kept=_is_kept(name, attrs))
                self.recs.append(rec)
                continue
            if closing:
                rec['kind'] = 'close'
                self.recs.append(rec)
                for k in range(len(self.inline) - 1, -1, -1):
                    if self.inline[k][0] == name:
                        for _tag, mark in reversed(self.inline[k:]):
                            if mark:
                                self._close_mark(mark)
                        del self.inline[k:]
                        break
                continue
            mark = INLINE_MARK.get(name)
            if name == 'span' and re.search(r'font-style\s*:\s*italic',
                                            attrs.get('style', ''), re.I):
                mark = 'i'
            rec.update(kind='open', mark=mark, kept=_is_kept(name, attrs))
            self.recs.append(rec)
            self.inline.append((name, mark))
            if mark:
                self._open_mark(mark)
        self.flush()
        return self


def extract_blocks(body):
    """Return (lines, images) for a body fragment.

    lines:  [{'text': 'one paragraph with {i}markers{/i}', 'tag': 'p',
              'start': .., 'end': .., 'prefix': [..], 'kept': [..],
              'suffix': [..], 'br_colon': bool}, ...]
    images: [{'index': n, 'tag': '<p ...><span><img .../></span></p>'}, ...]
            where n is the number of text lines that precede the image.
    """
    walker = _Walker(body).run()
    return walker.lines, walker.images


# -- independent text view -------------------------------------------------

def visible_tokens(body):
    """Lower-cased word tokens of the visible body text, via plain regexes.

    Deliberately does not reuse the walker, so it can catch bugs in it. SVG
    content is excluded because SVG is preserved verbatim.
    """
    t = re.sub(r'<(script|style|svg)\b.*?</\1\s*>', ' ', body, flags=re.S | re.I)
    t = re.sub(r'<!--.*?-->', ' ', t, flags=re.S)
    # Block tags and <br> separate words; inline tags (<a>, <span>, <i>) do not.
    t = re.sub(r'</?(?:%s|br|img)\b[^>]*>' % '|'.join(sorted(BLOCK_TAGS)),
               ' ', t, flags=re.I)
    t = re.sub(r'<[^>]+>', '', t)
    return re.findall(r'\w+', html.unescape(t).lower())


def line_tokens(lines):
    # Markers never separate words: "{i}Q{/i}{i}uag{/i}" is one word.
    text = ' '.join(MARKER_RE.sub('', line) for line in lines)
    return re.findall(r'\w+', text.lower())


def missing_tokens(source, captured, limit=5):
    """Return snippets of source tokens that do not appear in captured.

    Extra captured tokens (e.g. a title taken from <title>) are allowed.
    """
    if source == captured or not source:
        return []
    matcher = difflib.SequenceMatcher(None, source, captured, autojunk=False)
    gaps = []
    for op, i1, i2, _j1, _j2 in matcher.get_opcodes():
        if op in ('delete', 'replace'):
            gaps.append(' '.join(source[i1:i2]))
    return gaps[:limit]


# -- structural facts ------------------------------------------------------

def resolve(base_file, href):
    href = unquote(href.strip())
    return os.path.normpath(
        os.path.join(os.path.dirname(base_file), href)).replace('\\', '/')


def _is_external(href):
    return bool(re.match(r'^[a-z][a-z0-9+.-]*:', href, re.I))


def image_refs(markup, file_name):
    """Counter of resolved image paths referenced by <img src> or SVG <image>."""
    refs = Counter()
    for m in re.finditer(r'<img\b[^>]*?\ssrc\s*=\s*(["\'])(.*?)\1', markup, re.I | re.S):
        if not _is_external(m.group(2)):
            refs[resolve(file_name, m.group(2))] += 1
    for m in re.finditer(r'<image\b[^>]*?\s(?:xlink:)?href\s*=\s*(["\'])(.*?)\1',
                         markup, re.I | re.S):
        if not _is_external(m.group(2)):
            refs[resolve(file_name, m.group(2))] += 1
    return refs


def element_ids(markup):
    """Set of id/name anchors defined in a document."""
    return set(m.group(2) for m in re.finditer(
        r'<[a-zA-Z][^>]*?\s(?:id|name)\s*=\s*(["\'])(.*?)\1', markup, re.S))


def link_targets(markup, file_name, external=False):
    """Counter of (target_file, fragment) for <a href> and NCX <content src>.

    A same-document link ("#x") resolves to file_name itself. fragment is ''
    when the link has none. External links (https:, mailto:) are ignored
    unless external=True, in which case they are counted as (href, '').
    """
    out = Counter()
    pattern = (r'<(?:a|content)\b[^>]*?\s(?:href|src)\s*=\s*(["\'])(.*?)\1')
    for m in re.finditer(pattern, markup, re.I | re.S):
        href = html.unescape(m.group(2).strip())
        if not href:
            continue
        if _is_external(href):
            if external:
                out[(href, '')] += 1
            continue
        path, _, frag = href.partition('#')
        target = resolve(file_name, path) if path else file_name
        out[(target, unquote(frag))] += 1
    return out
