#!/usr/bin/env python3
"""Work on a Word book without losing its look.

  book.py outline FILE.docx              headings with their numbers, figures and tables, in order
  book.py find    FILE.docx "text" ...   every place a text appears, even when Word split it across runs
  book.py check   FILE.docx              places that disagree (version, IDs, [TBC] list, section and figure numbers), then what is still to fill in
  book.py compare OLD.docx NEW.docx      what was added, removed and renumbered; with a blank TEMPLATE as OLD, what the book still lacks
  book.py toc     FILE.docx              refresh the contents page with the real page numbers (rendered twice)
  book.py pdf     FILE.docx [OUTDIR]     render to PDF

As a library, everything new is copied from something already in the book, so fonts, numbering and borders stay:

  from book import Book
  b = Book('BRD_x_D0.3.docx')
  h = b.find_heading('Approve')                       # by title; b.find('words') is for any paragraph
  p = b.para(b.find('a normal paragraph'), 'New text with **bold** and [TBC-07].')
  t = b.table(b.next_table(h), [['1', 'Approve', 'Confirms the document.']], head=1)
  f = b.picture('images/2x/approve.png', width_cm=15.5)
  c = b.para(b.find('Figure 12:'), 'Figure 13: Approve dialog')
  b.after(h, p, f, c, t)
  b.set_picture(b.find('Figure 9:').getprevious(), 'images/2x/new-screen.png')
  b.set_crop(t.findall('.//' + W('tc'))[1], 'crops/approve.png')         # the small picture in a menu row
  b.after(h, *b.take(other, other.section(other.find_heading('Approver'))))  # a chapter of another Book with the same styles
  b.new_version('D0.4', '24 December 2026', 'BA Team', 'เพิ่มหัวข้อ Reject')   # cover and version table; older rows stay
  b.for_customer()                       # customer's copy: no comments, add-in panels or highlights
  b.save('BRD_x_D0.4.docx')              # refuses to overwrite a file that is already there

Needs lxml and Pillow; `toc` and `pdf` need LibreOffice and pdftotext.
"""
import atexit
import copy
import datetime
import difflib
import glob
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import unicodedata
import zipfile

from lxml import etree

NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
      'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'pic': 'http://schemas.openxmlformats.org/drawingml/2006/picture',
      'w14': 'http://schemas.microsoft.com/office/word/2010/wordml'}
REL = 'http://schemas.openxmlformats.org/package/2006/relationships'
SPACE = '{http://www.w3.org/XML/1998/namespace}space'
RED = 'C00000'
MARK = r'\[(?:TBC|ฟังไม่ชัด)[^\]]*\]'  # open marks, written in red
THAI = re.compile('[\u0e01-\u0e5b]')
PAIRS = (('sz', 'szCs'), ('b', 'bCs'), ('i', 'iCs'))  # Word keeps size, weight and slant twice: for Latin text and for Thai
ORDER = ('rStyle rFonts b bCs i iCs caps smallCaps strike dstrike outline shadow emboss imprint noProof snapToGrid vanish webHidden color '
         'spacing w kern position sz szCs highlight u effect bdr shd fitText vertAlign rtl cs em lang eastAsianLayout specVanish').split()


def q(tag):
    p, name = tag.split(':')
    return '{%s}%s' % (NS[p], name)


W = lambda name: '{%s}%s' % (NS['w'], name)


def text(el):
    return ''.join(t.text or '' for t in el.iter(W('t')))


def look(rp):
    """What a run or a style itself says about PAIRS and the two fonts, and whether it is marked as Thai (w:cs)."""
    out = {}
    for e in rp if rp is not None else ():
        name = e.tag.split('}')[-1]
        if name in ('sz', 'szCs'):
            out[name] = int(float(e.get(W('val'))))
        elif name in ('b', 'bCs', 'i', 'iCs', 'cs'):
            out[name] = e.get(W('val')) not in ('0', 'false', 'off')
        elif name == 'rFonts':
            for key, kinds in (('font', ('hAnsiTheme', 'hAnsi', 'asciiTheme', 'ascii')), ('fontCs', ('cstheme', 'cs'))):
                out.update({key: e.get(W(k)) for k in reversed(kinds) if e.get(W(k))})
    return out


def scripts(s):
    """[(is it Thai, piece)]: Thai and Latin in turn, as Word stores them; spaces, digits and signs stay with the text beside them."""
    out = []
    for bit in filter(None, re.split('([A-Za-z](?:[^\u0e01-\u0e5b]*[A-Za-z0-9])?)', s)):
        thai = bool(THAI.search(bit))
        if out and out[-1][0] == thai:
            out[-1] = (thai, out[-1][1] + bit)
        else:
            out.append((thai, bit))
    return out


def set_thai(rp, thai):
    """Set or clear Word's mark for Thai, and put the settings in the order Word insists on."""
    for x in rp.findall('w:cs', NS):
        rp.remove(x)
    if thai:
        etree.SubElement(rp, W('cs'))
    rp[:] = sorted(rp, key=lambda e: ORDER.index(e.tag.split('}')[1]) if e.tag.split('}')[1] in ORDER else 99)
    return rp


def norm(s):
    s = unicodedata.normalize('NFC', s).replace('\u0e4d\u0e32', '\u0e33')
    return re.sub(r'[\s\u200b\u00a0]+', '', s)


