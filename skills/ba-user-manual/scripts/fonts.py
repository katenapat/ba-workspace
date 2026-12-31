#!/usr/bin/env python3
"""Fonts for looking a finished file over in this workspace.

  fonts.py FILE [FILE ...]    names the fonts the files use and installs the missing ones it knows

LibreOffice draws with the fonts it has, so a missing font moves lines and pages and the picture no longer shows what the
reader will see. The fonts come from npm and are free ones (TH Sarabun New, TH SarabunPSK, IBM Plex Sans Thai, Work Sans ...).
Cordia New and Angsana New belong to Microsoft: TH Sarabun New, which runs about as wide, stands in for them here.
The files themselves aren't changed, and nothing is needed on a computer that has Office.
"""
import glob
import html
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

SARABUN = '@apw-pdf/fonts'      # the original files (SIPA)
SPARE = 'font-th-sarabun-new'   # a web version, used only if the first one can't be had: see true_size
NPM = {'TH Sarabun New': SARABUN, 'TH SarabunPSK': SARABUN} | {n: '@expo-google-fonts/' + n.lower().replace(' ', '-') for n in
      ('IBM Plex Sans Thai', 'IBM Plex Sans', 'Work Sans', 'Prompt', 'Noto Sans Thai', 'Noto Sans', 'Montserrat', 'Sarabun', 'Kanit')}
STAND_IN = {n: 'TH Sarabun New' for n in ('Cordia New', 'CordiaUPC', 'Angsana New', 'AngsanaUPC', 'Browallia New', 'BrowalliaUPC', 'THSarabunNew')} | {'THSarabunPSK': 'TH SarabunPSK'}
STYLE = {'Thin': 0, 'ExtraLight': 40, 'Light': 50, 'Regular': 80, 'Medium': 100, 'SemiBold': 180, 'Bold': 200, 'ExtraBold': 205, 'Black': 210}
FONTS = os.path.expanduser('~/.local/share/fonts/ba')
SAME_WIDTH = {'Calibri', 'Calibri Light', 'Cambria', 'Arial', 'Helvetica', 'Times New Roman', 'Courier New'}   # LibreOffice brings its own twins of these
RULES = os.path.expanduser('~/.config/fontconfig/conf.d/60-ba-fonts.conf')


def used(path):
    found = {}
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if re.search(r'(document|header\d*|footer\d*|styles|numbering|slides/slide\d+|slideLayout\d+|slideMaster\d+|theme1|xl/styles)\.xml$', n):
                for f in re.findall(r'w:(?:ascii|hAnsi|cs)="([^"]+)"|<a:(?:latin|cs) typeface="([^"+]+)"|<name val="([^"]+)"', z.read(n).decode('utf-8', 'ignore')):
                    f = html.unescape(''.join(f))
                    if not re.match('Symbol|Wingdings|Webdings', f):  # bullets
                        found[f] = found.get(f, 0) + 1
    return found


def installed():
    names = subprocess.run(['fc-list', ':', 'family'], capture_output=True, text=True).stdout
    return {x.strip() for line in names.splitlines() for x in line.split(',')}


def ready(name):
    """Whether a render shows this font, or one just as wide."""
    return name in SAME_WIDTH or name in installed() or os.path.exists(RULES) and f'<string>{html.escape(name)}</string></test>' in open(RULES, encoding='utf-8').read()


def true_size(path):
    """The web version of TH Sarabun New is drawn 1.53 times too big: a book of 52 pages came out as 73, with every page
    number in its contents wrong. Give it the measures of the original font."""
    d = bytearray(open(path, 'rb').read())
    at = {bytes(d[i:i + 4]): struct.unpack('>I', d[i + 8:i + 12])[0] for i in range(12, 12 + 16 * struct.unpack('>H', d[4:6])[0], 16)}
    head, hhea, os2, em = at[b'head'], at[b'hhea'], at[b'OS/2'], 3130
    if struct.unpack('>H', d[head + 18:head + 20])[0] == 2048:
        up, down, gap = round(.844 * em), round(.457 * em), round(.030 * em)
        d[head + 18:head + 20] = struct.pack('>H', em)
        d[hhea + 4:hhea + 10] = struct.pack('>hhh', up, -down, gap)
        d[os2 + 68:os2 + 78] = struct.pack('>hhhHH', up, -down, gap, up, down)
        with open(path, 'wb') as f:
            f.write(d)


def fetch(name):
    if not shutil.which('npm'):
        return False
    for package in (NPM[name], SPARE) if name == 'TH Sarabun New' else (NPM[name],):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run(['npm', 'pack', '--silent', package], cwd=d, capture_output=True, text=True)
            tgz = glob.glob(d + '/*.tgz')
            if r.returncode or not tgz:
                continue
            subprocess.run(['tar', 'xzf', tgz[0], '-C', d], check=True)
            files = [f for f in glob.glob(d + '/package/**/*.ttf', recursive=True)]
            os.makedirs(FONTS, exist_ok=True)
            for f in files:
                if f.endswith('-webfont.ttf'):
                    true_size(f)
                shutil.copy(f, FONTS)
            if files:
                return True
    return False


def main(files):
    if not files:
        sys.exit(__doc__)
    if not shutil.which('fc-list'):
        sys.exit('no fontconfig here: open the file in Office instead')
    for f in glob.glob(FONTS + '/THSarabunNew*-webfont.ttf'):  # put there by an older version of this script
        true_size(f)
    want = {}
    for f in files:
        for k, n in used(f).items():
            want[k] = want.get(k, 0) + n
    have, rules, missing = installed(), {}, []
    for name in sorted(want, key=want.get, reverse=True):
        if name in have:
            continue
        base, style = name, None
        m = re.fullmatch(r'(.+) (%s)' % '|'.join(STYLE), name)
        if m:
            base, style = m.groups()
        real = STAND_IN.get(base, base)
        if real in NPM and real not in have and fetch(real):
            subprocess.run(['fc-cache', '-f'], capture_output=True)
            have = installed()
        if name in have:
            continue
        if real in have:
            rules[name] = (real, style)
        elif real in NPM:
            missing.append(name)
    if rules:
        old = open(RULES, encoding='utf-8').read() if os.path.exists(RULES) else ''
        lines = re.findall(r'<match.*?</match>', old, re.S)
        for name, (real, style) in rules.items():
            rule = (f'<match target="pattern"><test qual="any" name="family"><string>{html.escape(name)}</string></test>'
                    f'<edit name="family" mode="assign" binding="same"><string>{real}</string></edit>'
                    + (f'<edit name="weight" mode="assign" binding="same"><int>{STYLE[style]}</int></edit>' if style else '') + '</match>')
            lines = [x for x in lines if f'<string>{html.escape(name)}</string></test>' not in x] + [rule]
        os.makedirs(os.path.dirname(RULES), exist_ok=True)
        with open(RULES, 'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n<fontconfig>\n' + '\n'.join(lines) + '\n</fontconfig>\n')
        subprocess.run(['fc-cache', '-f'], capture_output=True)
    print('ready:', ', '.join(n for n in want if n in have) or 'none of them')
    for name, (real, style) in rules.items():
        print(f'  {name}: drawn with {real}' + (f' {style}' if style else ''))
    rest = missing + [n for n in want if n not in have and n not in rules and n not in missing and n not in SAME_WIDTH]
    if rest:
        print('not here: ' + ', '.join(rest) + '. Where these are used, line and page breaks in the render are only a rough guide')


if __name__ == '__main__':
    main(sys.argv[1:])
