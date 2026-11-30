/* Devre simülatörü · parça kütüphanesi (1/3): altyapı, pasifler, güç kaynakları, yarı iletkenler, anahtarlar, çıkış elemanları
   Parça tanımı: D.def(id, { n: ad, cat, ref, w, h, pins:[{n,x,y,d,g}], p:{varsayılan}, ui:[düzenleyiciler], draw(P,L), build(P,B), step(P,S), info(P,S), warn(P,S) }) */
(function () {
  'use strict';
  const D = window.Devre = window.Devre || {};
  const LIB = D.LIB = {};
  D.CATS = [
    ['kart', 'Mikrodenetleyici kartları'], ['guc', 'Pil, batarya ve güç kaynakları'], ['acdc', 'AC-DC, trafo ve DC-DC'], ['reg', 'Voltaj regülatörleri'],
    ['pasif', 'Direnç, kondansatör, bobin'], ['yari', 'Diyot, transistör, MOSFET'], ['led', 'LED ve göstergeler'], ['anahtar', 'Buton, anahtar, röle, sigorta'],
    ['amp', 'Yükselteç, ADC ve ölçüm IC’leri'], ['sensor', 'Sensörler'], ['cikis', 'Motor, buzzer, ekran'], ['iletisim', 'Haberleşme ve diğer modüller'], ['olcu', 'Ölçü aletleri']
  ];
  D.def = (id, o) => { o.id = id; LIB[id] = o; return o; };

  /* ---------------- biçimlendirme ---------------- */
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const PFX = [[1e9, 'G'], [1e6, 'M'], [1e3, 'k'], [1, ''], [1e-3, 'm'], [1e-6, 'µ'], [1e-9, 'n'], [1e-12, 'p']];
  function si(v, u, d) {
    if (v == null || !isFinite(v)) return '—';
    const a = Math.abs(v);
    if (a < 1e-13) return '0 ' + u;
    let p = PFX.find(x => a >= x[0] * 0.9995) || PFX[PFX.length - 1];
    const n = v / p[0];
    const dd = d != null ? d : (Math.abs(n) >= 100 ? 0 : Math.abs(n) >= 10 ? 1 : 2);
    return n.toLocaleString('tr-TR', { maximumFractionDigits: dd, minimumFractionDigits: 0 }) + ' ' + p[1] + u;
  }
  const fx = (v, d) => v == null || !isFinite(v) ? '—' : v.toLocaleString('tr-TR', { maximumFractionDigits: d == null ? 2 : d, minimumFractionDigits: d == null ? 0 : Math.min(d, 2) });
  // "4k7", "4,7k", "100n", "10M", "2u2", "0.1" → sayı
  function parseVal(s) {
    if (typeof s === 'number') return s;
    s = String(s || '').trim().replace(',', '.').replace(/\s/g, '').replace(/Ω|ohm|F|H|V|A$/gi, '');
    const m = /^(\d*\.?\d*)([pnuµmkKMG]?)(\d*)$/.exec(s);
    if (!m || (m[1] === '' && m[3] === '')) return NaN;
    const mul = { p: 1e-12, n: 1e-9, u: 1e-6, 'µ': 1e-6, m: 1e-3, '': 1, k: 1e3, K: 1e3, M: 1e6, G: 1e9 }[m[2]];
    let num = m[1];
    if (m[3]) num = (m[1] || '0') + '.' + m[3];
    return parseFloat(num) * mul;
  }
  D.si = si; D.fx = fx; D.esc = esc; D.parseVal = parseVal;

  /* ---------------- standart seriler ---------------- */
  const E6 = [1.0, 1.5, 2.2, 3.3, 4.7, 6.8], E12 = [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2];
  const E24 = [1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0, 3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1];
  const E96 = [1.00, 1.02, 1.05, 1.07, 1.10, 1.13, 1.15, 1.18, 1.21, 1.24, 1.27, 1.30, 1.33, 1.37, 1.40, 1.43, 1.47, 1.50, 1.54, 1.58, 1.62, 1.65, 1.69, 1.74, 1.78, 1.82, 1.87, 1.91, 1.96, 2.00, 2.05, 2.10, 2.15, 2.21, 2.26, 2.32, 2.37, 2.43, 2.49, 2.55, 2.61, 2.67, 2.74, 2.80, 2.87, 2.94, 3.01, 3.09, 3.16, 3.24, 3.32, 3.40, 3.48, 3.57, 3.65, 3.74, 3.83, 3.92, 4.02, 4.12, 4.22, 4.32, 4.42, 4.53, 4.64, 4.75, 4.87, 4.99, 5.11, 5.23, 5.36, 5.49, 5.62, 5.76, 5.90, 6.04, 6.19, 6.34, 6.49, 6.65, 6.81, 6.98, 7.15, 7.32, 7.50, 7.68, 7.87, 8.06, 8.25, 8.45, 8.66, 8.87, 9.09, 9.31, 9.53, 9.76];
  const series = (S, lo, hi) => { const r = []; for (let d = Math.floor(Math.log10(lo)); d <= Math.ceil(Math.log10(hi)); d++) S.forEach(m => { const v = +(m * Math.pow(10, d)).toPrecision(3); if (v >= lo * 0.999 && v <= hi * 1.001) r.push(v); }); return r; };
  D.SER = { E6, E12, E24, E96, series };

  /* ---------------- direnç renk kodu (IEC 60062) ---------------- */
  const CC = [['siyah', '#1b1b1b'], ['kahverengi', '#7b4a22'], ['kırmızı', '#c62a1f'], ['turuncu', '#ec7a17'], ['sarı', '#f1cc1c'], ['yeşil', '#2e9a3c'], ['mavi', '#2b5fc9'], ['mor', '#8040b0'], ['gri', '#8d8d8d'], ['beyaz', '#f3f3f3']];
  const GOLD = ['altın', '#c9a227'], SILV = ['gümüş', '#bfc3c7'];
  const TOLC = { 1: CC[1], 2: CC[2], 0.5: CC[5], 0.25: CC[6], 0.1: CC[7], 0.05: CC[8], 5: GOLD, 10: SILV };
  const TCC = { 100: CC[1], 50: CC[2], 15: CC[3], 25: CC[4], 10: CC[6], 5: CC[7], 1: CC[8] };
  D.TOLS = [0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 20];
  function bands(R, tol, nb, tc) {
    if (!nb || nb === 'oto') nb = tol <= 1 ? 5 : 4;
    nb = +nb;
    const sig = nb === 4 ? 2 : 3;
    if (!(R > 0)) R = 1;
    let e = Math.floor(Math.log10(R)) - (sig - 1);
    let m = Math.round(R / Math.pow(10, e));
    if (m >= Math.pow(10, sig)) { m = Math.round(m / 10); e++; }
    const digits = String(m).padStart(sig, '0').split('').map(Number);
    const mul = e === -1 ? GOLD : e === -2 ? SILV : CC[Math.max(0, Math.min(9, e))];
    const out = digits.map(d => CC[d]).concat([mul]);
    if (TOLC[tol]) out.push(TOLC[tol]);
    if (nb === 6) out.push(TCC[tc] || CC[1]);
    const exact = Math.abs(m * Math.pow(10, e) - R) / R < 1e-6;
    return { b: out, nb, exact };
  }
  D.bands = bands;

  /* ---------------- çizim yardımcıları ---------------- */
  const T = (x, y, s, o = {}) => `<text x="${x}" y="${y}" class="${o.c || 'pt'}"${o.a ? ` text-anchor="${o.a}"` : ''}${o.fs ? ` font-size="${o.fs}"` : ''}${o.fill ? ` fill="${o.fill}"` : ''}${o.w ? ` font-weight="${o.w}"` : ''}${o.rot ? ` transform="rotate(${o.rot} ${x} ${y})"` : ''}>${esc(s)}</text>`;
  const lead = (x1, y1, x2, y2) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" class="lead"/>`;
  // yan yana pin dizisi: names, kenar ('l','r','t','b'), başlangıç, adım
  function side(names, d, w, h, start, pitch) {
    pitch = pitch || 20;
    return names.map((nm, i) => {
      if (nm == null) return null;
      const o = typeof nm === 'string' ? { n: nm } : nm;
      const s = start + i * pitch;
      const p = d === 'l' ? { x: 0, y: s } : d === 'r' ? { x: w, y: s } : d === 't' ? { x: s, y: 0 } : { x: s, y: h };
      return Object.assign({ d }, o, p);
    }).filter(Boolean);
  }
  // modül / kart gövdesi + pin etiketleri
  function board(P, o) {
    const def = LIB[P.type], w = def.w, h = def.h;
    const fill = o.fill || '#1f6f4a', ink = o.ink || '#f2f2f2';
    let s = `<rect x="0" y="0" width="${w}" height="${h}" rx="${o.rx == null ? 4 : o.rx}" fill="${fill}" class="pcb"/>`;
    if (o.inner) s += o.inner;
    def.pins.forEach(p => {
      const lbl = p.l || p.n;
      if (o.nolabel) return;
      const fs = o.fs || 7.5;
      if (p.d === 'l') s += T(p.x + 7, p.y + 2.6, lbl, { c: 'pl', fill: ink, fs });
      else if (p.d === 'r') s += T(p.x - 7, p.y + 2.6, lbl, { c: 'pl', fill: ink, a: 'end', fs });
      else if (p.d === 't') s += T(p.x + 2.6, p.y + 7, lbl, { c: 'pl', fill: ink, a: 'end', rot: -90, fs });
      else s += T(p.x + 2.6, p.y - 7, lbl, { c: 'pl', fill: ink, rot: -90, fs });
    });
    if (o.title) s += T(o.tx != null ? o.tx : w / 2, o.ty != null ? o.ty : h / 2, o.title, { c: 'pttl', fill: ink, a: 'middle', fs: o.tfs || 11, w: 700 });
    if (o.sub) s += T(o.tx != null ? o.tx : w / 2, (o.ty != null ? o.ty : h / 2) + 12, o.sub, { c: 'pl', fill: ink, a: 'middle', fs: 7.5 });
    return s;
  }
  const chip = (x, y, w, h, t, o = {}) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="1.5" fill="${o.fill || '#222'}"/>` + (t ? T(x + w / 2, y + h / 2 + 3, t, { c: 'pl', a: 'middle', fill: o.ink || '#ddd', fs: o.fs || 6.5 }) : '');
  const ledDot = (x, y, on, col) => `<circle cx="${x}" cy="${y}" r="2.6" fill="${on ? col : '#444'}"${on ? ` style="filter:drop-shadow(0 0 3px ${col})"` : ''}/>`;
  D.H = { T, lead, side, board, chip, ledDot, esc, si, fx };

  /* ---------------- ortak yapı taşları ---------------- */
  // diyot parametreleri: Vf @ If için Is
  const isFor = (vf, i, n) => i / Math.exp(vf / (n * D.VT));
  D.isFor = isFor;
  // seri dirençli diyot (B: kurucu)
  function diode(B, a, k, o) {
    let m = a;
    if (o.rs) { m = B.node(); B.add({ t: 'R', a, b: m, G: 1 / o.rs }); }
    return B.add({ t: 'D', a: m, b: k, is: o.is, nv: o.n, bv: o.bv || 0 });
  }
  D.diode = diode;
  // akımı sınırlanmış sabit gerilim kaynağı (CV/CC): BI ile yumuşak doyma
  // CV (seri R0) ↔ CC (sabit akım) modları adım başına önceki çözüme göre seçilir: Newton için doğrusal kalır
  function cvcc(B, pos, neg, V, Ilim, R0) {
    const m = B.node(), ctl = { cc: false }, r0 = R0 || 0.05;
    const src = B.add({ t: 'V', a: m, b: neg, r: 0, val: typeof V === 'function' ? V : () => V });
    B.add({ t: 'R', a: m, b: pos, r: () => ctl.cc ? 1e4 : r0 });
    B.add({ t: 'I', a: m, b: pos, val: () => ctl.cc ? Ilim() : 0 });
    B.add({ t: 'BI', a: pos, b: pos, lag: true, s: [m, pos], f: v => {
      const d = v[0] - v[1];
      if (!ctl.cc && d / r0 > Ilim()) ctl.cc = true;
      else if (ctl.cc && d < 0) ctl.cc = false;
      return 0;
    } });
    return { src, m, ctl };
  }
  D.cvcc = cvcc;
  const sp = (x, s) => x / s > 30 ? x : s * Math.log1p(Math.exp(x / s));
  D.softplus = sp;
  // yumuşak min: min(a, b)
  const smin = (a, b, s) => a - sp(a - b, s || 0.02);
  D.smin = smin;

  /* ======================================================================
     PASİF ELEMANLAR
     ====================================================================== */
  const BODY = { c: '#d8c18e', m: '#82b4d6' };
  D.def('direnc', {
    n: 'Direnç', cat: 'pasif', ref: 'R', w: 50, h: 20, tags: 'resistor ohm renk kodu karbon film metal film',
    desc: 'Eksenel direnç. Renk bantları IEC 60062’ye göre değer ve toleranstan otomatik çizilir: %2–20 → 4 bant (karbon film, bej gövde), %1 ve altı → 5 bant (metal film, mavi gövde), 6 bant sıcaklık katsayısını ekler.',
    pins: [{ n: '1', x: 0, y: 10, d: 'l' }, { n: '2', x: 50, y: 10, d: 'r' }],
    p: { R: 220, tol: 5, nb: 'oto', tc: 100, P: 0.25, mc: false },
    ui: [{ k: 'R', l: 'Direnç', t: 'res' }, { k: 'tol', l: 'Tolerans', t: 'sel', o: D.TOLS.map(t => [t, '±' + fx(t) + ' %']) },
      { k: 'nb', l: 'Bant sayısı', t: 'sel', o: [['oto', 'Otomatik'], [4, '4 bant'], [5, '5 bant'], [6, '6 bant (+ sıcaklık kats.)']] },
      { k: 'tc', l: 'Sıcaklık katsayısı', t: 'sel', o: [[100, '100 ppm/K'], [50, '50 ppm/K'], [25, '25 ppm/K'], [15, '15 ppm/K'], [10, '10 ppm/K'], [5, '5 ppm/K']], show: P => +P.p.nb === 6 },
      { k: 'P', l: 'Güç', t: 'sel', o: [[0.125, '1/8 W'], [0.25, '1/4 W'], [0.5, '1/2 W'], [1, '1 W'], [2, '2 W'], [5, '5 W (taş)'], [10, '10 W (alüminyum)']] },
      { k: 'mc', l: 'Gerçek değer toleransa göre rastgele', t: 'tog' }],
    label: P => si(P.p.R, 'Ω') + (P.p.tol !== 5 ? ' ±' + fx(P.p.tol) + '%' : ''),
    real(P) {   // gerçek (toleranslı) değer
      if (!P.p.mc) return P.p.R;
      if (P.st.mcKey !== P.p.R + '/' + P.p.tol) { P.st.mcKey = P.p.R + '/' + P.p.tol; P.st.mcF = 1 + (Math.random() * 2 - 1) * P.p.tol / 100; }
      return P.p.R * P.st.mcF;
    },
    draw(P) {
      const bd = bands(P.p.R, +P.p.tol, P.p.nb, +P.p.tc);
      const big = P.p.P >= 5;
      if (big) return lead(0, 10, 8, 10) + lead(42, 10, 50, 10) + `<rect x="8" y="2" width="34" height="16" rx="2" fill="#e9e5dc" stroke="#999"/>` + T(25, 13.5, si(P.p.R, 'Ω') + ' ' + P.p.P + 'W', { a: 'middle', fs: 6.5, fill: '#333', c: 'pl' }) + (P.st.dmg ? '<path d="M12 4l26 12M38 4L12 16" stroke="#b5533c" stroke-width="2"/>' : '');
      const body = bd.nb === 4 ? BODY.c : BODY.m, x0 = 10, x1 = 40, n = bd.b.length;
      let s = lead(0, 10, x0 + 1, 10) + lead(x1 - 1, 10, 50, 10);
      s += `<path d="M${x0} 4.5q0-2.5 3-2.5h4q2 0 3 1.5h10q1-1.5 3-1.5h4q3 0 3 2.5v11q0 2.5-3 2.5h-4q-2 0-3-1.5h-10q-1 1.5-3 1.5h-4q-3 0-3-2.5z" fill="${body}" stroke="rgba(0,0,0,.35)" stroke-width=".6"/>`;
      // bantlar: değer bantları solda, tolerans sağda boşluklu
      const pos = n === 4 ? [14.5, 19, 23.5, 35.5] : n === 5 ? [14, 17.5, 21, 24.5, 35.5] : [13.5, 16.5, 19.5, 22.5, 32.5, 36];
      bd.b.forEach((c, i) => { s += `<rect x="${(pos[i] - 1.2).toFixed(1)}" y="${i === 0 || i === n - 1 ? 2.2 : 3.4}" width="2.4" height="${i === 0 || i === n - 1 ? 15.6 : 13.2}" fill="${c[1]}"/>`; });
      if (P.st.dmg) s += `<rect x="${x0}" y="2" width="30" height="16" rx="3" fill="#2a2018" opacity=".75"/>`;
      return s;
    },
    build(P, B) {
      const st = P.st, R = () => st.dmg ? 1e9 : LIB.direnc.real(P);
      P._e = { r: B.add({ t: 'R', a: B.pin(0), b: B.pin(1), r: R }) };
    },
    step(P, S) {
      const pw = Math.abs(S.v(0) - S.v(1)) * Math.abs(S.i(0));
      P.st.heat = (P.st.heat || 0) + (pw - P.p.P - (P.st.heat || 0) * 0.2) * S.dt;
      if (P.st.heat < 0) P.st.heat = 0;
      if (pw > P.p.P * 3 && P.st.heat > 0.15) P.st.dmg = 'yandı';
    },
    info(P, S) {
      const v = S.vs(0) - S.vs(1), i = S.is(0), pw = Math.abs(v * i);
      const bd = bands(P.p.R, +P.p.tol, P.p.nb, +P.p.tc);
      return [['Renk bantları', bd.b.map(c => `<i class="sw" style="background:${c[1]}"></i>${c[0]}`).join(' ') + (bd.exact ? '' : ' <small>(değer bu bant sayısıyla tam gösterilemiyor)</small>')],
        ['Gerçek değer', si(LIB.direnc.real(P), 'Ω', 3) + (P.p.mc ? ' (rastgele)' : '')],
        ['Tolerans aralığı', si(P.p.R * (1 - P.p.tol / 100), 'Ω', 3) + ' … ' + si(P.p.R * (1 + P.p.tol / 100), 'Ω', 3)],
        ['Gerilim', si(v, 'V')], ['Akım', si(i, 'A')], ['Güç', si(pw, 'W') + ' / ' + String(P.p.P).replace('.', ',') + ' W (' + fx(pw / P.p.P * 100, 0) + ' %)']];
    },
    warn(P, S) { const pw = Math.abs((S.vs(0) - S.vs(1)) * S.is(0)); return P.st.dmg ? ['Direnç aşırı güçten yandı (açık devre). Daha yüksek güçlü direnç seçin.'] : pw > P.p.P ? [`Güç sınırı aşıldı: ${si(pw, 'W')} > ${String(P.p.P).replace('.', ',')} W, direnç ısınıyor.`] : []; }
  });

  /* ---- kondansatörler ---- */
  const capVals = (lo, hi, S) => series(S || E6, lo, hi);
  const capCode = c => { const pf = c / 1e-12; if (pf < 100) return fx(pf, 1); const e = Math.floor(Math.log10(pf)) - 1; return String(Math.round(pf / Math.pow(10, e))).slice(0, 2) + e; };
  function capDef(id, o) {
    D.def(id, Object.assign({
      cat: 'pasif', ref: 'C', w: 40, h: 40,
      pins: [{ n: o.polar ? '+' : '1', x: 10, y: 40, d: 'b' }, { n: o.polar ? '−' : '2', x: 30, y: 40, d: 'b' }],
      ui: [{ k: 'C', l: 'Kapasite', t: 'val', u: 'F', o: o.vals }, { k: 'V', l: 'Gerilim dayanımı', t: 'sel', o: o.volts.map(v => [v, v + ' V']) }],
      label: P => si(P.p.C, 'F') + ' ' + P.p.V + 'V',
      build(P, B) {
        const st = P.st; if (st.vc == null) st.vc = 0;
        const e = B.add({ t: 'C', a: B.pin(0), b: B.pin(1), c: P.p.C, v: st.vc });
        e.short = !!st.dmg && st.dmg !== 'açık';
        // gerçekçi: küçük kaçak ve ESR yerine paralel kaçak direnci
        B.add({ t: 'R', a: B.pin(0), b: B.pin(1), G: o.leak ? o.leak(P.p.C) : 1e-10 });
        P._e = { c: e };
      },
      step(P, S) {
        const v = S.v(0) - S.v(1); P.st.vc = P._e.c.v;
        if (P.st.dmg) return;
        P.st.ov = (P.st.ov || 0) + ((v > P.p.V * 1.15 || (o.polar && v < -1.0)) ? S.dt : -S.dt * 0.5);
        if (P.st.ov < 0) P.st.ov = 0;
        if (P.st.ov > (o.polar ? 0.3 : 1.5)) P.st.dmg = o.polar ? 'patladı' : 'delindi';
      },
      info(P, S) { const v = S.vs(0) - S.vs(1); return [['Gerilim', si(v, 'V')], ['Akım', si(S.is(0), 'A')], ['Depolanan enerji', si(0.5 * P.p.C * v * v, 'J')], o.code ? ['Kod', capCode(P.p.C)] : null].filter(Boolean); },
      warn(P, S) {
        const v = S.vs(0) - S.vs(1), w = [];
        if (P.st.dmg) w.push(o.polar ? 'Elektrolitik kondansatör ' + (v < 0 ? 'ters bağlandığı' : 'aşırı gerilim') + ' için patladı (kısa devre oldu).' : 'Kondansatör aşırı gerilimle delindi.');
        else if (o.polar && v < -0.5) w.push('Kutuplu kondansatör ters bağlı! + bacağı yüksek gerilime gelmeli.');
        else if (v > P.p.V) w.push(`Gerilim dayanımı aşıldı (${si(v, 'V')} > ${P.p.V} V).`);
        return w;
      }
    }, o));
  }
  capDef('kond-seramik', {
    n: 'Seramik kondansatör', tags: 'capacitor ceramic mlcc 100nF 104 pF dekuplaj', code: true,
    desc: 'Kutupsuz seramik disk/MLCC. Üzerindeki 3 haneli kod pF cinsindendir (104 = 10·10⁴ pF = 100 nF). Dekuplaj, filtre ve osilatörlerde kullanılır.',
    p: { C: 100e-9, V: 50 }, vals: capVals(1e-12, 22e-6, E12), volts: [16, 25, 50, 100, 500, 1000],
    draw(P) {
      return lead(10, 40, 14, 24) + lead(30, 40, 26, 24) + `<ellipse cx="20" cy="14" rx="15" ry="12" fill="${P.st.dmg ? '#3a2a1e' : '#d08a2e'}" stroke="rgba(0,0,0,.35)"/>` + T(20, 17.5, capCode(P.p.C), { a: 'middle', fs: 9, fill: '#2a1a08', c: 'pl', w: 700 });
    }
  });
  capDef('kond-film', {
    n: 'Film (polyester) kondansatör', tags: 'capacitor film mkt polyester x2', code: true,
    desc: 'Kutupsuz polyester / polipropilen film kondansatör: düşük kayıp, kararlı değer. Ses, zamanlama ve şebeke (X2) filtrelerinde.',
    p: { C: 470e-9, V: 100 }, vals: capVals(1e-9, 10e-6, E12), volts: [63, 100, 250, 275, 400, 630],
    draw(P) { return lead(10, 40, 10, 30) + lead(30, 40, 30, 30) + `<rect x="3" y="4" width="34" height="27" rx="3" fill="${P.st.dmg ? '#333' : '#c9b13a'}" stroke="rgba(0,0,0,.3)"/>` + T(20, 15, capCode(P.p.C), { a: 'middle', fs: 8, fill: '#222', c: 'pl', w: 700 }) + T(20, 25, P.p.V + 'V', { a: 'middle', fs: 7, fill: '#222', c: 'pl' }); }
  });
  capDef('kond-elko', {
    n: 'Elektrolitik kondansatör', polar: true, tags: 'capacitor electrolytic elko polar µF filtre', leak: C => Math.min(1e-6, 0.01 * C * 1e3 + 1e-8),
    desc: 'Kutuplu alüminyum elektrolitik. Gövdedeki şeritli (−) bacak düşük gerilime bağlanır; ters bağlanırsa veya gerilim dayanımı aşılırsa patlar. Güç kaynağı filtresi ve dekuplajda.',
    p: { C: 100e-6, V: 25 }, vals: capVals(0.1e-6, 22000e-6, E6), volts: [6.3, 10, 16, 25, 35, 50, 63, 100, 160, 250, 400, 450],
    w: 40, h: 60, pins: [{ n: '+', x: 10, y: 60, d: 'b' }, { n: '−', x: 30, y: 60, d: 'b' }],
    draw(P) {
      const d = P.st.dmg;
      let s = lead(10, 60, 10, 50) + lead(30, 60, 30, 50);
      s += `<rect x="3" y="4" width="34" height="46" rx="4" fill="${d ? '#3b3b3b' : '#20406e'}"/><rect x="27" y="4" width="10" height="46" rx="3" fill="${d ? '#555' : '#9fb3cc'}"/>`;
      s += T(32, 13, '−', { a: 'middle', fs: 10, fill: '#20406e', c: 'pl', w: 700 }) + T(32, 30, '−', { a: 'middle', fs: 10, fill: '#20406e', c: 'pl', w: 700 });
      s += T(14, 22, si(P.p.C, 'F', 0).replace(' ', ''), { a: 'middle', fs: 6.5, fill: '#fff', c: 'pl', rot: -90 }) + T(22, 26, P.p.V + 'V', { a: 'middle', fs: 6.5, fill: '#fff', c: 'pl', rot: -90 });
      if (d) s += `<path d="M4 4l6 -4 4 5 5 -5 4 6 6-4 4 4" fill="none" stroke="#c8a" stroke-width="1.5"/><text x="20" y="-6" class="pl" font-size="8" fill="#b5533c" text-anchor="middle">PATLADI</text>`;
      return s;
    }
  });
  capDef('kond-tantal', {
    n: 'Tantal kondansatör', polar: true, tags: 'capacitor tantalum polar', leak: () => 1e-8,
    desc: 'Kutuplu tantal: küçük hacimde yüksek kapasite, düşük ESR. Ters gerilim ve ani akıma çok hassastır; gerilim dayanımının yarısında kullanılması önerilir.',
    p: { C: 10e-6, V: 16 }, vals: capVals(0.1e-6, 470e-6, E6), volts: [6.3, 10, 16, 20, 25, 35, 50],
    draw(P) { return lead(10, 40, 12, 28) + lead(30, 40, 28, 28) + `<path d="M20 2c9 0 14 6 14 14s-5 14-14 14-14-6-14-14 5-14 14-14z" fill="${P.st.dmg ? '#333' : '#d5a520'}"/>` + T(20, 14, '+', { a: 'middle', fs: 9, fill: '#5a3a00', c: 'pl', w: 700 }) + T(20, 24, si(P.p.C, 'F', 0).replace(' ', ''), { a: 'middle', fs: 6.5, fill: '#3a2400', c: 'pl' }); },
    warn(P, S) { const v = S.vs(0) - S.vs(1), w = []; if (P.st.dmg) w.push('Tantal kondansatör yandı (kısa devre).'); else if (v < -0.3) w.push('Tantal kondansatör ters bağlı!'); else if (v > P.p.V * 0.5) w.push('Tantalda gerilim dayanımının yarısını aşmamanız önerilir (ani akımda yanma riski).'); return w; }
  });
  capDef('kond-super', {
    n: 'Süper kondansatör', polar: true, tags: 'supercapacitor ultracapacitor farad', leak: () => 2e-6,
    desc: 'Çift katmanlı (EDLC) süper kondansatör: farad mertebesinde kapasite, düşük gerilim (2,7–5,5 V). RTC yedekleme ve kısa süreli enerji tamponu.',
    p: { C: 1, V: 5.5 }, vals: [0.1, 0.22, 0.47, 1, 1.5, 2.2, 4.7, 10, 22, 50, 100], volts: [2.7, 3, 5.5],
    draw(P) { return lead(10, 40, 10, 32) + lead(30, 40, 30, 32) + `<rect x="2" y="2" width="36" height="30" rx="15" fill="${P.st.dmg ? '#333' : '#2b2b2b'}"/>` + T(20, 15, si(P.p.C, 'F', 2).replace(' ', ''), { a: 'middle', fs: 8, fill: '#eee', c: 'pl', w: 700 }) + T(20, 25, P.p.V + 'V', { a: 'middle', fs: 7, fill: '#bbb', c: 'pl' }); }
  });

  /* ---- bobin ---- */
  D.def('bobin', {
    n: 'Bobin (indüktör)', cat: 'pasif', ref: 'L', w: 80, h: 30, tags: 'inductor coil choke henry µH mH',
    desc: 'Radyal / toroid güç bobini. DC direnci (DCR) ve doyma akımı ile. DC-DC dönüştürücü, filtre ve LC devrelerinde.',
    pins: [{ n: '1', x: 0, y: 15, d: 'l' }, { n: '2', x: 80, y: 15, d: 'r' }],
    p: { L: 100e-6, R: 0.1, I: 1 },
    ui: [{ k: 'L', l: 'Endüktans', t: 'val', u: 'H', o: series(E6, 1e-6, 1) }, { k: 'R', l: 'DC direnci (DCR)', t: 'num', u: 'Ω', min: 0, step: 0.01 }, { k: 'I', l: 'Anma akımı', t: 'num', u: 'A', min: 0.01, step: 0.1 }],
    label: P => si(P.p.L, 'H'),
    draw(P) {
      let s = lead(0, 15, 18, 15) + lead(62, 15, 80, 15) + `<rect x="18" y="3" width="44" height="24" rx="5" fill="#2a2a2a"/>`;
      for (let i = 0; i < 8; i++) s += `<path d="M${22 + i * 5} 5q3 10 0 20" stroke="#b87333" stroke-width="2.2" fill="none"/>`;
      return s + T(40, 2, si(P.p.L, 'H'), { a: 'middle', fs: 7, c: 'pl', fill: 'var(--text-2)' });
    },
    build(P, B) { if (P.st.il == null) P.st.il = 0; P._e = { l: B.add({ t: 'L', a: B.pin(0), b: B.pin(1), l: P.p.L, r: Math.max(P.p.R, 1e-4), i: P.st.il }) }; },
    step(P) { P.st.il = P._e.l.i; },
    info(P, S) { const i = S.is(0); return [['Akım', si(i, 'A')], ['Gerilim', si(S.vs(0) - S.vs(1), 'V')], ['Depolanan enerji', si(0.5 * P.p.L * i * i, 'J')]]; },
    warn(P, S) { return Math.abs(S.is(0)) > P.p.I ? ['Bobin anma akımı aşıldı: çekirdek doyar, endüktans düşer.'] : []; }
  });

  /* ---- potansiyometre ---- */
  function potDef(id, o) {
    D.def(id, Object.assign({
      cat: 'pasif', ref: 'RV', w: 60, h: 50,
      pins: [{ n: '1', x: 10, y: 50, d: 'b' }, { n: 'S (orta)', l: 'S', x: 30, y: 50, d: 'b' }, { n: '3', x: 50, y: 50, d: 'b' }],
      p: { R: 10e3, pos: 50, taper: 'lin' },
      ui: [{ k: 'pos', l: 'Mil konumu', t: 'rng', u: '%', min: 0, max: 100, step: 1, live: true }, { k: 'R', l: 'Toplam direnç', t: 'sel', o: [100, 220, 470, 1e3, 2.2e3, 4.7e3, 5e3, 10e3, 20e3, 47e3, 50e3, 100e3, 220e3, 470e3, 1e6].map(v => [v, si(v, 'Ω')]) },
        { k: 'taper', l: 'Eğri', t: 'sel', o: [['lin', 'Doğrusal (B)'], ['log', 'Logaritmik (A)']] }],
      label: P => si(P.p.R, 'Ω'),
      frac(P) { const x = Math.min(1, Math.max(0, P.p.pos / 100)); return P.p.taper === 'log' ? (Math.pow(10, 2 * x) - 1) / 99 : x; },
      build(P, B) {
        const f = () => LIB[P.type].frac(P);
        B.add({ t: 'R', a: B.pin(0), b: B.pin(1), r: () => Math.max(P.p.R * f(), 0.5) });
        B.add({ t: 'R', a: B.pin(1), b: B.pin(2), r: () => Math.max(P.p.R * (1 - f()), 0.5) });
      },
      info(P, S) { return [['Konum', fx(P.p.pos, 0) + ' %'], ['1–S direnci', si(P.p.R * LIB[P.type].frac(P), 'Ω')], ['S gerilimi', si(S.vs(1), 'V')]]; },
      click(P) { P.p.pos = (P.p.pos + 25) % 125; return true; }
    }, o));
  }
  potDef('pot', {
    n: 'Potansiyometre', tags: 'potentiometer pot ayarlı direnç 10k', dyn: true,
    desc: 'Döner potansiyometre. Orta uç (S) gerilim bölücü çıkışıdır. Üzerine tıklayarak ya da sağdaki kaydırıcıyla mili çevirin.',
    draw(P) {
      const a = (-135 + P.p.pos * 2.7) * Math.PI / 180;
      return lead(10, 50, 10, 38) + lead(30, 50, 30, 38) + lead(50, 50, 50, 38) + `<rect x="2" y="12" width="56" height="28" rx="3" fill="#1d4f8a"/><circle cx="30" cy="20" r="15" fill="#c9c9c9" stroke="#888"/><line x1="30" y1="20" x2="${30 + 12 * Math.sin(a)}" y2="${20 - 12 * Math.cos(a)}" stroke="#333" stroke-width="3" stroke-linecap="round"/>` + T(30, 46, si(P.p.R, 'Ω', 0).replace(' ', ''), { a: 'middle', fs: 7, fill: '#fff', c: 'pl' });
    }
  });
  potDef('trimpot', {
    n: 'Trimpot (çok turlu)', tags: 'trimmer trimpot 3296 ayar', dyn: true,
    desc: '3296 tipi çok turlu ayar direnci. Kartlarda kalibrasyon (ör. LM317 çıkışı, sensör eşiği) için.',
    draw(P) { return lead(10, 50, 10, 34) + lead(30, 50, 30, 34) + lead(50, 50, 50, 34) + `<rect x="4" y="6" width="52" height="28" rx="2" fill="#2b5fbf"/><circle cx="46" cy="14" r="5" fill="#d9b44a"/><line x1="42" y1="14" x2="50" y2="14" stroke="#7a5a10" stroke-width="1.5"/>` + T(22, 24, '3296W', { a: 'middle', fs: 7, fill: '#fff', c: 'pl' }) + T(22, 31, fx(P.p.pos, 0) + '%', { a: 'middle', fs: 6.5, fill: '#cde', c: 'pl' }); }
  });

  /* ======================================================================
     GÜÇ KAYNAKLARI
     ====================================================================== */
  // OCV(SOC) eğrileri
  const OCV = {
    alk: s => 1.0 + 0.6 * s - 0.1 * Math.pow(1 - s, 4) + 0.02 * s * s,
    li: s => 3.0 + 1.2 * (0.18 * Math.min(s / 0.1, 1) + 0.62 * s + 0.2 * Math.pow(s, 3)) / 1.0,
    pb: s => 11.8 + 1.0 * s,
    lfp: s => 2.9 + 0.4 * Math.min(s / 0.08, 1) + 0.05 * s + 0.15 * Math.pow(s, 8),
    cr: s => 2.0 + 1.0 * Math.pow(s, 0.4)
  };
  function battDef(id, o) {
    const curve = o.ocv; delete o.ocv;
    const baseUi = [
      ...(o.hasSwitch ? [{ k: 'on', l: 'Güç Anahtarı', t: 'chk' }] : []),
      { k: 'soc', l: 'Doluluk', t: 'rng', u: '%', min: 0, max: 100, step: 1, live: true }
    ].concat(o.ser ? [{ k: 'cell', l: 'Seri hücre sayısı', t: 'sel', o: o.ser }] : []).concat([{ k: 'hiz', l: 'Boşalma hızlandırma', t: 'sel', o: [[1, 'Gerçek (×1)'], [60, '×60 (1 dk/sn)'], [3600, '×3600 (1 sa/sn)']] }]);

    D.def(id, Object.assign({
      cat: 'guc', ref: 'BT', iso: null, w: o.w || 100, h: o.h || 40,
      pins: o.pins || [{ n: '+', x: o.w || 100, y: 20, d: 'r' }, { n: '−', x: 0, y: 20, d: 'l', g: true }],
      p: Object.assign({ soc: 100, cell: o.cells || 1, hiz: 1 }, o.hasSwitch ? { on: 1 } : {}),
      ui: baseUi,
      label: P => fx(LIB[P.type].ocv(P), 2) + ' V',
      ocv(P) {
        if (P.p.on !== undefined && !P.p.on) return 0;
        return curve(Math.max(0, P.p.soc / 100)) * (o.ser ? +P.p.cell : 1) * (o.mul || 1);
      },
      build(P, B) {
        const st = P.st;
        P._e = {
          v: B.add({
            t: 'V', a: B.pin(0), b: B.pin(1),
            r: o.r * (o.ser ? +P.p.cell : 1),
            val: () => (st.dmg || (P.p.on !== undefined && !P.p.on)) ? 0 : LIB[P.type].ocv(P)
          })
        };
      },
      step(P, S) {
        const i = -S.el(P._e.v);  // dışarı verilen akım
        if (P.p.on === undefined || P.p.on) {
          P.p.soc = Math.max(0, Math.min(100, P.p.soc - i * S.dt * P.p.hiz / (o.mah * 3.6) * 100));
        }
        P.st.iout = i;
      },
      info(P, S) {
        const i = P.st.iout || 0, v = S.vs(0) - S.vs(1);
        const rem = i > 1e-4 ? (P.p.soc / 100 * o.mah / 1000) / i : null;
        const res = [
          ['Açık devre gerilimi', fx(LIB[P.type].ocv(P), 3) + ' V'],
          ['Uç gerilimi', fx(v, 3) + ' V'],
          ['Verilen akım', si(i, 'A')],
          ['Güç', si(v * i, 'W')],
          ['Kapasite', o.mah + ' mAh · iç direnç ' + si(o.r * (o.ser ? +P.p.cell : 1), 'Ω')],
          ['Kalan süre (bu akımla)', rem == null ? '—' : rem > 48 ? fx(rem / 24, 1) + ' gün' : rem > 1 ? fx(rem, 1) + ' saat' : fx(rem * 60, 0) + ' dk']
        ];
        if (P.p.on !== undefined) {
          res.unshift(['Anahtar Durumu', P.p.on ? 'AÇIK (ON)' : 'KAPALI (OFF)']);
        }
        return res;
      },
      warn(P) {
        const i = P.st.iout || 0, w = [];
        if (i > o.imax) w.push(`Pilden çekilen akım çok yüksek (${si(i, 'A')} > ${si(o.imax, 'A')}): kısa devre veya aşırı yük, ısınır.`);
        if (P.p.soc < 5) w.push('Pil bitmek üzere.');
        if (i < -0.01 && !o.charge) w.push('Bu pile akım geri basılıyor (şarj edilemez pil).');
        return w;
      }
    }, o));
  }
  const cyl = (w, body, cap, txt, sub) => `<rect x="6" y="6" width="${w - 14}" height="28" rx="5" fill="${body}"/><rect x="${w - 10}" y="13" width="6" height="14" rx="1.5" fill="#c8c8c8"/><rect x="6" y="6" width="${(w - 14) * 0.18}" height="28" rx="5" fill="${cap}"/>` + T(w / 2 + 4, 19, txt, { a: 'middle', fs: 9, fill: '#fff', c: 'pttl', w: 700 }) + T(w / 2 + 4, 29, sub, { a: 'middle', fs: 6.5, fill: '#ddd', c: 'pl' });
  const socBar = (P, x, y, w) => `<rect x="${x}" y="${y}" width="${w}" height="3" fill="#0006"/><rect x="${x}" y="${y}" width="${w * P.p.soc / 100}" height="3" fill="${P.p.soc > 20 ? '#7e9a5a' : '#b5533c'}"/>`;

  // Yuva çizim yardımcıları (helezon yay, temas sacı, kablo kuyruğu)
  const svgCoil = (x, y, w, h) => {
    let d = `M ${x} ${y + h * 0.25}`;
    const n = 5, step = w / n;
    for (let c = 0; c < n; c++) {
      const cx1 = x + (c + 0.2) * step, cy1 = y;
      const cx2 = x + (c + 0.8) * step, cy2 = y + h;
      const ex = x + (c + 1) * step, ey = y + h * 0.5;
      d += ` C ${cx1} ${cy1}, ${cx2} ${cy2}, ${ex} ${ey}`;
    }
    return `<path d="${d}" fill="none" stroke="#d4dbe4" stroke-width="2.2" stroke-linecap="round"/><path d="${d}" fill="none" stroke="#636c78" stroke-width="1.1" stroke-linecap="round"/>`;
  };
  const svgPlate = (x, y, w, h) => `
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="1" fill="#b8c0cc" stroke="#7e8692" stroke-width="0.8"/>
    <circle cx="${x + w / 2}" cy="${y + h / 2}" r="${Math.min(w, h) * 0.35}" fill="#edf2f7" stroke="#9aa2af" stroke-width="0.7"/>
  `;
  const svgWireLead = (x1, y1, x2, y2, col) => `
    <line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${col}" stroke-width="3" stroke-linecap="round"/>
    <line x1="${x2 - 3}" y1="${y2}" x2="${x2}" y2="${y2}" stroke="#d8dfe8" stroke-width="1.6"/>
  `;

  // 1×AA Kalem Pil (Tekli)
  battDef('pil-aa', {
    n: 'AA kalem pil (1,5 V)', tags: 'battery aa alkaline kalem 1.5v', r: 0.15, mah: 2500, imax: 2, ocv: OCV.alk, dyn: true,
    desc: 'Alkalin AA (LR6): 1,5 V, ≈ 2500 mAh, iç direnç ≈ 0,15 Ω. Gerilim boşaldıkça 1,0 V’a iner.',
    draw: P => cyl(100, '#222', '#c9a227', 'AA 1,5V', 'ALKALİN') + socBar(P, 30, 36, 50)
  });

  // 1×AA Tekli Pil Yuvası (Yaylı, nikel saclı ve kablolu)
  battDef('pil-aa-yuva', {
    n: '1×AA pil yuvası (1,5 V)', tags: 'battery holder 1xaa 1.5v pil yuvasi kalem kablolu yayli', r: 0.15, mah: 2500, imax: 2, ocv: OCV.alk, dyn: true,
    w: 100, h: 44,
    pins: [{ n: '+ (kırmızı)', l: '+', x: 100, y: 14, d: 'r' }, { n: '− (siyah)', l: '−', x: 100, y: 30, d: 'r', g: true }],
    desc: '1×AA mat siyah ABS pil yuvası: Konik çelik helezon yaylı eksi kutup, preslenmiş nikel yaprak kontaklı artı kutup ve kırmızı/siyah kablo çıkışları.',
    draw: P => `
      <!-- Siyah ABS Plastik Kasa -->
      <rect x="2" y="3" width="86" height="38" rx="4" fill="#181a1d" stroke="#2c3036" stroke-width="1.5"/>
      <rect x="7" y="7" width="76" height="30" rx="2" fill="#101114"/>
      <!-- Vida Delikleri & Polarite İşaretleri -->
      <circle cx="20" cy="22" r="2.5" fill="#08090a" stroke="#25282d" stroke-width="1"/>
      <circle cx="70" cy="22" r="2.5" fill="#08090a" stroke="#25282d" stroke-width="1"/>
      ${T(17, 24, '−', { a: 'middle', fs: 9, fill: '#4a505a', w: 800 })}
      ${T(73, 24, '+', { a: 'middle', fs: 9, fill: '#4a505a', w: 800 })}
      <!-- Katot (-) Helezon Yay & Anot (+) Kontak Sacı -->
      ${svgCoil(7, 14, 10, 16)}
      ${svgPlate(79, 14, 4, 16)}
      <!-- AA Alkalin Pil Gövdesi -->
      <rect x="17" y="11" width="46" height="22" rx="3" fill="#222428"/>
      <rect x="63" y="11" width="16" height="22" rx="2" fill="#cda22b"/>
      <rect x="79" y="17" width="3" height="10" rx="1.5" fill="#e0e4ea"/>
      ${T(44, 21, 'AA 1.5V', { a: 'middle', fs: 7.5, fill: '#fff', c: 'pttl', w: 700 })}
      ${T(44, 29, 'ALKALİNE', { a: 'middle', fs: 5.5, fill: '#ccc', c: 'pl' })}
      <!-- Çıkış Kabloları -->
      ${svgWireLead(86, 14, 100, 14, '#e02424')}
      ${svgWireLead(86, 30, 100, 30, '#1c1e21')}
      ${lead(90, 14, 100, 14)}
      ${lead(90, 30, 100, 30)}
      ${socBar(P, 25, 37, 40)}
    `
  });

  // AAA İnce Pil
  battDef('pil-aaa', {
    n: 'AAA ince pil (1,5 V)', tags: 'battery aaa alkaline 1.5v', r: 0.25, mah: 1100, imax: 1, ocv: OCV.alk, dyn: true, w: 80,
    desc: 'Alkalin AAA (LR03): 1,5 V, ≈ 1100 mAh.',
    draw: P => cyl(80, '#3a3a3a', '#b0b0b0', 'AAA', '1,5V') + socBar(P, 24, 36, 40)
  });

  // 2×AA Pil Yuvası & Kutusu (3 V)
  const draw2AABox = P => `
    <!-- Siyah ABS Plastik Kasa -->
    <rect x="2" y="2" width="86" height="52" rx="4" fill="#181a1d" stroke="#2c3036" stroke-width="1.5"/>
    <!-- Orta Bölme Kaburgası -->
    <line x1="4" y1="28" x2="86" y2="28" stroke="#2d3137" stroke-width="2"/>
    <!-- Montaj Vida Delikleri -->
    <circle cx="45" cy="28" r="2.8" fill="#08090a" stroke="#25282d" stroke-width="1"/>
    <!-- Üst Bölme (Hücre 1: solda -, sağda +) -->
    <rect x="6" y="5" width="78" height="20" rx="2" fill="#101114"/>
    ${svgCoil(6, 8, 9, 14)}
    ${svgPlate(80, 8, 4, 14)}
    <rect x="15" y="7" width="46" height="16" rx="2" fill="#222428"/>
    <rect x="61" y="7" width="18" height="16" rx="1.5" fill="#cda22b"/>
    <rect x="79" y="11" width="3" height="8" rx="1" fill="#e0e4ea"/>
    ${T(40, 18, 'AA 1.5V +', { a: 'middle', fs: 6.5, fill: '#fff', c: 'pttl', w: 700 })}
    <!-- Alt Bölme (Hücre 2: ters yön, solda +, sağda -) -->
    <rect x="6" y="31" width="78" height="20" rx="2" fill="#101114"/>
    ${svgPlate(6, 34, 4, 14)}
    ${svgCoil(75, 34, 9, 14)}
    <rect x="12" y="33" width="18" height="16" rx="1.5" fill="#cda22b"/>
    <rect x="30" y="33" width="45" height="16" rx="2" fill="#222428"/>
    <rect x="8" y="37" width="3" height="8" rx="1" fill="#e0e4ea"/>
    ${T(52, 44, '+ 1.5V AA', { a: 'middle', fs: 6.5, fill: '#fff', c: 'pttl', w: 700 })}
    <!-- Soldaki Seri Bağlantı Ara Köprü Sacı -->
    <path d="M 5 15 L 3 15 L 3 41 L 5 41" stroke="#b0b8c2" stroke-width="2" fill="none"/>
    <!-- Çıkış Kabloları (Sağ kenar) -->
    ${svgWireLead(86, 16, 100, 16, '#e02424')}
    ${svgWireLead(86, 40, 100, 40, '#1c1e21')}
    ${lead(90, 16, 100, 16)}
    ${lead(90, 40, 100, 40)}
    ${socBar(P, 25, 50, 40)}
  `;

  battDef('pil-2aa', {
    n: '2×AA pil yuvası (3 V)', tags: 'battery holder 2xaa 3v seri pil kutusu', r: 0.3, mah: 2500, imax: 2, ocv: s => 2 * OCV.alk(s), dyn: true,
    w: 100, h: 56,
    pins: [{ n: '+ (kırmızı)', l: '+', x: 100, y: 16, d: 'r' }, { n: '− (siyah)', l: '−', x: 100, y: 40, d: 'r', g: true }],
    desc: 'Seri 2 adet AA pil yuvası: 3 V. Çift bölmeli ABS plastik kasa, helezon yay ve nikel sac ara köprüler, kırmızı/siyah kablolu.',
    draw: draw2AABox
  });

  battDef('pil-2aa-yuva', {
    n: '2×AA pil yuvası (3 V)', tags: 'battery holder 2xaa 3v seri pil kutusu', r: 0.3, mah: 2500, imax: 2, ocv: s => 2 * OCV.alk(s), dyn: true,
    w: 100, h: 56,
    pins: [{ n: '+ (kırmızı)', l: '+', x: 100, y: 16, d: 'r' }, { n: '− (siyah)', l: '−', x: 100, y: 40, d: 'r', g: true }],
    desc: 'Seri 2 adet AA pil yuvası: 3 V. Çift bölmeli ABS plastik kasa, helezon yay ve nikel sac ara köprüler, kırmızı/siyah kablolu.',
    draw: draw2AABox
  });

  // 4×AA Seri Pil Kutusu (6 V)
  const draw4AABox = P => `
    <!-- Siyah ABS Plastik Kasa -->
    <rect x="2" y="2" width="94" height="64" rx="4" fill="#181a1d" stroke="#2c3036" stroke-width="1.5"/>
    <!-- 4 Bölme Kaburgaları -->
    <line x1="4" y1="18" x2="94" y2="18" stroke="#2d3137" stroke-width="1.5"/>
    <line x1="4" y1="34" x2="94" y2="34" stroke="#2d3137" stroke-width="1.5"/>
    <line x1="4" y1="50" x2="94" y2="50" stroke="#2d3137" stroke-width="1.5"/>
    <!-- Montaj Vida Delikleri -->
    <circle cx="49" cy="26" r="2.5" fill="#08090a" stroke="#25282d" stroke-width="1"/>
    <circle cx="49" cy="42" r="2.5" fill="#08090a" stroke="#25282d" stroke-width="1"/>
    <!-- Bölme 1 (Sol -, Sağ +) -->
    ${svgCoil(5, 5, 8, 11)}
    ${svgPlate(88, 5, 3, 11)}
    <rect x="13" y="4" width="53" height="12" rx="1.5" fill="#222428"/>
    <rect x="66" y="4" width="21" height="12" rx="1.5" fill="#cda22b"/>
    <!-- Bölme 2 (Sol +, Sağ -) -->
    ${svgPlate(5, 21, 3, 11)}
    ${svgCoil(83, 21, 8, 11)}
    <rect x="9" y="20" width="21" height="12" rx="1.5" fill="#cda22b"/>
    <rect x="30" y="20" width="53" height="12" rx="1.5" fill="#222428"/>
    <!-- Bölme 3 (Sol -, Sağ +) -->
    ${svgCoil(5, 37, 8, 11)}
    ${svgPlate(88, 37, 3, 11)}
    <rect x="13" y="36" width="53" height="12" rx="1.5" fill="#222428"/>
    <rect x="66" y="36" width="21" height="12" rx="1.5" fill="#cda22b"/>
    <!-- Bölme 4 (Sol +, Sağ -) -->
    ${svgPlate(5, 53, 3, 11)}
    ${svgCoil(83, 53, 8, 11)}
    <rect x="9" y="52" width="21" height="12" rx="1.5" fill="#cda22b"/>
    <rect x="30" y="52" width="53" height="12" rx="1.5" fill="#222428"/>
    <!-- Seri Bağlantı Ara Köprüleri -->
    <path d="M 4 10 L 2 10 L 2 26 L 4 26" stroke="#b0b8c2" stroke-width="1.8" fill="none"/>
    <path d="M 92 26 L 94 26 L 94 42 L 92 42" stroke="#b0b8c2" stroke-width="1.8" fill="none"/>
    <path d="M 4 42 L 2 42 L 2 58 L 4 58" stroke="#b0b8c2" stroke-width="1.8" fill="none"/>
    <!-- Çıkış Kabloları -->
    ${svgWireLead(94, 10, 108, 10, '#e02424')}
    ${svgWireLead(94, 58, 108, 58, '#1c1e21')}
    ${lead(96, 10, 108, 10)}
    ${lead(96, 58, 108, 58)}
    ${socBar(P, 30, 62, 48)}
  `;

  battDef('pil-4aa', {
    n: '4×AA pil yuvası (6 V)', tags: 'battery holder 4xaa 6v pil kutusu', r: 0.6, mah: 2500, imax: 2, ocv: s => 4 * OCV.alk(s), dyn: true,
    w: 108, h: 68,
    pins: [{ n: '+ (kırmızı)', l: '+', x: 108, y: 10, d: 'r' }, { n: '− (siyah)', l: '−', x: 108, y: 58, d: 'r', g: true }],
    desc: 'Seri 4 adet AA: 6 V. 4 bölmeli ABS kasa, ara helezon yay köprüleri, kırmızı/siyah kablolu.',
    draw: draw4AABox
  });

  battDef('pil-4aa-yuva', {
    n: '4×AA pil yuvası (6 V)', tags: 'battery holder 4xaa 6v pil kutusu', r: 0.6, mah: 2500, imax: 2, ocv: s => 4 * OCV.alk(s), dyn: true,
    w: 108, h: 68,
    pins: [{ n: '+ (kırmızı)', l: '+', x: 108, y: 10, d: 'r' }, { n: '− (siyah)', l: '−', x: 108, y: 58, d: 'r', g: true }],
    desc: 'Seri 4 adet AA: 6 V. 4 bölmeli ABS kasa, ara helezon yay köprüleri, kırmızı/siyah kablolu.',
    draw: draw4AABox
  });

  // 9 V Pil (6LR61 Standart Tekil Pil)
  battDef('pil-9v', {
    n: '9 V pil', tags: 'battery 9v pp3 6lr61', r: 1.7, mah: 550, imax: 0.5, ocv: s => 6 * OCV.alk(s), dyn: true, w: 60, h: 80,
    pins: [{ n: '+', x: 20, y: 0, d: 't' }, { n: '−', x: 40, y: 0, d: 't', g: true }],
    desc: '9 V (6LR61) pil: ≈ 550 mAh, iç direnç ≈ 1,5–2 Ω. Motor ve röle gibi yüksek akımlı yükler için uygun değildir.',
    draw: P => `<rect x="4" y="12" width="52" height="66" rx="3" fill="#2a2a2a"/><rect x="4" y="12" width="52" height="20" fill="#c9a227"/><rect x="13" y="2" width="14" height="10" rx="2" fill="#bbb"/><path d="M33 4h14v8H33z" fill="#bbb"/>` + T(30, 50, '9V', { a: 'middle', fs: 14, fill: '#fff', c: 'pttl', w: 800 }) + T(30, 62, 'ALKALİN', { a: 'middle', fs: 7, fill: '#bbb', c: 'pl' }) + socBar(P, 12, 70, 36)
  });

  // 9 V Kutulu Pil Yuvası (Açma / Kapama ON-OFF Sürgülü Anahtarlı)
  battDef('pil-9v-yuva', {
    n: '9 V kutulu pil yuvası (ON/OFF)', tags: 'battery holder 9v box switch anahtarli kutu klipsli', r: 1.7, mah: 550, imax: 0.5, ocv: s => 6 * OCV.alk(s), dyn: true,
    hasSwitch: true,
    w: 84, h: 64,
    pins: [{ n: '+ (kırmızı)', l: '+', x: 84, y: 20, d: 'r' }, { n: '− (siyah)', l: '−', x: 84, y: 44, d: 'r', g: true }],
    desc: 'Kutulu 9 V pil yuvası: Entegre minyatür sürgülü açma/kapama (ON/OFF) anahtarı, kapaklı ABS kasa ve kırmızı/siyah kablo çıkışları.',
    draw: P => {
      const swOn = P.p.on !== undefined ? P.p.on : 1;
      return `
        <!-- Siyah ABS Kutu Gövdesi -->
        <rect x="2" y="2" width="70" height="60" rx="5" fill="#181a1d" stroke="#2c3036" stroke-width="1.5"/>
        <rect x="6" y="6" width="62" height="52" rx="3" fill="#121316"/>
        <!-- Kapak Ray / Çıkıntı Çizgileri -->
        <line x1="8" y1="24" x2="48" y2="24" stroke="#24272c" stroke-width="1"/>
        <line x1="8" y1="42" x2="48" y2="42" stroke="#24272c" stroke-width="1"/>
        <!-- 9V Etiketi -->
        ${T(28, 33, '9V BOX', { a: 'middle', fs: 8.5, fill: '#e0e4ea', c: 'pttl', w: 700 })}
        ${T(28, 41, '6LR61', { a: 'middle', fs: 6, fill: '#888f98', c: 'pl' })}
        <!-- Entegre Sürgülü ON/OFF Switch -->
        <rect x="52" y="10" width="14" height="44" rx="2" fill="#2b2e34" stroke="#484d56" stroke-width="1"/>
        <rect x="54" y="${swOn ? 12 : 32}" width="10" height="20" rx="2" fill="${swOn ? '#d32f2f' : '#555a64'}" stroke="#fff" stroke-width="0.8"/>
        <line x1="56" y1="${swOn ? 22 : 42}" x2="62" y2="${swOn ? 22 : 42}" stroke="#fff" stroke-width="1.5"/>
        ${T(59, 9, 'ON', { a: 'middle', fs: 5, fill: swOn ? '#4caf50' : '#777', w: 700 })}
        ${T(59, swOn ? 59 : 59, 'OFF', { a: 'middle', fs: 5, fill: !swOn ? '#e53935' : '#777', w: 700 })}
        <!-- Çıkış Kabloları -->
        ${svgWireLead(72, 20, 84, 20, '#e02424')}
        ${svgWireLead(72, 44, 84, 44, '#1c1e21')}
        ${lead(74, 20, 84, 20)}
        ${lead(74, 44, 84, 44)}
        ${socBar(P, 10, 52, 38)}
      `;
    }
  });

  // CR2032 Düğme Pil (Tekil)
  battDef('pil-cr2032', {
    n: 'CR2032 düğme pil (3 V)', tags: 'coin cell cr2032 lithium 3v', r: 15, mah: 220, imax: 0.015, ocv: OCV.cr, dyn: true, w: 60, h: 60,
    pins: [{ n: '+', x: 60, y: 30, d: 'r' }, { n: '−', x: 0, y: 30, d: 'l', g: true }],
    desc: 'Lityum düğme pil: 3 V, 220 mAh. İç direnci çok yüksek (≈ 10–20 Ω); sürekli birkaç mA’dan fazla akım veremez. RTC, uzaktan kumanda, küçük LED.',
    draw: P => `<circle cx="30" cy="30" r="26" fill="#c9cdd2" stroke="#8a8f95"/><circle cx="30" cy="30" r="21" fill="none" stroke="#a9aeb4"/>` + T(30, 30, 'CR2032', { a: 'middle', fs: 8, fill: '#333', c: 'pttl' }) + T(30, 40, '+ 3V', { a: 'middle', fs: 7, fill: '#555', c: 'pl' }) + socBar(P, 15, 48, 30)
  });

  // CR2032 Düğme Pil SMD/DIP Yuvası
  battDef('pil-cr2032-yuva', {
    n: 'CR2032 düğme pil yuvası (3 V)', tags: 'battery holder cr2032 coin cell yuva socket dip smd', r: 15, mah: 220, imax: 0.015, ocv: OCV.cr, dyn: true,
    w: 60, h: 60,
    pins: [{ n: '+ (üst klips)', l: '+', x: 60, y: 30, d: 'r' }, { n: '− (taban)', l: '−', x: 0, y: 30, d: 'l', g: true }],
    desc: 'CR2032 lityum düğme pil yuvası: DIP/SMD montajlı, nikel kaplı yay klipsi ve merkez taban kontağı.',
    draw: P => `
      <!-- Termoplastik Siyah Yuva Gövdesi -->
      <path d="M 12 10 C 20 4, 40 4, 48 10 C 56 18, 56 42, 48 50 C 40 56, 20 56, 12 50 C 4 42, 4 18, 12 10 Z" fill="#181a1d" stroke="#2c3036" stroke-width="1.5"/>
      <!-- Taban Nikel Kontağı (-) -->
      <circle cx="30" cy="30" r="10" fill="#a0a8b4" stroke="#717882" stroke-width="0.8"/>
      <!-- CR2032 Metalik Pil Diski -->
      <circle cx="30" cy="30" r="21" fill="#d9dee6" stroke="#9aa2af" stroke-width="1"/>
      <circle cx="30" cy="30" r="17" fill="none" stroke="#b0b8c4" stroke-width="0.8"/>
      ${T(30, 26, 'CR2032', { a: 'middle', fs: 7.5, fill: '#2e333a', c: 'pttl', w: 700 })}
      ${T(30, 35, '+ 3V', { a: 'middle', fs: 6.5, fill: '#48505a', c: 'pl' })}
      <!-- Üst Çelik Yay Klipsi (+) -->
      <path d="M 46 22 L 36 28 L 36 32 L 46 38" fill="none" stroke="#cfd6e0" stroke-width="2.5" stroke-linecap="round"/>
      <circle cx="36" cy="30" r="2.2" fill="#e8edf5"/>
      <!-- DIP/SMD Lehim Kanatları -->
      ${lead(0, 30, 8, 30)}
      ${lead(52, 30, 60, 30)}
      <rect x="0" y="27" width="8" height="6" fill="#c0c7d2" stroke="#757c88" stroke-width="0.7"/>
      <rect x="52" y="27" width="8" height="6" fill="#c0c7d2" stroke="#757c88" stroke-width="0.7"/>
      ${socBar(P, 18, 48, 24)}
    `
  });

  // 18650 Li-ion Tekil Hücre
  battDef('pil-18650', {
    n: '18650 Li-ion hücre', tags: 'battery 18650 li-ion lithium 3.7v', r: 0.05, mah: 2600, imax: 10, ocv: OCV.li, dyn: true, charge: true,
    desc: 'Li-ion 18650: nominal 3,6–3,7 V (dolu 4,2 V, boş 3,0 V), ≈ 2600 mAh, iç direnç ≈ 50 mΩ. 3,0 V altına boşaltılmamalı; koruma kartı ile kullanın.',
    draw: P => cyl(100, '#2f7d4a', '#2c2c2c', '18650', 'Li-ion 3,7V') + socBar(P, 30, 36, 50),
    warn(P) { const w = []; if (LIB['pil-18650'].ocv(P) < 3.05) w.push('Li-ion hücre aşırı boşaldı (< 3,0 V): kalıcı kapasite kaybı riski.'); if ((P.st.iout || 0) > 10) w.push('18650’den çekilen akım hücrenin sürekli deşarj sınırını (≈ 10 A) aşıyor.'); return w; }
  });

  // 18650 Li-ion Pil Yuvası (1S 3.7V / 2S 7.4V)
  battDef('pil-18650-yuva', {
    n: '18650 Li-ion pil yuvası (1S/2S)', tags: 'battery holder 18650 li-ion 3.7v 7.4v yuva yayli kablolu', r: 0.05, mah: 2600, imax: 10, ocv: OCV.li, dyn: true, charge: true,
    ser: [[1, '1S · 1×18650 (3,7 V nominal)'], [2, '2S · 2×18650 (7,4 V nominal)']],
    w: 108, h: 54,
    pins: [{ n: '+ (kırmızı)', l: '+', x: 108, y: 16, d: 'r' }, { n: '− (siyah)', l: '−', x: 108, y: 38, d: 'r', g: true }],
    desc: 'Endüstriyel 18650 Li-ion pil yuvası: Kalın etli mat siyah ABS gövde, altın/nikel yaprak yay kontaklar ve kalın silikon kablo çıkışları. 1S veya 2S seri mod.',
    draw: P => {
      const is2S = +P.p.cell === 2;
      return `
        <!-- Ağır Hizmet Mat Siyah ABS Kasa -->
        <rect x="2" y="3" width="94" height="48" rx="4" fill="#181a1d" stroke="#2c3036" stroke-width="1.5"/>
        <line x1="4" y1="27" x2="94" y2="27" stroke="#26292f" stroke-width="1.8"/>
        <!-- Montaj Delikleri -->
        <circle cx="22" cy="27" r="2.8" fill="#08090a" stroke="#25282d" stroke-width="1"/>
        <circle cx="76" cy="27" r="2.8" fill="#08090a" stroke="#25282d" stroke-width="1"/>
        <!-- Hücre 1 (Yeşil INR18650) -->
        <rect x="7" y="6" width="84" height="18" rx="2" fill="#101114"/>
        ${svgCoil(7, 8, 9, 14)}
        ${svgPlate(86, 8, 4, 14)}
        <rect x="16" y="7" width="67" height="16" rx="2.5" fill="#249957"/>
        <rect x="83" y="11" width="3.5" height="8" rx="1.5" fill="#e0e4ea"/>
        ${T(48, 18, 'INR18650 · 3.7V', { a: 'middle', fs: 6.8, fill: '#fff', c: 'pttl', w: 700 })}
        <!-- Hücre 2 (2S ise dolu, 1S ise boş yuva izi) -->
        <rect x="7" y="30" width="84" height="18" rx="2" fill="#101114"/>
        ${is2S ? `
          ${svgPlate(7, 32, 4, 14)}
          ${svgCoil(82, 32, 9, 14)}
          <rect x="14" y="31" width="68" height="16" rx="2.5" fill="#249957"/>
          <rect x="10.5" y="35" width="3.5" height="8" rx="1.5" fill="#e0e4ea"/>
          ${T(48, 42, 'INR18650 · 3.7V', { a: 'middle', fs: 6.8, fill: '#fff', c: 'pttl', w: 700 })}
          <path d="M 5 15 L 3 15 L 3 39 L 5 39" stroke="#d4af37" stroke-width="2" fill="none"/>
        ` : `
          ${T(48, 41, '— 2. YUVA BOŞ (1S) —', { a: 'middle', fs: 6, fill: '#3d444f', c: 'pl' })}
          ${T(18, 41, '−', { a: 'middle', fs: 8, fill: '#3a404a', w: 700 })}
          ${T(80, 41, '+', { a: 'middle', fs: 8, fill: '#3a404a', w: 700 })}
        `}
        <!-- Kalın Silikon Çıkış Kabloları -->
        ${svgWireLead(96, 16, 108, 16, '#e02424')}
        ${svgWireLead(96, 38, 108, 38, '#1c1e21')}
        ${lead(98, 16, 108, 16)}
        ${lead(98, 38, 108, 38)}
        ${socBar(P, 28, 48, 44)}
      `;
    },
    warn(P) {
      const w = [];
      if (LIB['pil-18650-yuva'].ocv(P) < (3.05 * (P.p.cell || 1))) w.push('Li-ion hücre aşırı boşaldı (< 3,0 V): kalıcı kapasite kaybı riski.');
      if ((P.st.iout || 0) > 10) w.push('18650’den çekilen akım hücrenin sürekli deşarj sınırını (≈ 10 A) aşıyor.');
      return w;
    }
  });
  battDef('lipo', {
    n: 'LiPo batarya (1S–6S)', tags: 'lipo battery 2s 3s 4s drone rc', r: 0.012, mah: 2200, imax: 60, ocv: OCV.li, dyn: true, charge: true, ser: [[1, '1S · 3,7 V'], [2, '2S · 7,4 V'], [3, '3S · 11,1 V'], [4, '4S · 14,8 V'], [6, '6S · 22,2 V']],
    w: 110, h: 50, pins: [{ n: '+ (kırmızı)', l: '+', x: 110, y: 15, d: 'r' }, { n: '− (siyah)', l: '−', x: 110, y: 35, d: 'r', g: true }],
    desc: 'Lityum polimer paket (drone, RC): hücre başına 3,7 V nominal, 4,2 V dolu. Çok yüksek akım verebilir; kısa devre yangın riskidir.',
    draw: P => `<rect x="2" y="4" width="92" height="42" rx="4" fill="#9aa3ad"/><rect x="2" y="4" width="92" height="12" fill="#c43f2f"/>` + T(48, 13.5, P.p.cell + 'S LiPo', { a: 'middle', fs: 8, fill: '#fff', c: 'pttl', w: 700 }) + T(48, 30, fx(LIB.lipo.ocv(P), 1) + ' V', { a: 'middle', fs: 11, fill: '#222', c: 'pttl', w: 700 }) + T(48, 41, '2200 mAh', { a: 'middle', fs: 7, fill: '#333', c: 'pl' }) + lead(94, 15, 110, 15) + lead(94, 35, 110, 35) + socBar(P, 12, 47, 72),
    warn(P) { const w = []; const v = LIB.lipo.ocv(P) / P.p.cell; if (v < 3.3) w.push('LiPo hücre gerilimi 3,3 V altında: deşarjı durdurun.'); if ((P.st.iout || 0) > 30) w.push('Çok yüksek akım: kablo ve konnektörler ısınır.'); return w; }
  });
  battDef('aku-12v', {
    n: '12 V kurşun-asit akü (7 Ah)', tags: 'lead acid battery sla 12v aku', r: 0.025, mah: 7000, imax: 30, ocv: OCV.pb, dyn: true, charge: true, w: 110, h: 70,
    pins: [{ n: '+', x: 30, y: 0, d: 't' }, { n: '−', x: 80, y: 0, d: 't', g: true }],
    desc: 'Kapalı kurşun-asit (VRLA) akü: 12 V, 7 Ah. Dolu ≈ 12,8 V, boş ≈ 11,8 V. Alarm, UPS, robotik.',
    draw: P => `<rect x="4" y="8" width="102" height="60" rx="3" fill="#1d1d1d"/><rect x="22" y="2" width="16" height="8" fill="#c43f2f"/><rect x="72" y="2" width="16" height="8" fill="#555"/>` + T(55, 38, '12V 7Ah', { a: 'middle', fs: 12, fill: '#eee', c: 'pttl', w: 700 }) + T(55, 52, 'VRLA', { a: 'middle', fs: 7, fill: '#aaa', c: 'pl' }) + socBar(P, 20, 60, 70)
  });

  /* ---- laboratuvar güç kaynağı (CV/CC) ---- */
  D.def('lab-guc', {
    n: 'Ayarlı DC güç kaynağı (CV/CC)', cat: 'guc', ref: 'PS', w: 120, h: 80, tags: 'bench power supply lab dc ayarlı akım sınırlı', dyn: true,
    desc: 'Laboratuvar tipi ayarlı güç kaynağı: gerilim (CV) ve akım sınırı (CC). Akım sınırı aşılınca gerilim düşer ve CC ışığı yanar; deneme yaparken devreyi korur.',
    pins: [{ n: '+', x: 40, y: 80, d: 'b' }, { n: '−', x: 80, y: 80, d: 'b', g: true }],
    p: { V: 5, I: 1, on: true },
    ui: [{ k: 'V', l: 'Gerilim', t: 'rng', u: 'V', min: 0, max: 30, step: 0.1, live: true }, { k: 'I', l: 'Akım sınırı', t: 'rng', u: 'A', min: 0.01, max: 5, step: 0.01, live: true }, { k: 'on', l: 'Çıkış açık', t: 'tog' }],
    label: P => fx(P.p.V, 1) + ' V / ' + fx(P.p.I, 2) + ' A',
    draw(P, L) {
      const v = L ? L.v(0) - L.v(1) : 0, i = L ? -L.i(0) : 0, cc = L && P.p.on && Math.abs(i) > P.p.I * 0.97;
      return `<rect x="0" y="0" width="120" height="70" rx="3" fill="#2c3237"/><rect x="8" y="8" width="104" height="32" rx="2" fill="#0d1a12"/>` +
        T(36, 30, fx(v, 2), { a: 'middle', fs: 15, fill: '#ff5a3c', c: 'seg' }) + T(88, 30, fx(Math.abs(i), 3), { a: 'middle', fs: 15, fill: '#39d353', c: 'seg' }) +
        T(36, 38, 'V', { a: 'middle', fs: 6, fill: '#aaa', c: 'pl' }) + T(88, 38, 'A', { a: 'middle', fs: 6, fill: '#aaa', c: 'pl' }) +
        ledDot(14, 52, P.p.on && !cc, '#39d353') + T(20, 55, 'CV', { fs: 6.5, fill: '#ccc', c: 'pl' }) + ledDot(44, 52, cc, '#ff5a3c') + T(50, 55, 'CC', { fs: 6.5, fill: '#ccc', c: 'pl' }) +
        `<circle cx="40" cy="66" r="5" fill="#c43f2f"/><circle cx="80" cy="66" r="5" fill="#222" stroke="#666"/>` + lead(40, 70, 40, 80) + lead(80, 70, 80, 80) + T(100, 56, P.p.on ? 'AÇIK' : 'KAPALI', { a: 'middle', fs: 6.5, fill: P.p.on ? '#9c9' : '#c66', c: 'pl' });
    },
    build(P, B) { P._e = cvcc(B, B.pin(0), B.pin(1), () => P.p.on ? P.p.V : 0, () => P.p.on ? P.p.I : 1e-6, 0.02); },
    info(P, S) { const v = S.vs(0) - S.vs(1), i = -S.is(0); return [['Çıkış', fx(v, 3) + ' V · ' + si(i, 'A')], ['Mod', Math.abs(i) > P.p.I * 0.97 ? 'CC (akım sınırında)' : 'CV (sabit gerilim)'], ['Güç', si(v * i, 'W')]]; },
    click(P) { P.p.on = !P.p.on; return true; }
  });
  D.def('usb-guc', {
    n: 'USB 5 V güç (USB-C breakout)', cat: 'guc', ref: 'J', w: 70, h: 50, tags: 'usb 5v power usb-c type-c breakout vbus',
    desc: 'USB-C besleme kartı: VBUS 5 V. Bilgisayar portu 0,5–0,9 A, adaptörler 2–3 A verir; aşılınca gerilim çöker.',
    pins: [{ n: 'VBUS', x: 70, y: 15, d: 'r' }, { n: 'GND', x: 70, y: 35, d: 'r', g: true }],
    p: { I: 2 }, ui: [{ k: 'I', l: 'Kaynak kapasitesi', t: 'sel', o: [[0.5, 'USB 2.0 port (0,5 A)'], [0.9, 'USB 3.0 port (0,9 A)'], [2, 'Adaptör 2 A'], [3, 'USB-C 3 A']] }],
    draw: () => `<rect x="0" y="5" width="60" height="40" rx="3" fill="#1b2c55"/><rect x="-6" y="16" width="16" height="18" rx="5" fill="#bfc3c7" stroke="#777"/>` + T(36, 22, 'USB-C', { a: 'middle', fs: 8, fill: '#fff', c: 'pttl' }) + T(36, 33, '5V', { a: 'middle', fs: 7, fill: '#ccd', c: 'pl' }) + lead(60, 15, 70, 15) + lead(60, 35, 70, 35),
    build(P, B) { P._e = cvcc(B, B.pin(0), B.pin(1), () => 5.05, () => P.p.I * 1.1, 0.08); },
    info(P, S) { return [['Çıkış', fx(S.vs(0) - S.vs(1), 2) + ' V · ' + si(-S.is(0), 'A')]]; },
    warn(P, S) { return -S.is(0) > P.p.I ? ['USB kaynağı kapasitesini aşıyor: gerilim düşüyor.'] : []; }
  });
  D.def('toprak', {
    n: 'Toprak (GND, 0 V referansı)', cat: 'guc', ref: 'GND', w: 30, h: 30, tags: 'ground gnd 0v referans şase',
    desc: 'Bağlandığı noktayı 0 V referansı yapar. Tüm gerilimler bu noktaya göre gösterilir. Konmazsa pil ve kartların − / GND ucu referans alınır.',
    pins: [{ n: 'GND', x: 15, y: 0, d: 't', g: true, gnd: true }],
    draw: () => lead(15, 0, 15, 12) + '<path d="M3 12h24M8 18h14M12 24h6" stroke="var(--text)" stroke-width="2"/>',
    build() { }
  });
  D.def('sebeke', {
    n: 'Şebeke prizi (230 V AC 50 Hz)', cat: 'guc', ref: 'AC', w: 70, h: 70, tags: 'mains ac 230v 220v priz şebeke', dyn: true,
    desc: 'Türkiye şebekesi: 230 V RMS (tepe ≈ 325 V), 50 Hz. Tehlikeli gerilim! Trafo veya AC-DC modül ile kullanın.',
    pins: [{ n: 'L (faz)', l: 'L', x: 20, y: 70, d: 'b' }, { n: 'N (nötr)', l: 'N', x: 50, y: 70, d: 'b', g: true }],
    p: { V: 230, f: 50 }, ui: [{ k: 'V', l: 'Gerilim (RMS)', t: 'sel', o: [[230, '230 V'], [220, '220 V'], [120, '120 V (ABD)']] }, { k: 'f', l: 'Frekans', t: 'sel', o: [[50, '50 Hz'], [60, '60 Hz']] }],
    draw: () => `<rect x="2" y="2" width="66" height="58" rx="10" fill="#f0eee8" stroke="#aaa"/><circle cx="35" cy="31" r="22" fill="#e2dfd6" stroke="#bbb"/><circle cx="26" cy="31" r="3.5" fill="#333"/><circle cx="44" cy="31" r="3.5" fill="#333"/><path d="M33 9h4M33 53h4" stroke="#999" stroke-width="3"/>` + T(35, 68, '⚠ 230V', { a: 'middle', fs: 7, fill: '#b5533c', c: 'pl', w: 700 }) + lead(20, 60, 20, 70) + lead(50, 60, 50, 70),
    build(P, B) { const w = 2 * Math.PI * P.p.f, A = P.p.V * Math.SQRT2; B.add({ t: 'V', a: B.pin(0), b: B.pin(1), r: 0.3, val: t => A * Math.sin(w * t) }); },
    info(P, S) { return [['Anlık gerilim', fx(S.v(0) - S.v(1), 1) + ' V'], ['RMS / tepe', P.p.V + ' V / ' + fx(P.p.V * Math.SQRT2, 0) + ' V']]; }
  });
  D.def('sinyal', {
    n: 'Sinyal jeneratörü', cat: 'guc', ref: 'FG', w: 110, h: 70, tags: 'function generator signal sine square triangle kare sinüs', dyn: true,
    desc: 'Fonksiyon üreteci: sinüs, kare, üçgen veya DC. Genlik tepe değeridir; ofset DC kaydırmadır. Osiloskopla birlikte RC/LC deneyleri için.',
    pins: [{ n: 'ÇIKIŞ', x: 40, y: 70, d: 'b' }, { n: 'GND', x: 80, y: 70, d: 'b', g: true }],
    p: { w: 'sin', f: 100, A: 2.5, o: 2.5 },
    ui: [{ k: 'w', l: 'Dalga', t: 'sel', o: [['sin', 'Sinüs'], ['kare', 'Kare'], ['ucgen', 'Üçgen'], ['dc', 'DC']] }, { k: 'f', l: 'Frekans', t: 'rng', u: 'Hz', min: 0.1, max: 2000, step: 0.1, log: true, live: true }, { k: 'A', l: 'Genlik (tepe)', t: 'rng', u: 'V', min: 0, max: 15, step: 0.05, live: true }, { k: 'o', l: 'Ofset', t: 'rng', u: 'V', min: -15, max: 15, step: 0.05 }],
    label: P => ({ sin: 'Sinüs', kare: 'Kare', ucgen: 'Üçgen', dc: 'DC' }[P.p.w]) + ' ' + si(P.p.f, 'Hz'),
    draw(P) {
      const path = { sin: 'M44 26q6-14 12 0t12 0', kare: 'M44 32v-12h8v12h8v-12h8', ucgen: 'M44 32l6-12 6 12 6-12 6 12', dc: 'M44 26h24' }[P.p.w];
      return `<rect x="0" y="0" width="110" height="60" rx="3" fill="#33373b"/><rect x="34" y="8" width="44" height="30" fill="#0c1a2a"/><path d="${path}" stroke="#4ec9ff" fill="none" stroke-width="1.5"/>` + T(56, 50, si(P.p.f, 'Hz'), { a: 'middle', fs: 8, fill: '#ddd', c: 'pl' }) + `<circle cx="40" cy="64" r="4" fill="#c43f2f"/><circle cx="80" cy="64" r="4" fill="#111"/>` + T(10, 20, 'FG', { fs: 9, fill: '#aaa', c: 'pttl' });
    },
    val(P, t) {
      const ph = (t * P.p.f) % 1, A = P.p.A, o = P.p.o;
      return o + (P.p.w === 'sin' ? A * Math.sin(2 * Math.PI * ph) : P.p.w === 'kare' ? (ph < 0.5 ? A : -A) : P.p.w === 'ucgen' ? A * (ph < 0.5 ? 4 * ph - 1 : 3 - 4 * ph) : 0);
    },
    build(P, B) { B.add({ t: 'V', a: B.pin(0), b: B.pin(1), r: 50, val: t => LIB.sinyal.val(P, t) }); },
    info(P, S) { return [['Çıkış (anlık)', fx(S.v(0) - S.v(1), 3) + ' V'], ['Çıkış direnci', '50 Ω']]; }
  });
  D.def('gunes', {
    n: 'Güneş paneli (6 V 1 W)', cat: 'guc', ref: 'PV', w: 90, h: 70, tags: 'solar panel pv güneş', dyn: true,
    desc: 'Küçük monokristal güneş paneli: Voc ≈ 7,2 V, Isc ≈ 0,19 A (1000 W/m²). Akım ışınımla orantılıdır.',
    pins: [{ n: '+', x: 30, y: 70, d: 'b' }, { n: '−', x: 60, y: 70, d: 'b', g: true }],
    p: { G: 1000 }, ui: [{ k: 'G', l: 'Işınım', t: 'rng', u: 'W/m²', min: 0, max: 1200, step: 10, live: true }],
    draw(P) { let s = `<rect x="2" y="2" width="86" height="58" rx="2" fill="#16243f" stroke="#999"/>`; for (let i = 0; i < 4; i++) for (let j = 0; j < 3; j++) s += `<rect x="${6 + i * 20.5}" y="${6 + j * 17.5}" width="18.5" height="15.5" fill="#22386a" opacity="${0.6 + P.p.G / 3000}"/>`; return s + lead(30, 60, 30, 70) + lead(60, 60, 60, 70) + T(45, 34, fx(P.p.G, 0) + ' W/m²', { a: 'middle', fs: 7, fill: '#cfe', c: 'pl' }); },
    build(P, B) {
      const a = B.pin(0), k = B.pin(1);
      B.add({ t: 'I', a: k, b: a, val: () => 0.19 * P.p.G / 1000 });
      // 12 hücre seri: diyot (n·12)
      B.add({ t: 'D', a, b: k, is: 1e-9, nv: 1.3 * 12 });
      B.add({ t: 'R', a, b: k, G: 1 / 2000 });
    },
    info(P, S) { const v = S.vs(0) - S.vs(1), i = -S.is(0); return [['Gerilim', fx(v, 2) + ' V'], ['Akım', si(i, 'A')], ['Güç', si(v * i, 'W')]]; }
  });

  /* ======================================================================
     YARI İLETKENLER
     ====================================================================== */
  function diodeDef(id, o) {
    D.def(id, Object.assign({
      cat: 'yari', ref: 'D', w: 80, h: 20, tags: 'diode diyot',
      pins: [{ n: 'A (anot)', l: 'A', x: 0, y: 10, d: 'l' }, { n: 'K (katot)', l: 'K', x: 80, y: 10, d: 'r' }],
      draw(P) {
        const body = o.glass ? '#e8a45a' : '#1c1c1c', band = o.glass ? '#222' : '#c9c9c9';
        return lead(0, 10, 24, 10) + lead(56, 10, 80, 10) + `<rect x="24" y="${o.glass ? 5 : 3}" width="32" height="${o.glass ? 10 : 14}" rx="${o.glass ? 4 : 2}" fill="${body}" ${o.glass ? 'opacity=".9"' : ''}/><rect x="49" y="${o.glass ? 5 : 3}" width="4" height="${o.glass ? 10 : 14}" fill="${band}"/>` + T(40, 25, o.code, { a: 'middle', fs: 6.5, c: 'pl', fill: 'var(--text-3)' }) + (P.st.dmg ? '<path d="M26 4l28 12" stroke="#b5533c" stroke-width="2"/>' : '');
      },
      build(P, B) { const st = P.st; const d = diode(B, B.pin(0), B.pin(1), o.m); P._e = { d }; if (o.m.bv) { /* zener */ } B.add({ t: 'R', a: B.pin(0), b: B.pin(1), r: () => st.dmg ? 1e9 : 1e12 }); d.is0 = o.m.is; },
      step(P, S) { if (P.st.dmg) { P._e.d.off = true; return; } const i = Math.abs(S.i(0)), p = Math.abs(S.v(0) - S.v(1)) * i; P.st.h = Math.max(0, (P.st.h || 0) + (p - o.pmax) * S.dt); if (P.st.h > 0.05 || i > o.imax * 20) P.st.dmg = 'yandı'; },
      info(P, S) { return [['Gerilim (A→K)', fx(S.vs(0) - S.vs(1), 3) + ' V'], ['Akım', si(S.is(0), 'A')], ['Güç', si(Math.abs((S.vs(0) - S.vs(1)) * S.is(0)), 'W')]]; },
      warn(P, S) { return P.st.dmg ? ['Diyot aşırı akım / güçten yandı (açık devre).'] : Math.abs(S.is(0)) > o.imax ? [`Akım sınırı aşıldı (${si(o.imax, 'A')}).`] : []; }
    }, o));
  }
  diodeDef('d-1n4148', { n: '1N4148 sinyal diyotu', code: '1N4148', glass: true, m: { is: 2.7e-9, n: 1.9, rs: 0.6 }, imax: 0.3, pmax: 0.5, tags: 'diode signal 1n4148 hızlı', desc: 'Hızlı küçük sinyal diyotu: 100 V, 200–300 mA, Vf ≈ 0,7 V @ 10 mA. Mantık, koruma ve röle bobini serbest geçiş diyotu (küçük röle).' });
  diodeDef('d-1n4007', { n: '1N4007 doğrultucu diyot', code: '1N4007', m: { is: 7e-9, n: 1.85, rs: 0.04 }, imax: 1, pmax: 1.5, tags: 'diode rectifier 1n4007 1n4001 doğrultucu', desc: 'Genel amaçlı doğrultucu: 1000 V, 1 A, Vf ≈ 0,9–1,0 V @ 1 A. Ters polarite koruma, köprü doğrultma, serbest geçiş.' });
  diodeDef('d-1n5819', { n: '1N5819 Schottky diyot', code: '1N5819', m: { is: 1e-6, n: 1.2, rs: 0.05 }, imax: 1, pmax: 1.2, tags: 'schottky diode 1n5819 1n5817', desc: 'Schottky: 40 V, 1 A, düşük Vf ≈ 0,35–0,45 V. DC-DC dönüştürücü ve düşük kayıplı ters polarite koruma.' });
  diodeDef('d-ss34', { n: 'SS34 / 1N5822 Schottky (3 A)', code: 'SS34', m: { is: 3e-6, n: 1.2, rs: 0.02 }, imax: 3, pmax: 2.5, tags: 'schottky diode ss34 1n5822 3a', desc: 'Schottky: 40 V, 3 A, Vf ≈ 0,5 V @ 3 A. Buck dönüştürücü serbest geçiş diyotu.' });
  [['3v3', 3.3], ['5v1', 5.1], ['9v1', 9.1], ['12v', 12], ['15v', 15]].forEach(([k, v]) => diodeDef('z-' + k, {
    n: 'Zener diyot ' + fx(v, 1) + ' V (BZX55)', code: 'BZX55C' + fx(v, 1).replace(',', 'V'), glass: true, m: { is: 3e-9, n: 1.8, rs: 0.5, bv: v }, imax: 0.1, pmax: 0.5, tags: 'zener diode regülatör ' + v,
    desc: `Zener: ters yönde ${fx(v, 1)} V’ta iletime geçer. Katot (+) tarafa, seri dirençle kullanılır; basit gerilim referansı ve aşırı gerilim koruması. 0,5 W.`
  }));
  D.def('kopru', {
    n: 'Köprü diyot (DB107 / KBP307)', cat: 'yari', ref: 'BR', w: 60, h: 60, tags: 'bridge rectifier köprü doğrultucu db107 kbp307 gbu',
    desc: 'Tam dalga köprü doğrultucu: 4 diyot tek pakette. ~ uçlarına AC (trafo sekonderi), + ve − uçlarından darbeli DC alınır. İki diyot iletimde olduğundan ≈ 1,4–2 V düşüm.',
    pins: [{ n: '~ AC1', l: '~', x: 0, y: 30, d: 'l' }, { n: '+', x: 30, y: 0, d: 't' }, { n: '~ AC2', l: '~', x: 60, y: 30, d: 'r' }, { n: '−', x: 30, y: 60, d: 'b', g: true }],
    p: { I: 3 }, ui: [{ k: 'I', l: 'Anma akımı', t: 'sel', o: [[1, '1 A (DB107)'], [3, '3 A (KBP307)'], [8, '8 A (GBU808)'], [25, '25 A (KBPC2510)']] }],
    draw: () => `<rect x="6" y="6" width="48" height="48" rx="4" fill="#1c1c1c"/>` + T(30, 26, '+', { a: 'middle', fs: 9, fill: '#ddd', c: 'pl' }) + T(14, 34, '~', { a: 'middle', fs: 10, fill: '#ddd', c: 'pl' }) + T(46, 34, '~', { a: 'middle', fs: 10, fill: '#ddd', c: 'pl' }) + T(30, 48, '−', { a: 'middle', fs: 10, fill: '#ddd', c: 'pl' }) + lead(0, 30, 6, 30) + lead(60, 30, 54, 30) + lead(30, 0, 30, 6) + lead(30, 60, 30, 54),
    build(P, B) {
      const a1 = B.pin(0), p = B.pin(1), a2 = B.pin(2), n = B.pin(3), m = { is: 7e-9 * P.p.I, n: 1.85, rs: 0.04 / P.p.I };
      diode(B, a1, p, m); diode(B, a2, p, m); diode(B, n, a1, m); diode(B, n, a2, m);
    },
    info(P, S) { return [['DC çıkış (+/−)', fx(S.vs(1) - S.vs(3), 2) + ' V'], ['Çıkış akımı', si(-S.is(1), 'A')]]; },
    warn(P, S) { return Math.abs(S.is(1)) > P.p.I ? ['Köprü diyot anma akımı aşıldı.'] : []; }
  });

  /* ---- BJT ---- */
  const TO92 = (txt, pins) => `<path d="M6 30V12a14 14 0 0 1 28 0v18z" fill="#1d1d1d"/>` + T(20, 20, txt, { a: 'middle', fs: 5.5, fill: '#ccc', c: 'pl' }) + pins.map((n, i) => T(10 + i * 10, 28, n, { a: 'middle', fs: 6, fill: '#999', c: 'pl' })).join('') + lead(10, 30, 10, 40) + lead(20, 30, 20, 40) + lead(30, 30, 30, 40);
  const TO220 = (txt, pins, w) => `<rect x="2" y="0" width="56" height="12" rx="1" fill="#b9bec4"/><circle cx="30" cy="6" r="3.5" fill="#666"/><rect x="4" y="12" width="52" height="34" rx="1" fill="#1d1d1d"/>` + T(30, 26, txt, { a: 'middle', fs: 6.5, fill: '#ddd', c: 'pl', w: 700 }) + pins.map((n, i) => T(15 + i * 15, 42, n, { a: 'middle', fs: 6.5, fill: '#999', c: 'pl' })).join('') + lead(15, 46, 15, 60) + lead(30, 46, 30, 60) + lead(45, 46, 45, 60);
  D.TO92 = TO92; D.TO220 = TO220;
  function bjtDef(id, o) {
    const pkg = o.pkg || 'to92', order = o.order;   // order: ör. 'EBC'
    const W = pkg === 'to92' ? 40 : 60, Hh = pkg === 'to92' ? 40 : 60, step = pkg === 'to92' ? 10 : 15, x0 = pkg === 'to92' ? 10 : 15;
    const name = { E: 'E (emiter)', B: 'B (baz)', C: 'C (kolektör)' };
    D.def(id, Object.assign({
      cat: 'yari', ref: 'Q', w: W, h: Hh, tags: 'transistor bjt ' + (o.pol > 0 ? 'npn' : 'pnp'),
      pins: order.split('').map((c, i) => ({ n: name[c], l: c, x: x0 + i * step, y: Hh, d: 'b' })),
      draw: P => (pkg === 'to92' ? TO92(o.code, order.split('')) : TO220(o.code, order.split(''))) + (P.st.dmg ? '<path d="M6 6l28 20" stroke="#b5533c" stroke-width="2"/>' : ''),
      build(P, B) {
        const ix = c => B.pin(order.indexOf(c));
        const c = ix('C'), b = ix('B'), e = ix('E'), st = P.st;
        if (o.darl) {
          const m = B.node();
          B.add({ t: 'Q', c, b, e: m, pol: o.pol, is: 1e-13, bf: 30, br: 2 });
          B.add({ t: 'Q', c, b: m, e, pol: o.pol, is: 1e-12, bf: 40, br: 2 });
          B.add({ t: 'R', a: b, b: m, G: 1 / 8000 }); B.add({ t: 'R', a: m, b: e, G: 1 / 120 });
          if (o.pol > 0) diode(B, e, c, { is: 1e-9, n: 1.8, rs: 0.05 });
        } else B.add({ t: 'Q', c, b, e, pol: o.pol, is: o.is || 1e-14, bf: o.bf, br: 4 });
        B.add({ t: 'R', a: c, b: e, r: () => st.dmg === 'kısa' ? 0.5 : 1e12 });
      },
      step(P, S) {
        const ic = Math.abs(S.i(order.indexOf('C'))), vce = Math.abs(S.v(order.indexOf('C')) - S.v(order.indexOf('E')));
        P.st.h = Math.max(0, (P.st.h || 0) + (ic * vce - o.pmax) * S.dt);
        if (!P.st.dmg && (P.st.h > 0.1 || ic > o.icmax * 3)) P.st.dmg = 'kısa';
      },
      info(P, S) {
        const ix = c => order.indexOf(c), ic = S.is(ix('C')), ib = S.is(ix('B'));
        const vbe = S.vs(ix('B')) - S.vs(ix('E')), vce = S.vs(ix('C')) - S.vs(ix('E'));
        const sat = Math.abs(vce) < 0.3 && Math.abs(ic) > 1e-4;
        return [['I_C', si(ic, 'A')], ['I_B', si(ib, 'A')], ['V_BE', fx(vbe, 3) + ' V'], ['V_CE', fx(vce, 3) + ' V'], ['Kazanç I_C/I_B', Math.abs(ib) > 1e-9 ? fx(ic / ib, 0) : '—'],
          ['Durum', Math.abs(ic) < 1e-5 ? 'Kesimde (kapalı)' : sat ? 'Doyumda (anahtar açık)' : 'Aktif bölge (yükselteç)'], ['Güç', si(Math.abs(ic * vce), 'W') + ' / ' + o.pmax + ' W']];
      },
      warn(P, S) { const ic = Math.abs(S.is(order.indexOf('C'))); return P.st.dmg ? ['Transistör aşırı ısınmadan bozuldu (C–E kısa devre).'] : ic > o.icmax ? [`Kolektör akımı sınırı aşıldı (${si(o.icmax, 'A')}).`] : []; }
    }, o));
  }
  bjtDef('q-2n2222', { n: '2N2222A NPN', code: '2N2222A', pol: 1, bf: 200, order: 'EBC', icmax: 0.8, pmax: 0.625, desc: 'Genel amaçlı NPN: 40 V, 800 mA, hFE ≈ 100–300. Röle, LED grubu ve küçük motor anahtarlama. Bacaklar (düz yüz size bakarken): E B C.' });
  bjtDef('q-bc547', { n: 'BC547 NPN', code: 'BC547', pol: 1, bf: 290, order: 'CBE', icmax: 0.1, pmax: 0.5, desc: 'Küçük sinyal NPN: 45 V, 100 mA, hFE ≈ 110–800. Bacak sırası C B E (Avrupa tipi).' });
  bjtDef('q-2n3904', { n: '2N3904 NPN', code: '2N3904', pol: 1, bf: 150, order: 'EBC', icmax: 0.2, pmax: 0.625, desc: 'Küçük sinyal NPN: 40 V, 200 mA. Bacak sırası E B C.' });
  bjtDef('q-bc337', { n: 'BC337 NPN', code: 'BC337', pol: 1, bf: 250, order: 'CBE', icmax: 0.8, pmax: 0.625, desc: 'Orta akım NPN: 45 V, 800 mA. Bacak sırası C B E.' });
  bjtDef('q-2n2907', { n: '2N2907A PNP', code: '2N2907A', pol: -1, bf: 200, order: 'EBC', icmax: 0.6, pmax: 0.625, desc: 'Genel amaçlı PNP (2N2222’nin eşi): 60 V, 600 mA. Yüksek taraf anahtarlama.' });
  bjtDef('q-bc557', { n: 'BC557 PNP', code: 'BC557', pol: -1, bf: 290, order: 'CBE', icmax: 0.1, pmax: 0.5, desc: 'Küçük sinyal PNP (BC547’nin eşi): 45 V, 100 mA.' });
  bjtDef('q-2n3906', { n: '2N3906 PNP', code: '2N3906', pol: -1, bf: 150, order: 'EBC', icmax: 0.2, pmax: 0.625, desc: 'Küçük sinyal PNP (2N3904’ün eşi).' });
  bjtDef('q-tip120', { n: 'TIP120 NPN Darlington', code: 'TIP120', pol: 1, darl: true, pkg: 'to220', order: 'BCE', icmax: 5, pmax: 2, desc: 'Darlington (hFE ≈ 1000): 60 V, 5 A. Mikrodenetleyiciden doğrudan motor/solenoid sürmek için; V_CE(sat) ≈ 1–2 V olduğundan ısınır. İçinde serbest geçiş diyotu vardır.' });
  bjtDef('q-tip31', { n: 'TIP31C NPN güç', code: 'TIP31C', pol: 1, bf: 50, is: 5e-13, pkg: 'to220', order: 'BCE', icmax: 3, pmax: 2, desc: 'Güç NPN: 100 V, 3 A, hFE ≈ 25–50. Soğutucusuz ≈ 2 W.' });
  bjtDef('q-tip42', { n: 'TIP42C PNP güç', code: 'TIP42C', pol: -1, bf: 50, is: 5e-13, pkg: 'to220', order: 'BCE', icmax: 6, pmax: 2, desc: 'Güç PNP: 100 V, 6 A.' });

  /* ---- MOSFET ---- */
  function mosDef(id, o) {
    const pkg = o.pkg || 'to220', order = o.order || 'GDS';
    const W = pkg === 'to220' ? 60 : 40, Hh = pkg === 'to220' ? 60 : 40, step = pkg === 'to220' ? 15 : 10, x0 = pkg === 'to220' ? 15 : 10;
    const name = { G: 'G (kapı)', D: 'D (drenaj)', S: 'S (kaynak)' };
    D.def(id, Object.assign({
      cat: 'yari', ref: 'Q', w: W, h: Hh, tags: 'mosfet ' + (o.pol > 0 ? 'n-kanal nmos' : 'p-kanal pmos'),
      pins: order.split('').map((c, i) => ({ n: name[c], l: c, x: x0 + i * step, y: Hh, d: 'b' })),
      draw: P => (pkg === 'to220' ? TO220(o.code, order.split('')) : pkg === 'sot23' ? `<rect x="6" y="10" width="28" height="20" rx="2" fill="#1d1d1d"/>` + T(20, 23, o.code, { a: 'middle', fs: 5.5, fill: '#ccc', c: 'pl' }) + lead(10, 30, 10, 40) + lead(20, 30, 20, 40) + lead(30, 30, 30, 40) + order.split('').map((n, i) => T(10 + i * 10, 38, n, { a: 'middle', fs: 5.5, fill: '#999', c: 'pl' })).join('') : TO92(o.code, order.split(''))) + (P.st.dmg ? '<path d="M6 6l40 30" stroke="#b5533c" stroke-width="2"/>' : ''),
      build(P, B) {
        const ix = c => B.pin(order.indexOf(c)), d = ix('D'), g = ix('G'), s = ix('S'), st = P.st;
        B.add({ t: 'M', d, g, s, pol: o.pol, vth: o.vth, kp: o.kp, lam: 0.01 });
        // gövde diyotu
        if (o.pol > 0) diode(B, s, d, { is: 1e-10, n: 1.5, rs: 0.02 }); else diode(B, d, s, { is: 1e-10, n: 1.5, rs: 0.02 });
        B.add({ t: 'R', a: d, b: s, r: () => st.dmg ? 0.3 : 1e12 });
        B.add({ t: 'R', a: g, b: s, r: () => st.dmg === 'kapı' ? 50 : 1e12 });
      },
      step(P, S) {
        const ix = c => order.indexOf(c), id = Math.abs(S.i(ix('D'))), vds = Math.abs(S.v(ix('D')) - S.v(ix('S'))), vgs = Math.abs(S.v(ix('G')) - S.v(ix('S')));
        P.st.h = Math.max(0, (P.st.h || 0) + (id * vds - o.pmax) * S.dt);
        if (!P.st.dmg && (P.st.h > 0.2 || id > o.idmax * 3)) P.st.dmg = 'kısa';
        if (!P.st.dmg && vgs > (o.vgsmax || 20) * 1.2) P.st.dmg = 'kapı';
        if (id > 0.02) P.st.vgsOn = vgs;           // iletimdeyken (PWM tepesinde) V_GS
      },
      info(P, S) {
        const ix = c => order.indexOf(c), id = S.is(ix('D')), vgs = S.vs(ix('G')) - S.vs(ix('S')), vds = S.vs(ix('D')) - S.vs(ix('S'));
        const on = o.pol * vgs > o.vth;
        return [['V_GS', fx(vgs, 2) + ' V (eşik ' + fx(o.pol * o.vth, 1) + ' V)'], ['I_D', si(id, 'A')], ['V_DS', fx(vds, 3) + ' V'], ['R_DS (anlık)', Math.abs(id) > 1e-3 ? si(Math.abs(vds / id), 'Ω') : '—'],
          ['Durum', !on ? 'Kapalı' : Math.abs(vds) < o.pol * vgs - o.vth ? 'Tam iletimde (doğrusal)' : 'Kısmen iletimde (doyma bölgesi — ısınır!)'], ['Güç', si(Math.abs(id * vds), 'W')]];
      },
      warn(P, S) {
        const ix = c => order.indexOf(c), vgs = o.pol * (S.vs(ix('G')) - S.vs(ix('S'))), id = Math.abs(S.is(ix('D'))), pw = Math.abs(id * (S.vs(ix('D')) - S.vs(ix('S')))), w = [];
        if (P.st.dmg) w.push(P.st.dmg === 'kapı' ? 'Kapı oksidi delindi (V_GS sınırı aşıldı).' : 'MOSFET aşırı ısınmadan bozuldu (D–S kısa devre).');
        else {
          const vg = P.st.vgsOn != null ? P.st.vgsOn : vgs;
          if (id > 0.05 && vg > o.vth && vg < o.vfull * 0.95) w.push(`V_GS = ${fx(vg, 1)} V bu MOSFET’i tam açmaya yetmiyor (≈ ${o.vfull} V gerekir); R_DS yüksek, ısınır.` + (o.logic ? '' : ' 3,3/5 V mantık için IRLZ44N, AO3400 gibi “logic level” tip seçin.'));
          if (pw > o.pmax) w.push(`Güç kaybı ${si(pw, 'W')}: soğutucu gerekli.`);
        }
        return w;
      }
    }, o));
  }
  mosDef('m-irf540n', { n: 'IRF540N N-MOSFET', code: 'IRF540N', pol: 1, vth: 3.0, kp: 3.2, vfull: 10, idmax: 33, pmax: 2, desc: 'N-kanal güç MOSFET: 100 V, 33 A, R_DS(on) 44 mΩ @ V_GS = 10 V. Standart kapı: 5 V ile tam açılmaz! Bacaklar G D S.' });
  mosDef('m-irlz44n', { n: 'IRLZ44N N-MOSFET (lojik seviye)', code: 'IRLZ44N', pol: 1, vth: 1.5, kp: 11, vfull: 4.5, idmax: 47, pmax: 2, logic: true, desc: 'Lojik seviye N-MOSFET: 55 V, 47 A, R_DS(on) 25 mΩ @ 5 V. Arduino’dan doğrudan sürülebilir (ESP32 3,3 V ile sınırda). Bacaklar G D S.' });
  mosDef('m-irf520', { n: 'IRF520 N-MOSFET', code: 'IRF520', pol: 1, vth: 3.2, kp: 0.55, vfull: 10, idmax: 9, pmax: 2, desc: 'N-kanal 100 V, 9 A, R_DS(on) 0,27 Ω @ 10 V. Popüler “IRF520 modülü” bu MOSFET’i kullanır; 5 V/3,3 V sinyalle yarım açılır ve ısınır.' });
  mosDef('m-irf3205', { n: 'IRF3205 N-MOSFET', code: 'IRF3205', pol: 1, vth: 3.0, kp: 18, vfull: 10, idmax: 110, pmax: 2, desc: 'N-kanal 55 V, 110 A, R_DS(on) 8 mΩ @ 10 V. Yüksek akım motor ve inverter; kapı sürücüsü (10–12 V) ister.' });
  mosDef('m-irlb8721', { n: 'IRLB8721 N-MOSFET (lojik)', code: 'IRLB8721', pol: 1, vth: 1.8, kp: 42, vfull: 4.5, idmax: 62, pmax: 2, logic: true, desc: 'Lojik seviye N-MOSFET: 30 V, 62 A, R_DS(on) 8,7 mΩ @ 4,5 V. LED şerit ve 12 V yükler için ideal.' });
  mosDef('m-2n7000', { n: '2N7000 N-MOSFET (küçük)', code: '2N7000', pol: 1, vth: 2.1, kp: 0.08, vfull: 10, idmax: 0.2, pmax: 0.4, pkg: 'to92', order: 'SGD', desc: 'Küçük sinyal N-MOSFET: 60 V, 200 mA. Seviye dönüştürücü (3,3 V ↔ 5 V I²C) ve küçük yükler. Bacaklar S G D.' });
  mosDef('m-bs170', { n: 'BS170 N-MOSFET (küçük)', code: 'BS170', pol: 1, vth: 2.1, kp: 0.11, vfull: 10, idmax: 0.5, pmax: 0.8, pkg: 'to92', order: 'DGS', desc: 'Küçük sinyal N-MOSFET: 60 V, 500 mA. Bacaklar D G S (2N7000’in tersi).' });
  mosDef('m-ao3400', { n: 'AO3400 N-MOSFET (SOT-23)', code: 'A09T', pol: 1, vth: 1.0, kp: 9.5, vfull: 2.5, idmax: 5.7, pmax: 1.4, pkg: 'sot23', order: 'GSD', logic: true, desc: 'SMD lojik seviye N-MOSFET: 30 V, 5,7 A, R_DS(on) 30 mΩ @ 4,5 V; 2,5 V’ta bile açılır (ESP32 için ideal).' });
  mosDef('m-irf9540n', { n: 'IRF9540N P-MOSFET', code: 'IRF9540N', pol: -1, vth: 3.0, kp: 0.75, vfull: 10, idmax: 23, pmax: 2, desc: 'P-kanal güç MOSFET: −100 V, −23 A, R_DS(on) 0,117 Ω. Yüksek taraf anahtar: S artıya, kapı S’den 10 V düşük olunca açılır.' });
  mosDef('m-irf4905', { n: 'IRF4905 P-MOSFET', code: 'IRF4905', pol: -1, vth: 3.0, kp: 7, vfull: 10, idmax: 74, pmax: 2, desc: 'P-kanal −55 V, −74 A, R_DS(on) 20 mΩ. Ters polarite koruma ve yüksek taraf anahtarlama.' });
  mosDef('m-si2301', { n: 'Si2301 P-MOSFET (SOT-23)', code: 'A1SHB', pol: -1, vth: 0.7, kp: 2.2, vfull: 2.5, idmax: 2.3, pmax: 1, pkg: 'sot23', order: 'GSD', logic: true, desc: 'SMD lojik seviye P-MOSFET: −20 V, −2,3 A. Pil ile çalışan devrelerde güç anahtarı.' });

  /* ---- optokuplör ---- */
  D.def('pc817', {
    n: 'PC817 optokuplör', cat: 'yari', ref: 'U', w: 60, h: 50, tags: 'optocoupler pc817 opto izolasyon', iso: [[0, 1], [2, 3]],
    desc: 'LED + fototransistör: giriş ve çıkış galvanik olarak yalıtılır. CTR ≈ %100 (I_C ≈ I_F). Giriş LED’i ≈ 1,2 V; seri direnç gerekir.',
    pins: [{ n: '1 Anot', l: 'A', x: 0, y: 15, d: 'l' }, { n: '2 Katot', l: 'K', x: 0, y: 35, d: 'l' }, { n: '4 Kolektör', l: 'C', x: 60, y: 15, d: 'r' }, { n: '3 Emiter', l: 'E', x: 60, y: 35, d: 'r' }],
    draw: () => `<rect x="8" y="4" width="44" height="42" rx="2" fill="#f2f2ee" stroke="#999"/><circle cx="14" cy="10" r="2" fill="#bbb"/>` + T(30, 28, 'PC817', { a: 'middle', fs: 7, fill: '#333', c: 'pl', w: 700 }) + lead(0, 15, 8, 15) + lead(0, 35, 8, 35) + lead(52, 15, 60, 15) + lead(52, 35, 60, 35),
    build(P, B) {
      const a = B.pin(0), k = B.pin(1), c = B.pin(2), e = B.pin(3);
      const d = diode(B, a, k, { is: isFor(1.2, 0.02, 1.9), n: 1.9, rs: 2 });
      B.add({ t: 'BI', a: c, b: e, lag: true, s: [c, e], f: (v, t, xa) => { const iF = Math.max(0, D.cur(d, xa)); const vce = v[0] - v[1]; return iF * 1.0 * Math.tanh(Math.max(0, vce) / 0.15); } });
      P._e = { d };
    },
    info(P, S) { return [['LED akımı I_F', si(S.is(0), 'A')], ['Çıkış akımı I_C', si(S.is(2), 'A')], ['V_CE', fx(S.vs(2) - S.vs(3), 2) + ' V']]; }
  });

  /* ======================================================================
     LED VE GÖSTERGELER
     ====================================================================== */
  const LEDC = {
    kirmizi: ['Kırmızı', '#ff2a1a', 1.9], turuncu: ['Turuncu', '#ff8a1a', 2.0], sari: ['Sarı', '#ffd21a', 2.05], yesil: ['Yeşil (sarımsı, 2,1 V)', '#7cff3a', 2.1],
    yesil3: ['Yeşil (saf, 3,0 V)', '#20ff70', 3.0], mavi: ['Mavi', '#2a7bff', 3.0], beyaz: ['Beyaz', '#fffbe8', 3.1], pembe: ['Pembe', '#ff5ec8', 3.1], uv: ['Mor ötesi (UV)', '#a64dff', 3.3], ir: ['Kızılötesi (IR, görünmez)', '#5a0000', 1.25]
  };
  D.LEDC = LEDC;
  const ledModel = vf => ({ is: isFor(vf - 0.1, 0.02, 2), n: 2, rs: 5 });
  D.def('led', {
    n: 'LED (5 mm)', cat: 'led', ref: 'LED', w: 40, h: 60, tags: 'led ışık diyot kırmızı mavi yeşil beyaz', dyn: true,
    desc: 'Işık yayan diyot. Uzun bacak anot (+), kısa bacak / düz kenar katot (−). Her zaman seri direnç kullanın: R = (V_kaynak − V_f) / I (I ≈ 10–20 mA). 30 mA üzeri ömrü kısaltır, çok yüksek akımda yanar.',
    pins: [{ n: 'A (anot, uzun)', l: '+', x: 10, y: 60, d: 'b' }, { n: 'K (katot, kısa)', l: '−', x: 30, y: 60, d: 'b' }],
    p: { c: 'kirmizi', imax: 0.02 },
    ui: [{ k: 'c', l: 'Renk', t: 'sel', o: Object.entries(LEDC).map(([k, v]) => [k, v[0] + ' · V_f ≈ ' + fx(v[2], 2) + ' V']) }, { k: 'imax', l: 'Anma akımı', t: 'sel', o: [[0.02, '20 mA (standart)'], [0.03, '30 mA'], [0.35, '350 mA (1 W güç LED)']] }],
    label: P => LEDC[P.p.c][0],
    draw(P, L) {
      const c = LEDC[P.p.c], i = L ? Math.max(0, L.i(0)) : 0, b = P.st.dmg ? 0 : Math.min(1, i / P.p.imax), vis = P.p.c !== 'ir';
      const glow = b > 0.02 && vis ? `<circle cx="20" cy="18" r="${12 + 14 * b}" fill="${c[1]}" opacity="${0.15 + 0.45 * b}" style="filter:blur(${4 + 4 * b}px)"/>` : '';
      return glow + lead(10, 60, 10, 34) + `<path d="M30 60V40l0 0" class="lead"/>` + lead(30, 40, 30, 34) +
        `<path d="M8 34V16a12 12 0 0 1 24 0v18z" fill="${c[1]}" opacity="${P.st.dmg ? 0.35 : 0.55 + 0.45 * b}" stroke="rgba(0,0,0,.35)"/><rect x="6" y="32" width="28" height="4" rx="1" fill="${c[1]}" opacity=".8"/><path d="M31 32v4" stroke="#333" stroke-width="2"/>` +
        (b > 0.05 && vis ? `<circle cx="20" cy="16" r="5" fill="#fff" opacity="${0.6 * b}"/>` : '') + (P.st.dmg ? '<path d="M10 8l20 20M30 8L10 28" stroke="#333" stroke-width="2"/>' : '');
    },
    build(P, B) {
      const st = P.st, m = ledModel(LEDC[P.p.c][2] + (P.p.imax > 0.1 ? 0.2 : 0));
      if (P.p.imax > 0.1) { m.is *= 15; m.rs = 1; }
      const d = diode(B, B.pin(0), B.pin(1), Object.assign({ bv: 5.5 }, m)); P._e = { d };
      B.add({ t: 'R', a: B.pin(0), b: B.pin(1), r: () => st.dmg ? 1e9 : 1e12 });
    },
    step(P, S) {
      if (P.st.dmg) { P._e.d.off = true; return; }
      const i = S.i(0);
      P.st.h = Math.max(0, (P.st.h || 0) + (i - P.p.imax * 2.5) * S.dt);
      if (P.st.h > P.p.imax * 2 || i > P.p.imax * 15) P.st.dmg = 'yandı';
      if (i < -0.001) P.st.dmg = 'yandı';
    },
    info(P, S) { const i = S.is(0), v = S.vs(0) - S.vs(1); return [['İleri gerilim V_f', fx(v, 2) + ' V'], ['Akım', si(i, 'A') + ' (' + fx(Math.max(0, i) / P.p.imax * 100, 0) + ' %)'], ['Parlaklık', P.st.dmg ? 'yandı' : fx(Math.min(100, Math.max(0, i) / P.p.imax * 100), 0) + ' %'], ['Önerilen direnç (5 V için)', si((5 - LEDC[P.p.c][2]) / P.p.imax, 'Ω') + ' · (3,3 V: ' + (3.3 > LEDC[P.p.c][2] ? si((3.3 - LEDC[P.p.c][2]) / P.p.imax, 'Ω') : 'yetmez') + ')']]; },
    warn(P, S) { const i = S.is(0), v = S.vs(0) - S.vs(1); return P.st.dmg ? ['LED aşırı akım veya ters gerilim nedeniyle yandı. Seri direnç ekleyip “Hasarları onar”a basın.'] : i > P.p.imax * 1.5 ? [`LED akımı çok yüksek (${si(i, 'A')}): seri direnci büyütün.`] : v < -3 ? ['LED ters bağlı (ters gerilim > 5 V’ta bozulur).'] : []; }
  });
  D.def('led-rgb', {
    n: 'RGB LED (ortak katot / anot)', cat: 'led', ref: 'LED', w: 60, h: 60, tags: 'rgb led ortak katot anot common cathode', dyn: true,
    desc: 'Tek gövdede kırmızı, yeşil, mavi LED. Ortak katot: en uzun bacak GND’ye; ortak anot: en uzun bacak + beslemeye. Her renk için ayrı seri direnç kullanın.',
    pins: [{ n: 'R', x: 6, y: 60, d: 'b' }, { n: 'Ortak (en uzun)', l: 'C', x: 22, y: 60, d: 'b' }, { n: 'G', x: 38, y: 60, d: 'b' }, { n: 'B', x: 54, y: 60, d: 'b' }],
    p: { t: 'kk' }, ui: [{ k: 't', l: 'Tip', t: 'sel', o: [['kk', 'Ortak katot (−)'], ['ka', 'Ortak anot (+)']] }],
    draw(P, L) {
      const ch = [0, 2, 3].map(k => L ? Math.min(1, Math.abs(L.i(k)) / 0.02) : 0);
      const col = `rgb(${Math.round(60 + 195 * ch[0])},${Math.round(60 + 195 * ch[1])},${Math.round(60 + 195 * ch[2])})`, on = Math.max(...ch);
      return (on > 0.03 ? `<circle cx="30" cy="20" r="${16 + 10 * on}" fill="${col}" opacity="${0.2 + 0.4 * on}" style="filter:blur(5px)"/>` : '') + `<path d="M16 38V20a14 14 0 0 1 28 0v18z" fill="${on > 0.03 ? col : '#ddd'}" opacity=".85" stroke="rgba(0,0,0,.3)"/>` + [6, 22, 38, 54].map(x => lead(x, 60, x, 38)).join('');
    },
    build(P, B) {
      const c = B.pin(1), cfg = [[0, 1.95], [2, 3.0], [3, 3.05]];
      cfg.forEach(([k, vf]) => { const m = ledModel(vf); if (P.p.t === 'kk') diode(B, B.pin(k), c, m); else diode(B, c, B.pin(k), m); });
    },
    info(P, S) { return [['Kırmızı', si(Math.abs(S.is(0)), 'A')], ['Yeşil', si(Math.abs(S.is(2)), 'A')], ['Mavi', si(Math.abs(S.is(3)), 'A')]]; }
  });
  D.def('seg7', {
    n: '7 segment gösterge (1 hane)', cat: 'led', ref: 'DS', w: 80, h: 110, tags: '7 segment display gösterge ortak katot anot 5161', dyn: true,
    desc: 'Tek haneli 7 segment LED gösterge (5161AS/BS). Her segment ayrı LED’dir; her birine seri direnç (220–330 Ω) koyun. Ortak katot: COM → GND.',
    pins: ['g', 'f', 'COM', 'a', 'b'].map((n, i) => ({ n, x: 8 + i * 16, y: 0, d: 't' })).concat(['e', 'd', 'COM2', 'c', 'dp'].map((n, i) => ({ n, l: n === 'COM2' ? 'COM' : n, x: 8 + i * 16, y: 110, d: 'b' }))),
    p: { t: 'kk', c: 'kirmizi' }, ui: [{ k: 't', l: 'Tip', t: 'sel', o: [['kk', 'Ortak katot'], ['ka', 'Ortak anot']] }, { k: 'c', l: 'Renk', t: 'sel', o: [['kirmizi', 'Kırmızı'], ['yesil', 'Yeşil'], ['mavi', 'Mavi'], ['beyaz', 'Beyaz']] }],
    seg: { a: [0, 'M27 22h26'], b: [4, 'M56 25l-2 24'], c: [8, 'M53 59l-2 24'], d: [6, 'M23 86h26'], e: [5, 'M19 59l-2 24'], f: [1, 'M22 25l-2 24'], g: [0, 'M25 54h26'], dp: [9, 'M62 86h1'] },
    draw(P, L) {
      const col = LEDC[P.p.c][1], segs = { a: 3, b: 4, c: 8, d: 6, e: 5, f: 1, g: 0, dp: 9 };
      let s = `<rect x="4" y="8" width="72" height="94" rx="3" fill="#1d1d1d"/>`;
      const paths = { a: 'M28 20h24', b: 'M56 24l-3 26', c: 'M52 58l-3 26', d: 'M23 88h24', e: 'M20 58l-3 26', f: 'M24 24l-3 26', g: 'M26 54h24', dp: 'M60 88h2' };
      Object.keys(paths).forEach(k => { const on = L ? Math.min(1, Math.abs(L.i(segs[k])) / 0.01) : 0; s += `<path d="${paths[k]}" stroke="${on > 0.05 ? col : '#3a2020'}" stroke-width="6" stroke-linecap="round" opacity="${0.35 + 0.65 * on}"${on > 0.05 ? ` style="filter:drop-shadow(0 0 3px ${col})"` : ''}/>`; });
      return s + [8, 24, 40, 56, 72].map(x => lead(x, 0, x, 8) + lead(x, 102, x, 110)).join('');
    },
    build(P, B) {
      const com = B.pin(2); B.add({ t: 'R', a: B.pin(2), b: B.pin(7), G: 100 });
      const m = ledModel(LEDC[P.p.c][2]);
      [3, 4, 8, 6, 5, 1, 0, 9].forEach(k => { if (P.p.t === 'kk') diode(B, B.pin(k), com, m); else diode(B, com, B.pin(k), m); });
    },
    info(P, S) { return [['Yanan segmentler', ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'dp'].filter((k, i) => Math.abs(S.is([3, 4, 8, 6, 5, 1, 0, 9][i])) > 0.001).join(' ') || '—']]; }
  });
  D.def('lamba', {
    n: 'Akkor lamba (12 V 5 W)', cat: 'led', ref: 'LA', w: 50, h: 60, tags: 'lamp bulb ampul akkor', dyn: true,
    desc: 'Akkor flamanlı lamba. Soğukken direnci sıcak direncinin ≈ 1/10’u olduğundan açılışta yüksek ani akım çeker.',
    pins: [{ n: '1', x: 15, y: 60, d: 'b' }, { n: '2', x: 35, y: 60, d: 'b' }],
    p: { V: 12, W: 5 }, ui: [{ k: 'V', l: 'Anma gerilimi', t: 'sel', o: [[6, '6 V'], [12, '12 V'], [24, '24 V'], [230, '230 V']] }, { k: 'W', l: 'Güç', t: 'sel', o: [[1, '1 W'], [5, '5 W'], [10, '10 W'], [21, '21 W'], [60, '60 W']] }],
    draw(P, L) {
      const pw = L ? Math.abs((L.v(0) - L.v(1)) * L.i(0)) : 0, b = P.st.dmg ? 0 : Math.min(1, pw / P.p.W);
      return (b > 0.05 ? `<circle cx="25" cy="22" r="${14 + 12 * b}" fill="#ffd36b" opacity="${0.5 * b}" style="filter:blur(6px)"/>` : '') + `<circle cx="25" cy="22" r="18" fill="${b > 0.05 ? `rgba(255,${200 + 40 * b},${120 + 80 * b},${0.5 + 0.5 * b})` : '#eee8d8'}" stroke="#aaa"/><path d="M18 26l3-8 4 8 4-8 3 8" stroke="${b > 0.05 ? '#fff6c0' : '#777'}" fill="none" stroke-width="1.5"/><rect x="15" y="38" width="20" height="12" fill="#b8b8b8"/>` + lead(15, 50, 15, 60) + lead(35, 50, 35, 60);
    },
    build(P, B) {
      const st = P.st, Rh = P.p.V * P.p.V / P.p.W; if (st.T == null) st.T = 0;
      B.add({ t: 'R', a: B.pin(0), b: B.pin(1), r: () => st.dmg ? 1e9 : Rh * (0.1 + 0.9 * st.T) });
    },
    step(P, S) { const pw = Math.abs((S.v(0) - S.v(1)) * S.i(0)); P.st.T += (Math.min(pw / P.p.W, 1.5) - P.st.T) * S.dt / 0.08; if (P.st.T > 1.4) P.st.dmg = 'yandı'; },
    info(P, S) { const pw = Math.abs((S.vs(0) - S.vs(1)) * S.is(0)); return [['Güç', si(pw, 'W') + ' / ' + P.p.W + ' W'], ['Akım', si(S.is(0), 'A')], ['Flaman direnci', si(P.p.V * P.p.V / P.p.W * (0.1 + 0.9 * P.st.T), 'Ω')]]; },
    warn(P) { return P.st.dmg ? ['Lamba flamanı aşırı gerilimden koptu.'] : []; }
  });

  /* ======================================================================
     ANAHTARLAR, BUTONLAR, RÖLELER, SİGORTA
     ====================================================================== */
  D.def('buton', {
    n: 'Push buton (2 bacak)', cat: 'anahtar', ref: 'SW', w: 50, h: 40, tags: 'button push buton tact switch basmalı', dyn: true, hold: true,
    desc: 'Basılı tutulduğu sürece kontak kapanır. Simülasyonda üzerine basılı tutun. Mikrodenetleyici girişinde pull-up / pull-down direnci (veya INPUT_PULLUP) ile kullanın.',
    pins: [{ n: '1', x: 0, y: 30, d: 'l' }, { n: '2', x: 50, y: 30, d: 'r' }],
    draw(P) {
      const on = !!(P.st && (P.st.on || P.st.down));
      let s = lead(0, 30, 10, 30) + lead(40, 30, 50, 30);
      s += `<rect x="7" y="27" width="5" height="6" rx="1" fill="#cbd5e1" stroke="#475569" stroke-width="0.5"/>`;
      s += `<rect x="38" y="27" width="5" height="6" rx="1" fill="#cbd5e1" stroke="#475569" stroke-width="0.5"/>`;
      s += `<rect x="10" y="14" width="30" height="24" rx="2" fill="#18181b" stroke="#09090b"/>`;
      s += `<rect x="11" y="15" width="28" height="22" rx="1.5" fill="#94a3b8" stroke="#475569" stroke-width="0.7"/>`;
      s += `<circle cx="13.5" cy="17.5" r="1.1" fill="#475569"/><circle cx="36.5" cy="17.5" r="1.1" fill="#475569"/>`;
      s += `<circle cx="13.5" cy="34.5" r="1.1" fill="#475569"/><circle cx="36.5" cy="34.5" r="1.1" fill="#475569"/>`;
      s += `<circle cx="25" cy="26" r="9" fill="#1e293b" stroke="#334155" stroke-width="0.8"/>`;
      const capR = on ? 6.8 : 7.8;
      const capCol = on ? '#991b1b' : '#dc2626';
      const capBevel = on ? '#7f1d1d' : '#ef4444';
      s += `<circle cx="25" cy="26" r="${capR}" fill="${capCol}" stroke="${capBevel}" stroke-width="1.2"/>`;
      if (!on) s += `<ellipse cx="23.5" cy="24.5" rx="3.8" ry="2.2" fill="#fca5a5" opacity="0.45"/>`;
      s += T(25, 9, on ? 'BASILI' : 'PUSH', { a: 'middle', fs: 6, c: 'pl', fill: on ? 'var(--accent, #38bdf8)' : 'var(--text-3, #94a3b8)', w: on ? 700 : 400 });
      return s;
    },
    build(P, B) { B.add({ t: 'SW', a: B.pin(0), b: B.pin(1), on: () => !!(P.st?.on || P.st?.down), ron: 0.05, roff: 1e10 }); },
    click(P, down) {
      P.st = P.st || {};
      P.st.on = (down === undefined) ? !P.st.on : !!down;
      P.st.down = P.st.on;
      return true;
    },
    info(P, S) { return [['Durum', (P.st && (P.st.on || P.st.down)) ? 'Basılı (kapalı devre)' : 'Bırakıldı (açık devre)'], ['Akım', si(S && S.is ? S.is(0) : 0, 'A')]]; }
  });
  D.def('buton4', {
    n: 'Tact buton (4 bacak, 6×6 mm)', cat: 'anahtar', ref: 'SW', w: 50, h: 50, tags: 'tactile button 4 pin tact buton 6x6', dyn: true, hold: true,
    desc: '4 bacaklı tact buton: 1–2 ve 3–4 kendi aralarında her zaman bağlıdır, basınca iki taraf birleşir. Breadboard’da en sık yapılan hata: aynı taraftaki bacakları kullanmak.',
    pins: [{ n: '1a', x: 0, y: 10, d: 'l' }, { n: '1b', x: 50, y: 10, d: 'r' }, { n: '2a', x: 0, y: 40, d: 'l' }, { n: '2b', x: 50, y: 40, d: 'r' }],
    draw(P) {
      const on = !!(P.st && (P.st.on || P.st.down));
      let s = lead(0, 10, 6, 10) + lead(44, 10, 50, 10) + lead(0, 40, 6, 40) + lead(44, 40, 50, 40);
      s += `<rect x="4" y="8" width="4" height="4" rx="0.8" fill="#cbd5e1"/>`;
      s += `<rect x="42" y="8" width="4" height="4" rx="0.8" fill="#cbd5e1"/>`;
      s += `<rect x="4" y="38" width="4" height="4" rx="0.8" fill="#cbd5e1"/>`;
      s += `<rect x="42" y="38" width="4" height="4" rx="0.8" fill="#cbd5e1"/>`;
      s += `<rect x="6" y="6" width="38" height="38" rx="2.5" fill="#18181b" stroke="#09090b"/>`;
      s += `<rect x="8" y="8" width="34" height="34" rx="2" fill="#94a3b8" stroke="#64748b" stroke-width="0.8"/>`;
      s += `<circle cx="11.5" cy="11.5" r="1.3" fill="#475569"/><circle cx="38.5" cy="11.5" r="1.3" fill="#475569"/>`;
      s += `<circle cx="11.5" cy="38.5" r="1.3" fill="#475569"/><circle cx="38.5" cy="38.5" r="1.3" fill="#475569"/>`;
      s += `<circle cx="25" cy="25" r="10.5" fill="#0f172a" stroke="#334155" stroke-width="0.8"/>`;
      const capR = on ? 7.6 : 8.8;
      const capCol = on ? '#09090b' : '#27272a';
      const capStroke = on ? '#38bdf8' : '#52525b';
      s += `<circle cx="25" cy="25" r="${capR}" fill="${capCol}" stroke="${capStroke}" stroke-width="${on ? 1.5 : 1}"/>`;
      if (!on) s += `<ellipse cx="23.5" cy="23.5" rx="4.2" ry="2.8" fill="#71717a" opacity="0.35"/>`;
      if (on) s += `<circle cx="25" cy="25" r="4.2" fill="none" stroke="#38bdf8" stroke-dasharray="2,2"/>`;
      s += T(25, 4, on ? 'BASILI' : '6×6 TACT', { a: 'middle', fs: 5.5, c: 'pl', fill: on ? 'var(--accent, #38bdf8)' : 'var(--text-3, #94a3b8)', w: on ? 700 : 400 });
      return s;
    },
    build(P, B) { B.add({ t: 'R', a: B.pin(0), b: B.pin(1), G: 100 }); B.add({ t: 'R', a: B.pin(2), b: B.pin(3), G: 100 }); B.add({ t: 'SW', a: B.pin(0), b: B.pin(2), on: () => !!(P.st?.on || P.st?.down), ron: 0.05, roff: 1e10 }); },
    click(P, down) {
      P.st = P.st || {};
      P.st.on = (down === undefined) ? !P.st.on : !!down;
      P.st.down = P.st.on;
      return true;
    },
    info(P, S) { return [['Durum', (P.st && (P.st.on || P.st.down)) ? 'Basılı (1-2 ve 3-4 bağlı)' : 'Bırakıldı (açık devre)'], ['Akım', si(S && S.is ? S.is(0) : 0, 'A')]]; }
  });
  D.def('anahtar', {
    n: 'Anahtar (SPST toggle açma-kapama)', cat: 'anahtar', ref: 'SW', w: 50, h: 40, tags: 'switch toggle on off anahtar mandallı bat', dyn: true,
    desc: 'Kalıcı konumlu açma-kapama toggle anahtarı. Mandalına tıklayarak konumu değiştirin.',
    pins: [{ n: '1', x: 0, y: 30, d: 'l' }, { n: '2', x: 50, y: 30, d: 'r' }],
    p: { on: false }, ui: [{ k: 'on', l: 'Kapalı (iletimde)', t: 'tog', live: true }],
    draw(P) {
      const on = !!(P.p?.on ?? P.st?.on);
      let s = lead(0, 30, 8, 30) + lead(42, 30, 50, 30);
      s += `<rect x="6" y="27" width="4" height="6" rx="1" fill="#cbd5e1" stroke="#64748b" stroke-width="0.5"/>`;
      s += `<rect x="40" y="27" width="4" height="6" rx="1" fill="#cbd5e1" stroke="#64748b" stroke-width="0.5"/>`;
      s += `<rect x="8" y="14" width="34" height="24" rx="2" fill="#1e3a8a" stroke="#0f172a" stroke-width="1"/>`;
      s += `<rect x="11" y="14" width="28" height="5" fill="#94a3b8" stroke="#475569" stroke-width="0.6"/>`;
      s += `<polygon points="19,19 31,19 34,23 31,27 19,27 16,23" fill="#cbd5e1" stroke="#475569" stroke-width="0.7"/>`;
      s += `<circle cx="25" cy="23" r="5" fill="#64748b" stroke="#334155" stroke-width="0.8"/>`;
      const tipX = on ? 34 : 16;
      const tipY = 12;
      s += `<line x1="25" y1="23" x2="${tipX}" y2="${tipY}" stroke="#e2e8f0" stroke-width="3.5" stroke-linecap="round"/>`;
      s += `<circle cx="${tipX}" cy="${tipY}" r="3.2" fill="#f8fafc" stroke="#94a3b8" stroke-width="0.8"/>`;
      s += `<circle cx="${tipX - 0.7}" cy="${tipY - 0.7}" r="1.1" fill="#fff" opacity="0.85"/>`;
      s += ledDot(25, 33, on, '#22c55e');
      s += T(25, 9, on ? 'ON (AÇIK)' : 'OFF (KAPALI)', { a: 'middle', fs: 5.8, c: 'pl', fill: on ? '#22c55e' : '#94a3b8', w: on ? 700 : 400 });
      return s;
    },
    build(P, B) { B.add({ t: 'SW', a: B.pin(0), b: B.pin(1), on: () => !!(P.p?.on ?? P.st?.on), ron: 0.02, roff: 1e10 }); },
    click(P) {
      P.p = P.p || {};
      P.st = P.st || {};
      const next = !(P.p.on ?? P.st.on);
      P.p.on = next;
      P.st.on = next;
      return true;
    },
    info(P, S) { const on = !!(P.p?.on ?? P.st?.on); return [['Durum', on ? 'AÇIK (İletimde)' : 'KAPALI (Kesimde)'], ['Akım', si(S && S.is ? S.is(0) : 0, 'A')]]; }
  });
  D.def('anahtar-spdt', {
    n: 'Sürgülü anahtar (SPDT)', cat: 'anahtar', ref: 'SW', w: 60, h: 40, tags: 'slide switch spdt sürgülü iki konumlu', dyn: true,
    desc: 'Tek kutup iki konum: orta uç (COM) A veya B’ye bağlanır.',
    pins: [{ n: 'A', x: 10, y: 40, d: 'b' }, { n: 'COM', x: 30, y: 40, d: 'b' }, { n: 'B', x: 50, y: 40, d: 'b' }],
    p: { pos: 'A' }, ui: [{ k: 'pos', l: 'Konum', t: 'sel', o: [['A', 'COM–A'], ['B', 'COM–B']], live: true }],
    draw(P) {
      const isA = (P.p?.pos !== 'B');
      let s = lead(10, 30, 10, 40) + lead(30, 30, 30, 40) + lead(50, 30, 50, 40);
      s += `<rect x="4" y="8" width="52" height="22" rx="2" fill="#cbd5e1" stroke="#64748b" stroke-width="0.8"/>`;
      s += `<circle cx="7.5" cy="19" r="1.6" fill="#475569"/><circle cx="52.5" cy="19" r="1.6" fill="#475569"/>`;
      s += `<rect x="12" y="11" width="36" height="16" rx="1" fill="#0f172a" stroke="#1e293b"/>`;
      const bridgeTarget = isA ? 16 : 44;
      s += `<path d="M30 25 L${bridgeTarget} 25" stroke="#f59e0b" stroke-width="1.8" stroke-dasharray="2,1"/>`;
      const knobX = isA ? 14 : 32;
      s += `<rect x="${knobX}" y="9" width="14" height="20" rx="1.5" fill="#18181b" stroke="#3f3f46" stroke-width="0.8"/>`;
      s += `<line x1="${knobX + 4}" y1="12" x2="${knobX + 4}" y2="26" stroke="#52525b" stroke-width="0.8"/>`;
      s += `<line x1="${knobX + 7}" y1="12" x2="${knobX + 7}" y2="26" stroke="#52525b" stroke-width="0.8"/>`;
      s += `<line x1="${knobX + 10}" y1="12" x2="${knobX + 10}" y2="26" stroke="#52525b" stroke-width="0.8"/>`;
      s += T(10, 37, 'A', { a: 'middle', fs: 5.5, fill: isA ? '#22c55e' : '#64748b', c: 'pl', w: isA ? 700 : 400 });
      s += T(30, 37, 'COM', { a: 'middle', fs: 5, fill: '#38bdf8', c: 'pl', w: 700 });
      s += T(50, 37, 'B', { a: 'middle', fs: 5.5, fill: !isA ? '#22c55e' : '#64748b', c: 'pl', w: !isA ? 700 : 400 });
      s += T(30, 6, isA ? 'COM → A' : 'COM → B', { a: 'middle', fs: 6, fill: '#38bdf8', c: 'pl', w: 600 });
      return s;
    },
    build(P, B) { B.add({ t: 'SW', a: B.pin(1), b: B.pin(0), on: () => P.p?.pos === 'A', ron: 0.03, roff: 1e10 }); B.add({ t: 'SW', a: B.pin(1), b: B.pin(2), on: () => P.p?.pos === 'B', ron: 0.03, roff: 1e10 }); },
    click(P) { P.p = P.p || {}; P.p.pos = P.p.pos === 'A' ? 'B' : 'A'; return true; },
    info(P, S) { const pos = P.p?.pos === 'B' ? 'COM–B' : 'COM–A'; return [['Konum', pos], ['Akım', si(S && S.is ? S.is(0) : 0, 'A')]]; }
  });
  D.def('rocker-switch', {
    n: 'Rocker switch (Beşik tipi on/off anahtarı)', cat: 'anahtar', ref: 'SW', w: 60, h: 45, tags: 'rocker switch beşik anahtar on off kcd1 spst spdt besik', dyn: true,
    desc: 'Beşik tipi açma-kapama anahtarı (KCD1). I ve O sembollü basmalı kapağa tıklayarak açıp kapatın.',
    pins: [{ n: '1', x: 0, y: 25, d: 'l' }, { n: '2', x: 60, y: 25, d: 'r' }],
    p: { on: false }, ui: [{ k: 'on', l: 'Konum (I/O)', t: 'tog', live: true }],
    draw(P) {
      const on = !!(P.st?.on ?? P.p?.on);
      let s = lead(0, 25, 8, 25) + lead(52, 25, 60, 25);
      s += `<rect x="6" y="22" width="4" height="6" rx="1" fill="#cbd5e1" stroke="#64748b" stroke-width="0.5"/>`;
      s += `<rect x="50" y="22" width="4" height="6" rx="1" fill="#cbd5e1" stroke="#64748b" stroke-width="0.5"/>`;
      s += `<rect x="8" y="10" width="44" height="30" rx="3" fill="#18181b" stroke="#3f3f46" stroke-width="1.2"/>`;
      s += `<polygon points="8,16 6,18 6,22 8,24" fill="#3f3f46"/>`;
      s += `<polygon points="52,16 54,18 54,22 52,24" fill="#3f3f46"/>`;
      s += `<rect x="12" y="14" width="36" height="22" rx="2" fill="#09090b"/>`;
      const oFill = on ? '#3f3f46' : '#18181b';
      const iFill = on ? '#18181b' : '#3f3f46';
      const oStroke = on ? '#52525b' : '#27272a';
      const iStroke = on ? '#27272a' : '#52525b';
      s += `<rect x="13" y="15" width="17" height="20" rx="1" fill="${oFill}" stroke="${oStroke}" stroke-width="0.7"/>`;
      s += `<rect x="30" y="15" width="17" height="20" rx="1" fill="${iFill}" stroke="${iStroke}" stroke-width="0.7"/>`;
      s += `<line x1="30" y1="15" x2="30" y2="35" stroke="#09090b" stroke-width="1"/>`;
      s += `<circle cx="21.5" cy="25" r="4.2" fill="none" stroke="${on ? '#94a3b8' : '#ffffff'}" stroke-width="1.8"/>`;
      s += `<line x1="38.5" y1="21" x2="38.5" y2="29" stroke="${on ? '#ffffff' : '#94a3b8'}" stroke-width="2.2" stroke-linecap="round"/>`;
      if (on) s += `<line x1="34" y1="33" x2="43" y2="33" stroke="#22c55e" stroke-width="1.5" stroke-linecap="round"/>`;
      s += T(30, 7, on ? 'AÇIK (I)' : 'KAPALI (O)', { a: 'middle', fs: 6, c: 'pl', fill: on ? '#22c55e' : '#94a3b8', w: on ? 700 : 400 });
      return s;
    },
    build(P, B) {
      const isOn = () => !!(P.st?.on ?? P.p?.on);
      if (P.pins && P.pins.length >= 3) {
        B.add({ t: 'SW', a: B.pin(1), b: B.pin(2), on: isOn, ron: 0.02, roff: 1e10 });
        B.add({ t: 'SW', a: B.pin(1), b: B.pin(0), on: () => !isOn(), ron: 0.02, roff: 1e10 });
      } else {
        B.add({ t: 'SW', a: B.pin(0), b: B.pin(1), on: isOn, ron: 0.02, roff: 1e10 });
      }
    },
    click(P) {
      P.p = P.p || {};
      P.st = P.st || {};
      const next = !(P.p.on ?? P.st.on);
      P.p.on = next;
      P.st.on = next;
      return true;
    },
    info(P, S) { const on = !!(P.st?.on ?? P.p?.on); return [['Konum', on ? 'AÇIK (I - İletimde)' : 'KAPALI (O - Kesimde)'], ['Akım', si(S && S.is ? S.is(0) : 0, 'A')]]; }
  });
  D.def('buton-latch', {
    n: 'Kilitlemeli buton (Latch push button)', cat: 'anahtar', ref: 'SW', w: 50, h: 50, tags: 'latch button kilitlemeli push bas bırak anahtar switch on off', dyn: true,
    desc: 'Kilitlemeli bas-bırak buton: basılınca kilitlenir (ON), tekrar basılınca serbest kalır (OFF). Vandal-proof metal gövde.',
    pins: [{ n: '1', x: 0, y: 25, d: 'l' }, { n: '2', x: 50, y: 25, d: 'r' }],
    p: { on: false }, ui: [{ k: 'on', l: 'Kilitli (İletimde)', t: 'tog', live: true }],
    draw(P) {
      const on = !!(P.st?.on ?? P.p?.on);
      let s = lead(0, 25, 10, 25) + lead(40, 25, 50, 25);
      s += `<rect x="7" y="22" width="5" height="6" rx="1" fill="#cbd5e1" stroke="#64748b" stroke-width="0.5"/>`;
      s += `<rect x="38" y="22" width="5" height="6" rx="1" fill="#cbd5e1" stroke="#64748b" stroke-width="0.5"/>`;
      s += `<circle cx="25" cy="25" r="18" fill="#18181b" stroke="#3f3f46" stroke-width="1"/>`;
      s += `<circle cx="25" cy="25" r="16" fill="#94a3b8" stroke="#64748b" stroke-width="0.8"/>`;
      const ringCol = on ? '#22c55e' : '#334155';
      s += `<circle cx="25" cy="25" r="13" fill="none" stroke="${ringCol}" stroke-width="${on ? 2.5 : 2}"${on ? ' style="filter:drop-shadow(0 0 3px #22c55e)"' : ''}/>`;
      const capR = on ? 8.5 : 10.2;
      const capFill = on ? '#0f172a' : '#cbd5e1';
      const capStroke = on ? '#22c55e' : '#64748b';
      s += `<circle cx="25" cy="25" r="${capR}" fill="${capFill}" stroke="${capStroke}" stroke-width="1"/>`;
      const symCol = on ? '#22c55e' : '#475569';
      s += `<circle cx="25" cy="25" r="4.5" fill="none" stroke="${symCol}" stroke-width="1.2" stroke-dasharray="21,7" transform="rotate(-90 25 25)"/>`;
      s += `<line x1="25" y1="18.5" x2="25" y2="23.5" stroke="${symCol}" stroke-width="1.4" stroke-linecap="round"/>`;
      s += T(25, 5, on ? 'KİLİTLİ (ON)' : 'LATCH (OFF)', { a: 'middle', fs: 6, c: 'pl', fill: on ? '#22c55e' : '#94a3b8', w: on ? 700 : 400 });
      return s;
    },
    build(P, B) { B.add({ t: 'SW', a: B.pin(0), b: B.pin(1), on: () => !!(P.st?.on ?? P.p?.on), ron: 0.03, roff: 1e10 }); },
    click(P) {
      P.p = P.p || {};
      P.st = P.st || {};
      const next = !(P.p.on ?? P.st.on);
      P.p.on = next;
      P.st.on = next;
      return true;
    },
    info(P, S) { const on = !!(P.st?.on ?? P.p?.on); return [['Durum', on ? 'Kilitli (ON - Devre kapalı)' : 'Serbest (OFF - Devre açık)'], ['Akım', si(S && S.is ? S.is(0) : 0, 'A')]]; }
  });
  D.def('limit', {
    n: 'Limit anahtarı (mikro switch)', cat: 'anahtar', ref: 'SW', w: 60, h: 50, tags: 'limit switch micro switch endstop sınır', dyn: true, hold: true,
    desc: 'Mikro anahtar: kola basılınca COM–NO kapanır, COM–NC açılır. 3B yazıcı endstop ve makine sınır anahtarı.',
    pins: [{ n: 'COM', x: 10, y: 50, d: 'b' }, { n: 'NC', x: 30, y: 50, d: 'b' }, { n: 'NO', x: 50, y: 50, d: 'b' }],
    draw(P) { return `<rect x="4" y="16" width="52" height="26" rx="2" fill="#222"/><path d="M10 ${P.st.on ? 14 : 6}L54 ${P.st.on ? 14 : 2}" stroke="#bbb" stroke-width="2.5"/><circle cx="54" cy="${P.st.on ? 14 : 2}" r="3" fill="#ddd"/>` + T(30, 33, 'NO/NC', { a: 'middle', fs: 6, fill: '#aaa', c: 'pl' }) + lead(10, 42, 10, 50) + lead(30, 42, 30, 50) + lead(50, 42, 50, 50); },
    build(P, B) { B.add({ t: 'SW', a: B.pin(0), b: B.pin(2), on: () => !!P.st.on, ron: 0.02, roff: 1e10 }); B.add({ t: 'SW', a: B.pin(0), b: B.pin(1), on: () => !P.st.on, ron: 0.02, roff: 1e10 }); },
    click(P, down) { P.st.on = down; return true; }
  });
  D.def('reed', {
    n: 'Reed röle (manyetik anahtar)', cat: 'anahtar', ref: 'SW', w: 80, h: 30, tags: 'reed switch magnet mıknatıs kapı sensörü', dyn: true,
    desc: 'Cam tüp içinde iki esnek kontak: yanına mıknatıs gelince kapanır. Kapı/pencere sensörü, seviye şamandırası.',
    pins: [{ n: '1', x: 0, y: 15, d: 'l' }, { n: '2', x: 80, y: 15, d: 'r' }],
    p: { mag: false }, ui: [{ k: 'mag', l: 'Mıknatıs yakın', t: 'tog', live: true }],
    draw(P) { return lead(0, 15, 16, 15) + lead(64, 15, 80, 15) + `<rect x="16" y="8" width="48" height="14" rx="7" fill="#cfe8f0" opacity=".7" stroke="#8ab"/><path d="M18 15h20l${P.p.mag ? 4 : 4} ${P.p.mag ? 0 : -3}M62 15H44" stroke="#776" stroke-width="1.6" fill="none"/>` + (P.p.mag ? `<rect x="26" y="-6" width="28" height="9" fill="#c43f2f"/><rect x="40" y="-6" width="14" height="9" fill="#2b5fc9"/>` : ''); },
    build(P, B) { B.add({ t: 'SW', a: B.pin(0), b: B.pin(1), on: () => !!P.p.mag, ron: 0.1, roff: 1e10 }); },
    click(P) { P.p.mag = !P.p.mag; return true; }
  });
  // röle: bobin + SPDT kontak, çekme / bırakma gerilimi histerezisli
  function relayDef(id, o) {
    D.def(id, Object.assign({
      cat: 'anahtar', ref: 'K', w: 80, h: 70, tags: 'relay röle songle srd ' + o.V + 'v', dyn: true,
      pins: [{ n: 'Bobin 1', l: 'A1', x: 0, y: 15, d: 'l' }, { n: 'Bobin 2', l: 'A2', x: 0, y: 55, d: 'l' }, { n: 'COM', x: 80, y: 35, d: 'r' }, { n: 'NC', x: 80, y: 15, d: 'r' }, { n: 'NO', x: 80, y: 55, d: 'r' }],
      iso: [[0, 1], [2, 3, 4]],
      draw(P) {
        const on = P.st.on;
        return `<rect x="0" y="0" width="80" height="70" rx="2" fill="#1f5fbf"/>` + T(40, 22, 'SRD-' + String(o.V).padStart(2, '0') + 'VDC', { a: 'middle', fs: 7, fill: '#fff', c: 'pl', w: 700 }) + T(40, 32, '10A 250VAC', { a: 'middle', fs: 6, fill: '#dde', c: 'pl' }) +
          `<path d="M60 35L${on ? 68 : 68} ${on ? 52 : 18}" stroke="#ffd" stroke-width="2"/>` + T(10, 18, 'A1', { fs: 6, fill: '#cde', c: 'pl' }) + T(10, 58, 'A2', { fs: 6, fill: '#cde', c: 'pl' }) +
          T(70, 12, 'NC', { a: 'end', fs: 6, fill: '#cde', c: 'pl' }) + T(70, 64, 'NO', { a: 'end', fs: 6, fill: '#cde', c: 'pl' }) + T(56, 38, 'COM', { a: 'end', fs: 6, fill: '#cde', c: 'pl' }) + ledDot(40, 52, on, '#ffd21a') + T(40, 63, on ? 'ÇEKTİ' : 'BIRAKTI', { a: 'middle', fs: 6, fill: '#fff', c: 'pl' });
      },
      build(P, B) {
        const a1 = B.pin(0), a2 = B.pin(1), m = B.node();
        P._e = { l: B.add({ t: 'L', a: a1, b: a2, l: o.L, r: o.R, i: P.st.il || 0 }) };
        B.add({ t: 'SW', a: B.pin(2), b: B.pin(4), on: () => !!P.st.on, ron: 0.03, roff: 1e10 });
        B.add({ t: 'SW', a: B.pin(2), b: B.pin(3), on: () => !P.st.on, ron: 0.03, roff: 1e10 });
      },
      step(P, S) {
        const i = Math.abs(P._e.l.i); P.st.il = P._e.l.i;
        if (!P.st.on && i > o.V * 0.75 / o.R) P.st.on = true;
        else if (P.st.on && i < o.V * 0.1 / o.R) P.st.on = false;
        // bobin bırakılırken oluşan gerilim sıçraması
        P.st.spike = Math.max((P.st.spike || 0) * 0.995, Math.abs(S.v(0) - S.v(1)));
      },
      info(P, S) { return [['Bobin gerilimi', fx(S.vs(0) - S.vs(1), 2) + ' V'], ['Bobin akımı', si(Math.abs(P._e && P._e.l.i || 0), 'A') + ' (çekme ≈ ' + si(o.V * 0.75 / o.R, 'A') + ')'], ['Kontak', P.st.on ? 'COM–NO kapalı' : 'COM–NC kapalı'], ['Kontak akımı', si(S.is(2), 'A')]]; },
      warn(P, S) { const w = []; if (Math.abs(S.vs(0) - S.vs(1)) > o.V * 1.6) w.push('Bobinde yüksek gerilim sıçraması: bobine ters paralel diyot (1N4007/1N4148) bağlayın.'); if (Math.abs(S.is(2)) > 10) w.push('Kontak akımı 10 A sınırını aşıyor.'); return w; }
    }, o));
  }
  relayDef('role-5v', { n: 'Röle 5 V SPDT (SRD-05VDC)', V: 5, R: 70, L: 0.2, desc: 'Songle SRD-05VDC-SL-C: bobin 5 V / 70 Ω (≈ 71 mA). Mikrodenetleyici pini doğrudan süremez: NPN transistör + serbest geçiş diyotu gerekir. Kontak 10 A 250 V AC.' });
  relayDef('role-12v', { n: 'Röle 12 V SPDT (SRD-12VDC)', V: 12, R: 400, L: 0.8, desc: 'Songle SRD-12VDC-SL-C: bobin 12 V / 400 Ω (30 mA). Kontak 10 A 250 V AC.' });
  relayDef('role-3v', { n: 'Röle 3 V SPDT (SRD-03VDC)', V: 3, R: 25, L: 0.08, desc: 'Songle SRD-03VDC: bobin 3 V / 25 Ω (120 mA).' });
  D.def('sigorta', {
    n: 'Sigorta (cam / PTC)', cat: 'anahtar', ref: 'F', w: 80, h: 20, tags: 'fuse sigorta ptc polyfuse resettable', dyn: true,
    desc: 'Anma akımının ≈ 2 katında kısa sürede atar. PTC (resettable) tipi akım kesilince kendiliğinden toparlanır; cam sigorta değiştirilmelidir (“Hasarları onar”).',
    pins: [{ n: '1', x: 0, y: 10, d: 'l' }, { n: '2', x: 80, y: 10, d: 'r' }],
    p: { I: 1, t: 'cam' }, ui: [{ k: 'I', l: 'Anma akımı', t: 'sel', o: [0.1, 0.25, 0.5, 1, 2, 3, 5, 10].map(v => [v, si(v, 'A')]) }, { k: 't', l: 'Tip', t: 'sel', o: [['cam', 'Cam (hızlı)'], ['ptc', 'PTC (kendini kurtaran)']] }],
    label: P => si(P.p.I, 'A'),
    draw(P) { const d = P.st.dmg || P.st.trip; return lead(0, 10, 16, 10) + lead(64, 10, 80, 10) + (P.p.t === 'ptc' ? `<rect x="22" y="1" width="36" height="18" rx="9" fill="${d ? '#7a4a24' : '#e4b23a'}"/>` + T(40, 13, 'PTC', { a: 'middle', fs: 7, fill: '#333', c: 'pl' }) : `<rect x="16" y="4" width="8" height="12" fill="#bbb"/><rect x="56" y="4" width="8" height="12" fill="#bbb"/><rect x="24" y="5" width="32" height="10" fill="#dff" opacity=".6" stroke="#9bb"/>` + (d ? '<path d="M24 10h10M46 10h10" stroke="#555"/><path d="M34 6l12 8" stroke="#000" opacity=".4"/>' : '<path d="M24 10h32" stroke="#888" stroke-width=".8"/>')); },
    build(P, B) { const st = P.st; B.add({ t: 'R', a: B.pin(0), b: B.pin(1), r: () => (st.dmg || st.trip) ? 1e8 : 0.05 / P.p.I }); },
    step(P, S) {
      const i = Math.abs(S.i(0)), r = i / P.p.I;
      P.st.h = Math.max(0, (P.st.h || 0) + (r * r - 1) * S.dt);
      if (P.st.h > (P.p.t === 'ptc' ? 1.5 : 0.25)) { if (P.p.t === 'ptc') P.st.trip = true; else P.st.dmg = 'attı'; }
      if (P.st.trip && Math.abs(S.v(0) - S.v(1)) < 0.5) { P.st.trip = false; P.st.h = 0; }
    },
    info(P, S) { return [['Akım', si(S.is(0), 'A') + ' / ' + si(P.p.I, 'A')], ['Durum', P.st.dmg ? 'ATTI' : P.st.trip ? 'Tetiklendi (yüksek direnç)' : 'Sağlam']]; },
    warn(P) { return P.st.dmg ? ['Sigorta attı: aşırı akım veya kısa devreyi giderip sigortayı değiştirin (“Hasarları onar”).'] : P.st.trip ? ['PTC sigorta tetiklendi; akım kesilince toparlanır.'] : []; }
  });

  /* ======================================================================
     ÇIKIŞ ELEMANLARI: buzzer, hoparlör, motorlar, servo, fan
     ====================================================================== */
  D.def('buzzer-aktif', {
    n: 'Aktif buzzer (5 V)', cat: 'cikis', ref: 'BZ', w: 50, h: 60, tags: 'buzzer active aktif bip ses', dyn: true, sound: true,
    desc: 'İçinde osilatör olan buzzer: DC verince ≈ 2,3 kHz öter (≈ 25–30 mA). Kutupludur: uzun bacak (+). Pinden doğrudan sürmek sınırda; transistör önerilir.',
    pins: [{ n: '+', x: 15, y: 60, d: 'b' }, { n: '−', x: 35, y: 60, d: 'b' }],
    p: { V: 5 }, ui: [{ k: 'V', l: 'Anma gerilimi', t: 'sel', o: [[3.3, '3,3 V'], [5, '5 V'], [12, '12 V']] }],
    draw(P, L) { const on = L && L.v(0) - L.v(1) > P.p.V * 0.5; return lead(15, 60, 15, 44) + lead(35, 60, 35, 44) + `<circle cx="25" cy="24" r="21" fill="#1a1a1a"/><circle cx="25" cy="24" r="4" fill="#444"/>` + T(10, 12, '+', { fs: 8, fill: '#ddd', c: 'pl' }) + (on ? `<path d="M48 14q6 10 0 20M52 9q9 15 0 30" stroke="var(--accent)" fill="none" stroke-width="1.5"/>` : ''); },
    build(P, B) { const a = B.pin(0), b = B.pin(1); diode(B, a, b, { is: isFor(1.8, 0.0275 * P.p.V / 5, 3), n: 3, rs: P.p.V / 0.03 * 0.6 }); },
    sound(P, S) { return S.vs(0) - S.vs(1) > P.p.V * 0.5 ? { f: 2300, g: Math.min(1, (S.vs(0) - S.vs(1)) / P.p.V) } : null; },
    info(P, S) { return [['Gerilim', fx(S.vs(0) - S.vs(1), 2) + ' V'], ['Akım', si(S.is(0), 'A')], ['Durum', S.vs(0) - S.vs(1) > P.p.V * 0.5 ? 'ÖTÜYOR (≈ 2,3 kHz)' : 'Sessiz']]; }
  });
  D.def('buzzer-pasif', {
    n: 'Pasif buzzer / hoparlör', cat: 'cikis', ref: 'LS', w: 50, h: 60, tags: 'passive buzzer speaker hoparlör tone ton', dyn: true, sound: true,
    desc: 'İçinde osilatör yoktur: ses için kare dalga (tone()) gerekir; frekans pinden gelen sinyalin frekansıdır. Sabit DC verilince ses çıkmaz.',
    pins: [{ n: '+', x: 15, y: 60, d: 'b' }, { n: '−', x: 35, y: 60, d: 'b' }],
    p: { R: 16 }, ui: [{ k: 'R', l: 'Empedans', t: 'sel', o: [[8, '8 Ω hoparlör'], [16, '16 Ω pasif buzzer'], [42, '42 Ω piezo eşdeğeri']] }],
    draw(P, L) { const on = P.st.f > 20; return lead(15, 60, 15, 44) + lead(35, 60, 35, 44) + `<circle cx="25" cy="24" r="21" fill="#202a1a"/><circle cx="25" cy="24" r="14" fill="none" stroke="#555"/>` + T(25, 27, on ? si(P.st.f, 'Hz', 0) : 'PASİF', { a: 'middle', fs: 6.5, fill: '#bbb', c: 'pl' }) + (on ? `<path d="M48 14q6 10 0 20M52 9q9 15 0 30" stroke="var(--accent)" fill="none" stroke-width="1.5"/>` : ''); },
    build(P, B) { B.add({ t: 'L', a: B.pin(0), b: B.pin(1), l: 1e-4, r: P.p.R }); },
    step(P, S) {
      const v = S.v(0) - S.v(1), st = P.st, hi = v > 0.5;
      st.tw = (st.tw || 0) + S.dt;
      if (hi && !st.hi) { st.n = (st.n || 0) + 1; }
      st.hi = hi;
      if (st.tw > 0.1) { st.f = st.n / st.tw; st.n = 0; st.tw = 0; st.amp = Math.abs(v); }
    },
    sound(P) { return P.st.f > 20 ? { f: P.st.f, g: 0.7 } : null; },
    info(P, S) { return [['Algılanan frekans', P.st.f > 1 ? si(P.st.f, 'Hz') : '— (ses yok)'], ['Akım', si(S.is(0), 'A')]]; }
  });
  function motorDef(id, o) {
    D.def(id, Object.assign({
      cat: 'cikis', ref: 'M', w: 80, h: 60, tags: 'dc motor', dyn: true,
      pins: [{ n: '+', x: 0, y: 20, d: 'l' }, { n: '−', x: 0, y: 40, d: 'l' }],
      p: { yuk: 0 }, ui: [{ k: 'yuk', l: 'Mil yükü', t: 'rng', u: '%', min: 0, max: 100, step: 1, live: true }],
      draw(P) {
        const a = P.st.ang || 0, w = P.st.w || 0;
        let s = `<rect x="6" y="6" width="${o.gear ? 44 : 54}" height="48" rx="${o.gear ? 3 : 22}" fill="${o.col}"/>`;
        if (o.gear) s += `<rect x="50" y="10" width="26" height="40" rx="3" fill="#f2c94c"/>`;
        const cx = o.gear ? 63 : 66, cy = 30;
        s += `<g transform="rotate(${a * 180 / Math.PI} ${cx} ${cy})"><circle cx="${cx}" cy="${cy}" r="${o.gear ? 10 : 6}" fill="#ddd" stroke="#888"/><rect x="${cx - 1.5}" y="${cy - (o.gear ? 10 : 6)}" width="3" height="${o.gear ? 20 : 12}" fill="#666"/></g>`;
        s += T(o.gear ? 28 : 32, 33, fx(Math.abs(w) * 60 / (2 * Math.PI) / (o.ratio || 1), 0) + ' rpm', { a: 'middle', fs: 7, fill: '#fff', c: 'pl' });
        return s + lead(0, 20, 6, 20) + lead(0, 40, 6, 40);
      },
      build(P, B) {
        const st = P.st; if (st.w == null) st.w = 0;
        const m = B.node();
        P._e = { l: B.add({ t: 'L', a: B.pin(0), b: m, l: o.L, r: o.R, i: st.il || 0 }) };
        P._e.emf = B.add({ t: 'V', a: m, b: B.pin(1), r: 0, val: () => o.ke * st.w });
      },
      step(P, S) {
        const st = P.st, i = P._e.l.i; st.il = i;
        const Tl = o.tl * P.p.yuk / 100 * Math.sign(st.w || 1e-9);
        const fric = o.b * st.w + (Math.abs(st.w) > 0.5 ? 0.02 * o.tl * Math.sign(st.w) : 0);
        st.w += (o.ke * i - fric - Tl) / o.J * S.dt;
        if (Math.abs(st.w) < 0.3 && Math.abs(o.ke * i) < 0.03 * o.tl) st.w = 0;
        st.ang = ((st.ang || 0) + st.w / (o.ratio || 1) * S.dt * (o.ratio ? 1 : 0.02)) % (2 * Math.PI);
      },
      info(P, S) { const i = P._e ? P._e.l.i : 0, w = P.st.w || 0; return [['Gerilim', fx(S.vs(0) - S.vs(1), 2) + ' V'], ['Akım', si(i, 'A')], ['Devir (motor)', fx(w * 60 / (2 * Math.PI), 0) + ' dev/dk'], o.ratio ? ['Devir (çıkış mili)', fx(w * 60 / (2 * Math.PI) / o.ratio, 0) + ' dev/dk'] : null, ['Kilitlenme akımı', si(o.Vn / o.R, 'A') + ' @ ' + o.Vn + ' V']].filter(Boolean); },
      warn(P, S) { const i = Math.abs(P._e ? P._e.l.i : 0), w = []; if (i > o.Vn / o.R * 0.6 && Math.abs(P.st.w) < 1) w.push('Motor kilitli (stall): çok yüksek akım çekiyor.'); if (S.vs(0) - S.vs(1) > o.Vn * 1.5) w.push(`Motor anma geriliminin (${o.Vn} V) çok üstünde.`); return w; }
    }, o));
  }
  motorDef('motor-tt', { n: 'TT redüktörlü DC motor (3–6 V)', gear: true, col: '#d8d8d8', R: 7.5, L: 1e-3, ke: 0.0042, J: 2e-7, b: 5e-8, tl: 0.008, ratio: 48, Vn: 6, desc: 'Robot arabalarda kullanılan sarı TT motor (1:48). 6 V’ta boşta ≈ 200 dev/dk, ≈ 150 mA; kilitlenmede ≈ 0,8 A. Pinden doğrudan sürülmez: transistör, MOSFET veya L298N/TB6612 gerekir.' });
  motorDef('motor-130', { n: 'DC motor 130 tipi (3–6 V)', col: '#c0c4c8', R: 2.2, L: 3e-4, ke: 0.0025, J: 5e-8, b: 2e-8, tl: 0.004, Vn: 6, desc: 'Küçük fırçalı DC motor (130/RF-300): 3–6 V, boşta ≈ 10000 dev/dk, 0,2–2 A. Arka EMK hızla artar, akım düşer.' });
  motorDef('motor-775', { n: 'DC motor 775 (12 V)', col: '#9aa0a6', R: 0.35, L: 2e-4, ke: 0.011, J: 4e-6, b: 4e-7, tl: 0.15, Vn: 12, desc: 'Güçlü 775 motor: 12 V, boşta ≈ 10000 dev/dk, kilitlenmede ≈ 30 A. MOSFET + 10 A üzeri kaynak gerekir.' });
  motorDef('fan-12v', { n: 'Soğutma fanı 12 V (80 mm)', col: '#222', R: 60, L: 5e-3, ke: 0.0042, J: 2e-6, b: 3e-7, tl: 0.002, Vn: 12, tags: 'fan cooling 12v soğutma', desc: '12 V fırçasız fan (2 telli, eşdeğer modelle): ≈ 0,1–0,2 A, ≈ 2500 dev/dk. 5 V’ta yavaş döner.' });
  D.def('servo', {
    n: 'Servo motor SG90 / MG996R', cat: 'cikis', ref: 'M', w: 80, h: 60, tags: 'servo sg90 mg996r pwm açı', dyn: true,
    desc: 'Konum kontrollü servo: 50 Hz sinyalde 1 ms darbe = 0°, 2 ms = 180°. Kahverengi GND, kırmızı + (4,8–6 V), turuncu sinyal. Hareket ederken 0,2–0,7 A (MG996R: 1–2,5 A) çeker; kartın 5 V pininden besleme sorun çıkarabilir.',
    pins: [{ n: 'GND (kahverengi)', l: 'GND', x: 0, y: 20, d: 'l', g: true }, { n: '+V (kırmızı)', l: '+', x: 0, y: 30, d: 'l' }, { n: 'Sinyal (turuncu)', l: 'S', x: 0, y: 40, d: 'l' }],
    p: { t: 'sg90' }, ui: [{ k: 't', l: 'Model', t: 'sel', o: [['sg90', 'SG90 (mikro, 1,8 kg·cm)'], ['mg996', 'MG996R (metal dişli, 11 kg·cm)']] }],
    draw(P) {
      const a = (P.st.ang == null ? 90 : P.st.ang), r = (a - 90) * Math.PI / 180;
      return `<rect x="10" y="12" width="60" height="36" rx="2" fill="${P.p.t === 'sg90' ? '#2f5fbf' : '#1d1d1d'}"/><rect x="4" y="26" width="72" height="8" fill="${P.p.t === 'sg90' ? '#2a55aa' : '#2a2a2a'}"/><circle cx="55" cy="30" r="9" fill="#eee"/>` +
        `<g transform="rotate(${-a + 90} 55 30)"><path d="M55 30L55 4" stroke="#f4f4f4" stroke-width="7" stroke-linecap="round"/><circle cx="55" cy="30" r="3" fill="#999"/></g>` + T(28, 34, fx(a, 0) + '°', { a: 'middle', fs: 8, fill: '#fff', c: 'pl', w: 700 }) +
        `<path d="M0 20h10M0 30h10M0 40h10" stroke-width="3" stroke="#6b3d1e"/><path d="M0 30h10" stroke-width="3" stroke="#c43f2f"/><path d="M0 40h10" stroke-width="3" stroke="#ef7b18"/>`;
    },
    build(P, B) {
      const st = P.st; if (st.ang == null) st.ang = 90;
      const g = B.pin(0), v = B.pin(1), s = B.pin(2), mg = P.p.t !== 'sg90';
      B.add({ t: 'R', a: s, b: g, G: 1 / 50e3 });
      B.add({ t: 'BI', a: v, b: g, lag: true, s: [v, g], f: V => { const vv = V[0] - V[1]; if (vv < 3) return Math.max(0, vv) / 200; return (mg ? 0.01 : 0.006) + (st.mov ? (mg ? 0.9 : 0.25) : 0); } });
    },
    step(P, S) {
      const st = P.st, v = S.v(2) - S.v(0), vcc = S.v(1) - S.v(0), hi = v > 1.4;
      st.tw = (st.tw || 0) + S.dt;
      if (hi) st.th = (st.th || 0) + S.dt;
      if (hi && !st.hi) { // yükselen kenar → önceki darbeyi değerlendir
        if (st.lastW != null && st.lastW > 0.0004 && st.lastW < 0.003 && st.tw > 0.012) st.tgt = Math.max(0, Math.min(180, (st.lastW - 0.001) / 0.001 * 180));
        st.tw = 0;
      }
      if (!hi && st.hi) st.lastW = st.th, st.th = 0;
      st.hi = hi;
      const sp = vcc > 4 ? 600 : vcc > 3 ? 250 : 0;   // °/s
      if (st.tgt != null && sp) { const d = st.tgt - st.ang; st.mov = Math.abs(d) > 0.5; st.ang += Math.sign(d) * Math.min(Math.abs(d), sp * S.dt); } else st.mov = false;
    },
    info(P, S) { return [['Açı', fx(P.st.ang, 0) + '°'], ['Hedef (sinyalden)', P.st.tgt == null ? '— (sinyal yok)' : fx(P.st.tgt, 0) + '°'], ['Darbe genişliği', P.st.lastW ? si(P.st.lastW, 's') : '—'], ['Besleme', fx(S.vs(1) - S.vs(0), 2) + ' V · ' + si(S.is(1), 'A')]]; },
    warn(P, S) { const v = S.vs(1) - S.vs(0); return v < 4.2 && v > 0.5 ? ['Servo beslemesi düşük (' + fx(v, 2) + ' V): titreme veya yetersiz tork.'] : v > 7.5 ? ['Servo beslemesi 6 V üzerinde: SG90 zarar görebilir.'] : []; }
  });
  D.def('solenoid', {
    n: 'Solenoid / elektromıknatıs 12 V', cat: 'cikis', ref: 'L', w: 80, h: 40, tags: 'solenoid kilit elektromıknatıs valf', dyn: true,
    desc: 'Bobin + çekirdek: akım akınca piston çekilir. Endüktif yük: anahtarlama elemanına ters paralel diyot şarttır.',
    pins: [{ n: '+', x: 0, y: 10, d: 'l' }, { n: '−', x: 0, y: 30, d: 'l' }],
    draw(P) { const on = Math.abs(P.st.il || 0) > 0.2; return `<rect x="8" y="4" width="50" height="32" rx="2" fill="#555"/><rect x="${on ? 50 : 58}" y="14" width="24" height="12" fill="#ccc"/>` + T(33, 23, '12V', { a: 'middle', fs: 8, fill: '#fff', c: 'pl' }) + lead(0, 10, 8, 10) + lead(0, 30, 8, 30); },
    build(P, B) { P._e = { l: B.add({ t: 'L', a: B.pin(0), b: B.pin(1), l: 0.05, r: 24, i: P.st.il || 0 }) }; },
    step(P) { P.st.il = P._e.l.i; },
    info(P) { return [['Akım', si(P.st.il || 0, 'A')], ['Durum', Math.abs(P.st.il || 0) > 0.2 ? 'ÇEKİLDİ' : 'Serbest']]; }
  });

  /* ======================================================================
     ÖLÇÜ ALETLERİ
     ====================================================================== */
  D.def('voltmetre', {
    n: 'Voltmetre (multimetre V)', cat: 'olcu', ref: 'VM', w: 70, h: 90, tags: 'voltmeter multimeter gerilim ölç avometre', dyn: true,
    desc: 'İki nokta arasındaki gerilimi ölçer (10 MΩ giriş direnci). Paralel bağlanır.',
    pins: [{ n: '+ (V/Ω)', l: '+', x: 20, y: 90, d: 'b' }, { n: 'COM', x: 50, y: 90, d: 'b' }],
    draw(P, L) { const v = L ? L.v(0) - L.v(1) : 0; return `<rect x="0" y="0" width="70" height="80" rx="6" fill="#f2c94c"/><rect x="7" y="7" width="56" height="26" fill="#bfcab0"/>` + T(60, 26, fx(v, Math.abs(v) < 10 ? 3 : 2), { a: 'end', fs: 13, fill: '#222', c: 'seg' }) + T(35, 46, 'V DC', { a: 'middle', fs: 8, fill: '#333', c: 'pttl' }) + `<circle cx="20" cy="70" r="5" fill="#c43f2f"/><circle cx="50" cy="70" r="5" fill="#222"/>` + lead(20, 75, 20, 90) + lead(50, 75, 50, 90); },
    build(P, B) { B.add({ t: 'R', a: B.pin(0), b: B.pin(1), G: 1e-7 }); },
    info(P, S) { return [['Ölçülen', fx(S.vs(0) - S.vs(1), 4) + ' V'], ['Anlık', fx(S.v(0) - S.v(1), 4) + ' V']]; }
  });
  D.def('ampermetre', {
    n: 'Ampermetre (multimetre A)', cat: 'olcu', ref: 'AM', w: 70, h: 90, tags: 'ammeter akım ölç multimeter', dyn: true,
    desc: 'Akımı ölçer: devreye SERİ bağlanır (iç direnç 10 mΩ). Paralel bağlanırsa kısa devre yapar!',
    pins: [{ n: 'A (giriş)', l: 'A', x: 20, y: 90, d: 'b' }, { n: 'COM (çıkış)', l: 'COM', x: 50, y: 90, d: 'b' }],
    draw(P, L) { const i = L ? L.i(0) : 0; return `<rect x="0" y="0" width="70" height="80" rx="6" fill="#ef7b18"/><rect x="7" y="7" width="56" height="26" fill="#bfcab0"/>` + T(60, 26, Math.abs(i) < 1 ? fx(i * 1000, 1) : fx(i, 3), { a: 'end', fs: 13, fill: '#222', c: 'seg' }) + T(35, 46, Math.abs(i) < 1 ? 'mA' : 'A', { a: 'middle', fs: 8, fill: '#222', c: 'pttl' }) + `<circle cx="20" cy="70" r="5" fill="#c43f2f"/><circle cx="50" cy="70" r="5" fill="#222"/>` + lead(20, 75, 20, 90) + lead(50, 75, 50, 90); },
    build(P, B) { B.add({ t: 'R', a: B.pin(0), b: B.pin(1), G: 100 }); },
    info(P, S) { return [['Ölçülen akım', si(S.is(0), 'A', 3)]]; },
    warn(P, S) { return Math.abs(S.is(0)) > 10 ? ['Ampermetreden 10 A’den fazla akım geçiyor: paralel bağlanmış olabilir (kısa devre).'] : []; }
  });
  D.def('osiloskop', {
    n: 'Osiloskop (2 kanal)', cat: 'olcu', ref: 'OS', w: 160, h: 120, tags: 'oscilloscope scope dalga şekli', dyn: true, scope: true,
    desc: 'İki kanallı osiloskop: CH1 (sarı) ve CH2 (camgöbeği) gerilimini GND’ye göre zamanla çizer. Zaman / bölme ve volt / bölme ayarlanabilir.',
    pins: [{ n: 'CH1', x: 30, y: 120, d: 'b' }, { n: 'CH2', x: 80, y: 120, d: 'b' }, { n: 'GND', x: 130, y: 120, d: 'b' }],
    p: { tdiv: 0.005, vdiv: 2 },
    ui: [{ k: 'tdiv', l: 'Zaman / bölme', t: 'sel', o: [1e-4, 2e-4, 5e-4, 1e-3, 2e-3, 5e-3, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1].map(v => [v, si(v, 's')]) }, { k: 'vdiv', l: 'Volt / bölme', t: 'sel', o: [0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100].map(v => [v, si(v, 'V')]) }],
    draw(P) {
      const st = P.st, buf = st.buf || [], W = 140, Hh = 80;
      let s = `<rect x="0" y="0" width="160" height="110" rx="4" fill="#2c3237"/><rect x="10" y="8" width="${W}" height="${Hh}" fill="#06110c"/>`;
      for (let i = 1; i < 10; i++) s += `<line x1="${10 + i * W / 10}" y1="8" x2="${10 + i * W / 10}" y2="${8 + Hh}" stroke="#1b3a2a" stroke-width=".5"/>`;
      for (let i = 1; i < 8; i++) s += `<line x1="10" y1="${8 + i * Hh / 8}" x2="${10 + W}" y2="${8 + i * Hh / 8}" stroke="#1b3a2a" stroke-width="${i === 4 ? 1 : .5}"/>`;
      [0, 1].forEach(ch => {
        if (!buf.length) return;
        const d = buf.map((p, i) => (i ? 'L' : 'M') + (10 + p[0] * W).toFixed(1) + ' ' + Math.max(8, Math.min(8 + Hh, 8 + Hh / 2 - p[1 + ch] / P.p.vdiv * Hh / 8)).toFixed(1)).join('');
        s += `<path d="${d}" fill="none" stroke="${ch ? '#3ad8e8' : '#ffd21a'}" stroke-width="1.2"/>`;
      });
      s += T(12, 100, si(P.p.tdiv, 's') + '/d', { fs: 7, fill: '#ccc', c: 'pl' }) + T(60, 100, si(P.p.vdiv, 'V') + '/d', { fs: 7, fill: '#ccc', c: 'pl' }) + T(150, 100, (st.ch1 != null ? fx(st.ch1, 2) : '—') + ' V', { a: 'end', fs: 7, fill: '#ffd21a', c: 'pl' });
      return s + lead(30, 110, 30, 120) + lead(80, 110, 80, 120) + lead(130, 110, 130, 120);
    },
    build(P, B) { B.add({ t: 'R', a: B.pin(0), b: B.pin(2), G: 1e-6 }); B.add({ t: 'R', a: B.pin(1), b: B.pin(2), G: 1e-6 }); },
    step(P, S) {
      const st = P.st, span = P.p.tdiv * 10, v1 = S.v(0) - S.v(2), v2 = S.v(1) - S.v(2);
      st.ch1 = v1;
      if (!st.cur || S.t - st.t0 > span) {
        // tetikleme: CH1 yükselen kenar (ya da zaman aşımı)
        const lv = st.lv == null ? v1 : st.lv, trig = lv < st.tl && v1 >= st.tl;
        if (!st.cur || trig || S.t - st.t0 > span * 2) { if (st.cur && st.cur.length > 1) st.buf = st.cur; st.cur = []; st.t0 = S.t; }
      }
      st.lv = v1;
      const ph = (S.t - st.t0) / span;
      if (ph <= 1 && (!st.cur.length || ph - st.cur[st.cur.length - 1][0] > 0.004)) st.cur.push([ph, v1, v2]);
      if (S.t - (st.tlT || 0) > 0.2) { st.tlT = S.t; st.tl = (st.mx == null ? 0 : (st.mx + st.mn) / 2); st.mx = -1e9; st.mn = 1e9; }
      st.mx = Math.max(st.mx == null ? v1 : st.mx, v1); st.mn = Math.min(st.mn == null ? v1 : st.mn, v1);
    },
    info(P, S) { return [['CH1', fx(S.v(0) - S.v(2), 3) + ' V'], ['CH2', fx(S.v(1) - S.v(2), 3) + ' V']]; }
  });

  /* ---------------- Prototip Kartları: Breadboard & Delikli Pertinaks ---------------- */
  function makeBreadboardPins() {
    const pins = [];
    const startX = 29.5, pitchX = 9.0;
    const colX = c => Math.round((startX + (c - 1) * pitchX) * 10) / 10;
    const powerCols = [
      1, 2, 3, 4, 5,
      7, 8, 9, 10, 11,
      13, 14, 15, 16, 17,
      19, 20, 21, 22, 23,
      25, 26, 27, 28, 29
    ];

    // 1. Üst Pozitif Hat (+) (25 pin)
    powerCols.forEach((c, idx) => {
      pins.push({ n: 'TP+' + (idx + 1), l: '+', x: colX(c), y: 14, d: 't', g: 'tp_pos' });
    });

    // 2. Üst Negatif Hat (−) (25 pin)
    powerCols.forEach((c, idx) => {
      pins.push({ n: 'TP-' + (idx + 1), l: '−', x: colX(c), y: 24, d: 't', g: 'tp_neg' });
    });

    // 3. Üst Klemens Şeritleri a-e (30 sütun x 5 satır = 150 pin)
    const rowsTop = ['a', 'b', 'c', 'd', 'e'];
    const yTop = [42, 51, 60, 69, 78];
    for (let c = 1; c <= 30; c++) {
      rowsTop.forEach((r, ri) => {
        pins.push({ n: c + r, l: c + r, x: colX(c), y: yTop[ri], d: 't', g: 'col_' + c + '_top' });
      });
    }

    // 4. Alt Klemens Şeritleri f-j (30 sütun x 5 satır = 150 pin)
    const rowsBot = ['f', 'g', 'h', 'i', 'j'];
    const yBot = [102, 111, 120, 129, 138];
    for (let c = 1; c <= 30; c++) {
      rowsBot.forEach((r, ri) => {
        pins.push({ n: c + r, l: c + r, x: colX(c), y: yBot[ri], d: 'b', g: 'col_' + c + '_bot' });
      });
    }

    // 5. Alt Pozitif Hat (+) (25 pin)
    powerCols.forEach((c, idx) => {
      pins.push({ n: 'BP+' + (idx + 1), l: '+', x: colX(c), y: 156, d: 'b', g: 'bp_pos' });
    });

    // 6. Alt Negatif Hat (−) (25 pin)
    powerCols.forEach((c, idx) => {
      pins.push({ n: 'BP-' + (idx + 1), l: '−', x: colX(c), y: 166, d: 'b', g: 'bp_neg' });
    });

    return pins;
  }

  function makePertinaksPins() {
    const pins = [];
    const cols = 9; // 1..9
    const rows = 6; // A..F
    for (let r = 0; r < rows; r++) {
      const rowLetter = String.fromCharCode(65 + r);
      const y = 20 + r * 20;
      for (let c = 1; c <= cols; c++) {
        const x = 20 + (c - 1) * 20;
        pins.push({ n: rowLetter + c, l: rowLetter + c, x, y, d: 't', g: 'row_' + rowLetter, r, c });
      }
    }
    return pins;
  }

  D.def('breadboard', {
    n: 'Breadboard (400 bağlantı noktası)', cat: 'pasif', ref: 'BB', w: 320, h: 180,
    tags: 'breadboard prototip deney tahtasi devre tahtasi 400 830 pin tie-point solderless',
    desc: 'Lehimsiz prototip devre tahtası (Half-size 400 tie-point breadboard). Üst ve alt çift besleme hatları (+ / −), 30 sütun (1–30) ve a–e ile f–j klemens şeritleri. Orta oluk standart DIP entegre soketi içindir.',
    pins: makeBreadboardPins(),
    draw(P) {
      let s = '';
      // 1. ABS Gövde ve çerçeve
      s += '<rect x="0" y="0" width="320" height="180" rx="6" fill="#fcfbf7" stroke="#d5d0c4" stroke-width="1.5"/>';
      s += '<rect x="3" y="3" width="314" height="174" rx="4" fill="none" stroke="#e8e4da" stroke-width="1"/>';

      // Birbirine geçme tırnakları (sağ ve alt tırnaklar; sol ve üst çentikler)
      s += '<rect x="319" y="45" width="4" height="24" rx="1.5" fill="#fcfbf7" stroke="#d5d0c4" stroke-width="1"/>';
      s += '<rect x="319" y="115" width="4" height="24" rx="1.5" fill="#fcfbf7" stroke="#d5d0c4" stroke-width="1"/>';
      s += '<rect x="85" y="179" width="24" height="4" rx="1.5" fill="#fcfbf7" stroke="#d5d0c4" stroke-width="1"/>';
      s += '<rect x="210" y="179" width="24" height="4" rx="1.5" fill="#fcfbf7" stroke="#d5d0c4" stroke-width="1"/>';
      s += '<rect x="0" y="45" width="3" height="24" rx="1" fill="#e2ded4"/>';
      s += '<rect x="0" y="115" width="3" height="24" rx="1" fill="#e2ded4"/>';
      s += '<rect x="85" y="0" width="24" height="3" rx="1" fill="#e2ded4"/>';
      s += '<rect x="210" y="0" width="24" height="3" rx="1" fill="#e2ded4"/>';

      // 2. DIP IC için orta ayırıcı oluk
      s += '<rect x="8" y="86" width="304" height="8" rx="2" fill="#e6e1d6" stroke="#d0cac0" stroke-width="0.8"/>';
      s += '<line x1="12" y1="90" x2="308" y2="90" stroke="#c8c2b6" stroke-width="1"/>';

      // 3. Besleme hatları (İpekbaskı kırmızı (+) ve mavi (−) çizgiler)
      s += '<line x1="25" y1="11" x2="295" y2="11" stroke="#dc2626" stroke-width="1.8" stroke-linecap="round"/>';
      s += '<line x1="25" y1="27" x2="295" y2="27" stroke="#2563eb" stroke-width="1.8" stroke-linecap="round"/>';
      s += T(15, 13.5, '+', { fs: 11, fill: '#dc2626', w: 'bold', a: 'middle', c: 'pl' });
      s += T(305, 13.5, '+', { fs: 11, fill: '#dc2626', w: 'bold', a: 'middle', c: 'pl' });
      s += T(15, 29.5, '−', { fs: 13, fill: '#2563eb', w: 'bold', a: 'middle', c: 'pl' });
      s += T(305, 29.5, '−', { fs: 13, fill: '#2563eb', w: 'bold', a: 'middle', c: 'pl' });

      s += '<line x1="25" y1="153" x2="295" y2="153" stroke="#dc2626" stroke-width="1.8" stroke-linecap="round"/>';
      s += '<line x1="25" y1="169" x2="295" y2="169" stroke="#2563eb" stroke-width="1.8" stroke-linecap="round"/>';
      s += T(15, 155.5, '+', { fs: 11, fill: '#dc2626', w: 'bold', a: 'middle', c: 'pl' });
      s += T(305, 155.5, '+', { fs: 11, fill: '#dc2626', w: 'bold', a: 'middle', c: 'pl' });
      s += T(15, 171.5, '−', { fs: 13, fill: '#2563eb', w: 'bold', a: 'middle', c: 'pl' });
      s += T(305, 171.5, '−', { fs: 13, fill: '#2563eb', w: 'bold', a: 'middle', c: 'pl' });

      // 4. Sütun numaraları (1, 5, 10, 15, 20, 25, 30)
      const labeledCols = [1, 5, 10, 15, 20, 25, 30];
      const startX = 29.5, pitchX = 9.0;
      const colX = c => startX + (c - 1) * pitchX;
      labeledCols.forEach(c => {
        const cx = colX(c);
        s += T(cx, 36, String(c), { fs: 7, fill: '#88847b', a: 'middle', c: 'pl' });
        s += T(cx, 147, String(c), { fs: 7, fill: '#88847b', a: 'middle', c: 'pl' });
      });

      // 5. Satır harfleri (a–e ve f–j)
      const lettersTop = [['a', 44], ['b', 53], ['c', 62], ['d', 71], ['e', 80]];
      const lettersBot = [['f', 104], ['g', 113], ['h', 122], ['i', 131], ['j', 140]];
      lettersTop.forEach(([ch, cy]) => {
        s += T(18, cy, ch, { fs: 7, fill: '#88847b', a: 'middle', c: 'pl' });
        s += T(302, cy, ch, { fs: 7, fill: '#88847b', a: 'middle', c: 'pl' });
      });
      lettersBot.forEach(([ch, cy]) => {
        s += T(18, cy, ch, { fs: 7, fill: '#88847b', a: 'middle', c: 'pl' });
        s += T(302, cy, ch, { fs: 7, fill: '#88847b', a: 'middle', c: 'pl' });
      });

      // 6. Orta marka/açıklama
      s += T(160, 92, 'B R E A D B O A R D', { fs: 5.2, fill: '#9b9487', a: 'middle', w: 'bold', c: 'pl' });

      // 7. Soket delikleri ve iç metal yay kontakları
      LIB.breadboard.pins.forEach(p => {
        s += `<rect x="${p.x - 2.2}" y="${p.y - 2.2}" width="4.4" height="4.4" rx="0.6" fill="#1e1e1e" stroke="#c0b9ad" stroke-width="0.5"/>`;
        s += `<rect x="${p.x - 0.9}" y="${p.y - 1.2}" width="1.8" height="2.4" fill="#555"/>`;
      });

      return s;
    },
    build(P, B) {
      if (!LIB.breadboard._groups) {
        const gMap = {};
        LIB.breadboard.pins.forEach((p, i) => {
          if (!gMap[p.g]) gMap[p.g] = [];
          gMap[p.g].push(i);
        });
        LIB.breadboard._groups = Object.values(gMap);
      }
      LIB.breadboard._groups.forEach(indices => {
        const conn = indices.filter(i => B.conn(i));
        for (let k = 1; k < conn.length; k++) {
          B.add({ t: 'R', a: B.pin(conn[0]), b: B.pin(conn[k]), G: 1000 });
        }
      });
    },
    info(P) {
      const act = LIB.breadboard.pins.filter((_, i) => P._net && P._net[i] && P._net[i].conn).length;
      return [['Toplam Nokta', '400 (30 sütun)'], ['Aktif Bağlantı', act + ' delik kullanımda']];
    }
  });

  D.def('pertinaks', {
    n: 'Delikli Pertinaks / Protoboard (54 delik)', cat: 'pasif', ref: 'PB', w: 200, h: 140,
    tags: 'pertinaks protoboard perfboard stripboard delikli plaket baskı devre bakır fr4',
    desc: 'Prototip lehim plaketi (delikli pertinaks veya FR4 fiberglas). 20 mm ızgara, dairesel bakır lehim adaları ve 4 pirinç montaj deliği. Seçeneklerden fiberglas FR4 veya pertinaks, delikli ada veya şerit iletkenli mod seçilebilir.',
    p: { mat: 'pertinaks', tip: 'delikli' },
    ui: [
      { k: 'mat', l: 'Gövde Malzemesi', t: 'sel', o: [['pertinaks', 'Pertinaks (Kahverengi)'], ['fr4', 'FR4 Fiberglas (Yeşil)']] },
      { k: 'tip', l: 'İletken Deseni', t: 'sel', o: [['delikli', 'Bağımsız Adalar (Delikli)'], ['serit', 'Şerit İletkenli (Stripboard)']] }
    ],
    pins: makePertinaksPins(),
    draw(P) {
      const isFR4 = (P.p && P.p.mat === 'fr4');
      const bg = isFR4 ? '#184725' : '#733e1c';
      const border = isFR4 ? '#0e2b17' : '#522910';
      const silkCol = isFR4 ? '#e6f4ea' : '#f0cca5';
      let s = '';

      // 1. Gövde
      s += `<rect x="0" y="0" width="200" height="140" rx="5" fill="${bg}" stroke="${border}" stroke-width="2"/>`;
      s += `<rect x="2" y="2" width="196" height="136" rx="4" fill="none" stroke="${silkCol}" stroke-width="0.5" stroke-dasharray="4 2" opacity="0.3"/>`;

      // 2. 4 Köşe pirinç montaj deliği
      const mHoles = [[10, 10], [190, 10], [10, 130], [190, 130]];
      mHoles.forEach(([hx, hy]) => {
        s += `<circle cx="${hx}" cy="${hy}" r="5.2" fill="#c59b27" stroke="#8d6e15" stroke-width="0.8"/>`;
        s += `<circle cx="${hx}" cy="${hy}" r="3.2" fill="#d9b645"/>`;
        s += `<circle cx="${hx}" cy="${hy}" r="2.2" fill="#140d08"/>`;
      });

      // 3. Şerit iletkenli mod (Stripboard) izleri
      if (P.p && P.p.tip === 'serit') {
        for (let r = 0; r < 6; r++) {
          const y = 20 + r * 20;
          s += `<rect x="16" y="${y - 4.5}" width="168" height="9" rx="2" fill="#b85f26" stroke="#8f4618" stroke-width="0.6" opacity="0.75"/>`;
        }
      }

      // 4. Koordinat ipekbaskısı
      for (let c = 1; c <= 9; c++) {
        const x = 20 + (c - 1) * 20;
        s += T(x, 11, String(c), { fs: 6.5, fill: silkCol, a: 'middle', c: 'pl' });
        s += T(x, 137, String(c), { fs: 6.5, fill: silkCol, a: 'middle', c: 'pl' });
      }
      for (let r = 0; r < 6; r++) {
        const rowLetter = String.fromCharCode(65 + r);
        const y = 20 + r * 20;
        s += T(8, y + 2.5, rowLetter, { fs: 6.5, fill: silkCol, a: 'middle', c: 'pl' });
        s += T(192, y + 2.5, rowLetter, { fs: 6.5, fill: silkCol, a: 'middle', c: 'pl' });
      }

      // 5. Başlık
      const title = isFR4 ? 'FR4 PROTOBOARD · 2.54mm' : 'DELİKLİ PERTİNAKS · 2.54mm';
      s += T(100, 72, title, { fs: 6, fill: silkCol, a: 'middle', w: 'bold', c: 'pl', opacity: '0.45' });

      // 6. Bakır lehim adaları ve delikler
      LIB.pertinaks.pins.forEach(p => {
        s += `<circle cx="${p.x}" cy="${p.y}" r="4.2" fill="#c86b2b" stroke="#964816" stroke-width="0.6"/>`;
        s += `<circle cx="${p.x}" cy="${p.y}" r="2.8" fill="#d1a750"/>`;
        s += `<circle cx="${p.x}" cy="${p.y}" r="1.4" fill="#140d08"/>`;
      });

      return s;
    },
    build(P, B) {
      if (P.p && P.p.tip === 'serit') {
        if (!LIB.pertinaks._groups) {
          const gMap = {};
          LIB.pertinaks.pins.forEach((p, i) => {
            if (!gMap[p.g]) gMap[p.g] = [];
            gMap[p.g].push(i);
          });
          LIB.pertinaks._groups = Object.values(gMap);
        }
        LIB.pertinaks._groups.forEach(indices => {
          const conn = indices.filter(i => B.conn(i));
          for (let k = 1; k < conn.length; k++) {
            B.add({ t: 'R', a: B.pin(conn[0]), b: B.pin(conn[k]), G: 1000 });
          }
        });
      }
    },
    info(P) {
      const act = LIB.pertinaks.pins.filter((_, i) => P._net && P._net[i] && P._net[i].conn).length;
      return [
        ['Malzeme', (P.p && P.p.mat === 'fr4') ? 'FR4 Fiberglas (Yeşil)' : 'Pertinaks (Kahverengi)'],
        ['Desen', (P.p && P.p.tip === 'serit') ? 'Şerit İletkenli (Stripboard)' : 'Bağımsız Adalar (Delikli)'],
        ['Bağlantı', act + ' / 54 ada kullanımda']
      ];
    }
  });

  // yardımcı: elemanın akımı (verilen çözüm vektörüyle)
  D.cur = (e, x) => {
    if (!e || !x) return 0;
    if (e.t === 'D') { const vd = x[e.a] - x[e.b], nvt = e.nv * D.VT; return e.is * (Math.exp(Math.min(vd / nvt, 80)) - 1); }
    if (e.k != null) return x[e.k];
    if (e.t === 'R') return (x[e.a] - x[e.b]) * (e.G != null ? e.G : 1 / e.r());
    return 0;
  };
})();
