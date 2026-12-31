"""A browser window the BA signs in to, for long capture runs and regression runs.

Nothing about the sign-in is kept: every run opens a fresh window, waits while the BA signs in, and throws the
session away at the end. Don't add storage_state, launch_persistent_context, a user data folder or a typed password.

    from ba_browser import session

    with session('https://portal-uat.example.com', signed_in='text=New Request') as s:
        s.mask = {'real name': 'Requester'}          # emails are masked by themselves
        s.show = {'ID Card': '1234567890121', '.ant-modal-content img': 'blank'}      # input boxes by label, images by selector
        s.goto('/requests/new')
        s.shot('03-1-1-create-full', full=True)      # images/03-1-1-create-full.png, 2x
        s.page.get_by_role('button', name='Submit').click()
        s.shot('03-2-1-send-modal', clip='.ant-modal-content')
        print(s.box('button:has-text("Confirm")'))   # callout box in pixels of the last picture
        print(s.says('Click **"Confirm"** to send'))  # names in a caption that this screen doesn't show

`signed_in` is something that shows only after signing in. Run it from the BA's own Terminal or Claude Code on
their computer: the window has to be on their screen. Needs: pip install playwright (it uses the Chrome installed).

Once the BA is in, only DEV and UAT sites stay open: a page that goes anywhere else is closed at once, before the next step.
A picture isn't saved while a box still shows a real name, email, phone or ID number; the run goes on and lists it at the end.
"""
import contextlib
import os
import re
import sys
from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright

TEST_SITE = re.compile(r'(^|[.\-_])(dev|uat|sit|qa|test|demo|staging|stg|sandbox|localhost|local)\d*([.\-_]|$)|^127\.0\.0\.1$', re.I)
SIGN_IN = re.compile(r'^login\.(microsoftonline\.com|windows\.net|live\.com)$', re.I)   # a long run is sent there to renew the sign-in, and comes back
BLANK = ('data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4 3" preserveAspectRatio="none"%3E'
         '%3Cpath d="M0 0h4v3H0z" fill="%23DDE3E8"/%3E%3C/svg%3E')
MASK = """([map, show, blank]) => {
  const mail = /[\\w.+-]+@(?!example\\.)[\\w-]+\\.[\\w.-]+/g;
  const swap = v => { for (const [a, b] of Object.entries(map)) v = v.split(a).join(b); return v.replace(mail, 'user@example.com'); };
  const w = document.createTreeWalker(document.body, 4); let n, c = 0;
  while ((n = w.nextNode())) { const v = swap(n.nodeValue); if (v !== n.nodeValue) { n.nodeValue = v; c++; } }
  // what boxes and personal pictures show: the form keeps its own values, and SHOWN puts them back after the picture
  const kinds = 'textarea,input:not([type=radio]):not([type=checkbox]):not([type=password])', done = window.__shown = new Map();
  for (const [k, v] of Object.entries(show)) {
    const item = /^[.#[]/.test(k) ? [...document.querySelectorAll(k)].filter(e => e.offsetParent).pop()
      : [...document.querySelectorAll('.ant-form-item')].filter(e => e.offsetParent).find(i => ((i.querySelector('label') || {}).innerText || '').trim() === k);
    const all = !item ? [] : item.matches('img,' + kinds) ? [item] : [...item.querySelectorAll(kinds)].filter(e => e.offsetParent), e = all.find(x => x.value) || all[0];
    if (!e) continue;
    if (e.tagName === 'IMG') { const r = e.getBoundingClientRect(); done.set(e, e.getAttribute('src')); e.style.cssText += `;width:${r.width}px;height:${r.height}px;object-fit:${v === 'blank' ? 'fill' : 'contain'}`; e.setAttribute('src', v === 'blank' ? blank : v); }
    else { done.set(e, e.value); e.value = v; }
  }
  const real = v => v.match(mail) || v.match(/\\b\\d[ -]?\\d{4}[ -]?\\d{5}[ -]?\\d{2}[ -]?\\d\\b|\\b0\\d{1,2}[ -]?\\d{3}[ -]?\\d{4}\\b/) || Object.keys(map).some(a => a && v.includes(a));
  const left = [...document.querySelectorAll('input:not([type=password]),textarea')].filter(e => e.offsetParent && !done.has(e) && real(e.value || '')).length;
  return { masked: c, inBoxes: left };
}"""
SHOWN = """() => { (window.__shown || new Map()).forEach((v, e) => { if (e.tagName === 'IMG') { e.setAttribute('src', v); e.style.width = e.style.height = e.style.objectFit = ''; } else e.value = v; }); window.__shown = null; }"""

NAMES = """() => [document.body.innerText, ...[...document.querySelectorAll('[title],[aria-label],[placeholder],input[type=button],input[type=submit]')]
  .filter(e => e.getBoundingClientRect().width > 0)
  .flatMap(e => [e.title, e.getAttribute('aria-label'), e.placeholder, /button|submit/.test(e.type) ? e.value : ''])].filter(Boolean).join(' ')"""


