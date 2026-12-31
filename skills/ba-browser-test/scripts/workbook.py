#!/usr/bin/env python3
"""Fill, run and check the team's test workbook without breaking its layout.

  workbook.py fill   TEMPLATE.xlsx CASES.json OUT.xlsx     write test cases; adds TS/TD sheets and rows as needed
  workbook.py run    DEFINITION.xlsx OUT.xlsx --env UAT [--id UAT-R1] [--url https://...] [--build 2.4] [--ready-only]
                                                           a clean copy for one round; the definition stays as it is
  workbook.py record RUN.xlsx RESULTS.json [--again]       write results and evidence of the named cases only
  workbook.py sync   FILE.xlsx [OUT.xlsx]                  after rows or sheets were added by hand: Summary, Index, lists
  workbook.py check  FILE.xlsx                             does Summary count every case, and is anything filled in wrong
  workbook.py report FILE.xlsx                             Pass x · Fail y · ... then each fail and each pending case

CASES.json    {"project": "...", "build": "...", "revision": "D0.1", "sheets": [{"no": "TS01", "name": "Login",
               "scenario": "...", "cases": [{"tc": "TS01_TC01", "type": "Positive", "title": "...", "steps": "1. ...",
               "data": "TD: ...", "expect": "...", "expect_images": ["images/x.png"], "source": "BR-012", "pre": "...",
               "ready": "Ready", "note": "", "td": {"testerUser (alias)": "Creator", "documentName": "..."}}]}],
               "refs": {"Ref_Test_User": [["Creator1", "ผู้สร้างเอกสาร", ...]], "Ref_Test_Document": [[...]]}}
              refs = rows under the headings of a Ref sheet, in column order. With "refs" there, Ref sheets left empty are taken out.
RESULTS.json  {"TS01_TC01": {"status": "Pass", "actual": "...", "tester": "...", "how": "Manual", "date": "2026-12-24",
               "images": ["evidence/UAT-R1/TS01_TC01_s5_result.png"], "file": "", "video": "", "issue": "", "note": "..."}}

Pictures are looked for next to the JSON file, then next to the workbook. A blank status means Not Run. Pending means it was
run and can't be judged yet. Needs openpyxl and Pillow.
"""
import copy
import datetime
import glob
import html
import json
import os
import re
import shutil
import sys
import zipfile

from openpyxl import load_workbook
from openpyxl.drawing.image import Image as Picture
from openpyxl.formatting.formatting import ConditionalFormattingList
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, OneCellAnchor
from openpyxl.drawing.xdr import XDRPositiveSize2D
from openpyxl.utils import get_column_letter as L
from openpyxl.utils.units import pixels_to_EMU as emu
from openpyxl.workbook.properties import CalcProperties
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.table import Table

STATUS = ['Pass', 'Fail', 'Pending', 'Blocked', 'Cancel']
LISTS = {'C': 'Positive,Negative', 'M': 'Pass,Pending,Fail,Cancel,Blocked', 'P': 'Automated,Manual', 'V': 'Ready,Draft,Pending'}
FAR = 2000            # formulas look this far down, so pasted rows are counted too
DEFINITION = 'ABCDEFGHITUV'
RESULT = 'JKLMNOPQRS'
TYPES = {'Positive': ('375623', 'E2EFDA'), 'Negative': ('833C0C', 'FCE4D6'), 'Automated': ('1F4E79', 'DDEBF7'), 'Manual': ('7F6000', 'FFF2CC')}
FOOT = 'สรุปผลการทดสอบ'
TS = re.compile(r'^TS(\d+)')
THAI_MARK = re.compile('[\u0e31\u0e34-\u0e3a\u0e47-\u0e4e]')   # vowels and tones above or below take no width


def ts_sheets(wb):
    return sorted((ws for ws in wb if TS.match(ws.title)), key=lambda ws: int(TS.match(ws.title).group(1)))


def td_sheet(wb, ts):
    no = TS.match(ts.title).group(1)
    return next((ws for ws in wb if re.match(r'^TD%s(\D|$)' % no, ws.title)), None)


def ref_sheets(wb):
    return [ws for ws in wb if ws.title.startswith('Ref_')]


def foot(ws):
    return next((r for r in range(2, ws.max_row + 1) if ws.cell(r, 1).value == FOOT), None)


def cases(ws):
    """[(row, tc)] of every filled case row, footer left out."""
    f = foot(ws)
    return [(r, str(ws.cell(r, 4).value).strip()) for r in range(2, ws.max_row + 1)
            if ws.cell(r, 4).value not in (None, '') and not (f and f <= r <= f + 8 and ws.cell(r, 5).value in (None, ''))]


def text(ws, at):
    v = ws[at].value
    return '' if v is None else str(v).strip()


def ref(ws, col):
    return f"'{ws.title}'!${col}$2:${col}${FAR}"


def look(src, dst):
    for a in ('font', 'border', 'fill', 'number_format', 'protection', 'alignment'):
        setattr(dst, a, copy.copy(getattr(src, a)))


def info_rows(wb):
    """{label: row} of the Execution Information block on the Summary, wherever it has moved to."""
    sm = wb['00_Summary']
    first = next((r for r in range(10, sm.max_row + 1) if 'Execution Information' in str(sm.cell(r, 1).value or '')), 16)
    return {sm.cell(r, 2).value: r for r in range(first + 1, sm.max_row + 1) if sm.cell(r, 2).value}


def info(wb, values):
    for k, r in info_rows(wb).items():
        if values.get(k) is not None:
            wb['00_Summary'].cell(r, 3).value = values[k]
            wb['00_Summary'].cell(r, 3).number_format = '@'


def told(wb, key):
    r = info_rows(wb).get(key)
    return text(wb['00_Summary'], f'C{r}') if r else ''


