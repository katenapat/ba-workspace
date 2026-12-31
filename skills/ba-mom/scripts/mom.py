#!/usr/bin/env python3
"""Read, fill, compare and check a MOM in a fixed Word format. Fonts, widths, header and footer stay as they are.

  mom.py read    FILE.docx                      what is in it, as JSON: the shape `fill` takes
  mom.py fill    BASE.docx content.json OUT.docx   BASE = the last MOM of the series, or assets/MOM_Template.docx
  mom.py compare OLD.docx NEW.docx              what changed: follow items by number, topics, meeting details
  mom.py check   FILE.docx                      open marks, numbers, statuses and gaps; exit code 1 = not ready to send

content.json:
  {"title": "PMO ครั้งที่ 5", "customer": "ABC", "company": "XYZ Company", "date": "22 December 2026",      header and footer
   "details": {"Project": "…", "Topic": "…", "Meeting Type": "PMO", "Date/Time": "22 December 2026, 14:00-15:00",
               "Location": "[TBC]", "Prepared by": "BA Team", "Distribution": "…",
               "Meeting Members": ["Project team: PM, BA", "ABC: Project Owner, IT"]},
   "summary": [{"topic": "สถานะโครงการ", "lines": ["ความคืบหน้ารวม 58%", "**มติที่ประชุม:** …"]}],
   "follow": [[4, "หัวข้อ", "รายละเอียด", "คำตอบหรือข้อมูลที่ขอ", "In progress", "ABC IT"]],
   "next_steps": ["ทีมพัฒนาเริ่ม SIT วันที่ 14 December 2026"]}

Everything old in BASE goes: every topic, row and step, not only the first. Details that aren't given keep the old value and
are named, so an old place or date never slips through. Topics and steps are numbered for you; follow items keep the number
you give them. [TBC] and [ฟังไม่ชัด 12:30] come out red. An empty list for "follow" or "next_steps" takes that part out.
"""
import json
import os
import re
import signal
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from book import NS, Book, W, norm, text  # noqa: E402

STATUS = ('In progress', 'Open', 'Pending confirmation', 'Closed', 'Done', 'Dropped')
ENDED = ('closed', 'done', 'dropped')
TINT = {'in progress': 'E8F5FD', 'open': 'FFF4E6', 'pending confirmation': 'FFF4E6', 'closed': 'D9F2D0', 'done': 'D9F2D0', 'dropped': 'F2F2F2'}   # used when BASE has no row with that status
OPEN = re.compile(r'\[(?:TBC|ฟังไม่ชัด)[^\]]*\]')
CELLS = lambda tr: tr.findall('w:tc', NS)
LINES = lambda tc: [text(p).strip() for p in tc.findall('w:p', NS)]


def parts(b):
    """The four tables, found by their first cell, plus the title paragraph."""
    out = {'title': next(p for p in b.body.findall('w:p', NS) if text(p).strip())}
    for t in b.body.findall('w:tbl', NS):
        first = norm(text(next(t.iter(W('tc'))))).lower()
        for key, name in (('details', 'project'), ('summary', 'meetingsummary'), ('follow', 'followitemsummary'), ('next_steps', 'nextsteps')):
            if first == name:
                out[key] = t
    lost = [k for k in ('details', 'summary') if k not in out]
    if lost:
        sys.exit('this file is not in the MOM format: no table for ' + ', '.join(lost))
    return out


def detail_cells(table):
    """{label: value cell} — label and value cells take turns in every row."""
    out = {}
    for tr in table.findall('w:tr', NS):
        cells = CELLS(tr)
        for label, value in zip(cells[::2], cells[1::2]):
            out[re.sub(r'\s+', ' ', ' '.join(LINES(label))).strip()] = value
    return out


def body_rows(table):
    """Rows under the two heading rows of Follow Item Summary."""
    return table.findall('w:tr', NS)[2:]


def norm_status(s):
    return re.sub(r'\s+', ' ', str(s)).strip().lower()


def shade(tc):
    return tc.find('w:tcPr/w:shd', NS)


def foot_date(b):
    return next((m[1].strip() for m in (re.search(r'\|\s*(\[Date\]|\d{1,2} [A-Za-z]+ \d{4})', t) for t in b.part_texts('footer')) if m), None)


