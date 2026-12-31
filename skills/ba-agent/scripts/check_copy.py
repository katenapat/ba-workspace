#!/usr/bin/env python3
"""Look through a Word, PowerPoint or Excel file for things that must not reach a customer or a template.

  check_copy.py FILE [FILE ...] [--words "Old Customer,Somchai"] [--own yourcompany.com] [--template]

Reads everything in the file, not only what shows: text, tables, notes, comments, tracked changes, headers, hidden
slides and sheets, sheet names, ID numbers stored as numbers, what formulas and charts show, names and descriptions of
pictures, slide layouts, properties, links to other files, the small cover picture that file lists show, and pictures
nothing on a page uses.

  must go   personal data, secrets, --words, comments, tracked changes, hidden slides and sheets, links to files on someone's
            computer, grey placeholder pictures, a [Logo] or a {{Company}} still on the slide layouts
  look at   words that say where the content came from (Figma, DEV, MOM-1222, capture...), example data, leftover {{fields}} and
            [texts in brackets], speaker notes, the small cover picture (it can still show the customer the file was copied from),
            cropped pictures (the part cut off is still in the file)
  open      [TBC] and [ฟังไม่ชัด] marks, counted only: a BRD may go out with its listed [TBC], a MOM, a deck or a manual may not

--own is the mail domain of your own team: its addresses may stand in the file. Every other address is reported.
--template also lists every real-looking name, date and email left in what should be a blank master; hidden slides may stay there.
It reads text only: look at every picture with your own eyes. Ends with exit code 1 when something must go.
"""
import hashlib
import os
import re
import signal
import sys
import zipfile

from lxml import etree

MUST = {
    'ID card number': r'\b\d[ -]?\d{4}[ -]?\d{5}[ -]?\d{2}[ -]?\d\b',
    'phone number': r'(?<![\d.])0[689]\d[ -]?\d{3}[ -]?\d{4}(?!\d)',
    'secret': r'(?i)(?:password|passwd|pwd|รหัสผ่าน|api[ _-]?key|client[ _-]?secret|access[ _-]?token|bearer)\s*[:=]\s*(?!\[|<|x{3}|\*{3}|\{|ของ|ที่)\S{4,}',
}
MAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]*\w')
SOURCE = re.compile(r'Figma|\bFIG(?:-SPEC)?\b|\bPPT\b|(?-i:\bDEV\b)|\bPLAUD\b|\bKB[- ]?\d|\b(?:MOM|REC|PPT|DEV)-\d{2,}|\bSOW\b|ระบบทดสอบ|ดีไซน์|แคปหน้าจอ|ภาพแคป|หน้าจอจริง|ของจริง|บัญชีทดสอบ|เอกสารทดสอบ|ที่มา:|สไลด์ที่|example\.com|test ?user|lorem ipsum', re.I)
FIELD = re.compile(r'\{\{[^}]*\}\}|<[A-Z_]{3,}>|xx/xx/xxxx', re.I)
BRACKET = re.compile(r'\[(?!TBC|ฟังไม่ชัด|(?:Draft|Pending Approval|Returned|Approved|Rejected|Cancelled|Expired|Action Required|FE|BE)\b)[^\[\]]{1,80}\]')
TBC = re.compile(r'\[(?:TBC|ฟังไม่ชัด)[^\]]*\]|\bTBC\b')
SKIP = re.compile(r'(theme|styles|fontTable|webSettings|calcChain|tableStyles|printerSettings|viewProps|presProps)', re.I)
OURS = set()  # pictures the team crops on purpose: the first 12 signs of their SHA-1, such as 'a1b2c3d4e5f6'
LAYOUT = re.compile(r'/(slideLayouts|slideMasters|notesMasters|handoutMasters)/')
T = lambda e: e.tag.split('}')[-1] if isinstance(e.tag, str) else ''


def blocks(name, root):
    """(where, text) for each paragraph, cell or string of one part."""
    kind = 'si' if name.endswith('sharedStrings.xml') else 'p'
    n = 0
    for el in root.iter():
        if T(el) == kind:
            n += 1
            s = ''.join((x.text or '') for x in el.iter() if T(x) in ('t', 'delText', 'instrText'))
            if s.strip():
                yield n, s
    if kind == 'p' and n == 0:  # properties, custom data, chart captions
        for el in root.iter():
            if el.text and el.text.strip() and T(el) not in ('f', 'v', 'row'):
                yield T(el), el.text.strip()


def is_id(s):
    """Thirteen digits whose last one adds up, as on a Thai ID card: a long number or a file name seldom does."""
    d = re.sub(r'\D', '', s)
    return len(d) == 13 and d[0] in '12345678' and (11 - sum(int(c) * (13 - i) for i, c in enumerate(d[:12])) % 11) % 10 == int(d[12])