def lines(value, width, size=16):
    """How many lines a wrapped cell needs. Widths of the small Thai fonts the workbook uses (Cordia New, TH Sarabun New)."""
    room, n = (width * 7 - 8) * .97, 0
    px = size * 4 / 3
    wide = lambda ch: (.40 if '\u0e00' <= ch <= '\u0e7f' else .19 if ch in "ijlft.,:;'|!()[]-/ " else .56 if ch in 'mwMW' else .42 if ch.isupper() else .37) * px
    for line in str(value).split('\n'):
        x, n = 0, n + 1
        for word in re.findall('[\u0e00-\u0e7f]|\\s+|[^\\s\u0e00-\u0e7f]+', THAI_MARK.sub('', line)):
            w = sum(map(wide, word))
            if x + w > room and x > 0:
                n, x = n + 1, 0
                if word.isspace():
                    continue
            while w > room:
                n, w = n + 1, w - room
            x += w
    return n


def height(ws, r, upto=22, least=22):
    """Tall enough for the longest wrapped cell of the row."""
    need = max([1] + [lines(ws.cell(r, c).value, width(ws, c)) for c in range(1, upto + 1) if ws.cell(r, c).value and not str(ws.cell(r, c).value).startswith('=')])
    ws.row_dimensions[r].height = min(409, max(least, need * 22 + 4))


def width(ws, c):
    for d in ws.column_dimensions.values():  # one entry can stand for several columns
        if d.width and (d.min or 0) <= c <= (d.max or 0):
            return d.width
    d = ws.column_dimensions.get(L(c))
    return d.width if d is not None and d.width else 9


