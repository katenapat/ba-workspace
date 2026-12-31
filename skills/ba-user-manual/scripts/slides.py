#!/usr/bin/env python3
"""Turn a blank guide template (PPTX) into the guide of one system without changing how it looks.

  slides.py list  FILE.pptx                               slides, sections, pictures still to replace
  slides.py shots TEMPLATE.pptx 07_manual/manifest.xlsx [--drop 6,2.3A,3.1-03]
                                                          shot list: one row per picture, with its callouts and captions
  slides.py texts TEMPLATE.pptx 07_manual/texts.xlsx [--drop 6,2.3A]
                                                          every text the shot list doesn't have, to translate or adapt
  slides.py mentions FILE.pptx "substitute,draft" [--numbers] [--drop 6,2.3A]
                                                          sentences that speak of something, or that give a limit (times, days, sizes)
  slides.py check FILE.pptx                               what is left to do before it can go out

What to drop: a chapter (6), a section (2.3A), or one slide of a section by the number of a picture on it (3.1-03).

The templates are ready-made guides for a web system where people send in requests and others approve them. Each screen is a grey
drawing named "Screen 5.1-03" (section 5.1, third picture) and shows that number in its corner. Everything else is already in place:

  from slides import Deck, manifest
  d = Deck(S + '/assets/User_Guide_Template.pptx')
  d.drop('6', '2.3A')                                     # chapters or sections this system doesn't have; the rest is renumbered
  d.customer('ABC', system='ABC Request', portal='https://portal.example.com', support='help@example.com', logo='07_manual/logo.png')
  print(d.fill(manifest('07_manual/manifest.xlsx')))      # pictures by slot; callouts and captions where the row changes them
  d.new_section('3.9 Recall a Request', rows, after='3.8')
  print(d.contents())                                     # contents pages, page numbers, "see 6.3", "page 12"
  d.save('07_manual/User_Guide_ABC_EN_D1.0.pptx', final=True)

Needs python-pptx and Pillow, and openpyxl for the sheets.
"""
import copy
import datetime
import difflib
import functools
import os
import re
import signal
import subprocess
import sys

from lxml import etree
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.oxml.shapes.picture import CT_Picture

CM = 360000
MARK = 'BA template picture'                     # in the alt text and inside every picture that is still the template's
NO = re.compile(r'^(\d+)\.(\d+[A-Z]?)\s+(.*)$', re.S)
OPEN = re.compile(r'\[[^\[\]]{1,80}\]')            # [Customer], [10], [TBC]: everything in brackets is there to be filled in
P14 = '{http://schemas.microsoft.com/office/powerpoint/2010/main}'
AHYP = 'http://schemas.microsoft.com/office/drawing/2018/hyperlinkcolor'
SUPPORT = '[Support email]'                     # on the contact page of the templates
FILES = r'(?:pdf|png|jpe?g|hei[cf]|docx?|xlsx?|csv)'
LIMIT = re.compile(r'(?:\b\d+|\[n)\]?[\s-]*(?:[a-z]+\s){0,2}?(?:times?|seconds?|minutes?|hours?|days?|months?|years?|digits?|characters?|mb|images?|documents?|files?)\b'
                   r'|\bsections? \d|\b' + FILES + r'\b\W+(?:or |and )?\W*' + FILES + r'\b', re.I)


# ---------------------------------------------------------------- shapes
def words(shape):
    return ' '.join(shape.text_frame.text.split()) if shape.has_text_frame else ''


def norm(s):
    return re.sub(r'[^\w]+', ' ', s).strip().lower()


def plain(s):
    """Spaces and line ends don't count, capitals and quotes do."""
    return ' '.join(s.split())


def prop(shape):
    return shape._element.xpath('.//p:cNvPr')[0]


class Place:
    """A shape with its real place on the slide, groups resolved."""
    def __init__(self, shape, x0, y0, x1, y1, groups):
        self.shape, self.x0, self.y0, self.x1, self.y1, self.groups = shape, x0, y0, x1, y1, groups

    name = property(lambda s: s.shape.name)
    cx = property(lambda s: (s.x0 + s.x1) / 2)
    cy = property(lambda s: (s.y0 + s.y1) / 2)
    area = property(lambda s: (s.x1 - s.x0) * (s.y1 - s.y0))

    def holds(self, x, y, slack=0):
        return self.x0 - slack <= x <= self.x1 + slack and self.y0 - slack <= y <= self.y1 + slack


def places(shapes, ox=0, oy=0, kx=1.0, ky=1.0, groups=()):
    for s in shapes:
        l, t, w, h = (v or 0 for v in (s.left, s.top, s.width, s.height))
        x, y, w, h = ox + l * kx, oy + t * ky, w * kx, h * ky
        yield Place(s, x, y, x + w, y + h, groups)
        if s.shape_type == 6:
            f = s._element.grpSpPr.find(qn('a:xfrm'))
            o, e = f.find(qn('a:chOff')), f.find(qn('a:chExt'))
            sx = w / int(e.get('cx')) if int(e.get('cx')) else kx
            sy = h / int(e.get('cy')) if int(e.get('cy')) else ky
            yield from places(s.shapes, x - int(o.get('x')) * sx, y - int(o.get('y')) * sy, sx, sy, groups + (s,))


def tip(group):
    """Where the line of a callout ends (the dot), in the group's own share of its box: (0..1, 0..1)."""
    line = next(x for x in group.shapes if x._element.tag == qn('p:cxnSp'))
    f = line._element.spPr.find(qn('a:xfrm'))
    g = group._element.grpSpPr.find(qn('a:xfrm'))
    o, e = g.find(qn('a:chOff')), g.find(qn('a:chExt'))
    ln = line._element.spPr.find(qn('a:ln'))
    end = 'tail' if ln is None or ln.find(qn('a:tailEnd')) is not None and ln.find(qn('a:tailEnd')).get('type', 'none') != 'none' else 'head'
    fx, fy = f.get('flipH') == '1', f.get('flipV') == '1'
    if end == 'head':
        fx, fy = not fx, not fy
    x = int(f.find(qn('a:off')).get('x')) + (0 if fx else int(f.find(qn('a:ext')).get('cx')))
    y = int(f.find(qn('a:off')).get('y')) + (0 if fy else int(f.find(qn('a:ext')).get('cy')))
    w, h = int(e.get('cx')) or 1, int(e.get('cy')) or 1
    return (x - int(o.get('x'))) / w, (y - int(o.get('y'))) / h


def markup(paragraphs):
    """The text with **bold** marks, one line per paragraph."""
    out = []
    for p in paragraphs:
        parts = []
        for r in p.runs:
            t, b = r.text.replace('\v', '\n'), bold(r)
            if parts and (parts[-1][1] == b or not t.strip()):
                parts[-1][0] += t
            else:
                parts.append([t, b])
        line = ''
        for t, b in parts:
            core = t.strip()
            line += t.replace(core, f'**{core}**', 1) if b and core else t
        out.append(line)
    return '\n'.join(out).strip()


def bold(run):
    f = run._r.find(qn('a:rPr'))
    face = f.find(qn('a:latin')).get('typeface', '') if f is not None and f.find(qn('a:latin')) is not None else ''
    return bool(run.font.bold) or 'Bold' in face


def runs(slots):
    """5.2-01, 5.2-02, 5.2-03, 5.2A-01 -> 5.2-01 to 03, 5.2A-01"""
    out = []
    for s in slots:
        page, _, n = s.rpartition('-')
        if out and out[-1][0] == page and n.isdigit() and int(n) == int(out[-1][2]) + 1:
            out[-1][2] = n
        else:
            out.append([page, n, n])
    return ', '.join(f'{p}-{a}' + (f' to {b}' if a != b else '') for p, a, b in out)


def pieces(text):
    """'Click **"Submit"** to go on' -> [('Click ', False), ('"Submit"', True), (' to go on', False)]. Without ** the names in quotes are bold."""
    if '**' not in text:
        text = re.sub(r'("[^"\n]{1,60}"|“[^”\n]{1,60}”)', r'**\1**', text)
    return [(t, i % 2 == 1) for i, t in enumerate(re.split(r'\*\*', text)) if t]


@functools.lru_cache(None)
def plex():
    """The guides' font, to measure lines with; None where it isn't installed."""
    try:
        path = subprocess.run(['fc-match', '-f', '%{file}', 'IBM Plex Sans Thai:style=Regular'], capture_output=True, text=True).stdout
        return ImageFont.truetype(path, 100)
    except Exception:
        return None


# ---------------------------------------------------------------- the shot list
COLUMNS = ['page', 'slot', 'step', 'state', 'screen', 'image', 'source', 'env', 'callouts', 'caption_en', 'caption_th', 'data', 'note']


def manifest(path):
    """[row, ...] of the sheet `shots`. row['file'] is the picture's path, or '' while the row is open."""
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    ws = wb['shots'] if 'shots' in wb.sheetnames else wb.worksheets[0]
    head = [str(c.value or '').strip().lower() for c in ws[1]]
    here, out = os.path.dirname(os.path.abspath(path)), []
    for cells in ws.iter_rows(min_row=2, values_only=True):
        if any(cells):
            row = {k: '' if v is None else str(v).strip() for k, v in zip(head, cells) if k}
            name = row.get('image', '')
            file = os.path.join(here, name) if os.path.dirname(name) else os.path.join(here, 'images', name)
            row['file'] = file if name and os.path.exists(file) else ''
            out.append(row)
    return out


def parts(text):
    """A caption cell: one part per letter, ' | ' between them."""
    return [p.strip() for p in str(text or '').split(' | ')] if str(text or '').strip() else []


def spec(text):
    """'A=x,y; B=x0,y0,x1,y1; click=A; frame=B; left=B; box=x0,y0,x1,y1' -> ({'A': (..), ...}, {'click': [...], 'frame': [...], 'left': [...], ...})"""
    at, how = {}, {'click': [], 'frame': [], 'left': [], 'plain': [], 'box': []}
    for bit in filter(None, (b.strip() for b in str(text or '').split(';'))):
        k, v = (x.strip() for x in bit.split('=', 1))
        if k.lower() in how:
            how[k.lower()].append(v) if ',' in v and re.match(r'^[\d.]+,', v) else how[k.lower()].extend(x.strip() for x in v.split(','))
        else:
            at[k] = tuple(float(n) for n in v.split(','))
    return at, how