class Book:
    def __init__(self, path):
        self.path = path
        self.dir = tempfile.mkdtemp(prefix='book-')
        atexit.register(shutil.rmtree, self.dir, True)     # the unpacked copy goes when the script ends
        with zipfile.ZipFile(path) as z:
            self.names = [i.filename for i in z.infolist() if not i.is_dir()]
            z.extractall(self.dir)
        self.tree = etree.parse(self._p('word/document.xml'))
        self.root = self.tree.getroot()
        self.body = self.root.find('w:body', NS)
        self.rels = etree.parse(self._p('word/_rels/document.xml.rels'))
        self._load_numbering()
        self.saved = None

    def _p(self, name):
        return os.path.join(self.dir, name)

    # ------------------------------------------------------------ styles and heading numbers
    def _load_numbering(self):
        styles = etree.parse(self._p('word/styles.xml')).getroot()
        self.styles, self.names_of, self.normal = {}, {}, None
        self.looks = {None: look(styles.find('w:docDefaults/w:rPrDefault/w:rPr', NS))}
        for s in styles.findall('w:style', NS):
            sid = s.get(W('styleId'))
            num, lvl, out = (s.find('w:pPr/' + x, NS) for x in ('w:numPr/w:numId', 'w:numPr/w:ilvl', 'w:outlineLvl'))
            base = s.find('w:basedOn', NS)
            v = lambda e: e.get(W('val')) if e is not None else None
            self.styles[sid] = {'num': v(num), 'lvl': v(lvl), 'out': v(out), 'base': v(base)}
            self.names_of[sid] = (v(s.find('w:name', NS)) or sid).lower()
            self.looks[sid] = look(s.find('w:rPr', NS))
            if s.get(W('type')) == 'paragraph' and s.get(W('default')) == '1':
                self.normal = sid
        self.nums, self.levels = {}, {}
        if os.path.exists(self._p('word/numbering.xml')):
            n = etree.parse(self._p('word/numbering.xml')).getroot()
            for a in n.findall('w:abstractNum', NS):
                self.levels[a.get(W('abstractNumId'))] = {
                    int(l.get(W('ilvl'))): (l.find('w:lvlText', NS).get(W('val')) if l.find('w:lvlText', NS) is not None else '',
                                            int(l.find('w:start', NS).get(W('val'))) if l.find('w:start', NS) is not None else 1)
                    for l in a.findall('w:lvl', NS)}
            for x in n.findall('w:num', NS):
                self.nums[x.get(W('numId'))] = x.find('w:abstractNumId', NS).get(W('val'))

    def style(self, p):
        s = p.find('w:pPr/w:pStyle', NS)
        return s.get(W('val')) if s is not None else ''

    def _inherit(self, sid, key):
        seen = set()
        while sid and sid in self.styles and sid not in seen:
            if self.styles[sid][key] is not None:
                return self.styles[sid][key]
            seen.add(sid)
            sid = self.styles[sid]['base']
        return None

    def shown(self, p, rp):
        """Size, weight and slant of a run as Word works them out: the file's default, the styles, then the run itself."""
        out = {'sz': 20, 'szCs': 20, **self.looks[None]}
        table, own = next(p.iterancestors(W('tbl')), None), rp.find('w:rStyle', NS) if rp is not None else None
        in_table = table.find('w:tblPr/w:tblStyle', NS) if table is not None else None
        for sid in (in_table.get(W('val')) if in_table is not None else None, self.style(p) or self.normal, own.get(W('val')) if own is not None else None):
            self._styled(sid, out)
        out.update(look(rp))
        return out

    def _styled(self, sid, out):
        """Add what a style says, after the styles it is based on."""
        chain = []
        while sid in self.styles and sid not in chain:
            chain.append(sid)
            sid = self.styles[sid]['base']
        for x in reversed(chain):
            out.update(self.looks[x])
        return out

    def thai_as_latin(self, sids):
        """Give the Thai text of these styles the size, weight and font of their Latin text. The contents lines need it: Word writes
        them anew from their styles alone when someone updates them."""
        path = self._p('word/styles.xml')
        tree = etree.parse(path)
        for s in [s for s in tree.getroot().findall('w:style', NS) if s.get(W('styleId')) in sids]:
            now, rp = self._styled(s.get(W('styleId')), {'sz': 20, 'szCs': 20, **self.looks[None]}), s.find('w:rPr', NS)
            if rp is None:
                rp = etree.SubElement(s, W('rPr'))
            for a, b in PAIRS:
                if now.get(a, False) != now.get(b, False):
                    for x in rp.findall('w:' + b, NS):
                        rp.remove(x)
                    x = etree.SubElement(rp, W(b))
                    if a == 'sz' or not now.get(a):
                        x.set(W('val'), str(int(now.get(a, False))))
            if now.get('font') and now.get('fontCs') != now['font'] and not re.match('major|minor', now['font']):
                fonts = rp.find('w:rFonts', NS)
                fonts = etree.SubElement(rp, W('rFonts')) if fonts is None else fonts
                fonts.attrib.pop(W('cstheme'), None)
                fonts.set(W('cs'), now['font'])
            set_thai(rp, False)
            self.looks[s.get(W('styleId'))] = look(rp)
            if not len(rp):
                s.remove(rp)
        tree.write(path, xml_declaration=True, encoding='UTF-8', standalone=True)

    def even(self, p, rp, was):
        """The settings of a run, good for Thai and for Latin text. Word reads a run without the Thai mark as English: it underlines the
        Thai in red and shows it in the Latin size and weight. With the mark it is the other way round. So a line is stored as Thai and
        Latin runs in turn, and here the set that wasn't in use gets what the page shows. `was`: the text the look comes from."""
        now, thai = self.shown(p, rp), bool(THAI.search(was))
        for a, b in PAIRS:
            if now.get('cs'):
                a, b = b, a
                want = now.get(a, False) if a != 'szCs' or now.get('font') == now.get('fontCs') else now[b]
            else:  # beside Latin text, Thai is never smaller or lighter
                want = now.get(a, False) if thai else max(now.get(a, False), now.get(b, False))
            if want == now.get(b, False):
                continue
            if rp is None:
                rp = etree.Element(W('rPr'))
            for x in rp.findall('w:' + b, NS):
                rp.remove(x)
            x = etree.SubElement(rp, W(b))
            if b in ('sz', 'szCs') or not want:
                x.set(W('val'), str(int(want)))
        return rp

    def by_script(self, p, r, was=None):
        """Store one run of the book as Thai and Latin runs in turn, looking the same. Returns the runs."""
        rp, old = r.find('w:rPr', NS), text(r)
        if not old or not THAI.search(old) and not self.shown(p, rp).get('cs'):
            return [r]
        rp = self.even(p, rp, old if was is None else was)
        rp = etree.Element(W('rPr')) if rp is None else rp
        pieces = []
        for el in [x for x in r if x.tag != W('rPr')]:
            for thai, bit in scripts(el.text or '') if el.tag == W('t') else [(None, el)]:
                if not pieces or thai is not None and pieces[-1][0] not in (None, thai):
                    pieces.append([thai, []])
                if thai is not None:
                    pieces[-1][0] = thai
                    el = etree.Element(W('t'))
                    el.text = bit
                    el.set(SPACE, 'preserve')
                pieces[-1][1].append(el)
        out = []
        for thai, els in pieces:
            new = etree.Element(W('r'))
            new.append(set_thai(copy.deepcopy(rp), thai))
            if not len(new[0]):
                new.remove(new[0])
            new.extend(els)
            out.append(new)
        for new in reversed(out):
            r.addnext(new)
        r.getparent().remove(r)
        return out

    def level(self, p):
        """1-9 for a heading, 0 for anything else."""
        sid = self.style(p)
        m = re.match(r'heading (\d)', self.names_of.get(sid, ''))
        return int(m.group(1)) if m else 0

    def headings(self):
        """[(level, number, title, paragraph)] as Word shows them."""
        count, out = {}, []
        for p in self.body.iter(W('p')):
            lvl = self.level(p)
            if not lvl or not text(p).strip():
                continue
            sid = self.style(p)
            e = p.find('w:pPr/w:numPr/w:numId', NS)
            num = e.get(W('val')) if e is not None else self._inherit(sid, 'num')
            label = ''
            if num and num != '0' and num in self.nums:
                ab = self.nums[num]
                e = p.find('w:pPr/w:numPr/w:ilvl', NS)
                il = int(e.get(W('val')) if e is not None else self._inherit(sid, 'lvl') or lvl - 1)
                c = count.setdefault(ab, {})
                c[il] = c.get(il, self.levels[ab].get(il, ('', 1))[1] - 1) + 1
                for deeper in [k for k in c if k > il]:
                    del c[deeper]
                fmt = self.levels[ab].get(il, ('', 1))[0]
                label = re.sub(r'%(\d)', lambda m: str(c.get(int(m.group(1)) - 1, 1)), fmt)
            out.append((lvl, label, text(p).strip(), p))
        return out

    # ------------------------------------------------------------ finding
    def in_toc(self, p):
        return self.style(p).startswith('TOC') or bool(re.match(r'toc \d', self.names_of.get(self.style(p), '')))

    def find(self, part, style=None):
        part = part.replace('\u00a0', ' ')
        for p in self.body.iter(W('p')):
            if part in text(p).replace('\u00a0', ' ') and (style is None or self.style(p) == style) and not self.in_toc(p):
                return p
        raise KeyError(f'not in the book: {part!r}' + (f' as {style}' if style else ''))

    def find_heading(self, part, level=None):
        """A heading by its title. `find` takes the first paragraph with the words, which can be a sentence that mentions the section."""
        for lvl, _, title, p in self.headings():
            if part in title and level in (None, lvl):
                return p
        raise KeyError(f'no heading with: {part!r}')

    def section(self, heading):
        """The heading and everything up to the next heading of the same or a higher level."""
        lvl, out, el = self.level(heading), [heading], heading.getnext()
        while el is not None and el.tag != W('sectPr'):
            if el.tag == W('p') and 0 < self.level(el) <= lvl:
                break
            out.append(el)
            el = el.getnext()
        return out

    def next_table(self, el):
        el = el.getnext()
        while el is not None:
            if el.tag == W('tbl'):
                return el
            el = el.getnext()
        raise KeyError('no table after this point')

    # ------------------------------------------------------------ building, always from something in the book
    def _clean(self, el):
        """Without Word's own numbering of paragraphs and edits. Only that goes: a w14 setting without its value
        (ligatures, shadow) makes Word report "unreadable content"."""
        for e in el.iter():
            for a in list(e.attrib):
                if a in ('{%s}paraId' % NS['w14'], '{%s}textId' % NS['w14']) or a.split('}')[-1].startswith('rsid'):
                    del e.attrib[a]
        for tag in ('w:bookmarkStart', 'w:bookmarkEnd', 'w:lastRenderedPageBreak', 'w:commentRangeStart', 'w:commentRangeEnd', 'w:proofErr'):
            for x in list(el.iter(q(tag))):
                x.getparent().remove(x)
        return el

    def _run_props(self, p):
        """The look of a paragraph's main text: its longest run, so neither a bold lead-in nor a red mark sets it."""
        best = None
        for r in p.iter(W('r')):
            ts = r.findall('w:t', NS)
            if ts:
                rp = r.find('w:rPr', NS)
                red = rp is not None and any(c.get(W('val')) == RED for c in rp.findall('w:color', NS))
                key = (not red, len(''.join(t.text or '' for t in ts)))
                if best is None or key > best[0]:
                    best = (key, rp, red, text(r))
        if best is None:
            return None
        rp = copy.deepcopy(best[1])
        for x in [x for t in ('color', 'b', 'bCs') for x in rp.findall('w:' + t, NS)] if best[2] else []:
            rp.remove(x)
        return self.even(p, rp, best[3])

    def _runs(self, line, props):
        out = []
        for part in re.split('(' + MARK + r'|\*\*.+?\*\*)', line):
            if not part:
                continue
            tbc, bold = bool(re.fullmatch(MARK, part)), part.startswith('**')
            rp = copy.deepcopy(props) if props is not None else etree.Element(W('rPr'))
            if tbc or bold:
                for old in [x for n in ('b', 'bCs') for x in rp.findall('w:' + n, NS)]:
                    rp.remove(old)
                etree.SubElement(rp, W('b')), etree.SubElement(rp, W('bCs'))
            if tbc:
                for old in rp.findall('w:color', NS):
                    rp.remove(old)
                etree.SubElement(rp, W('color')).set(W('val'), RED)
            for thai, piece in scripts(part[2:-2] if bold else part):
                r = etree.Element(W('r'))
                r.append(set_thai(copy.deepcopy(rp), thai))
                if not len(r[0]):
                    r.remove(r[0])
                for bit in re.split(r'(\n|\t)', piece):
                    if bit in ('\n', '\t'):
                        etree.SubElement(r, W('br' if bit == '\n' else 'tab'))
                    elif bit:
                        t = etree.SubElement(r, W('t'))
                        t.text = bit
                        t.set(SPACE, 'preserve')
                out.append(r)
        return out

    def para(self, like, line):
        """A new paragraph that looks like `like`. **bold**, [TBC] and [ฟังไม่ชัด 12:30] (red) are understood."""
        p = etree.Element(W('p'))
        pp = like.find('w:pPr', NS)
        if pp is not None:
            pp = self._clean(copy.deepcopy(pp))
            for x in pp.findall('w:sectPr', NS):
                pp.remove(x)
            p.append(pp)
        first = next((x for r in like.findall('w:r', NS) for x in r if x.tag != W('rPr')), None)
        if first is not None and first.tag == W('tab') and line[:1] != '\t':
            line = '\t' + line  # the book indents first lines with a tab
        for r in self._runs(line, self._run_props(like)):
            p.append(r)
        return p

    def heading(self, level, title):
        """Copied from a heading of that level: a numbered one if there is any (sign-off and contents pages have none)."""
        same = [(number, p) for l, number, _, p in self.headings() if l == level]
        if not same:
            raise KeyError(f'the book has no level {level} heading to copy')
        return self.para(next((p for number, p in same if number), same[0][1]), title)

    def set_text(self, p, line):
        props = self._run_props(p)
        first = next((x for r in p.findall('w:r', NS) for x in r if x.tag != W('rPr')), None)
        if first is not None and first.tag == W('tab') and line[:1] != '\t':
            line = '\t' + line  # keeps the first-line indent
        for ch in list(p):
            if ch.tag not in (W('pPr'), W('bookmarkStart'), W('bookmarkEnd')):
                p.remove(ch)
        for r in self._runs(line, props):
            p.append(r)
        return p

    def set_cell(self, tc, value):
        """value: text (a new line starts a paragraph), a picture made by picture(), or a list of both."""
        ps = tc.findall('w:p', NS)
        like = next((p for p in ps if self._run_props(p) is not None), ps[0])
        items = value if isinstance(value, list) else [value] if isinstance(value, etree._Element) else str(value).split('\n')
        new = [x if isinstance(x, etree._Element) else self.para(like, x) for x in items]
        for x in new:  # a picture in a cell follows the cell's own alignment, not the page's
            for tag in ('jc', 'keepNext', 'spacing') if x.find('.//' + W('drawing')) is not None else ():
                for y in x.findall('w:pPr/w:' + tag, NS):
                    y.getparent().remove(y)
        for p in ps:
            tc.remove(p)
        tc.extend(new)
        return tc

    def row(self, like, cells):
        tr = self._clean(copy.deepcopy(like))
        tcs = tr.findall('w:tc', NS)
        if len(tcs) != len(cells):
            raise ValueError(f'the row has {len(tcs)} cells, got {len(cells)}')
        for tc, v in zip(tcs, cells):
            self.set_cell(tc, v)
        return tr

    def write_number(self, tc, value):
        """A number typed into a cell that Word numbered by itself, in the same look, so it stays when rows come and go."""
        p = tc.find('w:p', NS)
        pp = p.find('w:pPr', NS)
        for tag in ('numPr', 'pStyle', 'ind') if pp is not None and pp.find('w:numPr', NS) is not None else ():
            for x in pp.findall('w:' + tag, NS):
                pp.remove(x)
        props = pp.find('w:rPr', NS) if pp is not None else None
        for r in p.findall('w:r', NS):
            p.remove(r)
        p.extend(self._runs(str(value), props))
        return tc

    def repeat_header(self, table, rows=1):
        """The first rows show again on every page the table reaches, and no row breaks across two pages."""
        for i, tr in enumerate(table.findall('w:tr', NS)):
            pr = tr.find('w:trPr', NS)
            if pr is None:
                pr = etree.Element(W('trPr'))
                ex = tr.find('w:tblPrEx', NS)
                tr.insert(0 if ex is None else tr.index(ex) + 1, pr)
            for tag in ('cantSplit',) + (('tblHeader',) if i < rows else ()):
                if pr.find('w:' + tag, NS) is None:
                    etree.SubElement(pr, W(tag))
        return table

    def part_texts(self, kind):
        """Text of each paragraph in the headers or footers."""
        return [text(p) for f in sorted(glob.glob(self._p(f'word/{kind}*.xml'))) for p in etree.parse(f).getroot().iter(W('p')) if text(p).strip()]

    def table(self, like, rows, head=1, body=None):
        """A copy of a table: its first `head` rows, then `rows` written in the look of row `body` (default: the first one after the head)."""
        t = self._clean(copy.deepcopy(like))
        trs = t.findall('w:tr', NS)
        pattern = copy.deepcopy(trs[body if body is not None else head])
        for tr in trs[head:]:
            t.remove(tr)
        for cells in rows:
            t.append(self.row(pattern, cells))
        return t

    def widths(self, table, cms):
        """Column widths in cm, for a table copied from one with other columns. Rows with merged cells stay as they are."""
        tw = [round(c * 567) for c in cms]
        grid = table.find('w:tblGrid', NS)
        if len(grid) != len(tw):
            raise ValueError(f'the table has {len(grid)} columns, got {len(tw)} widths')
        for g, w in zip(grid, tw):
            g.set(W('w'), str(w))
        total = table.find('w:tblPr/w:tblW', NS)
        if total is not None and total.get(W('type')) == 'dxa':
            total.set(W('w'), str(sum(tw)))
        for tr in table.findall('w:tr', NS):
            tcs = tr.findall('w:tc', NS)
            for tc, w in zip(tcs, tw) if len(tcs) == len(tw) else ():
                e = tc.find('w:tcPr/w:tcW', NS)
                if e is not None:
                    e.set(W('w'), str(w)), e.set(W('type'), 'dxa')
        return table

    def drop_column(self, table, i):
        """Take out column i (0 is the first), for example the Thai column of a book that goes out in English only."""
        grid = table.find('w:tblGrid', NS)
        rows = [tr.findall('w:tc', NS) for tr in table.findall('w:tr', NS)]
        if any(len(tcs) != len(grid) for tcs in rows):
            raise ValueError('the table has merged cells')
        cms = [int(g.get(W('w'))) / 567 for g in grid]
        for tcs in rows:
            tcs[i].getparent().remove(tcs[i])
        grid.remove(grid[i])
        gone = cms.pop(i)
        return self.widths(table, [w * (1 + gone / sum(cms)) for w in cms])

    def caption(self, line):
        """A line under a picture, in the look of the captions the book has, otherwise a centred line of normal text."""
        like = next((p for p in self.body.iter(W('p')) if re.match(r'\s*(ภาพที่|รูปที่|Figure)\s*\d', text(p)) and not self.in_toc(p)), None)
        if like is not None:
            return self.para(like, line)
        body = max((p for p in self.body.findall('w:p', NS) if not self.level(p) and p.find('w:pPr/w:numPr', NS) is None), key=lambda p: len(text(p)))
        p = self.para(body, line)
        pp = p.find('w:pPr', NS)
        if pp is None:
            pp = etree.Element(W('pPr'))
            p.insert(0, pp)
        for tag in ('ind', 'jc'):
            for x in pp.findall('w:' + tag, NS):
                pp.remove(x)
        for r in p.findall('w:r', NS):  # the tab that indents a first line
            for t in r.findall('w:tab', NS):
                r.remove(t)
        jc = etree.Element(W('jc'))
        jc.set(W('val'), 'center')
        at = next((i for i, x in enumerate(pp) if x.tag in (W('textDirection'), W('textAlignment'), W('outlineLvl'), W('divId'), W('rPr'), W('sectPr'))), len(pp))
        pp.insert(at, jc)
        return p

    def logo(self, file, who='customer'):
        """A logo in every grey logo box of that kind, on the cover and in headers and footers: who='customer', or who='company' for your
        own. It keeps its shape and stays inside the box."""
        from PIL import Image
        w, h = Image.open(file).size
        ext = os.path.splitext(file)[1].lower() or '.png'
        done = 0
        parts = [('word/document.xml', self.root, self.rels)]
        for f in sorted(glob.glob(self._p('word/header*.xml')) + glob.glob(self._p('word/footer*.xml'))):
            rel = self._p('word/_rels/' + os.path.basename(f) + '.rels')
            if os.path.exists(rel):
                parts.append((f, etree.parse(f).getroot(), etree.parse(rel)))
        for f, root, rels in parts:
            hit = False
            for props in list(root.iter(q('wp:docPr'))):
                box = re.match(r'PLACEHOLDER: (.*(?:โลโก้|logo).*)', props.get('descr') or '', re.I)
                if not box or bool(re.search(r'โลโก้บริษัท|company logo', box[1], re.I)) != (who == 'company'):
                    continue
                drawing = next(props.iterancestors(W('drawing')))
                sizes = [e for e in [drawing.find('.//' + q('wp:extent'))] + [x.find(q('a:ext')) for x in drawing.iter(q('a:xfrm'))] if e is not None]
                k = min(int(sizes[0].get('cx')) / w, int(sizes[0].get('cy')) / h)
                if root is self.root:
                    self.set_picture(drawing, file)          # both logos of a cover may stand in one paragraph
                else:  # a header keeps its own list of pictures
                    name, rid = f'word/media/{who}_logo{ext}', 'rIdLogo' + who.title()
                    shutil.copyfile(file, self._p(name))
                    self.names += [name] if name not in self.names else []
                    if not any(r.get('Id') == rid for r in rels.getroot()):
                        etree.SubElement(rels.getroot(), '{%s}Relationship' % REL, Id=rid, Target=name[5:],
                                         Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/image')
                    next(drawing.iter(q('a:blip'))).set(q('r:embed'), rid)
                    props.attrib.pop('descr')
                for e in sizes:
                    e.set('cx', str(round(w * k))), e.set('cy', str(round(h * k)))
                hit, done = True, done + 1
            if hit and root is not self.root:
                etree.ElementTree(root).write(f, xml_declaration=True, encoding='UTF-8', standalone=True)
                rels.write(self._p('word/_rels/' + os.path.basename(f) + '.rels'), xml_declaration=True, encoding='UTF-8', standalone=True)
        self._picture_type(ext)
        return done

    def _picture_type(self, ext):
        types = etree.parse(self._p('[Content_Types].xml'))
        ct = 'http://schemas.openxmlformats.org/package/2006/content-types'
        if not any(d.get('Extension', '').lower() == ext[1:] for d in types.getroot().findall('{%s}Default' % ct)):
            d = etree.Element('{%s}Default' % ct, Extension=ext[1:], ContentType='image/' + ('jpeg' if ext in ('.jpg', '.jpeg') else ext[1:]))
            types.getroot().insert(0, d)
            types.write(self._p('[Content_Types].xml'), xml_declaration=True, encoding='UTF-8', standalone=True)

    def picture(self, file, width_cm, max_height_cm=20.5, border='BFBFBF', caption_below=True):
        """A centred picture paragraph that stays on the same page as the caption after it.
        In a book that writes the caption above the picture, caption_below=False lets the next page break come after it."""
        from PIL import Image
        w, h = Image.open(file).size
        cx = width_cm * 360000
        cy = cx * h / w
        if cy > max_height_cm * 360000:
            cy = max_height_cm * 360000
            cx = cy * w / h
        n = 1 + max([0] + [int(m.group(1)) for r in self.rels.getroot() for m in [re.match(r'rIdBk(\d+)$', r.get('Id'))] if m])
        ext = os.path.splitext(file)[1].lower() or '.png'
        name = f'word/media/book{n:03d}{ext}'
        os.makedirs(self._p('word/media'), exist_ok=True)
        shutil.copyfile(file, self._p(name))
        self.names.append(name)
        self._picture_type(ext)
        etree.SubElement(self.rels.getroot(), '{%s}Relationship' % REL, Id=f'rIdBk{n}', Target=name[5:],
                         Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/image')
        ids = [int(d.get('id')) for d in self.root.iter(q('wp:docPr')) if (d.get('id') or '').isdigit()]
        line = f'<a:ln w="6350"><a:solidFill><a:srgbClr val="{border}"/></a:solidFill></a:ln>' if border else ''
        xml = (f'<w:p xmlns:w="{NS["w"]}" xmlns:wp="{NS["wp"]}" xmlns:a="{NS["a"]}" xmlns:pic="{NS["pic"]}" xmlns:r="{NS["r"]}">'
               '<w:pPr><w:keepNext/><w:spacing w:before="60"/><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:noProof/></w:rPr><w:drawing>'
               f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{int(cx)}" cy="{int(cy)}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
               f'<wp:docPr id="{max(ids + [900000]) + n}" name="Picture {n}"/><wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
               '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>'
               f'<pic:nvPicPr><pic:cNvPr id="0" name="{os.path.basename(name)}"/><pic:cNvPicPr/></pic:nvPicPr>'
               f'<pic:blipFill><a:blip r:embed="rIdBk{n}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
               f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{int(cx)}" cy="{int(cy)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>{line}</pic:spPr>'
               '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')
        p = etree.fromstring(xml)
        if not caption_below:
            keep = p.find('.//' + q('w:keepNext'))
            keep.getparent().remove(keep)
        return p

    def set_picture(self, el, file, max_height_cm=17.5):
        """Put a new picture where the first one inside `el` is (a paragraph or cell): same width, true proportions,
        made smaller only when it would push its caption off the page."""
        from PIL import Image
        new = self.picture(file, 5)
        drawing = next(el.iter(W('drawing')))
        w, h = Image.open(file).size
        cx = int(drawing.find('.//' + q('wp:extent')).get('cx'))
        cy = cx * h / w
        if cy > max_height_cm * 360000:
            cx, cy = max_height_cm * 360000 * w / h, max_height_cm * 360000
        for ext in [drawing.find('.//' + q('wp:extent'))] + [x.find(q('a:ext')) for x in drawing.iter(q('a:xfrm'))]:
            if ext is not None:
                ext.set('cx', str(round(cx)))
                ext.set('cy', str(round(cy)))
        for x in drawing.iter(q('a:srcRect')):
            x.attrib.clear()
        props = drawing.find('.//' + q('wp:docPr'))
        if (props.get('descr') or '').startswith('PLACEHOLDER'):
            del props.attrib['descr']
        blip = next(drawing.iter(q('a:blip')))
        blip.set(q('r:embed'), next(new.iter(q('a:blip'))).get(q('r:embed')))
        for x in list(blip):  # an svg twin would still show the old picture
            blip.remove(x)
        return el

    def set_crop(self, tc, file, max_height_cm=1.5):
        """The small picture of a button or field in a table cell: as wide as the cell allows, never larger than on the screen (files are 2x)."""
        from PIL import Image
        w, h = Image.open(file).size
        room = tc.find('w:tcPr/w:tcW', NS)
        room = int(room.get(W('w'))) / 567 - 0.5 if room is not None and room.get(W('type')) == 'dxa' else 5
        cm = min(room, w / 2 * 2.54 / 96, max_height_cm * w / h)
        p = next(p for p in tc.iter(W('p')) if next(p.iter(W('drawing')), None) is not None)
        self.set_picture(p, file)
        for e in [p.find('.//' + q('wp:extent'))] + [x.find(q('a:ext')) for x in p.iter(q('a:xfrm'))]:
            if e is not None:
                e.set('cx', str(round(cm * 360000))), e.set('cy', str(round(cm * 360000 * h / w)))
        return tc

    def drop_comments(self):
        """Comments, their authors' names and their marks in the text."""
        for tag in ('commentRangeStart', 'commentRangeEnd', 'commentReference', 'annotationRef'):
            for x in list(self.root.iter(W(tag))):
                x.getparent().remove(x)
        gone = [n for n in self.names if re.match(r'word/(comments\w*|people)\.xml$', n)]
        for r in list(self.rels.getroot()):
            if 'word/' + (r.get('Target') or '') in gone:
                self.rels.getroot().remove(r)
        self._forget(gone)
        return len(gone)

    def drop_highlight(self):
        n = list(self.root.iter(W('highlight')))
        for x in n:
            x.getparent().remove(x)
        return len(n)

    def drop_addins(self):
        """Side panels of Office add-ins that were open when the file was saved."""
        gone = [n for n in self.names if n.startswith('word/webextensions/')]
        top = etree.parse(self._p('_rels/.rels'))
        for r in list(top.getroot()):
            if 'webextension' in (r.get('Target') or ''):
                top.getroot().remove(r)
        top.write(self._p('_rels/.rels'), xml_declaration=True, encoding='UTF-8', standalone=True)
        self._forget(gone)
        return len(gone)

    def _drop_cover_picture(self):
        """The small picture that file lists show: it still has the cover of the file this one was copied from."""
        gone = [n for n in self.names if n.startswith('docProps/thumbnail.')]
        if gone:
            top = etree.parse(self._p('_rels/.rels'))
            for r in list(top.getroot()):
                if (r.get('Type') or '').endswith('/metadata/thumbnail'):
                    top.getroot().remove(r)
            top.write(self._p('_rels/.rels'), xml_declaration=True, encoding='UTF-8', standalone=True)
            self._forget(gone)

    def quiet_opening(self):
        """With this setting Word asks "update the fields?" every time the file is opened, the customer's copy too."""
        f = self._p('word/settings.xml')
        tree = etree.parse(f)
        got = tree.getroot().findall('w:updateFields', NS)
        for x in got:
            tree.getroot().remove(x)
        if got:
            tree.write(f, xml_declaration=True, encoding='UTF-8', standalone=True)

    def mend(self):
        """Two faults in a file that Word itself won't open (LibreOffice does)."""
        self.loose_ends()
        for x in self.root.iter('{%s}ligatures' % NS['w14']):
            if not x.attrib:
                x.set('{%s}val' % NS['w14'], 'standardContextual')
        f = self._p('word/settings.xml')
        tree = etree.parse(f)
        lost = [x for kind in ('footnote', 'endnote') if not os.path.exists(self._p(f'word/{kind}s.xml')) for x in tree.getroot().findall(f'w:{kind}Pr', NS)]
        for x in lost:
            tree.getroot().remove(x)
        if lost:
            tree.write(f, xml_declaration=True, encoding='UTF-8', standalone=True)

    def red_marks(self):
        """An open mark written with replace() turns red like the ones para() and set_cell() write."""
        for r in list(self.body.iter(W('r'))):
            color = r.find('w:rPr/w:color', NS)
            if color is not None and color.get(W('val')) == RED or any(x.tag not in (W('rPr'), W('t')) for x in r) or not re.search(MARK, text(r)):
                continue
            for new in self._runs(text(r), r.find('w:rPr', NS)):
                r.addprevious(new)
            r.getparent().remove(r)

    def loose_ends(self):
        """Word closes the contents field in the paragraph under the list. A list that closes itself leaves that second end behind."""
        depth = 0
        for f in list(self.body.iter(W('fldChar'))):
            depth += {'begin': 1, 'end': -1}.get(f.get(W('fldCharType')), 0)
            if depth < 0:
                r, depth = f.getparent(), 0
                r.remove(f)
                if all(x.tag == W('rPr') for x in r):
                    r.getparent().remove(r)

    def for_customer(self):
        """Take out what only the team should see. Wording and source codes are yours to clean; check_copy.py finds them."""
        self.quiet_opening()
        return {'comments': self.drop_comments(), 'add-in panels': self.drop_addins(), 'highlights': self.drop_highlight()}

    def _file_name_fields(self, name):
        """Word keeps showing the old file name in the header until its field is updated, so write the new one in."""
        for f in sorted(glob.glob(self._p('word/header*.xml')) + glob.glob(self._p('word/footer*.xml'))):
            tree, hit = etree.parse(f), False
            for p in tree.getroot().iter(W('p')):
                shown, state = [], ''
                for el in p.iter():
                    if el.tag == W('fldSimple') and 'FILENAME' in (el.get(W('instr')) or ''):
                        shown += list(el.iter(W('t')))
                    elif el.tag == W('fldChar'):
                        kind = el.get(W('fldCharType'))
                        state = 'code' if kind == 'begin' else 'shown' if kind == 'separate' and state == 'file' else ''
                    elif el.tag == W('instrText') and 'FILENAME' in (el.text or ''):
                        state = 'file'
                    elif el.tag == W('t') and state == 'shown':
                        shown.append(el)
                for i, t in enumerate(shown):
                    t.text, hit = name if not i else '', True
            if hit:
                tree.write(f, xml_declaration=True, encoding='UTF-8', standalone=True)

    def _forget(self, names):
        types = etree.parse(self._p('[Content_Types].xml'))
        for x in list(types.getroot()):
            if (x.get('PartName') or '')[1:] in names:
                types.getroot().remove(x)
        types.write(self._p('[Content_Types].xml'), xml_declaration=True, encoding='UTF-8', standalone=True)
        for n in names:
            if os.path.exists(self._p(n)):
                os.remove(self._p(n))
        self.names = [n for n in self.names if n not in names]

    def _drop_unused_media(self):
        """A picture taken off the page stays inside the file unless it is removed here."""
        xml = etree.tostring(self.root).decode()
        for r in list(self.rels.getroot()):
            if r.get('Type', '').endswith('/image') and f'"{r.get("Id")}"' not in xml:
                self.rels.getroot().remove(r)
        used = {os.path.basename(r.get('Target') or '') for r in self.rels.getroot()}
        for f in glob.glob(self._p('word/_rels/*.rels')):
            if not f.endswith('document.xml.rels'):
                used |= {os.path.basename(r.get('Target') or '') for r in etree.parse(f).getroot()}
        self._forget([n for n in self.names if n.startswith('word/media/') and os.path.basename(n) not in used])

    def new_version(self, version, date, by, change):
        """Write the version and date on the cover and add a row to the version table. The rows of older versions stay; a row that is
        there for this version already, as in a blank template, is filled in."""
        cover = next((p for p in self.body.iter(W('p')) if re.search(r'(?i)version\s*:?\s*[DFv]?\d', text(p))), None)
        if cover is not None:
            was = text(cover)
            self.replace(re.search(r'(?i)version\s*:?\s*(\S+)', was)[1], version, within=cover)
            day = re.search(r'\[DD Month YYYY\]|\d{1,2} [A-Za-zก-๙.]+ \d{4}', was)
            if day:
                self.replace(day[0], date, within=cover)
        table = next((t for t in self.body.iter(W('tbl')) if re.match(r'(?i)ver|เวอร์ชัน', text(next(t.iter(W('tc')))).strip())), None)
        if table is None:
            return 'cover only: this book has no version table'
        rows = table.findall('w:tr', NS)
        head = [text(c).strip().lower() for c in rows[0].findall('w:tc', NS)]
        cells = ['' for _ in head]
        for value, words in ((version, r'^ver|เวอร์ชัน'), (date, r'date|วันที่'), (by, r'by|author|operator|ผู้'), (change, r'desc|change|detail|remark|รายละเอียด|แก้ไข')):
            i = next((i for i, h in enumerate(head) if re.search(words, h) and not cells[i]), None)
            if i is not None:
                cells[i] = value
        used = [r for r in rows[1:] if text(r.findall('w:tc', NS)[0]).strip()]
        if used and text(used[-1].findall('w:tc', NS)[0]).strip() == version:
            for tc, value in zip(used[-1].findall('w:tc', NS), cells):
                if value:
                    self.set_cell(tc, value)
            return used[-1]
        new = self.row(used[-1] if used else rows[1], cells)
        (used[-1] if used else rows[0]).addnext(new)
        for r in rows[1:]:
            if r not in used and new.getnext() is r:  # one spare empty row makes room
                table.remove(r)
                break
        return new

    def placeholder(self, label, width_cm, height_cm):
        """A grey box where a picture is still to come; `check` counts it and set_picture() replaces it."""
        from PIL import Image, ImageDraw, ImageFont
        w, h = int(width_cm * 40), int(height_cm * 40)
        im = Image.new('RGB', (w, h), '#F1F3F8')
        d = ImageDraw.Draw(im)
        d.rectangle([1, 1, w - 2, h - 2], outline='#B8C0D0', width=2)
        for f in (*sorted(glob.glob(os.path.expanduser('~/.local/share/fonts/ba/THSarabunNew*old*.ttf'))), '/System/Library/Fonts/Supplemental/Tahoma.ttf', 'C:/Windows/Fonts/tahoma.ttf',
                  '/usr/share/fonts/truetype/noto/NotoSansThai-Regular.ttf', '/usr/share/fonts/truetype/tlwg/Garuda.ttf'):
            if os.path.exists(f):  # without a Thai font the box stays empty and only the alt text says what goes here
                d.text((w / 2, h / 2), label, font=ImageFont.truetype(f, max(12, min(26, int(1.6 * w / max(8, len(label)))))), fill='#5B6780', anchor='mm')
                break
        tmp = os.path.join(self.dir, 'grey.png')
        im.save(tmp)
        p = self.picture(tmp, width_cm, border=None)
        p.find('.//' + q('wp:docPr')).set('descr', 'PLACEHOLDER: ' + label)
        return p

    def take(self, other, els):
        """Copies of parts of another Book, pictures included, to put in with after(). Only between books with the same styles and lists,
        as the two Thai BRD templates are: elsewhere the look or the numbers would change without a word."""
        out, last = [], max([950000] + [int(d.get('id')) for d in self.root.iter(q('wp:docPr')) if (d.get('id') or '').isdigit()])
        files = {r.get('Id'): r.get('Target') for r in other.rels.getroot()}
        for el in els:
            new = self._clean(copy.deepcopy(el))
            for x in new.iter(W('pStyle'), W('rStyle'), W('tblStyle')):
                if x.get(W('val')) not in self.styles:
                    raise ValueError(f'this book has no style {x.get(W("val"))}: write the part with para() and table() instead')
            for x in new.iter(W('numId')):
                n = x.get(W('val'))
                if n != '0' and (n not in self.nums or self.levels.get(self.nums[n]) != other.levels.get(other.nums.get(n))):
                    raise ValueError(f'list {n} is another list in this book: write the part with para() and table() instead')
            for x in new.iter(q('a:blip')):
                file = other._p('word/' + files[x.get(q('r:embed'))])
                x.set(q('r:embed'), next(self.picture(file, 5).iter(q('a:blip'))).get(q('r:embed')))
                for twin in list(x):  # an svg twin belongs to the other book
                    x.remove(twin)
            for x in new.iter(q('wp:docPr')):
                last += 1
                x.set('id', str(last))
            out.append(new)
        return out

    def after(self, anchor, *els):
        for el in els:
            anchor.addnext(el)
            anchor = el
        return anchor

    def remove(self, *els):
        for el in els:
            el.getparent().remove(el)

    def replace(self, old, new, within=None, parts=('document', 'header', 'footer')):
        """Replace a text everywhere, across runs. Returns how many times."""
        n = 0
        roots = [(None, within if within is not None else self.root)]
        if within is None:
            for f in sorted(glob.glob(self._p('word/*.xml'))):
                if os.path.basename(f).startswith(tuple(x for x in parts if x != 'document')):
                    roots.append((f, etree.parse(f).getroot()))
        for f, root in roots:
            hit = 0
            for p in ([root] if root.tag == W('p') else root.iter(W('p'))):
                start = 0
                while True:
                    ts = [t for t in p.iter(W('t')) if t.text]
                    s = ''.join(t.text for t in ts).replace('\u00a0', ' ')
                    i = s.find(old.replace('\u00a0', ' '), start)
                    if i < 0:
                        break
                    start = i + len(new)
                    pos, first, run = 0, True, None
                    for t in ts:
                        a, b = pos, pos + len(t.text)
                        pos = b
                        lo, hi = max(a, i), min(b, i + len(old))
                        if lo < hi:
                            run = run if run is not None else (t.getparent(), text(t.getparent()))
                            t.text = t.text[:lo - a] + (new if first else '') + t.text[hi - a:]
                            t.set(SPACE, 'preserve')
                            first = False
                    if run and run[0].tag == W('r'):
                        self.by_script(next(run[0].iterancestors(W('p'))), *run)
                    hit += 1
            n += hit
            if f and hit:
                etree.ElementTree(root).write(f, xml_declaration=True, encoding='UTF-8', standalone=True)
        return n

    def _dates(self, new, name):
        f = self._p('docProps/core.xml')
        if os.path.exists(f):
            tree, now = etree.parse(f), datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
            for x in tree.getroot():
                if x.tag.endswith('}modified') or new and x.tag.endswith('}created'):
                    x.text = now
                stem = os.path.splitext(name)[0]
                bare = lambda t: re.sub(r'[ _]?[DF]\d+(\.\d+)*\w*$', '', t)
                if x.tag.endswith('}title') and x.text and ('template' in x.text.lower() and 'template' not in name.lower() or bare(x.text) == bare(stem)):
                    x.text = stem  # the title is the file name: a new version takes its own
                if x.tag.endswith('}subject') and x.text == 'Template' and 'template' not in name.lower():
                    x.text = ''
            tree.write(f, xml_declaration=True, encoding='UTF-8', standalone=True)

    def save(self, out, new=False):
        """new=True: a new document made from an older one, with its own creation date."""
        if os.path.exists(out) and out != self.saved:
            sys.exit(f'{out} is already there: give the new version its own number')
        self._dates(new, os.path.basename(out))
        self.mend()
        self.red_marks()
        self._drop_unused_media()
        self._drop_cover_picture()
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        self._file_name_fields(os.path.basename(out))
        self.tree.write(self._p('word/document.xml'), xml_declaration=True, encoding='UTF-8', standalone=True)
        self.rels.write(self._p('word/_rels/document.xml.rels'), xml_declaration=True, encoding='UTF-8', standalone=True)
        order = ['[Content_Types].xml'] + [n for n in dict.fromkeys(self.names) if n != '[Content_Types].xml']
        with zipfile.ZipFile(out + '.tmp', 'w', zipfile.ZIP_DEFLATED) as z:
            for n in order:
                if os.path.exists(self._p(n)):
                    z.write(self._p(n), n)
        os.replace(out + '.tmp', out)
        self.saved = out
        return out


# ---------------------------------------------------------------- pages and contents
TOLD = []


def fonts_here(path):
    """A render without the book's font breaks lines elsewhere, and then the page numbers are wrong too."""
    try:
        import fonts
        use = fonts.used(path)
        main = max(use, key=use.get)
        if not fonts.ready(main) and main not in TOLD:
            TOLD.append(main)
            print(f'{main} is not installed here, so pages and page numbers will be off: run fonts.py {os.path.basename(path)} first', file=sys.stderr)
    except (ImportError, OSError, ValueError):
        pass


def pdf(docx, outdir=None):
    fonts_here(docx)
    outdir = os.path.abspath(outdir or os.path.dirname(os.path.abspath(docx)))
    wrap = next(iter(glob.glob('/mnt/skills/public/docx/scripts/office/soffice.py') + glob.glob('/root/.claude/skills/synced/*/docx/scripts/office/soffice.py')), None)
    exe = [sys.executable, wrap] if wrap else [shutil.which('soffice') or shutil.which('libreoffice') or '/Applications/LibreOffice.app/Contents/MacOS/soffice']
    subprocess.run(exe + ['--headless', '--convert-to', 'pdf', '--outdir', outdir, docx], check=True, capture_output=True, timeout=600)
    return os.path.join(outdir, os.path.splitext(os.path.basename(docx))[0] + '.pdf')


def refresh_toc(path):
    """Rewrite the contents entries (levels the book already lists) from the headings, with page numbers from a render."""
    b = Book(path)
    toc = [p for p in b.body.iter(W('p')) if re.match(r'toc \d', b.names_of.get(b.style(p), ''))]
    stray = [p for p in toc if p.getparent() is not toc[0].getparent()]
    toc = [p for p in toc if p not in stray]
    for p in stray:
        print(f'left alone, but it has the look of a contents line: "{text(p)[:60]}"', file=sys.stderr)
    looks, own_look = {}, False
    if toc:
        depth = max(int(b.names_of[b.style(p)][4]) for p in toc)
        for p in toc:
            looks.setdefault(int(b.names_of[b.style(p)][4]), copy.deepcopy(p))
        b.thai_as_latin({b.style(p) for p in toc})
        instr = next((t.text for t in toc[0].iter(W('instrText')) if t.text and 'TOC' in t.text), ' TOC \\o "1-%d" \\h \\z \\u ' % depth)
    else:  # a contents field whose lines carry their own formatting instead of the TOC styles
        p = next((p for p in b.body.iter(W('p')) if any('TOC' in (t.text or '') for t in p.iter(W('instrText')))), None)
        if p is None:
            sys.exit('this book has no contents page')
        instr = next(t.text for t in p.iter(W('instrText')) if 'TOC' in (t.text or ''))
        depth, open_ = int((re.search(r'1-(\d)', instr) or [0, '3'])[1]), 0
        while p is not None:
            toc.append(p)
            open_ += sum({'begin': 1, 'end': -1}.get(f.get(W('fldCharType')), 0) for f in p.iter(W('fldChar')))
            if open_ <= 0:
                break
            p = p.getnext()
        line = next((copy.deepcopy(x) for x in toc if text(x).strip()), None)
        if line is None:
            sys.exit('the contents page is empty: update it once in Word first')
        own_look = True
        for lvl in range(1, depth + 1):
            looks[lvl] = copy.deepcopy(line)
            if lvl > 1:
                pp = looks[lvl].find('w:pPr', NS)
                for x in pp.findall('w:ind', NS):
                    pp.remove(x)
                ind = etree.Element(W('ind'))
                ind.set(W('left'), str(360 * (lvl - 1)))
                at = next((i for i, x in enumerate(pp) if x.tag.split('}')[1] in ('contextualSpacing', 'mirrorIndents', 'suppressOverlap', 'jc', 'textDirection', 'textAlignment', 'outlineLvl', 'rPr', 'sectPr')), len(pp))
                pp.insert(at, ind)
    entries, n, taken = [], 0, set()
    used = {x.get(W('name')) for x in b.root.iter(W('bookmarkStart'))}  # a book made here before has marks of this kind already
    for lvl, num, title, p in b.headings():
        if lvl > depth or not title:
            continue
        old = next((x for x in p.iter(W('bookmarkStart')) if (x.get(W('name')) or '').startswith('_Toc')), None)
        mark = old.get(W('name')) if old is not None else None
        if mark in taken:  # two headings with one mark would show the page of the second one twice
            old.getparent().remove(old)
            mark = None
        if not mark:
            while not mark or mark in used:
                n += 1
                mark = '_Toc9%07d' % n
            ids = [int(x.get(W('id'))) for x in b.root.iter(W('bookmarkStart')) if (x.get(W('id')) or '').isdigit()]
            s, e = etree.Element(W('bookmarkStart')), etree.Element(W('bookmarkEnd'))
            i = str(max(ids + [0]) + 1)
            s.set(W('id'), i), s.set(W('name'), mark), e.set(W('id'), i)
            pp = p.find('w:pPr', NS)
            pp.addnext(s) if pp is not None else p.insert(0, s)
            p.append(e)
        taken.add(mark)
        entries.append((lvl, num, title, mark))
    # the heading of the contents page itself ("Contents", "สารบัญ") stands right above the list
    own = [e[3] for e, p in zip(entries, [h[3] for h in b.headings() if h[0] <= depth and h[2]])
           if any(x is toc[0] for x in p.itersiblings()) or any(y is toc[0] for x in p.itersiblings() for y in x.iter(W("p")))][-1:]

    STAND_IN = '888'

    def write(pages):
        nonlocal toc
        place, parent = toc[0].getprevious(), toc[0].getparent()
        at = parent.index(toc[0])
        for p in toc:
            parent.remove(p)
        new = []
        for i, (lvl, num, title, mark) in enumerate(entries):
            like = looks.get(lvl) if lvl in looks else looks[max(looks)]
            p = etree.Element(W('p'))
            p.append(b._clean(copy.deepcopy(like.find('w:pPr', NS))))
            def field(target, kind, code=None):
                r = etree.SubElement(target, W('r'))
                if code is not None:
                    t = etree.SubElement(r, W('instrText'))
                    t.text = code
                    t.set(SPACE, 'preserve')
                else:
                    etree.SubElement(r, W('fldChar')).set(W('fldCharType'), kind)
            props = b._run_props(like) if own_look else None
            def word(target, s, tab=False):
                for thai, bit in scripts(s) if s and props is not None else [(False, s)]:
                    r = etree.SubElement(target, W('r'))
                    if props is not None:
                        r.append(set_thai(copy.deepcopy(props), thai))
                    else:
                        etree.SubElement(etree.SubElement(r, W('rPr')), W('noProof'))
                    if tab:
                        etree.SubElement(r, W('tab'))
                    else:
                        t = etree.SubElement(r, W('t'))
                        t.text = bit
                        t.set(SPACE, 'preserve')
            if i == 0:
                field(p, 'begin'), field(p, None, instr), field(p, 'separate')
            h = etree.SubElement(p, W('hyperlink'))
            h.set(W('anchor'), mark), h.set(W('history'), '1')
            tabbed = sum(1 for r in like.iter(W('r')) for _ in r.findall('w:tab', NS)) > 1  # number, tab, title, tab, page
            word(h, num if num and tabbed else (num + '  ' if num else '') + title)
            if num and tabbed:
                word(h, '', tab=True), word(h, title)
            word(h, '', tab=True)
            field(h, 'begin'), field(h, None, f' PAGEREF {mark} \\h '), field(h, 'separate')
            word(h, pages if isinstance(pages, str) else str(pages.get(mark, '')))
            field(h, 'end')
            if i == len(entries) - 1:
                field(p, 'end')
            new.append(p)
        for i, p in enumerate(new):
            parent.insert(at + i, p)
        toc = new
        b.loose_ends()
        b.quiet_opening()
        b.saved = path
        b.save(path)

    def pages_of(file):
        raw = subprocess.run(['pdftotext', '-layout', file, '-'], capture_output=True, text=True).stdout.split('\f')
        sheets, found, cur = [norm(s) for s in raw], {}, None
        first = norm(entries[0][1] + entries[0][2])
        # the contents page also holds every title, so the search starts after it: its lines are the ones that end with the stand-in number
        signed = [i for i, s in enumerate(raw) if re.search(rf'{STAND_IN}[ \t]*$', s, re.M)]
        if signed:
            last_toc = signed[0]
            while last_toc + 1 in signed:
                last_toc += 1
        else:
            last_toc = max([i for i, s in enumerate(sheets) if sum(norm(t) in s for _, _, t, _ in entries) > max(6, len(entries) // 6)] + [-1])
        cur = last_toc + 1
        for lvl, num, title, mark in entries:
            keys = [norm(num + title), norm(title)]
            hit = next((i for k in keys for i in range(cur, len(sheets)) if k in sheets[i]), None)
            if hit is None:
                hit = next((i for k in keys for i in range(0, last_toc + 1) if k in sheets[i] and (i < last_toc or mark in own)), None)
            else:
                cur = hit
            if hit is None:
                print('  page not found:', title)
            else:
                found[mark] = hit + 1
        return found, len(raw) - 1

    pages = {}
    with tempfile.TemporaryDirectory() as tmp:
        write(STAND_IN)  # every line of the new list is there while the pages are counted
        pages, total = pages_of(pdf(path, tmp))
        write(pages)
    print(f'{len(entries)} entries, {total} pages. The numbers come from a render: in Word, right-click the contents page and choose Update Field once to be sure')


def check(path):
    """What a reviewer notices first: two places in the same book that say different things."""
    b, say, todo = Book(path), [], []
    heads = b.headings()
    each = lambda xs: ', '.join(k + (f' ×{xs.count(k)}' if xs.count(k) > 1 else '') for k in dict.fromkeys(xs))
    paras = [p for p in b.body.iter(W('p')) if not re.match(r'toc \d', b.names_of.get(b.style(p), ''))]
    tables = [[[text(c).strip() for c in r.findall('w:tc', NS)] for r in t.findall('w:tr', NS)] for t in b.body.iter(W('tbl'))]

    # version: cover, last row of the version table, file name, header
    ver = re.compile(r'(?<![\w.])([DFv]\d+(?:\.\d+)+)(?![\d.]*\d)')
    first = next((i for i, p in enumerate(paras) if b.level(p)), 60)
    cover = next((m.group(1) for p in paras[:first] for m in [re.search(r'(?i)(?:version|เวอร์ชัน)\s*:?\s*([^\s\[\]]\S*)', text(p))] if m), None)
    log = next((t for t in tables if t and re.match(r'(?i)ver|เวอร์ชัน', t[0][0])), [])
    last = next((r[0] for r in reversed(log[1:]) if r[0]), None)
    name = os.path.basename(path)
    named = ver.findall(name.replace('_', ' '))
    seen = {k: v for k, v in (('cover', cover), ('version table', last), ('file name', named[-1] if named else None)) if v}
    if len(set(seen.values())) > 1:
        say.append('version differs: ' + ', '.join(f'{k} {v}' for k, v in seen.items()))
    for f in sorted(glob.glob(b._p('word/header*.xml')) + glob.glob(b._p('word/footer*.xml'))):
        raw = open(f, encoding='utf8').read()
        if 'FILENAME' in raw and not re.search(re.escape(os.path.splitext(name)[0]) + r'(?=\.docx|[^\w.-]|$)', text(etree.fromstring(raw.encode()))):  # Word may leave out .docx
            say.append(f'the page header still shows another file name: {text(etree.fromstring(raw.encode())).strip()[:80]}')

    # requirement and open-item IDs
    ids, where = {}, {}
    for t in tables:
        for r in t:
            m = re.match(r'^([A-Z]{2,4})-(\d+)([a-z]?)$', r[0]) if r else None
            if m:
                ids.setdefault(m.group(1), []).append(m.group(0))
                where[m.group(0)] = ' '.join(r[1:])
    for kind, got in ids.items():
        twice = sorted({x for x in got if got.count(x) > 1})
        if twice:
            say.append(f'{kind} used twice: ' + ', '.join(twice))
        size = [len(re.search(r'\d+', x).group()) for x in got]
        odd = [x for x, n in zip(got, size) if n != max(set(size), key=size.count)]
        if odd:
            say.append(f'{kind} written another way than the rest: ' + ', '.join(odd))
        n = [int(re.search(r'\d+', x).group()) for x in got]
        gap = [k for k in range(min(n), max(n)) if k not in n]
        if gap:
            say.append(f'{kind} numbers missing in the tables: ' + ', '.join(map(str, gap)))
    alltext = [text(p) for p in paras]
    listed = set(ids.get('TBC', []))
    used = {m for s in alltext for m in re.findall(r'\[(TBC-\d+)\]', s)}
    if used - listed:
        say.append('[TBC] marks with no row in the open items: ' + ', '.join(sorted(used - listed)))
    for prefix in [k for k in ids if k != 'TBC']:
        cited = {m for s in alltext for m in re.findall(prefix + r'-\d+[a-z]?', s)} - set(ids[prefix])
        if cited:
            say.append(f'{prefix} mentioned but not in any table: ' + ', '.join(sorted(cited)))

    # section and figure numbers
    have = {n.rstrip('.') for _, n, _, _ in heads if n}
    num = r'\d+(?:\.\d+)*'
    for s in alltext:
        for kind, run in re.findall(r'(หัวข้อ(?:ที่)?|บทที่|[Ss]ections?)\s*(' + num + r'(?:\s*(?:ถึง|และ|,|–|-|to|and)\s*' + num + ')*)', s):
            for ref in re.findall(num, run):
                if have and ref not in have and ('.' in ref or kind[0] not in 'Ss'):  # a whole number after "Section" is usually a law, not the book
                    say.append(f'points to section {ref}, which is not in the book: {re.sub(chr(10), " ", s)[:90]}')
    for word in ('ภาพที่', 'รูปที่', 'ตารางที่', 'Figure', 'Table'):
        caps = [int(m.group(1)) for s in alltext for m in [re.match(rf'^\s*{word}\s*(\d+)\s*[:.]', s)] if m]
        if caps and caps != list(range(1, len(caps) + 1)):
            say.append(f'{word} captions are not 1 to {len(caps)} in order: {caps[:40]}')
        for s in alltext:
            for n in re.findall(rf'{word}\s*(\d+)', s):
                if caps and int(n) > max(caps):
                    say.append(f'points to {word} {n}, the last one is {max(caps)}: {s[:90]}')

    # the contents page: every numbered heading is there, and its page numbers only go up
    toc = [(int(m.group(1)), text(p), [t.text or '' for t in p.iter(W('t'))][-1]) for p in b.body.iter(W('p'))
           for m in [re.match(r'toc (\d)', b.names_of.get(b.style(p), ''))] if m and text(p).strip()]
    shown = [norm(s) for _, s, _ in toc]
    gone = [f'{n} {t}' for lvl, n, t, _ in heads if toc and n and lvl <= max(x[0] for x in toc) and not any(norm(t) in s for s in shown)]
    if gone:
        say.append('not on the contents page yet (run toc): ' + ', '.join(x[:50] for x in gone[:6]) + (' ...' if len(gone) > 6 else ''))
    nums = [(int(n), s) for _, s, n in toc if n.strip().isdigit()]
    for (a_, _), (b_, s) in zip(nums, nums[1:]):
        if b_ < a_:
            say.append(f'contents page: page {a_} is followed by page {b_} at "{s[:50]}" (run toc)')
            break

    # headings with nothing under them, template leftovers
    for (lvl, n, t, p), nxt in zip(heads, heads[1:] + [None]):
        el, empty = p.getnext(), True
        while el is not None and el.tag != W('sectPr') and not (nxt and el is nxt[3]):
            if el.tag != W('p') or text(el).strip() or el.find('.//w:drawing', NS) is not None:
                empty = False
                break
            el = el.getnext()
        if empty and (nxt is None or nxt[0] <= lvl):
            say.append(f'nothing under the heading {n} {t}'.replace('  ', ' '))
    grey = [d.get('descr')[13:] for d in b.root.iter(q('wp:docPr')) if (d.get('descr') or '').startswith('PLACEHOLDER')]
    for f in sorted(glob.glob(b._p('word/header*.xml')) + glob.glob(b._p('word/footer*.xml'))):
        grey += [d.get('descr')[13:] + ' (page header)' for d in etree.parse(f).getroot().iter(q('wp:docPr')) if (d.get('descr') or '').startswith('PLACEHOLDER')]
    if grey:
        todo.append(f'{len(grey)} grey pictures: ' + each(grey))
    left = [m for s in alltext for m in re.findall(r'\[(?!TBC|ฟังไม่ชัด)[^\[\]]+\]', s)]
    if left:
        todo.append(f'{len(left)} texts in square brackets: ' + each(left))
    if not log and heads:  # a MOM has no headings and no version table
        say.append('no version table found')
    if any(re.match(r'(?i)(ตารางตรวจสอบย้อนกลับ|traceability matrix|เอกสารอ้างอิงและสัญลักษณ์|references? (&|and) notation)', t) for _, _, t, _ in heads):
        say.append('has a References & Notation or Traceability Matrix section, which the team leaves out')
    print(f'{name}: {len(heads)} headings, {len(tables)} tables, ' + ', '.join(f'{len(v)} {k}' for k, v in ids.items()))
    print('\n'.join('  - ' + x for x in dict.fromkeys(say)) if say else '  nothing disagrees')
    if todo:
        print('  still to fill in or confirm:\n' + '\n'.join('  · ' + x for x in todo))
    return len(say)


# ---------------------------------------------------------------- commands
def lines(path):
    b = Book(path)
    keep, out, ti = b.headings(), [], 0  # keep the paragraphs alive so their ids stay valid
    num = {id(p): n for _, n, _, p in keep}
    for el in b.body:
        inner = el.find('w:sdtContent', NS) if el.tag == W('sdt') else None
        for x in (list(inner) if inner is not None else [el]):
            if x.tag == W('p'):
                if b.style(x) and re.match(r'toc \d', b.names_of.get(b.style(x), '')):
                    continue
                out.append(('h' if b.level(x) else 'p', b.level(x), num.get(id(x), ''), text(x).strip(), len(list(x.iter(q('a:blip'))))))
            elif x.tag == W('tbl'):
                ti += 1
                rows = x.findall('w:tr', NS)
                out.append(('t', ti, len(rows), ' | '.join(text(c).strip()[:30] for c in rows[0].findall('w:tc', NS)), 0))
                out += [('c', ti, i, ' | '.join(text(c).strip() for c in r.findall('w:tc', NS)), len(list(r.iter(q('a:blip'))))) for i, r in enumerate(rows)]
    return out


def main(a):
    if len(a) < 2:
        sys.exit(__doc__)
    cmd, path = a[0], a[1]
    for f in a[1:3] if cmd == 'compare' else a[1:2]:
        if not os.path.isfile(f):
            sys.exit(f'no such file: {f}')
    if cmd == 'outline':
        for kind, x, y, t, img in lines(path):
            if kind == 'h' and t:
                print('  ' * (x - 1) + (f'{y} ' if y else '') + t)
            elif kind == 't':
                print(f'      [table {x}, {y} rows] {t}')
            elif kind == 'p' and (img or re.match(r'(ภาพที่|รูปที่|ตารางที่|Figure|Table)\s*\d', t)):
                print('      ' + (f'[{img} picture] ' if img else '') + t[:110])
    elif cmd == 'find':
        for word in a[2:]:
            hits, head = [], ''
            for kind, x, y, t, _ in lines(path):
                if kind == 'h' and t:
                    head = f'{y} {t}'.strip()
                if kind != 't' and word.lower() in t.lower():
                    hits.append(f"  {head[:60]} · {'table %s row %s' % (x, y) if kind == 'c' else 'text'}: {t[:160]}")
            print(f'"{word}": {len(hits)}')
            print('\n'.join(hits))
    elif cmd == 'compare':
        old, new = ([f'{k}|{t}' for k, _, _, t, _ in lines(p) if t and k != 't'] for p in a[1:3])
        for d in difflib.unified_diff(old, new, lineterm='', n=0):
            if d[:1] in '+-' and d[:3] not in ('+++', '---'):
                print(d[0], d[1:].split('|', 1)[1][:240])
        was, now = ({t: y for k, _, y, t, _ in lines(p) if k == 'h' and t and y} for p in a[1:3])
        moved = [f'{was[t]} -> {now[t]} {t}' for t in now if t in was and was[t] != now[t]]
        if moved:
            print('renumbered: ' + ' | '.join(moved))
    elif cmd == 'check':
        sys.exit(1 if check(path) else 0)
    elif cmd == 'toc':
        refresh_toc(path)
    elif cmd == 'pdf':
        print(pdf(path, a[2] if len(a) > 2 else None))
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    if hasattr(signal, 'SIGPIPE'):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    main(sys.argv[1:])