# ---------------------------------------------------------------- keep the counting honest
def sync(wb):
    """Summary, Index, local totals, drop-downs and page setup, made again from the cases that are really there."""
    sm, ix, tss = wb['00_Summary'], wb['00_Index'], ts_sheets(wb)
    shown = wb._shown = {}   # what each formula comes to, so that previews show numbers too

    def put(ws, at, formula, value):
        ws[at] = formula
        shown[ws.title, at] = value

    count = {}
    for ws in tss:
        rows = [r for r, _ in cases(ws)]
        status = [text(ws, f'M{r}') for r in rows]
        k = count[ws.title] = {s: sum(x.lower() == s.lower() for x in status) for s in STATUS}
        k['total'], k['wrong'] = len(rows), sum(1 for x in status if x) - sum(k[s] for s in STATUS)
        k['left'] = k['total'] - sum(k[s] for s in STATUS)
        for col, names in (('C', ('Positive', 'Negative')), ('P', ('Automated', 'Manual'))):
            for name in names:
                k[name] = sum(text(ws, f'{col}{r}').lower() == name.lower() for r in rows)
        last = max([51] + rows)
        f = foot(ws)
        styles = [[copy.copy(ws.cell(f + i, c)._style) for c in (1, 2)] for i in range(9)] if f else None
        if f:
            for rng in [m for m in ws.merged_cells.ranges if m.min_row >= f and m.min_col == 1]:
                ws.unmerge_cells(str(rng))
            for i in range(9):
                for c in (1, 2):
                    if not (f + i <= last and ws.cell(f + i, 4).value not in (None, '')):
                        ws.cell(f + i, c).value = None
        for r in range(52, last + 1):  # rows added by hand get the look of the first case row
            for c in range(1, 23):
                look(ws.cell(2, c), ws.cell(r, c))
        f = last + 2
        done = lambda n: sum(n[s] for s in STATUS if s != 'Pending') / n['total'] if n['total'] else 0
        for i, (a, b, v) in enumerate([(FOOT, None, None), ('Total', f'=COUNTA($D$2:$D${FAR})', k['total'])]
                                      + [(s, f'=COUNTIFS($D$2:$D${FAR},"<>",$M$2:$M${FAR},"{s}")', k[s]) for s in STATUS]
                                      + [('Not Run', f'=B{f + 1}-SUM(B{f + 2}:B{f + 6})', k['left']),
                                         ('Progress', f'=IF(B{f + 1}=0,0,(B{f + 2}+B{f + 3}+B{f + 5}+B{f + 6})/B{f + 1})', done(k))]):
            ws.cell(f + i, 1).value = a
            put(ws, f'B{f + i}', b, v) if b else setattr(ws.cell(f + i, 2), 'value', None)
            if styles:
                for c in (1, 2):
                    ws.cell(f + i, c)._style = copy.copy(styles[i][c - 1])
        ws.merge_cells(start_row=f, end_row=f, start_column=1, end_column=2)
        for t in ws.tables.values():
            t.ref = f'A1:V{last}'
            if t.autoFilter:
                t.autoFilter.ref = t.ref
        ws.data_validations.dataValidation = []
        for col, options in LISTS.items():
            pick(ws, f'{col}2:{col}{last}', options)
        old = {r.formula[0].split('=')[-1].strip('"'): r for rs in ws.conditional_formatting._cf_rules.values() for r in rs if r.formula}
        ws.conditional_formatting = ConditionalFormattingList()
        for col, options in (('C', LISTS['C']), ('M', LISTS['M']), ('P', LISTS['P'])):
            for o in options.split(','):
                if o in old:
                    ws.conditional_formatting.add(f'{col}2:{col}{last}', CellIsRule(operator='equal', formula=[f'"{o}"'], font=old[o].dxf.font if old[o].dxf else None,
                                                                                    fill=old[o].dxf.fill if old[o].dxf else None))
        # two small counters outside the table; Summary adds them up across every sheet, listed or not
        put(ws, 'X1', f'=COUNTA($D$2:$D${FAR})', k['total'])
        ws['X1'].number_format = '"นับได้ "0" เคส"'
        put(ws, 'Y1', f'=COUNTIFS($D$2:$D${FAR},"<>",$M$2:$M${FAR},"<>")-SUM(B{f + 2}:B{f + 6})', k['wrong'])
        ws['Y1'].number_format = '"สถานะผิด "0;"สถานะผิด "-0;"สถานะถูกทั้งหมด"'
        ws['X1'].font = ws['Y1'].font = Font(name='Cordia New', size=14, color='BFBFBF')
        ws.column_dimensions['X'].width, ws.column_dimensions['Y'].width = 15, 18

    # Summary: one line per TS sheet
    total = next(r for r in range(10, sm.max_row + 1) if sm.cell(r, 2).value == 'รวมทั้งหมด')
    have, want = total - 10, max(len(tss), 1)
    if want != have:
        k, bottom = want - have, sm.max_row
        block = [[(sm.cell(r, c).value, copy.copy(sm.cell(r, c)._style)) for c in range(1, 11)] for r in range(total, bottom + 1)]
        heights = [sm.row_dimensions[r].height for r in range(total, bottom + 1)]
        merges = [m for m in sm.merged_cells.ranges if m.min_row >= total]
        spots = [(m.min_row + k, m.max_row + k, m.min_col, m.max_col) for m in merges]
        for m in list(merges):
            sm.unmerge_cells(str(m))
        for r in range(min(total, total + k), bottom + max(k, 0) + 1):
            for c in range(1, 11):
                sm.cell(r, c).value = None
                sm.cell(r, c)._style = copy.copy(sm.cell(2, 1)._style)
        for r in range(10, 10 + want):
            sm.row_dimensions[r].height = 22
            for c in range(1, 11):
                sm.cell(r, c)._style = copy.copy(sm.cell(10, c)._style)
        for i, row in enumerate(block):
            sm.row_dimensions[total + k + i].height = heights[i]
            for c, (v, st) in enumerate(row, start=1):
                sm.cell(total + k + i, c).value, sm.cell(total + k + i, c)._style = v, st
        for a, b, c, d in spots:
            sm.merge_cells(start_row=a, end_row=b, start_column=c, end_column=d)
        total += k
    allof = {key: sum(k[key] for k in count.values()) for key in (*STATUS, 'total', 'left', 'wrong', 'Positive', 'Negative', 'Automated', 'Manual')}
    for i, ws in enumerate(tss):
        r, k = 10 + i, count[ws.title]
        sm.cell(r, 1).value = TS.match(ws.title).group(0)
        put(sm, f'B{r}', f"=IF('{ws.title}'!B2=\"\",\"\",'{ws.title}'!B2)", text(ws, 'B2'))
        put(sm, f'C{r}', f"=COUNTA({ref(ws, 'D')})", k['total'])
        for j, s in enumerate(STATUS):
            put(sm, f'{L(4 + j)}{r}', f"=COUNTIFS({ref(ws, 'D')},\"<>\",{ref(ws, 'M')},\"{s}\")", k[s])
        put(sm, f'I{r}', f'=C{r}-SUM(D{r}:H{r})', k['left'])
        put(sm, f'J{r}', f'=IF(C{r}=0,0,(D{r}+E{r}+G{r}+H{r})/C{r})', done(k))
        sm.cell(r, 10).number_format = '0%'
        sm.row_dimensions[r].height = max(22, lines(text(ws, 'B2'), width(sm, 2)) * 22)
    for c, key in zip(range(3, 10), ('total', *STATUS, 'left')):
        put(sm, f'{L(c)}{total}', f'=SUM({L(c)}10:{L(c)}{total - 1})', allof[key])
    put(sm, f'J{total}', f'=IF(C{total}=0,0,(D{total}+E{total}+G{total}+H{total})/C{total})', done(allof))
    put(sm, 'A4', f'=C{total}', allof['total'])
    for j, s in enumerate(STATUS):
        put(sm, f'{L(3 + j)}6', f'={L(4 + j)}{total}', allof[s])
    put(sm, 'C4', '=C6', allof['Pass'])
    put(sm, 'E4', '=D6', allof['Fail'])
    put(sm, 'G4', '=A4-(C6+D6+E6+F6+G6)', allof['left'])
    put(sm, 'I4', '=IF(A4=0,0,(C6+D6+F6+G6)/A4)', done(allof))
    for r in range(total + 1, sm.max_row + 1):
        for lab, val, col, names in ((1, 2, 'C', ('Positive', 'Negative')), (4, 5, 'P', ('Automated', 'Manual'))):
            name = sm.cell(r, lab).value
            if name in names:
                put(sm, f'{L(val)}{r}', '=' + '+'.join(f"COUNTIFS({ref(ws, 'D')},\"<>\",{ref(ws, col)},\"{name}\")" for ws in tss), allof[name])
    shades = {str(rng.sqref)[0]: rs[0] for rng, rs in sm.conditional_formatting._cf_rules.items() if str(rng.sqref)[0] in 'DEFGH'}
    sm.conditional_formatting = ConditionalFormattingList()
    for col, x in shades.items():
        sm.conditional_formatting.add(f'{col}10:{col}{total}', CellIsRule(operator='greaterThan', formula=['0'], font=x.dxf.font if x.dxf else None, fill=x.dxf.fill if x.dxf else None))
    sm.data_validations.dataValidation = []
    for key, options in (('Workbook mode', 'Master,Run Copy'), ('Environment', 'DEV,UAT,SIT')):
        if key in info_rows(wb):
            pick(sm, f'C{info_rows(wb)[key]}', options)

    # Index: one line per case. An empty set (the blank template) keeps its fifty lines, for filling in by hand
    head, r = [copy.copy(ix.cell(5, c)._style) for c in range(1, 9)], 5
    ix.column_dimensions['H'].width = 36  # a sheet name has up to 31 characters
    for ws in tss:
        q = f"'{ws.title}'!"
        for n in [x for x, _ in cases(ws)] or range(2, 52):
            there = text(ws, f'D{n}')
            for c, col in enumerate('ABDCEPM', start=1):
                put(ix, f'{L(c)}{r}', f'=IF({q}D{n}="","",IF({q}{col}{n}="","",{q}{col}{n}))', text(ws, f'{col}{n}') if there else '')
            put(ix, f'H{r}', f'=IF({q}D{n}="","","{ws.title}")', ws.title if there else '')
            for c in range(1, 9):
                ix.cell(r, c)._style = copy.copy(head[c - 1])
            ix.row_dimensions[r].height = 22 * max(lines(text(ws, f'E{n}'), width(ix, 5)), lines(text(ws, f'B{n}'), width(ix, 2)), 1) if there else None
            r += 1
    for x in range(r, ix.max_row + 1):
        ix.row_dimensions[x].height = None
        for c in range(1, 9):
            ix.cell(x, c).value, ix.cell(x, c)._style = None, copy.copy(ix.cell(1, 12)._style)
    for t in ix.tables.values():
        t.ref = f'A4:H{r - 1}'
        if t.autoFilter:
            t.autoFilter.ref = t.ref
    rules = [x for rs in ix.conditional_formatting._cf_rules.values() for x in rs]
    ix.conditional_formatting = ConditionalFormattingList()
    done_ = set()
    for x in rules:
        key = re.sub(r'.*"(\w+)".*', r'\1', x.formula[0]) if x.formula else ''
        if key in STATUS and key not in done_ and x.dxf:
            done_.add(key)
            ix.conditional_formatting.add(f'G5:G{r - 1}', CellIsRule(operator='equal', formula=[f'"{key}"'], font=x.dxf.font, fill=x.dxf.fill))
    for col, names in (('D', ('Positive', 'Negative')), ('F', ('Automated', 'Manual'))):
        for name in names:
            ix.conditional_formatting.add(f'{col}5:{col}{r - 1}', CellIsRule(operator='equal', formula=[f'"{name}"'], font=Font(color=TYPES[name][0]), fill=PatternFill('solid', bgColor=TYPES[name][1])))
    ix['A2'] = f"Run Copy: {told(wb, 'Run ID') or '[TBC]'} ({told(wb, 'Environment') or '[TBC]'})" if told(wb, 'Workbook mode') == 'Run Copy' else 'Master Test Script: DEV / UAT'

    # the check tile: what the sheets really hold against what Summary and Index show
    last_ref = 'Ref_Test_User' if 'Ref_Test_User' in wb.sheetnames else wb.sheetnames[-1]
    for c, src in (('K3', 'I3'), ('K4', 'I4'), ('K5', 'C5'), ('L5', 'C5'), ('M5', 'C5'), ('K6', 'C6'), ('L6', 'C6'), ('M6', 'C6')):
        look(sm[src], sm[c])
    sm['K3'] = 'ตรวจยอด'
    put(sm, 'K4', '=IF(AND(OR(K6=A4,K6="-"),L6=A4,M6=0),"ครบ","ไม่ครบ")', 'ไม่ครบ' if allof['wrong'] else 'ครบ')
    sm['K4'].number_format = 'General'
    sm['K5'], sm['L5'], sm['M5'] = 'เคสจริง', 'ใน Index', 'สถานะผิด'
    span = f'{tss[0].title}:{last_ref}'  # adds up X1 of every sheet in between, also one that Summary doesn't know yet
    put(sm, 'K6', f'=IFERROR(SUM({span}!X1),"-")' if re.fullmatch(r'[A-Za-z_]\w*:[A-Za-z_]\w*', span, re.A) else f"=IFERROR(SUM('{span}'!X1),\"-\")", allof['total'])
    put(sm, 'L6', f"=SUMPRODUCT(--('00_Index'!$C$5:$C${r + 1500}<>\"\"))", allof['total'])
    put(sm, 'M6', '=' + '+'.join(f"'{ws.title}'!$Y$1" for ws in tss), allof['wrong'])
    red, green = Font(bold=True, color='C00000'), Font(bold=True, color='548235')
    sm.conditional_formatting.add('K4', FormulaRule(formula=['$K$4="ไม่ครบ"'], font=red, fill=PatternFill('solid', bgColor='FCE4E4')))
    sm.conditional_formatting.add('K4', FormulaRule(formula=['$K$4="ครบ"'], font=green))
    for c, w in (('K', 13), ('L', 11), ('M', 11)):
        sm.column_dimensions[c].width = w

    for ws in wb:  # one page wide, headings on every page: for printing and for looking the file over
        ws.page_setup.orientation, ws.page_setup.paperSize = 'landscape', 9 if ws.title[:2] in ('00', 'Re') else 8
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
        if ws.title != '00_Summary':
            ws.print_title_rows = '4:4' if ws.title == '00_Index' else '1:1'
    wb.calculation = CalcProperties(fullCalcOnLoad=True)  # Excel recalculates when the file is opened