class Session:
    def __init__(self, page, base, out, sites=()):
        self.page, self.base, self.out, self.mask, self.show, self.origin = page, base, out, {}, {}, (0, 0)
        self.sites, self.strayed, self.unsaved = set(sites), None, []

    def test_site(self, url):
        u = urlparse(url)                            # not http: a blank page, a file the page made itself, or the browser's own error page
        host = u.hostname or ''
        return u.scheme not in ('http', 'https') or host in self.sites or bool(TEST_SITE.search(host) or SIGN_IN.search(host))

    def watch(self, page):
        """From here on this page may only show test sites."""
        def moved(frame):
            if frame == page.main_frame and not self.test_site(frame.url):
                self.strayed = urlparse(frame.url).hostname
                print('CLOSED a page: ' + OFF_LIMITS.format(self.strayed), flush=True)
                page.close()
        page.on('framenavigated', moved)
        moved(page.main_frame)

    def goto(self, path='/', wait=1500):
        url = urljoin(self.base, path)
        if not self.test_site(url):
            sys.exit(OFF_LIMITS.format(urlparse(url).hostname))
        self.page.goto(url, wait_until='domcontentloaded')
        with contextlib.suppress(Exception):
            self.page.wait_for_load_state('networkidle', timeout=15000)
        self.page.wait_for_timeout(wait)

    def shot(self, name, full=False, clip=None, pad=12):
        """Mask, then save images/<name>.png at 2x. clip = a selector: only that part of the screen. None: not saved, see above."""
        mine = [f for f in self.page.frames if f == self.page.main_frame or f.url.startswith(self.base)]
        left = sum(f.evaluate(MASK, [self.mask, self.show, BLANK])['inBoxes'] for f in mine)
        if left:
            for f in mine:
                f.evaluate(SHOWN)
            self.unsaved = [n for n in self.unsaved if n != name] + [name]
            print(f'NOT SAVED {name}: {left} input box(es) still show a real name, email, phone or ID number. Say in s.show what they should show, then take it again.')
            return None
        os.makedirs(self.out, exist_ok=True)
        path, area = os.path.join(self.out, name + '.png'), {}
        self.origin = (0, 0)
        if clip:
            b = self.page.locator(clip).last.bounding_box()
            x, y = max(0, b['x'] - pad), max(0, b['y'] - pad)
            area['clip'] = {'x': x, 'y': y, 'width': b['x'] + b['width'] + pad - x, 'height': b['y'] + b['height'] + pad - y}
            self.origin = (x, y)
        self.page.screenshot(path=path, full_page=full and not clip, animations='disabled', **area)
        for f in mine:
            f.evaluate(SHOWN)
        self.unsaved = [n for n in self.unsaved if n != name]
        print(f'saved {path}')
        return path

    def says(self, caption):
        """The names in quotes or bold in a caption that the screen doesn't show; [] when it shows them all."""
        text = ' '.join(self.page.evaluate(NAMES).split())
        names = [next(filter(None, m)).strip(' “”":.,') for m in re.findall(r'\*\*([^*]{2,70})\*\*|“([^”]{2,70})”|"([^"]{2,70})"', caption)]
        out = []
        for n in dict.fromkeys(n for n in names if len(n) > 1):      # whole words: "Profile Setting" isn't "Profile Settings"
            edge = ('', '') if re.search('[\u0e00-\u0e7f]', n) else (r'(?<!\w)', r'(?!\w)')
            if re.search(edge[0] + re.escape(n) + edge[1], text):
                continue
            near = re.search(r'\w*' + re.escape(n) + r'\w*', text, re.I)
            out.append(f'{n} (on the screen: {near.group()})' if near else n)
        return out

    def box(self, selector):
        """[x0, y0, x1, y1] of an element, in pixels of the last picture."""
        b = self.page.locator(selector).last.bounding_box()
        x, y = b['x'] - self.origin[0], b['y'] - self.origin[1]
        return [round(2 * v) for v in (x, y, x + b['width'], y + b['height'])]


OFF_LIMITS = "{0} doesn't look like a DEV or UAT site. If the BA says it is a test site, or that the case has to go there, pass test_host='{0}'."


@contextlib.contextmanager
def session(base, signed_in, width=1440, height=1024, out='images', test_host=None, wait_minutes=10, phone=False, show=True):
    """test_host: one more site the run may open, or a list of them, for a test site whose name doesn't say so."""
    host, extra = urlparse(base).hostname or '', [test_host] if isinstance(test_host, str) else list(test_host or [])
    if not TEST_SITE.search(host) and host not in extra:
        sys.exit(OFF_LIMITS.format(host))
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(channel='chrome', headless=not show)
        except Exception:
            browser = p.chromium.launch(headless=not show)
        context = browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2, is_mobile=phone, has_touch=phone)
        page = context.new_page()
        s = Session(page, base, out, extra)
        try:
            page.goto(base, wait_until='domcontentloaded')
            print('Sign in in the window that just opened. The run goes on by itself once you are in.', flush=True)
            page.locator(signed_in).first.wait_for(state='visible', timeout=wait_minutes * 60000)
            context.on('page', s.watch)              # signing in may pass through an identity provider, so the watch starts here
            s.watch(page)
            yield s
        except Exception:
            if s.strayed and page.is_closed():       # say why, not only that the page is gone
                sys.exit(f'Stopped here, because the page went to {s.strayed}.')
            raise
        finally:
            if s.unsaved:
                print('Pictures still to take:', ', '.join(s.unsaved))
            context.clear_cookies()
            context.close()
            browser.close()
            print('Window closed, session not kept.')