def read(path, b=None):
    b = b or Book(path)
    p = parts(b)
    out = {'title': re.split(r'\s[–-]\s', text(p['title']), maxsplit=1)[-1].strip(), 'date': foot_date(b) or '',
           'details': {k: (v[0] if len(v) == 1 else v) for k, v in ((k, [x for x in LINES(c) if x]) for k, c in detail_cells(p['details']).items()) if v},
           'summary': [], 'follow': [], 'next_steps': []}
    for line in (x for x in LINES(CELLS(p['summary'].findall('w:tr', NS)[1])[0]) if x):
        m = re.match(r'(\d+)\.\s+(.*)', line)
        if m and int(m[1]) == len(out['summary']) + 1:
            out['summary'].append({'topic': m[2], 'lines': []})
        elif out['summary']:
            out['summary'][-1]['lines'].append(line)
    for i, tr in enumerate(body_rows(p['follow']) if 'follow' in p else [], 1):
        c = ['\n'.join(x for x in LINES(tc) if x) for tc in CELLS(tr)]
        out['follow'].append([int(c[0]) if c[0].isdigit() else i] + c[1:])
    if 'next_steps' in p:
        for tr in p['next_steps'].findall('w:tr', NS)[1:]:
            out['next_steps'] += [re.sub(r'^\d+\)\s*', '', x) for x in LINES(CELLS(tr)[0]) if x]
    return out


def fill(base, content, out):
    b = Book(base)
    p, was, say = parts(b), read(base), []
    for k in ('details', 'summary', 'follow', 'next_steps'):
        if k not in content:
            sys.exit(f'content.json has no "{k}": give it, or an empty list when the meeting had none')
    if content.get('title'):
        b.replace(was['title'], content['title'], within=p['title'])
    # meeting details
    cells = detail_cells(p['details'])
    given = {norm(k).lower(): v for k, v in content['details'].items()}
    unknown = [k for k in content['details'] if norm(k).lower() not in {norm(x).lower() for x in cells}]
    if unknown:
        sys.exit('no such line in Meeting details: ' + ', '.join(unknown) + '. The lines are: ' + ', '.join(cells))
    for label, tc in cells.items():
        value = given.get(norm(label).lower())
        if value is None:
            say.append(f'{label} still says "{" / ".join(x for x in LINES(tc) if x)}" from the older file')
            continue
        old = tc.findall('w:p', NS)
        for x in [b.para(old[0], v) for v in ([value] if isinstance(value, str) else value)]:
            old[0].addprevious(x)
        b.remove(*old)
    # header and footer
    if content.get('customer'):
        b.replace('[Customer]', content['customer'], parts=('header',))
    elif any('[Customer]' in t for t in b.part_texts('header')):
        say.append('the header still says "[Customer]": give "customer"')
    if content.get('company'):
        b.replace('[Company]', content['company'])
    elif any('[Company]' in t for t in b.part_texts('header') + b.part_texts('footer')):
        say.append('header and footer still say "[Company]": give "company", the name of your own company')
    prepared = content['details'].get('Prepared by')
    if prepared and was['details'].get('Prepared by'):
        b.replace(was['details']['Prepared by'], prepared, parts=('footer',))
    old_date = foot_date(b)
    if old_date and content.get('date'):
        b.replace(old_date, content['date'], parts=('footer',))
    elif old_date:
        say.append(f'the footer still says "{old_date}": give "date"')
    # Meeting Summary: one look for topics, one for the lines under them
    cell = CELLS(p['summary'].findall('w:tr', NS)[1])[0]
    old = cell.findall('w:p', NS)
    topic = next(x for x in old if re.match(r'\d+\.\s', text(x)))
    line = next((x for x in old if text(x).strip() and not re.match(r'\d+\.\s', text(x))), topic)
    for i, t in enumerate(content['summary'], 1):
        for x in [b.para(topic, f'{i}. {t["topic"]}')] + [b.para(line, s) for s in t.get('lines', [])]:
            old[0].addprevious(x)
    b.remove(*old)
    # Follow Item Summary: the number is written out, so it stays when an older item leaves the table
    if 'follow' in p and content['follow']:
        rows = body_rows(p['follow'])
        like = rows[0]
        tint = {**TINT, **{norm_status(text(CELLS(tr)[4])): shade(CELLS(tr)[4]).get(W('fill')) for tr in rows if shade(CELLS(tr)[4]) is not None and text(CELLS(tr)[4]).strip() not in ('', '—')}}
        for r in content['follow']:
            if len(r) != 6:
                sys.exit(f'follow item needs 6 cells (number, หัวข้อ, รายละเอียด, ตอบคำถาม, สถานะ, ผู้รับผิดชอบ), got {len(r)}: {r}')
            tr = b.row(like, [''] + [str(v) for v in r[1:]])
            b.write_number(CELLS(tr)[0], str(r[0]))
            if shade(CELLS(tr)[4]) is not None and norm_status(r[4]) in tint:
                shade(CELLS(tr)[4]).set(W('fill'), tint[norm_status(r[4])])
            rows[0].addprevious(tr)
        b.remove(*rows)
        b.repeat_header(p['follow'], 2)
    elif 'follow' in p:
        b.remove(p['follow'])
    elif content['follow']:
        sys.exit('the base has no Follow Item Summary: start from assets/MOM_Template.docx')
    # Next Steps
    if 'next_steps' in p and content['next_steps']:
        cell = CELLS(p['next_steps'].findall('w:tr', NS)[1])[0]
        old = cell.findall('w:p', NS)
        for i, s in enumerate(content['next_steps'], 1):
            old[0].addprevious(b.para(old[0], f'{i}) {s}'))
        b.remove(*old, *p['next_steps'].findall('w:tr', NS)[2:])
    elif 'next_steps' in p:
        b.remove(p['next_steps'])
    if b.drop_addins():
        say.append('took out the side panel of an Office add-in that came with the older file')
    b.save(out, new=True)
    print('saved', out)
    for s in say:
        print('  look:', s)