def pick(ws, where, options):
    dv = DataValidation(type='list', formula1=f'"{options}"', allow_blank=True, showErrorMessage=True)
    dv.add(where)
    ws.add_data_validation(dv)


def new_pair(wb, no, like_ts, like_td, name):
    out = []
    for kind, like in (('TS', like_ts), ('TD', like_td)):
        ws = wb.copy_worksheet(like)
        ws.title = f'{kind}{no:02d}_{name}'[:31]
        ws.freeze_panes, ws.sheet_properties.tabColor = like.freeze_panes, like.sheet_properties.tabColor
        if kind == 'TS':
            t = next(iter(like.tables.values()))
            n = Table(displayName=f'T09TS{no:02d}', ref=t.ref)
            n.tableStyleInfo = copy.copy(t.tableStyleInfo)
            ws.add_table(n)
            for rng, rs in like.conditional_formatting._cf_rules.items():
                for r in rs:
                    ws.conditional_formatting.add(str(rng.sqref), copy.copy(r))
        out.append(ws)
    at = wb.sheetnames.index('Ref_Test_User') if 'Ref_Test_User' in wb.sheetnames else len(wb.sheetnames)
    for ws in out:
        wb.move_sheet(ws, at - wb.sheetnames.index(ws.title))
        at += 1
    return out


