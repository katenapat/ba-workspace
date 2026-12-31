#!/usr/bin/env python3
"""Turn browser tiles into finished 2x pictures, and check a picture set against its manifest.

  shots.py scale  [FILE]                       numbers for cap.setup, from a zoom taken over cap.ruler()
  shots.py stitch NAME 'PLAN' [--out images]   PLAN = the JSON that cap.plan() returned
  shots.py single NAME [FILE] [--out images]   one finished screenshot, saved under its planned name
  shots.py crop   IMAGE x0,y0,x1,y1 OUT [--pad 16]
  shots.py mark   IMAGE OUT '[[1, x, y], ...]' red numbered circles on a COPY, for a BRD figure
  shots.py mask   IMAGE OUT '[[x0, y0, x1, y1, "word"], ...]'  covers names, emails and photos in a picture somebody handed over
  shots.py join   A B [C] OUT [--gap 40]       screens side by side, for one figure with a left and a right picture
  shots.py sheet  FOLDER [OUT]                 contact sheet, to look over many pictures at once
  shots.py check  manifest.xlsx                rows, files, sizes, callouts, captions and sources agree

Tiles are found among the newest pictures the browser tools saved. Give them yourself with --files a.png b.png ...
Needs Pillow, numpy and (for check) openpyxl.
"""
import glob
import json
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
PLACES = ['/tmp/claude-tool-results/**/*blob*', '~/.claude/projects/*/*/tool-results/*blob*']


def option(args, name, default=None):
    if name in args:
        i = args.index(name)
        value = args[i + 1]
        del args[i:i + 2]
        return value
    return default


def pictures(args, newest=400):
    """Tile files, newest first. Only the last hour's: a tile left from an earlier job must never fill a gap in this picture."""
    if '--files' in args:
        i = args.index('--files')
        files = args[i + 1:]
        del args[i:]
        return files
    found = [f for p in PLACES for f in glob.glob(os.path.expanduser(p), recursive=True)
             if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp'))]
    found = sorted(found, key=os.path.getmtime, reverse=True)[:newest]
    return [f for f in found if os.path.getmtime(found[0]) - os.path.getmtime(f) < 3600]


# ---------------------------------------------------------------- scale
def centres(line, limit):
    idx = np.where(line > limit)[0]
    bands = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1) if len(idx) else []
    return [float(((b + 0.5) * line[b]).sum() / line[b].sum()) for b in bands]


