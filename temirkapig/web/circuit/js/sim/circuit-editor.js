/* Devre simülatörü · editör: parça paleti, sürükle-bırak, kablo çekme, seçim, özellikler paneli,
   canlı gerilim / akım etiketleri, akım akışı animasyonu, ses, geri al / yinele, otomatik kayıt, örnek devreler */
(function () {
  'use strict';
  const D = window.Devre, LIB = D.LIB, si = D.si, fx = D.fx, esc = D.esc;
  const $ = s => document.querySelector(s);
  const SVGNS = 'http://www.w3.org/2000/svg';
  const GRID = 10, LS = 'yo-devre-v1';
  const WCOL = ['#2f6fb5', '#c9a227', '#3b9c5a', '#e07b2a', '#8a5ac2', '#1aa3a3', '#c0392b', '#222222', '#9aa0a6'];

  const E = new D.Engine();
  let doc = { parts: [], wires: [] }, uid = 1;
  const view = { x: 80, y: 60, z: 1 };
  let sel = new Set(), selWire = null, running = true, speed = 1;
  let undoS = [], redoS = [], showLbl = true, showDots = true, sound = true;

  const stage = $('#dv-stage'), svg = $('#dv-svg'), world = $('#dv-world');
  const LW = $('#L-wires'), LP = $('#L-parts'), LO = $('#L-over'), tip = $('#dv-tip'), ins = $('#dv-ins');
  const insBody = $('#dv-ins-body') || ins;
  const awgSelect = $('#dv-awg');
  const rtabIns = $('#rtab-ins'), rtabCode = $('#rtab-code'), rtabExpand = $('#dv-rtab-expand');
  const paneIns = $('#dv-pane-ins'), paneCode = $('#dv-pane-code');
  const codeBadge = $('#dv-code-badge');

  const AWG_TABLE = {
    14: { awg: 14, diam: 1.628, area: 2.08,  rPerM: 0.008285, amp: 15.0, stroke: 4.4 },
    16: { awg: 16, diam: 1.291, area: 1.31,  rPerM: 0.01317,  amp: 10.0, stroke: 3.8 },
    18: { awg: 18, diam: 1.024, area: 0.823, rPerM: 0.02095,  amp: 7.0,  stroke: 3.3 },
    20: { awg: 20, diam: 0.812, area: 0.518, rPerM: 0.03331,  amp: 5.0,  stroke: 2.9 },
    22: { awg: 22, diam: 0.644, area: 0.326, rPerM: 0.05296,  amp: 3.0,  stroke: 2.4 },
    24: { awg: 24, diam: 0.511, area: 0.205, rPerM: 0.08422,  amp: 2.0,  stroke: 2.0 },
    26: { awg: 26, diam: 0.405, area: 0.129, rPerM: 0.1339,   amp: 1.3,  stroke: 1.7 },
    28: { awg: 28, diam: 0.321, area: 0.081, rPerM: 0.2129,   amp: 0.8,  stroke: 1.4 },
    30: { awg: 30, diam: 0.255, area: 0.0509,rPerM: 0.3385,   amp: 0.5,  stroke: 1.1 }
  };
  let defaultAwg = 22;
  D.AWG_TABLE = AWG_TABLE;

  /* ======================================================================
     BELGE
     ====================================================================== */
  const nid = p => p + (uid++).toString(36);
  function newPart(type, x, y) {
    const d = LIB[type];
    const P = { id: nid('p'), type, x: Math.round(x / GRID) * GRID, y: Math.round(y / GRID) * GRID, r: 0, p: JSON.parse(JSON.stringify(d.p || {})), st: {} };
    P.ref = nextRef(d.ref || 'X');
    return P;
  }
  function nextRef(pre) {
    let n = 1; const used = new Set(doc.parts.map(P => P.ref));
    while (used.has(pre + n)) n++;
    return pre + n;
  }
  const byId = id => doc.parts.find(P => P.id === id);
  function serial() {
    return JSON.stringify({
      v: 1,
      parts: doc.parts.map(P => ({ id: P.id, type: P.type, x: P.x, y: P.y, r: P.r, ref: P.ref, p: P.p })),
      wires: doc.wires.map(w => ({ id: w.id, a: w.a, b: w.b, via: w.via || [], c: w.c, awg: w.awg || defaultAwg }))
    });
  }
  function load(json, keepState) {
    const o = typeof json === 'string' ? JSON.parse(json) : json;
    const old = {}; if (keepState) doc.parts.forEach(P => old[P.id] = P.st);
    const parts = (o.parts || []).filter(p => LIB[p.type]).map(p => {
      const d = LIB[p.type];
      return { id: p.id, type: p.type, x: p.x, y: p.y, r: p.r || 0, ref: p.ref || d.ref, p: Object.assign(JSON.parse(JSON.stringify(d.p || {})), p.p || {}), st: old[p.id] || {} };
    });
    const ids = new Set(parts.map(P => P.id));
    const wires = (o.wires || []).filter(w => (w.a.p == null || ids.has(w.a.p)) && (w.b.p == null || ids.has(w.b.p))).map(w => ({ id: w.id, a: w.a, b: w.b, via: w.via || [], c: w.c, awg: w.awg || defaultAwg }));
    doc = { parts, wires };
    let m = 0; [...parts, ...wires].forEach(x => { const n = parseInt(String(x.id).slice(1), 36); if (n > m) m = n; }); uid = Math.max(uid, m + 1);
    sel = new Set([...sel].filter(id => ids.has(id))); if (selWire && !wires.find(w => w.id === selWire)) selWire = null;
    E.setDoc(doc); dirty = true; rebuildDom();
    if (typeof updateCodeBoardList === 'function') updateCodeBoardList();
  }
  function snapshot() { undoS.push(serial()); if (undoS.length > 120) undoS.shift(); redoS = []; }
  function changed(rebuild) { if (rebuild !== false) dirty = true; saveSoon(); }
  let saveT = 0;
  function saveSoon() { clearTimeout(saveT); saveT = setTimeout(() => { try { localStorage.setItem(LS, serial()); } catch (e) { } }, 400); }
  function undo() { if (!undoS.length) return; redoS.push(serial()); load(undoS.pop(), true); renderIns(); }
  function redo() { if (!redoS.length) return; undoS.push(serial()); load(redoS.pop(), true); renderIns(); }

  /* ======================================================================
     ÇİZİM
     ====================================================================== */
  const el = (tag, attrs, parent) => { const e = document.createElementNS(SVGNS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; };
  function applyView() { world.setAttribute('transform', `translate(${view.x.toFixed(2)} ${view.y.toFixed(2)}) scale(${view.z.toFixed(4)})`); }
  function toWorld(cx, cy) { const r = stage.getBoundingClientRect(); return [(cx - r.left - view.x) / view.z, (cy - r.top - view.y) / view.z]; }
  function partTransform(P) {
    const d = LIB[P.type], w = d.w, h = d.h, r = P.r & 3;
    const o = r === 0 ? [0, 0] : r === 1 ? [h, 0] : r === 2 ? [w, h] : [0, w];
    return `translate(${P.x + o[0]} ${P.y + o[1]})` + (r ? ` rotate(${r * 90})` : '');
  }
  const liveL = P => ({ v: i => P._vs ? P._vs[i] : 0, i: i => P._is ? P._is[i] : 0 });
  function drawBody(P) {
    try { return LIB[P.type].draw(P, P._vs ? liveL(P) : null); } catch (e) { return `<rect width="${LIB[P.type].w}" height="${LIB[P.type].h}" fill="#933"/>`; }
  }
  const dom = {};   // id → {g, body, lbl, html}
  function rebuildDom() {
    LP.innerHTML = ''; LW.innerHTML = ''; LO.innerHTML = '';
    for (const k in dom) delete dom[k];
    for (const k in wireDom) if (wireDom[k].lbl) wireDom[k].lbl.remove();
    wireDom = {};
    doc.parts.forEach(addPartDom);
    renderWires(); renderOver();
  }
  function addPartDom(P) {
    const d = LIB[P.type];
    const g = el('g', { class: 'pt', 'data-id': P.id, transform: partTransform(P) }, LP);
    const body = el('g', { class: 'body' }, g);
    const html = drawBody(P); body.innerHTML = html;
    const pins = el('g', { class: 'pins' }, g);
    d.pins.forEach((p, i) => {
      el('circle', { class: 'pin-v', 'data-i': i, cx: p.x, cy: p.y, r: 2.2 }, pins);
      const c = el('circle', { class: 'pin', 'data-i': i, cx: p.x, cy: p.y, r: 4.6 }, pins);
      const t = document.createElementNS(SVGNS, 'title'); t.textContent = P.ref + ' · ' + (p.n || i); c.appendChild(t);
    });
    const lbl = el('text', { class: 'p-lbl', 'text-anchor': 'middle' }, LP);
    dom[P.id] = { g, body, lbl, html, pins };
    placePart(P);
  }
  function placePart(P) {
    const o = dom[P.id]; if (!o) return;
    o.g.setAttribute('transform', partTransform(P));
    const b = D.partBox(P), lab = LIB[P.type].label ? safe(() => LIB[P.type].label(P)) : '';
    o.lbl.setAttribute('x', b[0] + b[2] / 2); o.lbl.setAttribute('y', b[1] + b[3] + 11);
    o.lbl.innerHTML = `<tspan class="r">${esc(P.ref)}</tspan>${lab ? ' ' + esc(lab) : ''}`;
    o.g.classList.toggle('sel', sel.has(P.id));
    o.g.classList.toggle('err', !!(P.st && P.st.dmg));
  }
  function redrawPart(P, force) {
    const o = dom[P.id]; if (!o) return;
    const h = drawBody(P);
    if (force || h !== o.html) { o.html = h; o.body.innerHTML = h; }
    o.g.classList.toggle('err', !!(P.st && P.st.dmg));
  }
  const safe = (f, d) => { try { return f(); } catch (e) { return d == null ? '' : d; } };
  function pinConnMarks() {
    doc.parts.forEach(P => {
      const o = dom[P.id]; if (!o || !P._net) return;
      o.pins.querySelectorAll('.pin-v').forEach(c => c.classList.toggle('c', !!(P._net[+c.dataset.i] && P._net[+c.dataset.i].conn)));
    });
  }

  /* ---- kablolar ---- */
  let wireDom = {};
  function wireColor(w) { return w.c || WCOL[0]; }
  function pathD(pts, w) {
    if (w && D.wireSvgPath && doc && doc.wires) {
      return D.wireSvgPath(doc, w, pts);
    }
    return pts.map((p, i) => (i ? 'L' : 'M') + p[0] + ' ' + p[1]).join('');
  }
  function renderWires() {
    const seen = new Set();
    doc.wires.forEach(w => {
      w._pts = D.route(E.doc.byId ? E.doc : (E.reindex(), E.doc), w);
      let o = wireDom[w.id];
      if (!o) {
        const g = el('g', { 'data-w': w.id }, LW);
        o = wireDom[w.id] = { g, hit: el('path', { class: 'wh', 'data-w': w.id }, g), line: el('path', { class: 'wire' }, g), dots: [], lbl: null };
      }
      const d = pathD(w._pts, w);
      o.hit.setAttribute('d', d); o.line.setAttribute('d', d);
      o.line.setAttribute('stroke', wireColor(w));
      const info = AWG_TABLE[w.awg || defaultAwg] || AWG_TABLE[22];
      const isSel = selWire === w.id;
      o.line.style.strokeWidth = (isSel ? info.stroke + 1.4 : info.stroke) + 'px';
      o.line.classList.toggle('sel', isSel);
      seen.add(w.id);
    });
    for (const id in wireDom) if (!seen.has(id)) { wireDom[id].g.remove(); if (wireDom[id].lbl) wireDom[id].lbl.remove(); delete wireDom[id]; }
    junctions();
  }
  let jg = null;
  function junctions() {
    if (!jg) jg = el('g', { class: 'jdots' }, LW); else LW.appendChild(jg);
    const cnt = new Map(), add = (x, y, c) => { const k = D.pkey(x, y); const o = cnt.get(k) || { x, y, n: 0, col: c }; o.n++; cnt.set(k, o); };
    doc.wires.forEach(w => { const p = w._pts; if (!p) return; add(p[0][0], p[0][1], wireColor(w)); add(p[p.length - 1][0], p[p.length - 1][1], wireColor(w)); });
    let s = '';
    cnt.forEach(o => {
      let n = o.n;
      doc.wires.forEach(v => { const L = D.pathLen(v._pts), q = D.onPath(v._pts, o.x, o.y); if (q > 0.5 && q < L - 0.5) n += 2; });
      if (n >= 3) s += `<circle cx="${o.x}" cy="${o.y}" r="3.2" fill="${o.col}"/>`;
    });
    jg.innerHTML = s;
  }

  /* ---- üst katman: seçim kutusu, kablo çizimi ---- */
  function renderOver() {
    let s = '';
    sel.forEach(id => { const P = byId(id); if (!P) return; const b = D.partBox(P); s += `<rect class="sel-box" x="${b[0] - 4}" y="${b[1] - 4}" width="${b[2] + 8}" height="${b[3] + 8}"/>`; });
    if (wiring) {
      const tmp = { a: wiring.from, via: wiring.via, b: { x: wiring.cur[0], y: wiring.cur[1] } };
      const pts = D.route(E.doc, tmp);
      s += `<path class="rubber" d="${pathD(pts)}"/>` + wiring.via.map(v => `<circle class="rubber-pt" cx="${v[0]}" cy="${v[1]}" r="2.5"/>`).join('') + `<circle class="rubber-pt" cx="${wiring.cur[0]}" cy="${wiring.cur[1]}" r="3.5"/>`;
      if (wiring.snapPin) {
        const sp = wiring.cur;
        s += `<circle class="snap-ring" cx="${sp[0]}" cy="${sp[1]}" r="6.5" fill="none" stroke="#00e676" stroke-width="2" stroke-dasharray="3 2"><animate attributeName="stroke-dashoffset" values="0;10" dur="0.8s" repeatCount="indefinite"/></circle>`;
        if (wiring.snapPin.pinDef && wiring.snapPin.pinDef.n) {
          s += `<text class="snap-lbl" x="${sp[0]}" y="${sp[1] - 9}" text-anchor="middle" fill="#00e676" font-size="9" font-family="monospace" font-weight="bold">${esc(wiring.snapPin.pinDef.n)}</text>`;
        }
      }
    }
    if (boxSel) { const b = boxSel; s += `<rect class="box-sel" x="${Math.min(b.x0, b.x1)}" y="${Math.min(b.y0, b.y1)}" width="${Math.abs(b.x1 - b.x0)}" height="${Math.abs(b.y1 - b.y0)}"/>`; }
    LO.innerHTML = s;
  }

  /* ---- canlı katman: etiketler ve akım noktaları ---- */
  function liveWires(dtReal) {
    doc.wires.forEach(w => {
      const o = wireDom[w.id]; if (!o) return;
      const segs = w._seg || [];
      const info = AWG_TABLE[w.awg || defaultAwg] || AWG_TABLE[22];
      const isHot = isFinite(w._I) && Math.abs(w._I) > (info.amp * 1.02);
      o.line.classList.toggle('overheated', isHot);
      // akım noktaları
      for (let k = 0; k < Math.max(segs.length, o.dots.length); k++) {
        const sg = segs[k];
        let p = o.dots[k];
        if (!sg) { if (p) p.el.setAttribute('visibility', 'hidden'); continue; }
        if (!p) { p = o.dots[k] = { el: el('path', { class: 'wdot' }, o.g), off: 0, d: '' }; }
        const d = pathD(sg.pts); if (d !== p.d) { p.d = d; p.el.setAttribute('d', d); }
        const I = sg.I, a = Math.abs(I);
        if (!showDots || !running || !isFinite(I) || a < 2e-6) { p.el.setAttribute('visibility', 'hidden'); continue; }
        const v = Math.sign(I) * Math.min(90, 12 + 16 * Math.log10(a / 2e-6));
        p.off -= v * dtReal; if (p.off < -1e6 || p.off > 1e6) p.off = 0;
        p.el.setAttribute('visibility', 'visible'); p.el.setAttribute('stroke-dashoffset', p.off.toFixed(1));
      }
    });
  }
  function liveLabels() {
    doc.wires.forEach(w => {
      const o = wireDom[w.id]; if (!o) return;
      if (!showLbl || !w._net || !w._pts) { if (o.lbl) o.lbl.setAttribute('visibility', 'hidden'); return; }
      // en uzun düz parçanın ortası
      let best = null, bl = -1;
      for (let k = 1; k < w._pts.length; k++) { const a = w._pts[k - 1], b = w._pts[k], L = Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1]); if (L > bl) { bl = L; best = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[1] === b[1]]; } }
      if (!best || bl < 24) { if (o.lbl) o.lbl.setAttribute('visibility', 'hidden'); return; }
      const v = w._net.v || 0, I = w._I;
      const txt = `<tspan>${fx(v, Math.abs(v) < 10 ? 2 : 1)} V</tspan>` + (isFinite(I) && Math.abs(I) > 1e-7 ? `<tspan class="i"> · ${si(Math.abs(I), 'A')}</tspan>` : '');
      if (!o.lbl) { o.lbl = el('g', { class: 'wl' }, LO.parentNode); o.lbl.innerHTML = '<rect rx="2"/><text text-anchor="middle"></text>'; }
      LO.parentNode.appendChild(o.lbl);
      const t = o.lbl.querySelector('text');
      if (o.lt !== txt) { o.lt = txt; t.innerHTML = txt; }
      const wd = (t.textContent.length * 4.6) + 8, x = best[0], y = best[2] ? best[1] - 8 : best[1];
      o.lbl.setAttribute('transform', `translate(${x} ${y})`); o.lbl.setAttribute('visibility', 'visible');
      const r = o.lbl.querySelector('rect'); r.setAttribute('x', -wd / 2); r.setAttribute('y', -7); r.setAttribute('width', wd); r.setAttribute('height', 10);
      t.setAttribute('y', 0.6);
    });
  }

  /* ======================================================================
     ETKİLEŞİM
     ====================================================================== */
  let wiring = null, drag = null, pan = null, boxSel = null, pressed = null, pinch = null;
  const ptrs = new Map();
  const snap = v => Math.round(v / GRID) * GRID;

  // Breadboard delikleri (1..30, A..J) ve güç rayları (+/-) ile genel pinler için manyetik kilitlenme (snapping)
  function findSnapPin(wx, wy) {
    if (!doc || !doc.parts || !doc.parts.length) return null;
    let best = null, bestDist = 1e9;
    for (let k = 0; k < doc.parts.length; k++) {
      const P = doc.parts[k];
      const d = LIB[P.type];
      if (!d || !d.pins) continue;
      const b = D.partBox(P);
      const isBB = P.type === 'breadboard' || P.type === 'pertinaks';
      const margin = isBB ? 18 : 14;
      if (wx < b[0] - margin || wx > b[0] + b[2] + margin || wy < b[1] - margin || wy > b[1] + b[3] + margin) {
        continue;
      }
      // Breadboard deliklerinde 7.6px hassas kilitlenme (9mm delik aralığına tam oturur)
      const maxDist = isBB ? 7.6 : 10.0;
      for (let i = 0; i < d.pins.length; i++) {
        const pos = D.pinPos(P, i);
        const dist = Math.hypot(pos[0] - wx, pos[1] - wy);
        if (dist <= maxDist && dist < bestDist) {
          bestDist = dist;
          best = { p: P.id, i, pos, P, pinDef: d.pins[i], isBB };
        }
      }
    }
    return best;
  }

  function pinAt(t, wx, wy) {
    const c = t && t.closest && t.closest('.pin');
    if (c) {
      const g = c.closest('.pt');
      if (g) {
        const pid = g.dataset.id, idx = +c.dataset.i, P = byId(pid);
        const pinDef = P && LIB[P.type] ? LIB[P.type].pins[idx] : null;
        return { p: pid, i: idx, pos: P ? D.pinPos(P, idx) : null, pinDef };
      }
    }
    if (typeof wx === 'number' && typeof wy === 'number') {
      const sp = findSnapPin(wx, wy);
      if (sp) return { p: sp.p, i: sp.i, pos: sp.pos, pinDef: sp.pinDef, snapped: true };
    }
    return null;
  }

  function nearestOnWire(w, x, y) {
    let best = null, bd = 1e9;
    for (let k = 1; k < w._pts.length; k++) {
      const a = w._pts[k - 1], b = w._pts[k];
      let px, py;
      if (a[1] === b[1]) { py = a[1]; px = Math.max(Math.min(a[0], b[0]), Math.min(Math.max(a[0], b[0]), snap(x))); }
      else { px = a[0]; py = Math.max(Math.min(a[1], b[1]), Math.min(Math.max(a[1], b[1]), snap(y))); }
      const dd = Math.hypot(px - x, py - y); if (dd < bd) { bd = dd; best = [px, py]; }
    }
    return best;
  }
  function endsEqual(a, b) { return a.p != null ? (b.p === a.p && b.i === a.i) : (b.p == null && a.x === b.x && a.y === b.y); }
  function finishWire(to) {
    const w = wiring; wiring = null; stage.classList.remove('wiring');
    if (!to || endsEqual(w.from, to)) { renderOver(); return; }
    snapshot();
    const wire = { id: nid('w'), a: w.from, b: to, via: w.via.slice(), c: autoColor(w.from, to), awg: defaultAwg };
    doc.wires.push(wire);
    changed(); renderWires(); renderOver(); selWire = null;
    pendingAuto = true;
  }
  function autoColor(a, b) {
    const nm = e => { if (e.p == null) return ''; const P = byId(e.p); return P ? (LIB[P.type].pins[e.i].n || '') : ''; };
    const s = nm(a) + ' ' + nm(b);
    if (/(^|\s)(GND|−|-|K \(|E \(|V−|IN−|OUT−|COM|−Vo|S \(kaynak\))/.test(s) || /GND/.test(s)) return '#222222';
    if (/(^|\s)(VCC|VIN|5V|3V3|\+|VBUS|VSYS|RAW|V\+|IN\+|OUT\+|\+Vo|VDD|E\+)/.test(s)) return '#c0392b';
    return WCOL[doc.wires.length % 6];
  }

  stage.addEventListener('pointerdown', e => {
    if (window.Devre3D && window.Devre3D.active) return;
    ensureAudio();
    stage.setPointerCapture(e.pointerId);
    ptrs.set(e.pointerId, [e.clientX, e.clientY]);
    if (ptrs.size === 2) { const a = [...ptrs.values()]; pinch = { d: Math.hypot(a[0][0] - a[1][0], a[0][1] - a[1][1]), z: view.z, cx: (a[0][0] + a[1][0]) / 2, cy: (a[0][1] + a[1][1]) / 2 }; drag = null; pan = null; return; }
    if (e.button === 2) { if (wiring) { wiring = null; stage.classList.remove('wiring'); renderOver(); } return; }
    const [wx, wy] = toWorld(e.clientX, e.clientY);
    const pin = pinAt(e.target, wx, wy), pg = e.target.closest('.pt'), wh = e.target.closest('.wh');
    hideTip();
    if (wiring) {
      if (pin) { finishWire(pin); return; }
      if (wh) { const w = doc.wires.find(v => v.id === wh.dataset.w); const p = nearestOnWire(w, wx, wy); finishWire({ x: p[0], y: p[1] }); return; }
      pressed = { t: 'via', x: e.clientX, y: e.clientY };
      return;
    }
    if (pin) {
      const P = byId(pin.p);
      wiring = { from: pin, via: [], cur: pin.pos || D.pinPos(P, pin.i), sx: e.clientX, sy: e.clientY };
      stage.classList.add('wiring'); renderOver(); return;
    }
    if (pg) {
      const P = byId(pg.dataset.id), d = LIB[P.type];
      if (!sel.has(P.id)) { if (!e.shiftKey) sel.clear(); sel.add(P.id); selWire = null; refreshSel(); }
      else if (e.shiftKey) { sel.delete(P.id); refreshSel(); return; }
      drag = { x0: wx, y0: wy, moved: false, start: [...sel].map(id => { const Q = byId(id); return [Q, Q.x, Q.y]; }), P, sx: e.clientX, sy: e.clientY };
      if (d.click && d.hold) { if (d.click(P, true)) { redrawPart(P, true); } drag.held = true; }
      return;
    }
    if (wh) {
      selWire = wh.dataset.w; sel.clear(); refreshSel(); return;
    }
    if (e.shiftKey) { boxSel = { x0: wx, y0: wy, x1: wx, y1: wy }; return; }
    pan = { x: e.clientX, y: e.clientY, vx: view.x, vy: view.y, moved: false };
    stage.classList.add('panning');
  });
  stage.addEventListener('pointermove', e => {
    if (window.Devre3D && window.Devre3D.active) return;
    if (ptrs.has(e.pointerId)) ptrs.set(e.pointerId, [e.clientX, e.clientY]);
    if (pinch && ptrs.size === 2) {
      const a = [...ptrs.values()], d = Math.hypot(a[0][0] - a[1][0], a[0][1] - a[1][1]);
      zoomAt(pinch.cx, pinch.cy, pinch.z * d / pinch.d / view.z); return;
    }
    const [wx, wy] = toWorld(e.clientX, e.clientY);
    if (wiring) {
      const pin = pinAt(e.target, wx, wy), wh = e.target.closest('.wh');
      if (pin) {
        wiring.cur = pin.pos || D.pinPos(byId(pin.p), pin.i);
        wiring.snapPin = pin;
      }
      else if (wh) { const w = doc.wires.find(v => v.id === wh.dataset.w); wiring.cur = nearestOnWire(w, wx, wy); delete wiring.snapPin; }
      else { wiring.cur = [snap(wx), snap(wy)]; delete wiring.snapPin; }
      renderOver(); return;
    }
    if (drag) {
      const dx = snap(wx - drag.x0), dy = snap(wy - drag.y0);
      if (!drag.moved && Math.hypot(e.clientX - drag.sx, e.clientY - drag.sy) < 4) return;
      if (!drag.moved) { drag.moved = true; snapshot(); if (drag.held) { LIB[drag.P.type].click(drag.P, false); drag.held = false; } }
      drag.start.forEach(([Q, x, y]) => { Q.x = x + dx; Q.y = y + dy; placePart(Q); });
      renderWires(); renderOver(); return;
    }
    if (pan) { view.x = pan.vx + e.clientX - pan.x; view.y = pan.vy + e.clientY - pan.y; if (Math.abs(e.clientX - pan.x) + Math.abs(e.clientY - pan.y) > 3) pan.moved = true; applyView(); return; }
    if (boxSel) { boxSel.x1 = wx; boxSel.y1 = wy; renderOver(); return; }
    hover(e);
  });
  function endPtr(e) {
    if (window.Devre3D && window.Devre3D.active) return;
    ptrs.delete(e.pointerId);
    if (pinch) { if (ptrs.size < 2) pinch = null; return; }
    const [wx, wy] = toWorld(e.clientX, e.clientY);
    if (wiring) {
      if (pressed && pressed.t === 'via') { wiring.via.push([snap(wx), snap(wy)]); pressed = null; renderOver(); return; }
      // sürükle-bırak ile bağlama (manyetik kilitlenme destekli)
      if (Math.hypot(e.clientX - wiring.sx, e.clientY - wiring.sy) > 8) {
        const t = document.elementFromPoint(e.clientX, e.clientY), pin = pinAt(t, wx, wy);
        if (pin) finishWire(pin);
      }
      return;
    }
    if (drag) {
      const P = drag.P, d = LIB[P.type];
      if (drag.held) { d.click(P, false); redrawPart(P, true); }
      else if (!drag.moved && d.click && !d.hold) { snapshot(); if (d.click(P)) { redrawPart(P, true); placePart(P); changed(false); } }
      if (drag.moved) { changed(); }
      drag = null; renderIns(); return;
    }
    if (pan) { stage.classList.remove('panning'); if (!pan.moved) { sel.clear(); selWire = null; refreshSel(); } pan = null; return; }
    if (boxSel) {
      const b = boxSel, x0 = Math.min(b.x0, b.x1), x1 = Math.max(b.x0, b.x1), y0 = Math.min(b.y0, b.y1), y1 = Math.max(b.y0, b.y1);
      doc.parts.forEach(P => { const q = D.partBox(P); if (q[0] >= x0 && q[1] >= y0 && q[0] + q[2] <= x1 && q[1] + q[3] <= y1) sel.add(P.id); });
      boxSel = null; refreshSel(); return;
    }
  }
  stage.addEventListener('pointerup', endPtr);
  stage.addEventListener('pointercancel', e => { ptrs.delete(e.pointerId); pinch = null; drag = null; pan = null; stage.classList.remove('panning'); });
  stage.addEventListener('dblclick', e => {
    if (wiring) { const [wx, wy] = toWorld(e.clientX, e.clientY); wiring.via.pop(); finishWire({ x: snap(wx), y: snap(wy) }); }
  });
  stage.addEventListener('contextmenu', e => {
    e.preventDefault();
    if (window.Devre3D && window.Devre3D.active) return;
    if (wiring) { wiring = null; stage.classList.remove('wiring'); renderOver(); return; }
    showContextMenu(e);
  });
  stage.addEventListener('wheel', e => {
    if (window.Devre3D && window.Devre3D.active) return;
    e.preventDefault();
    zoomAt(e.clientX, e.clientY, Math.exp(-e.deltaY * 0.0015));
  }, { passive: false });
  function zoomAt(cx, cy, f) {
    const r = stage.getBoundingClientRect(), z = Math.max(0.15, Math.min(6, view.z * f));
    const px = cx - r.left, py = cy - r.top;
    view.x = px - (px - view.x) * z / view.z; view.y = py - (py - view.y) * z / view.z; view.z = z; applyView();
  }
  function fit() {
    if (!doc.parts.length) { view.x = 80; view.y = 60; view.z = 1; applyView(); return; }
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    doc.parts.forEach(P => { const b = D.partBox(P); x0 = Math.min(x0, b[0]); y0 = Math.min(y0, b[1]); x1 = Math.max(x1, b[0] + b[2]); y1 = Math.max(y1, b[1] + b[3] + 14); });
    doc.wires.forEach(w => (w._pts || []).forEach(p => { x0 = Math.min(x0, p[0]); y0 = Math.min(y0, p[1]); x1 = Math.max(x1, p[0]); y1 = Math.max(y1, p[1]); }));
    const r = stage.getBoundingClientRect(), m = 40;
    const z = Math.max(0.2, Math.min(2.2, Math.min((r.width - 2 * m) / (x1 - x0 || 1), (r.height - 2 * m) / (y1 - y0 || 1))));
    view.z = z; view.x = (r.width - (x1 - x0) * z) / 2 - x0 * z; view.y = (r.height - (y1 - y0) * z) / 2 - y0 * z; applyView();
  }

  /* ---- ipucu ---- */
  function hover(e) {
    const [wx, wy] = toWorld(e.clientX, e.clientY);
    const pin = pinAt(e.target, wx, wy), wh = e.target.closest && e.target.closest('.wh');
    let h = '';
    if (pin) {
      const P = byId(pin.p), p = LIB[P.type].pins[pin.i];
      const v = P._vs ? P._vs[pin.i] : 0, i = P._is ? P._is[pin.i] : 0;
      h = `<b>${esc(P.ref)}</b> · ${esc(p.n)}<br>${fx(v, 3)} V · ${si(i, 'A')} (parçaya giren)`;
      if (LIB[P.type].mcu) { const n = LIB[P.type].mcu.canon(p.n), m = LIB[P.type].mcu; if (m.cap(n)) h += `<br>mod: ${esc(D.MCU_MODES[m.cfgOf(P, n).m] || '')}`; }
    } else if (wh) {
      const w = doc.wires.find(v => v.id === wh.dataset.w);
      if (w && w._net) h = `<b>Kablo</b> · ${fx(w._net.v || 0, 3)} V` + (isFinite(w._I) ? ` · ${si(Math.abs(w._I), 'A')}` : '') + `<br><small>${w._net.pins.map(([P, i]) => esc(P.ref) + '.' + esc(LIB[P.type].pins[i].l || LIB[P.type].pins[i].n)).join(', ')}</small>`;
    }
    if (!h) { hideTip(); return; }
    const r = stage.getBoundingClientRect();
    tip.innerHTML = h; tip.style.display = 'block';
    tip.style.left = Math.min(e.clientX - r.left + 14, r.width - tip.offsetWidth - 6) + 'px'; tip.style.top = (e.clientY - r.top + 14) + 'px';
  }
  const hideTip = () => { tip.style.display = 'none'; };
  stage.addEventListener('pointerleave', hideTip);

  /* ---- bildirim ipucu ---- */
  function showToast(msg) {
    const hint = document.getElementById('dv-hint');
    if (hint) {
      if (!hint._origHtml) hint._origHtml = hint.innerHTML;
      hint.innerHTML = `<span style="color:#00e676;font-weight:600;display:inline-flex;align-items:center;gap:6px;">${esc(msg)}</span>`;
      clearTimeout(hint._to);
      hint._to = setTimeout(() => { hint.innerHTML = hint._origHtml; }, 3500);
    }
  }

  /* ---- sağ tık bağlam menüsü ---- */
  let ctxMenuEl = null;
  function hideContextMenu() {
    if (ctxMenuEl) { ctxMenuEl.remove(); ctxMenuEl = null; }
  }
  function showContextMenu(e) {
    hideContextMenu();
    const hasSel = sel.size > 0;
    const hasWireSel = !!selWire;
    const hasWires = doc.wires && doc.wires.length > 0;

    ctxMenuEl = el('div', { class: 'dv-context-menu' }, document.body);
    const mx = Math.min(e.clientX, window.innerWidth - 230);
    const my = Math.min(e.clientY, window.innerHeight - 260);
    ctxMenuEl.style.left = mx + 'px';
    ctxMenuEl.style.top = my + 'px';

    ctxMenuEl.innerHTML = `
      <div class="dv-ctx-item ${hasWires ? '' : 'disabled'}" data-act="organize-wires">
        <span class="dv-ctx-ico">⚡</span>
        <span class="dv-ctx-txt">Otomatik Kablo Düzenle</span>
        <span class="dv-ctx-hint">Auto</span>
      </div>
      <div class="dv-ctx-sep"></div>
      <div class="dv-ctx-item ${hasSel ? '' : 'disabled'}" data-act="rot">
        <span class="dv-ctx-ico">⟳</span>
        <span class="dv-ctx-txt">Döndür</span>
        <span class="dv-ctx-hint">R</span>
      </div>
      <div class="dv-ctx-item ${hasSel || hasWireSel ? '' : 'disabled'}" data-act="del">
        <span class="dv-ctx-ico">✕</span>
        <span class="dv-ctx-txt">Sil</span>
        <span class="dv-ctx-hint">Del</span>
      </div>
      <div class="dv-ctx-sep"></div>
      <div class="dv-ctx-item ${undoS.length ? '' : 'disabled'}" data-act="undo">
        <span class="dv-ctx-ico">↶</span>
        <span class="dv-ctx-txt">Geri Al</span>
        <span class="dv-ctx-hint">Ctrl+Z</span>
      </div>
      <div class="dv-ctx-item ${redoS.length ? '' : 'disabled'}" data-act="redo">
        <span class="dv-ctx-ico">↷</span>
        <span class="dv-ctx-txt">Yinele</span>
        <span class="dv-ctx-hint">Ctrl+Y</span>
      </div>
      <div class="dv-ctx-sep"></div>
      <div class="dv-ctx-item" data-act="fit">
        <span class="dv-ctx-ico">⤢</span>
        <span class="dv-ctx-txt">Devreyi Sığdır</span>
        <span class="dv-ctx-hint">F</span>
      </div>
    `;

    ctxMenuEl.addEventListener('click', ev => {
      const item = ev.target.closest('.dv-ctx-item:not(.disabled)');
      if (!item) return;
      const action = item.dataset.act;
      hideContextMenu();
      if (action) act(action);
    });

    const onDocClick = ev => {
      if (ctxMenuEl && !ctxMenuEl.contains(ev.target)) hideContextMenu();
    };
    setTimeout(() => document.addEventListener('pointerdown', onDocClick, { once: true }), 20);
  }

  /* ---- otomatik kablo düzenleme (Auto Organize Wires) ---- */
  function autoOrganizeWires() {
    if (!doc.wires.length) {
      showToast('Düzenlenecek kablo bulunamadı.');
      return;
    }
    snapshot();

    // 1. Manuel gereksiz/çakışan via noktalarını optimize et
    doc.wires.forEach(w => {
      if (w.via && w.via.length > 0) {
        const s = D.endPos(doc, w.a);
        const e = D.endPos(doc, w.b);
        if (s && e) {
          w.via = w.via.map(v => [snap(v[0]), snap(v[1])]).filter(v => {
            return (Math.abs(v[0] - s[0]) > 4 || Math.abs(v[1] - s[1]) > 4) &&
                   (Math.abs(v[0] - e[0]) > 4 || Math.abs(v[1] - e[1]) > 4);
          });
        }
      }
    });

    // 2. Paralel koridorları tespit et ve şerit ofsetlerini dağıt
    const corridors = new Map();
    doc.wires.forEach(w => {
      const s = D.endPos(doc, w.a);
      const e = D.endPos(doc, w.b);
      if (!s || !e) return;
      const partPair = (w.a.p != null && w.b.p != null)
        ? [w.a.p, w.b.p].sort().join('::')
        : null;
      const k1 = `${Math.round(s[0] / 40) * 40},${Math.round(s[1] / 40) * 40}__${Math.round(e[0] / 40) * 40},${Math.round(e[1] / 40) * 40}`;
      const k2 = `${Math.round(e[0] / 40) * 40},${Math.round(e[1] / 40) * 40}__${Math.round(s[0] / 40) * 40},${Math.round(s[1] / 40) * 40}`;
      const locKey = k1 < k2 ? k1 : k2;
      const key = partPair || locKey;

      let grp = corridors.get(key);
      if (!grp) corridors.set(key, grp = []);
      grp.push(w);
    });

    corridors.forEach(group => {
      if (group.length <= 1) {
        group[0].laneOffset = 0;
        return;
      }
      group.sort((a, b) => {
        const sa = D.endPos(doc, a.a) || [0, 0];
        const sb = D.endPos(doc, b.a) || [0, 0];
        return (sa[0] + sa[1]) - (sb[0] + sb[1]);
      });
      group.forEach((w, idx) => {
        if (idx === 0) {
          w.laneOffset = 0;
        } else {
          const mag = Math.ceil(idx / 2) * 10;
          w.laneOffset = (idx % 2 === 1) ? mag : -mag;
        }
      });
    });

    // 3. Rotaları güncelle
    doc.wires.forEach(w => {
      w._pts = D.route(E.doc.byId ? E.doc : (E.reindex(), E.doc), w);
    });

    changed();
    renderWires();
    renderOver();
    selWire = null;

    // 4. 3D görünüm varsa 3D kabloları da optimize et
    if (window.Devre3D && window.Devre3D.Wires && typeof window.Devre3D.Wires.organizeWires === 'function') {
      window.Devre3D.Wires.organizeWires();
    }

    showToast('⚡ Kablolar otomatik düzenlendi: Hat çakışmaları çözüldü.');
  }
  D.autoOrganizeWires = autoOrganizeWires;

  /* ---- klavye ---- */
  document.addEventListener('keydown', e => {
    if (/INPUT|SELECT|TEXTAREA/.test(document.activeElement && document.activeElement.tagName)) return;
    const k = e.key.toLowerCase(), c = e.ctrlKey || e.metaKey;
    if (c && k === 'z') { e.preventDefault(); e.shiftKey ? redo() : undo(); }
    else if (c && k === 'y') { e.preventDefault(); redo(); }
    else if (c && k === 'd') { e.preventDefault(); duplicate(); }
    else if (c && k === 'a') { e.preventDefault(); doc.parts.forEach(P => sel.add(P.id)); refreshSel(); }
    else if (k === 'delete' || k === 'backspace') { e.preventDefault(); delSel(); }
    else if (k === 'r' && !c) rotate();
    else if (k === 'escape') { if (wiring) { wiring = null; stage.classList.remove('wiring'); renderOver(); } else { sel.clear(); selWire = null; refreshSel(); } }
    else if (k === ' ') { e.preventDefault(); setRun(!running); }
    else if (k === 'f') fit();
  });

  function refreshSel() { doc.parts.forEach(placePart); renderWires(); renderOver(); renderIns(); }
  function rotate() {
    if (!sel.size) return; snapshot();
    sel.forEach(id => { const P = byId(id); const b = D.partBox(P), cx = b[0] + b[2] / 2, cy = b[1] + b[3] / 2; P.r = (P.r + 1) & 3; const nb = D.partBox(P); P.x = snap(cx - nb[2] / 2); P.y = snap(cy - nb[3] / 2); placePart(P); });
    changed(); renderWires(); renderOver();
  }
  function delSel() {
    if (selWire) { snapshot(); doc.wires = doc.wires.filter(w => w.id !== selWire); selWire = null; E.setDoc(doc); changed(); renderWires(); renderIns(); return; }
    if (!sel.size) return; snapshot();
    doc.parts = doc.parts.filter(P => !sel.has(P.id));
    doc.wires = doc.wires.filter(w => !(w.a.p != null && sel.has(w.a.p)) && !(w.b.p != null && sel.has(w.b.p)));
    sel.forEach(id => { if (dom[id]) { dom[id].g.remove(); dom[id].lbl.remove(); delete dom[id]; } });
    sel.clear(); E.setDoc(doc); changed(); renderWires(); renderOver(); renderIns();
  }
  function duplicate() {
    if (!sel.size) return; snapshot();
    const map = {}, nsel = new Set();
    [...sel].forEach(id => { const P = byId(id), Q = newPart(P.type, P.x + 40, P.y + 40); Q.r = P.r; Q.p = JSON.parse(JSON.stringify(P.p)); doc.parts.push(Q); map[id] = Q.id; nsel.add(Q.id); addPartDom(Q); });
    doc.wires.filter(w => w.a.p != null && w.b.p != null && map[w.a.p] && map[w.b.p]).forEach(w => doc.wires.push({ id: nid('w'), a: { p: map[w.a.p], i: w.a.i }, b: { p: map[w.b.p], i: w.b.i }, via: (w.via || []).map(v => [v[0] + 40, v[1] + 40]), c: w.c, awg: w.awg || defaultAwg }));
    sel = nsel; E.setDoc(doc); changed(); refreshSel();
  }
  function addPart(type, x, y) {
    snapshot();
    const d = LIB[type], P = newPart(type, x - d.w / 2, y - d.h / 2);
    doc.parts.push(P); E.setDoc(doc); addPartDom(P);
    sel = new Set([P.id]); selWire = null; changed(); refreshSel();
    return P;
  }

  /* ======================================================================
     PALET
     ====================================================================== */
  const palList = $('#dv-pal-list'), search = $('#dv-search');
  const thumbs = {};
  function thumb(id) {
    if (thumbs[id]) return thumbs[id];
    const d = LIB[id], P = { id: 'th-' + id, type: id, x: 0, y: 0, r: 0, p: JSON.parse(JSON.stringify(d.p || {})), st: {}, ref: d.ref };
    let s = safe(() => d.draw(P, null), '');
    s += d.pins.map(p => `<circle cx="${p.x}" cy="${p.y}" r="2" fill="#c0392b"/>`).join('');
    return thumbs[id] = `<svg viewBox="-6 -6 ${d.w + 12} ${d.h + 12}" preserveAspectRatio="xMidYMid meet">${s}</svg>`;
  }
  const norm = s => String(s || '').toLocaleLowerCase('tr-TR').replace(/[ıi̇]/g, 'i').replace(/ş/g, 's').replace(/ğ/g, 'g').replace(/ü/g, 'u').replace(/ö/g, 'o').replace(/ç/g, 'c');
  function itemHtml(id) { const d = LIB[id]; return `<div class="dv-item" data-type="${id}" title="${esc(d.n)}">${thumb(id)}<b>${esc(d.n)}</b></div>`; }
  function renderPal() {
    const q = norm(search.value.trim());
    const ids = Object.keys(LIB);
    if (q) {
      const terms = q.split(/\s+/);
      const hits = ids.filter(id => { const d = LIB[id], h = norm(id + ' ' + d.n + ' ' + (d.tags || '') + ' ' + (d.desc || '').slice(0, 120)); return terms.every(t => h.includes(t)); });
      palList.innerHTML = `<div class="dv-items">${hits.map(itemHtml).join('')}</div>`;
      $('#dv-pal-n').textContent = hits.length + ' parça bulundu';
      return;
    }
    palList.innerHTML = D.CATS.map(([c, name]) => {
      const list = ids.filter(id => LIB[id].cat === c);
      if (!list.length) return '';
      return `<details class="dv-cat" data-cat="${c}"${c === 'kart' || c === 'pasif' ? ' open' : ''}><summary><span>${esc(name)}</span><small>${list.length}</small></summary><div class="dv-items" data-fill="${c}"></div></details>`;
    }).join('');
    palList.querySelectorAll('details[open] .dv-items').forEach(fillCat);
    $('#dv-pal-n').textContent = ids.length + ' parça · ' + D.CATS.length + ' kategori';
  }
  function fillCat(box) { if (box.dataset.done) return; box.dataset.done = 1; box.innerHTML = Object.keys(LIB).filter(id => LIB[id].cat === box.dataset.fill).map(itemHtml).join(''); }
  palList.addEventListener('toggle', e => { if (e.target.open) fillCat(e.target.querySelector('.dv-items')); }, true);
  search.addEventListener('input', renderPal);
  // palet → sahne sürükleme
  let ghost = null;
  palList.addEventListener('pointerdown', e => {
    const it = e.target.closest('.dv-item'); if (!it) return;
    e.preventDefault(); ensureAudio();
    const type = it.dataset.type, sx = e.clientX, sy = e.clientY;
    let moved = false;
    const mv = ev => {
      if (!moved && Math.hypot(ev.clientX - sx, ev.clientY - sy) < 6) return;
      if (!moved) { moved = true; ghost = document.createElement('div'); ghost.className = 'dv-ghost'; const d = LIB[type]; ghost.innerHTML = thumb(type); ghost.style.width = d.w * view.z + 12 + 'px'; ghost.style.height = d.h * view.z + 12 + 'px'; document.body.appendChild(ghost); }
      ghost.style.left = ev.clientX + 'px'; ghost.style.top = ev.clientY + 'px';
    };
    const up = ev => {
      window.removeEventListener('pointermove', mv); window.removeEventListener('pointerup', up);
      if (ghost) { ghost.remove(); ghost = null; }
      const r = stage.getBoundingClientRect();
      if (moved) { if (ev.clientX > r.left && ev.clientX < r.right && ev.clientY > r.top && ev.clientY < r.bottom) { const [x, y] = toWorld(ev.clientX, ev.clientY); addPart(type, x, y); } }
      else { const [x, y] = toWorld(r.left + r.width / 2, r.top + r.height / 2); addPart(type, x + (Math.random() - 0.5) * 60, y + (Math.random() - 0.5) * 60); }
      $('#dv').classList.remove('pal-open');
    };
    window.addEventListener('pointermove', mv); window.addEventListener('pointerup', up);
  });

  /* ======================================================================
     ÖZELLİKLER PANELİ
     ====================================================================== */
  const fmtOpt = (v, u) => typeof v === 'number' && u ? si(v, u) : String(v);
  function editor(P, u, i) {
    const v = P.p[u.k], id = `f-${i}`;
    const lab = `<span>${esc(u.l)}</span>`;
    switch (u.t) {
      case 'res': {
        const list = D.SER.series(D.SER.E24, 1, 10e6);
        return `<label class="fld">${lab}<div class="res"><input type="text" id="${id}" data-k="${u.k}" data-t="res" value="${esc(si(v, 'Ω', 3).replace(' ', ''))}" list="${id}-l"><datalist id="${id}-l">${list.map(x => `<option value="${si(x, 'Ω', 3).replace(' ', '')}">`).join('')}</datalist>
          <select data-k="${u.k}" data-t="ser" title="Standart seri">${['E12', 'E24', 'E96'].map(s => `<option>${s}</option>`).join('')}</select></div></label>`;
      }
      case 'val': {
        const list = u.o || [];
        return `<label class="fld">${lab}<input type="text" id="${id}" data-k="${u.k}" data-t="val" data-u="${u.u || ''}" value="${esc(si(v, u.u || '', 3))}" list="${id}-l"><datalist id="${id}-l">${list.map(x => `<option value="${esc(si(x, u.u || '', 3))}">`).join('')}</datalist></label>`;
      }
      case 'sel': return `<label class="fld">${lab}<select data-k="${u.k}" data-t="sel">${u.o.map((o, j) => { const ov = Array.isArray(o) ? o[0] : o, ol = Array.isArray(o) ? o[1] : fmtOpt(o, u.u); return `<option value="${j}"${String(ov) === String(v) ? ' selected' : ''}>${esc(ol)}</option>`; }).join('')}</select></label>`;
      case 'num': return `<label class="fld">${lab}<input type="number" data-k="${u.k}" data-t="num" value="${v}" ${u.min != null ? `min="${u.min}"` : ''} ${u.max != null ? `max="${u.max}"` : ''} step="${u.step || 'any'}"></label>`;
      case 'rng': return `<label class="fld">${lab}<div class="rng"><input type="range" data-k="${u.k}" data-t="rng" min="${u.min}" max="${u.max}" step="${u.step || 1}" value="${v}"><output>${fx(+v, 2)} ${esc(u.u || '')}</output></div></label>`;
      case 'tog': return `<label class="fld">${lab}<span class="tog"><input type="checkbox" data-k="${u.k}" data-t="tog"${v ? ' checked' : ''}> ${v ? 'evet' : 'hayır'}</span></label>`;
      case 'txt': return `<label class="fld">${lab}<input type="text" data-k="${u.k}" data-t="txt" value="${esc(v)}"></label>`;
    }
    return '';
  }
  let insFor = null;
  function renderIns() {
    const P = sel.size === 1 ? byId([...sel][0]) : null;
    insFor = P ? P.id : selWire ? 'w:' + selWire : sel.size ? 'multi' : null;
    if (P) return renderPartIns(P);
    if (selWire) return renderWireIns(doc.wires.find(w => w.id === selWire));
    if (sel.size > 1) { insBody.innerHTML = `<div class="ins-sec"><h3>Seçim</h3><p class="help">${sel.size} parça seçili. <kbd>R</kbd> döndürür, <kbd>Del</kbd> siler, <kbd>Ctrl+D</kbd> çoğaltır. Sürükleyerek birlikte taşıyabilirsiniz.</p></div>`; return; }
    renderHome();
  }
  function renderHome() {
    insBody.innerHTML = `<div class="ins-sec"><h3>Devre</h3><table class="kv" id="ins-live"></table></div>
      <div class="ins-sec"><h3>Uyarılar</h3><ul class="ins-warn" id="ins-w"></ul></div>
      <div class="ins-sec"><h3>Nasıl kullanılır</h3><div class="help"><ol>
        <li>Soldaki listeden parçayı sahneye <b>sürükleyin</b> (ya da tıklayın). Arama kutusuna “esp32”, “motor”, “step”, “bldc”, “röle”, “hx711” yazabilirsiniz.</li>
        <li><b>Kablo:</b> bir pin ucuna tıklayın, istediğiniz kadar boş noktaya tıklayarak kıvrım verin, hedef pine (ya da başka bir kabloya) tıklayın. Pinden pine sürükleyerek de bağlayabilirsiniz. <kbd>Esc</kbd> iptal eder.</li>
        <li>Parçayı seçince sağda <b>değerleri</b> (direnç, kapasite, tolerans, gerilim…) değiştirin. Kartlarda her pine bir davranış seçin veya sağdaki <b>Kod Editörü</b> sekmesinden doğrudan Arduino C++ kodu yükleyin!</li>
        <li>Kablolara tıklayarak <b>AWG kablo kalınlığını</b> (14-30 AWG) ayarlayın; aşırı akımda kablonun ısındığını ve voltaj düşümünü görün.</li>
        <li>Simülasyon sürekli çalışır: kabloların üzerinde <b>anlık gerilim ve akım</b>, sarı noktalar akım yönünü gösterir. Pinin üzerine gelince değerler görünür.</li>
        <li>Motorlar, servolar ve pervaneler gerilim/akım ve PWM sinyallerine göre <b>canlı olarak döner</b>.</li>
      </ol><p><kbd>R</kbd> döndür · <kbd>Del</kbd> sil · <kbd>Ctrl+Z</kbd> geri al · <kbd>Ctrl+D</kbd> çoğalt · <kbd>Boşluk</kbd> durdur · <kbd>F</kbd> sığdır · <kbd>Shift</kbd>+sürükle çoklu seçim</p></div></div>
      <div class="ins-sec"><h3>Örnek devreler</h3><div class="ex-list">${EXAMPLES.map((x, i) => `<button type="button" data-ex="${i}"><b>${esc(x.n)}</b>${esc(x.d)}</button>`).join('')}</div></div>`;
    liveIns();
  }
  function renderWireIns(w) {
    if (!w) return renderHome();
    const awg = w.awg || defaultAwg;
    const info = AWG_TABLE[awg] || AWG_TABLE[22];
    const I = isFinite(w._I) ? Math.abs(w._I) : 0;
    const isHot = I > info.amp;

    const awgButtons = Object.keys(AWG_TABLE).map(k => {
      const inf = AWG_TABLE[k];
      return `<button type="button" class="btn-awg ${+k === awg ? 'on' : ''}" data-awg="${k}" title="Ø ${inf.diam} mm · Güvenli: ${inf.amp} A">AWG ${k} <small>(${inf.amp}A)</small></button>`;
    }).join('');

    insBody.innerHTML = `<div class="ins-sec"><div class="ins-title"><h2>Kablo · AWG ${awg}</h2></div>
      <div class="ins-acts"><button class="btn-ico" data-act="del" type="button">✕ Kabloyu sil</button></div></div>
      ${isHot ? `<div class="ins-sec"><div class="ins-warn-box danger">⚠ <b>Aşırı Akım Tehlikesi!</b><br>Kablodan geçen akım (<b>${si(I, 'A')}</b>), AWG ${awg} için güvenli sınır olan <b>${info.amp} A</b> değerini aştı! Kablo aşırı ısınıyor. Daha kalın bir kablo (düşük AWG) seçin.</div></div>` : ''}
      <div class="ins-sec"><h3>Kablo Kesiti (AWG)</h3><div class="awg-swatches">${awgButtons}</div></div>
      <div class="ins-sec"><h3>Renk</h3><div class="swatches">${WCOL.map(c => `<button type="button" data-col="${c}" style="background:${c}" class="${wireColor(w) === c ? 'on' : ''}" aria-label="${c}"></button>`).join('')}</div></div>
      <div class="ins-sec"><h3>Fiziksel & Elektriksel Değerler</h3><table class="kv" id="ins-live"></table></div>`;

    if (awgSelect) awgSelect.value = String(awg);
    liveIns();
  }
  function renderPartIns(P) {
    const d = LIB[P.type];
    const ui = (d.ui || []).map((u, i) => (u.show && !safe(() => u.show(P), true)) ? '' : editor(P, u, i)).join('');
    insBody.innerHTML = `<div class="ins-sec"><div class="ins-title"><input type="text" id="ins-ref" value="${esc(P.ref)}" title="Etiket"><h2>${esc(d.n)}</h2></div>
        ${d.desc ? `<p class="ins-desc">${esc(d.desc)}</p>` : ''}
        <div class="ins-acts"><button class="btn-ico" data-act="rot" type="button">⟳ Döndür</button><button class="btn-ico" data-act="dup" type="button">⧉ Çoğalt</button><button class="btn-ico" data-act="del" type="button">✕ Sil</button>${d.click ? `<button class="btn-ico" data-act="click" type="button">☝ ${d.hold ? 'Bas' : 'Değiştir'}</button>` : ''}</div></div>
      ${ui ? `<div class="ins-sec"><h3>Ayarlar</h3><div id="ins-ui">${ui}</div></div>` : ''}
      <div class="ins-sec"><h3>Uyarılar</h3><ul class="ins-warn" id="ins-w"></ul></div>
      <div class="ins-sec"><h3>Canlı değerler</h3><table class="kv" id="ins-live"></table></div>
      ${d.mcu ? `<div class="ins-sec"><h3>Pin davranışları (program yerine)</h3><label class="mcu-opt"><input type="checkbox" id="mcu-all"${showAllPins ? ' checked' : ''}> Tüm pinleri göster (yalnız bağlı olanlar yerine)</label><div id="ins-mcu"></div></div>` : ''}
      <div class="ins-sec"><h3>Pinler</h3><table class="pins-t" id="ins-pins"></table></div>`;
    if (d.mcu) renderMcu(P);
    liveIns();
  }
  let showAllPins = false;
  function renderMcu(P) {
    const d = LIB[P.type], m = d.mcu, box = $('#ins-mcu'); if (!box) return;
    const conn = n => { const i = d.pins.findIndex(p => m.canon(p.n) === n); return i >= 0 && P._net && P._net[i] && P._net[i].conn; };
    let names = m.ios.slice().concat(m.extraPins || []);
    if (!showAllPins) names = names.filter(n => conn(n) || P.p.cfg[n]);
    names.sort((a, b) => (conn(b) ? 1 : 0) - (conn(a) ? 1 : 0));
    if (!names.length) { box.innerHTML = '<p class="help">Henüz bağlı pin yok. Bir pine kablo bağlayınca burada davranışını seçebilirsiniz (LED → yanıp sönme, buton → pull-up giriş, servo → servo sinyali otomatik seçilir).</p>'; return; }
    const ios = m.ios.concat(m.extraPins || []);
    box.innerHTML = `<table class="pins-t"><tr><th>Pin</th><th>Davranış</th><th>Durum</th></tr>${names.map(n => {
      const c = m.cfgOf(P, n), modes = m.modes(n), pl = (D.MCU_MPAR[c.m] || []);
      const lbl = (d.pins.find(p => m.canon(p.n) === n) || {}).l || n;
      const pp = pl.map(q => {
        const val = c[q.k] != null && c[q.k] !== '' ? c[q.k] : (q.k === 'f' && c.m === 'pwm' ? m.pwmf : q.k === 'th' ? Math.round((Math.pow(2, m.bits) - 1) / 2) : q.k === 'v' ? Math.min(q.d, m.vnom) : q.d);
        if (q.t === 'pin') return `${esc(q.l)} <select data-pn="${n}" data-pk="${q.k}">${ios.filter(x => x !== n && (!q.adc || m.cap(x).adc)).map(x => `<option${x === val ? ' selected' : ''}>${x}</option>`).join('')}</select>`;
        if (q.t === 'tog') return `<label><input type="checkbox" data-pn="${n}" data-pk="${q.k}"${val ? ' checked' : ''}> ${esc(q.l)}</label>`;
        if (q.t === 'rng') return `${esc(q.l)} <input type="range" data-pn="${n}" data-pk="${q.k}" min="${q.min}" max="${q.k === 'v' ? m.vnom : q.max}" step="${q.step}" value="${val}"> <output>${fx(+val, 2)}${q.u ? ' ' + q.u : ''}</output>`;
        return `${esc(q.l)} <input type="number" data-pn="${n}" data-pk="${q.k}" min="${q.min}" max="${q.max}" step="${q.step}" value="${val}">${q.u ? ' ' + q.u : ''}`;
      }).join(' ');
      return `<tr><td class="n">${conn(n) ? '<i>●</i> ' : ''}${esc(lbl)}${lbl !== n ? `<br><small>${esc(n)}</small>` : ''}</td><td><select data-pm="${n}">${modes.map(x => `<option value="${x}"${x === c.m ? ' selected' : ''}>${esc(D.MCU_MODES[x])}</option>`).join('')}</select>${pp ? `<div class="pp">${pp}</div>` : ''}</td><td class="st" data-ps="${n}"></td></tr>`;
    }).join('')}</table>`;
  }
  // panel olayları
  ins.addEventListener('input', e => {
    if (e.target.closest('#dv-pane-code')) return;
    const t = e.target, P = sel.size === 1 ? byId([...sel][0]) : null;
    if (t.id === 'ins-ref' && P) { P.ref = t.value.slice(0, 12); placePart(P); saveSoon(); return; }
    if (!P) return;
    if (t.dataset.t === 'rng') {
      const u = (LIB[P.type].ui || []).find(x => x.k === t.dataset.k);
      if (!rngSnap) { snapshot(); rngSnap = true; }
      P.p[t.dataset.k] = +t.value; t.nextElementSibling.textContent = fx(+t.value, 2) + ' ' + (u.u || '');
      redrawPart(P, true); placePart(P); changed(!u.live); return;
    }
    if (t.dataset.pk && t.type === 'range') {
      const n = t.dataset.pn; P.p.cfg[n] = Object.assign({}, P.p.cfg[n] || { m: 'in' }, { [t.dataset.pk]: +t.value });
      t.nextElementSibling.textContent = fx(+t.value, 2) + (t.dataset.pk === 'a' ? ' °' : t.dataset.pk === 'v' ? ' V' : t.dataset.pk === 'd' ? ' %' : '');
      saveSoon(); return;
    }
  });
  let rngSnap = false;
  ins.addEventListener('change', e => {
    if (e.target.closest('#dv-pane-code')) return;
    const t = e.target, P = sel.size === 1 ? byId([...sel][0]) : null;
    rngSnap = false;
    if (t.id === 'mcu-all') { showAllPins = t.checked; if (P) renderMcu(P); return; }
    if (!P) return;
    const d = LIB[P.type];
    if (t.dataset.pm) { snapshot(); const n = t.dataset.pm; P.p.cfg[n] = { m: t.value }; renderMcu(P); changed(); return; }
    if (t.dataset.pk && t.type !== 'range') {
      snapshot(); const n = t.dataset.pn, k = t.dataset.pk;
      P.p.cfg[n] = Object.assign({}, P.p.cfg[n] || { m: 'in' }, { [k]: t.type === 'checkbox' ? t.checked : t.tagName === 'SELECT' ? t.value : +t.value });
      changed(); return;
    }
    const k = t.dataset.k; if (!k) return;
    const u = (d.ui || []).find(x => x.k === k);
    if (t.dataset.t === 'ser') {   // seri seçimi: değeri en yakın standart değere yuvarla
      const S = D.SER[t.value], v = P.p[k], dd = Math.floor(Math.log10(v)), m = v / Math.pow(10, dd);
      let best = S[0]; S.forEach(x => { if (Math.abs(Math.log(x / m)) < Math.abs(Math.log(best / m))) best = x; });
      snapshot(); P.p[k] = +(best * Math.pow(10, dd)).toPrecision(3); renderIns(); redrawPart(P, true); placePart(P); changed(); return;
    }
    let val;
    if (t.dataset.t === 'res' || t.dataset.t === 'val') { val = D.parseVal(t.value); if (!(val > 0)) { t.value = si(P.p[k], u.u || (t.dataset.t === 'res' ? 'Ω' : ''), 3); return; } }
    else if (t.dataset.t === 'sel') { const o = u.o[+t.value]; val = Array.isArray(o) ? o[0] : o; }
    else if (t.dataset.t === 'num') { val = +t.value; if (!isFinite(val)) return; }
    else if (t.dataset.t === 'tog') val = t.checked;
    else if (t.dataset.t === 'txt') val = t.value;
    else if (t.dataset.t === 'rng') return;
    snapshot(); P.p[k] = val;
    redrawPart(P, true); placePart(P); changed(!u.live);
    if (t.dataset.t !== 'rng') renderIns();
  });
  ins.addEventListener('click', e => {
    if (e.target.closest('#dv-rtabs') || e.target.closest('#dv-pane-code')) return;
    const btnAwg = e.target.closest('[data-awg]');
    if (btnAwg && selWire) {
      snapshot();
      const w = doc.wires.find(x => x.id === selWire);
      if (w) {
        w.awg = +btnAwg.dataset.awg;
        defaultAwg = w.awg;
        if (awgSelect) awgSelect.value = String(defaultAwg);
        renderWires();
        renderWireIns(w);
        saveSoon();
      }
      return;
    }
    const b = e.target.closest('[data-col]');
    if (b && selWire) { snapshot(); const w = doc.wires.find(x => x.id === selWire); w.c = b.dataset.col; renderWires(); renderWireIns(w); saveSoon(); return; }
    const ex = e.target.closest('[data-ex]'); if (ex) { loadExample(+ex.dataset.ex); return; }
    const a = e.target.closest('[data-act]'); if (!a) return;
    const P = sel.size === 1 ? byId([...sel][0]) : null;
    if (a.dataset.act === 'dup') duplicate();
    else if (a.dataset.act === 'click' && P) { const d = LIB[P.type]; if (d.hold) { d.click(P, true); setTimeout(() => { d.click(P, false); redrawPart(P, true); }, 400); } else { snapshot(); d.click(P); placePart(P); changed(false); renderIns(); } redrawPart(P, true); }
  });
  function kvRows(rows) { return rows.filter(Boolean).map(r => `<tr><td>${esc(r[0])}</td><td>${r[1]}</td></tr>`).join(''); }
  function liveIns() {
    const live = $('#ins-live'), wl = $('#ins-w');
    const P = sel.size === 1 ? byId([...sel][0]) : null;
    if (P && P._S) {
      const d = LIB[P.type];
      if (live && d.info) live.innerHTML = kvRows(safe(() => d.info(P, P._S), []).map(r => [r[0], String(r[1])]));
      if (wl) { const w = P._err ? ['Model hatası: ' + P._err] : safe(() => (d.warn ? d.warn(P, P._S) : []), []); wl.innerHTML = w.length ? w.map(x => `<li>${esc(x)}</li>`).join('') : '<li style="border-color:var(--ok);background:none">Sorun yok.</li>'; }
      const pt = $('#ins-pins');
      if (pt) pt.innerHTML = '<tr><th>Pin</th><th>Gerilim</th><th>Akım (giren)</th></tr>' + d.pins.map((p, i) => `<tr><td class="n">${P._net && P._net[i] && P._net[i].conn ? '<i>●</i> ' : ''}${esc(p.n)}</td><td>${fx(P._vs[i], 3)} V</td><td>${si(P._is[i], 'A')}</td></tr>`).join('');
      if (d.mcu) document.querySelectorAll('[data-ps]').forEach(c => { c.innerHTML = safe(() => d.mcu.state(P, c.dataset.ps, P._S)); });
      return;
    }
    if (selWire && live) {
      const w = doc.wires.find(x => x.id === selWire);
      if (w && w._net) {
        const awg = w.awg || defaultAwg;
        const info = AWG_TABLE[awg] || AWG_TABLE[22];
        const lenPx = D.pathLen(w._pts || []);
        const lenMm = lenPx * 0.254;
        const lenM = lenMm / 1000;
        const Rwire = lenM * info.rPerM;
        const I = isFinite(w._I) ? Math.abs(w._I) : 0;
        const vDrop = I * Rwire;
        const pLoss = I * I * Rwire;
        const loadPct = info.amp > 0 ? (I / info.amp * 100) : 0;
        live.innerHTML = kvRows([
          ['Kablo kesiti', `AWG ${awg} (Ø ${info.diam} mm · ${info.area} mm²)`],
          ['Kablo boyu', lenMm >= 1000 ? `${fx(lenM, 2)} m (${fx(lenMm, 0)} mm)` : `${fx(lenMm, 1)} mm`],
          ['Kablo direnci', `${fx(Rwire * 1000, 2)} mΩ (${fx(info.rPerM * 1000, 1)} mΩ/m)`],
          ['Kapasite sınırı', `${info.amp} A (sürekli)`],
          ['Kablodaki akım', isFinite(w._I) ? `${si(I, 'A')} <span class="${I > info.amp ? 'bad' : 'ok'}">(${fx(loadPct, 1)}% yük)</span>` : '— (döngü içinde)'],
          ['Ağ gerilimi', `${fx(w._net.v || 0, 3)} V`],
          ['Gerilim düşümü', `${fx(vDrop * 1000, 2)} mV`],
          ['Güç kaybı (I²R)', si(pLoss, 'W')],
          ['Bağlı pinler', w._net.pins.map(([Q, i]) => esc(Q.ref) + '.' + esc(LIB[Q.type].pins[i].n)).join('<br>') || '—']
        ]);
        return;
      }
    }
    if (live) live.innerHTML = kvRows([['Parça / kablo', doc.parts.length + ' / ' + doc.wires.length], ['Düğüm sayısı', E.C ? E.C.N - 1 : 0], ['Simülasyon zamanı', fx(E.t, 3) + ' s'], ['Zaman adımı', si(E.dt, 's')], ['Hız', fx(rate * 100, 0) + ' % gerçek zaman']]);
    if (wl) { const w = lastWarn; wl.innerHTML = w.length ? w.map(x => `<li>${x.P ? '<b>' + esc(x.P.ref) + ':</b> ' : ''}${esc(x.t)}</li>`).join('') : '<li style="border-color:var(--ok);background:none">Sorun yok.</li>'; }
  }

  /* ======================================================================
     ARAÇ ÇUBUĞU
     ====================================================================== */
  function setRun(on) {
    running = on;
    const b = document.querySelector('[data-act="run"]');
    if (b) {
      b.classList.toggle('on', on);
      b.textContent = on ? '❚❚ Durdur' : '▶ Başlat';
    }
    last = performance.now();
    simDebt = 0;
    const statusTxt = $('#code-status-txt');
    const codeBadge = $('#dv-code-badge');
    if (statusTxt && interp) {
      if (!on && interp.running) {
        statusTxt.textContent = '❚❚ Simülasyon duraklatıldı (Kod beklemede)';
        if (codeBadge) codeBadge.className = 'dv-code-badge';
      } else if (on && interp.running) {
        statusTxt.textContent = `▶ Çalışıyor · ${interp.boardPart ? interp.boardPart.ref : 'Kart'}`;
        if (codeBadge) codeBadge.className = 'dv-code-badge running';
      }
    }
  }
  $('#dv-tb').addEventListener('click', e => {
    const a = e.target.closest('[data-act]'); if (!a) return; act(a.dataset.act);
  });
  document.querySelector('.dv-zoom').addEventListener('click', e => { const a = e.target.closest('[data-act]'); if (a) act(a.dataset.act); });
  function act(k) {
    const r = stage.getBoundingClientRect();
    switch (k) {
      case 'run': setRun(!running); break;
      case 'reset':
        if (interp) interp.stop();
        doc.parts.forEach(P => { const keep = P.st.dmg ? { dmg: P.st.dmg, why: P.st.why, pdmg: P.st.pdmg, rdmg: P.st.rdmg } : {}; P.st = keep; });
        E.t = 0; E.lastV = null; dirty = true;
        break;
      case 'fix': doc.parts.forEach(P => { if (!P.st) return; delete P.st.dmg; delete P.st.why; P.st.pdmg = {}; P.st.rdmg = {}; P.st.h = 0; P.st.heat = 0; P.st.ov = 0; P.st.hot = false; P._err = null; redrawPart(P, true); placePart(P); }); dirty = true; break;
      case 'organize-wires': autoOrganizeWires(); break;
      case 'undo': undo(); break;
      case 'redo': redo(); break;
      case 'rot': rotate(); break;
      case 'del': delSel(); break;
      case 'zin': zoomAt(r.left + r.width / 2, r.top + r.height / 2, 1.25); break;
      case 'zout': zoomAt(r.left + r.width / 2, r.top + r.height / 2, 0.8); break;
      case 'fit': fit(); break;
      case 'new': if (!doc.parts.length || confirmNew()) { snapshot(); load({ parts: [], wires: [] }); renderIns(); } break;
      case 'save': {
        const b = new Blob([JSON.stringify(JSON.parse(serial()), null, 1)], { type: 'application/json' });
        const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = 'devre.json'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); break;
      }
      case 'open': $('#dv-file').click(); break;
      case 'pal': $('#dv').classList.toggle('pal-open'); $('#dv').classList.remove('ins-open'); break;
      case 'ins': $('#dv').classList.toggle('ins-open'); $('#dv').classList.remove('pal-open'); break;
      case 'code': {
        const dv = $('#dv');
        const is3D = dv.classList.contains('mode-3d') || (window.Devre3D && window.Devre3D.active);
        if (is3D) {
          const isOpen = dv.classList.contains('code-open') && activeTab === 'code';
          if (isOpen) {
            dv.classList.remove('code-open');
            dv.classList.remove('ins-open');
            const b = $('#dv-btn-code'); if (b) b.classList.remove('on');
          } else {
            dv.classList.add('code-open');
            dv.classList.add('ins-open');
            dv.classList.remove('pal-open');
            const b = $('#dv-btn-code'); if (b) b.classList.add('on');
            setTab('code');
          }
          if (window.Devre3D && typeof window.Devre3D.onResize === 'function') {
            setTimeout(() => {
              window.Devre3D.onResize();
              window.Devre3D.fitCircuit();
            }, 240);
          }
        } else {
          const isOpen = dv.classList.contains('code-open') && activeTab === 'code';
          if (isOpen) {
            setTab('ins');
            dv.classList.remove('code-open');
            const b = $('#dv-btn-code'); if (b) b.classList.remove('on');
          } else {
            dv.classList.add('code-open');
            dv.classList.add('ins-open');
            dv.classList.remove('pal-open');
            const b = $('#dv-btn-code'); if (b) b.classList.add('on');
            setTab('code');
          }
        }
        break;
      }
    }
  }
  const confirmNew = () => window.confirm('Mevcut devre silinsin mi? (Geri al ile dönebilirsiniz.)');
  $('#dv-file').addEventListener('change', e => {
    const f = e.target.files[0]; if (!f) return;
    f.text().then(t => { try { snapshot(); load(t); fit(); renderIns(); } catch (err) { alertMsg('Dosya okunamadı: ' + err.message); } });
    e.target.value = '';
  });
  const alertMsg = m => { tip.innerHTML = esc(m); tip.style.display = 'block'; tip.style.left = '20px'; tip.style.top = '20px'; setTimeout(hideTip, 3000); };
  $('#dv-speed').addEventListener('change', e => { speed = +e.target.value; });
  $('#dv-dt').addEventListener('change', e => { E.dtMode = e.target.value; E.autoDt(); });
  $('#dv-lbl').addEventListener('change', e => { showLbl = e.target.checked; liveLabels(); });
  $('#dv-dots').addEventListener('change', e => { showDots = e.target.checked; });
  $('#dv-snd').addEventListener('change', e => { sound = e.target.checked; if (!sound) stopSounds(); });
  if (awgSelect) {
    awgSelect.addEventListener('change', e => {
      defaultAwg = +e.target.value;
      if (selWire) {
        snapshot();
        const w = doc.wires.find(x => x.id === selWire);
        if (w) {
          w.awg = defaultAwg;
          renderWires();
          renderWireIns(w);
          saveSoon();
        }
      }
    });
  }
  $('#dv-ex').addEventListener('change', e => { if (e.target.value !== '') loadExample(+e.target.value); e.target.value = ''; });
  $('#dv-status').addEventListener('click', e => { if (e.target.closest('.w-btn')) $('#dv-warn').classList.toggle('open'); });
  $('#dv-warn').addEventListener('click', e => { const r = e.target.closest('[data-pid]'); if (!r) return; sel = new Set([r.dataset.pid]); selWire = null; refreshSel(); $('#dv').classList.add('ins-open'); });

  /* ======================================================================
     SES (WebAudio)
     ====================================================================== */
  let actx = null; const voices = {};
  function ensureAudio() { if (actx || !window.AudioContext && !window.webkitAudioContext) return; try { actx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { actx = null; } }
  function stopSounds() { for (const id in voices) { try { voices[id].o.stop(); } catch (e) { } delete voices[id]; } }
  function updateSound() {
    if (!actx) return;
    const want = {};
    if (sound && running) doc.parts.forEach(P => { const d = LIB[P.type]; if (!d.sound || !P._S) return; const s = safe(() => d.sound(P, P._S), null); if (s && s.f > 20) want[P.id] = s; });
    for (const id in voices) if (!want[id]) { const v = voices[id]; v.g.gain.setTargetAtTime(0, actx.currentTime, 0.02); setTimeout(() => { try { v.o.stop(); } catch (e) { } }, 120); delete voices[id]; }
    for (const id in want) {
      const s = want[id]; let v = voices[id];
      if (!v) { const o = actx.createOscillator(), g = actx.createGain(); o.type = 'square'; g.gain.value = 0; o.connect(g); g.connect(actx.destination); o.start(); v = voices[id] = { o, g }; }
      v.o.frequency.setTargetAtTime(Math.min(8000, s.f * Math.max(0.05, Math.min(1, speed)) ** 0), actx.currentTime, 0.01);
      v.g.gain.setTargetAtTime(0.05 * (s.g || 0.5), actx.currentTime, 0.02);
    }
  }

  /* ======================================================================
     SİMÜLASYON DÖNGÜSÜ
     ====================================================================== */
  let dirty = true, last = performance.now(), simDebt = 0, rate = 1, fr = 0, lastWarn = [], pendingAuto = false;
  let rateAcc = { sim: 0, real: 0 };
  function compile() {
    E.setDoc(doc);
    E.compile();
    if (applyAuto()) E.compile();
    pinConnMarks();
    dirty = false;
  }
  // yeni bağlanan kart pinlerine akıllı varsayılan mod
  function applyAuto() {
    let ch = false;
    doc.parts.forEach(P => {
      const d = LIB[P.type]; if (!d.mcu || !d.auto) return;
      d.pins.forEach((p, i) => {
        const n = d.mcu.canon(p.n); if (!d.mcu.cap(n) || P.p.cfg[n]) return;
        const peers = (P._peers || {})[i] || []; if (!peers.length) return;
        const c = d.auto(P, n, peers); if (c) { P.p.cfg[n] = c; ch = true; }
      });
    });
    if (ch) { saveSoon(); if (sel.size === 1) { const P = byId([...sel][0]); if (P && LIB[P.type].mcu) renderMcu(P); } }
    return ch;
  }
  function frame(now) {
    const dtReal = Math.min(0.1, (now - last) / 1000); last = now; fr++;
    try {
      if (dirty) compile();
      if (interp && interp.running) {
        interp.step(E.t, dtReal);
      }
      if (running && E.C) {
        simDebt += dtReal * speed;
        const t0 = performance.now(), need = Math.floor(simDebt / E.dt);
        const stride = Math.max(1, Math.floor(need / 160));
        let n = 0;
        while (n < need && performance.now() - t0 < 14) {
          for (let k = 0; k < 8 && n < need; k++, n++) { E.step(); if (n % stride === 0) E.sample(); }
        }
        simDebt -= n * E.dt;
        if (simDebt > E.dt * 4) simDebt = 0;     // yetişemiyorsa borcu sil (ağır çekim)
        rateAcc.sim += n * E.dt; rateAcc.real += dtReal;
        if (rateAcc.real > 0.5) { rate = speed > 0 ? rateAcc.sim / rateAcc.real / speed : 0; rateAcc = { sim: 0, real: 0 }; }
        if (n) E.flush();
      } else if (E.C && fr % 10 === 0) E.flush();
      // dinamik çizimler
      if (fr % 2 === 0) doc.parts.forEach(P => { const d = LIB[P.type]; if (d.dyn || d.draw.length > 1) redrawPart(P); });
      liveWires(dtReal);
      if (fr % 6 === 0) liveLabels();
      if (fr % 15 === 0) { liveIns(); status(); updateSound(); }
      if (fr % 30 === 0) warnings();
    } catch (err) { console.error(err); }
    requestAnimationFrame(frame);
  }
  function status() {
    const st = $('#dv-status');
    const nW = lastWarn.length;
    st.innerHTML = `<span>t = <b>${fx(E.t, 3)} s</b></span><span>adım <b>${si(E.dt, 's')}</b></span><span>hız <b>${fx(Math.min(rate, 9.99) * 100, 0)} %</b> ${rate < 0.95 && running ? '(ağır çekim: devre karmaşık)' : ''}</span><span>${doc.parts.length} parça · ${doc.wires.length} kablo · ${E.C ? E.C.N - 1 : 0} bilinmeyen</span><button class="w-btn${nW ? ' has' : ''}" type="button">⚠ ${nW} uyarı</button>`;
  }
  function warnings() {
    lastWarn = E.warnings();
    const box = $('#dv-warn');
    box.innerHTML = lastWarn.map(w => `<div${w.P ? ` data-pid="${w.P.id}"` : ''}>${w.P ? `<b>${esc(w.P.ref)}</b>` : ''}${esc(w.t)}</div>`).join('') || '<div>Uyarı yok.</div>';
    doc.parts.forEach(P => { const o = dom[P.id]; if (o) o.g.classList.toggle('err', !!(P.st && P.st.dmg) || !!P._err); });
  }

  /* ======================================================================
     ÖRNEK DEVRELER (pin adlarıyla tanımlı)
     ====================================================================== */
  const EXAMPLES = [
    { n: 'ESP32-S3 + HX711 Tartı & Servo (220V/12V)', d: '220 V AC → 12 V adaptör → Çift L7805 regülatör (ESP32-S3 ve 2A cam sigorta + INA219 üzerinden Servo); 330 Ω Wheatstone köprüsü (2 direnç + 2 strain gauge).',
      codeExample: 'esp32_hx711_servo',
      parts: [
        ['AC', 'sebeke', 20, 40],
        ['AD', 'adaptor-12v', 160, 50],
        ['RG1', 'l7805', 340, 20],
        ['RG2', 'l7805', 340, 140],
        ['F1', 'sigorta', 460, 150, { I: 2, t: 'cam' }],
        ['INA', 'ina219', 580, 120],
        ['SRV', 'servo', 760, 120],
        ['ESP', 'esp32-s3', 440, 260],
        ['HX', 'hx711', 220, 360],
        ['R1', 'direnc', 40, 280, { R: 330 }],
        ['R2', 'direnc', 40, 360, { R: 330 }, 2],
        ['SG1', 'strain-gauge', 40, 460, { R0: 330, strain: 450 }],
        ['SG2', 'strain-gauge', 40, 540, { R0: 330, strain: -450 }, 2]
      ],
      wires: [
        ['AC.L (faz)', 'AD.AC L'],
        ['AC.N (nötr)', 'AD.AC N'],
        ['AD.+Vo', 'RG1.IN (giriş)'],
        ['AD.−Vo', 'RG1.GND'],
        ['AD.+Vo', 'RG2.IN (giriş)'],
        ['AD.−Vo', 'RG2.GND'],
        ['RG1.OUT (çıkış)', 'ESP.5V'],
        ['RG1.GND', 'ESP.GND'],
        ['RG2.OUT (çıkış)', 'F1.1'],
        ['F1.2', 'INA.VIN+'],
        ['INA.VIN−', 'SRV.+V (kırmızı)'],
        ['RG2.GND', 'SRV.GND (kahverengi)'],
        ['SRV.GND (kahverengi)', 'INA.GND'],
        ['ESP.3V3', 'INA.VCC'],
        ['ESP.IO8', 'INA.SDA'],
        ['ESP.IO9', 'INA.SCL'],
        ['ESP.IO18', 'SRV.Sinyal (turuncu)'],
        ['ESP.GND', 'RG2.GND'],
        ['ESP.3V3', 'HX.VCC'],
        ['ESP.GND', 'HX.GND'],
        ['ESP.IO4', 'HX.DT'],
        ['ESP.IO5', 'HX.SCK'],
        ['HX.E+', 'R1.1'],
        ['R1.1', 'SG1.1'],
        ['HX.E−', 'R2.2', [[10, 382], [10, 370]]],
        ['R2.2', 'SG2.2', [[10, 370], [10, 560]]],
        ['R1.2', 'R2.1'],
        ['R1.2', 'HX.A−'],
        ['SG1.2', 'SG2.1'],
        ['SG1.2', 'HX.A+']
      ]
    },
    { n: 'LED + direnç + 9 V pil', d: 'Ohm yasası: R = (9 − 1,9) / 15 mA ≈ 470 Ω.', parts: [['B', 'pil-9v', 40, 60], ['R', 'direnc', 180, 40, { R: 470 }], ['L', 'led', 320, 60], ['V', 'voltmetre', 420, 20]],
      wires: [['B.+', 'R.1'], ['R.2', 'L.A (anot, uzun)'], ['L.K (katot, kısa)', 'B.−'], ['V.+ (V/Ω)', 'L.A (anot, uzun)'], ['V.COM', 'L.K (katot, kısa)']] },
    { n: 'Arduino Uno · Blink', d: 'D13 → 220 Ω → LED. Pin davranışı: yanıp sönme 1 Hz.', codeExample: 'blink', parts: [['U', 'arduino-uno', 40, 120, { cfg: { D13: { m: 'blink', f: 1 } } }], ['R', 'direnc', 380, 20, { R: 220 }], ['L', 'led', 500, 30]],
      wires: [['U.D13', 'R.1'], ['R.2', 'L.A (anot, uzun)'], ['L.K (katot, kısa)', 'U.GND']] },
    { n: 'DC Motor + Transistör Hız Kontrolü', d: '12 V lab kaynağı, IRLZ44N MOSFET, 1N4007 serbest geçiş diyotu ve Uno PWM çıkışı.',
      codeExample: 'dc_pwm',
      parts: [['U', 'arduino-uno', 20, 180, { cfg: { D9: { m: 'pwm', d: 70 } } }], ['PS', 'lab-guc', 360, 20, { V: 12, I: 3 }], ['RG', 'direnc', 280, 200, { R: 100 }], ['Q', 'm-irlz44n', 400, 220], ['M', 'dc-motor', 540, 120], ['DD', 'd-1n4007', 520, 40]],
      wires: [['U.D9', 'RG.1'], ['RG.2', 'Q.G (kapı)'], ['Q.S (kaynak)', 'U.GND'], ['PS.−', 'Q.S (kaynak)'], ['PS.+', 'M.+ (Pozitif)'], ['M.− (Negatif)', 'Q.D (drenaj)'], ['DD.A (anot)', 'M.− (Negatif)'], ['DD.K (katot)', 'M.+ (Pozitif)']] },
    { n: '28BYJ-48 Step Motor (Arduino Nano)', d: '4 fazlı unipolar step motor. IN1-IN4 pinleri Nano D8-D11 arasına bağlı, canlı stator LED göstergesi.',
      codeExample: 'stepper_28byj',
      parts: [['U', 'arduino-nano', 40, 140], ['SM', 'step-28byj', 360, 60]],
      wires: [['U.5V', 'SM.VCC (Kırmızı / +5V Ortak)'], ['U.D8', 'SM.IN1 (Mavi / Faz A)'], ['U.D9', 'SM.IN2 (Pembe / Faz B)'], ['U.D10', 'SM.IN3 (Sarı / Faz C)'], ['U.D11', 'SM.IN4 (Turuncu / Faz D)']] },
    { n: 'BLDC Drone Motoru + ESC (Uno)', d: '11,1 V 3S LiPo ve elektronik hız kontrolcüsü (ESC). 1000–2000 µs sinyaliyle 3 kanatlı pervane hızlanır.',
      codeExample: 'bldc_esc',
      parts: [['U', 'arduino-uno', 20, 160, { cfg: { D9: { m: 'servo', a: 110 } } }], ['PS', 'lab-guc', 340, 20, { V: 11.1, I: 20 }], ['ESC', 'bldc-esc', 400, 80]],
      wires: [['PS.+', 'ESC.+V Besleme (Kırmızı / 7.4–16.8V)'], ['PS.−', 'ESC.GND (Siyah / Güç & Sinyal)'], ['U.D9', 'ESC.Sinyal (Beyaz / 50–400Hz PWM)'], ['U.GND', 'ESC.GND (Siyah / Güç & Sinyal)']] },
    { n: 'NEMA 17 Step Motor + A4988 Sürücü', d: 'Endüstriyel bipolar step motor. A4988 sürücüsü STEP/DIR darbeleriyle bobinleri enerjilendirir.',
      codeExample: 'nema_a4988',
      parts: [['U', 'arduino-uno', 20, 180, { cfg: { D3: { m: 'blink', f: 40 }, D2: { m: 'out', val: 1 } } }], ['PS', 'lab-guc', 340, 20, { V: 12, I: 2 }], ['DRV', 'a4988', 340, 140], ['MOT', 'step-nema17', 580, 100]],
      wires: [['U.D3', 'DRV.STEP'], ['U.D2', 'DRV.DIR'], ['U.5V', 'DRV.VDD (3.3–5V)'], ['U.GND', 'DRV.GND (Mantık)'], ['PS.+', 'DRV.VMOT (8–35V)'], ['PS.−', 'DRV.GND (Güç)'], ['DRV.1A', 'MOT.A+ (Bobin 1A)'], ['DRV.1B', 'MOT.A− (Bobin 1B)'], ['DRV.2A', 'MOT.B+ (Bobin 2A)'], ['DRV.2B', 'MOT.B− (Bobin 2B)']] },
    { n: 'Sürekli Dönen Servo (360° Robot)', d: 'D9 servo sinyali 1.5 ms üzerinde ileri, altında geri sürekli döner. Robot tekerlekleri için idealdir.',
      codeExample: 'servo_sweep',
      parts: [['U', 'arduino-uno', 20, 120, { cfg: { D9: { m: 'servo', a: 140 } } }], ['S3', 'servo-360', 380, 40]],
      wires: [['U.D9', 'S3.Sinyal (Turuncu)'], ['U.5V', 'S3.+V (Kırmızı / 4.8–6V)'], ['U.GND', 'S3.GND (Kahverengi)']] },
    { n: 'Buton ile LED (Arduino Nano)', d: 'D2 dahili pull-up, buton GND’ye; D9 “D2’yi izle (ters)” → LED.',
      codeExample: 'button_motor',
      parts: [['U', 'arduino-nano', 60, 160, { cfg: { D2: { m: 'pu' }, D9: { m: 'follow', src: 'D2', inv: true } } }], ['S', 'buton', 200, 320], ['R', 'direnc', 160, 40, { R: 330 }], ['L', 'led', 300, 30]],
      wires: [['U.D2', 'S.1'], ['S.2', 'U.GND'], ['U.D9', 'R.1'], ['R.2', 'L.A (anot, uzun)'], ['L.K (katot, kısa)', 'U.GND']] },
    { n: 'Potansiyometre → ADC → PWM (ESP32)', d: 'Pot orta ucu IO34 (ADC); IO25 DAC çıkışı LED parlaklığını ayarlar.',
      codeExample: 'pot_motor',
      parts: [['U', 'esp32-devkit-v1', 60, 40, { cfg: { IO34: { m: 'adc' }, IO25: { m: 'dac', v: 2.6 } } }], ['P', 'pot', 280, 300], ['R', 'direnc', 260, 20, { R: 100 }], ['L', 'led', 380, 30]],
      wires: [['P.1', 'U.GND'], ['P.3', 'U.3V3'], ['P.S (orta)', 'U.IO34|D34'], ['U.IO25|D25', 'R.1'], ['R.2', 'L.A (anot, uzun)'], ['L.K (katot, kısa)', 'U.GND']] },
    { n: 'HX711 + yük hücresi (Nano)', d: 'Tartı: köprü çıkışı mV seviyesinde, HX711 24 bit okur; karttaki “okunan sensörler”de kg görünür.', parts: [['U', 'arduino-nano', 40, 200], ['H', 'hx711', 300, 40], ['C', 'yuk-hucresi', 520, 50, { W: 2.5 }]],
      wires: [['U.5V', 'H.VCC'], ['H.GND', 'U.GND'], ['H.DT', 'U.D2'], ['H.SCK', 'U.D3'], ['H.E+', 'C.E+ (kırmızı)'], ['H.E−', 'C.E− (siyah)'], ['H.A+', 'C.A+ (yeşil)'], ['H.A−', 'C.A− (beyaz)']] },
    { n: 'ESP32 + DHT22 sıcaklık-nem', d: '3,3 V besleme, 10 kΩ pull-up. Okuma kartın panelinde.', parts: [['U', 'esp32-devkit-v1', 60, 40], ['S', 'dht22', 320, 60], ['R', 'direnc', 300, 220, { R: 10e3 }]],
      wires: [['U.3V3', 'S.+'], ['S.GND', 'U.GND'], ['S.OUT', 'U.IO4|D4'], ['R.1', 'S.OUT'], ['R.2', 'S.+']] },
    { n: '7805 ile 12 V → 5 V', d: 'Lab güç kaynağı 12 V, L7805, giriş/çıkış kondansatörleri ve LED yük.', parts: [['PS', 'lab-guc', 20, 40, { V: 12, I: 1 }], ['Q', 'l7805', 200, 30], ['C1', 'kond-elko', 160, 140, { C: 100e-6, V: 25 }], ['C2', 'kond-seramik', 290, 150], ['R', 'direnc', 330, 40, { R: 330 }], ['L', 'led', 450, 50], ['V', 'voltmetre', 520, 130]],
      wires: [['PS.+', 'Q.IN (giriş)'], ['Q.GND', 'PS.−'], ['C1.+', 'Q.IN (giriş)'], ['C1.−', 'PS.−'], ['Q.OUT (çıkış)', 'C2.1'], ['C2.2', 'PS.−'], ['Q.OUT (çıkış)', 'R.1'], ['R.2', 'L.A (anot, uzun)'], ['L.K (katot, kısa)', 'PS.−'], ['V.+ (V/Ω)', 'Q.OUT (çıkış)'], ['V.COM', 'PS.−']] },
    { n: 'Servo motor (Uno)', d: 'D9 servo sinyali; açıyı pin ayarından değiştirin.',
      codeExample: 'servo_sweep',
      parts: [['U', 'arduino-uno', 20, 120, { cfg: { D9: { m: 'servo', a: 45 } } }], ['S', 'servo', 420, 30]],
      wires: [['U.D9', 'S.Sinyal (turuncu)'], ['U.5V', 'S.+V (kırmızı)'], ['U.GND', 'S.GND (kahverengi)']] },
    { n: 'Trafo + köprü doğrultucu + filtre', d: '230 V → 12 V AC → köprü → 1000 µF; osiloskopta dalgalanma.', parts: [['AC', 'sebeke', 20, 40], ['T', 'trafo-12', 140, 30], ['BR', 'kopru', 320, 40], ['C', 'kond-elko', 450, 140, { C: 1000e-6, V: 25 }], ['R', 'direnc', 520, 40, { R: 470, P: 1 }], ['O', 'osiloskop', 600, 140, { tdiv: 0.005, vdiv: 5 }]],
      wires: [['AC.L (faz)', 'T.P1 (230 V)'], ['AC.N (nötr)', 'T.P2 (230 V)'], ['T.S1', 'BR.~ AC1'], ['T.S2', 'BR.~ AC2'], ['BR.+', 'C.+'], ['BR.−', 'C.−'], ['BR.+', 'R.1'], ['R.2', 'BR.−'], ['O.CH1', 'BR.+'], ['O.GND', 'BR.−'], ['O.CH2', 'T.S1']] },
    { n: 'Röle modülü ile lamba', d: 'ESP32 IO26 yanıp sönme → röle (aktif LOW); 12 V lamba COM–NO üzerinden.', parts: [['U', 'esp32-devkit-v1', 20, 40, { cfg: { IO26: { m: 'blink', f: 0.5 } } }], ['K', 'role-modul', 260, 200], ['PS', 'lab-guc', 560, 20, { V: 12, I: 2 }], ['LA', 'lamba', 560, 230]],
      wires: [['U.VIN', 'K.VCC'], ['K.GND', 'U.GND'], ['U.IO26|D26', 'K.IN'], ['PS.+', 'K.COM'], ['K.NO', 'LA.1'], ['LA.2', 'PS.−']] }
  ];
  function buildExample(x) {
    const parts = [], wires = [], ids = {};
    x.parts.forEach(([k, type, px, py, p, rot]) => {
      const d = LIB[type]; if (!d) return;
      const id = 'p' + (uid++).toString(36); ids[k] = id;
      parts.push({ id, type, x: px, y: py, r: rot || 0, ref: k, p: Object.assign(JSON.parse(JSON.stringify(d.p || {})), JSON.parse(JSON.stringify(p || {}))) });
    });
    const end = s => {
      const j = s.indexOf('.'), k = s.slice(0, j), pn = s.slice(j + 1), P = parts.find(q => q.id === ids[k]); if (!P) return null;
      const pins = LIB[P.type].pins;
      let i = pins.findIndex(p => p.n === pn || (p.n + '|' + p.l) === pn);
      if (i < 0) i = pins.findIndex(p => p.l === pn);
      if (i < 0) i = pins.findIndex(p => p.n.startsWith(pn + ' ') || p.n.startsWith(pn + '(') || p.n === pn);
      if (i < 0) i = pins.findIndex(p => p.n.includes(pn));
      return i < 0 ? null : { p: P.id, i };
    };
    x.wires.forEach(([a, b, via, awg]) => { const A = end(a), B = end(b); if (A && B) wires.push({ id: 'w' + (uid++).toString(36), a: A, b: B, via: via || [], awg: awg || defaultAwg }); else console.warn('örnek kablo', a, b); });
    return { parts, wires };
  }
  /* ======================================================================
     KOD EDİTÖRÜ & ARDUINO YORUMLAYICISI (SAĞ PANEL)
     ====================================================================== */
  let interp = D.ArduinoInterpreter ? new D.ArduinoInterpreter() : null;
  let activeTab = 'ins';

  function setTab(tab) {
    activeTab = tab;
    if (rtabIns) rtabIns.classList.toggle('on', tab === 'ins');
    if (rtabCode) rtabCode.classList.toggle('on', tab === 'code');
    const bCode = $('#dv-btn-code');
    if (bCode) bCode.classList.toggle('on', tab === 'code' && $('#dv').classList.contains('ins-open'));
    if (paneIns) {
      paneIns.classList.toggle('on', tab === 'ins');
      paneIns.style.display = tab === 'ins' ? 'flex' : 'none';
    }
    if (paneCode) {
      paneCode.classList.toggle('on', tab === 'code');
      paneCode.style.display = tab === 'code' ? 'flex' : 'none';
    }
    if (tab === 'code') {
      updateCodeBoardList();
      syncCodeLines();
    }
  }

  function toggleCodeExpand() {
    $('#dv').classList.toggle('code-expanded');
    fit();
    if (window.Devre3D && window.Devre3D.active) {
      setTimeout(() => {
        window.Devre3D.onResize();
        window.Devre3D.fitCircuit();
      }, 240);
    }
  }

  if (rtabIns) {
    rtabIns.addEventListener('click', () => {
      $('#dv').classList.remove('code-open');
      const b = $('#dv-btn-code'); if (b) b.classList.remove('on');
      setTab('ins');
    });
  }
  if (rtabCode) {
    rtabCode.addEventListener('click', () => {
      $('#dv').classList.add('code-open');
      $('#dv').classList.add('ins-open');
      const b = $('#dv-btn-code'); if (b) b.classList.add('on');
      setTab('code');
    });
  }
  if (rtabExpand) rtabExpand.addEventListener('click', toggleCodeExpand);

  const rtabClose = $('#dv-rtab-close');
  if (rtabClose) {
    rtabClose.addEventListener('click', () => {
      const dv = $('#dv');
      dv.classList.remove('code-open');
      dv.classList.remove('ins-open');
      const b = $('#dv-btn-code'); if (b) b.classList.remove('on');
      if (window.Devre3D && window.Devre3D.active) {
        setTimeout(() => {
          window.Devre3D.onResize();
          window.Devre3D.fitCircuit();
        }, 240);
      }
    });
  }

  function syncCodeLines() {
    const ta = $('#code-textarea'), linesBox = $('#code-lines');
    if (!ta || !linesBox) return;
    const n = Math.max(1, (ta.value.match(/\n/g) || []).length + 1);
    let s = '';
    for (let i = 1; i <= n; i++) s += i + '\n';
    linesBox.textContent = s;
    linesBox.scrollTop = ta.scrollTop;
  }

  function appendSerialLog(text, type) {
    const out = $('#serial-output');
    if (!out) return;
    const d = document.createElement('div');
    if (type) d.className = 'log-' + type;
    d.textContent = text;
    out.appendChild(d);
    while (out.children.length > 300) out.removeChild(out.firstChild);
    out.scrollTop = out.scrollHeight;
  }

  function updateCodeBoardList() {
    const selEl = $('#code-board-sel');
    if (!selEl) return;
    const curVal = selEl.value;
    const boards = doc.parts.filter(P => LIB[P.type] && LIB[P.type].cat === 'kart');
    let opts = '';
    if (boards.length) {
      opts = boards.map(P => `<option value="${P.id}">${esc(P.ref)} (${esc(LIB[P.type].n)})</option>`).join('');
    } else {
      opts = '<option value="__add_uno__">+ Arduino Uno Ekle & Bağla</option>';
    }
    selEl.innerHTML = opts;
    if (curVal && boards.find(P => P.id === curVal)) {
      selEl.value = curVal;
    } else if (boards.length) {
      selEl.value = boards[0].id;
    }
    updateTargetBoard();
  }

  function updateTargetBoard() {
    const selEl = $('#code-board-sel');
    if (!selEl || !interp) return;
    if (selEl.value === '__add_uno__') {
      const uno = addPart('arduino-uno', 160, 140);
      updateCodeBoardList();
      if (uno) selEl.value = uno.id;
    }
    const P = byId(selEl.value);
    interp.setBoard(P || null);
  }

  function initCodePanel() {
    const p = $('#dv-code-panel');
    if (!p) return;

    const exKeys = Object.keys(D.CODE_EXAMPLES || {});
    const exOpts = exKeys.map(k => `<option value="${k}">${esc(D.CODE_EXAMPLES[k].n)}</option>`).join('');

    p.innerHTML = `
      <div class="dv-code-hdr">
        <div class="dv-code-row">
          <label>Kart:</label>
          <select id="code-board-sel" title="Kodun çalışacağı mikrodenetleyici kart"></select>
        </div>
        <div class="dv-code-row">
          <label>Örnek:</label>
          <select id="code-example-sel" title="Hazır Arduino motor ve devre skeçleri">
            <option value="">-- Örnek kod şablonu seçin --</option>
            ${exOpts}
          </select>
        </div>
        <div class="dv-code-acts">
          <button type="button" class="btn-code primary" id="btn-code-run" title="Kodu derle ve kart üzerinde çalıştırmaya başla">▶ Yükle & Çalıştır</button>
          <button type="button" class="btn-code danger" id="btn-code-stop" disabled title="Kodu durdur ve pinleri serbest bırak">⏹ Durdur</button>
          <button type="button" class="btn-code" id="btn-code-verify" title="C++ kod sözdizimini kontrol et">✓ Doğrula</button>
          <button type="button" class="btn-code" id="btn-code-clear" title="Editör içeriğini temizle">Temizle</button>
        </div>
      </div>
      <div class="dv-code-status" id="code-status">
        <span id="code-status-txt">Hazır. Bir kart seçip kodunuzu yazın.</span>
        <span id="code-status-time"></span>
      </div>
      <div class="dv-code-editor-box">
        <div class="dv-code-lines" id="code-lines">1</div>
        <textarea class="dv-code-textarea" id="code-textarea" spellcheck="false" placeholder="// Arduino C++ kodunuzu buraya yazın..."></textarea>
      </div>
      <div class="dv-serial-panel">
        <div class="dv-serial-hdr">
          <span>Seri Port Monitörü (9600 Baud)</span>
          <button type="button" id="btn-serial-clear">Temizle</button>
        </div>
        <div class="dv-serial-out" id="serial-output"></div>
      </div>
    `;

    const ta = $('#code-textarea');
    const boardSel = $('#code-board-sel');
    const exSel = $('#code-example-sel');
    const btnRun = $('#btn-code-run');
    const btnStop = $('#btn-code-stop');
    const btnVerify = $('#btn-code-verify');
    const btnClear = $('#btn-code-clear');
    const btnSerClear = $('#btn-serial-clear');
    const statusTxt = $('#code-status-txt');

    if (D.CODE_EXAMPLES && D.CODE_EXAMPLES.blink) {
      ta.value = D.CODE_EXAMPLES.blink.code;
    }
    syncCodeLines();

    ta.addEventListener('input', syncCodeLines);
    ta.addEventListener('scroll', () => {
      const linesBox = $('#code-lines');
      if (linesBox) linesBox.scrollTop = ta.scrollTop;
    });
    ta.addEventListener('keydown', e => {
      if (e.key === 'Tab') {
        e.preventDefault();
        const start = ta.selectionStart, end = ta.selectionEnd;
        ta.value = ta.value.substring(0, start) + '  ' + ta.value.substring(end);
        ta.selectionStart = ta.selectionEnd = start + 2;
        syncCodeLines();
      }
    });

    boardSel.addEventListener('change', () => {
      updateTargetBoard();
    });

    exSel.addEventListener('change', () => {
      const k = exSel.value;
      if (k && D.CODE_EXAMPLES && D.CODE_EXAMPLES[k]) {
        ta.value = D.CODE_EXAMPLES[k].code;
        syncCodeLines();
        statusTxt.textContent = `Örnek yüklendi: ${D.CODE_EXAMPLES[k].n}`;
        statusTxt.className = '';
      }
    });

    if (interp) {
      interp.onSerialOutput = (txt) => {
        appendSerialLog(txt, null);
      };
    }

    btnRun.addEventListener('click', () => {
      if (!interp) return;
      updateTargetBoard();
      let board = byId(boardSel.value);
      if (!board) {
        board = addPart('arduino-uno', 160, 140);
        updateCodeBoardList();
        boardSel.value = board.id;
        interp.setBoard(board);
      }
      if (!running) setRun(true);
      interp.loadCode(ta.value);
      const res = interp.run();
      if (res.ok) {
        btnRun.disabled = true;
        btnStop.disabled = false;
        if (codeBadge) { codeBadge.className = 'dv-code-badge running'; }
        statusTxt.textContent = `▶ Çalışıyor · ${board.ref} (${LIB[board.type].n})`;
        statusTxt.className = 'ok';
        appendSerialLog(`[SİSTEM] Program başarıyla ${board.ref} kartına yüklendi ve çalıştırıldı.`, 'info');
      } else {
        if (codeBadge) { codeBadge.className = 'dv-code-badge error'; }
        statusTxt.textContent = '⚠ ' + res.msg;
        statusTxt.className = 'err';
        appendSerialLog('[DERLEME HATASI] ' + res.msg, 'err');
      }
    });

    btnStop.addEventListener('click', () => {
      if (!interp) return;
      interp.stop();
      btnRun.disabled = false;
      btnStop.disabled = true;
      if (codeBadge) { codeBadge.className = 'dv-code-badge'; }
      statusTxt.textContent = '⏹ Program durduruldu. Pinler serbest.';
      statusTxt.className = '';
      appendSerialLog('[SİSTEM] Program durduruldu.', 'warn');
    });

    btnVerify.addEventListener('click', () => {
      if (!interp) return;
      const res = interp.verify(ta.value);
      if (res.ok) {
        statusTxt.textContent = '✓ Kod sözdizimi doğrulandı (Hata yok).';
        statusTxt.className = 'ok';
      } else {
        statusTxt.textContent = '⚠ ' + res.msg;
        statusTxt.className = 'err';
        appendSerialLog('[SÖZDİZİMİ HATASI] ' + res.msg, 'err');
      }
    });

    btnClear.addEventListener('click', () => {
      if (confirm('Kod editörü temizlensin mi?')) {
        ta.value = 'void setup() {\n  \n}\n\nvoid loop() {\n  \n}\n';
        syncCodeLines();
        statusTxt.textContent = 'Temizlendi.';
        statusTxt.className = '';
      }
    });

    btnSerClear.addEventListener('click', () => {
      const out = $('#serial-output');
      if (out) out.innerHTML = '';
      if (interp) interp.serialLogs = [];
    });

    updateCodeBoardList();
  }

  function loadExample(i) {
    const x = EXAMPLES[i]; if (!x) return;
    snapshot(); sel.clear(); selWire = null;
    const o = buildExample(x);
    o.wires.forEach(w => { w.c = autoColorRaw(o.parts, w.a, w.b); });
    load(o); E.t = 0; compile(); fit(); renderIns(); saveSoon();

    // İlgili Arduino kod örneğini editöre yükle
    let targetCode = null, targetKey = null;
    if (x.codeExample && D.CODE_EXAMPLES && D.CODE_EXAMPLES[x.codeExample]) {
      targetCode = D.CODE_EXAMPLES[x.codeExample].code;
      targetKey = x.codeExample;
    } else if (x.n.includes('Blink') && D.CODE_EXAMPLES && D.CODE_EXAMPLES.blink) {
      targetCode = D.CODE_EXAMPLES.blink.code;
      targetKey = 'blink';
    } else if (x.n.includes('DC Motor') && D.CODE_EXAMPLES && D.CODE_EXAMPLES.dc_pwm) {
      targetCode = D.CODE_EXAMPLES.dc_pwm.code;
      targetKey = 'dc_pwm';
    } else if (x.n.includes('28BYJ') && D.CODE_EXAMPLES && D.CODE_EXAMPLES.stepper_28byj) {
      targetCode = D.CODE_EXAMPLES.stepper_28byj.code;
      targetKey = 'stepper_28byj';
    } else if (x.n.includes('NEMA') && D.CODE_EXAMPLES && D.CODE_EXAMPLES.nema_a4988) {
      targetCode = D.CODE_EXAMPLES.nema_a4988.code;
      targetKey = 'nema_a4988';
    } else if (x.n.includes('BLDC') && D.CODE_EXAMPLES && D.CODE_EXAMPLES.bldc_esc) {
      targetCode = D.CODE_EXAMPLES.bldc_esc.code;
      targetKey = 'bldc_esc';
    } else if (x.n.includes('Servo') && D.CODE_EXAMPLES && D.CODE_EXAMPLES.servo_sweep) {
      targetCode = D.CODE_EXAMPLES.servo_sweep.code;
      targetKey = 'servo_sweep';
    }

    if (targetCode) {
      setEditorCode(targetCode, targetKey);
      updateCodeBoardList();
      if (interp) {
        updateTargetBoard();
        interp.loadCode(targetCode);
      }
      // 3D modu aktifse kod panelini yan yana açık tut ve kamerayı sığdır
      if (window.Devre3D && window.Devre3D.active) {
        $('#dv').classList.add('code-open');
        $('#dv').classList.add('ins-open');
        const b = $('#dv-btn-code'); if (b) b.classList.add('on');
        setTab('code');
        setTimeout(() => {
          if (window.Devre3D && typeof window.Devre3D.fitCircuit === 'function') {
            window.Devre3D.onResize();
            window.Devre3D.fitCircuit();
          }
        }, 240);
      }
    }
  }

  function setEditorCode(code, exampleKey) {
    const ta = $('#code-textarea'), exSel = $('#code-example-sel');
    if (ta) { ta.value = code; syncCodeLines(); }
    if (exSel && exampleKey) exSel.value = exampleKey;
    const statusTxt = $('#code-status-txt');
    if (statusTxt && exampleKey && D.CODE_EXAMPLES && D.CODE_EXAMPLES[exampleKey]) {
      statusTxt.textContent = `Örnek yüklendi: ${D.CODE_EXAMPLES[exampleKey].n}`;
      statusTxt.className = '';
    }
  }

  function autoColorRaw(parts, a, b) { const tmp = doc; doc = { parts, wires: [] }; const c = autoColor(a, b); doc = tmp; return c; }
  $('#dv-ex').innerHTML = '<option value="">Örnek devreler…</option>' + EXAMPLES.map((x, i) => `<option value="${i}">${esc(x.n)}</option>`).join('');

  /* ======================================================================
     BAŞLAT
     ====================================================================== */
  renderPal();
  initCodePanel();
  let saved = null; try { saved = localStorage.getItem(LS); } catch (e) { }
  if (saved) { try { load(saved); } catch (e) { saved = null; } }
  applyView();
  if (!saved || !doc.parts.length) { loadExample(1); undoS = []; }
  else { compile(); requestAnimationFrame(() => fit()); }
  renderIns(); status();
  requestAnimationFrame(frame);
  window.DevreEditor = {
    E,
    get doc() { return doc; },
    load,
    serial,
    loadExample,
    EXAMPLES,
    compile,
    interp,
    setTab,
    setRun,
    get running() { return running; },
    setEditorCode,
    fit,
    updateCodeBoardList
  };
})();