# ---------------------------------------------------------------- the deck
class Deck:
    def __init__(self, path):
        self.path, self.known, self.dropped, self.turned, self.grown, self.moved = path, {}, set(), {}, {}, {}
        self.p = Presentation(path)
        self.ids = self.p.slides._sldIdLst
        self.adopted = not any(x.name.startswith('Screen ') for s in self.p.slides for x in places(s.shapes))
        if self.adopted:
            self._adopt()
        self._kit()

    def _adopt(self):
        """A guide that carries no such names yet: name its pictures by section and place, and its callouts, frames, cursors and captions."""
        pics, small = {}, {}
        for s in self.p.slides:
            for x in places(s.shapes):
                e = x.shape._element
                blip = (e.xpath('.//a:blip') or [None])[0] if e.tag == qn('p:pic') else None
                rid = blip.get(qn('r:embed')) if blip is not None else None
                if rid:
                    x.image, x.w, x.h = s.part.related_part(rid).partname, (x.x1 - x.x0) / CM, (x.y1 - x.y0) / CM
                    pics.setdefault(s.slide_id, []).append(x)
                    if .5 < x.w < .9 and .6 < x.h < 1.1:
                        small[x.image] = small.get(x.image, 0) + 1
        hand = max(small, key=small.get) if small else None
        count = {}
        for no, _, slides in self.chapters():
            for s in slides[1:]:
                mine = pics.get(s.slide_id, [])
                big = [x for x in mine if x.w >= 3 and x.h >= 1.6 and x.w < 33 and x.y0 > 1.7 * CM]
                order = {id(x): i for i, x in enumerate(mine)}
                on = lambda a, b: a is not b and order[id(a)] > order[id(b)] and a.area < .8 * b.area and b.holds(a.cx, a.cy) and b.holds(a.x0, a.y0, .3 * CM) and b.holds(a.x1, a.y1, .3 * CM)
                key = self.no(s) or no or 'x'
                for x in sorted((x for x in big if not any(on(x, y) for y in big)), key=lambda x: (x.w * x.h < 25, round(x.x0 / CM) if x.w * x.h >= 25 else 0, x.y0)):
                    count[key] = count.get(key, 0) + 1
                    prop(x.shape).set('name', f'Screen {key}-{count[key]:02d}')
                for x in mine:
                    if x.image == hand and .5 < x.w < .9:
                        prop(x.shape).set('name', 'Cursor')
                for g in s.shapes:
                    e = g._element
                    ring = [''.join(t.text or '' for t in o.iter(qn('a:t'))).strip() for o in e.iter(qn('p:sp')) if o.find('.//' + qn('a:prstGeom')) is not None and o.find('.//' + qn('a:prstGeom')).get('prst') == 'ellipse']
                    letter = next((r for r in ring if 0 < len(r) <= 2), '')
                    if g.shape_type == 6 and letter:
                        said = any(len(words(x)) > 2 for x in g.shapes)
                        if said or e.find('.//' + qn('p:cxnSp')) is not None:
                            prop(g).set('name', ('Caption ' if said else 'Callout ') + letter)
                    elif e.tag == qn('p:sp') and e.find('.//' + qn('a:prstDash')) is not None and not words(g):
                        prop(g).set('name', 'Frame')
                    elif e.tag == qn('p:cxnSp') and .4 * CM < (g.width or 0) < 1.3 * CM and not g.height:
                        prop(g).set('name', 'Arrow')
                    elif big and g.has_text_frame and len(words(g)) > 12 and (g.top or 0) > 3.2 * CM:
                        prop(g).set('name', 'Caption -')
                for line in s._element.iter(qn('p:cxnSp')):              # tied to a shape of another callout: a render draws it across the slide
                    g = line.getparent()
                    own = {e.get('id') for e in g.iter(qn('p:cNvPr'))} if g.tag == qn('p:grpSp') else None
                    for tie in [e for e in line.iter(qn('a:stCxn'), qn('a:endCxn')) if own and e.get('id') not in own]:
                        tie.getparent().remove(tie)

    def _patches(self, x):
        """In such a guide: what was laid over a screenshot to correct it (covers, pasted dialogs, a dark layer)."""
        out, seen = [], False
        for p in places(x.slide.shapes):
            if p.shape._element is x.shape._element:
                seen = True
            elif seen and x.holds(p.x0, p.y0, .25 * CM) and x.holds(p.x1, p.y1, .25 * CM) and not re.match(r'(Screen|Callout|Caption|Cursor|Arrow|Frame)\b', p.name) \
                    and not any(re.match(r'(Callout|Caption) ', g.name) for g in p.groups) and p.shape.shape_type != 6 and p.shape._element.tag != qn('p:cxnSp'):
                out.append(p.shape._element)
        return out

    def _kit(self):
        """One of each piece, kept aside so that it is still there when its slide has been dropped."""
        k = self.kit = {}
        for s in self.p.slides:
            for x in places(s.shapes):
                n, g = x.name, x.shape
                if x.groups:
                    continue
                if n.startswith('Callout ') and g.shape_type == 6 and 'callout' not in k and len(g.shapes) == 2 and abs(tip(g)[1] - .5) < .1:
                    k['callout'] = copy.deepcopy(g._element)
                elif n == 'Frame' and g._element.tag == qn('p:sp'):
                    k.setdefault('frame', copy.deepcopy(g._element))
                elif n == 'Cursor' and 'cursor' not in k:
                    k['cursor'] = (copy.deepcopy(g._element), s.part.related_part(g._element.xpath('.//a:blip')[0].get(qn('r:embed'))))
                elif n == 'Arrow' and 'arrow' not in k:
                    k['arrow'] = copy.deepcopy(g._element)
                elif n.startswith('Caption ') and g.shape_type == 6 and len(g.shapes) == 2 and 'caption' not in k:
                    t = next((y for y in g.shapes if len(words(y)) > 2), None)
                    runs = [r for p in t.text_frame.paragraphs for r in p.runs] if t is not None else []
                    if any(bold(r) for r in runs) and any(not bold(r) and r.text.strip() for r in runs) and runs[0].font.size and runs[0].font.size.pt == 10:
                        k['caption'] = copy.deepcopy(g._element)
            two = self.screens(s)
            if len(two) == 2 and 'page' not in k and self.no(s) and abs(two[0].y0 - two[1].y0) < .1 * CM and all(15.3 * CM < x.x1 - x.x0 < 15.8 * CM and 10.8 * CM < x.y1 - x.y0 < 11.3 * CM for x in two):
                k['page'] = (s.slide_layout, s.part, [copy.deepcopy(x) for x in s.shapes._spTree if x.tag.split('}')[1] not in ('nvGrpSpPr', 'grpSpPr')])
        k['digits'] = {no: self._digit(ss[0]) for no, _, ss in self.chapters() if self._digit(ss[0])}

    # ------------------------------------------------------------ finding slides
    def number(self, slide):
        return [s.slide_id for s in self.p.slides].index(slide.slide_id) + 1

    def hidden(self, slide):
        return slide._element.get('show') == '0'

    def heading(self, slide):
        """The title shape: at the top left, else the biggest text on the slide."""
        texts = [x for x in places(slide.shapes) if x.shape.has_text_frame and words(x.shape) and not x.groups and x.y0 > 1.7 * CM]
        best = [x for x in texts if x.y0 < 3.6 * CM and x.x0 < 2 * CM]
        named = [x for x in best if NO.match(words(x.shape))]
        size = lambda x: max([r.font.size or 0 for p in x.shape.text_frame.paragraphs for r in p.runs] + [0])
        return (named or best or sorted(texts, key=size, reverse=True) or [None])[0]

    def title(self, slide):
        h = self.heading(slide)
        return words(h.shape) if h else ''

    def no(self, slide):
        m = NO.match(self.title(slide))
        return f'{m.group(1)}.{m.group(2)}' if m else ''

    def is_contents(self, slide):
        return any(re.match(r'^(table of )?contents|^สารบัญ', words(x), re.I) for x in slide.shapes)

    def _contact(self, slide):
        """The closing page: a support address and no pictures."""
        return not self.no(slide) and not self.screens(slide) and any('@' in words(x) or SUPPORT in words(x) for x in slide.shapes)

    def _dividers(self):
        out = []
        for i, s in enumerate(self.p.slides):
            t = [words(x) for x in s.shapes if words(x)]
            if i > 1 and len(t) == 1 and not self.screens(s):
                out.append((t[0], i))
        return out

    def chapters(self):
        """[(number, title, slides)], a divider and what follows it. Hidden chapters come last with number ''."""
        ss, marks, out = list(self.p.slides), self._dividers(), []
        for k, (title, i) in enumerate(marks):
            end = marks[k + 1][1] if k + 1 < len(marks) else len(ss)
            mine = [s for s in ss[i:end] if not self._contact(s)]
            own = next((self.no(s).split('.')[0] for s in mine[1:] if self.no(s)), str(k + 1))
            out.append(('' if self.hidden(ss[i]) else own, title, mine))
        return out

    def sections(self, hidden=False):
        """[(number, title without number, slides)] in reading order; one entry per title."""
        out = []
        for no, _, slides in self.chapters():
            for s in slides[1:]:
                t = self.title(s)
                if t and (hidden or not self.hidden(s)):
                    m = NO.match(t)
                    key = (f'{m.group(1)}.{m.group(2)}' if m else '', m.group(3) if m else t)
                    if out and out[-1][:2] == key and out[-1][3] == no:
                        out[-1][2].append(s)
                    else:
                        out.append((*key, [s], no))
        return [x[:3] for x in out]

    def find(self, part):
        """The first slide of a section ('5.2'), or the first slide that says the words."""
        for no, title, ss in self.sections(hidden=True):
            if part == no or f'{no} {title}'.startswith(part):
                return ss[0]
        for s in self.p.slides:
            if not self.is_contents(s) and any(part in words(x.shape) for x in places(s.shapes)):
                return s
        raise KeyError(f'no slide says {part!r}')

    def screens(self, slide=None):
        """The pictures to replace: [Place, ...] named 'Screen 5.1-03'."""
        out = []
        for s in [slide] if slide is not None else self.p.slides:
            mine = [x for x in places(s.shapes) if x.name.startswith('Screen ')]
            for x in mine:
                x.slide, x.slot = s, x.name[7:]
            out += sorted(mine, key=lambda x: int(re.search(r'(\d*)$', x.slot).group(1) or 0))
        return out

    def pieces(self):
        """{name: [Place, ...]} of the small pieces of screens beside the pictures: status tags, cards, the More menu, search lists."""
        out = {}
        for s in self.p.slides:
            for x in places(s.shapes) if not self.hidden(s) else ():
                if x.name.startswith('Piece '):
                    x.slide = s
                    out.setdefault(x.name[6:], []).append(x)
        return out

    def open(self, x):
        """Is it still the template's picture?"""
        r = x.shape._element.xpath('.//a:blip')[0].get(qn('r:embed'))
        return MARK in (prop(x.shape).get('descr') or '') or bool(r) and MARK.encode() in x.slide.part.related_part(r).blob[:600]

    # ------------------------------------------------------------ adding and removing slides
    def _section_list(self):
        return next(self.p.part._element.iter(P14 + 'sectionLst'), None)

    def copy(self, slide, after=None):
        """A copy of a slide with everything on it, placed after `after` (default: the original)."""
        body = [copy.deepcopy(x) for x in slide.shapes._spTree if x.tag.split('}')[1] not in ('nvGrpSpPr', 'grpSpPr')]
        return self._add(slide.slide_layout, slide.part, body, after or slide)

    def _add(self, layout, source, body, after):
        self.p.part.rename_slide_parts([e.rId for e in self.ids])  # after a removal two slides would get the same file name
        new = self.p.slides.add_slide(layout)
        for x in list(new.shapes):
            x._element.getparent().remove(x._element)
        for x in body:
            new.shapes._spTree.append(copy.deepcopy(x))
        for el in new.shapes._spTree.iter():
            for a, v in list(el.attrib.items()):
                if a.startswith('{%s}' % RT_NS) and v in source.rels:
                    rel = source.rels[v]
                    el.set(a, new.part.relate_to(rel.target_ref if rel.is_external else rel._target, rel.reltype, is_external=rel.is_external))
        entry = self.ids[-1]
        self.ids.remove(entry)
        self.ids.insert(self.number(after), entry)
        for sec in (self._section_list() if self._section_list() is not None else ()):
            for e in sec.iter(P14 + 'sldId'):
                if e.get('id') == str(after.slide_id):
                    n = copy.deepcopy(e)
                    n.set('id', str(new.slide_id))
                    e.addnext(n)
                    return new
        return new

    def remove(self, slide):
        entry = next(e for e in self.ids if int(e.get('id')) == slide.slide_id)
        if self._section_list() is not None:
            for e in [e for e in self._section_list().iter(P14 + 'sldId') if e.get('id') == entry.get('id')]:
                those = e.getparent()
                those.remove(e)
                if not len(those) and len(self._section_list()) > 1:     # a chapter that is gone leaves no empty heading in the slide list
                    those.getparent().getparent().remove(those.getparent())
        self.p.part.drop_rel(entry.get(qn('r:id')))
        self.ids.remove(entry)

    def _named_slides(self, what):
        """{slide id: slide} of these chapters ('6'), sections ('2.3B', or a title) and pictures ('3.1-03': the slide it stands on)."""
        what, gone, found = [str(w).strip() for w in what], {}, set()
        named = [((no, title, f'{no} {title}'), slides) for no, title, slides in [*self.chapters(), *self.sections(hidden=True)]]
        for names, slides in named + [((x.slot,), [x.slide]) for x in self.screens()]:
            hit = {w for w in what if w and w in names}
            if hit:
                gone.update((s.slide_id, s) for s in slides)
                found |= hit
        lost = [w for w in what if w not in found]
        if lost:
            raise KeyError(f"not in this deck: {', '.join(lost)}")
        return gone

    def _steps(self, gone):
        """{slide id: n}: the letters of a slide move back by n where slides go that they ran on from. 3.2 ends with D and 3.3 starts with E:
        without 3.2 it starts with A."""
        out = {}
        for _, _, slides in self.chapters():
            ends, last, before = {}, 0, (64, False)          # {(5.2, last letter of a slide): (what it is now, does a slide still show it)}
            for s in slides[1:] if 0 < sum(s.slide_id in gone for s in slides) < len(slides) else ():
                on = sorted(ord(q.name[8:]) for q in self._lettered(s))
                if not on:
                    continue
                a, z, part = on[0], on[-1], re.match(r'[\d.]*', self.no(s)).group(0)
                again = a > 65 and a == last                 # the last letter of the slide before, once more
                run = before if again or a == last + 1 else ends.get((part, a - 1))      # 5.2B and 5.2C both go on from 5.2
                again = again and run[1]
                first = a if a == 65 or not run else run[0] + (not again)
                if s.slide_id in gone:
                    before = (first, z == a) if again else (first - 1, False)
                else:
                    before = (z - a + first, True)
                    if first != a:
                        out[s.slide_id] = a - first
                ends[part, z], last = before, z
        return out

    @staticmethod
    def _lettered(slide):
        """The callouts and captions of a slide that have a letter."""
        return [q for q in places(slide.shapes) if re.fullmatch('(Caption|Callout) [A-Z]', q.name) and not q.groups]

    @staticmethod
    def _back(text, n):
        """The callouts of a row with their letters n places further to the front."""
        return re.sub(r'(?<![A-Za-z])[A-Z](?![A-Za-z])', lambda m: chr(ord(m.group(0)) - n), text) if n else text

    def drop(self, *what, renumber=True):
        """Take out chapters ('6'), sections ('2.3B') and single slides of a section ('3.1-03', a picture on it). What comes after moves up:
        chapters, sections, references in the text, letters that ran on. A reference to something that is gone stays as [3.6] for check()."""
        before, gone = [no for no, _, _ in self.sections()], self._named_slides(what)
        steps = self._steps(gone)
        for s in [s for s in self.p.slides if s.slide_id in steps]:
            n = steps[s.slide_id]
            for q in self._lettered(s):
                self._letter(q, chr(ord(q.name[8:]) - n))
            self.turned.update({x.slot: self.turned.get(x.slot, 0) + n for x in self.screens(s)})
        for s in gone.values():
            self.dropped |= {x.slot for x in self.screens(s)}
            self.remove(s)
        for no, _, slides in self.chapters():    # a divider with nothing behind it goes too
            if len(slides) == 1:
                self.remove(slides[0])
        self.dropped |= set(before) - {no for no, _, _ in self.sections()}
        if renumber:
            self._renumber(before)

    def show(self, title, after):
        """Bring a hidden chapter of a team's own template back behind a section and number it on from there:
        show('Sign in with a code', after='2.2') makes its sections 2.3, 2.4 and so on."""
        slides = next((ss for no, t, ss in self.chapters() if not no and t == title), None)
        last = next((ss[-1] for no, _, ss in reversed(self.sections()) if no == after), None)
        if not slides or not last:
            raise KeyError(f'no hidden chapter {title!r}' if not slides else f'no section {after}')
        chapter, n, new, order = after.split('.')[0], int(re.search(r'\.(\d+)', after).group(1)), {}, self._section_list()
        for s in slides[1:]:
            if self.no(s) not in new:
                new[self.no(s)] = f'{chapter}.{n + len(new) + 1}'
            for p in self.heading(s).shape.text_frame.paragraphs:
                full = ''.join(r.text for r in p.runs)
                if NO.match(full.strip()):
                    self._put(p, full, re.sub(r'\d+\.\d+[A-Z]?', new[self.no(s)], full, count=1))
            s._element.attrib.pop('show')
            entry = next(e for e in self.ids if int(e.get('id')) == s.slide_id)
            self.ids.remove(entry)
            self.ids.insert(self.number(last), entry)
            at = {e.get('id'): e for e in order.iter(P14 + 'sldId')} if order is not None else {}
            if str(s.slide_id) in at and str(last.slide_id) in at:
                at[str(last.slide_id)].addnext(at[str(s.slide_id)])
            last = s
        self.remove(slides[0])
        return list(new.values())

    def keep(self, *numbers):
        """Only these chapters; cover, contents and contact page stay."""
        self.drop(*[no for no, _, _ in self.chapters() if no and no not in map(str, numbers)], renumber=False)

    def _digit(self, divider):
        """The element of the big number on a divider and the parts it shows."""
        pic = next((x for x in divider.shapes if x._element.tag == qn('p:pic') and x.width > 6 * CM and x.height > 9 * CM), None)
        return pic and (pic._element, divider.part)

    def _renumber(self, before):
        """Close the gaps after a drop. before: the section numbers there were."""
        step, left = {}, [no for no, _, _ in self.sections()]
        split = lambda no: re.fullmatch(r'(\d+)\.(\d+)([A-Z]?)', no)
        before, left = [list(dict.fromkeys(n for n in nos if split(n))) for nos in (before, left)]
        for k, (no, _, slides) in enumerate([c for c in self.chapters() if c[0]], 1):
            if no != str(k):
                old = self._digit(slides[0])
                if old and str(k) in self.kit['digits']:
                    el, part = self.kit['digits'][str(k)]
                    twin = copy.deepcopy(el)
                    old[0].addprevious(twin)
                    old[0].getparent().remove(old[0])
                    for e in twin.iter():
                        for a, v in list(e.attrib.items()):
                            if a.startswith('{%s}' % RT_NS) and v in part.rels:
                                e.set(a, slides[0].part.relate_to(part.rels[v]._target, part.rels[v].reltype))
            was, now = ([split(n) for n in nos if n.split('.')[0] == no] for nos in (before, left))
            free = list(dict.fromkeys(m[2] for m in was))        # the numbers this chapter had: what is left takes the first of them
            for main, new in zip(dict.fromkeys(m[2] for m in now), free):
                tails = [m[3] for m in was if m[2] == main]
                for tail, m in zip(tails, [m for m in now if m[2] == main]):
                    step[m[0]] = f'{k}.{new}{tail}'
        gone = {n: f'[{n}]' for n in before if n not in step}
        self.moved = {n: {**step, **gone}.get(v, v) for n, v in (self.moved or {n: n for n in before}).items()}
        if not gone and all(k == v for k, v in step.items()):
            return
        for no, _, slides in self.chapters():
            for s in slides:
                for x in places(s.shapes):
                    g = x.shape
                    if x.name.startswith('Page ref '):         # picture numbers stay as they are: they are the key to the shot list
                        prop(g).set('name', re.sub(r'(?<=[ ,])\d+\.\d+[A-Z]?', lambda m: step.get(m[0], m[0]), x.name))
                    if g.has_text_frame and (no or not self.hidden(s)):
                        for p in g.text_frame.paragraphs:
                            full = ''.join(r.text for r in p.runs)
                            head = self.heading(s) and g is self.heading(s).shape or NO.match(full.strip()) and g.top < 4 * CM
                            done = re.sub(r'^(\s*)(\d+\.\d+[A-Z]?)(?=\s)', lambda m: m[1] + step.get(m[2], m[2]), full) if head else full
                            done = self._refer(done, {**step, **gone})
                            if done != full:
                                self._put(p, full, done)

    @staticmethod
    def _refer(text, to):
        """The section numbers a sentence points at ("see 3.6", "ดูข้อ 3.6")."""
        return re.sub(r'(\b(?:[Ss]ee|follow|with|continued|[Ss]ection)\s|(?:ดู|ตาม|ข้อ)\s?)(\d+\.\d+[A-Z]?)(?![\w.]*\d)', lambda m: m[1] + to.get(m[2], m[2]), text)

    @staticmethod
    def _put(p, full, done):
        """Change only the characters that differ, so every run keeps its look."""
        a = 0
        while a < min(len(full), len(done)) and full[a] == done[a]:
            a += 1
        b = 0
        while b < min(len(full), len(done)) - a and full[-1 - b] == done[-1 - b]:
            b += 1
        lo, hi, new, pos, first = a, len(full) - b, done[a:len(done) - b], 0, True
        for r in p.runs:
            s, e = pos, pos + len(r.text)
            pos = e
            if s <= lo <= e and first and (lo < e or lo == hi == e or lo == s):
                r.text = r.text[:lo - s] + new + r.text[max(lo, min(hi, e)) - s:]
                first = False
            elif not first and s < hi:
                r.text = r.text[max(0, min(hi, e) - s):]

    # ------------------------------------------------------------ texts
    def replace(self, old, new, slide=None):
        """Replace a text everywhere, keeping the look of the run where it starts. Returns how many times."""
        n = 0
        for s in [slide] if slide is not None else list(self.p.slides):
            for x in places(s.shapes):
                for p in x.shape.text_frame.paragraphs if x.shape.has_text_frame else []:
                    start = 0
                    while True:
                        full = ''.join(r.text for r in p.runs)
                        i = full.find(old, start)
                        if i < 0:
                            break
                        pos, first = 0, True
                        for r in p.runs:
                            a, b = pos, pos + len(r.text)
                            pos = b
                            lo, hi = max(a, i), min(b, i + len(old))
                            if lo < hi:
                                r.text = r.text[:lo - a] + (new if first else '') + r.text[hi - a:]
                                first = False
                        start, n = i + len(new), n + 1
        return n

    def customer(self, name, portal='', back_office='', support='', logo=False, system=''):
        """The customer's name, the system's name, addresses and logo everywhere. What isn't given keeps its [box], and check() names it.
        logo=None takes the logo boxes out (a guide for no one in particular)."""
        for box, value in (('[Customer]', name), ('[System Name]', system), ('[Web portal URL]', portal), ('[Back office URL]', back_office), (SUPPORT, support)):
            if value:
                self.known[box] = value                  # the shot list still says [Customer]: see _named
                self.replace(box, value)
                self._link(value, box)
        if logo is not False:
            self.logo(logo)

    def _named(self, text):
        for box, value in self.known.items():
            text = text.replace(box, value)
        return text

    def _link(self, value, box):
        for s in self.p.slides:
            for x in places(s.shapes):
                for p in x.shape.text_frame.paragraphs if x.shape.has_text_frame else []:
                    for r in p.runs:
                        t = r.text.strip()
                        if r.hyperlink.address == 'mailto:' + box:
                            r.hyperlink.address = 'mailto:' + value
                        elif value.startswith('http') and t.startswith(value) and ' ' not in t and not r.hyperlink.address:
                            r.hyperlink.address = t
                            self._ink(r)
                        elif '@' in value and t == value and not r.hyperlink.address:
                            r.hyperlink.address = 'mailto:' + value
                            self._ink(r)

    @staticmethod
    def _ink(run):
        """The link keeps the colour of its text: the link colour of the theme can't be read on a dark slide."""
        link = run._r.find('.//' + qn('a:hlinkClick'))
        clr = etree.SubElement(etree.SubElement(etree.SubElement(link, qn('a:extLst')), qn('a:ext'), uri='{A12FA001-AC4F-418D-AE19-62706E023703}'),
                               '{%s}hlinkClr' % AHYP, nsmap={'ahyp': AHYP})
        clr.set('val', 'tx')

    def mentions(self, *about, numbers=False):
        """The sentences that speak of something ('draft', 'substitute'), or with numbers=True give a limit a customer can set differently.
        Each with where to change it: a picture's number and letter (its row in the shot list), else `texts` (the sheet of `slides.py texts`)."""
        hit = [re.compile(rf'(?<!\w){re.escape(w)}(?!\w)' if len(w) < 4 else re.escape(w), 0 if len(w) < 4 else re.I) for w in about] + [LIMIT] * numbers
        out = {}
        for i, s in enumerate(self.p.slides, 1):
            if self.is_contents(s) or self.hidden(s):                    # the contents follow the titles
                continue
            row = {q.shape._element: f'{x.slot} {k}'.rstrip(' -') for x in self.screens(s) for k, q in self._for(x)}
            for x in places(s.shapes):
                t = words(x.shape)
                title = NO.match(t)                                      # the 5.2 of a title is no limit
                m = next((f for f in (h.search(title.group(3) if title else t) for h in hit) if f), None)
                if m:
                    a = max(0, t.find(m.group(0)) - 70)
                    where = row.get((x.groups[0] if x.groups else x.shape)._element, 'texts')
                    out.setdefault((where, ('...' if a else '') + t[a:a + 170]), []).append(i)
        return [f"slide {', '.join(map(str, v[:4]))}{f' and {len(v) - 4} more' if len(v) > 4 else ''}, {w}: {t}" for (w, t), v in out.items()]

    def logo(self, file):
        """The customer's logo in every [Logo] tile, whole and centred: on the slides and on the layouts new slides are made from."""
        for s in self._sheets():
            for box in [x for x in s.shapes if words(x) == '[Logo]']:
                if file:
                    w, h = Image.open(file).size
                    k = min(box.width * .8 / w, box.height * .8 / h)
                    n = max(int(e.get('id')) for e in s._element.iter(qn('p:cNvPr'))) + 1
                    pic = CT_Picture.new_pic(n, 'Customer logo', 'Customer logo', s.part.get_or_add_image_part(file)[1],
                                             box.left + int((box.width - w * k) / 2), box.top + int((box.height - h * k) / 2), int(w * k), int(h * k))
                    box._element.addnext(pic)
                    self._text(box, '')
                else:
                    box._element.getparent().remove(box._element)

    def _sheets(self):
        """The slides, their layouts and the master."""
        return [*self.p.slides, *(s for m in self.p.slide_masters for s in (m, *m.slide_layouts))]

    @staticmethod
    def _text(shape, text):
        """New text in the look of the first run."""
        ps = shape.text_frame.paragraphs
        p = next(p for p in ps if p.runs)
        p.runs[0].text = text
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
        for br in p._p.findall(qn('a:br')):
            p._p.remove(br)
        for q in ps:
            if q._p is not p._p:
                q._p.getparent().remove(q._p)

    def _write(self, shape, text):
        """Text with **bold** marks and line breaks, in the look the shape already has. A line that stays as it was keeps its colours too."""
        body = shape.text_frame._txBody
        ps = [p for p in shape.text_frame.paragraphs]
        mine = lambda r: copy.deepcopy(r._r.get_or_add_rPr())
        def of(runs):                                    # the look of plain and of bold text, None where there is no such text
            said = lambda b: next((r for r in runs if bool(bold(r)) == b and re.search(r'\w', r.text)), None)
            return {b: mine(r) if r is not None else None for b, r in ((False, said(False)), (True, said(True)))}
        def whole(have):
            out = {b: have[b] if have[b] is not None else self._weight(copy.deepcopy(have[not b]), b) for b in (False, True)}
            for look in out.values() if re.search('[ก-๙]', str(text)) else ():
                look.attrib.pop('spc', None)             # spaced-out capitals: Thai falls apart in it
            return out
        runs, lines = [r for p in ps for r in p.runs], str(text).split('\n')
        every = of(runs)
        if every[False] is None and every[True] is None:
            every[False] = mine(runs[0])
        old = [(copy.deepcopy(p._p), of(p.runs), plain(markup([p]))) for p in ps if p.runs]
        for p in ps:
            body.remove(p._p)
        like = {i: (tag, a + i - c, max(0, min(a + i - c, b - 1))) for tag, a, b, c, d in
                difflib.SequenceMatcher(None, [x[2] for x in old], [plain(x) for x in lines], False).get_opcodes() for i in range(c, d)}
        for i, line in enumerate(lines):
            tag, n, m = like[i]
            q, own = copy.deepcopy(old[m][0]), old[m][1]
            body.append(q)
            if tag == 'equal':
                continue
            looks = whole({b: own[b] if n == m and tag == 'replace' and own[b] is not None else every[b] for b in every})
            for c in list(q):
                if c.tag != qn('a:pPr'):
                    q.remove(c)
            for t, b in pieces(line):
                r = q.makeelement(qn('a:r'), {})
                r.append(copy.deepcopy(looks[b]))
                r.append(q.makeelement(qn('a:t'), {}))
                r[-1].text = t
                q.append(r)

    @staticmethod
    def _weight(rpr, strong):
        for tag in ('a:latin', 'a:ea', 'a:cs'):          # some guides write the weight into the name of the font
            f = rpr.find(qn(tag))
            m = f is not None and re.fullmatch(r'(.+) (?:Regular|Medium|SemiBold|Bold)', f.get('typeface', ''))
            if m:
                f.set('typeface', m.group(1))
                f.attrib.pop('panose', None)
        rpr.attrib.pop('b', None)
        if strong:
            rpr.set('b', '1')
        return rpr

    # ------------------------------------------------------------ pictures
    def picture(self, x, file, alt=''):
        """Put a real screen where a template picture is: same place, width and shadow. A longer screen is cut at the bottom, a longer
        small piece gets narrower instead."""
        slide, pic = x.slide, x.shape
        for e in self._patches(x) if self.adopted else [p.shape._element for p in places(slide.shapes) if p.name == 'Patch' and x.holds(p.cx, p.cy)]:
            e.getparent().remove(e)
        if pic._element.tag != qn('p:pic'):      # drawn in the template: the real one takes its place
            name, old = x.name, pic._element
            x.shape = pic = slide.shapes.add_picture(file, int(x.x0), int(x.y0), int(x.x1 - x.x0), int(x.y1 - x.y0))
            prop(pic).set('name', name)
            old.addprevious(pic._element)
            old.getparent().remove(old)
        part, rid = slide.part.get_or_add_image_part(file)
        w, h = Image.open(file).size
        blip = pic._element.xpath('.//a:blip')[0]
        blip.set(qn('r:embed'), rid)
        for e in blip.findall(qn('a:extLst')):
            blip.remove(e)
        fw, fh = pic.width, pic.height
        l, t = pic.left, pic.top
        pic.crop_left = pic.crop_right = pic.crop_top = pic.crop_bottom = 0
        real = fw * h / w
        if real > fh * 1.015 and x.name.startswith('Piece '):
            l, fw = int(l + (fw - fh * w / h) / 2), int(fh * w / h)
        elif real > fh * 1.015:
            pic.crop_bottom = 1 - fh / real
        else:
            fh = int(real)
        pic.left, pic.top, pic.width, pic.height = l, t, fw, fh
        prop(pic).set('descr', alt or f'Screen for {self.title(slide)}')
        x._size = (w, h)
        return x

    def _owner(self, slide, px, py):
        """The picture a point lies on: the smallest one, because dialogs lie on pages."""
        on = [s for s in self.screens(slide) if s.holds(px, py, .25 * CM)]
        return min(on, key=lambda s: s.area) if on else None

    def _marks(self, x):
        """Callouts, frames and cursors that belong to a picture: [(kind, letter, Place, tip)]"""
        out = []
        for p in places(x.slide.shapes):
            if p.name.startswith('Callout '):
                g = p.shape
                if g.shape_type == 6:
                    u, v = tip(g)
                    at = (p.x0 + u * (p.x1 - p.x0), p.y0 + v * (p.y1 - p.y0))
                    who = self._owner(x.slide, *at)
                    if who and who.slot == x.slot:
                        out.append(('callout', p.name[8:], p, at))
            elif p.name in ('Frame', 'Cursor'):
                who = self._owner(x.slide, p.cx, p.cy)
                if who and who.slot == x.slot:
                    out.append((p.name.lower(), '', p, (p.cx, p.cy)))
        return out

    @staticmethod
    def _px(x, at, size, dot=False):             # a dot may stand just outside the picture, on a small piece below it
        near = lambda v: v if dot and (-.03 < v < -.01 or 1.01 < v < 1.03) else min(max(v, 0), 1)
        return tuple(round(near(v) * n) for v, n in (((at[0] - x.x0) / (x.x1 - x.x0), size[0]), ((at[1] - x.y0) / (x.y1 - x.y0), size[1])))

    def boxes(self, x, size=None):
        """The callouts of a picture as the manifest writes them, in pixels of a 2x capture."""
        size = size or (2880, round(2880 * (x.y1 - x.y0) / (x.x1 - x.x0)))
        marks, out, frames, left, clicks = self._marks(x), [], [], [], []
        calls = sorted((m for m in marks if m[0] == 'callout'), key=lambda m: (m[1], m[3][1]))
        own = {}                                 # a frame goes with one letter, the one on the middle of its side; other letters on it keep their dots
        for f in sorted((m[2] for m in marks if m[0] == 'frame'), key=lambda f: f.area):
            on = [m for m in calls if id(m[2]) not in own and f.holds(*m[3], .35 * CM)]
            if on:
                own[id(min(on, key=lambda m: min(abs(m[3][0] - f.x0), abs(m[3][0] - f.x1)) + abs(m[3][1] - f.cy))[2])] = f
        for _, letter, p, at in calls:
            f = own.get(id(p))
            if f:
                a, b = self._px(x, (f.x0, f.y0), size), self._px(x, (f.x1, f.y1), size)
                out.append(f'{letter}={a[0]},{a[1]},{b[0]},{b[1]}')
                frames.append(letter)
            else:
                out.append('%s=%d,%d' % (letter, *self._px(x, at, size, dot=True)))
            if p.cx < x.cx and at[0] > p.cx:
                left.append(letter)
        bare = [m[2] for m in marks if m[0] == 'frame' and not any(m[2] is f for f in own.values())]
        for m in (m for m in marks if m[0] == 'cursor'):
            q = m[2]
            clicks.append('click=%d,%d' % self._px(x, (q.x0 + .34 * (q.x1 - q.x0), q.y0 + .28 * (q.y1 - q.y0)), size))
        return '; '.join(out + ([f"frame={','.join(frames)}"] if frames else []) + ([f"left={','.join(left)}"] if left else [])
                         + ['box=%d,%d,%d,%d' % (*self._px(x, (f.x0, f.y0), size), *self._px(x, (f.x1, f.y1), size)) for f in bare] + clicks)

    def callouts(self, x, text, old=None):
        """Draw the callouts of a picture afresh, in the guide's own style: a dot on the element, a line to its letter beside the
        picture, a dashed frame around an area, the hand on what gets clicked.
        A=x,y a point or A=x0,y0,x1,y1 an element, in pixels of the picture; click=A or click=x,y; frame=B; plain=C (no frame); left=D;
        box=x0,y0,x1,y1 a dashed frame without a letter."""
        slide, tree = x.slide, x.slide.shapes._spTree
        old = self._marks(x) if old is None else old
        frame = next((m[2].shape._element for m in old if m[0] == 'frame'), self.kit['frame'])      # in the colour this picture had
        for m in old:
            m[2].shape._element.getparent().remove(m[2].shape._element)
        W, H = getattr(x, '_size', (2880, round(2880 * (x.y1 - x.y0) / (x.x1 - x.x0))))
        kx = (x.x1 - x.x0) / W
        ky = kx if getattr(x, '_size', None) else (x.y1 - x.y0) / H
        at, how = spec(text)
        put, r, side = [], 162000, {}
        for b in how['box']:
            b = [float(n) for n in b.split(',')]
            f = copy.deepcopy(frame)
            self._box(f, x.x0 + b[0] * kx, x.y0 + b[1] * ky, (b[2] - b[0]) * kx, (b[3] - b[1]) * ky)
            put.append((f, 'Frame'))
        for letter, v in at.items():
            box = v if len(v) == 4 else (v[0], v[1], v[0], v[1])
            x0, y0, x1, y1 = x.x0 + box[0] * kx, x.y0 + box[1] * ky, x.x0 + box[2] * kx, x.y0 + box[3] * ky
            area = len(v) == 4 and ((box[2] - box[0]) > .25 * W or (box[3] - box[1]) > .14 * H)
            framed = (letter in how['frame'] or area) and letter not in how['plain'] and len(v) == 4
            if framed:
                f = copy.deepcopy(frame)
                self._box(f, x0, y0, x1 - x0, y1 - y0)
                put.append((f, 'Frame'))
            lft = letter in how['left']
            tx = (x0 if lft else x1) if len(v) == 4 else x0
            if len(v) == 4 and not framed:       # next to an element, not on its text; on a frame the dot sits on the line
                tx = max(tx - .17 * CM, x.x0) if lft else min(tx + .17 * CM, x.x1)
            side.setdefault(lft, []).append([(y0 + y1) / 2, tx, letter])
        for lft, rows in side.items():
            rows.sort()
            ys = [y for y, _, _ in rows]
            for i in range(1, len(ys)):          # letters keep a letter's height between them
                ys[i] = max(ys[i], ys[i - 1] + r * 1.05)
            for (ty, tx, letter), y in zip(rows, ys):
                ox = x.x0 - .05 * CM - r if lft else x.x1 + .05 * CM
                put.append((self._callout(letter, tx, ty, ox, y, r, lft), f'Callout {letter}'))
        for c in how['click']:
            v = at.get(c)
            if v is None and re.match(r'^[\d.]+,[\d.]+$', c):
                px, py = (float(n) for n in c.split(','))
            elif v:
                px, py = (v[0] + (v[2] - v[0]) * .5, v[1] + (v[3] - v[1]) * .6) if len(v) == 4 else v
            else:
                continue
            el, part = self.kit['cursor']
            el = copy.deepcopy(el)
            el.xpath('.//a:blip')[0].set(qn('r:embed'), slide.part.relate_to(part, RT.IMAGE))
            w, h = 255600, 298800
            self._box(el, x.x0 + px * kx - .34 * w, x.y0 + py * ky - .28 * h, w, h)
            put.append((el, 'Cursor'))
        for el, name in put:
            tree.append(el)
            el.xpath('.//p:cNvPr')[0].set('name', name)
        self._ids(slide)

    @staticmethod
    def _box(el, x, y, w, h):
        f = el.find(qn('p:spPr')).find(qn('a:xfrm'))
        f.find(qn('a:off')).set('x', str(int(x))), f.find(qn('a:off')).set('y', str(int(y)))
        f.find(qn('a:ext')).set('cx', str(max(1, int(w)))), f.find(qn('a:ext')).set('cy', str(max(1, int(h))))

    def _callout(self, letter, tx, ty, ox, oy, r, lft):
        """Letter circle at (ox, oy - r/2), dot at (tx, ty). Inside the group everything is at twice the size, as in the guides."""
        g = copy.deepcopy(self.kit['callout'])
        cy = oy                                  # middle of the circle
        x0, x1 = min(ox, tx), max(ox + r, tx)
        y0, y1 = min(cy - r / 2, ty), max(cy + r / 2, ty)
        f = g.find(qn('p:grpSpPr')).find(qn('a:xfrm'))
        for a in ('flipH', 'flipV', 'rot'):
            f.attrib.pop(a, None)
        for tag, a, b in (('a:off', x0, y0), ('a:chOff', 0, 0)):
            f.find(qn(tag)).set('x', str(int(a))), f.find(qn(tag)).set('y', str(int(b)))
        for tag, k in (('a:ext', 1), ('a:chExt', 2)):
            f.find(qn(tag)).set('cx', str(int((x1 - x0) * k))), f.find(qn(tag)).set('cy', str(int((y1 - y0) * k)))
        oval, line = g.find(qn('p:sp')), g.find(qn('p:cxnSp'))
        self._box(oval, (ox - x0) * 2, (cy - r / 2 - y0) * 2, 2 * r, 2 * r)
        for i, t in enumerate(oval.iter(qn('a:t'))):
            t.text = letter if i == 0 else ''
        sx = ox + r if lft else ox               # the line starts at the circle and ends in the dot
        self._box(line, (min(sx, tx) - x0) * 2, (min(cy, ty) - y0) * 2, abs(tx - sx) * 2, abs(ty - cy) * 2)
        lf = line.find(qn('p:spPr')).find(qn('a:xfrm'))
        for a, on in (('flipH', tx < sx), ('flipV', ty < cy)):
            lf.attrib.pop(a, None)
            if on:
                lf.set(a, '1')
        ext = lf.find(qn('a:ext'))
        if abs(ty - cy) < 1:
            ext.set('cy', '0')
        for c in line.iter(qn('a:stCxn')):
            c.set('idx', '6' if lft else '2')
        ln = line.find(qn('p:spPr')).find(qn('a:ln'))
        for tag, kind in (('a:headEnd', 'none'), ('a:tailEnd', 'oval')):
            e = ln.find(qn(tag))
            if e is None:
                e = ln.makeelement(qn(tag), {})
                ln.append(e)
            e.set('type', kind)
        return g

    def _ids(self, slide):
        """Copied shapes need ids of their own, and a line must follow the circle it is tied to."""
        seen, top = set(), max([int(e.get('id')) for e in slide._element.iter(qn('p:cNvPr'))] + [1])
        for g in [slide.shapes._spTree] + [e for e in slide.shapes._spTree.iter(qn('p:grpSp'))]:
            new = {}
            for el in g:
                c = el.find('.//' + qn('p:cNvPr')) if el.tag != qn('p:grpSp') else el.find(qn('p:nvGrpSpPr')).find(qn('p:cNvPr'))
                if c is None or el.tag == qn('p:nvGrpSpPr'):
                    continue
                if c.get('id') in seen:
                    top += 1
                    new[c.get('id')] = str(top)
                    c.set('id', str(top))
                seen.add(c.get('id'))
            for tie in (e for el in g for e in el.iter(qn('a:stCxn'), qn('a:endCxn')) if el.tag == qn('p:cxnSp')):
                tie.set('id', new.get(tie.get('id'), tie.get('id')))

    # ------------------------------------------------------------ captions
    def captions(self, slide):
        """{letter: [Place, ...]} of the caption groups on a slide, in reading order."""
        out = {}
        for p in sorted((p for p in places(slide.shapes) if p.name.startswith('Caption ') and not p.groups), key=lambda p: (p.x0 > 16.5 * CM, p.y0)):
            out.setdefault(p.name[8:], []).append(p)
        return out

    @staticmethod
    def _said(p, drawn=False):
        """The text boxes of a caption as one reads them: the column beside the letter first, each from top to bottom. `drawn`: as they lie in the file."""
        if p.shape.shape_type != 6:
            return [p.shape]
        got = [x for x in p.shape.shapes if x.has_text_frame and len(words(x)) > 2]
        if drawn or len(got) < 2:
            return got
        ring = next((x for x in p.shape.shapes if x.has_text_frame and 0 < len(words(x)) <= 2), None)
        col = {x.shape_id: sum(y.left + y.width <= x.left + CM for y in got) for x in got}
        first = col[min(got, key=lambda x: abs(x.left - ring.left - ring.width) + abs(x.top - ring.top)).shape_id] if ring is not None else 0
        return sorted(got, key=lambda x: (col[x.shape_id] != first, col[x.shape_id], x.top))

    def say(self, p, drawn=False):
        return '\n'.join(markup(t.text_frame.paragraphs) for t in self._said(p, drawn))

    def _spread(self, slide, shapes, text):
        """A caption of several boxes, a heading with its list or two columns: each line goes into the box of the line it takes the place of."""
        was = [(line, n) for n, x in enumerate(shapes) for line in markup(x.text_frame.paragraphs).split('\n')]
        now, to = text.split('\n'), {}
        for tag, a, b, c, d in difflib.SequenceMatcher(None, [plain(w) for w, _ in was], [plain(w) for w in now], False).get_opcodes():
            for i in range(c, d):
                to.setdefault(was[max(0, min(a + i - c, b - 1))][1], []).append(now[i])
        for n, x in enumerate(shapes):
            if n not in to:
                self._take_out(slide, x)
            elif plain('\n'.join(to[n])) != plain(markup(x.text_frame.paragraphs)):
                self._write(x, '\n'.join(to[n]))

    @staticmethod
    def _below(boxes, x):
        """The boxes of a caption under this one, in the same column."""
        return sorted((y for y in boxes if y.y0 > x.y0 and y.x0 < x.x1 - CM / 2 and x.x0 < y.x1 - CM / 2), key=lambda y: y.y0)

    @staticmethod
    def _shift(boxes, step):
        """Move boxes inside their caption, which has a measure of its own."""
        for y in boxes:
            y.shape.top = int(y.shape.top + step * (y.shape.height / (y.y1 - y.y0) if y.y1 > y.y0 else 1))
            y.y0, y.y1 = y.y0 + step, y.y1 + step

    def _take_out(self, slide, shape):
        """Take a text out. A list in a caption closes up, unless the text explains a small picture beside it; a caption without text goes with its letter."""
        at = {x.shape._element: x for x in places(slide.shapes)}
        if shape._element not in at:             # its card or row is gone already
            return
        x = at[shape._element]
        panel = next((q for q in at.values() if re.fullmatch(r'Row|Card \d+', q.name) and q.holds(x.cx, x.cy)), None)
        if panel:
            return self._close(slide, panel)
        top = x.groups[0] if x.groups and x.groups[0].name.startswith('Caption ') else None
        boxes = [at[t._element] for t in self._said(at[top._element])] if top is not None else []
        if len(boxes) < 2:
            shape = top if boxes else shape
        else:
            under = self._below(boxes, x)
            beside = any(-CM < x.x0 - q.x1 < 3 * CM and q.y0 < x.y1 and q.y1 > x.y0 for q in at.values() if q.shape._element.tag == qn('p:pic') and not q.name.startswith('Screen '))
            if under and not beside and under[0].y0 - self._low(x) < .6 * CM:
                self._shift(under, x.y0 - under[0].y0)
        shape._element.getparent().remove(shape._element)

    def _close(self, slide, panel):
        """Take out a card or a row of the statuses with all that stands on it. The rows below move up, the cards beside it share the width."""
        every, kind = [q for q in places(slide.shapes) if not q.groups], panel.name.split()[0]
        panels = sorted((q for q in every if q.name.split()[0] == kind and re.fullmatch(r'Row|Card \d+', q.name)), key=lambda q: (q.y0, q.x0))
        on = {id(q): [z for z in every if q.holds(z.cx, z.cy)] for q in panels}
        k = next(i for i, q in enumerate(panels) if q.shape._element is panel.shape._element)
        rest = panels[:k] + panels[k + 1:]
        if kind == 'Row' and len(panels) > 1:
            step = panels[1].y0 - panels[0].y0
            for z in every:
                if z.y0 > panel.y1 - CM / 10:
                    z.shape.top = int(z.shape.top - step)
            looks = [copy.deepcopy(q.shape._element.spPr.find(qn('a:solidFill'))) for q in panels]
            for q, look in zip(rest, looks):     # every second row stays grey
                old = q.shape._element.spPr.find(qn('a:solidFill'))
                if old is not None and look is not None:
                    old.getparent().replace(old, look)
        line = [q for q in panels if abs(q.y0 - panel.y0) < CM / 10] if kind == 'Card' else []
        if len(line) > 1:
            gap, mine = line[1].x0 - line[0].x1, [q for q in line if q is not panels[k]]
            wide = (line[-1].x1 - line[0].x0 - gap * (len(mine) - 1)) / len(mine)
            for n, q in enumerate(mine):
                left, more = line[0].x0 + n * (wide + gap), wide - (q.x1 - q.x0)
                for z in on[id(q)]:
                    z.shape.left = int(left + z.x0 - q.x0)
                    if z.name.startswith('Card'):
                        z.shape.width = int(z.shape.width + more)
        for z in on[id(panels[k])]:
            z.shape._element.getparent().remove(z.shape._element)

    def _for(self, x):
        """[(letter, Place)]: the captions that explain a picture, by its letters, else those under or beside it. In letter order,
        whatever their places on the slide are, and the texts without a letter last."""
        mine, caps = [m[1] for m in self._marks(x) if m[0] == 'callout'], self.captions(x.slide)
        all_ = self.screens(x.slide)
        def near(q):                             # the picture a caption stands under: the one it starts closest to
            above = [y for y in all_ if y.x0 - CM <= q.x0 <= y.x1 + CM and q.y0 >= y.y1 - CM]
            return len(all_) == 1 or bool(above) and min(above, key=lambda y: abs(q.x0 - y.x0)).slot == x.slot
        out = [(k, q) for k, qs in caps.items() for q in qs if k in mine and (len(qs) == 1 or near(q))]
        out = out or [(k, q) for k, qs in caps.items() for q in qs if near(q) and not any(k == m[1] for s in self.screens(x.slide) for m in self._marks(s) if m[0] == 'callout')]
        return sorted(out, key=lambda c: (c[0] == '-', len(c[0]), c[0]))

    def _letter(self, q, letter):
        """Give a caption or a callout another letter."""
        for t in q.shape._element.iter(qn('p:sp')):
            said = ''.join(e.text or '' for e in t.iter(qn('a:t'))).strip()
            if 0 < len(said) <= 2:
                for i, e in enumerate(t.iter(qn('a:t'))):
                    e.text = letter if i == 0 else ''
        prop(q.shape).set('name', q.name[:8] + letter)

    def caption(self, slide, letter, text, beside=None, place=None, new=False):
        """Change a caption (`place`, or the one with this letter), or add one below the last caption on that side of the slide."""
        text, have = self._named(text), [place] if place else [] if new else self.captions(slide).get(letter)
        if have:
            q = have[0] if beside is None or len(have) == 1 else min(have, key=lambda q: abs(q.x0 - beside.x0))
            if letter and q.name != f'Caption {letter}':
                self._letter(q, letter)
            shapes, old = self._said(q), self.say(q)
            if plain(text) in (plain(old), plain(self.say(q, drawn=True))):          # an older shot list has the lines as drawn
                return q
            self._note(slide)
            if len(shapes) > 1:
                self._spread(slide, shapes, text)
            else:
                self._write(shapes[0], text)
            return q
        like = [q.shape for qs in self.captions(slide).values() for q in qs if q.shape.shape_type == 6 and len(q.shape.shapes) == 2 and q.name != 'Caption -']
        g = copy.deepcopy(like[0]._element if like else self.kit['caption'])
        slide.shapes._spTree.append(g)
        shape = slide.shapes[-1]
        prop(shape).set('name', f'Caption {letter}' if letter else 'Caption -')
        oval = next(e for e in g.iter(qn('p:sp')) if e.find('.//' + qn('a:prstGeom')).get('prst') == 'ellipse')
        txt = next(e for e in g.iter(qn('p:sp')) if e is not oval)
        wide = beside.x1 - beside.x0 < 17 * CM if beside else True
        left, width = (beside.x0 if beside else .95 * CM), (min(beside.x1 - beside.x0, 15.5 * CM) if beside else 15.5 * CM)
        top = max(beside.y1 + .75 * CM, 15.43 * CM) if beside else 15.43 * CM
        if not wide:                             # one big picture: the captions stand to its right
            left, width, top = beside.x1 + .9 * CM, 33.0 * CM - beside.x1 - .9 * CM, beside.y0
        if isinstance(new, Place):               # the place of another caption
            left, width, top = new.x0, max(new.x1 - new.x0, 6 * CM), new.y0
        for q in [] if isinstance(new, Place) else [q for qs in self.captions(slide).values() for q in qs if q.shape._element is not g and abs(q.x0 - left) < 1.5 * CM]:
            top = max(top, q.y0 + max(q.y1 - q.y0, self._lines(self.say(q), q.x1 - q.x0 - .96 * CM) * 190500) + .32 * CM)
        tall = max(.64 * CM, self._lines(text, width - .96 * CM) * 190500)
        f = g.find(qn('p:grpSpPr')).find(qn('a:xfrm'))
        for tag, a, b in (('a:off', left, top), ('a:chOff', 0, 0)):
            f.find(qn(tag)).set('x', str(int(a))), f.find(qn(tag)).set('y', str(int(b)))
        for tag, k in (('a:ext', 1), ('a:chExt', 2)):
            f.find(qn(tag)).set('cx', str(int(width * k))), f.find(qn(tag)).set('cy', str(int(tall * k)))
        self._box(oval, 0, 0, 460800, 460800)
        self._box(txt, .96 * CM * 2, 25000, (width - .96 * CM) * 2, tall * 2 - 25000)
        for i, t in enumerate(oval.iter(qn('a:t'))):
            t.text = letter if i == 0 else ''
        if not letter:
            g.remove(oval)
        self._write(next(y for y in shape.shapes if y._element is txt), text)
        self._ids(slide)
        return next(q for q in places(slide.shapes) if q.shape._element is g)

    def _rows(self, slide):
        """[(letter, caption, one of its text boxes)] with their real places, from top to bottom."""
        at = {x.shape._element: x for x in places(slide.shapes)}
        rows = sorted(((k, q, at[t._element]) for k, qs in self.captions(slide).items() for q in qs for t in self._said(q)), key=lambda r: r[2].y0)
        for _, _, x in rows:
            x.right = self._right(x)
        return rows

    @staticmethod
    def _over(x, y):
        """Does one text stand above the other?"""
        return min(x.right, y.right) - max(x.x0, y.x0) > CM / 2

    def _right(self, x):
        """Where the lines of a text end on the right: its box is often much wider."""
        ps = x.shape.text_frame.paragraphs
        if any(p.alignment not in (None, 1) for p in ps):
            return x.x1
        most = max((self._indent(p) + self._wide(t, max([r.font.size.pt for r in p.runs if r.font.size] or [10])) for p in ps for t in markup([p]).replace('**', '').split('\n')), default=0)
        return x.x0 + (most if x.shape._element.txBody.find(qn('a:bodyPr')).get('wrap') == 'none' else min(most, x.x1 - x.x0))

    def _foot(self, k, q, x):
        """Where a text ends, or the ring of its letter."""
        return max(self._low(x), q.y0 + .64 * CM if k != '-' and x.y0 < q.y0 + .64 * CM else 0)

    def _next(self, rows, x):
        return min((y for _, _, y in rows if y.y0 > x.y0 and self._over(x, y)), key=lambda y: y.y0, default=None)

    def _note(self, slide):
        """Before the first text of a slide changes: how far each text reached, and how close the one below it stood."""
        if slide.slide_id not in self.grown:
            rows, was = self._rows(slide), {}
            for k, q, x in rows:
                foot, y = self._foot(k, q, x), self._next(rows, x)
                was[x.shape._element] = (foot, y and y.shape._element, y and foot - y.y0, x.right)
            self.grown[slide.slide_id] = was

    def _low(self, x):
        """Where the text of a box ends. The box keeps the height it was drawn with, whatever its text needs."""
        y, ps = x.y0, list(x.shape.text_frame.paragraphs)
        while ps and not ps[-1].text.strip():
            ps.pop()
        for p in ps:
            pt = max([r.font.size.pt for r in p.runs if r.font.size] or [10])
            line, before = 1.25 * pt, 0                 # as PowerPoint sets IBM Plex Sans Thai
            for e in p._p.pPr if p._p.pPr is not None else ():
                v = int(e[0].get('val')) if e.tag in (qn('a:lnSpc'), qn('a:spcBef')) else 0
                if e.tag == qn('a:lnSpc'):
                    line = v / 100 if e[0].tag == qn('a:spcPts') else line * v / 100000
                elif v and e[0].tag == qn('a:spcPts'):
                    before = v / 100
            y += (self._lines(markup([p]), x.x1 - x.x0 - self._indent(p), pt) * line + (before if p is not ps[0] else 0)) * 12700
        return y

    def settle(self):
        """Texts that got longer push down what stands below them, no closer than it stood before. Returns those that then run past the
        foot of the slide."""
        say, grown, self.grown = [], self.grown, {}
        for s in [s for s in self.p.slides if s.slide_id in grown]:
            rows, was = self._rows(s), grown[s.slide_id]
            parts = [x for x in places(s.shapes) if x.name.startswith('Piece ') and not x.groups]
            for _, _, x in rows:                 # a text ends before the slide does, and before a text beside it
                beside = min((z.x0 for _, _, z in rows if z.x0 > x.x0 + 3 * CM and z.y0 < self._low(x) and self._low(z) > x.y0), default=self.p.slide_width)
                self._hold(x, max(beside - .3 * CM, was.get(x.shape._element, (0, 0, 0, 0))[3]))
            for k, q, x in rows:
                y, old = self._next(rows, x), was.get(x.shape._element, (0, None, 0))
                step = self._foot(k, q, x) - y.y0 - max(-.12 * CM, old[2] if old[1] is y.shape._element else -CM) if y else 0
                if step > .02 * CM:
                    self._push(rows, parts, y, step)
            off = [k for k, q, x in rows if self._foot(k, q, x) > max(18.75 * CM, was.get(x.shape._element, (0,))[0] + .05 * CM)]
            if off:
                say.append(f"slide {self.number(s)}: caption {', '.join(dict.fromkeys(off))} runs past the foot of the slide: shorten the text")
        return say

    def _push(self, rows, parts, first, step):
        """Move a text down with everything that stands below it in the same column, the small pictures beside these texts too."""
        low, go = first.y0 - .1 * CM, [first]
        for y in go:
            go += [z for _, _, z in rows if z.y0 >= low and self._over(y, z) and not any(z is g for g in go)]
        left, right = min(y.x0 for y in go), max(y.x1 for y in go)
        for q in {id(q): q for _, q, _ in rows}.values():
            mine = [y for _, c, y in rows if c is q]
            there = [y for y in mine if any(y is g for g in go)]
            if there and any(y.shape._element is self._said(q)[0]._element for y in there):          # with its letter
                q.shape.top = int(q.shape.top + step)
                q.y0, q.y1 = q.y0 + step, q.y1 + step
                for y in mine:
                    y.y0, y.y1 = y.y0 + step, y.y1 + step
            else:
                self._shift(there, step)
        for x in parts:
            if x.y0 >= low - .3 * CM and x.x1 > left - 3 * CM and x.x0 < right:
                x.shape.top = int(x.shape.top + step)
                x.y0, x.y1 = x.y0 + step, x.y1 + step

    def _hold(self, x, end):
        """Let the lines of a text break before `end`. Some boxes grow with their text instead of breaking its lines."""
        body = x.shape._element.txBody.find(qn('a:bodyPr'))
        free = body.get('wrap') == 'none' and x.right > x.x1 + .1 * CM and x.shape.text_frame.paragraphs[0].alignment in (None, 1)
        if x.right > end or free:
            wide, k = min(x.right - x.x0 + .3 * CM, end - x.x0), x.shape.width / (x.x1 - x.x0)
            x.shape.width, x.x1 = int(wide * k), x.x0 + wide
            body.set('wrap', 'square')
            x.right = self._right(x)

    @staticmethod
    def _indent(p):
        return int(p._p.pPr.get('marL') or 0) if p._p.pPr is not None else 0

    @staticmethod
    def _wide(s, pt):
        """The width of a text in the guides' font."""
        font = plex()
        return (font.getlength(re.sub(r'[\x00-\x1f]', ' ', s)) / 100 if font else len(s) * .52) * 12700 * pt

    @staticmethod
    def _lines(text, width, pt=10):
        """How many lines a caption takes. Thai has no spaces to break at: a word is about eight letters at most."""
        n = 0
        for line in text.split('\n'):
            row, wider = 0, 1
            room = width * .9 if re.search('[ก-๙]', line) else width             # PowerPoint breaks Thai earlier than its width says
            n += 1
            for w in re.findall(r'\*\*|[ก-๙]{1,8}\s*|(?:(?!\*\*)[^\sก-๙])+\s*|\s+', line):
                if w == '**':
                    wider = 1.05 if wider == 1 else 1            # bold letters are wider
                    continue
                if row and row + Deck._wide(w.rstrip(), pt) * wider > room:
                    n, row = n + 1, 0
                row += Deck._wide(w, pt) * wider
        return n

    # ------------------------------------------------------------ from the manifest
    def _alt(self, row, lang):
        return self._refer(self._named(re.sub(r'\*\*|\s*\|\s*|\s+', ' ', row.get(f'caption_{lang}', '')).strip()), self.moved)[:250]

    def fill(self, rows, lang='en'):
        """Every row with a slot: its picture, and its callouts and captions where they differ from the template. Returns what needs a look."""
        say, by, wait, rows = [], {x.slot: x for x in self.screens()}, {}, [r for r in rows if r.get('slot')]
        small, kept, new_ones = self.pieces(), [], set()
        for row in [r for r in rows if r['slot'].startswith('piece ')]:
            name = row['slot'][6:]
            for x in small.get(name, ()):
                if row.get('image') == '-':              # not for this customer
                    x.shape._element.getparent().remove(x.shape._element)
                elif row.get('file'):
                    self.picture(x, row['file'], alt=name)
                    new_ones.add(name)
            if name in small and row.get('image') != '-' and not row.get('file'):
                kept.append(name)
        rows = [r for r in rows if not r['slot'].startswith('piece ')]
        for slot in (r['slot'] for r in rows if r['slot'] not in by):
            say.append(f'{slot}: no such picture in this deck' + (' (dropped)' if {slot, slot.split('-')[0]} & self.dropped else ''))
        rows = [r for r in rows if r['slot'] in by]
        have = {r['slot']: (self.boxes(by[r['slot']]), self._for(by[r['slot']]), self._marks(by[r['slot']])) for r in rows}    # before anything changes
        for row in rows:
            slot = row['slot']
            x, (was, caps, marks) = by[slot], have[slot]
            text, new = [self._refer(t, self.moved) for t in parts(row.get(f'caption_{lang}'))], row.get('callouts', '')
            now, given, n = sorted(spec(was)[0]), sorted(spec(new)[0]), self.turned.get(slot, 0)
            if n and now and given and ord(given[0]) == ord(now[0]) + n:       # a list from before the slides in front were dropped
                new = self._back(new, n)
            changed = bool(new) and new.replace(' ', '') != was.replace(' ', '')
            if row.get('file'):
                self.picture(x, row['file'], alt=self._alt(row, lang))
                for name, on in small.items():           # a part that lay on the template's screen is in the new screen itself
                    for q in on if name not in new_ones else ():
                        if q.slide.slide_id == x.slide.slide_id and x.holds(q.x0, q.y0, .1 * CM) and x.holds(q.x1, q.y1, .1 * CM):
                            q.shape._element.getparent().remove(q.shape._element)
                            kept = [k for k in kept if k != name or len(on) > 1]
                if marks and not changed and x.shape.height < .94 * (x.y1 - x.y0):
                    say.append(f"{slot}: shorter than the template's picture, and its letters still stand where the template had them: give their places in callouts")
            else:
                wait.setdefault(row.get('note') or 'not captured yet', []).append(slot)
            if changed:
                self.callouts(x, new, marks)
            own = [k for k, _ in caps if k != '-']
            letters = list(spec(new)[0]) if changed else own
            as_was = letters == list(spec(was)[0])
            if changed and len(letters) != len(text) and not as_was:
                say.append(f'{slot}: {len(letters)} letters, {len(text)} caption parts (separate them with " | ")')
            if not letters or (as_was and len(text) == len(caps)):       # the template has letters that stand only at the caption, or only on the picture
                letters = own
            left = list(caps)
            for n, t in enumerate(text):
                letter = letters[n] if n < len(letters) else ''
                named = [c for c in left if c[0] != '-']
                hit = next((c for c in left if c[0] == (letter or '-')), named[0] if letter and named else None)
                if hit:
                    left.remove(hit)
                if t.strip() == '-':                     # not for this customer
                    if hit:
                        hit[1].shape._element.getparent().remove(hit[1].shape._element)
                    continue
                spot = left[0][1] if left and letter and not hit else None       # a new letter stands above the texts without one
                if spot and len(left) > max(0, len(text) - len(letters)):        # or replaces one that no part is left for
                    left.pop(0)
                    spot.shape._element.getparent().remove(spot.shape._element)
                q = self.caption(x.slide, letter, t, beside=x, place=hit and hit[1], new=spot or True)
                for _, below in left if spot else []:
                    if abs(below.x0 - spot.x0) < 1.5 * CM and below.y0 < q.y1 + .2 * CM:
                        step = q.y1 + .32 * CM - below.y0
                        below.shape.top, below.y0, below.y1 = int(below.shape.top + step), below.y0 + step, below.y1 + step
            for k, q in left if changed and text else []:
                if k != '-':
                    q.shape._element.getparent().remove(q.shape._element)
            if lang != 'en' and not text and caps:
                say.append(f'{slot}: no caption_{lang}')
        say += self.settle() + [f"{len(v)} still the template's picture, {note}: {runs(v)}" for note, v in wait.items()]
        return say + ([f"{len(kept)} small pieces as in the template, compare them with the site: {'; '.join(kept)}"] if kept else [])

    def new_section(self, title, rows, after, lang='en'):
        """A section the template doesn't have, after section `after`: two pictures a slide, or one with its captions beside it
        when a row says step=wide."""
        last = [ss for no, t, ss in self.sections(hidden=True) if no == after or f'{no} {t}' == after][-1][-1]
        header = next((words(x) for x in last.shapes if x.has_text_frame and x.top < 1.3 * CM and words(x)), '')
        m, out, k = NO.match(title), [], 0
        while k < len(rows):
            wide = rows[k].get('step', '').lower() == 'wide'
            take = rows[k:k + 1] if wide or k + 1 == len(rows) or rows[k + 1].get('step', '').lower() == 'wide' else rows[k:k + 2]
            layout, source, body = self.kit['page']
            page = self._add(layout, source, body, out[-1] if out else last)
            for x in list(places(page.shapes)):
                if not x.groups and (x.name.startswith(('Callout ', 'Caption ')) or x.name in ('Frame', 'Area', 'Cursor', 'Arrow')):
                    x.shape._element.getparent().remove(x.shape._element)
            self._text(self.heading(page).shape, self._named(title))
            for x in page.shapes:
                if x.has_text_frame and x.top < 1.3 * CM and words(x):
                    self._text(x, header)
            got = sorted(self.screens(page), key=lambda x: x.x0)
            for x in got[len(take):]:
                x.shape._element.getparent().remove(x.shape._element)
            for n, (x, row) in enumerate(zip(got, take)):
                x.slot = f"new-{m.group(1)}.{m.group(2)}-{k + n + 1:02d}" if m else f'new-{k + n + 1:02d}'
                prop(x.shape).set('name', 'Screen ' + x.slot)
                if wide:
                    x.shape.left, x.shape.top, x.shape.width, x.shape.height = (int(v * CM) for v in (.95, 3.48, 19.46, 13.84))
                    x = next(y for y in self.screens(page) if y.slot == x.slot)
                if row.get('file'):
                    self.picture(x, row['file'], alt=self._alt(row, lang))
                    size = x._size
                    x = next(y for y in self.screens(page) if y.slot == x.slot)
                    x._size = size
                self.callouts(x, row.get('callouts', ''))
                text, at = [self._refer(t, self.moved) for t in parts(row.get(f'caption_{lang}'))], list(spec(row.get('callouts', ''))[0])
                for a, t in zip((at + [''] * len(text))[:len(text)], text):
                    self.caption(page, a, t, beside=x)
            if len(take) == 2:
                a = copy.deepcopy(self.kit['arrow'])
                self._box(a, 16.43 * CM, 9.35 * CM, .97 * CM, 0)
                a.find(qn('p:spPr')).find(qn('a:xfrm')).find(qn('a:ext')).set('cy', '0')
                page.shapes._spTree.append(a)
            self._ids(page)
            out.append(page)
            k += len(take)
        return out

    # ------------------------------------------------------------ contents pages and references
    def _toc(self, s):
        """The contents page read back: columns of bars (chapters) and rows [number, title, pages]."""
        texts = sorted((x for x in s.shapes if x.has_text_frame and words(x) and x.top > 1.5 * CM), key=lambda x: x.top)
        cols = []
        for left in (1.27 * CM, 17.64 * CM):
            mine = [x for x in texts if left - .3 * CM <= x.left < left + 15.5 * CM]
            items = []
            for x in mine:
                if x.width > 13.5 * CM:
                    items.append(('bar', x))
                elif x.left > left + 11 * CM:
                    row = next((r for r in items if r[0] == 'row' and abs(r[1]['title'].top - x.top) < .3 * CM), None)
                    if row:
                        row[1]['page'] = x
            for x in [x for x in mine if x.width <= 13.5 * CM and left + .6 * CM < x.left < left + 11 * CM]:
                num = next((y for y in mine if y.left < left + .6 * CM and y.width < 3 * CM and abs(y.top - x.top) < .3 * CM), None)
                page = next((y for y in mine if y.left > left + 11 * CM and abs(y.top - x.top) < .3 * CM), None)
                items.append(('row', {'num': num, 'title': x, 'page': page}))
            items = [i for i in items if i[0] == 'bar' or i[1]['page'] is not None]
            cols.append(sorted(items, key=lambda i: i[1].top if i[0] == 'bar' else i[1]['title'].top))
        return cols

    def _want(self):
        """[(chapter bar, [(number, title, pages)])] from the slides that are there."""
        out = []
        for no, title, slides in self.chapters():
            if not no:
                continue
            rows = []
            for s in slides[1:]:
                m, t = NO.match(self.title(s)), self.title(s)
                if not t or self.hidden(s):
                    continue
                key = (f'{m.group(1)}.{m.group(2)}', m.group(3)) if m else ('', t)
                n = self.number(s)
                if rows and rows[-1][0] == key[0] and norm(rows[-1][1]) == norm(key[1]):
                    rows[-1][3] = n
                else:
                    rows.append([*key, n, n])
            out.append((no, title, [(a, b, str(i) if i == j else f'{i}-{j}') for a, b, i, j in rows]))
        return out

    def contents(self, write=True):
        """Contents pages and references from the real slides. In place while only numbers changed, laid out again when chapters
        or sections came or went. Returns what didn't match (write=False: only look)."""
        say, want = [], self._want()
        pages = [s for s in self.p.slides if self.is_contents(s)]
        if pages:
            have = [(words(r[1]['num']) if r[1]['num'] is not None else '', words(r[1]['title']), r[1]) for s in pages for c in self._toc(s) for r in c if r[0] == 'row']
            flat = [r for _, _, rows in want for r in rows]
            same = len(have) == len(flat) and all(a[0] == b[0] and norm(a[1]) == norm(b[1]) for a, b in zip(have, flat))
            if same:
                for (no, title, r), (_, now, pg) in zip(have, flat):
                    if write and title != now:           # other capitals in the slide's title
                        self._text(r['title'], now)
                    if words(r['page']) != pg:
                        say.append(f"{(no + ' ' + title).strip()}: contents say {words(r['page'])}, it is on {pg}" + (' (corrected)' if write else ''))
                        if write:
                            self._text(r['page'], pg)
            elif write:
                self._lay(pages, want)
                say.append('contents laid out again')
                return say + [x for x in self.contents() if 'laid out' not in x and 'contents say' not in x]
            else:
                a, b = {(x[0], norm(x[1])) for x in have}, {(x[0], norm(x[1])) for x in flat}
                say += [f'in the contents, not in the slides: {" ".join(x)}' for x in sorted(a - b)] + [f'in the slides, not in the contents: {" ".join(x)}' for x in sorted(b - a)]
        where = {}
        for no, _, ss in self.sections():
            where.setdefault(no, self.number(ss[0]))
        for s in self.p.slides:
            for x in places(s.shapes):
                if x.name.startswith('Page ref '):
                    todo = [w.strip() for w in x.name[9:].split(',')]
                    for p in x.shape.text_frame.paragraphs:
                        full = ''.join(r.text for r in p.runs)
                        def page(m):
                            no = todo.pop(0) if todo else ''
                            if no not in where:
                                say.append(f'slide {self.number(s)}: "{m.group(0)}" points at {no}, which is not in this guide')
                                return m.group(0)
                            if m.group(2) != str(where[no]):
                                say.append(f'slide {self.number(s)}: "{m.group(0)}" for {no}, it is on {where[no]}' + (' (corrected)' if write else ''))
                            return m.group(1) + str(where[no])
                        done = re.sub(r'([Pp]age |หน้า )(\d+)', page, full)
                        if write and done != full:
                            self._put(p, full, done)
        return say

    def _lay(self, pages, want):
        """The contents pages from scratch, with the bars, rows and columns they had."""
        first = pages[0]
        items = [i for c in self._toc(first) for i in c]
        bar = copy.deepcopy(next(i[1]._element for i in items if i[0] == 'bar'))
        row = next(i[1] for i in items if i[0] == 'row' and i[1]['num'] is not None)
        row = {k: copy.deepcopy(v._element) for k, v in row.items()}
        x0 = {k: int(e.find(qn('p:spPr')).find(qn('a:xfrm')).find(qn('a:off')).get('x')) for k, e in row.items()}
        head = next(x for x in first.shapes if re.match(r'^(table of )?contents|^สารบัญ', words(x), re.I))
        title = re.sub(r'\s*\(\d+/\d+\)$', '', words(head))
        for s in pages:
            for c in self._toc(s):
                for kind, i in c:
                    for x in [i] if kind == 'bar' else [v for v in i.values() if v is not None]:
                        x._element.getparent().remove(x._element)
        TOP, END, PITCH, BAR, GAP = 1.73 * CM, 17.95 * CM, .5644 * CM, .92 * CM, .16 * CM
        plan, y, col = [], TOP, 0
        for no, name, rows in want:
            need = BAR + len(rows) * PITCH
            if y > TOP and y + min(need, BAR + 4 * PITCH) > END or y > TOP and need <= END - TOP and y + need > END and len(rows) < 12:
                y, col = TOP, col + 1
            plan.append(('bar', col, y, f'{no}. {name}'))
            y += BAR
            for r in rows:
                if y + PITCH > END:
                    y, col = TOP, col + 1
                    plan.append(('bar', col, y, f'{no}. {name} (cont.)'))
                    y += BAR
                plan.append(('row', col, y, r))
                y += PITCH
            y += GAP
        count = col // 2 + 1
        while len(pages) < count:
            pages.append(self.copy(pages[-1]))
        for s in pages[count:]:
            self.remove(s)
        for kind, col, y, what in plan:
            s, dx = pages[col // 2], (col % 2) * 16.37 * CM
            made = [(copy.deepcopy(bar), what, 1.27 * CM)] if kind == 'bar' else [(copy.deepcopy(row[k]), v, x0[k]) for k, v in zip(('num', 'title', 'page'), what) if v]
            for el, text, left in made:
                s.shapes._spTree.append(el)
                off = el.find(qn('p:spPr')).find(qn('a:xfrm')).find(qn('a:off'))
                off.set('x', str(int(left + dx))), off.set('y', str(int(y)))
                self._text(s.shapes[-1], text)
        for i, s in enumerate(pages[:count], 1):
            h = next(x for x in s.shapes if re.match(r'^(table of )?contents|^สารบัญ', words(x), re.I))
            if '/' in words(head) or re.search(r'\(\d+/\d+\)', words(h)):
                self._text(h, f'{title} ({i}/{count})' if count > 1 else title)
            self._ids(s)

    # ------------------------------------------------------------ checking and saving
    def check(self):
        say = self.contents(write=False)
        left = [x.slot for x in self.screens() if self.open(x) and not self.hidden(x.slide)]
        if left:
            say.append(f"{len(left)} pictures are still the template's: " + ', '.join(left[:60]) + (' ...' if len(left) > 60 else ''))
        tiles = sum(words(x) == '[Logo]' for s in self._sheets()[len(self.p.slides):] for x in s.shapes)
        if tiles:
            say.append(f'[Logo] stands on {tiles} slide layouts: customer(…, logo=file) fills it, logo=None takes it out')
        for i, s in enumerate(self.p.slides, 1):
            found = [m for x in places(s.shapes) if x.shape.has_text_frame for m in OPEN.findall(words(x.shape))]
            if found:
                say.append(f'slide {i}: ' + ', '.join(dict.fromkeys(found)))
            on = [m[1] for x in self.screens(s) for m in self._marks(x) if m[0] == 'callout']
            caps = self.captions(s)
            missing = [k for k in dict.fromkeys(on) if re.fullmatch('[A-Z]', k) and k not in caps]
            if missing and caps:
                say.append(f"slide {i}: letter {', '.join(missing)} on the picture has no caption")
            rows = self._rows(s)
            into = [k if q is q2 else f'{k} into {k2}' for k, q, x in rows for k2, q2, y in rows if y.y0 > x.y0 and self._over(x, y) and self._low(x) - y.y0 > .4 * CM]
            if into:
                say.append(f"slide {i}: a caption runs into the next one ({', '.join(into)})")
        return say

    def save(self, out, final=False):
        if os.path.exists(out):
            sys.exit(f'{out} is already there: give the new version its own name')
        for line in self.settle():
            print(line, file=sys.stderr)
        if final:                                # nothing the reader can't see leaves the house
            for s in [s for s in self.p.slides if self.hidden(s)]:
                self.remove(s)
            for s in self.p.slides:
                for i in [i for i, r in s.part.rels.items() if r.reltype.endswith(('/notesSlide', '/comments'))]:
                    s.part.rels.pop(i)
                for ext in [x.getparent() for x in s._element.iter() if isinstance(x.tag, str) and x.tag.endswith('}commentRel')]:
                    ext.getparent().remove(ext)          # the pointer to the comment, or PowerPoint calls the file damaged
                for box in [x for x in s._element.iter(qn('p:extLst')) if not len(x)]:
                    box.getparent().remove(box)
            for i in [i for i, r in self.p.part.rels.items() if r.reltype.endswith(('/commentAuthors', '/authors'))]:
                self.p.part.rels.pop(i)                  # the names of the people who commented
        for s in self.p.slides:                  # PowerPoint draws Thai in a second font, an old one when the text doesn't name it
            for f in [r.find(qn('a:rPr')) for r in s._element.iter(qn('a:r')) if re.search('[ก-๙]', r.findtext(qn('a:t')) or '')]:
                latin = f.find(qn('a:latin')) if f is not None else None
                if latin is not None and 'Thai' in latin.get('typeface', '') and f.find(qn('a:cs')) is None:
                    ea = f.find(qn('a:ea'))
                    (latin if ea is None else ea).addnext(f.makeelement(qn('a:cs'), {'typeface': latin.get('typeface')}))
        for s in self.p.slides:                  # pictures that were replaced
            used = {v for el in s._element.iter() for a, v in el.attrib.items() if a.startswith('{%s}' % RT_NS)}
            for i in [i for i, r in s.part.rels.items() if r.reltype == RT.IMAGE and i not in used]:
                s.part.rels.pop(i)
        rels = self.p.part.package._rels
        for i in [i for i, r in rels.items() if r.reltype.endswith(('/metadata/thumbnail', '/webextensiontaskpanes'))]:
            rels.pop(i)                          # the small cover picture of the file this one came from
        self.p.part.rename_slide_parts([e.rId for e in self.ids])
        about = self.p.core_properties
        about.created = about.modified = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
        if about.subject == 'Template':
            about.subject = ''
        if 'template' in (about.title or '').lower() and 'template' not in os.path.basename(out).lower():
            about.title = os.path.splitext(os.path.basename(out))[0]
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        self.p.save(out)
        return out

    # ------------------------------------------------------------ sheets
    def shots(self, out, drop=()):
        """The template as a shot list: one row per picture, ready for ba-screen-capture."""
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
        if os.path.exists(out):
            sys.exit(f'{out} is already there')
        rows, gone = [], self._named_slides(drop)
        steps = self._steps(gone)
        for no, _, slides in self.chapters():
            for s in slides if no else ():
                if s.slide_id in gone or self.hidden(s):
                    continue
                for x in self.screens(s):
                    caps, m = self._for(x), re.match(r'(.+)-(\d+)$', x.slot)
                    who = re.search(r' · ((?:by hand|before the code is typed): .+)$', prop(x.shape).get('descr') or '')
                    title = NO.match(self.title(s))
                    title = title.group(3) if title else self.title(s)
                    name = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:36].strip('-')
                    rows.append({'page': m.group(1), 'slot': x.slot, 'step': m.group(2).lstrip('0'), 'state': '', 'screen': title,
                                 'image': f"{x.slot.replace('.', '-').lower()}-{name}.png", 'source': 'real', 'env': '', 'callouts': self._back(self.boxes(x), steps.get(s.slide_id, 0)),
                                 'caption_en': ' | '.join(self.say(q) for _, q in caps), 'caption_th': '', 'data': '',
                                 'note': who.group(1) if who else 'not captured yet'})
        for name, at in self.pieces().items():
            on = [self.number(x.slide) for x in at if x.slide.slide_id not in gone]
            if on:
                rows.append({'page': self.no(at[0].slide), 'slot': f'piece {name}', 'step': '', 'state': '', 'screen': f"small piece on slide {', '.join(map(str, on))}",
                             'image': f"piece-{re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')}.png", 'source': 'real', 'env': '', 'callouts': '',
                             'caption_en': '', 'caption_th': '', 'data': '', 'note': 'as in the template: a new one only where the site looks different'})
        wb = Workbook()
        ws = wb.active
        ws.title = 'shots'
        ws.append(COLUMNS)
        for r in rows:
            ws.append([r[c] for c in COLUMNS])
        for i, w in enumerate((8, 11, 7, 9, 34, 40, 8, 14, 40, 60, 40, 24, 24), 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        for c in ws[1]:
            c.font, c.fill = Font(bold=True, color='FFFFFF'), PatternFill('solid', fgColor='12363B')
        for r in ws.iter_rows(min_row=2):
            for c in r:
                c.alignment = Alignment(wrap_text=True, vertical='top')
                if c.data_type == 'f':
                    c.data_type = 's'
        ws.freeze_panes = 'C2'
        ws.auto_filter.ref = ws.dimensions
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        wb.save(out)
        return len(rows)

    def texts(self, path=None, drop=()):
        """path=None: [([slides], text)] of all texts that the shot list doesn't have, each text once. With a filled sheet: put the new texts
        in; an empty new text changes nothing, a "-" takes the text out. Returns the rows whose text isn't in this deck."""
        rows, gone = [], self._named_slides(drop)
        for i, s in enumerate(self.p.slides, 1):
            if self.is_contents(s) or s.slide_id in gone:
                continue
            listed = {q.shape._element for x in self.screens(s) for _, q in self._for(x)}
            for x in places(s.shapes):
                top = x.groups[0] if x.groups else x.shape
                least = 2 if top.name.startswith('Caption ') else 1          # the letter of a caption is no text
                if x.shape.has_text_frame and len(words(x.shape)) > least and top._element not in listed and not any(g.name.startswith('Callout ') for g in x.groups):
                    rows.append((i, x.shape, markup(x.shape.text_frame.paragraphs), s, top.name.startswith('Caption ')))
        if path is None:
            once = {}
            for i, _, t, _, _ in rows:
                once.setdefault(t, []).append(i)
            return [(sorted(set(v)), t) for t, v in once.items()]
        from openpyxl import load_workbook
        lost = []
        for r in load_workbook(path, data_only=True).worksheets[0].iter_rows(min_row=2, values_only=True):
            if not r[1] or not str(r[2] or '').strip():
                continue
            on = {n for a, b in re.findall(r'(\d+)(?:-(\d+))?', str(r[0] or '')) for n in range(int(a), int(b or a) + 1)}
            mine = [(x, old, s, cap) for i, x, old, s, cap in rows if ' '.join(old.split()) == ' '.join(str(r[1]).split()) and (not on or i in on)]
            for x, old, s, cap in mine:
                text = str(r[2])
                if cap:
                    self._note(s)
                if text.strip() == '-':                  # not for this customer
                    self._take_out(s, x)
                    continue
                if '**' not in text and all(re.fullmatch(r'\*\*[^*]+\*\*', t.strip()) for t in old.split('\n') if t.strip()):
                    text = '\n'.join(f'**{t}**' if t.strip() else t for t in text.split('\n'))      # a bold title stays bold
                self._write(x, text)
            if not mine:
                lost.append(f'slides {r[0]}: not in this deck: {str(r[1])[:80]}')
        return lost

RT_NS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'


def main(a):
    if len(a) < 2 or a[0] not in ('list', 'shots', 'texts', 'mentions', 'check'):
        sys.exit(__doc__)
    d = Deck(a[1])
    drop = a[a.index('--drop') + 1].split(',') if '--drop' in a else ()
    if a[0] == 'list':
        for no, title, slides in d.chapters():
            print(f"\n{no or 'hidden'}  {title}  (slides {d.number(slides[0])}-{d.number(slides[-1])})")
            for s in slides[1:]:
                x = d.screens(s)
                print(f"  {d.number(s):>3}  {d.title(s)[:78]}" + (f"   {', '.join(y.slot + ('' if d.open(y) else ' done') for y in x)}" if x else ''))
    elif a[0] == 'shots':
        for w in a[a.index('--show') + 1].split(',') if '--show' in a else ():         # --show "Title of a hidden chapter@2.2"
            d.show(*w.split('@'))
        print(d.shots(a[2], drop), 'rows in', a[2])
    elif a[0] == 'mentions':
        d.drop(*drop)
        found = d.mentions(*[w.strip() for w in (a[2] if len(a) > 2 and a[2][:2] != '--' else '').split(',') if w.strip()], numbers='--numbers' in a)
        print('\n'.join(found) or 'nothing')
    elif a[0] == 'texts':
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font
        if os.path.exists(a[2]):
            sys.exit(f'{a[2]} is already there')
        wb = Workbook()
        ws = wb.active
        ws.append(['slides', 'text', 'new text (empty: stays, -: goes)'])
        for on, t in d.texts(drop=drop):
            ws.append([runs([f'-{n}' for n in on]).replace('-', '', 1).replace(', -', ', ').replace(' to ', '-'), t, ''])
        ws.column_dimensions['A'].width, ws.column_dimensions['B'].width, ws.column_dimensions['C'].width = 16, 80, 80
        for r in ws.iter_rows():
            for c in r:
                c.alignment, c.font = Alignment(wrap_text=True, vertical='top'), Font(bold=c.row == 1)
                c.data_type = 's' if c.data_type == 'f' else c.data_type
        ws.freeze_panes = 'A2'
        wb.save(a[2])
        print(ws.max_row - 1, 'texts in', a[2])
    else:
        found = d.check()
        print('\n'.join('- ' + x for x in found) if found else 'nothing left over, contents pages are right')
        sys.exit(1 if found else 0)


if __name__ == '__main__':
    if hasattr(signal, 'SIGPIPE'):                # `| head` may close the output early
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    main(sys.argv[1:])