def scale(args):
    files = pictures(args)
    path = args[0] if args else (files[0] if files else sys.exit('no picture found: zoom on the ruler first'))
    a = np.asarray(Image.open(path).convert('RGB')).astype(float)
    h, w = a.shape[:2]
    pink = np.clip((a[:, :, 0] + a[:, :, 2]) / 2 - a[:, :, 1], 0, None)      # y marks
    blue = np.clip((a[:, :, 1] + a[:, :, 2]) / 2 - a[:, :, 0], 0, None)      # x marks
    corner = np.minimum(a[:, :, 0], a[:, :, 1]) - a[:, :, 2]                  # the yellow square in the window's corner
    ys = centres(pink[:, 3:12].mean(axis=1), 40)
    band = np.argsort(blue.sum(axis=1))[-8:]
    xs = centres(blue[band].mean(axis=0), 40)
    if len(ys) < 3 or len(xs) < 3:
        sys.exit(f'{os.path.basename(path)}: the ruler is not in this picture (found {len(ys)} and {len(xs)} marks)')
    if (corner[h // 2:, w // 2:] > 120).sum() < 40:
        sys.exit(f'{os.path.basename(path)}: this zoom missed the bottom right corner of the window. Take a screenshot, read the '
                 'coordinate frame it names (for example 1211x908) and zoom on exactly [0, 0, 1211, 908]')
    ky, y0 = np.polyfit([100 * i + 1 for i in range(len(ys))], ys, 1)
    kx, x0 = np.polyfit([100 * (i + 1) + 1 for i in range(len(xs))], xs, 1)
    if abs(x0) > 2 or abs(y0) > 2:
        sys.exit(f'the picture does not start at the page corner (off by {x0:.1f}, {y0:.1f} px): zoom from [0, 0]')
    print(json.dumps({'kx': round(kx, 5), 'ky': round(ky, 5), 'fw': w, 'fh': h}))
    print(f'magnification {2 / kx:.3f}; a tile covers about {w // 2} x {(h - 10) // 2} CSS px', file=sys.stderr)


# ---------------------------------------------------------------- stitch
def read_code(im):
    """(picture id, row, column) from the code strip under a tile, or None."""
    w, h = im.size
    if w < 200 or h < 9:
        return None
    line = np.asarray(im.convert('L').crop((0, h - 6, 200, h - 2))).astype(float).mean(axis=0)
    cells = ''.join('1' if line[i * 8 + 2:i * 8 + 6].mean() < 110 else '0' for i in range(25))
    bits, parity = cells[:22], cells[22]
    if cells[:4] != '1010' or cells[23:] != '01' or str(bits.count('1') % 2) != parity:
        return None
    return int(cells[4:12], 2), int(cells[12:18], 2), int(cells[18:22], 2)


def stitch(args):
    out = option(args, '--out', 'images')
    files = pictures(args)
    name, plan = args[0], json.loads(args[1])
    R, cols, rows = plan['R'], plan['cols'], plan['rows']
    need = {(r, c) for r in range(len(rows)) for c in range(len(cols))}
    got = {}
    for f in files:
        if len(got) == len(need):
            break
        try:
            im = Image.open(f)
            code = read_code(im)
        except OSError:
            continue
        if code and code[0] == plan['id'] and code[1:] in need and code[1:] not in got:
            w, h = cols[code[2]][1], rows[code[1]][1]
            if im.size[1] != 2 * h + 10 or im.size[0] < 2 * w:
                sys.exit(f'tile {code[1:]} is {im.size}, expected {max(2 * w, 200)} x {2 * h + 10}: zoom on the region cap.tile returned, at scale 1')
            got[code[1:]] = (f, im.format)
    missing = sorted(need - set(got))
    if missing:
        sys.exit(f'{name}: {len(missing)} of {len(need)} tiles not found: ' + ', '.join(f'cap.tile({r}, {c})' for r, c in missing) + '. Shoot these again, then stitch again.')
    W, H = 2 * (R[2] - R[0]), 2 * (R[3] - R[1])
    sheet = Image.new('RGB', (W, H), 'white')
    for (r, c), (f, _) in got.items():
        x, w = cols[c]
        y, h = rows[r]
        sheet.paste(Image.open(f).convert('RGB').crop((0, 0, 2 * w, 2 * h)), (2 * (x - R[0]), 2 * (y - R[1])))
    path = finished(name, out)
    sheet.save(path)
    lossy = sum(1 for _, fmt in got.values() if fmt == 'JPEG')
    print(f'saved {path} {W}x{H} from {len(need)} tiles' + (f' ({lossy} came back as JPEG: fewer zooms per batch keeps PNG)' if lossy else ''))


def finished(name, out):
    os.makedirs(out, exist_ok=True)
    return os.path.join(out, name if name.lower().endswith('.png') else name + '.png')


def single(args):
    out = option(args, '--out', 'images')
    files = pictures(args)
    src = args[1] if len(args) > 1 else files[0]
    im = Image.open(src).convert('RGB')
    im.save(finished(args[0], out))
    print(f'saved {finished(args[0], out)} {im.width}x{im.height}')


# ---------------------------------------------------------------- using the pictures
def crop(args):
    pad = int(option(args, '--pad', '16'))
    im = Image.open(args[0]).convert('RGB')
    x0, y0, x1, y1 = (int(float(v)) for v in args[1].split(','))
    im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad))).save(args[2])
    print('saved', args[2])


def font(size, word=''):
    thai = (os.path.expanduser('~/.local/share/fonts/ba/THSarabunNew-Regular.ttf'), '/System/Library/Fonts/Supplemental/Tahoma.ttf',
            'C:/Windows/Fonts/tahoma.ttf', '/usr/share/fonts/truetype/noto/NotoSansThai-Regular.ttf', '/usr/share/fonts/truetype/tlwg/Garuda.ttf')
    for p in (*(thai if re.search('[\u0e01-\u0e5b]', word) else ()), '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/Library/Fonts/Arial Bold.ttf',
              '/System/Library/Fonts/Supplemental/Arial Bold.ttf', 'arialbd.ttf'):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def mark(args):
    if os.path.abspath(args[0]) == os.path.abspath(args[1]):
        sys.exit('give the marked copy another name: raw pictures stay clean')
    im = Image.open(args[0]).convert('RGB')
    d = ImageDraw.Draw(im)
    for label, x, y in json.loads(args[2]):
        r = 22 if len(str(label)) == 1 else 25
        d.ellipse([x - r - 3, y - r - 3, x + r + 3, y + r + 3], fill='white')
        d.ellipse([x - r, y - r, x + r, y + r], fill=(211, 47, 47))
        d.text((x, y + 1), str(label), font=font(25 if len(str(label)) == 1 else 21), fill='white', anchor='mm')
    im.save(args[1])
    print('saved', args[1])