def unseen(root):
    """(where, text) that no paragraph holds: sheet names, numbers and formula results in cells, chart labels, names of pictures."""
    for e in root.iter():
        t, up = T(e), e.getparent()
        if t == 'sheet' and e.get('name'):
            yield 'sheet name', e.get('name')
        elif t in ('docPr', 'cNvPr'):
            yield from ((f'{a} of a picture or shape', e.get(a)) for a in ('name', 'title', 'descr') if e.get(a))
        elif t == 'v' and e.text and T(up) == 'pt':
            yield 'chart', e.text
        elif t == 'v' and e.text and T(up) == 'c' and up.get('t') == 'str':
            yield up.get('r'), e.text
        elif t == 'v' and e.text and T(up) == 'c' and up.get('t') in (None, 'n') and re.fullmatch(r'\d{13}(\.0+)?|\d\.\d+E\+?12', e.text, re.I):
            n = str(int(float(e.text)))
            if is_id(n):
                yield up.get('r'), n


def cut_off(z, name, root, rels):
    """(picture, share of it) that a page crops away while the file keeps the whole picture."""
    for e in root.iter():
        if T(e) != 'srcRect':
            continue
        l, t, r, b = (max(0.0, float(e.get(k, '0').rstrip('%')) / (100 if '%' in e.get(k, '0') else 100000)) for k in 'ltrb')
        away = 1 - max(0.0, 1 - l - r) * max(0.0, 1 - t - b)
        ids = [v for x in e.getparent().iter() if T(x) in ('blip', 'svgBlip') for a, v in x.attrib.items() if a.endswith('}embed')]
        part = os.path.normpath(os.path.join(os.path.dirname(name), rels.get(ids[-1], ''))) if ids and ids[-1] in rels else ''
        data = z.read(part) if part in z.namelist() else b''
        if away < 0.02 or hashlib.sha1(data).hexdigest()[:12] in OURS or part.endswith('.svg') and not re.search(rb'<text|<image|data:image', data):
            continue                                                  # a hair's breadth, one of ours, or a drawing of plain shapes
        yield os.path.basename(part) or 'picture', away