def rename(wb, ws, title):
    title = re.sub(r"[\[\]:*?/\\']", '', title)[:31]
    if ws.title != title:
        ws.title = title


# ---------------------------------------------------------------- pictures in cells
def find_file(name, places):
    return next((p for p in ([name] if os.path.isabs(name) else [os.path.join(d, name) for d in places]) if os.path.exists(p)), None)


def pictures(ws, r, col, files, places):
    """Put pictures one under the other in a cell, with their names below. Returns (names put in, names not found)."""
    c = ord(col) - 64
    ws._images = [p for p in ws._images if not (p.anchor._from.col == c - 1 and p.anchor._from.row == r - 1)]
    found, lost = [], []
    for f in files:
        file = find_file(f, places)
        (found if file else lost).append(file or f)
    names = '\n'.join(os.path.basename(f) for f in found)
    if found:
        below = lines(names, width(ws, c)) * 22 + 8       # points kept free for the names
        pics = [Picture(f) for f in found]
        wide = [min(1, (width(ws, c) * 7 - 12) / p.width) for p in pics]
        # Excel stops a row at 409 points: several pictures shrink together, or the last ones would lie over the next case
        room = (409 - below) / 0.75 - 4 - 6 * len(pics)
        less = min(1, room / sum(p.height * k for p, k in zip(pics, wide)))
        top = 4
        for pic, k in zip(pics, wide):
            pic.width, pic.height = int(pic.width * k * less), int(pic.height * k * less)
            pic.anchor = OneCellAnchor(_from=AnchorMarker(col=c - 1, colOff=emu(6), row=r - 1, rowOff=emu(top)), ext=XDRPositiveSize2D(emu(pic.width), emu(pic.height)))
            ws.add_image(pic)
            top += pic.height + 6
        ws[f'{col}{r}'] = names
        ws[f'{col}{r}'].alignment = Alignment(wrap_text=True, vertical='bottom')
        ws.row_dimensions[r].height = min(409, max(ws.row_dimensions[r].height or 22, top * 0.75 + below))
    return found, lost


# ---------------------------------------------------------------- writing the cases
def fill(template, plan, out, here='.'):
    wb = load_workbook(template)
    tss = ts_sheets(wb)
    base_ts, base_td = tss[-1], td_sheet(wb, tss[-1])
    used, lost = [], []
    for s in plan['sheets']:
        no = int(re.sub(r'\D', '', s['no']))
        name = re.sub('[^\\w\u0e00-\u0e7f]+', '_', s.get('name') or s['scenario']).strip('_')
        ts = next((w for w in ts_sheets(wb) if int(TS.match(w.title).group(1)) == no), None)
        td = td_sheet(wb, ts) if ts else None
        if ts is None:
            ts, td = new_pair(wb, no, base_ts, base_td, name)
        rename(wb, ts, f'TS{no:02d}_{name}'), rename(wb, td, f'TD{no:02d}_{name}')
        used += [ts.title, td.title]
        heads = {str(td.cell(1, c).value).strip(): c for c in range(1, td.max_column + 1) if td.cell(1, c).value}
        f = foot(ts)
        if f and len(s['cases']) + 1 >= f:  # make room above the local totals before writing
            for rng in [m for m in ts.merged_cells.ranges if m.min_row >= f]:
                ts.unmerge_cells(str(rng))
            shift = len(s['cases']) + 3 - f
            ts.move_range(f'A{f}:B{f + 8}', rows=shift)
        for i, c in enumerate(s['cases']):
            r = 2 + i
            row = {'A': s['no'], 'B': s['scenario'], 'C': c.get('type'), 'D': c['tc'], 'E': c['title'], 'F': c['steps'], 'G': c.get('data'), 'H': c['expect'],
                   'I': c.get('expect_image'), 'S': c.get('note'), 'T': c.get('source'), 'U': c.get('pre'), 'V': c.get('ready', 'Draft')}
            for k in range(1, 23):
                if r > 51:
                    look(ts.cell(2, k), ts.cell(r, k))
            for col, v in row.items():
                ts[f'{col}{r}'] = v or None
            height(ts, r)
            lost += [f"{c['tc']}: {x}" for x in pictures(ts, r, 'I', c.get('expect_images') or [], (here, os.path.dirname(os.path.abspath(out))))[1]]
            td.cell(r, 1).value = c['tc']
            for k, v in (c.get('td') or {}).items():
                if k not in heads:
                    raise SystemExit(f"{c['tc']}: '{k}' is not a TD column. Columns: {', '.join(heads)}")
                td.cell(r, heads[k]).value = v
            if r > 51:
                for k in range(1, td.max_column + 1):
                    look(td.cell(2, k), td.cell(r, k))
            height(td, r, td.max_column)
        for r in range(2 + len(s['cases']), 52):
            ts.row_dimensions[r].height = None
    for ws in [w for w in wb if re.match(r'^T[SD]\d', w.title) and w.title not in used]:
        wb.remove(ws)
    refs(wb, plan.get('refs'))
    info(wb, {'Project / Site': plan.get('project'), 'Product / build version': plan.get('build'), 'Definition revision': plan.get('revision', 'D0.1'), 'Workbook mode': 'Master'})
    wb.properties.title = f"Test Script: {plan['project']}" if plan.get('project') else 'Test Script'
    sync(wb)
    save(wb, out)
    for x in lost:
        print('  expected picture not found:', x)