def mask(args):
    """Each box takes the colour around it, so nothing stays readable under it; the word on top is optional."""
    if os.path.abspath(args[0]) == os.path.abspath(args[1]):
        sys.exit('give the masked copy another name, so the original can be checked against it')
    im = Image.open(args[0]).convert('RGB')
    d = ImageDraw.Draw(im)
    for x0, y0, x1, y1, *word in json.loads(args[2]):
        ring = np.asarray(im.crop((max(0, x0 - 4), max(0, y0 - 4), min(im.width, x1 + 4), min(im.height, y1 + 4))))
        edge = np.concatenate([ring[0], ring[-1], ring[:, 0], ring[:, -1]])
        back = tuple(int(v) for v in np.median(edge, axis=0))
        d.rectangle([x0, y0, x1, y1], fill=back)
        if word and word[0]:
            size = max(12, int((y1 - y0) * 0.62))
            while size > 9 and d.textlength(word[0], font=font(size, word[0])) > x1 - x0:
                size -= 1
            d.text((x0 + 2, (y0 + y1) / 2), word[0], font=font(size, word[0]), fill='#8A8F98' if sum(back) > 330 else '#D9DCE1', anchor='lm')
    im.save(args[1])
    print('saved', args[1])


def join(args):
    gap = int(option(args, '--gap', '40'))
    ims = [Image.open(f).convert('RGB') for f in args[:-1]]
    h = min(i.height for i in ims)
    ims = [i if i.height == h else i.resize((round(i.width * h / i.height), h), Image.LANCZOS) for i in ims]
    page, x = Image.new('RGB', (sum(i.width for i in ims) + gap * (len(ims) - 1), h), 'white'), 0
    for i in ims:
        page.paste(i, (x, 0))
        ImageDraw.Draw(page).rectangle([x, 0, x + i.width - 1, h - 1], outline='#BFBFBF', width=2)
        x += i.width + gap
    page.save(args[-1])
    print('saved', args[-1], page.size)


def sheet(args):
    files = sorted(os.path.join(args[0], f) for f in os.listdir(args[0]) if f.lower().endswith(('.png', '.jpg')))  # no glob: a folder may be called "[ABC] ..."
    if not files:
        sys.exit('no pictures in ' + args[0])
    tw, cols = 360, 4
    thumbs = []
    for f in files:
        im = Image.open(f).convert('RGB')
        im.thumbnail((tw, 520))
        thumbs.append((os.path.basename(f), im))
    rows = [thumbs[i:i + cols] for i in range(0, len(thumbs), cols)]
    H = sum(max(t.height for _, t in r) + 34 for r in rows)
    page = Image.new('RGB', (cols * (tw + 12) + 12, H + 12), '#e9e9e9')
    d, y = ImageDraw.Draw(page), 12
    for r in rows:
        for i, (n, t) in enumerate(r):
            page.paste(t, (12 + i * (tw + 12), y))
            d.text((12 + i * (tw + 12), y + t.height + 4), n[:48], fill='black', font=font(13))
        y += max(t.height for _, t in r) + 34
    out = args[1] if len(args) > 1 else 'contact-sheet.png'
    page.save(out)
    print('saved', out, page.size, len(files), 'pictures')