def look(path, words, own, template):
    must, see, tbc, info = [], [], 0, []
    z = zipfile.ZipFile(path)
    names = [i.filename for i in z.infolist() if not i.is_dir()]
    linked, noted, crops, boxes = set(), [], {}, {}

    def personal(spot, s, sure=False):
        short = re.sub(r'\s+', ' ', s)[:130]
        for label, pat in MUST.items():
            if any(not sure or label != 'ID card number' or is_id(m.group()) for m in re.finditer(pat, s)):
                must.append((spot, label, 'not shown here on purpose'))
        for m in MAIL.findall(s):
            if not m.lower().endswith(tuple(own)) and not re.search(r'@(example|yourcompany|company|domain)\.|@\dx\.', m, re.I):
                must.append((spot, 'email address', re.sub(r'^(.).*@', r'\1…@', m)))
        must.extend((spot, f'"{w}"', short) for w in words if w and w.lower() in s.lower())

    for n in names:
        if n.endswith('.rels'):
            for r in etree.fromstring(z.read(n)):
                target = r.get('Target') or ''
                linked.add(os.path.basename(target))
                if r.get('TargetMode') == 'External' and not re.match(r'(https?|mailto|tel|#)', target, re.I):
                    must.append((n, 'link to a file on a computer', target[:120]))
                elif r.get('TargetMode') == 'External' and re.search(r'figma\.com|atlassian\.net|notion\.so|claude\.ai|drive\.google|sharepoint', target, re.I):
                    see.append((n, 'link into a team tool', target[:120]))
    for n in names:
        base = os.path.basename(n)
        must += [(n, f'"{w}"', 'in the name of a file inside this one') for w in words if w and w.lower() in base.lower()]
        if '/media/' in n and base not in linked:
            must.append((n, 'picture nothing uses', f'{z.getinfo(n).file_size:,} bytes'))
        if re.search(r'comments?\d*\.xml$|/comments/', n, re.I) and b'<w:comment ' in z.read(n) + b'' or re.search(r'(threadedComment|comments/|/comments\d*)', n) and n.endswith('.xml') and 'commentAuthors' not in n and re.search(rb'<(\w+:)?(comment|cm|threadedComment)[ >]', z.read(n)):
            must.append((n, 'comments', f"{len(re.findall(rb'<(?:[a-z0-9]+:)?(?:comment|cm|threadedComment)[ >]', z.read(n)))} left in the file"))
        if n.startswith('docProps/thumbnail.'):
            (must if template else see).append((n, 'small cover picture', 'may show the file this one was copied from: open it, or take it out'))
        if '/webextensions/webextension' in n:
            see.append((n, 'panel of an Office add-in', 'take it out'))
        if '/embeddings/' in n:
            see.append((n, 'file inside the file', 'open it and check it too'))
        if '/theme' in n and n.endswith('.xml'):                      # colour sets named after a customer show in the Design tab
            for name in re.findall(r'<a:(?:theme|\w+Scheme)\b[^>]*? name="([^"]*)"', z.read(n).decode('utf-8', 'replace')):
                must += [(n, f'"{w}"', f'the name of a theme or colour set: {name}') for w in words if w and w.lower() in name.lower()]
        if not n.endswith('.xml') or SKIP.search(n) or n == '[Content_Types].xml':
            continue
        raw = z.read(n)
        try:
            root = etree.fromstring(raw)
        except etree.XMLSyntaxError:
            continue
        if n.startswith('ppt/slides/') and root.get('show') in ('0', 'false'):
            (see if template else must).append((n, 'hidden slide', 'show it, or take it out'))
        for tag in ('ins', 'del', 'moveFrom', 'moveTo'):
            k = sum(1 for e in root.iter() if T(e) == tag and any('author' in a for a in e.attrib))
            if k:
                must.append((n, 'tracked changes', f'{k} × {tag}'))
        for e in root.iter():
            if not template and T(e) in ('docPr', 'cNvPr') and (e.get('descr') or '').startswith('PLACEHOLDER'):
                must.append((n, 'grey placeholder picture', e.get('descr')[13:]))
            if T(e) == 'sheet' and e.get('state') in ('hidden', 'veryHidden'):
                (see if template else must).append((n, 'hidden sheet', e.get('name')))
        for where, s in unseen(root):
            personal(f'{n} #{where}', s, sure=True)
        if b'srcRect' in raw:
            own_rels = f'{os.path.dirname(n)}/_rels/{base}.rels'
            rels = {r.get('Id'): r.get('Target') or '' for r in etree.fromstring(z.read(own_rels))} if own_rels in names else {}
            for what, away in cut_off(z, n, root, rels):
                crops.setdefault((what, round(away, 2)), []).append(n)
        if not template and re.search(r'/notesSlides/notesSlide\d+\.xml$', n) and any((e.text or '').strip() and T(e.getparent()) == 'r' for e in root.iter() if T(e) == 't'):
            noted.append(n)
        if LAYOUT.search(n) and not template:                          # what stands on a layout shows on every slide made from it
            for box in (e for e in root.iter() if T(e) == 'sp' and not any(T(x) == 'ph' for x in e.iter())):
                s = ''.join(x.text or '' for x in box.iter() if T(x) == 't').strip()
                if s == '[Logo]' or FIELD.search(s):
                    boxes.setdefault(s, []).append(n)
        for where, s in blocks(n, root):
            short, spot = re.sub(r'\s+', ' ', s)[:130], f'{n} #{where}'
            personal(spot, s)
            if LAYOUT.search(n):  # the rest of a layout is template wording
                continue
            if SOURCE.search(s) and not (template and s.strip().startswith('[')):
                see.append((spot, 'says where it came from', short))
            if FIELD.search(s) and not template:
                see.append((spot, 'field not filled in', short))
            if not template and n.endswith(('document.xml', 'sharedStrings.xml')) or not template and '/slides/' in n:
                for m in BRACKET.findall(s):
                    see.append((spot, 'text in brackets, a leftover?', m))
            if template and re.search(r'\b(20\d\d|25\d\d)\b', s) and not FIELD.search(s) and not n.startswith('docProps'):
                see.append((spot, 'real-looking date', short))
            tbc += len(TBC.findall(s))
        if n == 'docProps/core.xml' or n == 'docProps/app.xml':
            info += [f'{T(e)}: {e.text}' for e in root.iter() if T(e) in ('creator', 'lastModifiedBy', 'title', 'subject', 'keywords', 'description', 'Company', 'Manager') and e.text]
    for s, at in boxes.items():
        must.append((at[0], 'not filled in on the slide layouts', f'{s} ({len(at)} layouts): brand.py of the ba-agent skill fills a logo and a company name, or View > Slide Master'))
    for (what, away), at in crops.items():
        see.append((at[0], 'cropped picture', f"{what}: {away:.0%} of it is cut off on the page but still in the file{f' (used {len(at)} times)' if len(at) > 1 else ''}."
                    " Look at the whole picture; Compress Pictures in Office cuts it for good"))
    if noted:
        see.append((f'{len(noted)} slides', 'speaker notes', "written for the team: the customer's copy goes without them"))
    return must, see, tbc, info


def main(a):
    words, own, template = [], [], '--template' in a
    a = [x for x in a if x != '--template']
    for flag, box in (('--words', words), ('--own', own)):
        if flag in a:
            i = a.index(flag)
            box += [w.strip().lower() if flag == '--own' else w.strip() for w in a[i + 1].split(',')]
            del a[i:i + 2]
    if not a:
        sys.exit(__doc__)
    bad = False
    for path in a:
        must, see, tbc, info = look(path, words, own, template)
        print(f'\n{os.path.basename(path)}: {len(must)} must go, {len(see)} to look at, {tbc} open marks')
        for title, items in (('must go', must), ('look at', see)):
            groups = {}
            for spot, label, s in items:
                groups.setdefault(label, []).append(f'{spot}: {s}')
            for label, hits in groups.items():
                print(f'  {title:8} {label} ({len(hits)})')
                for h in hits[:8]:
                    print('             ', h)
                if len(hits) > 8:
                    print(f'              … and {len(hits) - 8} more')
        if info:
            print('  properties ' + ' · '.join(info))
        bad |= bool(must)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    if hasattr(signal, 'SIGPIPE'):                # `| head` may close the output early
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    main(sys.argv[1:])
