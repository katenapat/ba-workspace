#!/usr/bin/env python3
"""Put your team's name, logo and colour into a copy of a blank template, once. Later documents start from that copy.

  brand.py TEMPLATE OUT [--company "XYZ Company"] [--logo logo.png] [--color 0F766E]

  PowerPoint  --logo     your logo in every "Logo box" of the slide layouts, so new slides have it too. The [Logo] tiles of the
                         user guides are for the customer or the system: slides.py fills those
              --company  {{Company}} and [Company] on slides, layouts and in speaker notes
              --color    the accent colour of the theme, and a dark tone of it for the cover and the section pages
  Word        --logo     the grey boxes for the company logo on the cover and in the footers. The customer's box stays
              --company  [Company] in the text, headers and footers
              --color    the dark table heads and headings of the blank templates

TEMPLATE stays as it is, and OUT has to be a new file: the team's own folder is a good place (_templates/). PNG or JPG for the logo.
Needs python-pptx, lxml and Pillow.
"""
import argparse
import colorsys
import os
import re
import sys

NAVY = {'1F3864', '1E3664', '1F3764', '1B3A6B'}      # table heads and headings of the Word templates
NAMES = ('{{Company}}', '[Company]')


def light(hex_):
    """Relative luminance, 0 for black and 1 for white."""
    parts = [int(hex_[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = (c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in parts)
    return .2126 * r + .7152 * g + .0722 * b


def dark(hex_):
    """The same colour, dark enough to carry white text on a whole slide."""
    h, l, s = colorsys.rgb_to_hls(*(int(hex_[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    return ''.join(f'{round(c * 255):02X}' for c in colorsys.hls_to_rgb(h, min(l, .14), min(s, .5)))


def deck(src, out, company, logo, color):
    from PIL import Image
    from lxml import etree
    from pptx import Presentation
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    from pptx.oxml.ns import qn
    from pptx.oxml.shapes.picture import CT_Picture
    p = Presentation(src)
    sheets = [*(s for m in p.slide_masters for s in (m, *m.slide_layouts)), *p.slides]
    did = {'logo': 0, 'name': 0}

    def shapes(group):
        for s in group:
            yield s
            if s.shape_type == 6:
                yield from shapes(s.shapes)

    if logo:
        w, h = Image.open(logo).size
        for s in sheets:
            for box in [x for x in s.shapes if x.name == 'Logo box' and x.has_text_frame and x.text_frame.text.strip() == '[Logo]']:
                fill = box._element.spPr.find('.//' + qn('a:schemeClr'))
                card = fill is not None and fill.get('val') in ('bg1', 'lt1')        # a white card on a dark page stays behind the logo
                k = min(box.width * (.84 if card else 1) / w, box.height * (.78 if card else 1) / h)
                cx, cy = int(w * k), int(h * k)
                x = box.left + int((box.width - cx) / 2) if card else box.left + box.width - cx
                n = max(int(e.get('id')) for e in s._element.iter(qn('p:cNvPr'))) + 1
                pic = CT_Picture.new_pic(n, 'Company logo', 'Company logo', s.part.get_or_add_image_part(logo)[1], x, box.top + int((box.height - cy) / 2), cx, cy)
                box._element.addnext(pic)
                if card:
                    for t in box._element.iter(qn('a:t')):
                        t.text = ''
                    box.name = 'Logo card'
                else:
                    box._element.getparent().remove(box._element)
                did['logo'] += 1
    if company:
        frames = [x.text_frame for s in sheets for x in shapes(s.shapes) if x.has_text_frame]
        frames += [c.text_frame for s in p.slides for x in shapes(s.shapes) if getattr(x, 'has_table', False) and x.has_table for r in x.table.rows for c in r.cells]
        frames += [x.text_frame for s in p.slides if s.has_notes_slide for x in s.notes_slide.shapes if x.has_text_frame]
        for f in frames:
            for line in f.paragraphs:
                did['name'] += swap([r._r.find(qn('a:t')) for r in line.runs], company)
    if color:
        for m in p.slide_masters:
            part = m.part.part_related_by(RT.THEME)
            root = etree.fromstring(part.blob)
            for tag, value in (('accent1', color), ('hlink', color), ('dk2', dark(color))):
                old = root.find('.//' + qn('a:' + tag))
                for e in list(old):
                    old.remove(e)
                etree.SubElement(old, qn('a:srgbClr')).set('val', value)
            part._blob = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
    p.save(out)
    return did


def swap(texts, company):
    """Put the name in, also where a field was split over several runs. Returns how many times."""
    n = 0
    for name in NAMES:
        while name in ''.join(t.text or '' for t in texts):
            i, pos, first = ''.join(t.text or '' for t in texts).index(name), 0, True
            for t in texts:
                s = t.text or ''
                a, pos = pos, pos + len(s)
                lo, hi = max(a, i), min(pos, i + len(name))
                if lo < hi:
                    t.text = s[:lo - a] + (company if first else '') + s[hi - a:]
                    first = False
            n += 1
    return n


def word(src, out, company, logo, color):
    here = os.path.dirname(os.path.abspath(__file__))
    for skill in ('ba-brd-authoring', 'ba-mom', 'ba-user-manual'):
        sys.path.append(os.path.join(here, '..', '..', skill, 'scripts'))
    try:
        from book import W, Book
    except ImportError:
        sys.exit('book.py is missing: it comes with the skills ba-brd-authoring, ba-mom and ba-user-manual of this plugin')
    b = Book(src)
    did = {'logo': b.logo(logo, who='company') if logo else 0, 'name': sum(b.replace(n, company) for n in NAMES) if company else 0}
    if color:
        for e in b.root.iter(W('shd'), W('color')):
            for a in (W('fill'), W('val')):
                if (e.get(a) or '').upper() in NAVY:
                    e.set(a, color)
        for f in [f for f in os.listdir(b._p('word')) if re.match(r'(styles|header\d*|footer\d*)\.xml$', f)]:
            s = open(b._p('word/' + f), encoding='utf-8').read()
            new = re.sub(r'(w:(?:fill|val)=")(%s)"' % '|'.join(NAVY), lambda m: f'{m[1]}{color}"', s, flags=re.I)
            if new != s:
                with open(b._p('word/' + f), 'w', encoding='utf-8') as g:
                    g.write(new)
    b.save(out)
    return did


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('template'), a.add_argument('out')
    a.add_argument('--company', default=''), a.add_argument('--logo', default=''), a.add_argument('--color', default='')
    a = a.parse_args()
    color, kind = a.color.lstrip('#').upper(), os.path.splitext(a.template)[1].lower()
    if color and not re.fullmatch('[0-9A-F]{6}', color):
        sys.exit(f'{a.color}: write the colour as six signs, such as 0F766E')
    if not (a.company or a.logo or color):
        sys.exit('nothing to put in: give --company, --logo or --color')
    if a.logo and os.path.splitext(a.logo)[1].lower() not in ('.png', '.jpg', '.jpeg'):
        sys.exit(f'{a.logo}: Office needs a PNG or JPG here')
    if os.path.exists(a.out):
        sys.exit(f'{a.out} is already there: give this one its own name')
    if kind not in ('.pptx', '.docx'):
        sys.exit('only for PowerPoint and Word: the test workbook carries no company')
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    did = (deck if kind == '.pptx' else word)(a.template, a.out, a.company, a.logo, color)
    said = ([f"logo in {did['logo']} places"] if a.logo else []) + ([f"name in {did['name']} places"] if a.company else []) + ([f'colour {color}'] if color else [])
    print(f'saved {a.out}: ' + ', '.join(said))
    if a.logo and not did['logo']:
        print('  this file has no box for a company logo')
    if color and 1.05 / (light(color) + .05) < 3:
        print(f'  white text on {color} is hard to read ({1.05 / (light(color) + .05):.1f}:1, 3:1 is the least for titles): take a darker tone')


if __name__ == '__main__':
    main()