def check(args):
    from openpyxl import load_workbook
    path = args[0]
    here = os.path.dirname(os.path.abspath(path))
    ws = load_workbook(path, data_only=True)
    ws = ws['shots'] if 'shots' in ws.sheetnames else ws.worksheets[0]
    head = {str(c.value).strip().lower(): i for i, c in enumerate(ws[1]) if c.value}
    if 'image' not in head:
        sys.exit("no 'image' column in the first row")
    val = lambda row, k: str(row[head[k]]).strip() if k in head and row[head[k]] is not None else ''
    bad, waiting, used, letters, designs = [], [], {}, {}, []
    n = have = 0
    for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        if not any(row):
            continue
        n += 1
        name = val(row, 'image')
        if not name:
            (waiting if val(row, 'note') else bad).append(f"row {i}: {val(row, 'page')} " + (f"open: {val(row, 'note')}" if val(row, 'note') else 'has no picture and no note saying why'))
            continue
        file = os.path.join(here, name) if os.path.dirname(name) else os.path.join(here, 'images', name)
        design = val(row, 'source').lower() not in ('', 'real')  # figma, mockup: fine in a BRD, never in a manual or as test evidence
        if design and (val(row, 'slot') or re.search(r'manual|test', os.path.basename(here), re.I)):
            bad.append(f"row {i}: source is '{val(row, 'source')}'; a manual and test evidence show the real system only")
        elif design:
            designs.append(str(i))
        if re.search(r'prod', val(row, 'env'), re.I):
            bad.append(f'row {i}: env says production')
        if not os.path.exists(file):
            (waiting if val(row, 'note') else bad).append(f'row {i}: {name} ' + (f"open: {val(row, 'note')}" if val(row, 'note') else 'has no file and no note saying why'))
            continue
        if name in used and not val(row, 'slot').startswith('piece '):      # the same small card may stand on several slides
            bad.append(f'row {i}: {name} is already used by row {used[name]}')
        used[name] = i
        have += 1
        w, h = Image.open(file).size
        boxes = re.findall(r'\b([A-Z]+)\s*=', val(row, 'callouts'))
        slot = val(row, 'slot')  # a picture of a manual template: letters and captions follow the template
        for x in [] if slot else boxes:  # letters run on through a section, over all its pictures
            if x in letters.setdefault(val(row, 'page'), {}):
                bad.append(f"row {i}: letter {x} is used twice in {val(row, 'page')} (first in row {letters[val(row, 'page')][x]})")
            letters[val(row, 'page')].setdefault(x, i)
        for x in re.findall(r'click\s*=\s*([A-Za-z]+)', val(row, 'callouts')):
            if x not in boxes:
                bad.append(f'row {i}: click={x}, but there is no box {x}')
        for k in ('caption_en', 'caption_th'):
            parts = [p for p in val(row, k).split('|') if p.strip()]
            if parts and boxes and len(parts) != len(boxes) and not slot:
                bad.append(f'row {i}: {len(boxes)} callout(s) and {len(parts)} part(s) in {k}: one part per letter, separated by |')
        for part in re.findall(r'\b([A-Z]+|box)=([\d.,\s-]+)', val(row, 'callouts')):
            try:
                v = [float(v) for v in part[1].strip(' ,;').split(',')]
                x0, y0, x1, y1 = v if len(v) == 4 else (*v, v[0] + 1, v[1] + 1)
                sx, sy = (.03 * w, .03 * h) if slot and len(v) == 2 else (0, 0)  # in a template a dot may stand on a small piece just below the picture
                if not (-sx <= x0 < x1 <= w + sx and -sy <= y0 < y1 <= h + sy):
                    bad.append(f'row {i}: callout {part[0]} lies outside the {w}x{h} picture')
            except (ValueError, TypeError):
                bad.append(f'row {i}: callout {part[0]} is not x0,y0,x1,y1 (an element) or x,y (a point)')
        if not val(row, 'env') and not design:
            bad.append(f'row {i}: env is empty')
    folder = os.path.join(here, 'images')
    if os.path.isdir(folder):
        names = {os.path.basename(k) for k in used} | {os.path.basename(val(r, 'image')) for r in ws.iter_rows(min_row=2, values_only=True) if any(r)}
        bad += [f'images/{f} has no row' for f in sorted(os.listdir(folder)) if f.lower().endswith(('.png', '.jpg')) and f not in names]
    print(f'{n} rows: {have} with a picture, {len(waiting)} open')
    for line in waiting:
        print('  open   ', line)
    if designs:
        print('  note    from a design or a mock-up, not the running system: row', ', '.join(designs))
    for line in bad:
        print('  problem', line)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    jobs = {'scale': scale, 'stitch': stitch, 'single': single, 'crop': crop, 'mark': mark, 'mask': mask, 'join': join, 'sheet': sheet, 'check': check}
    if len(sys.argv) < 2 or sys.argv[1] not in jobs:
        sys.exit(__doc__)
    jobs[sys.argv[1]](sys.argv[2:])
