/* Devre simülatörü · motor: geometri (pin konumu, kablo yolu), ağ (net) çıkarımı, toprak seçimi,
   devre kurulumu, zaman adımı, pin / kablo akımları ve görüntü için ortalamalar. Arayüzden bağımsızdır. */
(function () {
  'use strict';
  const D = window.Devre, LIB = D.LIB;
  const DIRS = ['l', 't', 'r', 'b'];

  /* ---------------- geometri ---------------- */
  function rotPt(P, x, y) {
    const d = LIB[P.type], w = d.w, h = d.h;
    switch (P.r & 3) { case 0: return [x, y]; case 1: return [h - y, x]; case 2: return [w - x, h - y]; default: return [y, w - x]; }
  }
  const pinPos = (P, i) => { const p = LIB[P.type].pins[i], r = rotPt(P, p.x, p.y); return [P.x + r[0], P.y + r[1]]; };
  const pinDir = (P, i) => DIRS[(DIRS.indexOf(LIB[P.type].pins[i].d || 'l') + (P.r & 3)) % 4];
  const partBox = P => { const d = LIB[P.type]; return (P.r & 1) ? [P.x, P.y, d.h, d.w] : [P.x, P.y, d.w, d.h]; };
  const pkey = (x, y) => Math.round(x * 2) / 2 + ',' + Math.round(y * 2) / 2;
  D.rotPt = rotPt; D.pinPos = pinPos; D.pinDir = pinDir; D.partBox = partBox; D.pkey = pkey;

  // kablo ucu: {p: parçaId, i: pin} ya da {x, y}
  function endPos(doc, e) {
    if (e.p != null) { const P = doc.byId[e.p]; return P ? pinPos(P, e.i) : [0, 0]; }
    return [e.x, e.y];
  }
  function endDir(doc, e) {
    if (e.p == null) return null;
    const P = doc.byId[e.p]; if (!P) return null;
    return pinDir(P, e.i);
  }
  function endHz(doc, e) {
    const d = endDir(doc, e);
    return d ? (d === 'l' || d === 'r') : null;
  }

  // İki nokta arasında pin yönlerini koruyan dik açılı yol parçası (kanal/şerit ofseti destekli)
  function routePair(p, q, sD, eD, laneOffset = 0) {
    const GRID = 10;
    const sH = sD === 'l' || sD === 'r';
    const sV = sD === 't' || sD === 'b';
    const eH = eD === 'l' || eD === 'r';
    const eV = eD === 't' || eD === 'b';

    // 1. Doğrusal aynı hat üzerindeki bağlantılar
    if (p[0] === q[0]) {
      const dirY = q[1] >= p[1] ? 1 : -1;
      const okS = !sH && (!sD || (sD === 'b' && dirY > 0) || (sD === 't' && dirY < 0));
      const okE = !eH && (!eD || (eD === 't' && dirY > 0) || (eD === 'b' && dirY < 0));
      if (okS && okE) {
        if (laneOffset !== 0) {
          const mx = p[0] + laneOffset;
          return [p, [mx, p[1]], [mx, q[1]], q];
        }
        return [p, q];
      }
    }
    if (p[1] === q[1]) {
      const dirX = q[0] >= p[0] ? 1 : -1;
      const okS = !sV && (!sD || (sD === 'r' && dirX > 0) || (sD === 'l' && dirX < 0));
      const okE = !eV && (!eD || (eD === 'l' && dirX > 0) || (eD === 'r' && dirX < 0));
      if (okS && okE) {
        if (laneOffset !== 0) {
          const my = p[1] + laneOffset;
          return [p, [p[0], my], [q[0], my], q];
        }
        return [p, q];
      }
    }

    // 2. İki uç da yatay (veya kısıtsız)
    if ((sH || !sD) && (eH || !eD) && !sV && !eV) {
      let mx;
      if (sD === 'r' && eD === 'r') {
        mx = Math.max(p[0], q[0]) + GRID + Math.max(0, laneOffset);
      } else if (sD === 'l' && eD === 'l') {
        mx = Math.min(p[0], q[0]) - GRID - Math.max(0, -laneOffset);
      } else if (sD === 'r' && eD === 'l') {
        if (q[0] >= p[0] + 2 * GRID) {
          const base = Math.round((p[0] + q[0]) / (2 * GRID)) * GRID;
          mx = base + laneOffset;
          if (mx <= p[0] + GRID) mx = p[0] + GRID;
          if (mx >= q[0] - GRID) mx = q[0] - GRID;
        } else {
          const my = Math.round((p[1] + q[1]) / (2 * GRID)) * GRID + laneOffset;
          return [p, [p[0] + GRID, p[1]], [p[0] + GRID, my], [q[0] - GRID, my], [q[0] - GRID, q[1]], q];
        }
      } else if (sD === 'l' && eD === 'r') {
        if (p[0] >= q[0] + 2 * GRID) {
          const base = Math.round((p[0] + q[0]) / (2 * GRID)) * GRID;
          mx = base + laneOffset;
          if (mx <= q[0] + GRID) mx = q[0] + GRID;
          if (mx >= p[0] - GRID) mx = p[0] - GRID;
        } else {
          const my = Math.round((p[1] + q[1]) / (2 * GRID)) * GRID + laneOffset;
          return [p, [p[0] - GRID, p[1]], [p[0] - GRID, my], [q[0] + GRID, my], [q[0] + GRID, q[1]], q];
        }
      } else if (sD === 'r') {
        mx = Math.max(p[0] + GRID, Math.round((p[0] + q[0]) / (2 * GRID)) * GRID + laneOffset);
      } else if (sD === 'l') {
        mx = Math.min(p[0] - GRID, Math.round((p[0] + q[0]) / (2 * GRID)) * GRID + laneOffset);
      } else if (eD === 'r') {
        mx = Math.max(q[0] + GRID, Math.round((p[0] + q[0]) / (2 * GRID)) * GRID + laneOffset);
      } else if (eD === 'l') {
        mx = Math.min(q[0] - GRID, Math.round((p[0] + q[0]) / (2 * GRID)) * GRID + laneOffset);
      } else {
        mx = Math.round((p[0] + q[0]) / (2 * GRID)) * GRID + laneOffset;
      }
      return [p, [mx, p[1]], [mx, q[1]], q];
    }

    // 3. İki uç da dikey (veya kısıtsız)
    if ((sV || !sD) && (eV || !eD) && !sH && !eH) {
      let my;
      if (sD === 'b' && eD === 'b') {
        my = Math.max(p[1], q[1]) + GRID + Math.max(0, laneOffset);
      } else if (sD === 't' && eD === 't') {
        my = Math.min(p[1], q[1]) - GRID - Math.max(0, -laneOffset);
      } else if (sD === 'b' && eD === 't') {
        if (q[1] >= p[1] + 2 * GRID) {
          const base = Math.round((p[1] + q[1]) / (2 * GRID)) * GRID;
          my = base + laneOffset;
          if (my <= p[1] + GRID) my = p[1] + GRID;
          if (my >= q[1] - GRID) my = q[1] - GRID;
        } else {
          const mx = Math.round((p[0] + q[0]) / (2 * GRID)) * GRID + laneOffset;
          return [p, [p[0], p[1] + GRID], [mx, p[1] + GRID], [mx, q[1] - GRID], [q[0], q[1] - GRID], q];
        }
      } else if (sD === 't' && eD === 'b') {
        if (p[1] >= q[1] + 2 * GRID) {
          const base = Math.round((p[1] + q[1]) / (2 * GRID)) * GRID;
          my = base + laneOffset;
          if (my <= q[1] + GRID) my = q[1] + GRID;
          if (my >= p[1] - GRID) my = p[1] - GRID;
        } else {
          const mx = Math.round((p[0] + q[0]) / (2 * GRID)) * GRID + laneOffset;
          return [p, [p[0], p[1] - GRID], [mx, p[1] - GRID], [mx, q[1] + GRID], [q[0], q[1] + GRID], q];
        }
      } else if (sD === 'b') {
        my = Math.max(p[1] + GRID, Math.round((p[1] + q[1]) / (2 * GRID)) * GRID + laneOffset);
      } else if (sD === 't') {
        my = Math.min(p[1] - GRID, Math.round((p[1] + q[1]) / (2 * GRID)) * GRID + laneOffset);
      } else if (eD === 'b') {
        my = Math.max(q[1] + GRID, Math.round((p[1] + q[1]) / (2 * GRID)) * GRID + laneOffset);
      } else if (eD === 't') {
        my = Math.min(q[1] - GRID, Math.round((p[1] + q[1]) / (2 * GRID)) * GRID + laneOffset);
      } else {
        my = Math.round((p[1] + q[1]) / (2 * GRID)) * GRID + laneOffset;
      }
      return [p, [p[0], my], [q[0], my], q];
    }

    // 4. Biri yatay, diğeri dikey
    if ((sH || !sD) && (eV || !eD)) {
      const okExitH = !sD || (sD === 'r' && q[0] >= p[0] + GRID) || (sD === 'l' && q[0] <= p[0] - GRID);
      const okEnterV = !eD || (eD === 'b' && p[1] >= q[1] + GRID) || (eD === 't' && p[1] <= q[1] - GRID);
      if (okExitH && okEnterV && laneOffset === 0) {
        return [p, [q[0], p[1]], q];
      }
      const stepX = sD === 'l' ? -GRID : GRID;
      const x1 = (sD ? p[0] + stepX : (q[0] >= p[0] ? p[0] + GRID : p[0] - GRID)) + laneOffset;
      const stepY = eD === 't' ? -GRID : GRID;
      const y1 = (eD ? q[1] + stepY : (p[1] >= q[1] ? q[1] + GRID : q[1] - GRID)) + laneOffset;
      return [p, [x1, p[1]], [x1, y1], [q[0], y1], q];
    }

    if ((sV || !sD) && (eH || !eD)) {
      const okExitV = !sD || (sD === 'b' && q[1] >= p[1] + GRID) || (sD === 't' && q[1] <= p[1] - GRID);
      const okEnterH = !eD || (eD === 'r' && p[0] >= q[0] + GRID) || (eD === 'l' && p[0] <= q[0] - GRID);
      if (okExitV && okEnterH && laneOffset === 0) {
        return [p, [p[0], q[1]], q];
      }
      const stepY = sD === 't' ? -GRID : GRID;
      const y1 = (sD ? p[1] + stepY : (q[1] >= p[1] ? p[1] + GRID : p[1] - GRID)) + laneOffset;
      const stepX = eD === 'l' ? -GRID : GRID;
      const x1 = (eD ? q[0] + stepX : (p[0] >= q[0] ? q[0] + GRID : q[0] - GRID)) + laneOffset;
      return [p, [p[0], y1], [x1, y1], [x1, q[1]], q];
    }

    return [p, q];
  }
  D.routePair = routePair;

  // Paralel ya da yakın kablolar için şerit ofseti hesapla (±10px, ±20px ...)
  function getWireLaneOffset(doc, w) {
    if (typeof w.laneOffset === 'number') return w.laneOffset;
    if (!doc || !doc.wires || doc.wires.length <= 1) return 0;
    if (w.via && w.via.length > 0) return 0;

    const pStart = endPos(doc, w.a);
    const pEnd = endPos(doc, w.b);
    if (!pStart || !pEnd) return 0;

    const parallel = [];
    doc.wires.forEach(v => {
      if (v.via && v.via.length > 0) return;
      const vs = endPos(doc, v.a);
      const ve = endPos(doc, v.b);
      if (!vs || !ve) return;

      const sameParts = (w.a.p != null && w.b.p != null && v.a.p != null && v.b.p != null) &&
        ((w.a.p === v.a.p && w.b.p === v.b.p) || (w.a.p === v.b.p && w.b.p === v.a.p));
      const closeStart = Math.hypot(pStart[0] - vs[0], pStart[1] - vs[1]) < 45;
      const closeEnd = Math.hypot(pEnd[0] - ve[0], pEnd[1] - ve[1]) < 45;
      const closeStartRev = Math.hypot(pStart[0] - ve[0], pStart[1] - ve[1]) < 45;
      const closeEndRev = Math.hypot(pEnd[0] - vs[0], pEnd[1] - vs[1]) < 45;

      if (sameParts || (closeStart && closeEnd) || (closeStartRev && closeEndRev)) {
        parallel.push(v);
      }
    });

    if (parallel.length <= 1) return 0;
    parallel.sort((a, b) => String(a.id).localeCompare(String(b.id)));
    const idx = parallel.indexOf(w);
    if (idx <= 0) return 0;
    const mag = Math.ceil(idx / 2) * 10;
    return (idx % 2 === 1) ? mag : -mag;
  }
  D.getWireLaneOffset = getWireLaneOffset;

  // dik açılı yol: uçlar + ara noktalar (pin yönlerini dışa doğru kesinlikle korur)
  function route(doc, w) {
    const laneOffset = getWireLaneOffset(doc, w);
    const pts = [endPos(doc, w.a)].concat(w.via || [], [endPos(doc, w.b)]);
    const out = [pts[0]];
    for (let k = 1; k < pts.length; k++) {
      const p = pts[k - 1], q = pts[k];
      const sD = k === 1 ? endDir(doc, w.a) : null;
      const eD = k === pts.length - 1 ? endDir(doc, w.b) : null;
      const seg = routePair(p, q, sD, eD, laneOffset);
      for (let j = 1; j < seg.length; j++) out.push(seg[j]);
    }
    // tekrar eden / doğrusal noktaları ayıkla
    const r = [out[0]];
    for (let k = 1; k < out.length; k++) {
      const q = out[k], p = r[r.length - 1];
      if (Math.abs(q[0] - p[0]) < 1e-6 && Math.abs(q[1] - p[1]) < 1e-6) continue;
      if (r.length >= 2) { const o = r[r.length - 2]; if ((o[0] === p[0] && p[0] === q[0]) || (o[1] === p[1] && p[1] === q[1])) { r[r.length - 1] = q; continue; } }
      r.push(q);
    }
    return r;
  }
  D.route = route;

  // Dik kesişen kablo çizgilerinde (çapraz geçişlerde) profesyonel şematik atlama köprüsü (*bridge hump / arc*)
  function findCrossings(doc, w, pts) {
    const crossings = [];
    if (!doc || !doc.wires || !pts || pts.length < 2) return crossings;

    for (let i = 1; i < pts.length; i++) {
      const a = pts[i - 1], b = pts[i];
      const isH = Math.abs(a[1] - b[1]) < 1e-4;
      const isV = Math.abs(a[0] - b[0]) < 1e-4;
      if (!isH && !isV) continue;

      const minX = Math.min(a[0], b[0]), maxX = Math.max(a[0], b[0]);
      const minY = Math.min(a[1], b[1]), maxY = Math.max(a[1], b[1]);

      doc.wires.forEach(v => {
        if (v === w || !v._pts || v._pts.length < 2) return;
        for (let j = 1; j < v._pts.length; j++) {
          const c = v._pts[j - 1], d = v._pts[j];
          const vH = Math.abs(c[1] - d[1]) < 1e-4;
          const vV = Math.abs(c[0] - d[0]) < 1e-4;

          // Yalnızca dik kesişmeler (biri yatay, diğeri dikey)
          if (isH && vV) {
            const ix = c[0], iy = a[1];
            // Segmentlerin iç kısmında kesişim olmalı (uç noktalar köprü değil bağlantı/kavşaktır)
            if (ix > minX + 4 && ix < maxX - 4 && iy > Math.min(c[1], d[1]) + 4 && iy < Math.max(c[1], d[1]) - 4) {
              crossings.push({ segIdx: i, x: ix, y: iy, isH: true, otherWire: v });
            }
          }
        }
      });
    }
    return crossings;
  }
  D.findCrossings = findCrossings;

  // Atlama köprüleri (bridge arc) içeren profesyonel SVG yol üretimi
  function wireSvgPath(doc, w, pts) {
    const p = pts || (w ? w._pts : null);
    if (!p || p.length === 0) return '';
    if (p.length === 1) return `M${p[0][0]} ${p[0][1]}`;

    const crossings = findCrossings(doc, w, p);
    if (!crossings.length) {
      return p.map((pt, i) => (i ? 'L' : 'M') + pt[0] + ' ' + pt[1]).join('');
    }

    const R = 4.5; // Atlama köprüsü yay yarıçapı
    let d = `M${p[0][0]} ${p[0][1]}`;

    for (let k = 1; k < p.length; k++) {
      const a = p[k - 1], b = p[k];
      const isH = Math.abs(a[1] - b[1]) < 1e-4;
      const segCrossings = crossings.filter(c => c.segIdx === k);

      if (isH && segCrossings.length > 0) {
        const ltr = b[0] >= a[0];
        segCrossings.sort((c1, c2) => ltr ? c1.x - c2.x : c2.x - c1.x);

        segCrossings.forEach(cr => {
          const cx = cr.x, cy = a[1];
          if (ltr) {
            d += `L${(cx - R).toFixed(1)} ${cy}A${R} ${R} 0 0 0 ${(cx + R).toFixed(1)} ${cy}`;
          } else {
            d += `L${(cx + R).toFixed(1)} ${cy}A${R} ${R} 0 0 1 ${(cx - R).toFixed(1)} ${cy}`;
          }
        });
        d += `L${b[0]} ${b[1]}`;
      } else {
        d += `L${b[0]} ${b[1]}`;
      }
    }
    return d;
  }
  D.wireSvgPath = wireSvgPath;
  D.route = route;
  // nokta yol üzerinde mi → yol boyunca konum (uzunluk), değilse -1
  function onPath(pts, x, y) {
    let s = 0;
    for (let k = 1; k < pts.length; k++) {
      const a = pts[k - 1], b = pts[k], L = Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1]);
      const minx = Math.min(a[0], b[0]) - 0.6, maxx = Math.max(a[0], b[0]) + 0.6, miny = Math.min(a[1], b[1]) - 0.6, maxy = Math.max(a[1], b[1]) + 0.6;
      if (x >= minx && x <= maxx && y >= miny && y <= maxy) {
        const onH = Math.abs(a[1] - b[1]) < 1e-6 && Math.abs(y - a[1]) < 0.6, onV = Math.abs(a[0] - b[0]) < 1e-6 && Math.abs(x - a[0]) < 0.6;
        if (onH || onV || L === 0) return s + Math.abs(x - a[0]) + Math.abs(y - a[1]);
      }
      s += L;
    }
    return -1;
  }
  D.onPath = onPath;
  function subPath(pts, s0, s1) {   // yolun [s0, s1] uzunluk aralığı
    const r = []; let s = 0;
    const at = (a, b, L, u) => [a[0] + (b[0] - a[0]) * (L ? u / L : 0), a[1] + (b[1] - a[1]) * (L ? u / L : 0)];
    for (let k = 1; k < pts.length; k++) {
      const a = pts[k - 1], b = pts[k], L = Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1]);
      if (s + L >= s0 && s <= s1) {
        if (!r.length) r.push(at(a, b, L, Math.max(0, s0 - s)));
        if (s + L <= s1) r.push(b); else { r.push(at(a, b, L, s1 - s)); break; }
      }
      s += L;
    }
    return r.length >= 2 ? r : null;
  }
  const pathLen = pts => { let s = 0; for (let k = 1; k < pts.length; k++) s += Math.abs(pts[k][0] - pts[k - 1][0]) + Math.abs(pts[k][1] - pts[k - 1][1]); return s; };
  D.pathLen = pathLen;

  /* ---------------- birleşim-bul ---------------- */
  class UF {
    constructor() { this.p = new Map(); }
    f(a) { let p = this.p.get(a); if (p == null) { this.p.set(a, a); return a; } if (p === a) return a; const r = this.f(p); this.p.set(a, r); return r; }
    u(a, b) { const x = this.f(a), y = this.f(b); if (x !== y) this.p.set(x, y); }
  }

  /* ======================================================================
     MOTOR
     ====================================================================== */
  class Engine {
    constructor() { this.doc = { parts: [], wires: [], byId: {} }; this.t = 0; this.dt = 1e-4; this.dtMode = 'oto'; this.k = 0; this.fails = 0; this.nsamp = 0; }
    setDoc(doc) { this.doc = doc; this.reindex(); }
    reindex() { const b = {}; this.doc.parts.forEach(P => b[P.id] = P); this.doc.byId = b; }

    /* ---- ağlar ---- */
    nets() {
      const doc = this.doc, uf = new UF(), pos = new Map();
      const addPos = (k, key) => { let a = pos.get(k); if (!a) pos.set(k, a = []); a.push(key); };
      doc.parts.forEach(P => LIB[P.type].pins.forEach((_, i) => { const key = P.id + ':' + i, p = pinPos(P, i); uf.f(key); addPos(pkey(p[0], p[1]), key); }));
      pos.forEach(a => { for (let k = 1; k < a.length; k++) uf.u(a[0], a[k]); });
      doc.wires.forEach(w => { w._pts = route(doc, w); uf.f('w:' + w.id); });
      doc.wires.forEach(w => {
        const wk = 'w:' + w.id;
        [w.a, w.b].forEach(e => {
          if (e.p != null) { if (doc.byId[e.p]) uf.u(wk, e.p + ':' + e.i); return; }
          const a = pos.get(pkey(e.x, e.y)); if (a) a.forEach(k => uf.u(wk, k));
          doc.wires.forEach(v => { if (v !== w && onPath(v._pts, e.x, e.y) >= 0) uf.u(wk, 'w:' + v.id); });
        });
      });
      // kablo uçları pin konumuna denk gelen başka kablolar (pin üzerinde birleşme)
      doc.wires.forEach(w => [w.a, w.b].forEach(e => {
        if (e.p == null) return; const p = endPos(doc, e);
        doc.wires.forEach(v => { if (v !== w && (v.a.p == null && pkey(v.a.x, v.a.y) === pkey(p[0], p[1]) || v.b.p == null && pkey(v.b.x, v.b.y) === pkey(p[0], p[1]))) uf.u('w:' + w.id, 'w:' + v.id); });
      }));
      const nets = new Map();
      const get = r => { let n = nets.get(r); if (!n) nets.set(r, n = { id: nets.size, pins: [], wires: [] }); return n; };
      doc.parts.forEach(P => LIB[P.type].pins.forEach((_, i) => get(uf.f(P.id + ':' + i)).pins.push([P, i])));
      doc.wires.forEach(w => get(uf.f('w:' + w.id)).wires.push(w));
      this.uf = uf; this.netMap = nets;
      const list = [...nets.values()];
      list.forEach(n => { n.conn = n.wires.length > 0 || n.pins.length > 1; });
      doc.parts.forEach(P => { P._net = LIB[P.type].pins.map((_, i) => nets.get(uf.f(P.id + ':' + i))); });
      doc.wires.forEach(w => { w._net = nets.get(uf.f('w:' + w.id)); });
      return list;
    }

    /* ---- kurulum ---- */
    compile() {
      const doc = this.doc; this.reindex();
      const nets = this.nets();
      // galvanik bileşenler ve referans (0 V) ağı
      const g = new UF();
      nets.forEach(n => g.f(n.id));
      doc.parts.forEach(P => {
        const d = LIB[P.type], groups = d.iso || [d.pins.map((_, i) => i)];
        groups.forEach(gr => { for (let k = 1; k < gr.length; k++) g.u(P._net[gr[0]].id, P._net[gr[k]].id); });
      });
      const rank = n => {
        let r = 0;
        n.pins.forEach(([P, i]) => { const p = LIB[P.type].pins[i]; if (p.gnd) r = Math.max(r, 4); else if (p.g) r = Math.max(r, n.conn ? 3 : 1); });
        return r + (n.conn ? 0.5 : 0);
      };
      const best = new Map();
      nets.forEach(n => { const c = g.f(n.id), r = rank(n), b = best.get(c); if (!b || r > b.r) best.set(c, { r, n }); });
      nets.forEach(n => { n.ref = best.get(g.f(n.id)).n === n; n.node = n.ref ? 0 : -1; n.key = n.pins.length ? n.pins[0][0].id + ':' + n.pins[0][1] : 'w' + (n.wires[0] || {}).id; });
      // ilişkiler: komşular, veri yolları, özel bağlantılar
      this.links(nets);
      // devre
      const C = this.C = new D.Circuit(); C.t = this.t;
      const nodeOf = n => { if (n.node < 0) n.node = C.node(); return n.node; };
      doc.parts.forEach(P => {
        const d = LIB[P.type];
        P.st = P.st || {}; P._els = [];
        const B = {
          pin: i => nodeOf(P._net[i]), conn: i => P._net[i].conn, node: () => C.node(),
          add: e => { e._p = P; P._els.push(e); return C.add(e); }
        };
        try { d.build(P, B); } catch (err) { console.error('build', P.type, err); P._err = String(err); }
      });
      C.prepare();
      // başlangıç: önceki gerilimleri taşı (yumuşak geçiş)
      if (this.lastV) nets.forEach(n => { if (n.node > 0 && this.lastV.has(n.key)) C.x[n.node] = C.xa[n.node] = this.lastV.get(n.key); });
      doc.parts.forEach(P => {
        P._pn = P._net.map(n => n.node);
        const m = new Map(); P._pn.forEach((nd, i) => { if (nd >= 0 && !m.has(nd)) m.set(nd, i); }); P._nmap = m;
        P._ic = new Float64Array(P._pn.length); P._icK = -1;
        if (!P._vs || P._vs.length !== P._pn.length) { P._vs = new Float64Array(P._pn.length); P._is = new Float64Array(P._pn.length); }
        P._va = new Float64Array(P._pn.length); P._ia = new Float64Array(P._pn.length);
        P._S = this.mkS(P);
      });
      this.netsL = nets; this.nsamp = 0; this.fails = 0; this.dirty = false;
      this.stepParts = doc.parts.filter(P => LIB[P.type].step);
      this.autoDt();
      return this;
    }

    links(nets) {
      const doc = this.doc;
      const isMcu = P => !!LIB[P.type].mcu;
      doc.parts.forEach(P => {
        const d = LIB[P.type];
        P._peers = {};
        d.pins.forEach((_, i) => { P._peers[i] = P._net[i].pins.filter(([Q]) => Q !== P).map(([Q, j]) => ({ P: Q, i: j })); });
        if (d.bus) P._bus = d.bus.every(i => P._net[i].pins.some(([Q, j]) => Q !== P && isMcu(Q) && LIB[Q.type].mcu.cap(LIB[Q.type].pins[j].n)));
        else P._bus = undefined;
      });
      const byName = (P, re) => LIB[P.type].pins.findIndex(p => re.test(p.n));
      doc.parts.forEach(P => {
        if (P.type === 'hx711') {
          const n = P._net[3]; const lc = n.pins.find(([Q, j]) => Q.type === 'yuk-hucresi' && /^A\+/.test(LIB[Q.type].pins[j].n));
          P._lc = lc ? lc[0] : null;
        }
        if (P.type === 'ds18b20') {
          const dq = byName(P, /^DQ/), vd = byName(P, /^VDD/);
          if (dq >= 0 && P._net[dq].conn) {
            const nd = P._net[dq], nv = P._net[vd];
            P._pull = doc.parts.some(Q => (Q.type === 'direnc' || Q.type === 'pot' || Q.type === 'trimpot') && ((Q._net[0] === nd && Q._net[Q._net.length - 1] === nv) || (Q._net[0] === nv && Q._net[Q._net.length - 1] === nd) || (Q._net[1] === nd && Q._net[0] === nv)));
            if (!P._pull) P._pull = nd.pins.some(([Q, j]) => isMcu(Q) && (LIB[Q.type].mcu.cfgOf(Q, LIB[Q.type].pins[j].n).m === 'pu'));
          } else P._pull = undefined;
        }
        if (P.type === 'hcsr04') {
          const ec = byName(P, /^Echo/);
          P._v33 = ec >= 0 && P._net[ec].pins.some(([Q, j]) => { const m = LIB[Q.type].mcu; if (!m) return false; const c = m.cap(LIB[Q.type].pins[j].n); return m.vnom < 4 && c && !c.ft; });
        }
      });
    }

    autoDt() {
      if (this.dtMode !== 'oto') { this.dt = +this.dtMode; return; }
      let dt = 1e-3;
      const lim = v => { if (v > 0 && v < dt) dt = v; };
      this.doc.parts.forEach(P => {
        const d = LIB[P.type];
        if (d.mcu) {
          for (const n in P._io || {}) {
            const c = d.mcu.cfgOf(P, n), f = +c.f || 0;
            if (c.m === 'pwm') lim(1 / ((f || d.mcu.pwmf) * 40));
            else if (c.m === 'tone') lim(1 / ((f || 1000) * 16));
            else if (c.m === 'servo') lim(2e-5);
            else if (c.m === 'blink') lim(1 / ((f || 1) * 200));
          }
        }
        if (P.type === 'sinyal' && P.p.w !== 'dc') lim(1 / (P.p.f * 60));
        if (P.type === 'sebeke') lim(1 / (P.p.f * 100));
        if (P.type === 'osiloskop') lim(P.p.tdiv / 40);
      });
      this.dt = Math.max(5e-6, dt);
    }

    /* ---- parça erişim nesnesi (S) ---- */
    mkS(P) {
      const self = this, C = this.C;
      const x = n => n > 0 ? C.x[n] : 0;
      return {
        get t() { return C.t; }, get dt() { return self.dt; }, get x() { return C.x; },
        v: i => x(P._pn[i]), i: i => self.pinCur(P)[i],
        vs: i => P._vs[i], is: i => P._is[i],
        el: e => { const r = C.currents(e); return r.length ? r[0] : 0; },
        nv: n => x(n), peers: i => P._peers[i] || []
      };
    }
    pinCur(P) {
      if (P._icK === this.k) return P._ic;
      const ic = P._ic, C = this.C; ic.fill(0);
      for (const e of P._els) {
        const ts = C.terms(e), cs = C.currents(e);
        for (let k = 0; k < ts.length; k++) { const j = P._nmap.get(ts[k]); if (j != null) ic[j] += cs[k]; }
      }
      P._icK = this.k; return ic;
    }

    /* ---- adım ---- */
    step() {
      const C = this.C; if (!C) return;
      const ok = C.step(this.dt);
      if (!ok) this.fails++;
      this.k++; this.t = C.t;
      for (const P of this.stepParts) { try { LIB[P.type].step(P, P._S); } catch (err) { if (!P._err) { console.error('step', P.type, err); P._err = String(err); } } }
    }
    // görüntü ortalaması için örnek al
    sample() {
      const C = this.C;
      for (const P of this.doc.parts) {
        const ic = this.pinCur(P), pn = P._pn;
        for (let i = 0; i < pn.length; i++) { P._va[i] += pn[i] > 0 ? C.x[pn[i]] : 0; P._ia[i] += ic[i]; }
      }
      this.nsamp++;
    }
    flush() {
      const n = this.nsamp;
      for (const P of this.doc.parts) {
        if (!P._va) continue;
        for (let i = 0; i < P._pn.length; i++) {
          if (n) { P._vs[i] = P._va[i] / n; P._is[i] = P._ia[i] / n; }
          else if (this.C) { P._vs[i] = P._pn[i] > 0 ? this.C.x[P._pn[i]] : 0; P._is[i] = this.pinCur(P)[i]; }
          P._va[i] = 0; P._ia[i] = 0;
        }
      }
      this.nsamp = 0;
      this.wireCurrents();
      // ağ gerilimleri (görüntü)
      (this.netsL || []).forEach(nt => {
        let v = 0, c = 0;
        nt.pins.forEach(([P, i]) => { if (P._vs) { v += P._vs[i]; c++; } });
        nt.v = c ? v / c : (nt.node > 0 && this.C ? this.C.x[nt.node] : 0);
      });
      // yeniden kurulumda kullanılmak üzere düğüm gerilimleri
      const m = new Map();
      (this.netsL || []).forEach(nt => { if (nt.node > 0 && this.C) m.set(nt.key, this.C.x[nt.node]); });
      this.lastV = m;
    }

    /* ---- kablo akımları: ağaç yaprak eleme ---- */
    wireCurrents() {
      const doc = this.doc;
      (this.netsL || []).forEach(nt => {
        if (!nt.wires.length) return;
        const inj = new Map(), adj = new Map(), edges = [];
        const V = k => { if (!adj.has(k)) { adj.set(k, []); inj.set(k, inj.get(k) || 0); } return k; };
        nt.pins.forEach(([P, i]) => { const p = pinPos(P, i), k = V(pkey(p[0], p[1])); inj.set(k, inj.get(k) - (P._is ? P._is[i] : 0)); });
        nt.wires.forEach(w => {
          const pts = w._pts, L = pathLen(pts), cuts = [0, L];
          nt.wires.forEach(v => { if (v === w) return; [v.a, v.b].forEach(e => { const p = endPos(doc, e), s = onPath(pts, p[0], p[1]); if (s > 0.5 && s < L - 0.5) cuts.push(s); }); });
          cuts.sort((a, b) => a - b);
          w._seg = [];
          for (let k = 1; k < cuts.length; k++) {
            if (cuts[k] - cuts[k - 1] < 0.5) continue;
            const sp = subPath(pts, cuts[k - 1], cuts[k]); if (!sp) continue;
            const a = V(pkey(sp[0][0], sp[0][1])), b = V(pkey(sp[sp.length - 1][0], sp[sp.length - 1][1]));
            const e = { a, b, pts: sp, I: NaN, w, done: false };
            edges.push(e); w._seg.push(e); adj.get(a).push(e); adj.get(b).push(e);
          }
        });
        const deg = new Map(); adj.forEach((l, k) => deg.set(k, l.length));
        const q = []; deg.forEach((d, k) => { if (d === 1) q.push(k); });
        while (q.length) {
          const v = q.pop(); if (deg.get(v) !== 1) continue;
          const e = adj.get(v).find(x => !x.done); if (!e) continue;
          const u = e.a === v ? e.b : e.a, f = inj.get(v);
          e.I = e.a === v ? f : -f;   // + : a→b yönünde
          e.done = true; deg.set(v, 0); inj.set(u, inj.get(u) + f);
          deg.set(u, deg.get(u) - 1); if (deg.get(u) === 1) q.push(u);
        }
        nt.wires.forEach(w => { let m = NaN; (w._seg || []).forEach(s => { if (isFinite(s.I) && !(Math.abs(s.I) <= Math.abs(m))) m = s.I; }); w._I = m; });
      });
    }

    // uyarılar (tüm parçalar)
    warnings() {
      const out = [];
      this.doc.parts.forEach(P => {
        const d = LIB[P.type];
        if (P._err) out.push({ P, t: 'Model hatası: ' + P._err });
        if (d.warn && P._S) { try { (d.warn(P, P._S) || []).forEach(t => out.push({ P, t })); } catch (e) { } }
      });
      if (this.fails > 20) out.push({ P: null, t: 'Çözücü bazı adımlarda yakınsamadı (' + this.fails + '): devrede kısa devre ya da ideal kaynak çakışması olabilir.' });
      return out;
    }
  }
  D.Engine = Engine;
})();
