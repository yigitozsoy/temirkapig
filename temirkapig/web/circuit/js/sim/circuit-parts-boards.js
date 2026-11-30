/* Devre simülatörü · parça kütüphanesi (3/3): mikrodenetleyici kartları
   Arduino (Uno R3 / R4, Nano, Nano Every, Mega, Leonardo, Micro, Pro Mini), ESP32 (DevKit V1, DevKitC, S3, C3, CAM),
   ESP8266 (NodeMCU, D1 mini, ESP-01), STM32 (Blue Pill, Black Pill, Nucleo-F401RE), Raspberry Pi Pico / Pico W, Digispark.
   Kart modeli: USB → Schottky → besleme hattı, VIN regülatörü, 3,3 V regülatörü, kart tüketimi; bağlı her GPIO için
   çıkış sürücüsü (iç direnç), dahili pull-up / pull-down, koruma diyotları. Program yerine her pin için hazır davranış seçilir. */
(function () {
  'use strict';
  const D = window.Devre, LIB = D.LIB, { T, chip, ledDot } = D.H, si = D.si, fx = D.fx, smin = D.smin, sp = D.softplus;

  /* ---------------- pin modları (programsız davranışlar) ---------------- */
  const MODES = {
    in: 'Giriş (yüksek empedans)', pu: 'Giriş + dahili pull-up', pd: 'Giriş + dahili pull-down', adc: 'Analog giriş (ADC)',
    hi: 'Çıkış HIGH', lo: 'Çıkış LOW', blink: 'Yanıp sönme (Blink)', pwm: 'PWM (analogWrite)', tone: 'Ton / kare dalga (tone)',
    servo: 'Servo sinyali (50 Hz)', follow: 'Başka pini izle (buton → LED)', thr: 'Eşik: analog > eşik → HIGH', dac: 'DAC analog çıkış'
  };
  const OUTM = { hi: 1, lo: 1, blink: 1, pwm: 1, tone: 1, servo: 1, follow: 1, thr: 1, dac: 1 };
  // her mod için ayar alanları (editör bu listeyle düzenleyici çizer)
  const MPAR = {
    blink: [{ k: 'f', l: 'Frekans', t: 'num', u: 'Hz', min: 0.05, max: 50, step: 0.1, d: 1 }],
    pwm: [{ k: 'd', l: 'Doluluk', t: 'rng', u: '%', min: 0, max: 100, step: 1, d: 50 }, { k: 'f', l: 'PWM frekansı', t: 'num', u: 'Hz', min: 1, max: 5000, step: 1, d: 490 }],
    tone: [{ k: 'f', l: 'Frekans', t: 'num', u: 'Hz', min: 20, max: 5000, step: 1, d: 1000 }],
    servo: [{ k: 'a', l: 'Açı', t: 'rng', u: '°', min: 0, max: 180, step: 1, d: 90 }],
    follow: [{ k: 'src', l: 'Kaynak pin', t: 'pin', d: '' }, { k: 'inv', l: 'Tersle (LOW → HIGH)', t: 'tog', d: false }],
    thr: [{ k: 'src', l: 'Analog pin', t: 'pin', adc: true, d: '' }, { k: 'th', l: 'Eşik (ham)', t: 'num', min: 0, max: 65535, step: 1, d: 512 }, { k: 'inv', l: 'Tersle', t: 'tog', d: false }],
    dac: [{ k: 'v', l: 'Çıkış gerilimi', t: 'rng', u: 'V', min: 0, max: 3.3, step: 0.01, d: 1.65 }]
  };
  D.MCU_MODES = MODES; D.MCU_MPAR = MPAR;

  const SPECIAL = /^(GND|5V|3V3|VIN|VCC|RAW|VBUS|VSYS|IOREF|AREF|RESET|RST|EN|RUN|R|NC|RSV|3V3_EN|ADC_VREF|VB|E5V|CMD|CLK|SD[0-3])$/;
  const RESETS = /^(RESET|RST|EN|RUN|R)$/;
  const has = (a, n) => a === 'all' || (Array.isArray(a) && a.indexOf(n) >= 0);
  const range = (p, a, b) => { const r = []; for (let i = a; i <= b; i++) r.push(p + i); return r; };

  // pin dizisi: 'ad' ya da 'ad|etiket'; null = boşluk
  function layout(o) {
    const pins = [];
    const put = (arr, d, start) => (arr || []).forEach((s, i) => {
      if (s == null) return;
      const [n, l] = s.split('|'), c = start + i * 10;
      const p = d === 'l' ? { x: 0, y: c } : d === 'r' ? { x: o.w, y: c } : d === 't' ? { x: c, y: 0 } : { x: c, y: o.h };
      pins.push(Object.assign({ n, l: l || n, d, g: n === 'GND' }, p));
    });
    put(o.L, 'l', o.ls || 20); put(o.R, 'r', o.rs || o.ls || 20); put(o.T, 't', o.ts || 20); put(o.B, 'b', o.bs || o.ts || 20);
    return pins;
  }

  /* ---------------- genel kart tanımı ---------------- */
  function mcuDef(id, o) {
    const pins = layout(o), F = o.f;           // F: aile özellikleri
    const canon = n => (o.alias && o.alias[n]) || n;
    const cap = n => {
      n = canon(n);
      if (SPECIAL.test(n) || (o.nonio && o.nonio.indexOf(n) >= 0)) return null;
      return { adc: has(o.adc, n), pwm: has(o.pwm || 'all', n), dac: has(o.dac, n), inOnly: has(o.inOnly, n), ft: has(o.ft, n), flash: has(o.flash, n), note: o.notes && o.notes[n] };
    };
    const ios = []; pins.forEach(p => { const c = canon(p.n); if (cap(c) && ios.indexOf(c) < 0) ios.push(c); });
    const modes = n => {
      const c = cap(n); if (!c) return [];
      if (c.flash) return ['in'];
      const m = ['in'];
      if (!c.inOnly && !(o.nopu || []).includes(n)) m.push('pu');
      if (F.pd && !c.inOnly && !(o.nopd || []).includes(n)) m.push('pd');
      if (c.adc) m.push('adc');
      if (!c.inOnly) { m.push('hi', 'lo', 'blink'); if (c.pwm) m.push('pwm'); m.push('tone', 'servo', 'follow', 'thr'); if (c.dac) m.push('dac'); }
      return m;
    };
    const VLn = o.vnom, pw = o.pw;
    const cfgOf = (P, n) => P.p.cfg[n] || { m: 'in' };
    const par = (c, k) => { const ps = MPAR[c.m] || []; const d = ps.find(x => x.k === k); return c[k] != null && c[k] !== '' ? c[k] : d ? (k === 'f' && c.m === 'pwm' ? F.pwmf : d.d) : 0; };
    const getCodePin = (P, n) => {
      if (!P._codeState || !P._codeState.active || !P._codeState.pins) return null;
      return P._codeState.pins[n] || P._codeState.pins[canon(n)];
    };
    // pinin anlık mantık / analog seviyesi (0…1, VL’ye oranla)
    function lvl(P, n, t) {
      const cp = getCodePin(P, n);
      if (cp && cp.mode === 'OUTPUT') {
        if (cp.servo != null) {
          const pulse = 0.001 + (Math.max(0, Math.min(180, cp.servo)) / 180) * 0.001;
          return (t % 0.02) < pulse ? 1 : 0;
        }
        if (cp.pwm != null) {
          const d = cp.pwm / 255;
          const f = cp.freq || F.pwmf || 490;
          return d >= 1 ? 1 : d <= 0 ? 0 : (t * f) % 1 < d ? 1 : 0;
        }
        return cp.val ? 1 : 0;
      }
      const st = P.st, c = cfgOf(P, n);
      switch (c.m) {
        case 'hi': return 1;
        case 'blink': return (t * par(c, 'f')) % 1 < 0.5 ? 1 : 0;
        case 'pwm': { const d = par(c, 'd') / 100; return d >= 1 ? 1 : d <= 0 ? 0 : (t * par(c, 'f')) % 1 < d ? 1 : 0; }
        case 'tone': return (t * par(c, 'f')) % 1 < 0.5 ? 1 : 0;
        case 'servo': return (t % 0.02) < 0.001 + par(c, 'a') / 180 * 0.001 ? 1 : 0;
        case 'follow': { const s = par(c, 'src'); let v = st.din[s]; if (v == null) v = cfgOf(P, s).m === 'pu' ? 1 : 0; return (v ? 1 : 0) ^ (par(c, 'inv') ? 1 : 0); }
        case 'thr': { const s = par(c, 'src'); return ((st.adc[s] || 0) > par(c, 'th') ? 1 : 0) ^ (par(c, 'inv') ? 1 : 0); }
        case 'dac': return Math.max(0, Math.min(1, par(c, 'v') / VLn));
        default: return 0;
      }
    }
    const isOut = (P, n) => {
      const cp = getCodePin(P, n);
      if (cp) return cp.mode === 'OUTPUT' && !cap(n).inOnly && !cap(n).flash;
      return !!OUTM[cfgOf(P, n).m] && !cap(n).inOnly && !cap(n).flash;
    };

    const ui = [];
    if (pw.usb) ui.push({ k: 'usb', l: 'USB kablosu takılı (5 V besleme)', t: 'tog' });
    if (o.Iw) ui.push({ k: 'wifi', l: 'Wi-Fi / radyo açık (akım tüketimi artar)', t: 'tog', live: true });
    if (o.ui) ui.push.apply(ui, o.ui);

    return D.def(id, Object.assign({
      n: o.n, desc: o.desc, tags: o.tags, cat: 'kart', ref: 'U', dyn: true, w: o.w, h: o.h, pins,
      p: Object.assign({ usb: !!pw.usb, wifi: false, cfg: {} }, o.p || {}), ui,
      mcu: { ios, cap, modes, canon, isOut, vnom: VLn, bits: F.bits, pwmf: F.pwmf, cfgOf, lvl,
        state(P, n, S) { return pinState(P, n, S); } },
      label: () => o.lab || '',
      auto(P, n, peers) {   // yeni bağlanan pin için akıllı varsayılan mod
        const c = cap(n); if (!c || c.flash) return null;
        for (const q of peers) {
          const d = LIB[q.P.type], pn = d.pins[q.i].n;
          if (q.P.type === 'servo' && /Sinyal/.test(pn) && !c.inOnly) return { m: 'servo', a: 90 };
          if (q.P.type === 'buzzer-pasif' && !c.inOnly) return { m: 'tone', f: 1000 };
          if (/^(pot|trimpot)$/.test(q.P.type) && /^S/.test(pn)) return c.adc ? { m: 'adc' } : { m: 'in' };
          if (d.cat === 'anahtar' && /buton|limit|anahtar|reed/.test(q.P.type)) return c.inOnly ? { m: 'in' } : { m: 'pu' };
          if (d.cat === 'sensor' || d.cat === 'amp') return c.adc && /^(AO|AOUT|A0|OUT|VRx|VRy|X|Y|Z|S|Vout|SIG)/i.test(pn) && !/DO|Echo|DATA|DQ|SDA|SCL|DT|SCK/i.test(pn) ? { m: 'adc' } : { m: 'in' };
          if (!c.inOnly && (d.cat === 'led' || d.cat === 'cikis' || d.cat === 'yari' || d.cat === 'pasif' || /role|mos|irf|l298|seviye/.test(q.P.type))) return { m: 'blink', f: 1 };
        }
        return { m: 'in' };
      },

      build(P, B) {
        const st = P.st; st.din = st.din || {}; st.adc = st.adc || {}; st.pdmg = st.pdmg || {}; st.rdmg = st.rdmg || {};
        const idx = {}; pins.forEach((p, i) => { const c = canon(p.n); (idx[c] = idx[c] || []).push(i); });
        P._ix = {};
        const gnode = name => {   // aynı adlı pinleri birleştir (bağlı olanlar)
          const list = (idx[name] || []).filter(i => B.conn(i));
          if (!list.length) return null;
          const m = B.pin(list[0]); P._ix[name] = list[0];
          for (let k = 1; k < list.length; k++) B.add({ t: 'R', a: m, b: B.pin(list[k]), G: 1e3 });
          return m;
        };
        const gnd = gnode('GND') || (idx.GND ? B.pin(idx.GND[0]) : B.node());
        // besleme hatları
        const rails = {};
        const rail = name => { if (rails[name] == null) rails[name] = gnode(name) || B.node(); return rails[name]; };
        const conn = name => (idx[name] || []).some(i => B.conn(i));
        const fed = {}, need = {};
        if (pw.usb && P.p.usb) fed[pw.usb] = 1;
        Object.keys(idx).forEach(n => { if (conn(n)) fed[n] = need[n] = 1; });
        need[o.VL] = 1;
        for (let k = 0; k < 4; k++) {
          (pw.dio || []).forEach(d => { if (fed[d[0]]) fed[d[1]] = 1; if (need[d[1]]) need[d[0]] = 1; });
          (pw.regs || []).forEach(r => { if (fed[r.i]) fed[r.o] = 1; if (need[r.o]) need[r.i] = 1; });
        }
        const schottky = (a, k) => D.diode(B, a, k, { is: D.isFor(0.3, 0.5, 1.05), n: 1.05, rs: 0.05 });
        if (pw.usb && P.p.usb) {
          const u = B.node();
          D.cvcc(B, u, gnd, () => 5.05, () => pw.usbI || 0.5, 0.05);
          schottky(u, rail(pw.usb));
        }
        (pw.dio || []).forEach(d => { if (fed[d[0]] && need[d[1]]) schottky(rail(d[0]), rail(d[1])); });
        // regülatör: davranışsal gerilim kaynağı + tek yönlü anahtar (adım başına güncellenen ideal diyot)
        P._reg = []; st.rsw = st.rsw || {};
        (pw.regs || []).forEach((r, ri) => {
          if (!fed[r.i] || !need[r.o]) return;
          const a = rail(r.i), b = rail(r.o), m = B.node();
          if (st.rsw[ri] == null) st.rsw[ri] = true;
          const vset = vi => {
            if (st.rdmg[ri] || st.dmg === 'yandı') return 0;
            if (r.buck) return r.v / (1 + Math.exp(-(vi - (r.vmin0 || r.v + 0.3)) / 0.05)) * Math.min(1, Math.max(0, vi) / (r.vmin0 || 1));
            return Math.max(0, smin(r.v, vi - r.vdo, 0.05));
          };
          const bv = B.add({ t: 'BV', a: m, b: gnd, r: 0.03, s: [a, gnd], f: V => vset(V[0] - V[1]) });
          const iout = x => Math.max(0, -x[bv.k]);   // kaynağın çıkışa verdiği akım (çözülmüş dal akımı)
          const sw = B.add({ t: 'SW', a: m, b, ron: 0.02, roff: 1e9, on: () => st.rsw[ri] });
          if (r.buck) B.add({ t: 'BI', a, b: gnd, lag: true, s: [a, b, gnd], f: (V, t, x) => { const io = iout(x), vi = Math.max(V[0] - V[2], 0.5); return (r.iq || 2e-3) * (vi > 1 ? 1 : 0) + io * Math.max(V[1] - V[2], 0) / (vi * (r.eff || 0.85)); } });
          else B.add({ t: 'BI', a, b: gnd, lag: true, s: [a, gnd], f: (V, t, x) => iout(x) + (V[0] - V[1] > 0.5 ? (r.iq || 0) : 0) });
          P._reg[ri] = { m, b, sw, iout };
        });
        P._regI = (ri, x) => { const q = P._reg[ri]; return q && x ? q.iout(x) : 0; };
        const VL = rail(o.VL);
        // kart tüketimi (yanmış kart ≈ 8 Ω yük gibi davranır)
        B.add({ t: 'R', a: VL, b: gnd, r: () => st.dmg ? 8 : 1e12 });
        B.add({ t: 'BI', a: VL, b: gnd, lag: true, s: [VL, gnd], f: V => {
          const v = V[0] - V[1]; if (v <= 0.05) return 0;
          if (st.dmg) return 0;
          const I = o.I + (P.p.wifi && o.Iw ? o.Iw : 0);
          return v < VLn * 0.6 ? I * 0.3 * v / (VLn * 0.6) : I;
        } });
        // reset pini (aktif LOW, dahili pull-up)
        const rp = Object.keys(idx).find(n => RESETS.test(n) && conn(n));
        if (rp) { const r = gnode(rp); B.add({ t: 'R', a: r, b: VL, G: 1e-4 }); P._rst = r; } else P._rst = null;
        // GPIO’lar
        P._io = {};
        ios.forEach(n => {
          const pn = gnode(n); if (pn == null) return;
          const c = cap(n), e = {};
          if (!c.inOnly && !c.flash) {
            const m = B.node();
            e.bv = B.add({ t: 'BV', a: m, b: gnd, r: F.rout, lag: true, s: [VL, gnd], f: (V, t) => lvl(P, n, t) * Math.max(0, V[0] - V[1]) });
            e.sw = B.add({ t: 'SW', a: m, b: pn, ron: 0.5, roff: 1e10, on: () => st.run && isOut(P, n) && !st.pdmg[n] });
            e.pu = B.add({ t: 'SW', a: pn, b: VL, ron: F.rpu, roff: 1e12, on: () => {
              const cp = getCodePin(P, n);
              if (cp) return cp.mode === 'INPUT_PULLUP' && !st.dmg;
              return cfgOf(P, n).m === 'pu' && !st.dmg;
            } });
            if (F.pd) e.pd = B.add({ t: 'SW', a: pn, b: gnd, ron: F.rpu, roff: 1e12, on: () => cfgOf(P, n).m === 'pd' && !st.dmg });
          }
          if (!c.ft) e.dh = D.diode(B, pn, VL, { is: 1e-13, n: 1.2, rs: 25 });
          e.dl = D.diode(B, gnd, pn, { is: 1e-13, n: 1.2, rs: 25 });
          if (o.adcDiv && o.adcDiv[n]) B.add({ t: 'R', a: pn, b: gnd, G: 1 / o.adcDiv[n] });
          e.node = pn; P._io[n] = e;
        });
        P._n = { gnd, VL, rails };
      },

      step(P, S) {
        const st = P.st, n = P._n; if (!n) return;
        const g = S.nv(n.gnd), vl = S.nv(n.VL) - g;
        st.vl = vl;
        // aşırı gerilim: mantık hattı
        if (!st.dmg && vl > o.vabs) { st.ovT = (st.ovT || 0) + S.dt; if (st.ovT > 0.02) { st.dmg = 'yandı'; st.why = `${o.VL} hattına ${fx(vl, 2)} V geldi (en fazla ${fx(o.vabs, 1)} V)`; } } else st.ovT = 0;
        // regülatör girişleri
        (pw.regs || []).forEach((r, ri) => {
          const a = n.rails[r.i]; if (a == null) return;
          const vi = S.nv(a) - g; st['vr' + ri] = vi;
          if (!st.rdmg[ri] && r.vabs && vi > r.vabs) { st['rT' + ri] = (st['rT' + ri] || 0) + S.dt; if (st['rT' + ri] > 0.05) st.rdmg[ri] = true; }
        });
        (P._reg || []).forEach((q, ri) => {
          if (!q) return; const i = q.iout(S.x) * (st.rsw[ri] ? 1 : 0) - (S.nv(q.b) > S.nv(q.m) + 0.005 ? 1 : 0);
          if (st.rsw[ri] && i < -2e-3) st.rsw[ri] = false; else if (!st.rsw[ri] && S.nv(q.m) > S.nv(q.b) + 0.01) st.rsw[ri] = true;
        });
        st.rst = P._rst != null && (S.nv(P._rst) - g) < 0.3 * VLn;
        st.run = !st.dmg && !st.rst && vl > (o.vrun || VLn * 0.8) && !(P.p.wifi && o.brown && vl < o.brown);
        st.brown = !st.dmg && !!(P.p.wifi && o.brown && vl < o.brown && vl > 1);
        // pinler
        for (const nm in P._io) {
          const e = P._io[nm], v = S.nv(e.node) - g;
          const prev = st.din[nm];
          st.din[nm] = v > F.vih * VLn ? 1 : v < F.vil * VLn ? 0 : (prev == null ? 0 : prev);
          const ref = F.vref || Math.max(vl, 0.1), full = Math.pow(2, F.bits) - 1;
          st.adc[nm] = Math.round(Math.max(0, Math.min(1, v / ref)) * full);
          const i = e.sw ? S.el(e.sw) : 0;   // çıkış sürücüsünden pine akan akım (+ = kaynak)
          e.iout = i;
          if (!st.pdmg[nm] && Math.abs(i) > F.imax * 1.5) { e.ocT = (e.ocT || 0) + S.dt; if (e.ocT > 0.1) st.pdmg[nm] = 'aşırı akım'; } else e.ocT = 0;
          const ic = e.dh ? S.el(e.dh) : 0;
          if (!st.pdmg[nm] && ic > 0.02) { e.cT = (e.cT || 0) + S.dt; if (e.cT > 0.2) st.pdmg[nm] = 'aşırı gerilim'; } else e.cT = 0;
          e.ic = ic; e.v = v;
        }
        // dahili LED (pin bağlı olmasa da çalışır)
        if (o.led) {
          const ln = o.led.pin;
          const on = st.run && isOut(P, ln) && !st.pdmg[ln] ? lvl(P, ln, S.t) : 0;
          st.ledA = (st.ledA || 0) + ((o.led.inv ? 1 - on : on) * (st.run ? 1 : 0) - (st.ledA || 0)) * Math.min(1, S.dt / 0.02);
        }
      },

      draw(P) {
        const st = P.st, run = st.run, w = o.w, h = o.h;
        let inner = '';
        // kart üstü pin başlıkları
        pins.forEach(p => {
          const x = p.d === 'l' ? 3 : p.d === 'r' ? w - 7 : p.x - 2, y = p.d === 't' ? 3 : p.d === 'b' ? h - 7 : p.y - 2;
          inner += `<rect x="${x}" y="${y}" width="4" height="4" fill="${p.n === 'GND' ? '#111' : '#c9a227'}" opacity=".9"/>`;
        });
        if (o.can) { const c = o.can; inner += `<rect x="${c[0]}" y="${c[1]}" width="${c[2]}" height="${c[3]}" rx="1.5" fill="#c5c9ce" stroke="#8e939a"/>` + T(c[0] + c[2] / 2, c[1] + c[3] / 2 + 3, c[4], { a: 'middle', fs: 6, fill: '#333', c: 'pl', w: 700 }); }
        if (o.ant) { const a = o.ant; inner += `<path d="M${a[0]} ${a[1]}h${a[2]}v6h-${a[2] - 6}v6h${a[2] - 6}v6h-${a[2]}" fill="none" stroke="#c9a227" stroke-width="1.6"/>`; }
        if (o.chip) { const c = o.chip; inner += chip(c[0], c[1], c[2], c[3], c[4], { fs: c[5] || 6 }); }
        if (o.usbAt) { const u = o.usbAt; inner += `<rect x="${u[0]}" y="${u[1]}" width="${u[2]}" height="${u[3]}" rx="1.5" fill="#bfc3c7" stroke="#7d8287"/>` + (P.p.usb ? `<rect x="${u[0] + u[2] / 2 - 3}" y="${u[1] + u[3] / 2 - 3}" width="6" height="6" fill="#333"/>` : ''); }
        if (o.jack) { const j = o.jack; inner += `<rect x="${j[0]}" y="${j[1]}" width="${j[2]}" height="${j[3]}" rx="2" fill="#151515"/><circle cx="${j[0] + j[2] / 2}" cy="${j[1] + j[3] / 2}" r="4" fill="#444"/>`; }
        if (o.cam) inner += `<circle cx="${o.cam[0]}" cy="${o.cam[1]}" r="14" fill="#111" stroke="#666"/><circle cx="${o.cam[0]}" cy="${o.cam[1]}" r="6" fill="#1b2a4a"/>`;
        if (o.pled) inner += ledDot(o.pled[0], o.pled[1], run || (st.vl > 1 && !st.dmg), '#39d353') + T(o.pled[0] + 5, o.pled[1] + 2.5, 'ON', { fs: 5, fill: o.ink || '#eee', c: 'pl' });
        if (o.led) {
          const b = Math.max(0, Math.min(1, st.ledA || 0)), col = o.led.col || '#ffb000', L0 = o.led.at;
          inner += `<circle cx="${L0[0]}" cy="${L0[1]}" r="2.8" fill="#444"/>` + (b > 0.02 ? `<circle cx="${L0[0]}" cy="${L0[1]}" r="2.8" fill="${col}" opacity="${b.toFixed(2)}" style="filter:drop-shadow(0 0 ${2 + 4 * b}px ${col})"/>` : '') + T(L0[0] + 5, L0[1] + 2.5, o.led.t || 'L', { fs: 5, fill: o.ink || '#eee', c: 'pl' });
        }
        let s = D.H.board(P, { fill: o.col, ink: o.ink, title: o.title, sub: o.sub, tx: o.tx, ty: o.ty, tfs: o.tfs || 10, fs: 5.6, inner });
        if (st.dmg) s += `<rect x="0" y="0" width="${w}" height="${h}" fill="#1a120c" opacity=".55"/>` + T(w / 2, h / 2, 'YANDI', { a: 'middle', fs: 14, fill: '#ff6a4a', c: 'pttl', w: 800 });
        else if (st.brown) s += T(w / 2, (o.ty || h / 2) + 22, 'BROWNOUT · RESET', { a: 'middle', fs: 7, fill: '#ffb000', c: 'pl', w: 700 });
        else if (st.rst) s += T(w / 2, (o.ty || h / 2) + 22, 'RESET', { a: 'middle', fs: 7, fill: '#ffb000', c: 'pl', w: 700 });
        return s;
      },

      info(P, S) {
        const st = P.st, n = P._n || {}, rows = [];
        rows.push(['Durum', st.dmg ? '<b class="bad">YANDI</b> · ' + D.esc(st.why || '') : st.brown ? '<b class="warn">Brownout: gerilim düşüyor, kart sürekli resetleniyor</b>' : st.rst ? '<b class="warn">RESET pini LOW</b>' : st.run ? '<b class="ok">Çalışıyor</b>' : 'Enerji yok: USB’yi takın ya da ' + (o.vinName || 'VIN') + ' / ' + o.VL + ' pininden besleyin']);
        rows.push(['Mikrodenetleyici', o.mcuName]);
        rows.push([o.VL + ' (mantık) hattı', fx(st.vl || 0, 2) + ' V · nominal ' + fx(VLn, 1) + ' V']);
        (pw.regs || []).forEach((r, ri) => { if (st['vr' + ri] != null && P._reg[ri]) rows.push([r.name, r.i + ' = ' + fx(st['vr' + ri], 2) + ' V → ' + r.o + (P._reg[ri] ? ' · ' + si(Math.abs(P._regI(ri, S.x)), 'A') + ' / ' + si(r.imax, 'A') : '') + (st.rdmg[ri] ? ' · <b class="bad">YANDI</b>' : '')]); });
        rows.push(['Kart tüketimi', si(o.I + (P.p.wifi && o.Iw ? o.Iw : 0), 'A') + (o.Iw ? (P.p.wifi ? ' (Wi-Fi açık, tepe ≈ ' + si((o.I + o.Iw) * 1.6, 'A') + ')' : ' (Wi-Fi kapalı)') : '')]);
        rows.push(['ADC', F.bits + ' bit · 0…' + fx(F.vref || VLn, 2) + ' V' + (o.adcNote ? ' · ' + o.adcNote : '')]);
        rows.push(['GPIO sınırı', 'önerilen ' + si(F.irec, 'A') + ' · mutlak ' + si(F.imax, 'A') + ' / pin' + (o.ftNote ? ' · ' + o.ftNote : '')]);
        // bağlı sensör okumaları
        const seen = new Set(), reads = [];
        Object.keys(P._peers || {}).forEach(i => (P._peers[i] || []).forEach(q => {
          const d = LIB[q.P.type]; if (!d.read || seen.has(q.P.id)) return; seen.add(q.P.id);
          try { reads.push(`<b>${D.esc(q.P.ref)}</b> (${D.esc(d.n)}): ${d.read(q.P, S)}`); } catch (e) { }
        }));
        if (reads.length) rows.push(['Okunan sensörler', reads.join('<br>')]);
        return rows;
      },

      warn(P, S) {
        const st = P.st, w = [], nm = o.title + (o.sub ? ' ' + o.sub : '');
        if (st.dmg) { w.push(`${nm} yandı: ${st.why || 'aşırı gerilim'}. “Hasarları onar” ile sıfırlayabilirsiniz.`); return w; }
        if (!st.run && !st.rst && (st.vl || 0) > 0.6) w.push(`${nm} besleme gerilimi yetersiz (${o.VL} = ${fx(st.vl, 2)} V): mikrodenetleyici çalışmıyor.`);
        if (st.brown) w.push(`${nm}: Wi-Fi akım darbelerinde gerilim ${fx(st.vl, 2)} V’a düşüyor (brownout). Daha güçlü 5 V kaynak ve 3V3’e 100–470 µF kondansatör ekleyin.`);
        (pw.regs || []).forEach((r, ri) => {
          const vi = st['vr' + ri]; if (vi == null) return;
          if (st.rdmg[ri]) w.push(`${r.name} regülatörü yandı (${r.i} > ${r.vabs} V).`);
          else if (r.vmax && vi > r.vmax && (r.i !== pw.usb)) w.push(`${r.i} = ${fx(vi, 1)} V: önerilen ${r.vmin || ''}–${r.vmax} V aralığının üstünde, regülatör ısınır.`);
          else if (r.vmin && vi > 1 && vi < r.vmin && r.i === (o.vinName || 'VIN') && !(pw.usb && P.p.usb)) w.push(`${r.i} = ${fx(vi, 1)} V: en az ${r.vmin} V gerekir (regülatör düşümü).`);
          const io = P._reg[ri] ? Math.abs(P._regI(ri, S.x)) : 0;
          if (io > r.imax) w.push(`${r.name} çıkışından ${si(io, 'A')} çekiliyor (sınır ≈ ${si(r.imax, 'A')}): ${r.o} hattı çöker / regülatör ısınır.`);
        });
        let itot = 0;
        for (const n in (P._io || {})) {
          const e = P._io[n], c = cap(n), i = Math.abs(e.iout || 0); itot += i;
          if (st.pdmg[n]) { w.push(`${n} pini hasarlı (${st.pdmg[n]}).`); continue; }
          if (c.flash) w.push(`${n} dahili SPI flash’a bağlı: kullanmayın, kart açılmaz.`);
          if (i > F.imax) w.push(`${n} pininden ${si(i, 'A')} çekiliyor: mutlak sınır ${si(F.imax, 'A')}! Direnç veya transistör/MOSFET kullanın.`);
          else if (i > F.irec * 1.05) w.push(`${n}: ${si(i, 'A')} önerilen ${si(F.irec, 'A')} sınırının üstünde.`);
          if (e.v > VLn + 0.45 && !c.ft) w.push(`${n} pinine ${fx(e.v, 2)} V geliyor; bu pin ${fx(VLn, 1)} V toleranslı değil (koruma diyodundan ${si(Math.max(e.ic, 0), 'A')} akıyor). Gerilim bölücü veya seviye dönüştürücü kullanın.`);
          else if (c.ft && e.v > 5.6) w.push(`${n} (5 V toleranslı) pinine ${fx(e.v, 2)} V geliyor: 5,5 V üstü zarar verir.`);
          if (e.v < -0.4) w.push(`${n} pinine negatif gerilim (${fx(e.v, 2)} V) geliyor.`);
          const cf = cfgOf(P, n);
          if (cf.m === 'adc' && c.adc && P.p.wifi && o.adc2 && o.adc2.indexOf(n) >= 0) w.push(`${n} ADC2 kanalında: Wi-Fi açıkken analogRead() çalışmaz, ADC1 pinlerini (32–39) kullanın.`);
          if (c.note && st.run) w.push(`${n}: ${c.note}`);
        }
        if (itot > (F.itot || 0.2)) w.push(`GPIO’lardan toplam ${si(itot, 'A')} çekiliyor (kart sınırı ≈ ${si(F.itot || 0.2, 'A')}).`);
        return w;
      }
    }, o.extra || {}));

    // pin durumu (editörün pin tablosu için kısa metin)
    function pinState(P, n, S) {
      const st = P.st, e = (P._io || {})[n], c = cfgOf(P, n);
      if (!e) return 'bağlı değil';
      const v = e.v || 0;
      if (st.pdmg[n]) return '<b class="bad">hasarlı</b> · ' + fx(v, 2) + ' V';
      if (OUTM[c.m]) return fx(v, 2) + ' V · ' + si(e.iout || 0, 'A');
      if (c.m === 'adc') return fx(v, 3) + ' V · ham ' + (st.adc[n] || 0);
      return fx(v, 2) + ' V · ' + (st.din[n] ? 'HIGH' : 'LOW');
    }
  }
  D.mcuDef = mcuDef;

  /* ======================================================================
     AİLELER
     ====================================================================== */
  const AVR5 = { rpu: 35e3, pd: false, rout: 30, irec: 0.02, imax: 0.04, itot: 0.2, bits: 10, vih: 0.6, vil: 0.3, pwmf: 490 };
  const ESP = { rpu: 45e3, pd: true, rout: 40, irec: 0.02, imax: 0.04, itot: 0.6, bits: 12, vref: 3.3, vih: 0.75, vil: 0.25, pwmf: 1000 };
  const ESP8 = { rpu: 40e3, pd: true, rout: 40, irec: 0.012, imax: 0.02, itot: 0.2, bits: 10, vref: 3.3, vih: 0.75, vil: 0.25, pwmf: 1000 };
  const STM = { rpu: 40e3, pd: true, rout: 40, irec: 0.008, imax: 0.025, itot: 0.15, bits: 12, vref: 3.3, vih: 0.7, vil: 0.3, pwmf: 1000 };
  const RP = { rpu: 50e3, pd: true, rout: 60, irec: 0.004, imax: 0.012, itot: 0.05, bits: 12, vref: 3.3, vih: 0.62, vil: 0.25, pwmf: 1000 };

  // Arduino Uno biçimli kartların ortak yerleşimi
  const UNO_T = ['SCL', 'SDA', 'AREF', 'GND', 'D13', 'D12', 'D11', 'D10', 'D9', 'D8', null, 'D7', 'D6', 'D5', 'D4', 'D3', 'D2', 'D1|TX→1', 'D0|RX←0'];
  const UNO_B = ['NC', 'IOREF', 'RESET', '3V3', '5V', 'GND', 'GND', 'VIN', null, 'A0', 'A1', 'A2', 'A3', 'A4', 'A5'];
  const unoGeo = { w: 290, h: 210, T: UNO_T, B: UNO_B, ts: 100, bs: 120, usbAt: [-8, 26, 46, 40], jack: [-6, 140, 52, 40], pled: [262, 64], tx: 120, ty: 98 };
  const AVR_UNO_REG = [{ i: 'VIN', o: '5V', v: 5, vdo: 1.0, imax: 0.8, vmin: 7, vmax: 12, vabs: 20, name: 'NCP1117 (5 V)', iq: 5e-3 }, { i: '5V', o: '3V3', v: 3.3, vdo: 0.3, imax: 0.15, vabs: 16, name: 'LP2985 (3,3 V)' }];
  const avrNotes = { D0: 'D0/D1 USB seri port ile ortaktır: program yüklerken ve Serial kullanırken çakışır.', D1: 'D0/D1 USB seri port ile ortaktır: program yüklerken ve Serial kullanırken çakışır.' };

  mcuDef('arduino-uno', Object.assign({}, unoGeo, {
    n: 'Arduino Uno R3', title: 'UNO', sub: 'R3', lab: 'Uno R3', col: '#1b7f8f', mcuName: 'ATmega328P · 16 MHz · 5 V', tags: 'arduino uno r3 atmega328p',
    desc: 'En yaygın Arduino. 5 V mantık; 14 dijital pin (6’sı PWM: 3, 5, 6, 9, 10, 11), 6 analog giriş (10 bit). USB’den ya da VIN / DC jak üzerinden 7–12 V ile beslenir. Pin başına önerilen 20 mA, mutlak 40 mA. D13’te dahili “L” LED’i vardır. SDA/SCL başlığı A4/A5 ile aynıdır.',
    f: AVR5, vnom: 5, vabs: 6, vrun: 3.8, VL: '5V', I: 0.045, alias: { SDA: 'A4', SCL: 'A5', IOREF: '5V' },
    adc: range('A', 0, 5), pwm: ['D3', 'D5', 'D6', 'D9', 'D10', 'D11'], notes: avrNotes,
    pw: { usb: '5V', usbI: 0.5, regs: AVR_UNO_REG },
    chip: [150, 120, 110, 26, 'ATMEGA328P-PU', 6.5], led: { pin: 'D13', at: [130, 64] }
  }));
  mcuDef('arduino-uno-r4', Object.assign({}, unoGeo, {
    n: 'Arduino Uno R4 Minima', title: 'UNO', sub: 'R4 Minima', lab: 'Uno R4', col: '#1b7f8f', mcuName: 'Renesas RA4M1 · 48 MHz · 5 V', tags: 'arduino uno r4 minima renesas ra4m1 dac',
    desc: 'Uno R4 Minima: 32 bit RA4M1, 5 V mantık, A0’da 12 bit DAC, 14 bit’e kadar ADC. VIN 6–24 V (anahtarlamalı regülatör). DİKKAT: pin başına yalnız 8 mA önerilir (R3’teki 20 mA değil).',
    f: Object.assign({}, AVR5, { irec: 0.008, imax: 0.016, itot: 0.06, rout: 60 }), vnom: 5, vabs: 5.8, vrun: 3.8, VL: '5V', I: 0.03, alias: { SDA: 'A4', SCL: 'A5', IOREF: '5V' },
    adc: range('A', 0, 5), pwm: ['D3', 'D5', 'D6', 'D9', 'D10', 'D11'], dac: ['A0'], notes: avrNotes,
    pw: { usb: '5V', usbI: 0.5, regs: [{ i: 'VIN', o: '5V', v: 5, buck: true, eff: 0.85, imax: 1.2, vmin: 6, vmax: 24, vabs: 26, name: 'ISL854102 buck (5 V)', vmin0: 5.6 }, { i: '5V', o: '3V3', v: 3.3, vdo: 0.3, imax: 0.1, vabs: 7, name: '3,3 V LDO' }] },
    usbAt: [-8, 26, 40, 32], chip: [160, 112, 60, 40, 'RA4M1', 7], led: { pin: 'D13', at: [130, 64] }
  }));
  mcuDef('arduino-leonardo', Object.assign({}, unoGeo, {
    n: 'Arduino Leonardo', title: 'LEONARDO', lab: 'Leonardo', col: '#1b7f8f', mcuName: 'ATmega32U4 · 16 MHz · 5 V (yerel USB)', tags: 'arduino leonardo atmega32u4 hid klavye',
    desc: 'ATmega32U4: USB doğrudan mikrodenetleyicide (klavye/fare taklidi yapabilir). I²C D2 (SDA) ve D3 (SCL) üzerindedir. PWM: 3, 5, 6, 9, 10, 11, 13.',
    f: AVR5, vnom: 5, vabs: 6, vrun: 3.8, VL: '5V', I: 0.04, alias: { SDA: 'D2', SCL: 'D3', IOREF: '5V' }, tfs: 9,
    adc: range('A', 0, 5), pwm: ['D3', 'D5', 'D6', 'D9', 'D10', 'D11', 'D13'],
    pw: { usb: '5V', usbI: 0.5, regs: AVR_UNO_REG }, chip: [160, 110, 44, 44, '32U4', 7], led: { pin: 'D13', at: [130, 64] }
  }));
  mcuDef('arduino-mega', {
    n: 'Arduino Mega 2560', title: 'MEGA 2560', lab: 'Mega 2560', col: '#1b7f8f', mcuName: 'ATmega2560 · 16 MHz · 5 V', tags: 'arduino mega 2560 atmega2560 çok pin',
    desc: '54 dijital pin (15 PWM: 2–13, 44–46), 16 analog giriş, 4 donanım seri portu. I²C D20 (SDA) / D21 (SCL). Çok sayıda sensör ve röle için.',
    w: 420, h: 380, ts: 110, bs: 120, rs: 20,
    T: ['SCL', 'SDA', 'AREF', 'GND', 'D13', 'D12', 'D11', 'D10', 'D9', 'D8', null, 'D7', 'D6', 'D5', 'D4', 'D3', 'D2', 'D1|TX0', 'D0|RX0', null, 'D14|TX3', 'D15|RX3', 'D16|TX2', 'D17|RX2', 'D18|TX1', 'D19|RX1', 'D20|SDA', 'D21|SCL'],
    B: ['NC', 'IOREF', 'RESET', '3V3', '5V', 'GND', 'GND', 'VIN', null, 'A0', 'A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', null, 'A8', 'A9', 'A10', 'A11', 'A12', 'A13', 'A14', 'A15'],
    R: ['5V'].concat(range('D', 22, 53), ['GND']),
    f: AVR5, vnom: 5, vabs: 6, vrun: 3.8, VL: '5V', I: 0.07, alias: { SDA: 'D20', SCL: 'D21', IOREF: '5V' },
    adc: range('A', 0, 15), pwm: range('D', 2, 13).concat(['D44', 'D45', 'D46']), notes: avrNotes,
    pw: { usb: '5V', usbI: 0.5, regs: AVR_UNO_REG },
    usbAt: [-8, 40, 46, 40], jack: [-6, 280, 52, 40], pled: [370, 70], tx: 190, ty: 150, tfs: 14, chip: [190, 190, 70, 70, 'ATMEGA2560', 6.5], led: { pin: 'D13', at: [150, 70] }
  });
  const NANO_T = ['D13', '3V3', 'AREF', 'A0', 'A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', '5V', 'RST', 'GND', 'VIN'];
  const NANO_B = ['D12', 'D11', 'D10', 'D9', 'D8', 'D7', 'D6', 'D5', 'D4', 'D3', 'D2', 'GND', 'RST', 'D0|RX0', 'D1|TX1'];
  mcuDef('arduino-nano', {
    n: 'Arduino Nano (ATmega328P)', title: 'NANO', lab: 'Nano', col: '#1d5fa8', mcuName: 'ATmega328P · 16 MHz · 5 V', tags: 'arduino nano atmega328p ch340 breadboard',
    desc: 'Uno ile aynı işlemci, breadboard’a takılabilir. A6 ve A7 yalnız analog giriştir. VIN 7–12 V; 3V3 pini USB çipinden gelir (≈ 50 mA). I²C: A4 (SDA), A5 (SCL).',
    w: 180, h: 80, T: NANO_T, B: NANO_B, ts: 20, bs: 20, f: AVR5, vnom: 5, vabs: 6, vrun: 3.8, VL: '5V', I: 0.03,
    adc: range('A', 0, 7), inOnly: ['A6', 'A7'], pwm: ['D3', 'D5', 'D6', 'D9', 'D10', 'D11'], notes: avrNotes,
    pw: { usb: '5V', usbI: 0.5, regs: [{ i: 'VIN', o: '5V', v: 5, vdo: 1.1, imax: 0.5, vmin: 7, vmax: 12, vabs: 20, name: 'LM1117 (5 V)', iq: 5e-3 }, { i: '5V', o: '3V3', v: 3.3, vdo: 0.2, imax: 0.05, vabs: 7, name: 'CH340 3,3 V çıkışı' }] },
    usbAt: [-10, 28, 26, 24], chip: [80, 30, 30, 20, '328P', 6], pled: [130, 36], tx: 56, ty: 44, led: { pin: 'D13', at: [130, 48] }
  });
  mcuDef('arduino-nano-every', {
    n: 'Arduino Nano Every', title: 'NANO', sub: 'Every', lab: 'Nano Every', col: '#1d5fa8', mcuName: 'ATmega4809 · 20 MHz · 5 V', tags: 'arduino nano every atmega4809',
    desc: 'Nano ile pin uyumlu, daha büyük bellekli ATmega4809. VIN 7–21 V (anahtarlamalı regülatör). PWM: 3, 5, 6, 9, 10.',
    w: 180, h: 80, T: NANO_T, B: NANO_B, ts: 20, bs: 20, f: AVR5, vnom: 5, vabs: 6, vrun: 3.8, VL: '5V', I: 0.02,
    adc: range('A', 0, 7), pwm: ['D3', 'D5', 'D6', 'D9', 'D10'], notes: avrNotes,
    pw: { usb: '5V', usbI: 0.5, regs: [{ i: 'VIN', o: '5V', v: 5, buck: true, eff: 0.85, imax: 1, vmin: 7, vmax: 21, vabs: 23, name: 'MPM3610 buck (5 V)', vmin0: 5.6 }, { i: '5V', o: '3V3', v: 3.3, vdo: 0.2, imax: 0.2, vabs: 7, name: '3,3 V LDO' }] },
    usbAt: [-10, 28, 26, 24], chip: [80, 30, 28, 20, '4809', 6], pled: [130, 36], tx: 56, ty: 44, led: { pin: 'D13', at: [130, 48] }
  });
  mcuDef('arduino-micro', {
    n: 'Arduino Micro', title: 'MICRO', lab: 'Micro', col: '#1d5fa8', mcuName: 'ATmega32U4 · 16 MHz · 5 V', tags: 'arduino micro atmega32u4 hid',
    desc: 'Leonardo’nun küçük hâli (ATmega32U4, yerel USB). I²C: D2 (SDA), D3 (SCL). PWM: 3, 5, 6, 9, 10, 11, 13.',
    w: 190, h: 80, ts: 15, bs: 15,
    T: ['D1|TX', 'D0|RX', 'RST', 'GND', 'D2|SDA', 'D3|SCL', 'D4', 'D5', 'D6', 'D7', 'D8', 'D9', 'D10', 'D11', 'D12', 'D16|MOSI', 'D17|SS'],
    B: ['D13', '3V3', 'AREF', 'A0', 'A1', 'A2', 'A3', 'A4', 'A5', 'NC', 'NC', '5V', 'RST', 'GND', 'VIN', 'D14|MISO', 'D15|SCK'],
    f: AVR5, vnom: 5, vabs: 6, vrun: 3.8, VL: '5V', I: 0.04, adc: range('A', 0, 5), pwm: ['D3', 'D5', 'D6', 'D9', 'D10', 'D11', 'D13'],
    pw: { usb: '5V', usbI: 0.5, regs: [{ i: 'VIN', o: '5V', v: 5, vdo: 0.5, imax: 0.5, vmin: 7, vmax: 12, vabs: 16, name: 'MIC5219 (5 V)' }, { i: '5V', o: '3V3', v: 3.3, vdo: 0.3, imax: 0.15, vabs: 16, name: '3,3 V LDO' }] },
    usbAt: [-10, 28, 26, 24], chip: [90, 30, 26, 22, '32U4', 6], pled: [140, 36], tx: 56, ty: 44, led: { pin: 'D13', at: [140, 48] }
  });
  const PROMINI = (id, v) => mcuDef(id, {
    n: `Arduino Pro Mini ${v === 5 ? '5 V / 16 MHz' : '3,3 V / 8 MHz'}`, title: 'PRO MINI', sub: v === 5 ? '5V 16M' : '3.3V 8M', lab: 'Pro Mini ' + (v === 5 ? '5V' : '3,3V'), col: '#b8262c', mcuName: `ATmega328P · ${v === 5 ? '16' : '8'} MHz · ${v === 5 ? '5' : '3,3'} V`,
    tags: 'arduino pro mini atmega328p ftdi ' + v + 'v',
    desc: `USB’siz küçük kart: programlama için FTDI / USB-seri dönüştürücü gerekir. RAW girişi ${v === 5 ? '5,5–12' : '3,5–12'} V (MIC5205 LDO, 150 mA), VCC pini doğrudan ${v === 5 ? '5' : '3,3'} V hattıdır. Pil ile düşük güç projeleri için.`,
    w: 130, h: 80, ts: 10, bs: 10,
    T: ['D1|TXO', 'D0|RXI', 'RST', 'GND', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'D8', 'D9'],
    B: ['RAW', 'GND', 'RST', 'VCC', 'A3', 'A2', 'A1', 'A0', 'D13', 'D12', 'D11', 'D10'],
    f: AVR5, vnom: v, vabs: 6, vrun: v === 5 ? 3.8 : 2.7, VL: 'VCC', I: v === 5 ? 0.015 : 0.006, vinName: 'RAW',
    adc: range('A', 0, 3), pwm: ['D3', 'D5', 'D6', 'D9', 'D10', 'D11'],
    pw: { usb: null, regs: [{ i: 'RAW', o: 'VCC', v, vdo: 0.35, imax: 0.15, vmin: v + 0.5, vmax: 12, vabs: 16, name: 'MIC5205 (' + v + ' V)' }] },
    chip: [50, 30, 26, 26, '328P', 6], pled: [100, 34], tx: 30, ty: 44, tfs: 8, led: { pin: 'D13', at: [100, 46] }
  });
  PROMINI('arduino-pro-mini-5', 5); PROMINI('arduino-pro-mini-33', 3.3);
  // Pro Mini’de VCC pini SPECIAL listesinde, mantık hattı adı VCC

  /* ---------------- ESP32 ---------------- */
  const esp = n => +(/^IO(\d+)$/.exec(n) || [])[1];
  const E32 = {
    adc: ['IO32', 'IO33', 'IO34', 'IO35', 'IO36', 'IO39', 'IO0', 'IO2', 'IO4', 'IO12', 'IO13', 'IO14', 'IO15', 'IO25', 'IO26', 'IO27'],
    adc2: ['IO0', 'IO2', 'IO4', 'IO12', 'IO13', 'IO14', 'IO15', 'IO25', 'IO26', 'IO27'],
    dac: ['IO25', 'IO26'], inOnly: ['IO34', 'IO35', 'IO36', 'IO39'], flash: range('IO', 6, 11),
    notes: { IO12: 'açılışta HIGH olursa flash 1,8 V seçilir ve kart açılmaz (strapping pini).', IO0: 'açılışta LOW ise kart programlama moduna girer (BOOT).', IO2: 'strapping pini: açılışta LOW/boş olmalı.', IO15: 'strapping pini: açılışta LOW olursa açılış mesajları susar.', IO1: 'TX0: USB seri çıkışı, yükleme sırasında çakışır.', IO3: 'RX0: USB seri girişi, yükleme sırasında çakışır.' },
    adcNote: '11 dB zayıflatmada ölçüm ≈ 0,15–3,1 V arası doğrusal; ADC2 Wi-Fi ile çalışmaz', Iw: 0.16, brown: 2.9, adcFix: 1
  };
  mcuDef('esp32-devkit-v1', Object.assign({}, E32, {
    n: 'ESP32 DevKit V1 (30 pin, DOIT)', title: 'ESP32', sub: 'DEVKIT V1', lab: 'ESP32 DevKit', col: '#1d1d1d', mcuName: 'ESP32-D0WD (WROOM-32) · 240 MHz çift çekirdek · 3,3 V · Wi-Fi + BT',
    tags: 'esp32 devkit v1 doit wroom wifi bluetooth 30 pin',
    desc: '3,3 V mantık — pinler 5 V toleranslı DEĞİL. VIN (5 V) → AMS1117 → 3V3. GPIO34–39 yalnız giriş, pull-up yok. ADC 12 bit; DAC GPIO25/26. Dahili mavi LED GPIO2. Pin başına 20 mA önerilir (40 mA mutlak).',
    w: 120, h: 230, ls: 70,
    L: ['EN', 'IO36|VP', 'IO39|VN', 'IO34|D34', 'IO35|D35', 'IO32|D32', 'IO33|D33', 'IO25|D25', 'IO26|D26', 'IO27|D27', 'IO14|D14', 'IO12|D12', 'IO13|D13', 'GND', 'VIN'],
    R: ['IO23|D23', 'IO22|D22', 'IO1|TX0', 'IO3|RX0', 'IO21|D21', 'IO19|D19', 'IO18|D18', 'IO5|D5', 'IO17|TX2', 'IO16|RX2', 'IO4|D4', 'IO2|D2', 'IO15|D15', 'GND', '3V3'],
    f: ESP, vnom: 3.3, vabs: 3.9, vrun: 2.6, VL: '3V3', I: 0.05,
    pw: { usb: 'VIN', usbI: 0.5, regs: [{ i: 'VIN', o: '3V3', v: 3.3, vdo: 1.1, imax: 0.8, vmin: 4.5, vmax: 12, vabs: 15, name: 'AMS1117-3.3', iq: 5e-3 }] },
    can: [20, 4, 80, 56, 'ESP-WROOM-32'], ant: [26, 8, 20], usbAt: [44, 214, 32, 20], pled: [30, 200], led: { pin: 'IO2', at: [86, 200], col: '#3a8bff', t: 'IO2' }, tx: 60, ty: 72, ink: '#e8e8e8'
  }));
  mcuDef('esp32-devkitc', Object.assign({}, E32, {
    n: 'ESP32 DevKitC (38 pin, WROOM-32)', title: 'ESP32', sub: 'DevKitC', lab: 'ESP32 DevKitC', col: '#1d1d1d', mcuName: 'ESP32-D0WD (WROOM-32) · 240 MHz · 3,3 V · Wi-Fi + BT',
    tags: 'esp32 devkitc wroom 38 pin espressif',
    desc: 'Espressif’in resmî geliştirme kartı. GPIO6–11 (SD0–SD3, CMD, CLK) dahili flash’a bağlıdır, kullanılmaz. 5V pini USB ile ortak hat; 3V3 AMS1117’den gelir. Dahili kullanıcı LED’i yoktur.',
    w: 130, h: 270, ls: 70,
    L: ['3V3', 'EN', 'IO36|VP', 'IO39|VN', 'IO34|34', 'IO35|35', 'IO32|32', 'IO33|33', 'IO25|25', 'IO26|26', 'IO27|27', 'IO14|14', 'IO12|12', 'GND', 'IO13|13', 'IO9|SD2', 'IO10|SD3', 'IO11|CMD', '5V'],
    R: ['GND', 'IO23|23', 'IO22|22', 'IO1|TX', 'IO3|RX', 'IO21|21', 'GND', 'IO19|19', 'IO18|18', 'IO5|5', 'IO17|17', 'IO16|16', 'IO4|4', 'IO0|0', 'IO2|2', 'IO15|15', 'IO8|SD1', 'IO7|SD0', 'IO6|CLK'],
    f: ESP, vnom: 3.3, vabs: 3.9, vrun: 2.6, VL: '3V3', I: 0.05, vinName: '5V',
    pw: { usb: '5V', usbI: 0.5, regs: [{ i: '5V', o: '3V3', v: 3.3, vdo: 1.1, imax: 0.8, vmin: 4.5, vmax: 6, vabs: 15, name: 'AMS1117-3.3', iq: 5e-3 }] },
    can: [25, 4, 80, 56, 'ESP-WROOM-32'], ant: [31, 8, 20], usbAt: [49, 254, 32, 20], pled: [36, 240], tx: 65, ty: 72, ink: '#e8e8e8'
  }));
  mcuDef('esp32-s3', {
    n: 'ESP32-S3 DevKitC-1', title: 'ESP32-S3', sub: 'DevKitC-1', lab: 'ESP32-S3', col: '#1d1d1d', mcuName: 'ESP32-S3 · 240 MHz çift çekirdek · 3,3 V · Wi-Fi + BLE 5 · yerel USB',
    tags: 'esp32-s3 s3 devkitc-1 usb otg ai rgb led',
    desc: 'ESP32-S3: yerel USB (GPIO19/20), 20 ADC kanalı (ADC1: GPIO1–10), DAC yok. Dahili adreslenebilir RGB LED GPIO48 (v1.1’de 38). Pinler 5 V toleranslı değil. GPIO35–37 sekiz hatlı PSRAM’li modüllerde kullanılamaz.',
    w: 130, h: 300, ls: 70,
    L: ['3V3', '3V3', 'RST', 'IO4|4', 'IO5|5', 'IO6|6', 'IO7|7', 'IO15|15', 'IO16|16', 'IO17|17', 'IO18|18', 'IO8|8', 'IO3|3', 'IO46|46', 'IO9|9', 'IO10|10', 'IO11|11', 'IO12|12', 'IO13|13', 'IO14|14', '5V', 'GND'],
    R: ['GND', 'IO43|TX', 'IO44|RX', 'IO1|1', 'IO2|2', 'IO42|42', 'IO41|41', 'IO40|40', 'IO39|39', 'IO38|38', 'IO37|37', 'IO36|36', 'IO35|35', 'IO0|0', 'IO45|45', 'IO48|48', 'IO47|47', 'IO21|21', 'IO20|20', 'IO19|19', 'GND', 'GND'],
    f: ESP, vnom: 3.3, vabs: 3.9, vrun: 2.6, VL: '3V3', I: 0.05, Iw: 0.15, brown: 2.9, vinName: '5V',
    adc: range('IO', 1, 20), adc2: range('IO', 11, 20), notes: { IO0: 'BOOT düğmesi: açılışta LOW ise programlama modu.', IO3: 'strapping pini (JTAG seçimi).', IO45: 'strapping pini (VDD_SPI).', IO46: 'strapping pini: açılışta LOW olmalı.', IO19: 'yerel USB D−: USB kullanılırken boş bırakın.', IO20: 'yerel USB D+: USB kullanılırken boş bırakın.' },
    adcNote: 'ADC2 Wi-Fi ile çalışmaz',
    pw: { usb: '5V', usbI: 0.5, regs: [{ i: '5V', o: '3V3', v: 3.3, vdo: 0.5, imax: 0.8, vmin: 4, vmax: 6, vabs: 7, name: 'SGM2212-3.3', iq: 3e-3 }] },
    can: [25, 4, 80, 56, 'ESP32-S3-WROOM-1'], ant: [31, 8, 20], usbAt: [30, 284, 26, 16], pled: [36, 260], led: { pin: 'IO48', at: [96, 260], col: '#ffffff', t: 'RGB' }, tx: 65, ty: 72, ink: '#e8e8e8'
  });
  mcuDef('esp32-c3-mini', {
    n: 'ESP32-C3 SuperMini', title: 'C3', sub: 'SuperMini', lab: 'ESP32-C3', col: '#1d1d1d', mcuName: 'ESP32-C3 · RISC-V 160 MHz · 3,3 V · Wi-Fi + BLE',
    tags: 'esp32-c3 c3 supermini risc-v küçük',
    desc: 'Parmak ucu boyutunda ESP32-C3. ADC: GPIO0–4. Mavi LED GPIO8 (ters mantık: LOW = yanık). GPIO2, 8, 9 strapping pinidir. USB-C doğrudan çipe bağlı (GPIO18/19).',
    w: 90, h: 110, ls: 30,
    L: ['5V', 'GND', '3V3', 'IO4|4', 'IO3|3', 'IO2|2', 'IO1|1', 'IO0|0'],
    R: ['IO5|5', 'IO6|6', 'IO7|7', 'IO8|8', 'IO9|9', 'IO10|10', 'IO20|RX', 'IO21|TX'],
    f: ESP, vnom: 3.3, vabs: 3.9, vrun: 2.6, VL: '3V3', I: 0.02, Iw: 0.1, brown: 2.9, vinName: '5V',
    adc: range('IO', 0, 4), notes: { IO2: 'strapping pini: açılışta HIGH olmalı.', IO8: 'strapping pini ve dahili LED: açılışta HIGH olmalı.', IO9: 'BOOT düğmesi: açılışta LOW ise programlama modu.' },
    pw: { usb: '5V', usbI: 0.5, regs: [{ i: '5V', o: '3V3', v: 3.3, vdo: 0.2, imax: 0.5, vmin: 3.6, vmax: 6, vabs: 6.5, name: 'ME6211-3.3' }] },
    chip: [32, 40, 26, 26, 'C3', 7], usbAt: [33, -6, 24, 16], pled: [30, 82], led: { pin: 'IO8', inv: true, at: [56, 82], col: '#3a8bff', t: '8' }, tx: 45, ty: 30, tfs: 9, ink: '#e8e8e8'
  });
  mcuDef('esp32-cam', Object.assign({}, E32, {
    n: 'ESP32-CAM (AI-Thinker)', title: 'ESP32-CAM', lab: 'ESP32-CAM', col: '#1d1d1d', mcuName: 'ESP32 + OV2640 kamera + PSRAM · 3,3 V',
    tags: 'esp32-cam ai thinker kamera ov2640 sd kart',
    desc: 'Kameralı ESP32. USB’si yoktur (FTDI ile programlanır, IO0 → GND). 5 V pininden en az 500 mA verebilen kaynakla beslenmeli: zayıf kaynakta “brownout” resetleri olur. IO4 parlak flaş LED’idir; IO12–15, 2, 4 SD kart ile ortaktır.',
    w: 110, h: 170, ls: 90,
    L: ['5V', 'GND', 'IO12', 'IO13', 'IO15', 'IO14', 'IO2', 'IO4'],
    R: ['3V3', 'IO16', 'IO0', 'GND', '3V3|VCC', 'IO3|U0R', 'IO1|U0T', 'GND'],
    f: ESP, vnom: 3.3, vabs: 3.9, vrun: 2.6, VL: '3V3', I: 0.12, Iw: 0.18, brown: 3.0, vinName: '5V',
    notes: Object.assign({}, E32.notes, { IO16: 'PSRAM’e bağlıdır, kullanmayın.', IO4: 'flaş LED’i (çok parlak, ≈ 30 mA çeker).' }),
    pw: { usb: null, regs: [{ i: '5V', o: '3V3', v: 3.3, vdo: 1.1, imax: 0.8, vmin: 4.6, vmax: 5.5, vabs: 15, name: 'AMS1117-3.3', iq: 5e-3 }] },
    cam: [55, 40], led: { pin: 'IO4', at: [55, 72], col: '#ffffff', t: 'FLASH' }, tx: 55, ty: 86, ink: '#e8e8e8', pled: [20, 160]
  }));

  /* ---------------- ESP8266 ---------------- */
  const E8 = {
    adc: ['A0'], inOnly: ['A0'], pwm: ['D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'D8', 'RX', 'TX'], nopu: ['D0'], nopd: ['D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'D8', 'RX', 'TX'],
    notes: { D3: 'GPIO0: açılışta LOW ise programlama modu (strapping).', D4: 'GPIO2: açılışta HIGH olmalı; dahili LED buradadır.', D8: 'GPIO15: açılışta LOW olmalı (strapping).', D0: 'GPIO16: PWM ve kesme yok; derin uykudan uyandırma için RST’ye bağlanır.', TX: 'GPIO1 seri TX: yükleme sırasında çakışır.', RX: 'GPIO3 seri RX: yükleme sırasında çakışır.' },
    adcNote: 'A0 kart üzerindeki 220k/100k bölücü ile 0–3,3 V ölçer (çip girişi 0–1 V)', Iw: 0.07, brown: 2.7
  };
  mcuDef('nodemcu', Object.assign({}, E8, {
    n: 'NodeMCU ESP8266 (v2/v3)', title: 'NodeMCU', sub: 'ESP8266', lab: 'NodeMCU', col: '#1d1d1d', mcuName: 'ESP8266EX · 80/160 MHz · 3,3 V · Wi-Fi',
    tags: 'nodemcu esp8266 esp-12e lolin amica wifi',
    desc: 'ESP-12E modüllü Wi-Fi kartı. 3,3 V mantık, 5 V toleranslı değil. Tek analog giriş A0. D-numaraları GPIO numarasıyla aynı değildir (D4 = GPIO2). Pin başına 12 mA önerilir. Dahili LED D4 (ters mantık).',
    w: 120, h: 230, ls: 70,
    L: ['A0', 'RSV', 'RSV', 'SD3', 'SD2', 'SD1', 'CMD', 'SD0', 'CLK', 'GND', '3V3', 'EN', 'RST', 'GND', 'VIN'],
    R: ['D0|D0 (16)', 'D1|D1 (5)', 'D2|D2 (4)', 'D3|D3 (0)', 'D4|D4 (2)', '3V3', 'GND', 'D5|D5 (14)', 'D6|D6 (12)', 'D7|D7 (13)', 'D8|D8 (15)', 'RX|RX (3)', 'TX|TX (1)', 'GND', '3V3'],
    f: ESP8, vnom: 3.3, vabs: 3.9, vrun: 2.6, VL: '3V3', I: 0.02,
    pw: { usb: 'VIN', usbI: 0.5, regs: [{ i: 'VIN', o: '3V3', v: 3.3, vdo: 1.1, imax: 0.8, vmin: 4.5, vmax: 10, vabs: 15, name: 'AMS1117-3.3', iq: 5e-3 }] },
    can: [22, 4, 76, 56, 'ESP-12E'], ant: [28, 8, 20], usbAt: [44, 214, 32, 20], pled: [30, 200], led: { pin: 'D4', inv: true, at: [86, 200], col: '#3a8bff', t: 'D4' }, tx: 60, ty: 72, ink: '#e8e8e8'
  }));
  mcuDef('wemos-d1-mini', Object.assign({}, E8, {
    n: 'Wemos D1 mini (ESP8266)', title: 'D1 mini', lab: 'D1 mini', col: '#1f4e9a', mcuName: 'ESP8266EX · 3,3 V · Wi-Fi',
    tags: 'wemos d1 mini esp8266 lolin wifi küçük',
    desc: 'Küçük ESP8266 kartı; çok sayıda “shield”i vardır. 5V pini USB ile ortak; 3V3 ME6211 (500 mA). A0 0–3,3 V. Dahili LED D4 (ters mantık).',
    w: 100, h: 130, ls: 40,
    L: ['RST', 'A0', 'D0', 'D5', 'D6', 'D7', 'D8', '3V3'],
    R: ['TX', 'RX', 'D1', 'D2', 'D3', 'D4', 'GND', '5V'],
    f: ESP8, vnom: 3.3, vabs: 3.9, vrun: 2.6, VL: '3V3', I: 0.02, vinName: '5V',
    pw: { usb: '5V', usbI: 0.5, regs: [{ i: '5V', o: '3V3', v: 3.3, vdo: 0.2, imax: 0.5, vmin: 3.6, vmax: 6, vabs: 6.5, name: 'ME6211-3.3' }] },
    can: [18, 4, 64, 30, 'ESP-12F'], usbAt: [38, 118, 24, 16], pled: [26, 112], led: { pin: 'D4', inv: true, at: [74, 112], col: '#3a8bff', t: 'D4' }, tx: 50, ty: 46, tfs: 9
  }));
  mcuDef('esp-01', {
    n: 'ESP-01 / ESP-01S (ESP8266)', title: 'ESP-01', lab: 'ESP-01', col: '#1d1d1d', mcuName: 'ESP8266EX · yalnız 3,3 V',
    tags: 'esp-01 esp01 esp8266 wifi modül at komut',
    desc: 'En küçük ESP8266 modülü: regülatörü yoktur, VCC doğrudan 3,3 V olmalı (5 V verilirse yanar). Wi-Fi anında 170 mA’e kadar akım çeker; Arduino’nun 3V3 pini yetmez. EN (CH_PD) HIGH olmalı. LED IO2’de (ESP-01S, ters mantık).',
    w: 90, h: 110, ls: 60,
    L: ['GND', 'IO2', 'IO0', 'IO3|RX'], R: ['IO1|TX', 'EN', 'RST', '3V3|VCC'],
    f: ESP8, vnom: 3.3, vabs: 3.9, vrun: 2.6, VL: '3V3', I: 0.02, Iw: 0.08, brown: 2.8, adc: [], pwm: ['IO0', 'IO1', 'IO2', 'IO3'],
    notes: { IO0: 'açılışta LOW ise programlama modu.', IO2: 'açılışta HIGH olmalı.' },
    pw: { usb: null, regs: [] },
    can: [10, 6, 46, 40, 'ESP8266'], ant: [60, 6, 22], led: { pin: 'IO2', inv: true, at: [70, 96], col: '#3a8bff', t: 'IO2' }, tx: 33, ty: 60, tfs: 8, ink: '#e8e8e8'
  });

  /* ---------------- STM32 ---------------- */
  const BP_T = ['B12', 'B13', 'B14', 'B15', 'A8', 'A9', 'A10', 'A11', 'A12', 'A15', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8', 'B9', '5V', 'GND', '3V3'];
  const F1_FT = ['A8', 'A9', 'A10', 'A11', 'A12', 'A13', 'A14', 'A15', 'B2', 'B3', 'B4', 'B6', 'B7', 'B8', 'B9', 'B10', 'B11', 'B12', 'B13', 'B14', 'B15'];
  mcuDef('stm32-bluepill', {
    n: 'STM32 Blue Pill (STM32F103C8T6)', title: 'BLUE PILL', sub: 'STM32F103C8', lab: 'Blue Pill', col: '#1f4e9a', mcuName: 'STM32F103C8 · Cortex-M3 72 MHz · 3,3 V',
    tags: 'stm32 blue pill f103 stm32f103c8t6 arm cortex m3',
    desc: 'Ucuz ARM kartı. 3,3 V mantık; “FT” işaretli pinler (PA8–PA15, PB2–PB4, PB6–PB15) 5 V toleranslıdır, analog pinler (PA0–PA7, PB0, PB1) değildir. ADC 12 bit. PC13–PC15 yalnız 3 mA verebilir; dahili LED PC13 (ters mantık). Pin başına 8 mA önerilir.',
    w: 210, h: 90, ts: 10, bs: 10, T: BP_T,
    B: ['VB', 'C13', 'C14', 'C15', 'A0', 'A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', 'B0', 'B1', 'B10', 'B11', 'R', '3V3', 'GND', 'GND'],
    f: STM, vnom: 3.3, vabs: 3.9, vrun: 2.4, VL: '3V3', I: 0.03, vinName: '5V',
    adc: range('A', 0, 7).concat(['B0', 'B1']), ft: F1_FT, ftNote: 'FT pinleri 5 V toleranslı',
    notes: { C13: 'PC13–PC15 en fazla 3 mA kaynak/akıtma verebilir.', C14: 'PC13–PC15 en fazla 3 mA verebilir (32 kHz kristal pini).', C15: 'PC13–PC15 en fazla 3 mA verebilir (32 kHz kristal pini).', A11: 'USB D− hattı.', A12: 'USB D+ hattı (1,5 kΩ pull-up var).' },
    pw: { usb: '5V', usbI: 0.5, regs: [{ i: '5V', o: '3V3', v: 3.3, vdo: 0.25, imax: 0.3, vmin: 3.6, vmax: 6, vabs: 6.5, name: 'XC6204 / RT9193 (3,3 V)' }] },
    chip: [86, 34, 30, 30, 'F103', 6.5], usbAt: [196, 32, 22, 26], pled: [150, 38], led: { pin: 'C13', inv: true, at: [150, 52], col: '#39d353', t: 'PC13' }, tx: 52, ty: 46, tfs: 9
  });
  mcuDef('stm32-blackpill', {
    n: 'STM32 Black Pill (F401CC / F411CE)', title: 'BLACK PILL', sub: 'STM32F4x1', lab: 'Black Pill', col: '#1d1d1d', mcuName: 'STM32F401CC / F411CE · Cortex-M4F 84/100 MHz · 3,3 V',
    tags: 'stm32 black pill f411 f401 weact cortex m4',
    desc: 'WeAct Black Pill: Cortex-M4 (FPU), USB-C. Analog olmayan pinler 5 V toleranslıdır. ADC 12 bit (PA0–PA7, PB0, PB1). Dahili LED PC13 (ters mantık), KEY düğmesi PA0.',
    w: 210, h: 90, ts: 10, bs: 10, T: BP_T,
    B: ['VB', 'C13', 'C14', 'C15', 'R', 'A0', 'A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', 'B0', 'B1', 'B2', 'B10', '3V3', 'GND', '5V'],
    p: { mcu: 'F411' }, ui: [{ k: 'mcu', l: 'İşlemci', t: 'sel', o: [['F401', 'STM32F401CC (84 MHz)'], ['F411', 'STM32F411CE (100 MHz)']] }],
    f: STM, vnom: 3.3, vabs: 3.9, vrun: 2.0, VL: '3V3', I: 0.03, vinName: '5V',
    adc: range('A', 0, 7).concat(['B0', 'B1']), ft: ['A8', 'A9', 'A10', 'A11', 'A12', 'A15', 'B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8', 'B9', 'B10', 'B12', 'B13', 'B14', 'B15', 'C13', 'C14', 'C15'], ftNote: 'analog olmayan pinler 5 V toleranslı',
    notes: { C13: 'PC13–PC15 en fazla 3 mA verebilir.', A11: 'USB D− hattı.', A12: 'USB D+ hattı.' },
    pw: { usb: '5V', usbI: 1, regs: [{ i: '5V', o: '3V3', v: 3.3, vdo: 0.25, imax: 0.6, vmin: 3.6, vmax: 6, vabs: 6.5, name: 'ME6211 / RT9013 (3,3 V)' }] },
    chip: [86, 32, 34, 34, 'F411', 6.5], usbAt: [196, 32, 22, 26], pled: [150, 38], led: { pin: 'C13', inv: true, at: [150, 52], col: '#3a8bff', t: 'PC13' }, tx: 52, ty: 46, tfs: 9, ink: '#e8e8e8'
  });
  mcuDef('stm32-nucleo-f401', Object.assign({}, unoGeo, {
    n: 'STM32 Nucleo-F401RE', title: 'NUCLEO', sub: 'F401RE', lab: 'Nucleo-F401RE', col: '#e8e8e8', ink: '#1d1d1d', mcuName: 'STM32F401RE · Cortex-M4F 84 MHz · 3,3 V (Arduino uyumlu başlık)',
    tags: 'stm32 nucleo f401re st-link arduino uyumlu',
    desc: 'ST’nin Arduino başlıklı geliştirme kartı (dahili ST-LINK programlayıcı). Pinler 3,3 V; analog olmayanlar 5 V toleranslı. D13 = PA5 (yeşil LD2 LED’i), A0 = PA0. VIN 7–12 V. Arduino Uno shield’leri takılabilir ama 5 V analog sensörlere dikkat.',
    f: STM, vnom: 3.3, vabs: 3.9, vrun: 2.0, VL: '3V3', I: 0.06, alias: { SDA: 'D14', SCL: 'D15', IOREF: '3V3' },
    T: ['D15|SCL', 'D14|SDA', 'AREF', 'GND', 'D13', 'D12', 'D11', 'D10', 'D9', 'D8', null, 'D7', 'D6', 'D5', 'D4', 'D3', 'D2', 'D1|TX', 'D0|RX'],
    adc: range('A', 0, 5), ft: range('D', 0, 15), ftNote: 'D0–D15 5 V toleranslı, A0–A5 değil',
    notes: { D0: 'D0/D1 (PA3/PA2) ST-LINK sanal seri portuna bağlıdır.', D1: 'D0/D1 (PA3/PA2) ST-LINK sanal seri portuna bağlıdır.' },
    pw: { usb: '5V', usbI: 0.5, regs: [{ i: 'VIN', o: '5V', v: 5, vdo: 1.1, imax: 0.8, vmin: 7, vmax: 12, vabs: 15, name: 'LD1117 (5 V)', iq: 5e-3 }, { i: '5V', o: '3V3', v: 3.3, vdo: 0.2, imax: 0.5, vabs: 7, name: 'LD39050 (3,3 V)' }] },
    chip: [160, 110, 44, 44, 'F401RE', 6.5], led: { pin: 'D13', at: [130, 64], col: '#39d353', t: 'LD2' }, tfs: 11
  }));
  // Nucleo’nun D14/D15’i (I²C) Uno’daki SDA/SCL başlığının yerindedir; ayrıca io pini olarak tanımlı
  /* ---------------- Raspberry Pi Pico ---------------- */
  const PICO = (id, w) => mcuDef(id, {
    n: 'Raspberry Pi Pico' + (w ? ' W' : ''), title: 'Pico' + (w ? ' W' : ''), sub: 'RP2040', lab: 'Pico' + (w ? ' W' : ''), col: '#1d7a3c', mcuName: 'RP2040 · çift Cortex-M0+ 133 MHz · 3,3 V' + (w ? ' · CYW43439 Wi-Fi' : ''),
    tags: 'raspberry pi pico rp2040 micropython ' + (w ? 'pico w wifi' : ''),
    desc: 'RP2040 kartı. 3,3 V mantık, 5 V toleranslı değil. ADC 12 bit (GP26–28). VBUS = USB 5 V; VSYS 1,8–5,5 V girişi (buck-boost → 3V3, 300 mA). Varsayılan pin sürme gücü 4 mA (12 mA’e çıkarılabilir). ' + (w ? 'LED Wi-Fi çipine bağlıdır.' : 'Dahili LED GP25.'),
    w: 100, h: 230, ls: 20,
    L: ['GP0', 'GP1', 'GND', 'GP2', 'GP3', 'GP4', 'GP5', 'GND', 'GP6', 'GP7', 'GP8', 'GP9', 'GND', 'GP10', 'GP11', 'GP12', 'GP13', 'GND', 'GP14', 'GP15'],
    R: ['VBUS', 'VSYS', 'GND', '3V3_EN', '3V3', 'ADC_VREF', 'GP28', 'GND', 'GP27', 'GP26', 'RUN', 'GP22', 'GND', 'GP21', 'GP20', 'GP19', 'GP18', 'GND', 'GP17', 'GP16'],
    f: RP, vnom: 3.3, vabs: 3.9, vrun: 2.2, VL: '3V3', I: 0.025, Iw: w ? 0.05 : 0, brown: w ? 2.9 : 0, vinName: 'VSYS',
    adc: ['GP26', 'GP27', 'GP28'],
    pw: { usb: 'VBUS', usbI: 0.5, dio: [['VBUS', 'VSYS']], regs: [{ i: 'VSYS', o: '3V3', v: 3.3, buck: true, eff: 0.9, imax: 0.3, vmin: 1.8, vmax: 5.5, vabs: 6.5, name: 'RT6150 buck-boost (3,3 V)', vmin0: 1.8 }] },
    chip: [36, 100, 28, 28, 'RP2040', 6], usbAt: [38, -6, 24, 18], pled: [24, 40], led: w ? { pin: 'LED', at: [76, 40], col: '#39d353', t: 'LED' } : { pin: 'GP25', at: [76, 40], col: '#39d353', t: 'GP25' }, tx: 50, ty: 70, tfs: 10
  });
  PICO('rpi-pico', false); PICO('rpi-pico-w', true);
  // Pico’da GP25 başlıkta yok; dahili LED için ios listesine eklenmez ama lvl() mod ayarını okur → editör “dahili LED” satırını gösterir
  LIB['rpi-pico'].mcu.extraPins = ['GP25']; LIB['rpi-pico-w'].mcu.extraPins = ['LED'];

  /* ---------------- Digispark ---------------- */
  mcuDef('digispark', {
    n: 'Digispark ATtiny85 (USB)', title: 'Digispark', sub: 'ATtiny85', lab: 'Digispark', col: '#1f4e9a', mcuName: 'ATtiny85 · 16,5 MHz · 5 V',
    tags: 'digispark attiny85 usb küçük',
    desc: 'USB’ye doğrudan takılan minik kart. 6 G/Ç: P0–P5. PWM: P0, P1, P4. ADC: P2 (A1), P3 (A3), P4 (A2), P5 (A0). P3 ve P4 USB hatlarıdır (3,6 V zener + 1,5 kΩ pull-up). P5 aynı zamanda RESET’tir. LED P1’de. VIN 7–35 V (78M05).',
    w: 100, h: 70, ts: 20, bs: 20, T: ['P0', 'P1', 'P2', 'P3', 'P4', 'P5'], B: ['5V', 'GND', 'VIN'],
    f: Object.assign({}, AVR5, { itot: 0.1 }), vnom: 5, vabs: 6, vrun: 3.8, VL: '5V', I: 0.02,
    adc: ['P2', 'P3', 'P4', 'P5'], pwm: ['P0', 'P1', 'P4'],
    notes: { P3: 'USB D− hattı: 1,5 kΩ pull-up ve 3,6 V zener var.', P4: 'USB D+ hattı: 3,6 V zener var.', P5: 'RESET pini: zayıf çıkış, LOW verirseniz kart resetlenebilir.' },
    pw: { usb: '5V', usbI: 0.5, regs: [{ i: 'VIN', o: '5V', v: 5, vdo: 2, imax: 0.5, vmin: 7, vmax: 16, vabs: 35, name: '78M05 (5 V)', iq: 5e-3 }] },
    chip: [42, 26, 20, 20, 'T85', 6], usbAt: [100, 14, 30, 42], pled: [20, 40], led: { pin: 'P1', at: [76, 40], col: '#ff3a2a', t: 'P1' }, tx: 50, ty: 58, tfs: 8
  });
})();