def refs(wb, given):
    """Rows for the Ref sheets. Once some are given, sheets that stay empty are taken out."""
    if given is None:
        return
    names = [ws.title for ws in ref_sheets(wb)]
    for name, rows_ in given.items():
        if name not in names:
            raise SystemExit(f"no sheet '{name}' in the template. There are: {', '.join(names)}")
        ws = wb[name]
        cols = ws.max_column
        for r in range(2, max(ws.max_row, len(rows_) + 1) + 1):
            row = rows_[r - 2] if r - 2 < len(rows_) else []
            if len(row) > cols:
                raise SystemExit(f'{name} has {cols} columns, row {r - 1} has {len(row)}')
            for c in range(1, cols + 1):
                look(ws.cell(2, c), ws.cell(r, c))
                ws.cell(r, c).value = (row[c - 1] or None) if c <= len(row) else None
            ws.row_dimensions[r].height = None
            if row:
                height(ws, r, cols)
    for ws in ref_sheets(wb):
        if not any(c.value for row in ws.iter_rows(min_row=2) for c in row):
            wb.remove(ws)


def run(src, out, env, url=None, build=None, rid=None, ready_only=False):
    wb = load_workbook(src)
    waiting = [tc for ws, r, tc, v in rows(wb) if str(v['V'] or '').strip().lower() != 'ready']
    if ready_only:
        for ts in ts_sheets(wb):
            td = td_sheet(wb, ts)
            keep = [(r, tc) for r, tc in cases(ts) if tc not in waiting]
            if not keep:
                wb.remove(ts), td is not None and wb.remove(td)
                continue
            if td is not None:
                compact(td, [r for r in range(2, td.max_row + 1) if td.cell(r, 1).value and str(td.cell(r, 1).value).strip() not in waiting], td.max_column)
            compact(ts, [r for r, _ in keep], 22)
        if not ts_sheets(wb):
            raise SystemExit('no case is Ready: nothing to run yet')
    for ws in ts_sheets(wb):
        for r, _ in cases(ws):
            for c in RESULT:
                if c != 'S':
                    ws[f'{c}{r}'] = None
        ws._images = [p for p in ws._images if p.anchor._from.col == 8]  # expected pictures stay, old evidence goes
    info(wb, {'Workbook mode': 'Run Copy', 'Environment': env, 'Environment URL': url or '[TBC]', 'Product / build version': build or told(wb, 'Product / build version') or '[TBC]',
              'Test Date': '', 'Run ID': rid or os.path.splitext(os.path.basename(out))[0]})
    sync(wb)
    save(wb, out)
    if waiting:
        print(f"  {len(waiting)} case(s) are not Ready: {', '.join(waiting)}. " + ('Left out of this round.' if ready_only else
              'They are in this copy: settle them before it goes to the customer, or make it again with --ready-only.'))


def compact(ws, keep, cols):
    """Only these rows stay, moved up under the heading in their order."""
    kept = [([(ws.cell(r, c).value, copy.copy(ws.cell(r, c)._style)) for c in range(1, cols + 1)], ws.row_dimensions[r].height, r) for r in keep]
    f = foot(ws) or ws.max_row + 1
    for r in range(2, f):
        for c in range(1, cols + 1):
            ws.cell(r, c).value = None
        ws.row_dimensions[r].height = None
    to = {}
    for i, (row, tall, old) in enumerate(kept, start=2):
        for c, (v, st) in enumerate(row, start=1):
            ws.cell(i, c).value, ws.cell(i, c)._style = v, st
        ws.row_dimensions[i].height, to[old - 1] = tall, i - 1
    ws._images = [p for p in ws._images if p.anchor._from.row in to]
    for p in ws._images:
        p.anchor._from.row = to[p.anchor._from.row]


# ---------------------------------------------------------------- saving
def free_to_write(path):
    lock = os.path.join(os.path.dirname(os.path.abspath(path)), '~$' + os.path.basename(path))
    if os.path.exists(lock):
        raise SystemExit(f'{os.path.basename(path)} is open in Excel. Ask whoever has it to close it: Excel saves the whole file over ours.')


def save(wb, out, over=False):
    if os.path.exists(out) and not over:
        raise SystemExit(f'{out} is already there: give the new version its own name')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    wb.save(out)
    show_results(out, getattr(wb, '_shown', {}))
    print('saved', out)


def show_results(path, shown):
    """openpyxl saves formulas without their results, and a preview or Protected View would show empty totals. Write them in."""
    tmp = path + '.tmp'
    with zipfile.ZipFile(path) as z, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as new:
        parts = lambda name, tag: [dict(re.findall(r'([\w:]+)="([^"]*)"', t)) for t in re.findall(f'<{tag} [^>]*>', z.read(name).decode('utf-8'))]
        target = {x['Id']: re.sub('^(/?xl/)?', 'xl/', x['Target']) for x in parts('xl/_rels/workbook.xml.rels', 'Relationship')}
        title = {target[x['r:id']]: html.unescape(x['name']) for x in parts('xl/workbook.xml', 'sheet')}
        for part in z.infolist():
            data = z.read(part)
            if part.filename in title:
                def result(m):
                    v = shown.get((title[part.filename], m.group(1)))
                    if v is None:
                        return m.group(0)
                    kind, v = (' t="str"', html.escape(v, quote=False)) if isinstance(v, str) else ('', repr(v))
                    return f'<c r="{m.group(1)}"{m.group(2)}{kind}><f>{m.group(3)}</f><v>{v}</v></c>'
                data = re.sub(r'<c r="([A-Z]+\d+)"((?: s="\d+")?)><f>([^<]*)</f><v\s*(?:/>|></v>)</c>', result, data.decode('utf-8')).encode('utf-8')
            new.writestr(part, data)
    os.replace(tmp, path)


