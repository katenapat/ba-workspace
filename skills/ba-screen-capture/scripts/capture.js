// Page helpers for ba-screen-capture: sharp 2x pictures from a browser whose screenshots come back small.
//
// Paste this whole file once into the browser's JavaScript tool. It keeps itself in sessionStorage, so after
// a page change run:  eval(sessionStorage.__cap)
// The page being shot is either a frame this file opens (cap.open) or the page itself (cap.page).
//
//   cap.ruler()                      then zoom on the whole coordinate frame; `shots.py scale` prints the numbers for cap.setup
//   cap.setup({kx, ky, fw, fh, map}) map = [['real text', 'safe text'], ...]
//   await cap.open('/path')          frame 1440 x 1024 | await cap.open('/path', {w: 375, h: 812}) phone width
//   await cap.fit()                  frame as tall as its page: full-page picture | cap.screen() back to one screen
//   await cap.page({full: true})     no frame: shoot this page as it stands now
//   cap.plan() | cap.plan('.ant-modal-content') | cap.plan([x0, y0, x1, y1])
//   await cap.tile(r, c)             then zoom on the region it returns; one call per tile
//   cap.box('button', 'Approve')     callout box in pixels of the finished picture
//   cap.says('Click **"Approve"** ...')  names in a caption that this screen doesn't show
//   cap.show({'ID Card': '1234567890121', '.ant-modal-content img': 'blank'})   what input boxes and personal pictures show; 'blank' is plain grey
//   cap.look() | await cap.options('Status')   the text of this screen, personal data left out | every choice of a list
//   cap.done()                       put the page back | cap.close() remove the frame | cap.clear() forget everything
const __capBoot = function () {
  const old = window.cap || {};
  if (old.strip) old.strip.remove();
  let keep = {};
  try { keep = JSON.parse(sessionStorage.__capState || '{}'); } catch (e) { keep = {}; }
  const C = window.cap = {
    map: keep.map || [], kx: keep.kx || 0, ky: keep.ky || 0, fw: keep.fw || 0, fh: keep.fh || 0,
    shot: keep.shot || Math.floor(Math.random() * 250), // a new tab doesn't start at 1 again: older tiles may still lie in the folder
    frame: document.getElementById('__capframe'), pinned: null, top: 0, P: null, strip: null, shown: old.shown || new Map(),
  };
  const save = () => { sessionStorage.__capState = JSON.stringify({ map: C.map, kx: C.kx, ky: C.ky, fw: C.fw, fh: C.fh, shot: C.shot }); };
  const seen = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const layer = (id, css) => { // drawn in the browser's top layer, so nothing the page does moves or covers it
    let e = document.getElementById(id);
    if (!e) { e = document.createElement('div'); e.id = id; e.setAttribute('popover', 'manual'); document.body.appendChild(e); }
    e.style.cssText = 'position:fixed;inset:auto;left:0;top:0;margin:0;padding:0;border:0;overflow:hidden;color:transparent;' + css;
    if (!e.matches(':popover-open')) e.showPopover();
    return e;
  };

  C.sleep = ms => new Promise(f => setTimeout(f, ms));
  C.settle = (ms = 250) => new Promise(f => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(f, ms))));
  C.win = () => (C.frame ? C.frame.contentWindow : window);
  C.doc = () => C.win().document;
  C.setup = o => { Object.assign(C, o); save(); return { kx: C.kx, ky: C.ky, frame: [C.fw, C.fh], masks: C.map.length, problem: C.moved() || undefined }; };
  C.moved = () => { // fw / kx is the width the window had when it was measured
    const w = C.fw / C.kx, h = C.fh / C.ky;
    if (!C.kx || (Math.abs(w - innerWidth) <= 4 && Math.abs(h - innerHeight) <= 4)) return '';
    return `the window is ${innerWidth}x${innerHeight} now but was measured at ${Math.round(w)}x${Math.round(h)}: set that size again (resize_window) or measure again, then plan this picture again`;
  };

  // ---- masking -------------------------------------------------------------------------------------------
  C.mask = function () {
    const d = C.doc(), w = d.createTreeWalker(d.body, 4);
    const swap = v => { for (const [a, b] of C.map) if (a && v.includes(a)) v = v.split(a).join(b); return v; };
    let n, c = 0;
    while ((n = w.nextNode())) { const v = swap(n.nodeValue); if (v !== n.nodeValue) { n.nodeValue = v; c++; } }
    d.querySelectorAll('[title],[alt],[aria-label],[placeholder]').forEach(e => ['title', 'alt', 'aria-label', 'placeholder'].forEach(k => {
      const v = e.getAttribute(k); if (v && swap(v) !== v) { e.setAttribute(k, swap(v)); c++; }
    }));
    C.shown.forEach(([, v], e) => { if (has(e) !== v) { put(e, v); c++; } });
    return c;
  };
  const has = e => (e.tagName === 'IMG' ? e.getAttribute('src') : e.value), put = (e, v) => { if (e.tagName === 'IMG') e.setAttribute('src', v); else e.value = v; };
  const BLANK = 'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4 3" preserveAspectRatio="none"><path d="M0 0h4v3H0z" fill="#DDE3E8"/></svg>');
  C.show = function (values) { // {label or selector: text}. Only the picture changes: the form keeps its own values, and cap.done() puts them back
    const d = C.doc(), miss = [], typed = 'textarea,input:not([type=radio]):not([type=checkbox]):not([type=password])';
    for (const [k, v] of Object.entries(values)) {
      const item = /^[.#[]/.test(k) ? [...d.querySelectorAll(k)].filter(seen).pop()
        : [...d.querySelectorAll('.ant-form-item')].filter(seen).find(i => ((i.querySelector('label') || {}).innerText || '').trim() === k);
      const all = !item ? [] : item.matches('img,' + typed) ? [item] : [...item.querySelectorAll(typed)].filter(seen), e = all.find(x => x.value) || all[0];
      if (!e) { miss.push(k); continue; }
      if (e.tagName === 'IMG') { if (!C.shown.has(e)) { const r = e.getBoundingClientRect(); e.style.width = r.width + 'px'; e.style.height = r.height + 'px'; } e.style.objectFit = v === 'blank' ? 'fill' : 'contain'; }
      C.shown.set(e, [(C.shown.get(e) || [has(e)])[0], e.tagName === 'IMG' && v === 'blank' ? BLANK : v]);
    }
    C.mask();
    return miss.length ? 'no box for ' + miss.join(', ') : C.shown.size + ' shown';
  };
  const unshow = () => { C.shown.forEach(([v], e) => { put(e, v); if (e.tagName === 'IMG') e.style.width = e.style.height = e.style.objectFit = ''; }); C.shown.clear(); };
  C.leaks = function () { // counts only, never the values
    const d = C.doc(), t = d.body.innerText, mail = /[\w.+-]+@(?!example\.)[\w-]+\.[\w.-]+/gi;
    const id = /\b\d[ -]?\d{4}[ -]?\d{5}[ -]?\d{2}[ -]?\d\b/g, tel = /\b0\d{1,2}[ -]?\d{3}[ -]?\d{4}\b/g;
    const typed = [...d.querySelectorAll('input,textarea')].filter(e => seen(e) && e.type !== 'password' && !C.shown.has(e)).map(e => e.value || '');
    return {
      emails: (t.match(mail) || []).length, idNumbers: (t.match(id) || []).length, phones: (t.match(tel) || []).length,
      inBoxes: typed.filter(v => v.match(mail) || v.match(id) || v.match(tel) || C.map.some(([a]) => a && v.includes(a))).length,
      knownNamesLeft: C.map.filter(([a]) => a && t.includes(a)).length,
    };
  };

  // ---- which page is shot ----------------------------------------------------------------------------------
  C.open = async function (path, { w = 1440, h = 1024, wait = 4000 } = {}) {
    C.done();
    let box = document.getElementById('__capbox');
    if (!box) {
      box = document.createElement('div'); box.id = '__capbox';
      box.style.cssText = 'position:fixed;left:0;top:0;width:100vw;height:100vh;overflow:hidden;z-index:2147483647;background:#fff';
      const f = document.createElement('iframe'); f.id = '__capframe';
      f.style.cssText = 'position:absolute;left:0;top:0;border:0;background:#fff;max-width:none;transform-origin:0 0';
      box.appendChild(f); document.body.appendChild(box);
      const o = document.createElement('style'); o.id = '__capouter';
      o.textContent = 'html{overflow:hidden!important;scrollbar-width:none!important}::-webkit-scrollbar{width:0!important;height:0!important}';
      document.head.appendChild(o);
    }
    C.frame = document.getElementById('__capframe');
    C.frame.style.width = w + 'px'; C.frame.style.height = h + 'px'; C.h = h;
    await new Promise(f => { C.frame.addEventListener('load', f, { once: true }); C.frame.src = path; });
    await C.sleep(wait);
    try { C.doc().title; } catch (e) { C.close(); return 'this site refuses to run in a frame: use cap.page()'; }
    if (!C.doc() || !C.doc().body || !C.doc().body.children.length) { C.close(); return 'the frame stayed empty: use cap.page()'; }
    const st = C.doc().createElement('style'); st.id = '__capcss';
    st.textContent = 'html{overflow-x:hidden!important;scrollbar-width:none!important}::-webkit-scrollbar{width:0!important;height:0!important}';
    C.doc().head.appendChild(st);
    return { path: C.win().location.pathname, size: [C.win().innerWidth, C.win().innerHeight], masked: C.mask(), leaks: C.leaks() };
  };
  C.fit = async function () {
    if (!C.frame) return 'cap.fit() needs cap.open() first; for this page use cap.page({full: true})';
    let last = 0;
    for (let i = 0; i < 4; i++) { const H = C.doc().scrollingElement.scrollHeight; if (H === last) break; last = H; C.frame.style.height = H + 'px'; await C.sleep(400); }
    return { height: last, masked: C.mask() };
  };
  C.screen = async function (h) { if (C.frame) C.frame.style.height = (h || C.h || 1024) + 'px'; await C.settle(); return C.win().innerHeight; };
  C.page = async function ({ full = false } = {}) {
    C.done(); if (C.frame) C.close();
    const top = full ? 0 : Math.round(scrollY), st = document.createElement('style'); st.id = '__capcss';
    st.textContent = 'html{overflow:hidden!important}::-webkit-scrollbar{width:0!important;height:0!important}'; document.head.appendChild(st);
    scrollTo(0, 0); await C.settle(); // let the page react before anything is measured
    const H = document.scrollingElement.scrollHeight, h = document.documentElement;
    const fx = [...document.querySelectorAll('body *')].filter(e => getComputedStyle(e).position === 'fixed' && seen(e) && !e.matches(':popover-open'));
    const bars = fx.filter(e => !fx.some(o => o !== e && o.contains(e))).map(e => [e, e.getBoundingClientRect()]);
    h.style.transformOrigin = '0 0'; h.style.transform = 'scale(1)';
    const keys = ['position', 'left', 'top', 'right', 'bottom', 'width', 'height'];
    C.pinned = bars.map(([e, r]) => { // a fixed bar stays where the user sees it; on a full page a bottom bar goes to the end
      const was = keys.map(k => [k, e.style.getPropertyValue(k), e.style.getPropertyPriority(k)]);
      const p = e.parentElement.getBoundingClientRect(), slot = Math.abs(p.width - r.width) < 2 && Math.abs(p.height - r.height) < 2;
      const y = !full ? r.top + top : slot ? p.top : r.top > innerHeight / 2 ? H - (innerHeight - r.top) : r.top;
      const set = (k, v) => e.style.setProperty(k, v, 'important');
      set('position', 'absolute'); set('right', 'auto'); set('bottom', 'auto');
      set('width', r.width + 'px'); set('height', r.height + 'px'); set('left', r.left + 'px'); set('top', y + 'px');
      const r2 = e.getBoundingClientRect(); set('left', (2 * r.left - r2.left) + 'px'); set('top', (2 * y - r2.top) + 'px');
      return [e, was];
    });
    C.top = top; C.fullPage = full; await C.settle();
    return { size: [innerWidth, full ? H : innerHeight], masked: C.mask(), leaks: C.leaks() };
  };

  // ---- measuring -------------------------------------------------------------------------------------------
  C.ruler = function () {
    const e = layer('__capruler', 'width:100vw;height:100vh;background:#fff;');
    const mark = css => `<i style="position:absolute;${css}"></i>`;
    let s = '';
    for (let y = 0; y < innerHeight; y += 100) s += mark(`left:0;top:${y}px;width:60px;height:2px;background:#f0f`);
    for (let x = 100; x < innerWidth; x += 100) s += mark(`top:130px;left:${x}px;height:40px;width:2px;background:#0ff`);
    e.innerHTML = s + mark(`left:${document.documentElement.clientWidth - 24}px;top:${innerHeight - 24}px;width:16px;height:16px;background:#fc0`);
    return 'ruler on: take a screenshot, read the coordinate frame it names (1211x908), zoom on [0, 0, 1211, 908], then run shots.py scale';
  };
  C.rect = function (sel, text, R) { // CSS px on the page being shot; inside R if given; what isn't covered comes first, then the shortest text
    const h = document.documentElement, t = h.style.transform, d = C.doc();
    if (C.pinned) h.style.transform = 'scale(1)';
    const at = e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
    const covered = e => { // a button behind an open modal loses to the one in the modal
      const b = at(e), hit = d.elementFromPoint((b[0] + b[2]) / 2, (b[1] + b[3]) / 2);
      return hit && !(hit.id || '').startsWith('__cap') && !e.contains(hit) && !hit.contains(e) ? 1 : 0;
    };
    let els = (typeof sel === 'string' ? [...d.querySelectorAll(sel)] : [sel]).filter(seen);
    if (text) els = els.filter(e => (e.innerText || e.textContent || '').includes(text));
    if (R) els = els.filter(e => { const b = at(e); return b[0] >= R[0] - 1 && b[1] >= R[1] - 1 && b[2] <= R[2] + 1 && b[3] <= R[3] + 1; });
    const best = els.map(e => [covered(e), e.textContent.length, e]).sort((x, y) => x[0] - y[0] || x[1] - y[1])[0], r = best && at(best[2]);
    h.style.transform = t;
    return r || null;
  };
  C.box = function (sel, text) {
    const R = C.P && C.P.R, r = R && C.rect(sel, text, R);
    if (!R) return 'plan the picture first: cap.plan()';
    return r ? [r[0] - R[0], r[1] - R[1], r[2] - R[0], r[3] - R[1]].map(v => Math.round(v * 2)) : 'not in this picture: ' + sel + (text ? ' ' + text : '');
  };

  C.says = function (caption) { // the names in quotes or bold; [] when the screen shows them all
    const d = C.doc(), named = [...d.querySelectorAll('[title],[aria-label],[placeholder],input[type=button],input[type=submit]')].filter(seen)
      .flatMap(e => [e.title, e.getAttribute('aria-label'), e.placeholder, /button|submit/.test(e.type) ? e.value : '']);
    const text = [d.body.innerText, ...named].filter(Boolean).join(' ').replace(/\s+/g, ' '), low = text.toLowerCase();
    const names = [...caption.matchAll(/\*\*([^*]{2,70})\*\*|“([^”]{2,70})”|"([^"]{2,70})"/g)].map(m => (m[1] || m[2] || m[3]).replace(/^[\s“”":.,]+|[\s“”":.,]+$/g, ''));
    const letter = ch => /[\p{L}\p{N}]/u.test(ch || '');
    return [...new Set(names)].filter(n => n.length > 1).flatMap(n => { // whole words: "Profile Setting" isn't "Profile Settings"
      for (let i = text.indexOf(n); i >= 0; i = text.indexOf(n, i + 1)) if (/[\u0E00-\u0E7F]/.test(n) || (!letter(text[i - 1]) && !letter(text[i + n.length]))) return [];
      let i = low.indexOf(n.toLowerCase()), j = i + n.length;
      if (i < 0) return [n];
      while (letter(text[i - 1])) i--; while (letter(text[j])) j++;
      return [`${n} (on the screen: ${text.slice(i, j)})`];
    });
  };

  // ---- tiles -----------------------------------------------------------------------------------------------
  C.plan = function (region, { pad = 0, text } = {}) {
    if (!C.kx) return 'measure first: cap.ruler(), shots.py scale, cap.setup({...})';
    if (C.moved()) return C.moved();
    const W = C.win().innerWidth, H = C.frame ? C.win().innerHeight : document.scrollingElement.scrollHeight;
    let R = typeof region === 'string' ? C.rect(region, text) : region;
    if (typeof region === 'string' && !R) return 'nothing visible matches ' + region;
    if (!R) R = C.frame || C.fullPage ? [0, 0, W, H] : [0, C.top, W, C.top + innerHeight];
    R = [Math.max(0, Math.floor(R[0] - pad)), Math.max(0, Math.floor(R[1] - pad)), Math.min(W, Math.ceil(R[2] + pad)), Math.min(H, Math.ceil(R[3] + pad))];
    const sx = 2 / C.kx, sy = 2 / C.ky; // magnification that makes 1 CSS px of the page = 2 px of the picture
    const tw = Math.min(Math.floor(C.fw / 2), Math.floor(innerWidth / sx)), th = Math.min(Math.floor((C.fh - 10) / 2), Math.floor(innerHeight / sy) - 5);
    const cut = (a, b, t) => { const n = Math.max(1, Math.ceil((b - a) / t)), out = []; let v = a; for (let i = 0; i < n; i++) { const e = i === n - 1 ? b : Math.round(a + (b - a) * (i + 1) / n); out.push([v, e - v]); v = e; } return out; };
    C.shot = (C.shot % 250) + 1; save();
    C.P = { id: C.shot, R, cols: cut(R[0], R[2], tw), rows: cut(R[1], R[3], th), sx, sy };
    return { id: C.P.id, R, cols: C.P.cols, rows: C.P.rows, tiles: C.P.cols.length * C.P.rows.length };
  };
  C.tile = async function (r, c) {
    if (C.moved()) return C.moved();
    const { cols, rows, sx, sy, id } = C.P, [x, w] = cols[c], [y, h] = rows[r];
    if (C.frame) C.frame.style.transform = `translate(${-x * sx}px, ${-y * sy}px) scale(${sx}, ${sy})`;
    else document.documentElement.style.transform = `scale(${sx}, ${sy}) translate(${-x}px, ${-y}px)`;
    C.mask();
    // a 25-cell code 2 px under the tile says which picture, row and column it is; shots.py reads it and cuts it off
    const bits = '1010' + id.toString(2).padStart(8, '0') + r.toString(2).padStart(6, '0') + c.toString(2).padStart(4, '0');
    const code = bits + ([...bits].filter(b => b === '1').length % 2) + '01', u = 8 / C.kx;
    C.strip = layer('__capstrip', `top:${(2 * h + 2) / C.ky}px;width:${200 / C.kx}px;height:${8 / C.ky}px;background:#fff;`);
    C.strip.innerHTML = [...code].map((b, i) => (b === '1' ? `<i style="position:absolute;top:0;height:100%;left:${i * u}px;width:${u + 0.5}px;background:#000"></i>` : '')).join('');
    await C.settle(180);
    return { row: r, col: c, zoom: [0, 0, Math.min(C.fw, Math.max(2 * w, 200)), 2 * h + 10] };
  };
  C.done = function () {
    ['__capstrip', '__capruler'].forEach(i => { const e = document.getElementById(i); if (e) e.remove(); });
    C.strip = null; C.P = null; unshow();
    if (C.frame) { C.frame.style.transform = ''; return 'frame ready for the next picture'; }
    const h = document.documentElement; h.style.transform = ''; h.style.transformOrigin = '';
    (C.pinned || []).forEach(([e, was]) => was.forEach(([k, v, p]) => (v ? e.style.setProperty(k, v, p) : e.style.removeProperty(k))));
    const back = C.pinned ? C.top : null; C.pinned = null;
    const st = document.getElementById('__capcss'); if (st) st.remove();
    if (back !== null) scrollTo(0, back);
    return 'page restored';
  };
  C.close = function () { C.done(); ['__capbox', '__capouter'].forEach(i => { const b = document.getElementById(i); if (b) b.remove(); }); C.frame = null; return 'frame removed'; };
  C.clear = function () { C.close(); delete sessionStorage.__capState; delete sessionStorage.__cap; return 'helpers and mask list forgotten'; };

  // ---- working the page (Ant Design) -----------------------------------------------------------------------
  C.click = async function (text, sel = 'button, a, [role=menuitem], .ant-dropdown-menu-item, .ant-tabs-tab') {
    const e = [...C.doc().querySelectorAll(sel)].filter(seen).find(x => (x.innerText || '').trim() === text);
    if (!e) return 'not found: ' + text;
    if (e.disabled) return 'disabled: ' + text;
    e.click(); await C.settle(900); return { clicked: text, masked: C.mask() };
  };
  C.pick = async function (label, option) {
    const d = C.doc(), M = C.win().MouseEvent;
    const it = [...d.querySelectorAll('.ant-form-item')].find(i => ((i.querySelector('label') || {}).innerText || '').trim().startsWith(label));
    if (!it) return 'no field ' + label;
    it.querySelector('.ant-select-selector').dispatchEvent(new M('mousedown', { bubbles: true })); await C.sleep(800);
    const dd = [...d.querySelectorAll('.ant-select-dropdown:not(.ant-select-dropdown-hidden)')].pop(), list = dd && dd.querySelector('.rc-virtual-list-holder');
    let o = null; if (list) list.scrollTop = 0;
    for (let i = 0; dd && i < 15 && !o; i++) { await C.sleep(200); o = [...dd.querySelectorAll('.ant-select-item-option')].find(x => x.innerText.includes(option)); if (!o && list) list.scrollTop += 200; }
    if (!o) return 'no option ' + option;
    o.click(); await C.sleep(1200); return { picked: option, masked: C.mask() };
  };
  C.options = async function (name) { // every choice of a list: name = its label, or what it shows now
    const d = C.doc(), M = C.win().MouseEvent, open = () => [...d.querySelectorAll('.ant-select-dropdown:not(.ant-select-dropdown-hidden)')].pop();
    const it = [...d.querySelectorAll('.ant-form-item')].filter(seen).find(i => ((i.querySelector('label') || {}).innerText || '').trim() === name && i.querySelector('.ant-select-selector'));
    const s = it ? it.querySelector('.ant-select') : [...d.querySelectorAll('.ant-select')].filter(seen).find(e => e.innerText.trim() === name);
    if (!s) return 'no list ' + name;
    const press = () => s.querySelector('.ant-select-selector').dispatchEvent(new M('mousedown', { bubbles: true }));
    press(); await C.sleep(900);
    const dd = open(), list = dd && dd.querySelector('.rc-virtual-list-holder'), got = new Set();
    for (let i = 0; dd && i < 25; i++) {
      dd.querySelectorAll('.ant-select-item-option').forEach(o => got.add(o.innerText.trim()));
      if (!list || list.scrollTop + list.clientHeight >= list.scrollHeight - 2) break;
      list.scrollTop += 150; await C.sleep(200);
    }
    press(); await C.sleep(500); return [...got];
  };
  C.look = function (root) { // the visible text line by line, each line once; emails and long numbers are left out, except a support address
    const e = root ? [...C.doc().querySelectorAll(root)].filter(seen).pop() : C.doc().body;
    if (!e) return 'nothing visible matches ' + root;
    const safe = s => s.replace(/[\w.+-]+@[\w-]+\.[\w.-]+/g, m => (/support|help|contact/i.test(m) ? m : '[email]')).replace(/\b\d(?:[ -]?\d){8,}\b/g, '[number]');
    return { path: C.win().location.pathname, text: [...new Set(e.innerText.split('\n').map(s => safe(s.trim())).filter(Boolean))].slice(0, 200) };
  };
  C.fields = function (root) { // the field list of a form as it is on screen: [label, type, required, locked, placeholder or options]
    const box = root ? C.doc().querySelector(root) : C.doc().body, txt = e => (e ? e.innerText || '' : '').trim().replace(/\s+/g, ' '), out = [];
    box.querySelectorAll('.ant-form-item, .ant-table-wrapper').forEach(it => {
      if (!seen(it) || (it.classList.contains('ant-form-item') && it.closest('.ant-table-wrapper'))) return;
      if (it.classList.contains('ant-table-wrapper')) { const h = [...it.querySelectorAll('thead th')].map(txt).filter(Boolean); if (h.length) out.push(['(table)', 'Table', '', '', h.join(' | ')]); return; }
      const lab = it.querySelector('.ant-form-item-label label'), q = s => it.querySelector(s), kids = s => [...it.querySelectorAll(s)].map(txt).filter(Boolean).join(' / ');
      const inp = q('textarea') || q('input'), type = q('.ant-select-multiple') ? 'Select (many)' : q('.ant-select') ? 'Select' : q('.ant-picker-range') ? 'Date range' : q('.ant-picker') ? 'Date'
        : q('textarea') ? 'Text area' : q('.ant-input-number') ? 'Number' : q('.ant-radio-wrapper') ? 'Radio' : q('.ant-checkbox-wrapper') ? 'Checkbox' : q('.ant-upload') ? 'Upload' : inp ? 'Text' : 'Display';
      const locked = !!(q('.ant-select-disabled, .ant-picker-disabled, .ant-input-number-disabled') || (inp && (inp.disabled || (inp.readOnly && !q('.ant-select, .ant-picker')))));
      out.push([txt(lab), type, !!(lab && lab.classList.contains('ant-form-item-required')), locked, kids('.ant-radio-wrapper, .ant-checkbox-wrapper') || (q('.ant-select-selection-placeholder') ? txt(q('.ant-select-selection-placeholder')) : (inp && inp.placeholder) || '')]);
    });
    return out;
  };
  return 'cap ready';
};
sessionStorage.__cap = '(' + __capBoot.toString() + ')()';
__capBoot();