def compare(old, new):
    a, b = read(old), read(new)
    for k in a['details']:
        if a['details'].get(k) != b['details'].get(k):
            print(f"  {k}: {a['details'].get(k)} -> {b['details'].get(k)}")
    A, B = {r[0]: r[1:] for r in a['follow']}, {r[0]: r[1:] for r in b['follow']}
    names = ('หัวข้อ', 'รายละเอียด', 'ตอบคำถาม', 'สถานะ', 'ผู้รับผิดชอบ')
    print('\nFollow items')
    for n in sorted(set(A) | set(B)):
        if n not in B:
            print(f'  {n} {A[n][0]}: gone' + ('' if norm_status(A[n][3]) in ENDED else f' but was "{A[n][3]}"  <- check'))
        elif n not in A:
            print(f'  {n} {B[n][0]}: new, {B[n][3]}, {B[n][4]}')
        else:
            d = [f'{names[i]}: {A[n][i]} -> {B[n][i]}'.replace('\n', ' / ') for i in range(5) if norm(A[n][i]) != norm(B[n][i])]
            print(f'  {n} {B[n][0]}: ' + ('; '.join(d) + ('  <- the wording of an old item changed' if norm(A[n][0]) != norm(B[n][0]) else '') if d else 'nothing new'))
    print('\nTopics before: ' + ' | '.join(t['topic'] for t in a['summary']) + '\nTopics now:    ' + ' | '.join(t['topic'] for t in b['summary']))


def check(path):
    c, say = read(path), []
    everything = json.dumps(c, ensure_ascii=False)
    marks = OPEN.findall(everything)
    if marks:
        say.append(f'{len(marks)} open marks: ' + ', '.join(dict.fromkeys(marks)))
    left = [m for m in re.findall(r'\[[^\[\]"]{2,80}\]', everything) if not OPEN.match(m) and re.search(r'[A-Za-zก-๙]', m) and '", ' not in m]
    if left:
        say.append('template text left: ' + ', '.join(dict.fromkeys(left)))
    b = Book(path)
    frame = [m for k in ('header', 'footer') for t in b.part_texts(k) for m in re.findall(r'\[[^\[\]]+\]', t)]
    if frame:
        say.append('header and footer still say: ' + ', '.join(dict.fromkeys(frame)))
    nums = [r[0] for r in c['follow']]
    if len(set(nums)) != len(nums):
        say.append(f'follow item numbers repeat: {nums}')
    for r in c['follow']:
        if r[5].strip() in ('', '—', '-'):
            say.append(f'follow item {r[0]}: nobody named as owner')
    odd = {}
    for r in c['follow']:
        if norm_status(r[4]) not in {s.lower() for s in STATUS}:
            odd.setdefault(r[4], []).append(str(r[0]))
    for s, n in odd.items():
        say.append(f'status "{s}" on follow item {", ".join(n)} is not one of {", ".join(STATUS)} (fine if the series uses it)')
    if len({r[4] for r in c['follow'] if norm_status(r[4]) in ('closed', 'done')}) > 1:
        say.append('Closed and Done both appear: keep the word the series uses')
    print(f"{os.path.basename(path)}: {len(c['summary'])} topics, {len(nums)} follow items, {len(c['next_steps'])} next steps")
    for s in say:
        print('  -', s)
    print('not ready to send' if marks or left or frame else 'no open marks left')
    sys.exit(1 if marks or left or frame else 0)


def main(a):
    if len(a) == 2 and a[0] == 'read':
        print(json.dumps(read(a[1]), ensure_ascii=False, indent=1))
    elif len(a) == 4 and a[0] == 'fill':
        fill(a[1], json.load(open(a[2], encoding='utf-8')), a[3])
    elif len(a) == 3 and a[0] == 'compare':
        compare(a[1], a[2])
    elif len(a) == 2 and a[0] == 'check':
        check(a[1])
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    if hasattr(signal, 'SIGPIPE'):                # `| head` may close the output early
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    main(sys.argv[1:])