# ---------------------------------------------------------------- results
def record(path, results, again=False, here='.'):
    free_to_write(path)
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    backup = re.sub(r'\.xlsx$', f'_backup-{stamp}.xlsx', path)
    wb = load_workbook(path)
    if told(wb, 'Workbook mode').lower() == 'master':
        raise SystemExit('this is the definition (Master). Make a run copy first: workbook.py run ...')
    where = {tc: (ws, r) for ws in ts_sheets(wb) for r, tc in cases(ws)}
    places = (here, os.path.dirname(os.path.abspath(path)))
    done, left = [], []
    for tc, v in results.items():
        if tc not in where:
            left.append(f'{tc}: not in this workbook')
            continue
        ws, r = where[tc]
        if ws[f'M{r}'].value and not again:
            left.append(f"{tc}: already {ws[f'M{r}'].value} by {ws[f'O{r}'].value or 'someone'}, left alone (--again for a retest)")
            continue
        if v.get('status') and v['status'] not in STATUS:
            left.append(f"{tc}: '{v['status']}' is not a status ({', '.join(STATUS)}, or blank for Not Run)")
            continue
        if again and ws[f'M{r}'].value:
            was = f"ครั้งก่อน {ws[f'M{r}'].value} {ws[f'Q{r}'].value or ''} {ws[f'O{r}'].value or ''}: {ws[f'L{r}'].value or ''}".strip()
            v['note'] = '\n'.join(x for x in (v.get('note'), was) if x)
        day = v.get('date')
        cells = {'J': None, 'K': v.get('file'), 'L': v.get('actual'), 'M': v.get('status') or None, 'N': v.get('video'), 'O': v.get('tester'), 'P': v.get('how'),
                 'Q': datetime.date.fromisoformat(day).strftime('%d/%m/%Y') if day else None, 'R': v.get('issue')}
        for c, x in cells.items():
            ws[f'{c}{r}'] = x or None
        if v.get('note'):
            ws[f'S{r}'] = '\n'.join(x for x in (ws[f'S{r}'].value, v['note']) if x)
        height(ws, r)
        keep = [p for p in ws._images if p.anchor._from.row == r - 1 and p.anchor._from.col == 8]
        if keep:  # the expected picture needs its room too
            ws.row_dimensions[r].height = min(409, max(ws.row_dimensions[r].height, sum(p.anchor.ext.cy for p in keep) / 12700 + 30))
        left += [f'{tc}: evidence {x} not found' for x in pictures(ws, r, 'J', [x for x in v.get('images') or [] if x], places)[1]]
        done.append(tc)
    for x in left:
        print('  not written:', x)
    if not done:
        return print('nothing recorded, the file is as it was')
    shutil.copy2(path, backup)
    days = sorted({datetime.datetime.strptime(str(v['Q']), '%d/%m/%Y') for *_, v in rows(wb) if re.fullmatch(r'\d\d/\d\d/\d{4}', str(v['Q'] or ''))})
    if days:
        info(wb, {'Test Date': ' - '.join(dict.fromkeys(d.strftime('%d/%m/%Y') for d in (days[0], days[-1])))})
    sync(wb)
    save(wb, path, over=True)
    print(f'{len(done)} recorded, backup {os.path.basename(backup)}')


def rows(wb):
    for ws in ts_sheets(wb):
        for r, tc in cases(ws):
            yield ws, r, tc, {c: ws[f'{c}{r}'].value for c in DEFINITION + RESULT}


def bare(ws, r, v):
    """No evidence on this row: no file name, no link, no video and no picture in the evidence column."""
    return not (v['J'] or v['K'] or v['N'] or any(p.anchor._from.row == r - 1 and p.anchor._from.col == 9 for p in ws._images))


def check(path):
    wb = load_workbook(path)
    bad, seen, n, waiting = [], {}, 0, []
    sm, ix = wb['00_Summary'], wb['00_Index']
    master = told(wb, 'Workbook mode').lower() == 'master'
    near = {os.path.basename(f) for f in glob.glob(os.path.join(glob.escape(os.path.dirname(os.path.abspath(path))), '**', '*.*'), recursive=True)}
    formulas = ' '.join(str(c.value) for row in sm.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith('='))
    listed = ' '.join(str(ix.cell(r, 3).value) for r in range(5, ix.max_row + 1))
    for ws in ts_sheets(wb):
        rs = [r for r, _ in cases(ws)]
        spans = [int(x) for x in re.findall(re.escape(f"'{ws.title}'!") + r'\$D\$2:\$D\$(\d+)', formulas)]
        if not spans:
            bad.append(f'{ws.title}: Summary does not count this sheet')
        elif rs and max(rs) > min(spans):
            bad.append(f'{ws.title}: cases go down to row {max(rs)}, Summary counts to row {min(spans)}')
        missing = [r for r in rs if f"'{ws.title}'!D{r}=" not in listed]
        if missing:
            bad.append(f'{ws.title}: {len(missing)} case(s) not in Index (rows {missing[0]}-{missing[-1]})')
        gaps = [r for r in range(2, max(rs + [2])) if r not in rs and any(ws.cell(r, c).value for c in (5, 6, 8, 13))]
        bad += [f'{ws.title} row {r}: has content but no TC_NO, so nothing counts it' for r in gaps]
        if td_sheet(wb, ws) is None:
            bad.append(f'{ws.title}: no TD sheet')
    tds = {str(ws.cell(r, 1).value).strip() for ws in wb if re.match(r'^TD\d', ws.title) for r in range(2, ws.max_row + 1) if ws.cell(r, 1).value}
    for ws, r, tc, v in rows(wb):
        n += 1
        at = f'{ws.title} {tc}'
        if tc in seen:
            bad.append(f'{at}: same TC_NO as {seen[tc]}')
        seen[tc] = at
        for c, name in (('E', 'test case'), ('F', 'steps'), ('H', 'expected result'), ('T', 'source')):
            if not v[c]:
                bad.append(f'{at}: no {name}')
        for c, name in (('C', 'type'), ('P', 'test type'), ('V', 'definition status')):
            if v[c] and str(v[c]).strip() not in LISTS[c].split(','):
                bad.append(f"{at}: {name} '{v[c]}' is not on the list")
        if not v['C']:
            bad.append(f'{at}: no Positive/Negative, so the totals by type fall short')
        if v['V'] != 'Ready':
            waiting.append(tc)
        elif any('[TBC]' in str(v[c] or '') for c in 'EFGHU'):
            bad.append(f'{at}: Ready, but still has a [TBC]')
        if master and any(v[c] for c in RESULT if c != 'S'):
            bad.append(f'{at}: has results, but this is the Master: results belong in a run copy')
        if v['M'] and v['M'] not in STATUS:
            bad.append(f"{at}: status '{v['M']}' is not on the list")
        if v['M'] in ('Pass', 'Fail'):
            for c, name in (('L', 'actual result'), ('O', 'tester'), ('Q', 'date')):
                if not v[c]:
                    bad.append(f"{at}: {v['M']} without {name}")
            if bare(ws, r, v):
                bad.append(f"{at}: {v['M']} without evidence")
        gone = [x for x in re.split(r'\n| · ', str(v['J'] or '')) if re.search(r'\.(png|jpe?g|gif|webp)$', x, re.I) and os.path.basename(x) not in near]
        if gone:
            bad.append(f"{at}: evidence file not in this folder: {', '.join(gone)}")
        if v['M'] in ('Pending', 'Blocked') and not v['L']:
            bad.append(f"{at}: {v['M']} without saying in Actual Result what it waits for")
        if tc not in tds:
            bad.append(f'{at}: no line in TD')
    bad += [f'{ws.title}: empty. Fill it in or take the sheet out' for ws in ref_sheets(wb) if n and not any(c.value for row in ws.iter_rows(min_row=2) for c in row)]
    print(f'{n} cases in {len(ts_sheets(wb))} sheets, {len(bad)} problem(s)' + (f"; {len(waiting)} not Ready yet: {', '.join(waiting)}" if waiting else ''))
    for b in bad[:60]:
        print('  ', b)
    if len(bad) > 60:
        print(f'   … and {len(bad) - 60} more')
    if any('Summary' in b or 'Index' in b for b in bad):
        print('  → workbook.py sync puts Summary and Index right')
    return bad


def report(path):
    wb = load_workbook(path)
    all_ = list(rows(wb))
    k = {s: sum(1 for *_, v in all_ if v['M'] == s) for s in STATUS}
    left = len(all_) - sum(k.values())
    print(' · '.join(f'{s} {k[s]}' for s in STATUS) + f' · Not Run {left}   (total {len(all_)})')
    judged = k['Pass'] + k['Fail']
    print('Progress %.0f%%' % (100 * (judged + k['Blocked'] + k['Cancel']) / len(all_) if all_ else 0), '· pass rate', f"{100 * k['Pass'] / judged:.0f}% of the {judged} judged" if judged else 'n/a')
    without = {s: [tc for ws, r, tc, v in all_ if v['M'] == s and bare(ws, r, v)] for s in ('Pass', 'Fail')}
    if judged:
        print('With evidence: ' + ' · '.join(f'{s} {k[s] - len(x)} of {k[s]}' for s, x in without.items() if k[s]))
        for s, x in without.items():
            if x:
                print(f"  {len(x)} {s} without evidence: {', '.join(x[:30])}" + (f' and {len(x) - 30} more' if len(x) > 30 else ''))
    waiting = [tc for *_, tc, v in all_ if v['V'] != 'Ready' and not v['M']]
    if waiting:
        print(f"  {len(waiting)} of the cases not run wait for an answer or are still a draft: {', '.join(waiting)}")
    for s in ('Fail', 'Blocked', 'Pending'):
        for ws, r, tc, v in all_:
            if v['M'] == s:
                print(f"  {s:8} {tc}  {str(v['E'] or '').splitlines()[0] if v['E'] else ''}: {str(v['L'] or v['S'] or 'no reason given').splitlines()[0]}" + (f"  [{v['R']}]" if v['R'] else ''))


def main(a):
    def opt(name):
        if name in a:
            i = a.index(name)
            v = a[i + 1]
            del a[i:i + 2]
            return v
    again = '--again' in a and not a.remove('--again')
    ready = '--ready-only' in a and not a.remove('--ready-only')
    env, url, build, rid = opt('--env'), opt('--url'), opt('--build'), opt('--id')
    cmd, n = a[0] if a else '', len(a) - 1
    need = {'fill': (3, 'TEMPLATE.xlsx CASES.json OUT.xlsx'), 'run': (2, 'DEFINITION.xlsx OUT.xlsx --env UAT'), 'record': (2, 'RUN.xlsx RESULTS.json'),
            'check': (1, 'FILE.xlsx'), 'report': (1, 'FILE.xlsx'), 'sync': (1, 'FILE.xlsx [OUT.xlsx]')}
    if cmd not in need:
        sys.exit(__doc__)
    if n < need[cmd][0] or cmd == 'run' and not env:
        sys.exit(f'usage: workbook.py {cmd} {need[cmd][1]}')
    if cmd == 'fill':
        fill(a[1], json.load(open(a[2], encoding='utf-8')), a[3], os.path.dirname(os.path.abspath(a[2])))
    elif cmd == 'run':
        run(a[1], a[2], env, url, build, rid, ready)
    elif cmd == 'record':
        record(a[1], json.load(open(a[2], encoding='utf-8')), again, os.path.dirname(os.path.abspath(a[2])))
    elif cmd == 'sync':
        free_to_write(a[1])
        wb = load_workbook(a[1])
        sync(wb)
        save(wb, a[2] if n > 1 else a[1], over=n == 1)
    elif cmd == 'check':
        sys.exit(1 if check(a[1]) else 0)
    else:
        report(a[1])


if __name__ == '__main__':
    main(sys.argv[1:])
