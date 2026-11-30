/* Devre simülatörü · parça kütüphanesi (2/3): regülatörler, AC-DC / DC-DC, yükselteçler ve ADC’ler, sensörler, ekranlar, sürücüler, haberleşme modülleri */
(function () {
  'use strict';
  const D = window.Devre, LIB = D.LIB, { T, lead, side, board, chip, ledDot } = D.H, si = D.si, fx = D.fx, smin = D.smin, diode = D.diode, cvcc = D.cvcc;

  /* ---------------- ortak modül yardımcıları ---------------- */
  // besleme: VCC–GND arası tüketim, çalışma aralığı ve mutlak sınır
  function power(B, P, vcc, gnd, o) {
    const st = P.st;
    B.add({ t: 'R', a: vcc, b: gnd, r: () => st.dmg ? 15 : 1e12 });   // yanmış modül ısınarak akım çeker
    return B.add({ t: 'BI', a: vcc, b: gnd, lag: true, s: [vcc, gnd], f: V => {
      const v = V[0] - V[1]; if (v <= 0.05) return 0;
      if (st.dmg) return 0;
      const I = typeof o.I === 'function' ? o.I(v) : o.I;
      return v < o.vmin ? I * Math.min(1, v / o.vmin) * 0.5 : I;
    } });
  }
  function powerStep(P, S, vi, gi, o) {
    const v = S.v(vi) - S.v(gi), st = P.st;
    if (!st.dmg && o.vabs && v > o.vabs) { st.ovT = (st.ovT || 0) + S.dt; if (st.ovT > 0.02) st.dmg = 'yandı'; } else st.ovT = 0;
    st.vcc = v; st.ok = !st.dmg && v >= o.vmin * 0.97 && v <= (o.vmax || 99) * 1.03;
    return st.ok;
  }
  function powerWarn(P, o, name) {
    const v = P.st.vcc || 0, w = [];
    if (P.st.dmg) w.push(`${name} aşırı gerilimden yandı (besleme ${fx(v, 1)} V > ${o.vabs} V).` + (o.vmax <= 3.6 ? ' Bu modül yalnız 3,3 V ile çalışır!' : ''));
    else if (v > 0.5 && v < o.vmin * 0.97) w.push(`${name} beslemesi yetersiz (${fx(v, 2)} V; en az ${o.vmin} V).`);
    else if (o.vmax && v > o.vmax) w.push(`${name} beslemesi önerilen sınırın üstünde (${fx(v, 2)} V > ${o.vmax} V).`);
    return w;
  }
  // dijital / analog çıkış: lag değerli gerilim kaynağı (VCC’ye göre)
  const out = (B, pin, gnd, vcc, fn, r) => B.add({ t: 'BV', a: pin, b: gnd, r: r || 100, lag: true, s: [vcc, gnd], f: V => fn(Math.max(0, V[0] - V[1])) });
  const oc = (B, pin, gnd, on) => B.add({ t: 'SW', a: pin, b: gnd, on, ron: 20, roff: 1e10 });   // açık kolektör
  D.mod = { power, powerStep, powerWarn, out, oc };
  const sens = o => Object.assign({ cat: 'sensor', ref: 'U', dyn: true }, o);

  /* ======================================================================
     DOĞRUSAL REGÜLATÖRLER
     ====================================================================== */
  function linReg(id, o) {
    const order = o.order || ['IN', 'GND', 'OUT'];
    const nm = { IN: 'IN (giriş)', GND: o.adj ? 'ADJ' : 'GND', OUT: 'OUT (çıkış)', ADJ: 'ADJ (ayar)' };
    const pkg = o.pkg || 'to220';
    const W = pkg === 'to92' ? 40 : 60, Hh = pkg === 'to92' ? 40 : 60, x0 = pkg === 'to92' ? 10 : 15, stp = pkg === 'to92' ? 10 : 15;
    D.def(id, Object.assign({
      cat: 'reg', ref: 'U', w: W, h: Hh, tags: 'regulator regülatör ldo ' + (o.tags || ''), dyn: true,
      pins: order.map((c, i) => ({ n: nm[c] || c, l: c, x: x0 + i * stp, y: Hh, d: 'b', g: c === 'GND' })),
      draw: P => (pkg === 'to92' ? D.TO92(o.code, order.map(c => c[0])) : pkg === 'sot223' ? `<rect x="4" y="2" width="52" height="12" fill="#b9bec4"/><rect x="6" y="12" width="48" height="32" rx="1" fill="#1d1d1d"/>` + T(30, 30, o.code, { a: 'middle', fs: 6.5, fill: '#ddd', c: 'pl', w: 700 }) + order.map((n, i) => T(15 + i * 15, 42, n, { a: 'middle', fs: 5.5, fill: '#999', c: 'pl' })).join('') + lead(15, 44, 15, 60) + lead(30, 44, 30, 60) + lead(45, 44, 45, 60) : D.TO220(o.code, order)) + (P.st.hot ? T(W / 2, -3, 'TERMAL KORUMA', { a: 'middle', fs: 6.5, fill: '#b5533c', c: 'pl', w: 700 }) : ''),
      build(P, B) {
        const ix = c => B.pin(order.indexOf(c)), st = P.st;
        const IN = ix('IN'), OUT = ix('OUT');
        if (o.adj) {
          // LM317: OUT − ADJ = 1,25 V (dropout sınırlı); ADJ’den 50 µA akar
          const ADJ = ix('ADJ');
          const bv = B.add({ t: 'BV', a: OUT, b: 0, r: 0.05, s: [IN, ADJ], f: V => st.hot ? 0 : Math.max(0, V[1] + smin(1.25, V[0] - V[1] - o.vdo, 0.05)) });
          B.add({ t: 'I', a: IN, b: ADJ, val: () => 50e-6 });
          B.add({ t: 'BI', a: IN, b: 0, lag: true, f: (V, t, x) => Math.max(0, -x[bv.k]) + (x[IN] > 0.5 ? o.iq : 0) });
          P._e = { bv };
        } else {
          const G = ix('GND'), sgn = o.neg ? -1 : 1;
          const bv = B.add({ t: 'BV', a: OUT, b: G, r: 0.05, s: [IN, G], f: V => st.hot ? 0 : sgn * Math.max(0, smin(o.v, sgn * (V[0] - V[1]) - o.vdo, 0.04)) });
          B.add({ t: 'BI', a: IN, b: G, lag: true, f: (V, t, x) => sgn * (Math.max(0, -sgn * x[bv.k]) + (sgn * (x[IN] - x[G]) > 0.5 ? o.iq : 0)) });
          P._e = { bv };
        }
      },
      step(P, S) {
        const ix = c => order.indexOf(c), st = P.st;
        const vin = S.v(ix('IN')), vout = S.v(ix('OUT')), iout = Math.abs(S.i(ix('OUT')));
        const pd = Math.abs(vin - vout) * iout;
        st.pd = pd;
        st.T = (st.T || 0) + (pd * o.rth - (st.T || 0)) * S.dt / 2;   // basit ısıl model (2 s zaman sabiti, ×10 hızlı)
        if (st.T > 125) st.hot = true; else if (st.T < 90) st.hot = false;
        st.lim = iout > o.imax;
      },
      info(P, S) {
        const ix = c => order.indexOf(c), vin = S.vs(ix('IN')) - (o.adj ? 0 : S.vs(ix('GND'))), vout = S.vs(ix('OUT')) - (o.adj ? 0 : S.vs(ix('GND'))), i = Math.abs(S.is(ix('OUT')));
        return [['Giriş', fx(vin, 2) + ' V'], ['Çıkış', fx(vout, 3) + ' V'], ['Yük akımı', si(i, 'A') + ' / ' + si(o.imax, 'A')], ['Isı kaybı (V_in−V_out)·I', si(P.st.pd || 0, 'W')], ['Ekleme sıcaklığı (tahmini)', fx(25 + (P.st.T || 0), 0) + ' °C'],
          ['Dropout', fx(o.vdo, 2) + ' V · en az ' + fx((o.adj ? 1.25 : o.v) + o.vdo, 1) + ' V giriş gerekir'], o.adj ? ['Formül', 'V_out = 1,25·(1 + R2/R1) + 50 µA·R2'] : null].filter(Boolean);
      },
      warn(P, S) {
        const ix = c => order.indexOf(c), w = [], vin = Math.abs(S.vs(ix('IN')) - (o.adj ? 0 : S.vs(ix('GND')))), need = (o.adj ? 1.25 : o.v) + o.vdo;
        if (P.st.hot) w.push('Regülatör aşırı ısındı ve termal korumaya girdi: soğutucu ekleyin, giriş gerilimini düşürün veya DC-DC (buck) kullanın.');
        else if ((P.st.pd || 0) > o.pmax) w.push(`Isı kaybı ${si(P.st.pd, 'W')}: soğutucusuz sınır ≈ ${o.pmax} W.`);
        if (vin > 0.3 && vin < need && !o.adj) w.push(`Giriş ${fx(vin, 2)} V, regülasyon için en az ${fx(need, 2)} V gerekir (dropout).`);
        if (vin > o.vinmax) w.push(`Giriş gerilimi sınırı aşıldı (${o.vinmax} V).`);
        if (P.st.lim) w.push('Çıkış akımı regülatör sınırını aşıyor.');
        return w;
      }
    }, o));
  }
  linReg('l7805', { n: 'L7805 regülatör (5 V, 1,5 A)', code: 'L7805CV', v: 5, vdo: 2, iq: 5e-3, imax: 1.5, rth: 50, pmax: 2, vinmax: 35, tags: '7805 lm7805 5v', desc: 'Klasik 5 V doğrusal regülatör. Giriş en az ≈ 7 V. Kayıp = (V_in − 5)·I ısı olur: 12 V’tan 0,5 A çekerken 3,5 W → soğutucu şart. Giriş ve çıkışa 0,33 µF / 0,1 µF kondansatör önerilir. Bacaklar: IN GND OUT.' });
  linReg('l7809', { n: 'L7809 regülatör (9 V)', code: 'L7809CV', v: 9, vdo: 2, iq: 5e-3, imax: 1.5, rth: 50, pmax: 2, vinmax: 35, tags: '7809 9v', desc: '9 V doğrusal regülatör; giriş en az ≈ 11 V. Bacaklar: IN GND OUT.' });
  linReg('l7812', { n: 'L7812 regülatör (12 V)', code: 'L7812CV', v: 12, vdo: 2, iq: 5e-3, imax: 1.5, rth: 50, pmax: 2, vinmax: 35, tags: '7812 12v', desc: '12 V doğrusal regülatör; giriş en az ≈ 14 V. Bacaklar: IN GND OUT.' });
  linReg('l7905', { n: 'L7905 negatif regülatör (−5 V)', code: 'L7905CV', v: 5, neg: true, vdo: 2, iq: 3e-3, imax: 1.5, rth: 50, pmax: 2, vinmax: 35, order: ['GND', 'IN', 'OUT'], tags: '7905 negatif -5v', desc: 'Negatif −5 V regülatör: giriş GND’ye göre en az −7 V olmalı. Bacak sırası 78xx’ten farklı: GND IN OUT!' });
  linReg('l78l05', { n: '78L05 küçük regülatör (5 V 100 mA)', code: '78L05', v: 5, vdo: 1.7, iq: 3e-3, imax: 0.1, rth: 200, pmax: 0.6, vinmax: 30, pkg: 'to92', order: ['OUT', 'GND', 'IN'], tags: '78l05 to92', desc: 'TO-92 5 V regülatör, 100 mA. Bacak sırası (düz yüz önde): OUT GND IN.' });
  linReg('lm317', { n: 'LM317 ayarlı regülatör (1,25–37 V)', code: 'LM317T', adj: true, vdo: 1.8, iq: 5e-3, imax: 1.5, rth: 50, pmax: 2, vinmax: 40, order: ['ADJ', 'OUT', 'IN'], tags: 'lm317 ayarlı adjustable', desc: 'Ayarlı regülatör: OUT ile ADJ arasında daima 1,25 V tutar. OUT–ADJ arasına R1 (≈ 240 Ω), ADJ–GND arasına R2 bağlayın: V_out ≈ 1,25·(1 + R2/R1). Bacaklar: ADJ OUT IN.' });
  linReg('ams1117-33', { n: 'AMS1117-3.3 LDO (3,3 V 1 A)', code: 'AMS1117-3.3', v: 3.3, vdo: 1.1, iq: 5e-3, imax: 1, rth: 90, pmax: 1, vinmax: 15, pkg: 'sot223', order: ['GND', 'OUT', 'IN'], tags: 'ams1117 1117 3.3v ldo', desc: 'ESP32 / ESP8266 kartlarında bulunan LDO: 3,3 V, 1 A, dropout ≈ 1,1 V (5 V’tan çalışır, 3,7 V Li-ion’dan zorlanır). Bacaklar: GND OUT IN.' });
  linReg('ams1117-5', { n: 'AMS1117-5.0 LDO (5 V 1 A)', code: 'AMS1117-5.0', v: 5, vdo: 1.1, iq: 5e-3, imax: 1, rth: 90, pmax: 1, vinmax: 15, pkg: 'sot223', order: ['GND', 'OUT', 'IN'], tags: 'ams1117 5v ldo', desc: 'LDO 5 V 1 A, dropout ≈ 1,1 V.' });
  linReg('ht7333', { n: 'HT7333 düşük akımlı LDO (3,3 V)', code: 'HT7333', v: 3.3, vdo: 0.09, iq: 4e-6, imax: 0.25, rth: 200, pmax: 0.5, vinmax: 12, pkg: 'to92', order: ['GND', 'IN', 'OUT'], tags: 'ht7333 ldo pil düşük tüketim', desc: 'Çok düşük boşta akım (4 µA) ve dropout (≈ 90 mV): pille çalışan ESP / sensör devreleri için. 250 mA. Bacaklar: GND IN OUT.' });
  linReg('mcp1700', { n: 'MCP1700-3302 LDO (3,3 V)', code: 'MCP1700', v: 3.3, vdo: 0.18, iq: 1.6e-6, imax: 0.25, rth: 200, pmax: 0.5, vinmax: 6, pkg: 'to92', order: ['GND', 'IN', 'OUT'], tags: 'mcp1700 ldo 3.3', desc: '1,6 µA boşta akımlı LDO, 250 mA, giriş en fazla 6 V. Bacaklar: GND IN OUT.' });
  linReg('lm2940', { n: 'LM2940-5 LDO (5 V 1 A)', code: 'LM2940CT-5', v: 5, vdo: 0.5, iq: 10e-3, imax: 1, rth: 50, pmax: 2, vinmax: 26, tags: 'lm2940 ldo otomotiv', desc: 'Otomotiv sınıfı LDO: dropout ≈ 0,5 V, ters akü ve 60 V darbe korumalı. Bacaklar: IN GND OUT.' });

  /* ======================================================================
     DC-DC MODÜLLER (davranışsal, verim modelli)
     ====================================================================== */
  function dcdc(id, o) {
    const pins = [{ n: 'IN+', x: 0, y: 15, d: 'l' }, { n: 'IN−', x: 0, y: 45, d: 'l', g: true }, { n: 'OUT+', x: o.w || 110, y: 15, d: 'r' }, { n: 'OUT−', x: o.w || 110, y: 45, d: 'r', g: true }];
    D.def(id, Object.assign({
      cat: 'acdc', ref: 'U', w: o.w || 110, h: 60, pins, dyn: true, tags: 'dc-dc converter dönüştürücü ' + (o.boost ? 'boost yükseltici step-up' : 'buck düşürücü step-down') + ' ' + (o.tags || ''),
      p: { V: o.v0 }, ui: [{ k: 'V', l: 'Çıkış gerilimi (trimpot)', t: 'rng', u: 'V', min: o.vmin, max: o.vmax, step: 0.05, live: true }],
      label: P => fx(P.p.V, 2) + ' V',
      draw(P, L) {
        const on = P.st.on;
        return `<rect x="0" y="0" width="${o.w || 110}" height="60" rx="2" fill="${o.col}"/>` + chip(30, 18, 24, 18, o.ic, { fs: 5 }) + `<rect x="62" y="12" width="22" height="22" rx="3" fill="#333"/><circle cx="73" cy="23" r="7" fill="#555"/>` + `<rect x="12" y="40" width="12" height="14" fill="#2b5fbf"/><circle cx="18" cy="44" r="2.5" fill="#d9b44a"/>` +
          T((o.w || 110) / 2, 56, o.code, { a: 'middle', fs: 6.5, fill: '#fff', c: 'pl' }) + T(8, 12, 'IN+', { fs: 6, fill: '#fff', c: 'pl' }) + T((o.w || 110) - 8, 12, 'OUT+', { a: 'end', fs: 6, fill: '#fff', c: 'pl' }) + ledDot(95, 48, on, '#ff3a2a') +
          T((o.w || 110) - 6, 36, fx(P.p.V, 1) + 'V', { a: 'end', fs: 7.5, fill: '#ffd', c: 'pl', w: 700 });
      },
      build(P, B) {
        const st = P.st, ip = B.pin(0), im = B.pin(1), op = B.pin(2), om = B.pin(3);
        if (!o.iso) B.add({ t: 'R', a: im, b: om, G: 200 });   // ortak eksi
        const c = cvcc(B, op, om, () => { const vin = st.vin || 0; if (vin < o.uvlo) return 0; return o.boost ? Math.max(P.p.V, vin - 0.4) : Math.max(0, Math.min(P.p.V, vin - o.vdo)); }, () => st.ocp ? 0.02 : o.imax * 1.25, 0.03);
        B.add({ t: 'BI', a: ip, b: im, lag: true, s: [ip, im, op, om], f: (V, t, x) => {
          const vin = V[0] - V[1], vout = V[2] - V[3], iout = Math.max(0, -x[c.src.k]);
          if (vin < 0.5) return 0;
          return (vout * iout / o.eff + o.iq * vin) / vin;
        } });
        P._e = c;
      },
      step(P, S) {
        const st = P.st; st.vin = S.v(0) - S.v(1);
        const io = -S.el(P._e.src); st.io = io; st.on = st.vin > o.uvlo;
        if (io > o.imax * 1.2) { st.ocT = (st.ocT || 0) + S.dt; if (st.ocT > 0.05) { st.ocp = true; st.ocT = 0; } } else if (st.ocp) { st.ocT = (st.ocT || 0) + S.dt; if (st.ocT > 0.3) { st.ocp = false; st.ocT = 0; } } else st.ocT = 0;
      },
      info(P, S) {
        const vin = S.vs(0) - S.vs(1), vout = S.vs(2) - S.vs(3), iin = S.is(0), io = P.st.io || 0;
        return [['Giriş', fx(vin, 2) + ' V · ' + si(iin, 'A')], ['Çıkış', fx(vout, 3) + ' V · ' + si(io, 'A')], ['Verim', vin * iin > 0.01 ? fx(vout * io / (vin * iin) * 100, 0) + ' %' : '—'], ['Giriş aralığı', o.vinr], ['Çıkış akımı sınırı', si(o.imax, 'A')]];
      },
      warn(P, S) {
        const w = [], vin = S.vs(0) - S.vs(1);
        if (P.st.ocp) w.push('Aşırı akım koruması devrede (çıkış kısa devre veya aşırı yük).');
        if (vin > 0.5 && vin < o.uvlo) w.push('Giriş gerilimi modülün çalışması için düşük.');
        if (!o.boost && vin > 0.5 && vin < P.p.V + o.vdo) w.push('Buck dönüştürücü girişten yüksek çıkış veremez (giriş, ayar + ' + fx(o.vdo, 1) + ' V’tan büyük olmalı).');
        if (o.boost && vin > P.p.V) w.push('Boost dönüştürücü girişten düşük çıkış veremez: çıkış ≈ giriş − 0,4 V olur.');
        return w;
      }
    }, o));
  }
  dcdc('lm2596', { n: 'LM2596 buck modülü (3 A)', code: 'LM2596 DC-DC', ic: 'LM2596', col: '#1f4e9a', v0: 5, vmin: 1.25, vmax: 35, vdo: 1.5, uvlo: 4.5, imax: 3, eff: 0.85, iq: 5e-3, vinr: '4,5–40 V', tags: 'lm2596 buck step-down 3a', desc: 'Ayarlı düşürücü (buck) DC-DC modül: 4,5–40 V giriş, 1,25–35 V çıkış, 2–3 A. Verim ≈ %80–90; aynı işi 7805 ile yapmaya göre çok daha az ısınır. Çıkışı trimpot ile ayarlayın.' });
  dcdc('mp1584', { n: 'MP1584EN mini buck (3 A)', code: 'MP1584EN', ic: 'MP1584', col: '#1d1d1d', w: 90, v0: 5, vmin: 0.8, vmax: 20, vdo: 1.0, uvlo: 4.5, imax: 3, eff: 0.9, iq: 1e-3, vinr: '4,5–28 V', tags: 'mp1584 mini buck', desc: 'Küçük boyutlu buck modül: 4,5–28 V giriş, 0,8–20 V çıkış, 3 A (sürekli ≈ 2 A).' });
  dcdc('xl4015', { n: 'XL4015 buck (5 A, CC/CV)', code: 'XL4015 5A', ic: 'XL4015', col: '#1f4e9a', w: 120, v0: 12, vmin: 1.25, vmax: 36, vdo: 1.5, uvlo: 8, imax: 5, eff: 0.9, iq: 5e-3, vinr: '8–36 V', tags: 'xl4015 5a buck', desc: '5 A buck modül, giriş 8–36 V. LED sürme ve akü şarjı için akım sınırlı sürümleri vardır.' });
  dcdc('mt3608', { n: 'MT3608 boost modülü (2 A)', code: 'MT3608 STEP-UP', ic: 'MT3608', col: '#1d6b3a', boost: true, v0: 12, vmin: 5, vmax: 28, vdo: 0, uvlo: 2, imax: 1.2, eff: 0.88, iq: 2e-3, vinr: '2–24 V', tags: 'mt3608 boost step-up yükseltici', desc: 'Yükseltici (boost) modül: 2–24 V giriş, 5–28 V çıkış. Giriş akımı ≈ çıkış gücü / (verim × V_in): 3,7 V’tan 12 V 0,5 A için girişten ≈ 1,8 A çeker.' });
  dcdc('xl6009', { n: 'XL6009 boost modülü (4 A)', code: 'XL6009', ic: 'XL6009', col: '#1f4e9a', boost: true, v0: 12, vmin: 5, vmax: 35, vdo: 0, uvlo: 3, imax: 2.5, eff: 0.9, iq: 3e-3, vinr: '3–32 V', tags: 'xl6009 boost', desc: 'Boost modül: 3–32 V giriş, 5–35 V çıkış, anahtar akımı 4 A.' });

  /* ======================================================================
     AC-DC: trafo, adaptör, HLK modülleri
     ====================================================================== */
  function trafo(id, o) {
    D.def(id, Object.assign({
      cat: 'acdc', ref: 'TR', w: 100, h: 80, tags: 'transformer trafo transformatör 230v ' + o.vs + 'v', iso: [[0, 1], [2, 3]],
      pins: [{ n: 'P1 (230 V)', l: 'P1', x: 0, y: 20, d: 'l' }, { n: 'P2 (230 V)', l: 'P2', x: 0, y: 60, d: 'l' }, { n: 'S1', x: 100, y: 20, d: 'r' }, { n: 'S2', x: 100, y: 60, d: 'r' }],
      draw: () => `<rect x="14" y="4" width="72" height="72" rx="2" fill="#4a4d52"/><rect x="24" y="12" width="52" height="56" fill="#b87333"/><rect x="24" y="36" width="52" height="8" fill="#4a4d52"/>` + T(50, 28, '230V', { a: 'middle', fs: 8, fill: '#fff', c: 'pl', w: 700 }) + T(50, 58, o.vs + 'V ' + o.va + 'VA', { a: 'middle', fs: 8, fill: '#fff', c: 'pl', w: 700 }) + lead(0, 20, 14, 20) + lead(0, 60, 14, 60) + lead(86, 20, 100, 20) + lead(86, 60, 100, 60),
      build(P, B) {
        const p1 = B.pin(0), p2 = B.pin(1), s1 = B.pin(2), s2 = B.pin(3), a = B.node(), c = B.node();
        const Rs = o.vs / (o.va / o.vs) * 0.08, Rp = 230 / (o.va / 230) * 0.04;
        B.add({ t: 'R', a: p1, b: a, G: 1 / Rp }); B.add({ t: 'R', a: c, b: s1, G: 1 / Rs });
        B.add({ t: 'XF', p1: a, p2, s1: c, s2, n_: o.vs * 1.08 / 230 });
        B.add({ t: 'R', a: p1, b: p2, G: 1 / 30e3 });   // mıknatıslanma kaybı
      },
      info(P, S) { return [['Primer (anlık)', fx(S.v(0) - S.v(1), 1) + ' V'], ['Sekonder (anlık)', fx(S.v(2) - S.v(3), 2) + ' V'], ['Sekonder akımı', si(S.is(2), 'A')], ['Oran', '230 V → ' + o.vs + ' V RMS (boşta ≈ %8 yüksek)']]; },
      warn(P, S) { return Math.abs(S.is(2)) > o.va / o.vs * 1.4 ? ['Trafo anma akımını aşıyor: ısınır, gerilim düşer.'] : []; }
    }, o));
  }
  trafo('trafo-12', { n: 'Trafo 230/12 V 12 VA', vs: 12, va: 12, desc: 'Şebeke trafosu: 230 V AC → 12 V AC (RMS), 1 A. Sekonder tepe ≈ 17 V; köprü + elko ile ≈ 15–16 V DC elde edilir. Primer ile sekonder yalıtımlıdır.' });
  trafo('trafo-9', { n: 'Trafo 230/9 V 6 VA', vs: 9, va: 6, desc: 'Şebeke trafosu: 230 V → 9 V AC, 0,66 A.' });
  trafo('trafo-24', { n: 'Trafo 230/24 V 24 VA', vs: 24, va: 24, desc: 'Şebeke trafosu: 230 V → 24 V AC, 1 A.' });
  trafo('trafo-6', { n: 'Trafo 230/6 V 3 VA', vs: 6, va: 3, desc: 'Küçük trafo: 230 V → 6 V AC, 0,5 A.' });
  function acdcMod(id, o) {
    D.def(id, Object.assign({
      cat: 'acdc', ref: 'PS', w: o.w || 90, h: 60, dyn: true, iso: [[0, 1], [2, 3]], tags: 'ac-dc smps adaptör güç modülü hi-link ' + (o.tags || ''),
      pins: [{ n: 'AC L', x: 0, y: 15, d: 'l' }, { n: 'AC N', x: 0, y: 45, d: 'l' }, { n: '+Vo', x: o.w || 90, y: 15, d: 'r' }, { n: '−Vo', x: o.w || 90, y: 45, d: 'r', g: true }],
      draw(P) { return (o.drawBody ? o.drawBody(P) : `<rect x="0" y="0" width="${o.w || 90}" height="60" rx="3" fill="${o.col || '#1d1d1d'}"/>` + T((o.w || 90) / 2, 26, o.code, { a: 'middle', fs: 8, fill: '#fff', c: 'pttl', w: 700 }) + T((o.w || 90) / 2, 38, o.vo + 'V ' + si(o.io, 'A'), { a: 'middle', fs: 7, fill: '#ccc', c: 'pl' })) + T(6, 12, 'AC', { fs: 6, fill: '#f99', c: 'pl' }) + ledDot((o.w || 90) - 10, 52, P.st.on, '#39d353'); },
      build(P, B) {
        const st = P.st, L = B.pin(0), N = B.pin(1);
        const c = cvcc(B, B.pin(2), B.pin(3), () => st.on ? o.vo * (st.ocp ? 0 : 1) : 0, () => o.io * 1.3, 0.05);
        B.add({ t: 'BI', a: L, b: N, lag: true, s: [L, N], f: (V, t, x) => { const pin = (st.on ? o.vo * Math.max(0, -x[c.src.k]) / 0.8 : 0) + 0.15; const vr = Math.max(st.vrms || 230, 50); return V[0] - V[1] > -1e9 ? (V[0] - V[1]) * pin / (vr * vr) : 0; } });
        P._e = c;
      },
      step(P, S) {
        const st = P.st, v = Math.abs(S.v(0) - S.v(1));
        st.pk = Math.max(v, (st.pk || 0) * Math.exp(-S.dt / 0.05)); st.vrms = st.pk / Math.SQRT2; st.on = st.vrms > o.vacmin;
        const io = -S.el(P._e.src); st.io = io;
        if (io > o.io * 1.25) { st.ocT = (st.ocT || 0) + S.dt; if (st.ocT > 0.05) st.ocp = true; } else if (st.ocp) { st.ocT += S.dt; if (st.ocT > 0.5) { st.ocp = false; st.ocT = 0; } } else st.ocT = 0;
      },
      info(P, S) { return [['AC giriş (RMS, tahmini)', fx(P.st.vrms || 0, 0) + ' V'], ['DC çıkış', fx(S.vs(2) - S.vs(3), 2) + ' V · ' + si(P.st.io || 0, 'A')], ['Anma', o.vo + ' V · ' + si(o.io, 'A') + ' · ' + fx(o.vo * o.io, 1) + ' W'], ['Yalıtım', 'AC ve DC tarafı galvanik yalıtımlı']]; },
      warn(P, S) { const w = []; if (P.st.ocp) w.push('Aşırı yük: güç kaynağı korumaya geçti (hiccup).'); if ((P.st.vrms || 0) < o.vacmin && (P.st.pk || 0) > 1) w.push('AC giriş gerilimi bu modül için düşük.'); return w; }
    }, o));
  }
  acdcMod('hlk-pm01', { n: 'HLK-PM01 AC-DC 5 V 3 W', code: 'HLK-PM01', vo: 5, io: 0.6, vacmin: 85, col: '#1d1d1d', tags: 'hlk-pm01 hi-link 5v', desc: 'Hi-Link 230 V AC → 5 V DC 600 mA kapalı modül. Akıllı priz / röle kartlarında ESP beslemek için. Girişe sigorta (≈ 0,5 A) ve varistör ekleyin.' });
  acdcMod('hlk-pm03', { n: 'HLK-PM03 AC-DC 3,3 V 3 W', code: 'HLK-PM03', vo: 3.3, io: 0.9, vacmin: 85, col: '#1d1d1d', tags: 'hlk-pm03 3.3v', desc: 'Hi-Link 230 V AC → 3,3 V DC 900 mA.' });
  acdcMod('hlk-pm12', { n: 'HLK-PM12 AC-DC 12 V 3 W', code: 'HLK-PM12', vo: 12, io: 0.25, vacmin: 85, col: '#1d1d1d', tags: 'hlk-pm12 12v', desc: 'Hi-Link 230 V AC → 12 V DC 250 mA.' });
  acdcMod('hlk-5m05', { n: 'HLK-5M05 AC-DC 5 V 5 W', code: 'HLK-5M05', vo: 5, io: 1, vacmin: 85, col: '#1d1d1d', tags: 'hlk-5m05 5v 1a', desc: 'Hi-Link 230 V AC → 5 V DC 1 A.' });
  acdcMod('adaptor-12v', { n: 'Priz adaptörü 12 V 2 A', code: 'ADAPTÖR', vo: 12, io: 2, vacmin: 90, w: 100, col: '#2b2b2b', tags: 'adapter adaptör 12v 2a jack barrel', desc: 'Prize takılan 12 V 2 A anahtarlamalı adaptör (5,5×2,1 mm jak). LED şerit, motor ve 12 V röleler için.' });
  acdcMod('adaptor-5v', { n: 'Telefon şarj adaptörü 5 V 2 A', code: 'USB ŞARJ', vo: 5, io: 2, vacmin: 90, col: '#f2f2f2', tags: 'charger usb 5v 2a şarj adaptörü', desc: 'USB çıkışlı 5 V 2 A şarj adaptörü.', drawBody: P => `<rect x="0" y="0" width="90" height="60" rx="8" fill="#eceae4" stroke="#bbb"/><rect x="62" y="22" width="18" height="16" fill="#555"/>` + T(34, 30, '5V 2A', { a: 'middle', fs: 9, fill: '#333', c: 'pttl', w: 700 }) });
  acdcMod('meanwell-24', { n: 'Mean Well LRS-50-24 (24 V 2,2 A)', code: 'LRS-50-24', vo: 24, io: 2.2, vacmin: 85, w: 120, col: '#9aa0a6', tags: 'meanwell smps 24v', desc: 'Kasalı anahtarlamalı güç kaynağı 24 V 2,2 A (50 W). CNC, step motor sürücüleri ve LED için.' });

  /* ---------------- Weko 12V 3A SMPS Metal Kasa Adaptör ---------------- */
  D.def('smps-12v-3a', {
    n: 'Weko 12V 3A Metal Kasa Adaptör (SMPS)',
    cat: 'guc',
    ref: 'PS',
    w: 140,
    h: 84,
    dyn: true,
    iso: [[0, 1, 2], [3, 4]],
    tags: 'weko smps 12v 3a wk-20420 metal kasa adaptor adaptör trafo guc güç supply regüle klemens delikli',
    desc: 'Weko WK-20420 endüstriyel metal delikli kafes kasa 12 V 3 A (36 W) anahtarlamalı güç kaynağı. 220 V AC şebeke girişi (L, N, Toprak), 12 V DC regüle çıkış (-V, +V). Gerilim ayar trimpotu (V ADJ) ile 10,8 - 13,2 V arası hassas ayar yapılabilir. Kısa devre ve aşırı yük korumalı.',
    pins: [
      { n: 'L (AC Faz 220V - Klemens)', l: 'L', x: 18, y: 70, d: 'b' },
      { n: 'N (AC Nötr 220V - Klemens)', l: 'N', x: 38, y: 70, d: 'b' },
      { n: 'PE / ⏚ (Toprak / Şasi Klemens)', l: '⏚', x: 58, y: 70, d: 'b' },
      { n: '-V (COM / GND 0V - Klemens)', l: '-V', x: 78, y: 70, d: 'b', g: true },
      { n: '+V (+12V DC Çıkış - Klemens)', l: '+V', x: 98, y: 70, d: 'b' }
    ],
    p: { V: 12.0, Imax: 3.0, trim: 0 },
    ui: [
      { k: 'trim', l: 'V ADJ Gerilim Ayarı (Trimpot)', t: 'rng', u: '%', min: -10, max: 10, step: 0.5, live: true },
      { k: 'Imax', l: 'Akım Sınırı (Kapasite)', t: 'sel', o: [[3.0, '3.0 A (36 W) - Nominal'], [2.0, '2.0 A (24 W)'], [4.0, '4.0 A (48 W)'], [5.0, '5.0 A (60 W)']] }
    ],
    label: P => fx((P.p.V || 12.0) * (1 + (P.p.trim || 0) / 100), 2) + ' V / ' + fx(P.p.Imax || 3.0, 1) + ' A',
    draw(P, L) {
      const st = P.st || {};
      const isOk = st.on && !st.ocp;
      const isOcp = !!st.ocp;
      const vOut = (L && typeof L.v === 'function') ? L.v(4) - L.v(3) : 0;
      const targetV = (P.p.V || 12.0) * (1 + (P.p.trim || 0) / 100);
      const dispV = (L && typeof L.v === 'function' && st.on) ? fx(vOut, 1) + 'V' : fx(targetV, 1) + 'V';
      const ledCol = isOcp ? '#ef4444' : (isOk ? '#22c55e' : '#14532d');
      const ledGlow = isOk ? '<circle cx="114" cy="67" r="4.5" fill="#4ade80" opacity="0.38"/>' : (isOcp ? '<circle cx="114" cy="67" r="4.5" fill="#f87171" opacity="0.4"/>' : '');

      let holes = '';
      for (let y = 10; y <= 48; y += 7) {
        const rowOffset = ((y - 10) / 7 % 2 === 0) ? 0 : 5;
        for (let x = 12 + rowOffset; x <= 126; x += 10) {
          if (x >= 28 && x <= 110 && y >= 14 && y <= 44) continue;
          holes += `<circle cx="${x}" cy="${y}" r="2" fill="#1b1f24"/>`;
        }
      }

      const screwXs = [18, 38, 58, 78, 98];
      let screwsSvg = '';
      screwXs.forEach(sx => {
        screwsSvg += `<rect x="${sx - 6}" y="61" width="12" height="12" rx="1" fill="#b0b7c2" stroke="#64748b" stroke-width="0.5"/>` +
          `<circle cx="${sx}" cy="67" r="4.2" fill="#e2e8f0" stroke="#64748b" stroke-width="0.8"/>` +
          `<line x1="${sx - 2.5}" y1="67" x2="${sx + 2.5}" y2="67" stroke="#334155" stroke-width="1.2"/>` +
          `<line x1="${sx}" y1="64.5" x2="${sx}" y2="69.5" stroke="#334155" stroke-width="1.2"/>`;
      });

      return (
        `<rect x="2" y="2" width="136" height="80" rx="3" fill="#cbd2dc" stroke="#8c95a3" stroke-width="1.2"/>` +
        `<circle cx="5" cy="5" r="2" fill="#8892a0"/><circle cx="135" cy="5" r="2" fill="#8892a0"/>` +
        `<circle cx="5" cy="79" r="2" fill="#8892a0"/><circle cx="135" cy="79" r="2" fill="#8892a0"/>` +
        `<rect x="6" y="6" width="128" height="46" rx="2" fill="#2d333b" stroke="#7a8492" stroke-width="0.8"/>` +
        `<circle cx="20" cy="27" r="9.5" fill="#181a1d"/><circle cx="20" cy="27" r="8" fill="#374151"/>` +
        `<line x1="17" y1="23" x2="23" y2="31" stroke="#6b7280" stroke-width="1.1"/><line x1="17" y1="31" x2="23" y2="23" stroke="#6b7280" stroke-width="1.1"/>` +
        `<rect x="54" y="14" width="28" height="30" rx="2" fill="#181a1d"/>` +
        `<rect x="58" y="17" width="20" height="24" rx="1" fill="#eab308"/>` +
        `<rect x="61" y="20" width="14" height="18" fill="#ca8a04"/>` +
        `<circle cx="116" cy="28" r="9" fill="#1f242d"/><circle cx="116" cy="28" r="4.5" fill="#2d333b"/>` +
        `<circle cx="116" cy="28" r="8" fill="none" stroke="#b45309" stroke-width="2.5" stroke-dasharray="3,1.5"/>` +
        `<rect x="88" y="10" width="18" height="38" rx="1" fill="#9ca3af"/>` +
        `<line x1="92" y1="12" x2="92" y2="46" stroke="#6b7280"/><line x1="96" y1="12" x2="96" y2="46" stroke="#6b7280"/><line x1="100" y1="12" x2="100" y2="46" stroke="#6b7280"/>` +
        holes +
        `<rect x="30" y="14" width="76" height="30" rx="2" fill="#0f172a" stroke="#475569" stroke-width="0.8"/>` +
        `<rect x="30" y="14" width="76" height="8" rx="2" fill="#1e293b"/>` +
        T(68, 20.5, 'WEKO', { a: 'middle', fs: 7.5, fill: '#ffffff', c: 'pttl', w: 700 }) +
        T(68, 27.5, 'WK-20420 · 12V 3A (36W)', { a: 'middle', fs: 5.2, fill: '#38bdf8', c: 'pl', w: 700 }) +
        T(68, 34, 'IN: 100-240V~ · OUT: 12V ⎓ 3A', { a: 'middle', fs: 4.2, fill: '#94a3b8', c: 'pl' }) +
        T(68, 40.5, 'CE RoHS ⚡ V ADJ: ±10%', { a: 'middle', fs: 4, fill: '#fbbf24', c: 'pl' }) +
        `<rect x="8" y="54" width="100" height="24" rx="2" fill="#181a1e"/>` +
        `<rect x="27" y="54" width="2" height="24" fill="#2c3138"/>` +
        `<rect x="47" y="54" width="2" height="24" fill="#2c3138"/>` +
        `<rect x="67" y="54" width="2" height="24" fill="#2c3138"/>` +
        `<rect x="87" y="54" width="2" height="24" fill="#2c3138"/>` +
        T(18, 59, 'L', { a: 'middle', fs: 5.5, fill: '#f87171', c: 'pl', w: 700 }) +
        T(38, 59, 'N', { a: 'middle', fs: 5.5, fill: '#60a5fa', c: 'pl', w: 700 }) +
        T(58, 59, '⏚', { a: 'middle', fs: 6.5, fill: '#4ade80', c: 'pl', w: 700 }) +
        T(78, 59, '-V', { a: 'middle', fs: 5.5, fill: '#cbd5e1', c: 'pl', w: 700 }) +
        T(98, 59, '+V', { a: 'middle', fs: 5.5, fill: '#f97316', c: 'pl', w: 700 }) +
        screwsSvg +
        `<rect x="8" y="54" width="100" height="24" rx="2" fill="#38bdf8" opacity="0.18" stroke="#38bdf8" stroke-width="0.5"/>` +
        `<rect x="122" y="60" width="12" height="14" rx="1" fill="#1d4ed8" stroke="#1e40af"/>` +
        `<circle cx="128" cy="67" r="3.2" fill="#eab308" stroke="#ca8a04"/>` +
        `<line x1="126" y1="67" x2="130" y2="67" stroke="#713f12" stroke-width="1"/>` +
        T(128, 57, 'V ADJ', { a: 'middle', fs: 4.2, fill: '#94a3b8', c: 'pl', w: 700 }) +
        ledGlow +
        `<circle cx="114" cy="67" r="2.8" fill="${ledCol}"/>` +
        T(114, 57, 'DC OK', { a: 'middle', fs: 4.2, fill: isOk ? '#86efac' : (isOcp ? '#fca5a5' : '#64748b'), c: 'pl', w: 700 }) +
        `<rect x="110" y="75" width="26" height="8" rx="1.5" fill="#090d16"/>` +
        `<text x="123" y="81" font-size="4.5" fill="${isOcp ? '#f87171' : (isOk ? '#4ade80' : '#64748b')}" font-family="monospace" font-weight="bold" text-anchor="middle">${isOcp ? 'OCP' : dispV}</text>`
      );
    },
    build(P, B) {
      const st = P.st;
      const L = B.pin(0), N = B.pin(1), PE = B.pin(2), neg = B.pin(3), pos = B.pin(4);

      const getTargetV = () => {
        if (!st.on || st.ocp) return 0;
        const baseV = P.p.V != null ? P.p.V : 12.0;
        const trim = P.p.trim != null ? P.p.trim : 0;
        return baseV * (1 + trim / 100);
      };
      const getIlim = () => (P.p.Imax || 3.0) * 1.25;

      const c = cvcc(B, pos, neg, getTargetV, getIlim, 0.03);
      P._e = c;

      B.add({
        t: 'BI', a: L, b: N, lag: true, s: [L, N],
        f: (V, t, x) => {
          const vSec = getTargetV();
          const iSec = Math.max(0, -x[c.src.k]);
          const pOut = vSec * iSec;
          const eff = 0.84;
          const pin = (st.on ? pOut / eff : 0) + 0.35;
          const vr = Math.max(st.vrms || 220, 60);
          return V[0] - V[1] > -1e9 ? (V[0] - V[1]) * pin / (vr * vr) : 0;
        }
      });

      B.add({ t: 'R', a: PE, b: neg, r: 1e7 });
    },
    step(P, S) {
      const st = P.st;
      const v = Math.abs(S.v(0) - S.v(1));
      st.pk = Math.max(v, (st.pk || 0) * Math.exp(-S.dt / 0.05));
      st.vrms = st.pk / Math.SQRT2;
      st.on = st.vrms > 85 || v > 100;

      const io = -S.el(P._e.src);
      st.io = io;
      const imax = P.p.Imax || 3.0;

      if (io > imax * 1.2) {
        st.ocT = (st.ocT || 0) + S.dt;
        if (st.ocT > 0.04) st.ocp = true;
      } else if (st.ocp) {
        st.ocT += S.dt;
        if (st.ocT > 0.6) {
          st.ocp = false;
          st.ocT = 0;
        }
      } else {
        st.ocT = 0;
      }
    },
    info(P, S) {
      const vout = S.vs(4) - S.vs(3);
      const iout = P.st.io || 0;
      const targetV = (P.p.V || 12.0) * (1 + (P.p.trim || 0) / 100);
      return [
        ['AC Giriş (L-N)', fx(P.st.vrms || 0, 0) + ' V (RMS) · 50/60 Hz'],
        ['DC Çıkış Gerilimi', fx(vout, 2) + ' V (Ayar: ' + fx(targetV, 2) + ' V)'],
        ['V ADJ Trimpot', (P.p.trim >= 0 ? '+' : '') + fx(P.p.trim || 0, 1) + '%'],
        ['Yük Akımı', fx(Math.abs(iout), 2) + ' A / ' + fx(P.p.Imax || 3.0, 1) + ' A maks'],
        ['Çıkış Gücü', fx(Math.max(0, vout * iout), 1) + ' W (Maks 36 W)'],
        ['Koruma Durumu', P.st.ocp ? 'AŞIRI YÜK / KISA DEVRE KORUMASI (Hiccup)' : (P.st.on ? 'Normal (DC OK)' : 'Kapalı / Şebeke Yok')],
        ['Yalıtım', 'Primer (AC) ile Sekonder (DC) galvanik yalıtımlı']
      ];
    },
    warn(P, S) {
      const w = [];
      if (P.st.ocp) w.push('Weko 12V 3A aşırı yük / kısa devre tespit etti: Hiccup koruma modunda!');
      if ((P.st.vrms || 0) < 85 && (P.st.pk || 0) > 2) w.push('AC şebeke gerilimi çok düşük (en az 85 V RMS gereklidir).');
      return w;
    }
  });

  /* ======================================================================
     YÜKSELTEÇLER, KARŞILAŞTIRICILAR, ADC
     ====================================================================== */
  const DIP8 = ['1', '2', '3', '4', '5', '6', '7', '8'];
  function dip8Draw(code, labels) {
    let s = `<rect x="10" y="4" width="60" height="52" rx="2" fill="#1d1d1d"/><path d="M10 26a4 4 0 0 1 0 8" fill="#444"/>` + T(42, 33, code, { a: 'middle', fs: 7, fill: '#ddd', c: 'pl', w: 700 });
    labels.forEach((l, i) => { const left = i < 4, y = left ? 10 + i * 13.3 : 10 + (7 - i) * 13.3; s += T(left ? 14 : 66, y + 4, l, { fs: 5.5, fill: '#999', c: 'pl', a: left ? 'start' : 'end' }); s += left ? lead(0, y, 10, y) : lead(70, y, 80, y); });
    return s;
  }
  const dip8Pins = names => names.map((n, i) => ({ n, l: n.split(' ')[0], x: i < 4 ? 0 : 80, y: i < 4 ? 10 + i * 13.3 : 10 + (7 - i) * 13.3, d: i < 4 ? 'l' : 'r', g: /^GND|^V−/.test(n) && false }));
  function opamp(B, P, o, out, inn, inp, vp, vn) {
    return B.add({ t: 'BV', a: out, b: vn, r: o.rout || 30, s: [inp, inn, vp, vn], f: V => {
      const lo = V[3] + o.hdl, hi = V[2] - o.hdh;
      if (hi <= lo) return 0;
      const mid = (lo + hi) / 2, h = (hi - lo) / 2;
      return mid - V[3] + h * Math.tanh(o.A * (V[0] - V[1] + (o.vos || 0)) / h);
    } });
  }
  function opDef(id, o) {
    const names = o.dual ? ['1OUT', '1IN− (eviren)', '1IN+ (evirmeyen)', o.gndName || 'V−/GND', '2IN+', '2IN−', '2OUT', 'V+'] : ['NULL1', 'IN− (eviren)', 'IN+ (evirmeyen)', 'V−', 'NULL2', 'OUT', 'V+', 'NC'];
    D.def(id, Object.assign({
      cat: 'amp', ref: 'U', w: 80, h: 60, tags: 'op-amp opamp işlemsel yükselteç ' + (o.tags || ''),
      pins: dip8Pins(names),
      draw: () => dip8Draw(o.code, names.map(n => n.split(' ')[0])),
      build(P, B) {
        const p = i => B.pin(i);
        if (o.dual) {
          const vp = p(7), vn = p(3);
          if (o.comp) {
            [[0, 1, 2], [6, 5, 4]].forEach(([ou, inn, inp]) => {
              const g = B.node();
              B.add({ t: 'BV', a: g, b: vn, r: 10, s: [p(inp), p(inn)], f: V => 2.5 + 2.5 * Math.tanh(2000 * (V[1] - V[0])) });
              B.add({ t: 'M', d: p(ou), g, s: vn, pol: 1, vth: 1, kp: 0.05, lam: 0 });
            });
          } else { opamp(B, P, o, p(0), p(1), p(2), vp, vn); opamp(B, P, o, p(6), p(5), p(4), vp, vn); }
          B.add({ t: 'R', a: vp, b: vn, G: o.iq / 5 });
        } else {
          opamp(B, P, o, p(5), p(1), p(2), p(6), p(3)); B.add({ t: 'R', a: p(6), b: p(3), G: o.iq / 15 });
        }
      },
      info(P, S) {
        if (o.dual) return [['Besleme', fx(S.vs(7) - S.vs(3), 2) + ' V'], ['1OUT', fx(S.vs(0) - S.vs(3), 3) + ' V (giriş farkı ' + si(S.vs(2) - S.vs(1), 'V') + ')'], ['2OUT', fx(S.vs(6) - S.vs(3), 3) + ' V']];
        return [['Besleme', fx(S.vs(6) - S.vs(3), 2) + ' V'], ['OUT', fx(S.vs(5), 3) + ' V'], ['Giriş farkı', si(S.vs(2) - S.vs(1), 'V')]];
      },
      warn(P, S) { const vs = o.dual ? S.vs(7) - S.vs(3) : S.vs(6) - S.vs(3); return vs > o.vsmax ? [`Besleme sınırı aşıldı (${o.vsmax} V).`] : vs > 0.5 && vs < o.vsmin ? [`Besleme düşük (en az ${o.vsmin} V).`] : []; }
    }, o));
  }
  opDef('lm358', { n: 'LM358 çift op-amp', code: 'LM358', dual: true, A: 1e5, hdl: 0.02, hdh: 1.5, iq: 0.7e-3, vsmin: 3, vsmax: 32, tags: 'lm358 tek besleme', desc: 'Tek beslemeyle çalışan çift op-amp (3–32 V). Çıkış 0 V’a kadar iner, ama V+’ya ≈ 1,5 V yaklaşabilir. Sensör sinyali yükseltme, karşılaştırıcı.' });
  opDef('tl072', { n: 'TL072 çift op-amp (JFET)', code: 'TL072', dual: true, A: 2e5, hdl: 1.5, hdh: 1.5, iq: 2.8e-3, vsmin: 7, vsmax: 36, gndName: 'V−', tags: 'tl072 jfet ses', desc: 'Düşük gürültülü JFET girişli çift op-amp; ses devreleri. Çift besleme (±5…±15 V) ister, çıkış raylara ≈ 1,5 V yaklaşır.' });
  opDef('mcp6002', { n: 'MCP6002 çift op-amp (rail-to-rail)', code: 'MCP6002', dual: true, A: 1e5, hdl: 0.025, hdh: 0.025, iq: 0.2e-3, vsmin: 1.8, vsmax: 6, tags: 'mcp6002 rail to rail 3.3v', desc: 'Raydan raya giriş/çıkış, 1,8–6 V: 3,3 V mikrodenetleyici ADC’sine sinyal hazırlamak için ideal.' });
  opDef('lm741', { n: 'LM741 op-amp', code: 'UA741', A: 2e5, hdl: 2, hdh: 2, iq: 1.7e-3, vsmin: 10, vsmax: 36, tags: 'lm741 ua741 klasik', desc: 'Klasik tekli op-amp (ders kitabı). Çift besleme ±12…±15 V; çıkış raylara ≈ 2 V yaklaşabilir. Bacaklar: 2 IN−, 3 IN+, 4 V−, 6 OUT, 7 V+.' });
  opDef('lm393', { n: 'LM393 çift karşılaştırıcı', code: 'LM393', dual: true, comp: true, iq: 0.4e-3, vsmin: 2, vsmax: 36, A: 1e5, hdl: 0, hdh: 0, tags: 'lm393 comparator karşılaştırıcı açık kolektör', desc: 'Çift karşılaştırıcı, açık kolektör çıkış: çıkışa pull-up direnci (ör. 10 kΩ) gerekir. IN+ > IN− iken çıkış yüksek empedans (pull-up ile HIGH), aksi hâlde LOW. Sensör modüllerindeki DO çıkışları bununla yapılır.' });

  /* ---- LM386 ve PAM8403 Ses Yükselteçleri ---- */
  D.def('lm386', {
    n: 'LM386 ses yükselteç modülü', cat: 'amp', w: 100, h: 70, ref: 'U',
    tags: 'lm386 ses amplifikatör hoparlör amfi audio gain pot',
    desc: 'Klasik LM386 ses güç yükselteci modülü. Döner potansiyometre ile ses seviyesi ayarlanır, 3.5mm jak veya pin girişinden gelen ses sinyalini hoparlör seviyesine yükseltir (4–12 V besleme).',
    pins: [
      { n: 'IN', x: 0, y: 18, d: 'l' },
      { n: 'GND', x: 0, y: 35, d: 'l', g: true },
      { n: 'VCC', x: 0, y: 52, d: 'l' },
      { n: 'SPK+', x: 100, y: 25, d: 'r' },
      { n: 'SPK−', x: 100, y: 45, d: 'r', g: true }
    ],
    p: { vol: 70 },
    ui: [{ k: 'vol', l: 'Ses Seviyesi', t: 'rng', u: '%', min: 0, max: 100, step: 1, live: true }],
    draw(P) { return board(P, { fill: '#154888', title: 'LM386', sub: 'AMP ' + P.p.vol + '%', tx: 50, ty: 28 }); },
    build(P, B) {
      const inn = B.pin(0), gnd = B.pin(1), vcc = B.pin(2), spkP = B.pin(3), spkM = B.pin(4);
      power(B, P, vcc, gnd, { I: 4e-3, vmin: 4, vmax: 12 });
      B.add({ t: 'BV', a: spkP, b: spkM, r: 8, s: [inn, gnd, vcc, gnd], f: V => {
        const sup = V[2] - V[3];
        if (sup < 3.5) return 0;
        const gain = 20 + (P.p.vol / 100) * 180;
        const vin = V[0] - V[1];
        const maxOut = sup * 0.42;
        return maxOut * Math.tanh((gain * vin) / maxOut);
      }});
    },
    step(P, S) { powerStep(P, S, 2, 1, { vmin: 4, vmax: 12, vabs: 15 }); },
    info(P, S) { return [['Besleme', fx(S.vs(2) - S.vs(1), 2) + ' V'], ['Hoparlör Çıkış', fx(S.vs(3) - S.vs(4), 3) + ' V']]; }
  });

  D.def('pam8403', {
    n: 'PAM8403 mini stereo dijital amfi (2x3W)', cat: 'amp', w: 100, h: 70, ref: 'U',
    tags: 'pam8403 dijital stereo amfi class d ses hoparlör audio',
    desc: 'Mini 5 V D-sınıfı stereo dijital ses yükselteç modülü (2x 3 W @ 4 Ω). Döner ayar topuzuyla ses kontrol edilir. Yüksek verimli (%90), soğutucu gerektirmez.',
    pins: [
      { n: 'IN_L', x: 0, y: 16, d: 'l' },
      { n: 'GND', x: 0, y: 35, d: 'l', g: true },
      { n: 'IN_R', x: 0, y: 54, d: 'l' },
      { n: '5V', x: 50, y: 0, d: 't' },
      { n: 'L+', x: 100, y: 16, d: 'r' },
      { n: 'L−', x: 100, y: 28, d: 'r' },
      { n: 'R+', x: 100, y: 42, d: 'r' },
      { n: 'R−', x: 100, y: 54, d: 'r' }
    ],
    p: { vol: 80 },
    ui: [{ k: 'vol', l: 'Ses Seviyesi', t: 'rng', u: '%', min: 0, max: 100, step: 1, live: true }],
    draw(P) { return board(P, { fill: '#941b1b', title: 'PAM8403', sub: '2x3W ' + P.p.vol + '%', tx: 50, ty: 35 }); },
    build(P, B) {
      const inl = B.pin(0), gnd = B.pin(1), inr = B.pin(2), vcc = B.pin(3);
      const lp = B.pin(4), lm = B.pin(5), rp = B.pin(6), rm = B.pin(7);
      power(B, P, vcc, gnd, { I: 8e-3, vmin: 2.8, vmax: 5.5 });
      const gain = (P.p.vol / 100) * 24;
      B.add({ t: 'BV', a: lp, b: lm, r: 4, s: [inl, gnd, vcc, gnd], f: V => (V[2] - V[3] > 2.5) ? 2.0 * Math.tanh(gain * (V[0] - V[1]) / 2.0) : 0 });
      B.add({ t: 'BV', a: rp, b: rm, r: 4, s: [inr, gnd, vcc, gnd], f: V => (V[2] - V[3] > 2.5) ? 2.0 * Math.tanh(gain * (V[0] - V[1]) / 2.0) : 0 });
    },
    step(P, S) { powerStep(P, S, 3, 1, { vmin: 2.8, vmax: 5.5, vabs: 6 }); },
    info(P, S) { return [['Besleme', fx(S.vs(3) - S.vs(1), 2) + ' V'], ['Sol Çıkış', fx(S.vs(4) - S.vs(5), 2) + ' V'], ['Sağ Çıkış', fx(S.vs(6) - S.vs(7), 2) + ' V']]; }
  });

  /* ---- HX711 ve yük hücresi ---- */
  D.def('hx711', {
    n: 'HX711 yük hücresi yükselteci (24 bit ADC)', cat: 'amp', ref: 'U', w: 120, h: 80, dyn: true, tags: 'hx711 load cell tartı terazi 24bit adc amplifikatör',
    desc: 'Yük hücresi (köprü) için 24 bit ADC + PGA (kazanç 128/64). E+/E− köprüyü besler (≈ 4,3 V @ 5 V), A+/A− köprü çıkışını okur. DT ve SCK mikrodenetleyicinin herhangi iki dijital pinine bağlanır. VCC 2,6–5,5 V.',
    pins: side(['E+', 'E−', 'A−', 'A+', 'B−', 'B+'], 'l', 120, 80, 10, 12).concat(side(['GND', 'DT', 'SCK', 'VCC'], 'r', 120, 80, 10, 20)).map(p => (p.n === 'GND' && (p.g = true), p)),
    p: { gain: 128 }, ui: [{ k: 'gain', l: 'PGA kazancı (A kanalı)', t: 'sel', o: [[128, '128 (±20 mV)'], [64, '64 (±40 mV)']] }],
    bus: [7, 8],
    draw(P) { return board(P, { fill: '#b8262c', title: 'HX711', sub: '24-bit ADC', fs: 6.5, tx: 62, ty: 36, inner: chip(48, 46, 30, 18, 'HX711') }) + ledDot(100, 70, P.st.ok, '#ff3a2a'); },
    build(P, B) {
      const st = P.st, gnd = B.pin(6), vcc = B.pin(9), ep = B.pin(0), em = B.pin(1);
      power(B, P, vcc, gnd, { I: 1.5e-3, vmin: 2.6 });
      B.add({ t: 'BV', a: ep, b: gnd, r: 2, s: [vcc, gnd], f: V => Math.max(0, smin(4.3, V[0] - V[1] - 0.2, 0.05)) });
      B.add({ t: 'R', a: em, b: gnd, G: 5 });
      [2, 3, 4, 5].forEach(i => B.add({ t: 'R', a: B.pin(i), b: gnd, G: 1e-8 }));
    },
    step(P, S) {
      const st = P.st; powerStep(P, S, 9, 6, { vmin: 2.6, vmax: 5.5, vabs: 6 });
      st.avdd = S.v(0) - S.v(6); st.vd = S.v(3) - S.v(2);
      const fs = 0.5 * Math.max(st.avdd, 0.1) / P.p.gain;
      st.raw = st.ok ? Math.round(Math.max(-1, Math.min(1, st.vd / fs)) * 8388607) : null;
    },
    read(P) {
      const st = P.st; if (!st.ok || st.raw == null) return 'çalışmıyor (besleme yok)';
      let s = 'ham = ' + st.raw.toLocaleString('tr-TR');
      const lc = P._lc;   // bağlı yük hücresi (editör bulur)
      if (lc) s += ' → ≈ ' + fx(st.vd / (st.avdd * lc.p.S / 1000) * lc.p.cap, 2) + ' kg';
      return s;
    },
    info(P, S) { const st = P.st; return [['E+ (köprü beslemesi)', fx(S.vs(0) - S.vs(6), 3) + ' V'], ['Diferansiyel giriş A+ − A−', si(st.vd || 0, 'V', 3)], ['ADC ham değeri', st.raw == null ? '—' : st.raw.toLocaleString('tr-TR') + ' / ±8 388 607'], ['Okuma', LIB.hx711.read(P)]]; },
    warn(P) { const w = powerWarn(P, { vmin: 2.6, vmax: 5.5, vabs: 6 }, 'HX711'); if (P.st.ok && P.st.raw != null && Math.abs(P.st.raw) >= 8388607) w.push('ADC doydu: köprü çıkışı PGA aralığını aşıyor (kablo sırası veya kazanç).'); return w; }
  });
  D.def('yuk-hucresi', {
    n: 'Yük hücresi (load cell, tam köprü)', cat: 'sensor', ref: 'LC', w: 140, h: 50, dyn: true, tags: 'load cell yük hücresi tartı kg strain gauge',
    desc: 'Bar tipi yük hücresi: 4 telli tam Wheatstone köprüsü (1 kΩ). Kırmızı E+, siyah E−, yeşil A+, beyaz A−. Çıkış = besleme × hassasiyet (mV/V) × yük / kapasite: 5 kg, 1 mV/V, 4,3 V beslemede tam yükte 4,3 mV.',
    pins: [{ n: 'E+ (kırmızı)', l: 'E+', x: 0, y: 5, d: 'l' }, { n: 'E− (siyah)', l: 'E−', x: 0, y: 18, d: 'l' }, { n: 'A+ (yeşil)', l: 'A+', x: 0, y: 31, d: 'l' }, { n: 'A− (beyaz)', l: 'A−', x: 0, y: 44, d: 'l' }],
    p: { W: 1, cap: 5, S: 1 }, ui: [{ k: 'W', l: 'Uygulanan yük', t: 'rng', u: 'kg', min: 0, max: 200, step: 0.01, live: true }, { k: 'cap', l: 'Kapasite', t: 'sel', o: [1, 5, 10, 20, 50, 100, 200].map(v => [v, v + ' kg']) }, { k: 'S', l: 'Hassasiyet', t: 'sel', o: [[1, '1,0 mV/V'], [2, '2,0 mV/V']] }],
    label: P => P.p.cap + ' kg',
    draw(P) {
      const def = Math.min(1, P.p.W / P.p.cap) * 4;
      return `<path d="M24 14h108v22H24z" fill="#c9cdd2" stroke="#8a8f95" transform="translate(0 ${def / 2})"/><circle cx="60" cy="25" r="5" fill="#8a8f95"/><circle cx="96" cy="25" r="5" fill="#8a8f95"/><rect x="72" y="18" width="12" height="14" fill="#e8d47a"/>` +
        `<path d="M0 5h24M0 18h24M0 31h24M0 44h24" stroke-width="2.4" stroke="#c43f2f"/><path d="M0 18h24" stroke-width="2.4" stroke="#111"/><path d="M0 31h24" stroke-width="2.4" stroke="#2e9a3c"/><path d="M0 44h24" stroke-width="2.4" stroke="#eee"/>` +
        T(78, 10, fx(P.p.W, 2) + ' kg', { a: 'middle', fs: 8, c: 'pl', fill: 'var(--text)', w: 700 }) + T(110, 46, P.p.cap + 'kg', { a: 'middle', fs: 6.5, c: 'pl', fill: 'var(--text-3)' }) + `<path d="M78 ${-2 + def}v8m-4-4 4 4 4-4" stroke="var(--accent)" fill="none"/>`;
    },
    build(P, B) {
      const ep = B.pin(0), em = B.pin(1), ap = B.pin(2), am = B.pin(3), R = 1000;
      const d = () => Math.max(-1.5, Math.min(1.5, P.p.W / P.p.cap)) * P.p.S / 1000;
      B.add({ t: 'R', a: ep, b: ap, r: () => R * (1 - d()) }); B.add({ t: 'R', a: ap, b: em, r: () => R * (1 + d()) });
      B.add({ t: 'R', a: ep, b: am, r: () => R * (1 + d()) }); B.add({ t: 'R', a: am, b: em, r: () => R * (1 - d()) });
    },
    info(P, S) { return [['Köprü beslemesi', fx(S.vs(0) - S.vs(1), 3) + ' V'], ['Köprü çıkışı A+ − A−', si(S.vs(2) - S.vs(3), 'V', 3)], ['Tam yükte çıkış', si((S.vs(0) - S.vs(1)) * P.p.S / 1000, 'V')]]; },
    warn(P) { return P.p.W > P.p.cap * 1.2 ? ['Yük, kapasitenin %120’sini aşıyor: kalıcı deformasyon riski.'] : []; }
  });
  D.def('strain-gauge', {
    n: 'Gerinim pulu (strain gauge)', cat: 'sensor', ref: 'SG', w: 60, h: 40, dyn: true, tags: 'strain gauge gerinim pulu tensometre wheatstone kuvvet',
    desc: 'Folyo tipi gerinim pulu (330 / 350 Ω nominal). Mekanik çekme/basma gerinimiyle direnci değişir: ΔR = R0 × GF × ε. Wheatstone köprüsüne bağlanarak kullanılır.',
    pins: [{ n: '1', x: 0, y: 20, d: 'l' }, { n: '2', x: 60, y: 20, d: 'r' }],
    p: { R0: 330, strain: 0, GF: 2.0 },
    ui: [
      { k: 'strain', l: 'Gerinim (ε)', t: 'rng', u: 'µε', min: -2000, max: 2000, step: 10, live: true },
      { k: 'R0', l: 'Nominal direnç', t: 'sel', o: [[120, '120 Ω'], [330, '330 Ω'], [350, '350 Ω'], [1000, '1 kΩ']] },
      { k: 'GF', l: 'Gauge faktörü', t: 'num', min: 1, max: 4, step: 0.05 }
    ],
    label: P => (P.p.strain > 0 ? '+' : '') + P.p.strain + ' µε',
    draw(P) {
      const eps = P.p.strain || 0;
      const col = eps > 50 ? '#e74c3c' : eps < -50 ? '#3498db' : '#d35400';
      return `<rect x="6" y="5" width="48" height="30" rx="3" fill="#c49a45" fill-opacity="0.25" stroke="#b38734" stroke-width="1.2"/>` +
        `<path d="M0 20h10v-9h4v18h4v-18h4v18h4v-18h4v18h4v-18h4v18h4v-9h8" fill="none" stroke="${col}" stroke-width="1.5" stroke-linejoin="round"/>` +
        T(30, 11, (P.p.R0 || 330) + 'Ω', { a: 'middle', fs: 6, fill: 'var(--text-3)' }) +
        T(30, 32, (eps > 0 ? '+' : '') + eps + 'µε', { a: 'middle', fs: 6.5, fill: 'var(--text)', w: 700 });
    },
    build(P, B) {
      const p1 = B.pin(0), p2 = B.pin(1);
      const getR = () => {
        const R0 = P.p.R0 || 330;
        const gf = P.p.GF || 2.0;
        const eps = (P.p.strain || 0) * 1e-6;
        return Math.max(1, R0 * (1 + gf * eps));
      };
      B.add({ t: 'R', a: p1, b: p2, r: getR });
    },
    info(P, S) {
      const R0 = P.p.R0 || 330;
      const gf = P.p.GF || 2.0;
      const eps = (P.p.strain || 0) * 1e-6;
      const Rnow = R0 * (1 + gf * eps);
      const v = Math.abs(S.vs(0) - S.vs(1));
      const i = Math.abs(S.is(0));
      return [
        ['Anlık direnç', Rnow.toFixed(3) + ' Ω'],
        ['Direnç değişimi (ΔR)', (Rnow - R0 >= 0 ? '+' : '') + (Rnow - R0).toFixed(4) + ' Ω'],
        ['Gerinim (ε)', (P.p.strain || 0) + ' µε (' + ((P.p.strain || 0) / 10000).toFixed(3) + ' %)'],
        ['Gerilim', fx(v, 4) + ' V'],
        ['Akım', si(i, 'A')]
      ];
    }
  });
  D.def('ina219', sens({
    n: 'INA219 akım/gerilim sensörü (I²C)', cat: 'amp', w: 100, h: 70, tags: 'ina219 current sensor akım güç i2c shunt',
    desc: 'Yüksek taraf akım ölçer: 0,1 Ω şönt direnç VIN+ → VIN− arasında, yükle seri. I²C ile bara gerilimi (0–26 V), akım (±3,2 A) ve güç verir. VCC 3–5,5 V.',
    pins: side(['VCC', 'GND', 'SCL', 'SDA'], 'l', 100, 70, 10, 16).concat(side(['VIN+', 'VIN−'], 'r', 100, 70, 20, 30)).map(p => (p.n === 'GND' && (p.g = true), p)),
    bus: [2, 3],
    draw(P) { return board(P, { fill: '#5b2a86', title: 'INA219', sub: '0,1 Ω şönt', tx: 55, ty: 30, inner: `<rect x="62" y="40" width="20" height="10" fill="#222"/>` + T(72, 48, 'R100', { a: 'middle', fs: 5, fill: '#ddd', c: 'pl' }) }) + ledDot(30, 62, P.st.ok, '#39d353'); },
    build(P, B) { power(B, P, B.pin(0), B.pin(1), { I: 1e-3, vmin: 3 }); B.add({ t: 'R', a: B.pin(4), b: B.pin(5), G: 10 }); },
    step(P, S) { powerStep(P, S, 0, 1, { vmin: 3, vmax: 5.5, vabs: 6 }); P.st.I = (S.v(4) - S.v(5)) / 0.1; P.st.Vb = S.v(5) - S.v(1); },
    read(P) { return P.st.ok ? `bara ${fx(P.st.Vb, 2)} V · ${si(P.st.I, 'A')} · ${si(P.st.Vb * P.st.I, 'W')}` : 'çalışmıyor'; },
    info(P, S) { return [['Akım (şönt)', si((S.vs(4) - S.vs(5)) / 0.1, 'A')], ['Bara gerilimi', fx(S.vs(5) - S.vs(1), 3) + ' V'], ['I²C okuma', LIB.ina219.read(P)]]; },
    warn(P) { return powerWarn(P, { vmin: 3, vmax: 5.5, vabs: 6 }, 'INA219').concat(Math.abs(P.st.I || 0) > 3.2 ? ['Akım ölçüm aralığı (±3,2 A) aşıldı.'] : []); }
  }));
  function acs(id, A, sens_) {
    D.def(id, sens({
      n: `ACS712 akım sensörü (±${A} A)`, cat: 'amp', w: 110, h: 60, tags: 'acs712 hall current sensor akım ' + A + 'a', iso: [[0, 1], [2, 3, 4]],
      desc: `Hall etkili akım sensörü: IP+ → IP− yolu (1,2 mΩ) ölçüm devresinden yalıtımlıdır. OUT = VCC/2 + ${sens_ * 1000} mV/A × I (5 V besleme). Analog pine bağlayın.`,
      pins: [{ n: 'IP+', x: 0, y: 15, d: 'l' }, { n: 'IP−', x: 0, y: 45, d: 'l' }, { n: 'VCC', x: 110, y: 10, d: 'r' }, { n: 'OUT', x: 110, y: 30, d: 'r' }, { n: 'GND', x: 110, y: 50, d: 'r', g: true }],
      draw(P) { return board(P, { fill: '#b8262c', title: 'ACS712', sub: '±' + A + 'A', tx: 60, ty: 28, inner: `<rect x="2" y="4" width="22" height="52" fill="#2b5fbf"/>` }) + ledDot(80, 52, P.st.ok, '#ff3a2a'); },
      build(P, B) {
        const ip = B.pin(0), im = B.pin(1), vcc = B.pin(2), o = B.pin(3), g = B.pin(4);
        B.add({ t: 'R', a: ip, b: im, G: 1 / 0.0012 });
        power(B, P, vcc, g, { I: 10e-3, vmin: 4.5 });
        B.add({ t: 'BV', a: o, b: g, r: 100, s: [vcc, g, ip, im], f: V => { const vc = Math.max(0, V[0] - V[1]); return vc < 3 ? 0 : Math.max(0, Math.min(vc, vc / 2 + sens_ * (vc / 5) * (V[2] - V[3]) / 0.0012)); } });
      },
      step(P, S) { powerStep(P, S, 2, 4, { vmin: 4.5, vmax: 5.5, vabs: 8 }); },
      read(P, S) { return P.st.ok ? 'analog çıkış' : 'çalışmıyor'; },
      info(P, S) { const I = (S.vs(0) - S.vs(1)) / 0.0012; return [['Ölçülen akım', si(I, 'A')], ['OUT', fx(S.vs(3) - S.vs(4), 3) + ' V'], ['Hassasiyet', sens_ * 1000 + ' mV/A']]; },
      warn(P, S) { const I = Math.abs((S.vs(0) - S.vs(1)) / 0.0012); return powerWarn(P, { vmin: 4.5, vmax: 5.5, vabs: 8 }, 'ACS712').concat(I > A ? ['Akım ölçüm aralığını aşıyor.'] : []); }
    }));
  }
  acs('acs712-5', 5, 0.185); acs('acs712-20', 20, 0.1); acs('acs712-30', 30, 0.066);
  D.def('ads1115', sens({
    n: 'ADS1115 16 bit ADC (I²C, 4 kanal)', cat: 'amp', w: 100, h: 110, tags: 'ads1115 adc 16bit i2c analog',
    desc: '4 kanallı 16 bit ADC: ESP32’nin doğrusal olmayan ADC’si yerine hassas ölçüm. PGA ±6,144 V aralığında 1 LSB = 0,1875 mV. Girişler VDD + 0,3 V’u aşmamalı.',
    pins: side(['VDD', 'GND', 'SCL', 'SDA', 'ADDR', 'ALRT', 'A0', 'A1', 'A2', 'A3'], 'l', 100, 110, 10, 10).map(p => (p.n === 'GND' && (p.g = true), p)),
    bus: [2, 3],
    draw(P) { return board(P, { fill: '#5b2a86', title: 'ADS1115', sub: '16-bit', tx: 62, ty: 50 }) + ledDot(80, 96, P.st.ok, '#39d353'); },
    build(P, B) { power(B, P, B.pin(0), B.pin(1), { I: 0.2e-3, vmin: 2 }); },
    step(P, S) { powerStep(P, S, 0, 1, { vmin: 2, vmax: 5.5, vabs: 6 }); P.st.a = [6, 7, 8, 9].map(i => S.v(i) - S.v(1)); },
    read(P) { return P.st.ok ? (P.st.a || []).map((v, i) => `A${i}=${Math.round(Math.max(-6.144, Math.min(6.144, v)) / 0.0001875)}`).join(' · ') : 'çalışmıyor'; },
    info(P, S) { return [6, 7, 8, 9].map((i, k) => ['A' + k, fx(S.vs(i) - S.vs(1), 4) + ' V → ' + Math.round((S.vs(i) - S.vs(1)) / 0.0001875)]); },
    warn(P) { return powerWarn(P, { vmin: 2, vmax: 5.5, vabs: 6 }, 'ADS1115'); }
  }));
  D.def('ad620', sens({
    n: 'AD620 enstrümantasyon yükselteci modülü', cat: 'amp', w: 100, h: 70, tags: 'ad620 instrumentation amplifier enstrümantasyon diferansiyel',
    desc: 'Diferansiyel küçük sinyalleri (köprü, termokupl, EKG) yükseltir: OUT = G·(IN+ − IN−) + REF. Kazanç trimpotla 1–1000 (G = 1 + 49,4 kΩ / R_G). Tek besleme modülünde REF ≈ VCC/2’ye ayarlanabilir.',
    pins: side(['VCC', 'GND', 'IN+', 'IN−'], 'l', 100, 70, 10, 16).concat(side(['OUT'], 'r', 100, 70, 35)).map(p => (p.n === 'GND' && (p.g = true), p)),
    p: { G: 100, ref: 'gnd' }, ui: [{ k: 'G', l: 'Kazanç', t: 'rng', min: 1, max: 1000, step: 1, log: true, live: true }, { k: 'ref', l: 'REF', t: 'sel', o: [['gnd', 'GND (0 V)'], ['mid', 'VCC / 2']] }],
    draw(P) { return board(P, { fill: '#1d6b3a', title: 'AD620', sub: 'G = ' + fx(P.p.G, 0), tx: 55, ty: 32 }); },
    build(P, B) {
      const vcc = B.pin(0), g = B.pin(1), ip = B.pin(2), im = B.pin(3), o = B.pin(4);
      power(B, P, vcc, g, { I: 1.3e-3, vmin: 4.6 });
      B.add({ t: 'BV', a: o, b: g, r: 50, s: [ip, im, vcc, g], f: V => { const vc = V[2] - V[3], ref = P.p.ref === 'mid' ? vc / 2 : 0, lo = 0.1, hi = vc - 1.2; if (hi <= lo) return 0; const y = ref + P.p.G * (V[0] - V[1]); return lo + (hi - lo) / 2 * (1 + Math.tanh((y - (lo + hi) / 2) / ((hi - lo) / 2))); } });
    },
    step(P, S) { powerStep(P, S, 0, 1, { vmin: 4.6, vmax: 18, vabs: 20 }); },
    info(P, S) { return [['Giriş farkı', si(S.vs(2) - S.vs(3), 'V')], ['Çıkış', fx(S.vs(4) - S.vs(1), 3) + ' V']]; }
  }));
  D.def('max9814', sens({
    n: 'MAX9814 mikrofon yükselteci (AGC)', cat: 'amp', w: 90, h: 60, tags: 'max9814 microphone mikrofon ses agc analog',
    desc: 'Elektret mikrofon + otomatik kazanç kontrollü yükselteç. OUT ≈ 1,25 V DC üzerinde ses dalgası (en fazla 2 V tepe-tepe). ADC ile ses seviyesi ölçümü için; osiloskopla görün.',
    pins: side(['AR', 'OUT', 'GAIN', 'VDD', 'GND'], 'r', 90, 60, 10, 10).map(p => (p.n === 'GND' && (p.g = true), p)),
    p: { lvl: 40, f: 440 }, ui: [{ k: 'lvl', l: 'Ses seviyesi', t: 'rng', u: '%', min: 0, max: 100, step: 1, live: true }, { k: 'f', l: 'Ses frekansı', t: 'rng', u: 'Hz', min: 50, max: 2000, step: 10 }],
    draw(P) { return board(P, { fill: '#5b2a86', title: 'MAX9814', tx: 36, ty: 30, inner: `<circle cx="22" cy="30" r="13" fill="#222" stroke="#999"/>` }); },
    build(P, B) {
      const vdd = B.pin(3), g = B.pin(4), st = P.st;
      power(B, P, vdd, g, { I: 3.1e-3, vmin: 2.7 });
      B.add({ t: 'BV', a: B.pin(1), b: g, r: 50, s: [vdd, g], f: (V, t) => st.ok ? 1.25 + P.p.lvl / 100 * Math.sin(2 * Math.PI * P.p.f * t) : 0 });
    },
    step(P, S) { powerStep(P, S, 3, 4, { vmin: 2.7, vmax: 5.5, vabs: 6 }); },
    info(P, S) { return [['OUT (anlık)', fx(S.v(1) - S.v(4), 3) + ' V'], ['Genlik', fx(P.p.lvl / 100, 2) + ' V tepe']]; }
  }));

  /* ======================================================================
     SENSÖRLER
     ====================================================================== */
  D.def('ldr', sens({
    n: 'LDR foto direnç (GL5528)', w: 40, h: 50, ref: 'R', tags: 'ldr photoresistor ışık sensörü foto direnç',
    desc: 'Işıkla direnci azalan foto direnç: karanlıkta ≈ 1 MΩ, 10 lux’ta ≈ 10 kΩ, güneşte < 1 kΩ. Sabit bir dirençle gerilim bölücü yapıp analog pine bağlayın.',
    pins: [{ n: '1', x: 10, y: 50, d: 'b' }, { n: '2', x: 30, y: 50, d: 'b' }],
    p: { lux: 100 }, ui: [{ k: 'lux', l: 'Aydınlık', t: 'rng', u: 'lux', min: 0.1, max: 100000, step: 0.1, log: true, live: true }],
    R: P => Math.max(80, Math.min(2e6, 10e3 * Math.pow(Math.max(P.p.lux, 0.01) / 10, -0.7))),
    draw(P) { const b = Math.min(1, Math.log10(P.p.lux + 1) / 5); return `<circle cx="20" cy="18" r="16" fill="#e8d6a0" stroke="#b9a46b"/><path d="M10 12h20M10 18h20M10 24h20" stroke="#b5533c" stroke-width="2"/><path d="M14 10v16M26 10v16" stroke="#e8d6a0" stroke-width="3"/>` + `<circle cx="20" cy="18" r="16" fill="#fff6c0" opacity="${0.5 * b}"/>` + lead(10, 34, 10, 50) + lead(30, 34, 30, 50) + T(20, 44, si(LIB.ldr.R(P), 'Ω', 0).replace(' ', ''), { a: 'middle', fs: 6, c: 'pl', fill: 'var(--text-3)' }); },
    build(P, B) { B.add({ t: 'R', a: B.pin(0), b: B.pin(1), r: () => LIB.ldr.R(P) }); },
    info(P, S) { return [['Direnç', si(LIB.ldr.R(P), 'Ω')], ['Gerilim', fx(S.vs(0) - S.vs(1), 3) + ' V']]; }
  }));
  // 4 pinli dijital+analog sensör modülleri (LM393 karşılaştırıcılı)
  function cmpModule(id, o) {
    D.def(id, sens({
      n: o.n, desc: o.desc, w: 90, h: 50, tags: o.tags,
      pins: side(o.order || ['VCC', 'GND', 'DO', 'AO'], 'r', 90, 50, 10, 10).map(p => (p.n === 'GND' && (p.g = true), p)),
      p: Object.assign({ thr: 50 }, o.p), ui: o.ui.concat([{ k: 'thr', l: 'Eşik trimpotu (DO)', t: 'rng', u: '%', min: 0, max: 100, step: 1 }]),
      draw(P) { const on = P.st.dON; return board(P, { fill: '#1f4e9a', inner: o.icon(P) + `<rect x="34" y="34" width="10" height="10" fill="#2b5fbf"/><circle cx="39" cy="39" r="2.5" fill="#d9b44a"/>` }) + ledDot(52, 8, P.st.ok, '#ff3a2a') + ledDot(64, 8, on, '#39d353'); },
      build(P, B) {
        const ix = n => B.pin((o.order || ['VCC', 'GND', 'DO', 'AO']).indexOf(n)), vcc = ix('VCC'), g = ix('GND'), st = P.st;
        power(B, P, vcc, g, { I: o.I || 5e-3, vmin: 3.0 });
        if (o.heat) B.add({ t: 'R', a: vcc, b: g, r: () => st.dmg ? 1e9 : o.heat });
        const ao = (o.order || ['VCC', 'GND', 'DO', 'AO']).indexOf('AO');
        if (ao >= 0) out(B, ix('AO'), g, vcc, vc => st.ok ? vc * o.ao(P) : 0, 1000);
        // DO: aktif LOW (modül LED’i yanar) — LM393 açık kolektör + 10 kΩ pull-up
        const dop = ix('DO');
        B.add({ t: 'R', a: vcc, b: dop, G: 1e-4 });
        oc(B, dop, g, () => !!st.dON);
      },
      step(P, S) { const st = P.st; powerStep(P, S, (o.order || ['VCC', 'GND', 'DO', 'AO']).indexOf('VCC'), (o.order || ['VCC', 'GND', 'DO', 'AO']).indexOf('GND'), { vmin: 3, vmax: 5.5, vabs: 6 }); st.dON = st.ok && (o.inv ? o.ao(P) < 1 - P.p.thr / 100 : o.ao(P) > P.p.thr / 100); },
      read(P) { return P.st.ok ? o.read(P) + ' · DO=' + (P.st.dON ? 'LOW (algıladı)' : 'HIGH') : 'çalışmıyor'; },
      info(P, S) { return [['Okunan', o.read(P)], ['AO oranı', fx(o.ao(P) * 100, 0) + ' % VCC'], ['DO', P.st.dON ? 'LOW (eşik aşıldı, LED yanık)' : 'HIGH']]; },
      warn(P) { return powerWarn(P, { vmin: 3, vmax: 5.5, vabs: 6 }, o.n); }
    }, o));
  }
  cmpModule('ldr-modul', { n: 'Işık sensörü modülü (LDR, DO/AO)', tags: 'ldr light sensor module ışık', p: { lux: 100 }, ui: [{ k: 'lux', l: 'Aydınlık', t: 'rng', u: 'lux', min: 0.1, max: 100000, step: 0.1, log: true, live: true }],
    ao: P => { const r = LIB.ldr.R(P); return r / (r + 10e3); }, inv: false, read: P => fx(P.p.lux, 0) + ' lux', icon: () => `<circle cx="16" cy="25" r="9" fill="#e8d6a0"/><path d="M11 21h10M11 25h10M11 29h10" stroke="#b5533c" stroke-width="1.5"/>`,
    desc: 'LDR + LM393 karşılaştırıcı. AO: karanlıkta artan analog gerilim. DO: eşik trimpotuna göre dijital çıkış (karanlıkta HIGH olacak şekilde ayarlanabilir).' });
  cmpModule('alev', { n: 'Alev sensörü modülü (IR)', tags: 'flame sensor alev yangın ir', p: { f: 0 }, ui: [{ k: 'f', l: 'Alev şiddeti', t: 'rng', u: '%', min: 0, max: 100, step: 1, live: true }],
    ao: P => 1 - P.p.f / 100 * 0.9, inv: true, read: P => 'alev %' + fx(P.p.f, 0), icon: () => `<path d="M16 34c-6 0-8-5-6-9 1 3 3 3 3 3-2-6 3-9 3-14 3 4 8 8 6 15 0 0 2-1 2-3 2 4 0 8-8 8z" fill="#ef7b18"/>`,
    desc: '760–1100 nm kızılötesi alıcı: alev yaklaştıkça AO düşer, eşik aşılınca DO LOW olur.' });
  cmpModule('ses-modul', { n: 'Ses sensörü modülü (KY-038)', order: ['AO', 'GND', 'VCC', 'DO'], tags: 'sound sensor ses mikrofon ky-038 alkış', p: { s: 20 }, ui: [{ k: 's', l: 'Ses seviyesi', t: 'rng', u: '%', min: 0, max: 100, step: 1, live: true }],
    ao: P => 0.5 + P.p.s / 250, read: P => 'ses %' + fx(P.p.s, 0), icon: () => `<circle cx="16" cy="25" r="10" fill="#222" stroke="#aaa"/>`, desc: 'Elektret mikrofon + LM393: alkış / ses algılama. AO zarfı kaba ses seviyesini verir; DO eşik aşıldığında tetiklenir.' });
  cmpModule('yagmur', { n: 'Yağmur sensörü modülü', tags: 'rain sensor yağmur su damlası', p: { w: 0 }, ui: [{ k: 'w', l: 'Islaklık', t: 'rng', u: '%', min: 0, max: 100, step: 1, live: true }],
    ao: P => 1 - P.p.w / 100 * 0.85, inv: true, read: P => 'ıslaklık %' + fx(P.p.w, 0), icon: () => `<path d="M16 14c4 6 6 9 6 12a6 6 0 0 1-12 0c0-3 2-6 6-12z" fill="#2b9fd9"/>`, desc: 'Yağmur plakası + LM393: ıslandıkça AO düşer, DO LOW olur.' });
  cmpModule('mq2', { n: 'MQ-2 / MQ-135 gaz sensörü', tags: 'mq2 mq135 mq7 gas gaz duman lpg sensör', p: { ppm: 200, tip: 'mq2' }, ui: [{ k: 'ppm', l: 'Gaz yoğunluğu', t: 'rng', u: 'ppm', min: 0, max: 10000, step: 10, log: false, live: true }, { k: 'tip', l: 'Tip', t: 'sel', o: [['mq2', 'MQ-2 (LPG, duman)'], ['mq135', 'MQ-135 (hava kalitesi)'], ['mq7', 'MQ-7 (CO)'], ['mq3', 'MQ-3 (alkol)']] }],
    heat: 33, I: 2e-3, ao: P => { const ppm = P.p.ppm != null ? P.p.ppm : (P.p.gas != null ? P.p.gas : 200); return Math.min(0.95, 0.08 + 0.85 * Math.log10(1 + ppm) / 4); },
    read: P => fx(P.p.ppm != null ? P.p.ppm : (P.p.gas != null ? P.p.gas : 200), 0) + ' ppm', icon: () => `<circle cx="16" cy="25" r="11" fill="#bfc3c7"/><circle cx="16" cy="25" r="7" fill="#555"/>`,
    desc: 'Isıtıcılı metal oksit gaz sensörü: ısıtıcı ≈ 150 mA çeker (5 V × 33 Ω)! Mikrodenetleyici pininden değil, doğrudan 5 V’tan besleyin. Isınma süresi 1–2 dk; AO gaz arttıkça yükselir.' });
  D.def('ntc', sens({
    n: 'NTC termistör 10 kΩ (B3950)', w: 40, h: 50, ref: 'TH', tags: 'ntc thermistor termistör sıcaklık 10k',
    desc: 'Sıcaklık arttıkça direnci azalan termistör: 25 °C’ta 10 kΩ, B = 3950. 10 kΩ sabit dirençle gerilim bölücü yapıp ADC ile okuyun; Steinhart–Hart ile °C’ye çevrilir.',
    pins: [{ n: '1', x: 10, y: 50, d: 'b' }, { n: '2', x: 30, y: 50, d: 'b' }],
    p: { T: 25 }, ui: [{ k: 'T', l: 'Sıcaklık', t: 'rng', u: '°C', min: -40, max: 150, step: 0.5, live: true }],
    R: P => 10e3 * Math.exp(3950 * (1 / (P.p.T + 273.15) - 1 / 298.15)),
    draw(P) { return `<path d="M20 4c8 0 12 5 12 12s-5 14-12 14-12-7-12-14 4-12 12-12z" fill="#1d1d1d"/>` + T(20, 20, '103', { a: 'middle', fs: 6.5, fill: '#ccc', c: 'pl' }) + lead(14, 28, 10, 50) + lead(26, 28, 30, 50) + T(20, 42, fx(P.p.T, 0) + '°C', { a: 'middle', fs: 6.5, c: 'pl', fill: 'var(--text-3)' }); },
    build(P, B) { B.add({ t: 'R', a: B.pin(0), b: B.pin(1), r: () => LIB.ntc.R(P) }); },
    info(P, S) { return [['Direnç', si(LIB.ntc.R(P), 'Ω')], ['Sıcaklık', fx(P.p.T, 1) + ' °C']]; }
  }));
  function anaTemp(id, o) {
    D.def(id, sens({
      n: o.n, w: 40, h: 40, tags: o.tags, desc: o.desc,
      pins: [{ n: '+Vs', l: '+', x: 10, y: 40, d: 'b' }, { n: 'Vout', l: 'O', x: 20, y: 40, d: 'b' }, { n: 'GND', l: 'G', x: 30, y: 40, d: 'b', g: true }],
      p: { T: 25 }, ui: [{ k: 'T', l: 'Sıcaklık', t: 'rng', u: '°C', min: o.tmin, max: o.tmax, step: 0.5, live: true }],
      draw: P => D.TO92(o.code, ['+', 'O', 'G']),
      build(P, B) { const st = P.st; power(B, P, B.pin(0), B.pin(2), { I: 60e-6, vmin: o.vmin }); const curT = () => P.p.T != null ? P.p.T : (P.p.temp != null ? P.p.temp : 25); out(B, B.pin(1), B.pin(2), B.pin(0), vc => st.ok ? Math.max(0, Math.min(vc - 1, o.f(curT()))) : 0, 100); },
      step(P, S) { powerStep(P, S, 0, 2, { vmin: o.vmin, vmax: o.vmax, vabs: o.vmax + 2 }); },
      read(P) { const curT = P.p.T != null ? P.p.T : (P.p.temp != null ? P.p.temp : 25); return P.st.ok ? fx(curT, 1) + ' °C (analog ' + fx(o.f(curT), 3) + ' V)' : 'çalışmıyor'; },
      info(P, S) { const curT = P.p.T != null ? P.p.T : (P.p.temp != null ? P.p.temp : 25); return [['Vout', fx(S.vs(1) - S.vs(2), 3) + ' V'], ['Sıcaklık', fx(curT, 1) + ' °C'], ['Formül', o.form]]; },
      warn(P) { return powerWarn(P, { vmin: o.vmin, vmax: o.vmax, vabs: o.vmax + 2 }, o.code); }
    }));
  }
  anaTemp('lm35', { n: 'LM35 analog sıcaklık sensörü', code: 'LM35DZ', tags: 'lm35 temperature sıcaklık analog', vmin: 4, vmax: 30, tmin: 2, tmax: 100, f: T => 0.01 * T, form: 'V = 10 mV/°C × T', desc: 'Analog sıcaklık sensörü: 10 mV/°C (25 °C → 0,25 V). 4–30 V besleme; 3,3 V ile çalışmaz. Bacaklar (düz yüz önde): +Vs Vout GND.' });
  anaTemp('tmp36', { n: 'TMP36 analog sıcaklık sensörü', code: 'TMP36', tags: 'tmp36 temperature analog', vmin: 2.7, vmax: 5.5, tmin: -40, tmax: 125, f: T => 0.5 + 0.01 * T, form: 'V = 0,5 V + 10 mV/°C × T', desc: 'Analog sıcaklık sensörü: 500 mV ofset + 10 mV/°C, 2,7–5,5 V (3,3 V ile uyumlu), negatif sıcaklık ölçer.' });
  // dijital (tek hat / I²C / SPI) sensörler: besleme + okuma
  function digSens(id, o) {
    const rd = o.read; delete o.read;
    D.def(id, sens(Object.assign({
      w: o.w || 90, h: o.h || 60,
      pins: o.pins,
      draw(P) { return board(P, { fill: o.col || '#5b2a86', title: o.title, sub: o.sub, tx: o.tx, ty: o.ty, inner: o.icon ? o.icon(P) : '' }) + ledDot((o.w || 90) - 12, (o.h || 60) - 8, P.st.ok, '#39d353'); },
      build(P, B) {
        const ix = n => B.pin(o.pins.findIndex(p => p.n === n)), st = P.st;
        power(B, P, ix(o.vcc || 'VCC'), ix('GND'), { I: o.I, vmin: o.vmin });
        if (o.outs) o.outs(P, B, ix, st);
      },
      step(P, S) { const ix = n => o.pins.findIndex(p => p.n === n); powerStep(P, S, ix(o.vcc || 'VCC'), ix('GND'), { vmin: o.vmin, vmax: o.vmax, vabs: o.vabs }); if (o.stepX) o.stepX(P, S); },
      read(P) { return P.st.ok ? rd(P) : (P.st.dmg ? 'YANDI' : 'çalışmıyor (besleme yok)'); },
      info(P, S) { return [['Besleme', fx(P.st.vcc || 0, 2) + ' V (' + o.vmin + '–' + o.vmax + ' V)'], ['Okuma', LIB[id].read(P)]].concat(o.infoX ? o.infoX(P, S) : []); },
      warn(P, S) { return powerWarn(P, o, o.title).concat(o.warnX ? o.warnX(P, S) : []); }
    }, o)));
  }
  const pinsL = (names, w, h, st, pitch) => side(names, 'l', w, h, st, pitch).map(p => (/^GND$|^G$/.test(p.n) && (p.g = true), p));
  const pinsB = (names, w, h, st, pitch) => side(names, 'b', w, h, st, pitch).map(p => (/^GND$|^G$/.test(p.n) && (p.g = true), p));
  digSens('dht11', { n: 'DHT11 sıcaklık-nem sensörü', title: 'DHT11', tags: 'dht11 temperature humidity sıcaklık nem', col: '#2b8bd9', w: 60, h: 80, pins: pinsB(['VCC', 'DATA', 'NC', 'GND'], 60, 80, 6, 16), I: 1e-3, vmin: 3, vmax: 5.5, vabs: 6, bus: [1],
    p: { T: 24, H: 45 }, ui: [{ k: 'T', l: 'Sıcaklık', t: 'rng', u: '°C', min: 0, max: 50, step: 1, live: true }, { k: 'H', l: 'Bağıl nem', t: 'rng', u: '%', min: 20, max: 90, step: 1, live: true }],
    read: P => { const t = P.p.T != null ? P.p.T : (P.p.temp != null ? P.p.temp : 24); const h = P.p.H != null ? P.p.H : (P.p.hum != null ? P.p.hum : 45); return fx(Math.round(t), 0) + ' °C · %' + fx(Math.round(h), 0) + ' RH'; }, icon: () => { let s = ''; for (let i = 0; i < 4; i++) for (let j = 0; j < 5; j++) s += `<rect x="${12 + i * 10}" y="${10 + j * 10}" width="6" height="6" fill="#1a5a96"/>`; return s; }, tx: 30, ty: 66,
    desc: 'Ucuz tek hatlı sıcaklık-nem sensörü: 0–50 °C ±2 °C, %20–90 ±5 %, saniyede en fazla 1 okuma. DATA hattına 10 kΩ pull-up gerekir (modül sürümünde dahili).' });
  digSens('dht22', { n: 'DHT22 / AM2302 sıcaklık-nem modülü', title: 'DHT22', tags: 'dht22 am2302 temperature humidity', col: '#eee', w: 70, h: 80, pins: pinsB(['+', 'OUT', 'GND'], 70, 80, 15, 20), vcc: '+', I: 1.5e-3, vmin: 3.3, vmax: 6, vabs: 6.5, bus: [1],
    p: { T: 24.3, H: 45.2 }, ui: [{ k: 'T', l: 'Sıcaklık', t: 'rng', u: '°C', min: -40, max: 80, step: 0.1, live: true }, { k: 'H', l: 'Bağıl nem', t: 'rng', u: '%', min: 0, max: 100, step: 0.1, live: true }],
    read: P => { const t = P.p.T != null ? P.p.T : (P.p.temp != null ? P.p.temp : 24.3); const h = P.p.H != null ? P.p.H : (P.p.hum != null ? P.p.hum : 45.2); return fx(t, 1) + ' °C · %' + fx(h, 1) + ' RH'; }, icon: () => { let s = '<rect x="10" y="6" width="50" height="50" fill="#f6f6f6" stroke="#bbb"/>'; for (let i = 0; i < 5; i++) for (let j = 0; j < 5; j++) s += `<rect x="${14 + i * 9}" y="${10 + j * 9}" width="5" height="5" fill="#ccc"/>`; return s; }, tx: 35, ty: 68,
    desc: 'Hassas tek hatlı sensör: −40…80 °C ±0,5 °C, %0–100 ±2 %. Modül sürümünde pull-up dahili.' });
  digSens('ds18b20', { n: 'DS18B20 sıcaklık sensörü (prob / TO-92)', title: 'DS18B20', tags: 'ds18b20 onewire 1-wire temperature probe to92 sıcaklık', col: '#1d1d1d', w: 110, h: 40,
    pins: [{ n: 'GND', l: 'GND (siyah)', x: 0, y: 8, d: 'l', g: true }, { n: 'DQ', l: 'DQ (sarı)', x: 0, y: 20, d: 'l' }, { n: 'VDD', l: 'VDD (kırmızı)', x: 0, y: 32, d: 'l' }], vcc: 'VDD', I: 1e-3, vmin: 3, vmax: 5.5, vabs: 6, bus: [1],
    p: { T: 22.5 }, ui: [{ k: 'T', l: 'Sıcaklık', t: 'rng', u: '°C', min: -55, max: 125, step: 0.0625, live: true }],
    read: P => { const t = P.p.T != null ? P.p.T : (P.p.temp != null ? P.p.temp : 22.5); return fx(Math.round(t * 16) / 16, 2) + ' °C'; }, tx: 80, ty: 18,
    drawX: true,
    warnX: (P, S) => P._pull === false ? ['DQ hattında 4,7 kΩ pull-up direnci yok (DQ → VDD): 1-Wire okuma başarısız olur.'] : [],
    desc: '1-Wire dijital sıcaklık sensörü: −55…125 °C, ±0,5 °C, 12 bit. DQ ile VDD arasına 4,7 kΩ pull-up direnci şart. Aynı hatta birden fazla sensör bağlanabilir.' });
  digSens('bme280', { n: 'BME280 sıcaklık-nem-basınç (I²C)', title: 'BME280', sub: '0x76', tags: 'bme280 bmp280 pressure basınç nem sıcaklık i2c', col: '#5b2a86', w: 80, h: 70, pins: pinsL(['VIN', 'GND', 'SCL', 'SDA'], 80, 70, 10, 16), vcc: 'VIN', I: 0.7e-3, vmin: 3, vmax: 5.5, vabs: 6, bus: [2, 3],
    p: { T: 23.4, H: 48, Pa: 1013.2 }, ui: [{ k: 'T', l: 'Sıcaklık', t: 'rng', u: '°C', min: -40, max: 85, step: 0.1, live: true }, { k: 'H', l: 'Nem', t: 'rng', u: '%', min: 0, max: 100, step: 0.1, live: true }, { k: 'Pa', l: 'Basınç', t: 'rng', u: 'hPa', min: 300, max: 1100, step: 0.1, live: true }],
    read: P => `${fx(P.p.T, 1)} °C · %${fx(P.p.H, 1)} · ${fx(P.p.Pa, 1)} hPa · rakım ≈ ${fx(44330 * (1 - Math.pow(P.p.Pa / 1013.25, 0.1903)), 0)} m`, tx: 48, ty: 30,
    desc: 'Bosch BME280: sıcaklık, nem ve basınç (rakım). 5 V’luk modül sürümünde 3,3 V regülatör ve seviye dönüştürücü vardır. I²C adresi 0x76/0x77.' });
  digSens('bmp280-33', { n: 'BMP280 basınç sensörü (yalnız 3,3 V)', title: 'BMP280', sub: '3,3 V!', tags: 'bmp280 pressure basınç 3.3v i2c', col: '#5b2a86', w: 80, h: 80, pins: pinsL(['VCC', 'GND', 'SCL', 'SDA', 'CSB', 'SDO'], 80, 80, 10, 12), I: 0.5e-3, vmin: 1.7, vmax: 3.6, vabs: 4.2, bus: [2, 3],
    p: { T: 23.4, Pa: 1013.2 }, ui: [{ k: 'T', l: 'Sıcaklık', t: 'rng', u: '°C', min: -40, max: 85, step: 0.1, live: true }, { k: 'Pa', l: 'Basınç', t: 'rng', u: 'hPa', min: 300, max: 1100, step: 0.1, live: true }],
    read: P => `${fx(P.p.T, 1)} °C · ${fx(P.p.Pa, 1)} hPa`, tx: 48, ty: 36,
    desc: 'Regülatörsüz mor BMP280 kartı (6 pin): YALNIZ 3,3 V ile beslenir. 5 V verilirse yanar — sık yapılan bir hata.' });
  digSens('mpu6050', { n: 'MPU6050 ivmeölçer + jiroskop (I²C)', title: 'GY-521', sub: 'MPU6050', tags: 'mpu6050 gy-521 imu accelerometer gyro ivme jiroskop', col: '#1f4e9a', w: 90, h: 100, pins: pinsL(['VCC', 'GND', 'SCL', 'SDA', 'XDA', 'XCL', 'AD0', 'INT'], 90, 100, 8, 12), I: 3.9e-3, vmin: 3, vmax: 5.5, vabs: 6, bus: [2, 3],
    p: { pitch: 0, roll: 0 }, ui: [{ k: 'pitch', l: 'Yunuslama (pitch)', t: 'rng', u: '°', min: -90, max: 90, step: 1, live: true }, { k: 'roll', l: 'Yuvarlanma (roll)', t: 'rng', u: '°', min: -180, max: 180, step: 1, live: true }],
    read: P => { const r = Math.PI / 180, ax = -Math.sin(P.p.pitch * r), ay = Math.sin(P.p.roll * r) * Math.cos(P.p.pitch * r), az = Math.cos(P.p.roll * r) * Math.cos(P.p.pitch * r); return `ax=${fx(ax, 2)} g ay=${fx(ay, 2)} g az=${fx(az, 2)} g · pitch ${fx(P.p.pitch, 0)}° roll ${fx(P.p.roll, 0)}°`; }, tx: 55, ty: 40,
    icon: P => chip(40, 56, 26, 26, 'MPU', { fs: 6 }),
    desc: '6 eksen IMU: ±2…16 g ivmeölçer, ±250…2000 °/s jiroskop, I²C 0x68 (AD0 = HIGH → 0x69). Kart üzerinde 3,3 V regülatör vardır.' });
  digSens('bh1750', { n: 'BH1750 ışık şiddeti sensörü (I²C)', title: 'BH1750', sub: 'GY-302', tags: 'bh1750 lux light ışık i2c', col: '#1f4e9a', w: 80, h: 70, pins: pinsL(['VCC', 'GND', 'SCL', 'SDA', 'ADDR'], 80, 70, 10, 13), I: 0.2e-3, vmin: 3, vmax: 5.5, vabs: 6, bus: [2, 3],
    p: { lux: 320 }, ui: [{ k: 'lux', l: 'Aydınlık', t: 'rng', u: 'lux', min: 1, max: 65535, step: 1, log: true, live: true }], read: P => fx(Math.round(P.p.lux), 0) + ' lux', tx: 50, ty: 34,
    desc: 'Dijital ışık sensörü: 1–65535 lux, kalibrasyon gerektirmez. I²C 0x23.' });
  digSens('max6675', { n: 'MAX6675 termokupl modülü (K tipi, SPI)', title: 'MAX6675', sub: 'K tipi', tags: 'max6675 thermocouple termokupl k type spi sıcaklık', col: '#b8262c', w: 90, h: 80, pins: pinsL(['GND', 'VCC', 'SCK', 'CS', 'SO'], 90, 80, 10, 15), I: 1.5e-3, vmin: 3, vmax: 5.5, vabs: 6, bus: [2, 3, 4],
    p: { T: 250 }, ui: [{ k: 'T', l: 'Prob sıcaklığı', t: 'rng', u: '°C', min: 0, max: 1024, step: 0.25, live: true }], read: P => fx(Math.round(P.p.T * 4) / 4, 2) + ' °C', tx: 55, ty: 34,
    desc: 'K tipi termokupl okuyucu: 0–1024 °C, 0,25 °C çözünürlük, SPI (salt okunur). Fırın, 3B yazıcı nozul, kaynak sıcaklığı.' });
  digSens('hcsr04', {
    n: 'HC-SR04 ultrasonik mesafe sensörü', title: 'HC-SR04', tags: 'hc-sr04 ultrasonic ultrasonik mesafe distance sonar', col: '#1f4e9a', w: 120, h: 70, pins: pinsB(['VCC', 'Trig', 'Echo', 'GND'], 120, 70, 30, 20), I: 15e-3, vmin: 4.5, vmax: 5.5, vabs: 6, bus: [1, 2],
    p: { d: 50, dist: 50 }, ui: [{ k: 'd', l: 'Mesafe', t: 'rng', u: 'cm', min: 2, max: 400, step: 1, live: true }],
    read: P => { const dist = P.p.dist != null ? P.p.dist : (P.p.d != null ? P.p.d : 50); return fx(dist, 0) + ' cm (yankı ' + si(dist * 2 / 34300, 's') + ')'; }, tx: 60, ty: 36,
    icon: () => `<circle cx="28" cy="28" r="20" fill="#c9cdd2" stroke="#888"/><circle cx="28" cy="28" r="12" fill="#333"/><circle cx="92" cy="28" r="20" fill="#c9cdd2" stroke="#888"/><circle cx="92" cy="28" r="12" fill="#333"/>`,
    outs(P, B, ix, st) { out(B, ix('Echo'), ix('GND'), ix('VCC'), vc => st.ok && st.echo ? vc : 0, 200); B.add({ t: 'R', a: ix('Trig'), b: ix('GND'), G: 1e-5 }); },
    stepX(P, S) {
      const d = P.p.dist != null ? P.p.dist : (P.p.d != null ? P.p.d : (P.st && P.st.dist != null ? P.st.dist : 50));
      P.p.d = d; P.p.dist = d;
      const st = P.st, w = d * 2 / 34300, ph = (S.t % 0.06);
      st.dist = d;
      st.echo = st.ok && ph > 0.0005 && ph < 0.0005 + w;
    },
    warnX: (P) => P._v33 ? ['Echo çıkışı 5 V seviyesinde; 3,3 V kartın pinine doğrudan bağlamayın (1 kΩ / 2 kΩ gerilim bölücü kullanın).'] : [],
    desc: '2–400 cm ultrasonik mesafe: Trig’e 10 µs darbe verilir, Echo pini mesafeyle orantılı süre HIGH olur (cm = süre[µs] / 58). 5 V ile çalışır; Echo 5 V çıkışı ESP32 için bölücü ister.' });
  digSens('pir', {
    n: 'PIR hareket sensörü (HC-SR501)', title: 'HC-SR501', tags: 'pir hc-sr501 motion hareket sensörü', col: '#1d6b3a', w: 90, h: 80, pins: pinsB(['VCC', 'OUT', 'GND'], 90, 80, 25, 20), I: 65e-6, vmin: 4.5, vmax: 20, vabs: 21, bus: [1],
    p: { m: false, motion: false }, ui: [{ k: 'm', l: 'Hareket var', t: 'tog', live: true }],
    read: P => (P.p.m || P.p.motion || (P.st && (P.st.m || P.st.motion))) ? 'HAREKET (OUT = 3,3 V)' : 'hareket yok', tx: 45, ty: 66,
    icon: P => { const m = (P.p.m || P.p.motion || (P.st && (P.st.m || P.st.motion))); return `<circle cx="45" cy="32" r="24" fill="${m ? '#fff6e0' : '#f2f2ee'}" stroke="#ccc"/><path d="M27 32h36M45 14v36M32 19l26 26M58 19L32 45" stroke="#ddd"/>`; },
    outs(P, B, ix, st) { out(B, ix('OUT'), ix('GND'), ix('VCC'), vc => st.ok && (P.p.m || P.p.motion || st.m || st.motion) ? 3.3 : 0, 1000); },
    click(P) { P.p.m = !P.p.m; P.p.motion = P.p.m; if (P.st) { P.st.m = P.p.m; P.st.motion = P.p.m; } return true; },
    desc: 'Pasif kızılötesi hareket sensörü: insan hareketinde OUT 3,3 V olur (ayarlanabilir 3 s–5 dk). 4,5–20 V besleme; çıkış 3,3 V olduğundan ESP32 ve Arduino ile uyumlu.' });
  digSens('ir-engel', {
    n: 'Kızılötesi engel sensörü (FC-51)', title: 'FC-51', tags: 'ir obstacle avoidance engel kızılötesi çizgi', col: '#1f4e9a', w: 90, h: 50, pins: side(['OUT', 'GND', 'VCC'], 'r', 90, 50, 5, 20).map(p => (p.n === 'GND' && (p.g = true), p)), I: 20e-3, vmin: 3.3, vmax: 5.5, vabs: 6, bus: [0],
    p: { e: false }, ui: [{ k: 'e', l: 'Engel var', t: 'tog', live: true }], read: P => P.p.e ? 'ENGEL (OUT = LOW)' : 'engel yok (OUT = HIGH)', tx: 46, ty: 30,
    icon: () => `<circle cx="10" cy="18" r="6" fill="#ddd"/><circle cx="10" cy="34" r="6" fill="#222"/>`,
    outs(P, B, ix, st) { B.add({ t: 'R', a: ix('VCC'), b: ix('OUT'), G: 1e-4 }); oc(B, ix('OUT'), ix('GND'), () => st.ok && P.p.e); },
    click(P) { P.p.e = !P.p.e; return true; },
    desc: 'IR verici + alıcı: 2–30 cm’de engel algılayınca OUT LOW olur (aktif düşük). Robot engel kaçma ve çizgi izleme.' });
  digSens('hall', {
    n: 'Hall etkisi sensörü A3144 (açık kolektör)', title: 'A3144', tags: 'hall a3144 magnet mıknatıs sensör', col: '#1d1d1d', w: 40, h: 40, pins: pinsB(['VCC', 'GND', 'OUT'], 40, 40, 10, 10), I: 4e-3, vmin: 4.5, vmax: 24, vabs: 26, bus: [2],
    p: { m: false }, ui: [{ k: 'm', l: 'Mıknatıs (S kutbu) yakın', t: 'tog', live: true }], read: P => P.p.m ? 'MIKNATIS (OUT LOW)' : 'yok (OUT açık)',
    draw: P => D.TO92('A3144', ['V', 'G', 'O']) + (P.p.m ? `<rect x="8" y="-12" width="24" height="8" fill="#2b5fc9"/><text x="20" y="-5" class="pl" font-size="6" text-anchor="middle" fill="#fff">S</text>` : ''),
    outs(P, B, ix, st) { oc(B, ix('OUT'), ix('GND'), () => st.ok && P.p.m); },
    click(P) { P.p.m = !P.p.m; return true; },
    desc: 'Dijital Hall anahtarı: mıknatısın güney kutbu yaklaşınca OUT LOW olur. Açık kolektör çıkış: OUT ile VCC arasına 10 kΩ pull-up gerekir (ya da INPUT_PULLUP).' });
  digSens('ttp223', {
    n: 'Dokunmatik buton (TTP223)', title: 'TTP223', tags: 'touch ttp223 dokunmatik kapasitif', col: '#b8262c', w: 60, h: 60, pins: pinsB(['GND', 'I/O', 'VCC'], 60, 60, 10, 20), I: 3e-3, vmin: 2, vmax: 5.5, vabs: 6, bus: [1], hold: true,
    read: P => P.st.on ? 'DOKUNULDU (HIGH)' : 'dokunulmadı', tx: 30, ty: 50,
    icon: P => `<circle cx="30" cy="22" r="14" fill="${P.st.on ? '#ffb0a0' : '#d65a4a'}" stroke="#fff" stroke-width="1.5"/>`,
    outs(P, B, ix, st) { out(B, ix('I/O'), ix('GND'), ix('VCC'), vc => st.ok && st.on ? vc : 0, 300); },
    click(P, down) { P.st = P.st || {}; P.st.on = (down === undefined) ? !P.st.on : !!down; return true; },
    desc: 'Kapasitif dokunma butonu: dokunulunca I/O = VCC (aktif yüksek). Basılı tutmak için üzerine tıklayıp tutun.' });
  digSens('joystick', {
    n: 'Joystick modülü (KY-023)', title: 'JOYSTICK', tags: 'joystick ky-023 analog kol', col: '#1d1d1d', w: 90, h: 90, pins: pinsL(['GND', '+5V', 'VRx', 'VRy', 'SW'], 90, 90, 15, 15), vcc: '+5V', I: 0.5e-3, vmin: 3, vmax: 5.5, vabs: 6, bus: [2, 3, 4], hold: true,
    p: { x: 50, y: 50 }, ui: [{ k: 'x', l: 'X ekseni', t: 'rng', u: '%', min: 0, max: 100, step: 1, live: true }, { k: 'y', l: 'Y ekseni', t: 'rng', u: '%', min: 0, max: 100, step: 1, live: true }],
    read: P => `X %${fx(P.p.x, 0)} · Y %${fx(P.p.y, 0)} · buton ${P.st.on ? 'BASILI' : 'serbest'}`, tx: 55, ty: 84,
    icon: P => `<circle cx="55" cy="44" r="28" fill="#333"/><circle cx="${55 + (P.p.x - 50) / 2.5}" cy="${44 + (P.p.y - 50) / 2.5}" r="15" fill="#555" stroke="#888"/>`,
    outs(P, B, ix, st) {
      const g = ix('GND'), v = ix('+5V');
      [['VRx', 'x'], ['VRy', 'y']].forEach(([pn, k]) => { B.add({ t: 'R', a: v, b: ix(pn), r: () => Math.max(50, 10e3 * (1 - P.p[k] / 100)) }); B.add({ t: 'R', a: ix(pn), b: g, r: () => Math.max(50, 10e3 * P.p[k] / 100) }); });
      B.add({ t: 'SW', a: ix('SW'), b: g, on: () => !!st.on, ron: 1, roff: 1e10 });
    },
    click(P, down) { P.st = P.st || {}; P.st.on = (down === undefined) ? !P.st.on : !!down; return true; },
    desc: 'İki eksenli analog joystick: iki adet 10 kΩ potansiyometre (VRx, VRy) ve basınca GND’ye çeken buton (SW, pull-up gerekir).' });
  digSens('adxl335', {
    n: 'ADXL335 analog ivmeölçer', title: 'ADXL335', tags: 'adxl335 accelerometer analog ivme', col: '#5b2a86', w: 80, h: 70, pins: pinsL(['VCC', 'X', 'Y', 'Z', 'GND'], 80, 70, 10, 13), I: 0.35e-3, vmin: 1.8, vmax: 3.6, vabs: 4, bus: [1, 2, 3],
    p: { pitch: 0, roll: 0 }, ui: [{ k: 'pitch', l: 'Yunuslama', t: 'rng', u: '°', min: -90, max: 90, step: 1, live: true }, { k: 'roll', l: 'Yuvarlanma', t: 'rng', u: '°', min: -180, max: 180, step: 1, live: true }],
    g(P) { const r = Math.PI / 180; return [-Math.sin(P.p.pitch * r), Math.sin(P.p.roll * r) * Math.cos(P.p.pitch * r), Math.cos(P.p.roll * r) * Math.cos(P.p.pitch * r)]; },
    read: P => LIB.adxl335.g(P).map((g, i) => 'XYZ'[i] + '=' + fx(g, 2) + ' g').join(' '), tx: 48, ty: 34,
    outs(P, B, ix, st) { ['X', 'Y', 'Z'].forEach((a, k) => out(B, ix(a), ix('GND'), ix('VCC'), vc => st.ok ? vc / 2 + 0.1 * vc * LIB.adxl335.g(P)[k] : 0, 32e3)); },
    desc: '3 eksen analog ivmeölçer ±3 g: her çıkış VCC/2 + 0,1·VCC/g (3,3 V’ta 330 mV/g). 1,8–3,6 V besleme (bazı GY-61 kartlarında regülatör vardır).' });
  digSens('toprak-nem', {
    n: 'Kapasitif toprak nem sensörü v1.2', title: 'SOIL v1.2', tags: 'soil moisture toprak nem kapasitif bitki sulama', col: '#1d1d1d', w: 50, h: 130, pins: pinsB(['GND', 'VCC', 'AOUT'], 50, 130, 5, 20), I: 5e-3, vmin: 3.3, vmax: 5.5, vabs: 6, bus: [2],
    p: { m: 40 }, ui: [{ k: 'm', l: 'Toprak nemi', t: 'rng', u: '%', min: 0, max: 100, step: 1, live: true }], read: P => '%' + fx(P.p.m, 0) + ' nem', tx: 25, ty: 30,
    draw: P => `<path d="M2 2h46v70l-23 50-23-50z" fill="#1d1d1d"/><path d="M8 80l17 38 17-38" fill="none" stroke="#c9a227"/>` + T(25, 20, 'SOIL', { a: 'middle', fs: 7, fill: '#eee', c: 'pttl' }) + T(25, 30, 'v1.2', { a: 'middle', fs: 6, fill: '#aaa', c: 'pl' }) + `<rect x="6" y="${126 - P.p.m * 0.5}" width="38" height="${P.p.m * 0.5}" fill="#6b4a2a" opacity=".5"/>` + ledDot(38, 60, P.st.ok, '#39d353'),
    outs(P, B, ix, st) { out(B, ix('AOUT'), ix('GND'), ix('VCC'), vc => st.ok ? Math.min(vc, 2.9 - 1.7 * P.p.m / 100) : 0, 10e3); },
    desc: 'Korozyona dayanıklı kapasitif nem sensörü: kuru toprakta AOUT ≈ 2,9 V, suda ≈ 1,2 V (ters orantılı). 3,3–5,5 V; ADC ile kalibre edin.' });
  digSens('su-seviye', {
    n: 'Su seviye sensörü', title: 'WATER', tags: 'water level su seviye sensörü', col: '#b8262c', w: 50, h: 120, pins: pinsB(['S', '+', '−'], 50, 120, 5, 20).map(p => (p.n === '−' && (p.g = true), p)), vcc: '+', I: 20e-3, vmin: 3, vmax: 5.5, vabs: 6, bus: [0],
    p: { l: 30 }, ui: [{ k: 'l', l: 'Su seviyesi', t: 'rng', u: '%', min: 0, max: 100, step: 1, live: true }], read: P => '%' + fx(P.p.l, 0),
    draw: P => { let s = `<rect x="4" y="2" width="42" height="112" rx="2" fill="#b8262c"/>`; for (let i = 0; i < 10; i++) s += `<rect x="${8 + i * 3.6}" y="8" width="1.6" height="70" fill="#d9b44a"/>`; return s + `<rect x="4" y="${78 - P.p.l * 0.7}" width="42" height="${P.p.l * 0.7}" fill="#2b9fd9" opacity=".5"/>` + ledDot(25, 96, P.st.ok, '#ff3a2a'); },
    pinGnd: '−',
    outs(P, B, ix, st) { out(B, ix('S'), B.pin(2), ix('+'), vc => st.ok ? vc * 0.85 * P.p.l / 100 : 0, 1000); },
    desc: 'Paralel iletken izli su seviye / sızıntı sensörü: suya battıkça S çıkışı artar. Korozyon nedeniyle yalnız ölçüm anında beslenmesi önerilir.' });
  // GND adı '−' olan için düzeltme
  LIB['su-seviye'].build = function (P, B) { const st = P.st; power(B, P, B.pin(1), B.pin(2), { I: 20e-3, vmin: 3 }); out(B, B.pin(0), B.pin(2), B.pin(1), vc => st.ok ? vc * 0.85 * P.p.l / 100 : 0, 1000); };
  LIB['su-seviye'].step = function (P, S) { powerStep(P, S, 1, 2, { vmin: 3, vmax: 5.5, vabs: 6 }); };
  D.def('gerilim-sensor', sens({
    n: 'Gerilim sensörü modülü (0–25 V)', w: 90, h: 60, tags: 'voltage sensor gerilim bölücü 25v modül',
    desc: 'Basit gerilim bölücü kartı: 30 kΩ + 7,5 kΩ (÷5). VCC/GND vidalı ucuna ölçülecek gerilim, S çıkışı ADC’ye. 5 V ADC ile 25 V, 3,3 V ADC ile ≈ 16,5 V’a kadar ölçer.',
    pins: [{ n: 'VCC (ölçülen +)', l: 'VCC', x: 0, y: 15, d: 'l' }, { n: 'GND (ölçülen −)', l: 'GND', x: 0, y: 45, d: 'l', g: true }, { n: 'S', x: 90, y: 10, d: 'r' }, { n: '+', l: '+ (boş)', x: 90, y: 30, d: 'r' }, { n: '−', x: 90, y: 50, d: 'r', g: true }],
    draw(P) { return board(P, { fill: '#b8262c', title: '0–25V', tx: 45, ty: 30, inner: `<rect x="4" y="6" width="20" height="48" fill="#2b5fbf"/>` }); },
    build(P, B) { const vin = B.pin(0), g = B.pin(1); B.add({ t: 'R', a: vin, b: B.pin(2), G: 1 / 30e3 }); B.add({ t: 'R', a: B.pin(2), b: g, G: 1 / 7500 }); B.add({ t: 'R', a: g, b: B.pin(4), G: 100 }); },
    info(P, S) { return [['Ölçülen', fx(S.vs(0) - S.vs(1), 2) + ' V'], ['S çıkışı', fx(S.vs(2) - S.vs(1), 3) + ' V (÷5)']]; }
  }));

  /* ======================================================================
     EKRANLAR
     ====================================================================== */
  function i2cDisp(id, o) {
    D.def(id, Object.assign({
      cat: 'cikis', ref: 'DS', dyn: true, w: o.w, h: o.h, tags: o.tags, desc: o.desc,
      pins: o.pins, bus: o.bus,
      p: { l1: o.l1, l2: o.l2 }, ui: [{ k: 'l1', l: '1. satır', t: 'txt' }, { k: 'l2', l: '2. satır', t: 'txt' }],
      draw(P) { return o.drawD(P, P.st.ok && P._bus !== false, P.st.ok); },
      build(P, B) { const ix = n => B.pin(o.pins.findIndex(p => p.n === n)); power(B, P, ix('VCC'), ix('GND'), { I: o.I, vmin: o.vmin }); },
      step(P, S) { const ix = n => o.pins.findIndex(p => p.n === n); powerStep(P, S, ix('VCC'), ix('GND'), o); },
      info(P) { return [['Besleme', fx(P.st.vcc || 0, 2) + ' V'], ['Durum', !P.st.ok ? 'kapalı' : P._bus === false ? 'enerjili ama SDA/SCL bir mikrodenetleyiciye bağlı değil' : 'çalışıyor'], ['I²C adresi', o.addr]]; },
      warn(P) { const w = powerWarn(P, o, o.title); if (P.st.ok && P._bus === false) w.push(o.title + ': SDA ve SCL’yi kartın I²C pinlerine bağlayın.'); return w; }
    }, o));
  }
  i2cDisp('lcd1602', {
    n: 'LCD 16×2 (I²C, PCF8574)', title: 'LCD1602', w: 200, h: 80, tags: 'lcd 1602 16x2 i2c ekran display pcf8574', I: 25e-3, vmin: 4.5, vmax: 5.5, vabs: 6.5, addr: '0x27 (veya 0x3F)', l1: 'Merhaba Dunya!', l2: 'Devre calisiyor',
    pins: side(['GND', 'VCC', 'SDA', 'SCL'], 'l', 200, 80, 10, 20).map(p => (p.n === 'GND' && (p.g = true), p)), bus: [2, 3],
    desc: '16 karakter × 2 satır LCD, arkasında PCF8574 I²C adaptörü: yalnız 4 kablo. 5 V ister (3,3 V’ta kontrast çok düşük). Arka ışık ≈ 20–25 mA. Mavi trimpot kontrastı ayarlar.',
    drawD(P, on, pw) {
      const bg = pw ? '#3c7de0' : '#203a5e', fg = '#e8f2ff';
      let s = `<rect x="0" y="0" width="200" height="80" rx="3" fill="#1f6b3a"/><rect x="14" y="10" width="180" height="60" rx="2" fill="#111"/><rect x="22" y="18" width="164" height="44" fill="${bg}"/>`;
      if (on) [P.p.l1, P.p.l2].forEach((l, k) => { s += `<text x="26" y="${36 + k * 18}" font-family="var(--f-mono)" font-size="13" fill="${fg}" letter-spacing="1.2">${D.esc(String(l || '').slice(0, 16))}</text>`; });
      else if (pw) for (let i = 0; i < 16; i++) s += `<rect x="${26 + i * 10}" y="24" width="8" height="13" fill="#5a90e8"/>`;
      return s + T(8, 76, 'I²C', { fs: 6, fill: '#cfc', c: 'pl' });
    }
  });
  i2cDisp('oled', {
    n: 'OLED 0,96" 128×64 (SSD1306, I²C)', title: 'OLED', w: 100, h: 90, tags: 'oled ssd1306 0.96 128x64 i2c ekran display', I: 20e-3, vmin: 3, vmax: 5.5, vabs: 6, addr: '0x3C', l1: 'Sicaklik', l2: '24.5 C',
    pins: side(['GND', 'VCC', 'SCL', 'SDA'], 't', 100, 90, 20, 20).map(p => (p.n === 'GND' && (p.g = true), p)), bus: [2, 3],
    desc: 'Monokrom 128×64 OLED, SSD1306 sürücü. 3,3–5 V, I²C 0x3C. Arka ışığı yoktur; yanan piksel sayısına göre 10–20 mA.',
    drawD(P, on) {
      let s = `<rect x="0" y="0" width="100" height="90" rx="3" fill="#1f4e9a"/><rect x="6" y="18" width="88" height="56" fill="#050505"/>`;
      if (on) { s += `<rect x="8" y="20" width="84" height="12" fill="#3ad8ff" opacity=".18"/><text x="10" y="30" font-family="var(--f-mono)" font-size="9" fill="#ffd21a">${D.esc(String(P.p.l1 || '').slice(0, 14))}</text><text x="10" y="56" font-family="var(--f-mono)" font-size="15" fill="#7fe8ff">${D.esc(String(P.p.l2 || '').slice(0, 9))}</text>`; }
      return s;
    }
  });
  D.def('tm1637', {
    n: '4 haneli 7 segment (TM1637)', cat: 'cikis', ref: 'DS', w: 140, h: 60, dyn: true, tags: 'tm1637 7 segment 4 digit saat ekran',
    desc: 'TM1637 sürücülü 4 haneli gösterge: CLK ve DIO iki dijital pine. 3,3–5 V, ≈ 30–80 mA (parlaklığa göre).',
    pins: side(['CLK', 'DIO', 'VCC', 'GND'], 'r', 140, 60, 15, 10).map(p => (p.n === 'GND' && (p.g = true), p)), bus: [0, 1],
    p: { t: '12:34' }, ui: [{ k: 't', l: 'Gösterilen', t: 'txt' }],
    draw(P) { const on = P.st.ok && P._bus !== false; return `<rect x="0" y="0" width="140" height="60" rx="2" fill="#1f4e9a"/><rect x="8" y="8" width="112" height="44" fill="#111"/>` + `<text x="64" y="44" text-anchor="middle" font-family="var(--f-mono)" font-size="30" font-weight="700" fill="${on ? '#ff2a1a' : '#331010'}"${on ? ' style="filter:drop-shadow(0 0 3px #ff2a1a)"' : ''}>${D.esc(on ? String(P.p.t).slice(0, 5) : '88:88')}</text>`; },
    build(P, B) { power(B, P, B.pin(2), B.pin(3), { I: 40e-3, vmin: 3 }); },
    step(P, S) { powerStep(P, S, 2, 3, { vmin: 3, vmax: 5.5, vabs: 6 }); },
    info(P) { return [['Durum', P.st.ok ? (P._bus === false ? 'CLK/DIO bağlı değil' : 'çalışıyor') : 'kapalı']]; }
  });

  /* ======================================================================
     RÖLE MODÜLÜ, MOSFET MODÜLLERİ, MOTOR SÜRÜCÜ, SEVİYE DÖNÜŞTÜRÜCÜ
     ====================================================================== */
  D.def('role-modul', {
    n: 'Röle modülü 1 kanal 5 V (optokuplörlü)', cat: 'anahtar', ref: 'K', w: 130, h: 80, dyn: true, tags: 'relay module röle modülü 1 kanal 5v aktif low srd',
    desc: 'Hazır röle kartı: transistör, serbest geçiş diyotu ve optokuplör dahil. Varsayılan AKTİF LOW: IN = LOW iken röle çeker. IN, VCC’ye seri 1 kΩ + LED üzerinden bağlıdır; 3,3 V kartla HIGH verince tam kapanmayabilir, VCC 5 V olmalı.',
    pins: side(['VCC', 'GND', 'IN'], 'l', 130, 80, 20, 20).map(p => (p.n === 'GND' && (p.g = true), p)).concat(side(['NO', 'COM', 'NC'], 'r', 130, 80, 20, 20)),
    iso: [[0, 1, 2], [3, 4, 5]],
    p: { trig: 'low' }, ui: [{ k: 'trig', l: 'Tetikleme jumper’ı', t: 'sel', o: [['low', 'LOW seviye (varsayılan)'], ['high', 'HIGH seviye']] }],
    draw(P) {
      const on = P.st.on;
      return `<rect x="0" y="0" width="130" height="80" rx="3" fill="#1f4e9a"/><rect x="44" y="10" width="56" height="52" rx="2" fill="#2563c9"/>` + T(72, 32, 'SRD-05VDC', { a: 'middle', fs: 6.5, fill: '#fff', c: 'pl', w: 700 }) + T(72, 42, '10A 250V', { a: 'middle', fs: 6, fill: '#dde', c: 'pl' }) +
        `<rect x="104" y="12" width="20" height="56" fill="#2a7ad9"/>` + ledDot(22, 70, P.st.pw, '#ff3a2a') + ledDot(34, 70, on, '#39d353') + T(72, 74, on ? 'ÇEKTİ (COM–NO)' : 'BIRAKTI (COM–NC)', { a: 'middle', fs: 6.5, fill: '#fff', c: 'pl' }) + `<path d="M110 40L${on ? 118 : 118} ${on ? 22 : 58}" stroke="#ffd" stroke-width="1.5"/>`;
    },
    build(P, B) {
      const vcc = B.pin(0), g = B.pin(1), inp = B.pin(2), st = P.st;
      // IN ← 1 kΩ + gösterge LED + opto LED ← VCC  (aktif LOW)
      const m = B.node();
      B.add({ t: 'R', a: vcc, b: m, G: 1e-3 });
      const d = diode(B, m, inp, { is: D.isFor(3.0, 0.004, 2.2), n: 2.2, rs: 10 });
      P._e = { d };
      if (P.p.trig === 'high') { B.add({ t: 'R', a: inp, b: g, G: 1 / 10e3 }); }
      B.add({ t: 'BI', a: vcc, b: g, lag: true, s: [vcc, g], f: V => (st.on ? 72e-3 : 0) + (V[0] - V[1] > 1 ? 1e-3 : 0) });
      B.add({ t: 'SW', a: B.pin(4), b: B.pin(3), on: () => !!st.on, ron: 0.03, roff: 1e10 });
      B.add({ t: 'SW', a: B.pin(4), b: B.pin(5), on: () => !st.on, ron: 0.03, roff: 1e10 });
    },
    step(P, S) {
      const st = P.st, vcc = S.v(0) - S.v(1), vin = S.v(2) - S.v(1), iopto = S.el(P._e.d);
      st.pw = vcc > 3;
      const act = P.p.trig === 'low' ? iopto > 0.6e-3 : vin > 2.5;
      st.on = vcc > 3.7 && act;
    },
    info(P, S) { return [['VCC', fx(S.vs(0) - S.vs(1), 2) + ' V'], ['IN gerilimi', fx(S.vs(2) - S.vs(1), 2) + ' V'], ['IN pininden akan akım', si(S.is(2), 'A')], ['Röle', P.st.on ? 'ÇEKTİ: COM–NO kapalı' : 'BIRAKTI: COM–NC kapalı'], ['Kontak akımı', si(S.is(4), 'A')]]; },
    warn(P, S) { const w = []; const v = S.vs(0) - S.vs(1); if (v > 0.5 && v < 4.2) w.push('Röle modülü VCC’si düşük: 5 V röle güvenilir çekmez.'); if (P.p.trig === 'low' && S.vs(2) - S.vs(1) > 2 && S.vs(2) - S.vs(1) < v - 1.2) w.push('IN pini HIGH ama VCC’den belirgin düşük (ör. 3,3 V kart + 5 V modül): röle tam bırakmayabilir.'); return w; }
  });
  D.def('irf520-modul', {
    n: 'IRF520 MOSFET sürücü modülü', cat: 'yari', ref: 'U', w: 120, h: 70, dyn: true, tags: 'irf520 mosfet module sürücü modül pwm',
    desc: 'Popüler mor/kırmızı IRF520 kartı. SIG pini kapıya 1 kΩ ile bağlı, V+ = VIN. IRF520 lojik seviye değildir: 5 V sinyalle akım ≈ 1 A’de sınırlanır ve ısınır; 3,3 V’ta neredeyse hiç açılmaz. Gerçek davranışı görmek için deneyin.',
    pins: side(['SIG', 'VCC', 'GND'], 'l', 120, 70, 15, 20).map(p => (p.n === 'GND' && (p.g = true), p)).concat([{ n: 'V+ (yük +)', l: 'V+', x: 120, y: 10, d: 'r' }, { n: 'V− (yük −)', l: 'V−', x: 120, y: 27, d: 'r' }, { n: 'VIN', x: 120, y: 44, d: 'r' }, { n: 'GND (güç)', l: 'GND', x: 120, y: 61, d: 'r', g: true }]),
    draw(P) { return board(P, { fill: '#5b2a86', title: 'IRF520', sub: 'MOS module', tx: 56, ty: 32, inner: `<rect x="70" y="40" width="22" height="22" fill="#1d1d1d"/>` }) + ledDot(30, 60, P.st.led, '#ff3a2a'); },
    build(P, B) {
      const sig = B.pin(0), g1 = B.pin(2), vp = B.pin(3), vm = B.pin(4), vin = B.pin(5), g2 = B.pin(6), gate = B.node();
      B.add({ t: 'R', a: g1, b: g2, G: 100 }); B.add({ t: 'R', a: vp, b: vin, G: 100 });
      B.add({ t: 'R', a: sig, b: gate, G: 1e-3 }); B.add({ t: 'R', a: gate, b: g2, G: 1e-4 });
      B.add({ t: 'M', d: vm, g: gate, s: g2, pol: 1, vth: 3.2, kp: 0.55, lam: 0.01 });
      diode(B, g2, vm, { is: 1e-10, n: 1.5, rs: 0.02 });
    },
    step(P, S) { P.st.led = S.v(0) - S.v(2) > 2; P.st.pd = Math.abs((S.v(4) - S.v(6)) * S.i(4)); },
    info(P, S) { const id = S.is(4), vds = S.vs(4) - S.vs(6); return [['SIG', fx(S.vs(0) - S.vs(2), 2) + ' V'], ['Yük akımı', si(id, 'A')], ['MOSFET üzerinde düşen', fx(vds, 2) + ' V'], ['MOSFET ısı kaybı', si(Math.abs(id * vds), 'W')]]; },
    warn(P, S) { const w = [], id = Math.abs(S.is(4)), vds = Math.abs(S.vs(4) - S.vs(6)); if (id > 0.1 && vds > 1) w.push(`IRF520 tam açılmıyor (${fx(vds, 1)} V düşüyor, ${si(id * vds, 'W')} ısı): lojik seviye MOSFET’li modül (AOD4184, IRLZ44N) kullanın.`); return w; }
  });
  D.def('mos-d4184', {
    n: 'Çift MOSFET sürücü modülü (AOD4184)', cat: 'yari', ref: 'U', w: 120, h: 70, dyn: true, tags: 'aod4184 d4184 mosfet trigger module lojik 15a',
    desc: 'Lojik seviye çift AOD4184 MOSFET kartı: 3,3 / 5 V PWM ile 15 A’e kadar DC yük (motor, LED şerit, ısıtıcı) sürer. TRIG/PWM + GND kontrol, DC+ / DC− giriş, OUT+ / OUT− yük.',
    pins: side(['TRIG/PWM', 'GND'], 'l', 120, 70, 20, 30).map(p => (p.n === 'GND' && (p.g = true), p)).concat([{ n: 'DC+', x: 120, y: 10, d: 'r' }, { n: 'DC−', x: 120, y: 27, d: 'r', g: true }, { n: 'OUT+', x: 120, y: 44, d: 'r' }, { n: 'OUT−', x: 120, y: 61, d: 'r' }]),
    draw(P) { return board(P, { fill: '#1f4e9a', title: 'D4184', sub: '2× AOD4184', tx: 56, ty: 32, inner: chip(20, 44, 18, 14, '') + chip(44, 44, 18, 14, '') }) + ledDot(80, 60, P.st.led, '#ff3a2a'); },
    build(P, B) {
      const trig = B.pin(0), g1 = B.pin(1), dcp = B.pin(2), dcm = B.pin(3), op = B.pin(4), om = B.pin(5), gate = B.node();
      B.add({ t: 'R', a: dcp, b: op, G: 100 }); B.add({ t: 'R', a: trig, b: gate, G: 1e-2 }); B.add({ t: 'R', a: gate, b: dcm, G: 1e-5 });
      // optokuplörsüz sürümde kontrol GND ile güç GND ortaktır
      B.add({ t: 'R', a: g1, b: dcm, G: 10 });
      B.add({ t: 'M', d: om, g: gate, s: dcm, pol: 1, vth: 1.7, kp: 60, lam: 0.01 });
      diode(B, om, dcp, { is: 1e-8, n: 1.5, rs: 0.05 });
    },
    step(P, S) { P.st.led = S.v(0) - S.v(1) > 1.5; },
    info(P, S) { return [['Yük akımı', si(S.is(5), 'A')], ['MOSFET düşümü', fx(S.vs(5) - S.vs(3), 3) + ' V']]; }
  });
  D.def('l298n', {
    n: 'L298N çift motor sürücü', cat: 'cikis', ref: 'U', w: 160, h: 150, dyn: true, tags: 'l298n motor driver h-bridge h köprüsü sürücü',
    desc: 'Çift H köprüsü: iki DC motoru ileri/geri sürer (2 A/kanal). IN1–IN2 motor A yönü, ENA hız (PWM; jumper takılıysa tam hız). L298N bipolar olduğundan ≈ 2–3 V kaybeder: 12 V besleme motora ≈ 10 V verir. 12 V > 7 V ve 5V-EN jumper’ı takılıyken 5V pini 5 V çıkış verir.',
    pins: [{ n: 'OUT1', x: 0, y: 30, d: 'l' }, { n: 'OUT2', x: 0, y: 50, d: 'l' }, { n: 'OUT3', x: 160, y: 30, d: 'r' }, { n: 'OUT4', x: 160, y: 50, d: 'r' },
      { n: '12V (VS)', l: '12V', x: 20, y: 150, d: 'b' }, { n: 'GND', x: 40, y: 150, d: 'b', g: true }, { n: '5V', x: 60, y: 150, d: 'b' },
      { n: 'ENA', x: 80, y: 150, d: 'b' }, { n: 'IN1', x: 95, y: 150, d: 'b' }, { n: 'IN2', x: 110, y: 150, d: 'b' }, { n: 'IN3', x: 125, y: 150, d: 'b' }, { n: 'IN4', x: 140, y: 150, d: 'b' }, { n: 'ENB', x: 155, y: 150, d: 'b' }],
    p: { jA: true, jB: true, j5: true }, ui: [{ k: 'jA', l: 'ENA jumper’ı takılı (tam hız)', t: 'tog' }, { k: 'jB', l: 'ENB jumper’ı takılı', t: 'tog' }, { k: 'j5', l: '5V-EN jumper’ı (dahili regülatör)', t: 'tog' }],
    draw(P) {
      const st = P.st;
      return `<rect x="0" y="0" width="160" height="140" rx="3" fill="#b8262c"/><rect x="50" y="6" width="60" height="50" fill="#1d1d1d"/><path d="M52 8h56M52 14h56M52 20h56M52 26h56M52 32h56" stroke="#333"/>` + T(80, 66, 'L298N', { a: 'middle', fs: 9, fill: '#fff', c: 'pttl', w: 700 }) +
        `<rect x="2" y="20" width="16" height="40" fill="#2b5fbf"/><rect x="142" y="20" width="16" height="40" fill="#2b5fbf"/><rect x="10" y="114" width="58" height="22" fill="#2b5fbf"/>` + ['OUT1', 'OUT2'].map((n, i) => T(22, 33 + i * 20, n, { fs: 6, fill: '#fff', c: 'pl' })).join('') + ['OUT3', 'OUT4'].map((n, i) => T(138, 33 + i * 20, n, { a: 'end', fs: 6, fill: '#fff', c: 'pl' })).join('') +
        ['12V', 'GND', '5V'].map((n, i) => T(20 + i * 20, 110, n, { a: 'middle', fs: 6, fill: '#fff', c: 'pl' })).join('') + ['ENA', 'IN1', 'IN2', 'IN3', 'IN4', 'ENB'].map((n, i) => T([80, 95, 110, 125, 140, 155][i], 132, n, { a: 'middle', fs: 5, fill: '#fff', c: 'pl', rot: -90 })).join('') +
        ledDot(130, 100, st.pw, '#ff3a2a') + T(80, 86, st.dirA || '', { a: 'middle', fs: 7, fill: '#ffd', c: 'pl' }) + T(80, 96, st.dirB || '', { a: 'middle', fs: 7, fill: '#ffd', c: 'pl' });
    },
    build(P, B) {
      const st = P.st, vs = B.pin(4), g = B.pin(5), v5 = B.pin(6), xin = i => B.pin(i);
      // dahili 78M05
      const reg = B.add({ t: 'BV', a: v5, b: g, r: 0.3, s: [vs, g], f: V => P.p.j5 ? Math.max(0, smin(5, V[0] - V[1] - 2, 0.05)) : 0 });
      B.add({ t: 'SW', a: v5, b: B.node(), on: () => false, ron: 1, roff: 1e12 });
      B.add({ t: 'R', a: vs, b: g, G: 1 / 400 });    // boşta ≈ 30 mA (12 V)
      // girişler: ≈ 100 µA (TTL)
      [7, 8, 9, 10, 11, 12].forEach(i => B.add({ t: 'R', a: xin(i), b: g, G: 1 / 47e3 }));
      const outs = [[0, 8, 7, 'jA'], [1, 9, 7, 'jA'], [2, 10, 12, 'jB'], [3, 11, 12, 'jB']];
      P._e = { outs: [] };
      outs.forEach(([o, inp, en, j], k) => {
        const m = B.node();
        const hi = () => (st.in || [])[inp] > 2.3, enOn = () => P.p[j] || (st.in || [])[en] > 2.3;
        const bv = B.add({ t: 'BV', a: m, b: g, r: 0.4, lag: true, s: [vs, g], f: V => hi() ? Math.max(0, V[0] - V[1] - 1.8) : 1.2 });
        B.add({ t: 'SW', a: B.pin(o), b: m, on: () => enOn() && (st.vs || 0) > 4, ron: 0.01, roff: 1e9 });
        P._e.outs.push(bv);
        // serbest geçiş diyotları (L298 harici diyotları)
        diode(B, B.pin(o), vs, { is: 7e-9, n: 1.85, rs: 0.05 }); diode(B, g, B.pin(o), { is: 7e-9, n: 1.85, rs: 0.05 });
      });
      // yüksek taraf akımı VS’den
      B.add({ t: 'BI', a: vs, b: g, lag: true, f: (V, t, x) => P._e.outs.reduce((s, bv) => s + Math.max(0, -x[bv.k]), 0) });
    },
    step(P, S) {
      const st = P.st; st.in = []; for (let i = 0; i < 13; i++) st.in[i] = S.v(i) - S.v(5);
      st.vs = S.v(4) - S.v(5); st.pw = st.vs > 4;
      const dir = (a, b, en) => !en ? 'serbest' : a === b ? 'fren' : a ? 'ileri' : 'geri';
      st.dirA = 'A: ' + dir(st.in[8] > 2.3, st.in[9] > 2.3, P.p.jA || st.in[7] > 2.3);
      st.dirB = 'B: ' + dir(st.in[10] > 2.3, st.in[11] > 2.3, P.p.jB || st.in[12] > 2.3);
    },
    info(P, S) { return [['Besleme VS', fx(S.vs(4) - S.vs(5), 2) + ' V · ' + si(S.is(4), 'A')], ['Motor A (OUT1−OUT2)', fx(S.vs(0) - S.vs(1), 2) + ' V · ' + si(S.is(0), 'A') + ' · ' + (P.st.dirA || '')], ['Motor B (OUT3−OUT4)', fx(S.vs(2) - S.vs(3), 2) + ' V · ' + si(S.is(2), 'A') + ' · ' + (P.st.dirB || '')], ['5V pini', fx(S.vs(6) - S.vs(5), 2) + ' V']]; },
    warn(P, S) { const w = []; if (Math.abs(S.is(0)) > 2 || Math.abs(S.is(2)) > 2) w.push('Kanal akımı 2 A sınırını aşıyor.'); if (S.vs(4) - S.vs(5) > 35) w.push('VS 35 V sınırını aşıyor.'); if (P.p.j5 && S.vs(4) - S.vs(5) > 12.5) w.push('VS > 12 V iken 5V-EN jumper’ını çıkarın (dahili regülatör aşırı ısınır).'); return w; }
  });
  D.def('seviye-donust', {
    n: 'Seviye dönüştürücü 4 kanal (BSS138)', cat: 'yari', ref: 'U', w: 110, h: 110, tags: 'level shifter logic level converter seviye dönüştürücü 3.3v 5v bss138 i2c',
    desc: 'Çift yönlü 3,3 V ↔ 5 V dönüştürücü: her kanal bir BSS138 N-MOSFET ve iki 10 kΩ pull-up. LV’ye 3,3 V, HV’ye 5 V, GND’ler ortak. I²C ve dijital sinyaller için (hızlı SPI için değil).',
    pins: side(['LV1', 'LV2', 'LV', 'GND', 'LV3', 'LV4'], 'l', 110, 110, 10, 18).concat(side(['HV1', 'HV2', 'HV', 'GND2', 'HV3', 'HV4'], 'r', 110, 110, 10, 18)).map(p => ((p.n === 'GND' || p.n === 'GND2') && (p.g = true), p.n === 'GND2' && (p.l = 'GND'), p)),
    draw(P) { return board(P, { fill: '#b8262c', title: 'LLC', sub: 'BSS138 ×4', tx: 55, ty: 50, inner: [0, 1, 2, 3].map(i => chip(42, 12 + i * 24, 26, 12, '')).join('') }); },
    build(P, B) {
      const lv = B.pin(2), hv = B.pin(8), g = B.pin(3); B.add({ t: 'R', a: g, b: B.pin(9), G: 100 });
      [[0, 6], [1, 7], [4, 10], [5, 11]].forEach(([l, h]) => {
        B.add({ t: 'R', a: lv, b: B.pin(l), G: 1e-4 }); B.add({ t: 'R', a: hv, b: B.pin(h), G: 1e-4 });
        B.add({ t: 'M', d: B.pin(h), g: lv, s: B.pin(l), pol: 1, vth: 1.3, kp: 0.6, lam: 0 });
        diode(B, B.pin(l), B.pin(h), { is: 1e-11, n: 1.5, rs: 1 });
      });
    },
    info(P, S) { return [['LV / HV', fx(S.vs(2) - S.vs(3), 2) + ' V / ' + fx(S.vs(8) - S.vs(3), 2) + ' V'], ['Kanal 1', fx(S.vs(0) - S.vs(3), 2) + ' V ↔ ' + fx(S.vs(6) - S.vs(3), 2) + ' V']]; }
  });

  /* ======================================================================
     HABERLEŞME VE DİĞER MODÜLLER
     ====================================================================== */
  function comm(id, o) {
    const rd = o.read; delete o.read;
    D.def(id, Object.assign({
      cat: 'iletisim', ref: 'U', dyn: true, w: o.w || 100, h: o.h || 80,
      draw(P) { return board(P, { fill: o.col, title: o.title, sub: o.sub, tx: o.tx, ty: o.ty, inner: o.icon ? o.icon(P) : '' }) + ledDot((o.w || 100) - 12, 10, P.st.ok, '#ff3a2a') + (P.st.dmg ? T((o.w || 100) / 2, (o.h || 80) / 2 + 20, 'YANDI', { a: 'middle', fs: 10, fill: '#ff6a4a', c: 'pttl', w: 800 }) : ''); },
      build(P, B) { const ix = n => B.pin(o.pins.findIndex(p => p.n === n)); power(B, P, ix(o.vcc || 'VCC'), ix('GND'), { I: o.I, vmin: o.vmin }); },
      step(P, S) { const ix = n => o.pins.findIndex(p => p.n === n); powerStep(P, S, ix(o.vcc || 'VCC'), ix('GND'), o); if (o.lvl) { P.st.hiIn = o.lvl.some(n => S.v(ix(n)) - S.v(ix('GND')) > 3.8); } },
      read(P) { return P.st.ok ? rd : (P.st.dmg ? 'YANDI' : 'çalışmıyor'); },
      info(P) { return [['Besleme', fx(P.st.vcc || 0, 2) + ' V (izin verilen ' + o.vmin + '–' + o.vmax + ' V)'], ['Tüketim', si(o.I, 'A') + (o.peak ? ' · tepe ' + si(o.peak, 'A') : '')], ['Durum', LIB[id].read(P)]]; },
      warn(P) { const w = powerWarn(P, o, o.title); if (o.lvl && P.st.hiIn) w.push(o.title + ' veri pinine 3,3 V üstü sinyal geliyor: 5 V kartla seviye dönüştürücü / bölücü kullanın.'); return w; }
    }, o));
  }
  const pinsC = (names, w, h, st, pitch, d) => side(names, d || 'l', w, h, st, pitch).map(p => (p.n === 'GND' && (p.g = true), p));
  comm('hc05', { n: 'HC-05 Bluetooth modülü', title: 'HC-05', sub: 'Bluetooth 2.0', col: '#1f4e9a', w: 120, h: 80, tx: 70, ty: 36, tags: 'hc-05 hc-06 bluetooth seri uart', pins: pinsC(['STATE', 'RXD', 'TXD', 'GND', 'VCC', 'EN'], 120, 80, 10, 12), I: 40e-3, vmin: 3.6, vmax: 6, vabs: 7, lvl: ['RXD'], read: 'eşleşmeye hazır (UART 9600 bps)', bus: [1, 2], desc: 'Klasik Bluetooth seri port modülü. VCC 3,6–6 V (kart üzerinde regülatör), ama RXD pini 3,3 V’tur: Arduino TX → 1 kΩ/2 kΩ bölücü → RXD.' });
  comm('nrf24', { n: 'nRF24L01+ 2,4 GHz telsiz', title: 'nRF24L01+', col: '#1d1d1d', w: 110, h: 70, tx: 70, ty: 40, tags: 'nrf24l01 2.4ghz rf telsiz spi', pins: pinsC(['GND', 'VCC', 'CE', 'CSN', 'SCK', 'MOSI', 'MISO', 'IRQ'], 110, 70, 7, 8), I: 13e-3, peak: 0.12, vmin: 1.9, vmax: 3.6, vabs: 3.9, read: 'SPI hazır', bus: [2, 3, 4, 5, 6], desc: '2,4 GHz telsiz, SPI. VCC YALNIZ 1,9–3,6 V: Arduino’nun 5V pinine bağlamak modülü yakar. VCC–GND arasına 10–100 µF kondansatör önerilir. SPI pinleri 5 V toleranslıdır.' });
  comm('rc522', { n: 'RC522 RFID okuyucu (13,56 MHz)', title: 'RC522', sub: 'RFID', col: '#1f4e9a', w: 130, h: 110, tx: 75, ty: 50, tags: 'rc522 rfid mfrc522 nfc kart okuyucu spi', pins: pinsC(['SDA', 'SCK', 'MOSI', 'MISO', 'IRQ', 'GND', 'RST', '3.3V'], 130, 110, 10, 13), vcc: '3.3V', I: 13e-3, vmin: 2.5, vmax: 3.6, vabs: 4, read: 'kart bekleniyor', bus: [0, 1, 2, 3], icon: () => `<rect x="40" y="14" width="80" height="80" rx="6" fill="none" stroke="#d9b44a" stroke-width="2"/>`, desc: 'MIFARE kart okuyucu, SPI. 3,3 V ile beslenir (5 V verilirse yanar).' });
  comm('neo6m', { n: 'NEO-6M GPS modülü', title: 'NEO-6M', sub: 'GPS', col: '#1f4e9a', w: 100, h: 80, tx: 60, ty: 34, tags: 'gps neo-6m ublox konum uart', pins: pinsC(['VCC', 'RX', 'TX', 'GND'], 100, 80, 15, 16), I: 45e-3, vmin: 3, vmax: 5.5, vabs: 6, read: '39,93° K 32,86° D (Ankara) · 7 uydu', bus: [1, 2], desc: 'u-blox GPS alıcı, UART 9600 bps, NMEA. Kart üzerinde regülatör var (3–5 V).' });
  comm('sd-modul', { n: 'Micro SD kart modülü', title: 'microSD', col: '#1f4e9a', w: 100, h: 90, tx: 60, ty: 40, tags: 'sd card micro sd kart spi datalogger', pins: pinsC(['GND', 'VCC', 'MISO', 'MOSI', 'SCK', 'CS'], 100, 90, 10, 14), I: 30e-3, peak: 0.1, vmin: 4.5, vmax: 5.5, vabs: 6, read: 'kart takılı (FAT32)', bus: [2, 3, 4, 5], desc: 'SPI micro SD adaptörü; 5 V sürümünde 3,3 V LDO ve seviye dönüştürücü vardır.' });
  comm('sim800l', { n: 'SIM800L GSM/GPRS modülü', title: 'SIM800L', col: '#b8262c', w: 100, h: 90, tx: 60, ty: 40, tags: 'sim800l gsm gprs sms 2g', pins: pinsC(['NET', 'VCC', 'RST', 'RXD', 'TXD', 'GND'], 100, 90, 10, 14), I: 0.2, peak: 2, vmin: 3.4, vmax: 4.4, vabs: 4.7, read: 'şebekeye kayıtlı (SMS hazır)', bus: [3, 4], desc: 'GSM modülü: VCC 3,4–4,4 V (Li-ion hücre ideal), iletimde 2 A tepe akım çeker. 5 V verilirse yanar; ince kablo ve 3,3 V LDO ile çalışmaz.' });
  comm('ds3231', { n: 'DS3231 gerçek zaman saati (RTC)', title: 'DS3231', sub: 'RTC', col: '#1f4e9a', w: 100, h: 80, tx: 62, ty: 34, tags: 'ds3231 rtc saat zaman i2c', pins: pinsC(['32K', 'SQW', 'SCL', 'SDA', 'VCC', 'GND'], 100, 80, 10, 12), I: 0.2e-3, vmin: 2.3, vmax: 5.5, vabs: 6, get read() { const d = new Date(); return d.toLocaleDateString('tr-TR') + ' ' + d.toLocaleTimeString('tr-TR'); }, bus: [2, 3], icon: () => `<circle cx="70" cy="58" r="12" fill="#c9cdd2"/>`, desc: 'Sıcaklık kompanzasyonlu hassas RTC (±2 ppm), I²C 0x68, CR2032 yedek pil yuvalı.' });
  comm('ws2812', { n: 'WS2812B adreslenebilir RGB LED (8’li çubuk)', title: 'WS2812B ×8', col: '#1d1d1d', w: 160, h: 40, tx: 80, ty: 36, tags: 'ws2812b neopixel adreslenebilir rgb led şerit', pins: [{ n: 'DIN', x: 0, y: 10, d: 'l' }, { n: 'VCC', l: '5V', x: 0, y: 20, d: 'l' }, { n: 'GND', x: 0, y: 30, d: 'l', g: true }], I: 0.15, vmin: 3.5, vmax: 5.5, vabs: 6, read: '8 LED · tümü beyaz %30 parlaklık', bus: [0],
    icon: P => { let s = ''; for (let i = 0; i < 8; i++) s += `<rect x="${14 + i * 18}" y="6" width="12" height="12" fill="${P.st.ok && P._bus !== false ? 'hsl(' + i * 45 + ' 100% 60%)' : '#333'}"/>`; return s; }, desc: 'Tek veri hatlı adreslenebilir RGB LED: her LED tam beyazda ≈ 60 mA. 8 LED × 60 mA = 0,5 A: büyük şeritleri kart pininden değil harici 5 V kaynaktan besleyin; DIN’e 330 Ω seri direnç önerilir.' });

  /* ======================================================================
     YÜKSEK AKIM KONNEKTÖRLERİ VE HEADER DİZİLERİ
     XT60, XT90, PCB Klemens (2/3 kutup), Breakaway Header Pin
     ====================================================================== */

  // XT60: 60A yüksek akım konnektör çifti
  D.def('xt60', {
    n: 'XT60 yüksek akım konnektörü (60 A)', cat: 'guc', ref: 'J', w: 70, h: 50, dyn: true,
    tags: 'xt60 connector konnektör batarya esc lipo power güç 60a amper bullet',
    desc: 'Orijinal sarı naylon gövdeli XT60 yüksek akım konnektör çifti: 60 A sürekli (100 A anlık tepe). 3,5 mm altın kaplama bullet pinler, ters polariteyi engelleyen pahlı köşe profili. LiPo batarya ve ESC güç bağlantılarında standarttır.',
    pins: [{ n: '+', l: '+', x: 0, y: 25, d: 'l' }, { n: '−', l: '−', x: 70, y: 25, d: 'r', g: true }],
    label: () => 'XT60 60A',
    draw(P) {
      const i = P.st && P.st.i ? P.st.i : 0;
      const glow = i > 0.05 ? `<circle cx="26" cy="25" r="8" fill="none" stroke="#ff8800" stroke-width="1.8" opacity="0.85"/><circle cx="48" cy="25" r="8" fill="none" stroke="#ff8800" stroke-width="1.8" opacity="0.85"/>` : '';
      return lead(0, 25, 6, 25) + lead(64, 25, 70, 25) +
        `<rect x="6" y="21" width="7" height="8" rx="2" fill="#cc2222"/><rect x="57" y="21" width="7" height="8" rx="2" fill="#1b1b1b"/>` +
        `<path d="M17 12 L56 12 A4 4 0 0 1 60 16 L60 34 A4 4 0 0 1 56 38 L17 38 L9 30 L9 20 Z" fill="#e8b724" stroke="#c49618" stroke-width="1.5"/>` +
        `<rect x="18" y="15" width="37" height="20" rx="2" fill="#c49618" opacity="0.35"/>` +
        `<circle cx="26" cy="25" r="5.2" fill="#deb355" stroke="#997520" stroke-width="1.2"/><path d="M23.5 25h5M26 22.5v5" stroke="#755610"/>` +
        `<circle cx="48" cy="25" r="5.2" fill="#deb355" stroke="#997520" stroke-width="1.2"/><path d="M45.5 25h5M48 22.5v5" stroke="#755610"/>` +
        T(26, 9.5, '+', { a: 'middle', fs: 9, fill: '#c42020', c: 'pl', w: 800 }) +
        T(48, 9.5, '−', { a: 'middle', fs: 10, fill: '#222', c: 'pl', w: 800 }) +
        T(37, 46, 'XT60 60A', { a: 'middle', fs: 6, fill: '#444', c: 'pl', w: 700 }) +
        glow;
    },
    build(P, B) {
      B.add({ t: 'R', a: B.pin(0), b: B.pin(1), G: 1e-7 });
    },
    step(P, S) {
      const st = P.st;
      const getI = pr => Math.abs((pr.P._is && pr.P._is[pr.i]) || (pr.P._ic && pr.P._ic[pr.i]) || 0);
      let maxI = Math.abs(S.i(0));
      const p0 = S.peers(0), p1 = S.peers(1);
      if (p0) { for (const pr of p0) if (pr.P) maxI = Math.max(maxI, getI(pr)); }
      if (p1) { for (const pr of p1) if (pr.P) maxI = Math.max(maxI, getI(pr)); }
      st.i = maxI;
      st.v = Math.abs(S.v(0) - S.v(1));
    },
    info(P, S) {
      const i = P.st && P.st.i ? P.st.i : Math.abs(S.is(0));
      return [
        ['Anma akımı', '60 A (sürekli) · 100 A (tepe)'],
        ['Geçen akım', si(i, 'A')],
        ['Gerilim [+ / −]', fx(P.st.v || 0, 2) + ' V'],
        ['Kontak direnci', '≈ 0,8 mΩ'],
        ['İletim kaybı (I²·R)', si(Math.pow(i, 2) * 0.8e-3, 'W')]
      ];
    },
    warn(P) {
      const w = [];
      if ((P.st.i || 0) > 60) w.push(`XT60 akımı anma sınırını (60 A) aşıyor (${fx(P.st.i, 1)} A): aşırı ısınma ve kontak erimesi riski!`);
      return w;
    }
  });

  // XT90: 90A ağır hizmet Anti-Spark konnektör
  D.def('xt90', {
    n: 'XT90 ağır hizmet konnektörü (90 A, Anti-Spark)', cat: 'guc', ref: 'J', w: 80, h: 55, dyn: true,
    tags: 'xt90 connector konnektör batarya esc lipo power güç 90a anti-spark kıvılcım bullet',
    desc: 'Ağır hizmet XT90-S konnektör: 90 A sürekli (120 A tepe), 4,5 mm kalın altın bullet pinler. Negatif kutuptaki dahili dirençli yeşil bilezik (anti-spark), 6S–12S yüksek gerilimli LiPo bataryalar takılırken ark oluşmasını ve pin erimesini engeller.',
    pins: [{ n: '+', l: '+', x: 0, y: 27, d: 'l' }, { n: '−', l: '−', x: 80, y: 27, d: 'r', g: true }],
    label: () => 'XT90 90A',
    draw(P) {
      const i = P.st && P.st.i ? P.st.i : 0;
      const glow = i > 0.05 ? `<circle cx="30" cy="27" r="9" fill="none" stroke="#ff8800" stroke-width="2" opacity="0.85"/><circle cx="56" cy="27" r="9" fill="none" stroke="#ff8800" stroke-width="2" opacity="0.85"/>` : '';
      return lead(0, 27, 7, 27) + lead(73, 27, 80, 27) +
        `<rect x="7" y="22" width="8" height="10" rx="2" fill="#cc2222"/><rect x="65" y="22" width="8" height="10" rx="2" fill="#1b1b1b"/>` +
        `<path d="M20 12 L64 12 A5 5 0 0 1 69 17 L69 37 A5 5 0 0 1 64 42 L20 42 L10 32 L10 22 Z" fill="#e8b724" stroke="#c49618" stroke-width="1.8"/>` +
        `<rect x="21" y="16" width="44" height="22" rx="2" fill="#c49618" opacity="0.35"/>` +
        `<circle cx="30" cy="27" r="6.2" fill="#deb355" stroke="#997520" stroke-width="1.4"/><path d="M27 27h6M30 24v6" stroke="#755610"/>` +
        `<circle cx="56" cy="27" r="7.2" fill="none" stroke="#28a745" stroke-width="2.2"/>` +
        `<circle cx="56" cy="27" r="5.6" fill="#deb355" stroke="#997520" stroke-width="1.2"/>` +
        T(30, 9.5, '+', { a: 'middle', fs: 9.5, fill: '#c42020', c: 'pl', w: 800 }) +
        T(56, 9.5, '−', { a: 'middle', fs: 11, fill: '#222', c: 'pl', w: 800 }) +
        T(43, 51, 'XT90 ANTI-SPARK', { a: 'middle', fs: 5.5, fill: '#333', c: 'pl', w: 700 }) +
        glow;
    },
    build(P, B) {
      B.add({ t: 'R', a: B.pin(0), b: B.pin(1), G: 1e-7 });
    },
    step(P, S) {
      const st = P.st;
      const getI = pr => Math.abs((pr.P._is && pr.P._is[pr.i]) || (pr.P._ic && pr.P._ic[pr.i]) || 0);
      let maxI = Math.abs(S.i(0));
      const p0 = S.peers(0), p1 = S.peers(1);
      if (p0) { for (const pr of p0) if (pr.P) maxI = Math.max(maxI, getI(pr)); }
      if (p1) { for (const pr of p1) if (pr.P) maxI = Math.max(maxI, getI(pr)); }
      st.i = maxI;
      st.v = Math.abs(S.v(0) - S.v(1));
    },
    info(P, S) {
      const i = P.st && P.st.i ? P.st.i : Math.abs(S.is(0));
      return [
        ['Anma akımı', '90 A (sürekli) · 120 A (tepe)'],
        ['Geçen akım', si(i, 'A')],
        ['Gerilim [+ / −]', fx(P.st.v || 0, 2) + ' V'],
        ['Anti-Spark koruması', 'Dahili 5,6 Ω ön şarj direnci'],
        ['Kontak direnci', '≈ 0,3 mΩ']
      ];
    },
    warn(P) {
      const w = [];
      if ((P.st.i || 0) > 90) w.push(`XT90 akımı anma sınırını (90 A) aşıyor (${fx(P.st.i, 1)} A): aşırı ısınma riski!`);
      return w;
    }
  });

  // Klemens-2: 2 kutuplu 5,08 mm vidalı klemens terminal bloğu
  D.def('klemens-2', {
    n: '2’li PCB vidalı klemens (5,08 mm)', cat: 'anahtar', ref: 'TB', w: 50, h: 45, dyn: true,
    tags: 'klemens screw terminal pcb vidalı terminal blok 5.08mm 2 pin mavi yesil',
    desc: '5,08 mm bacak aralıklı 2 kutuplu PCB vidalı terminal bloğu. Çelik sıkıştırma vidaları ve nikel kaplı pirinç kafesiyle 16 A / 300 V’a kadar güvenli kablo montajı sağlar. Yanlarındaki geçme tırnaklarıyla birbirine eklenebilir.',
    p: { col: 'blue' },
    ui: [{ k: 'col', l: 'Gövde rengi', t: 'sel', o: [['blue', 'Mavi (Royal Blue)'], ['green', 'Yeşil (Emerald Green)']], live: true }],
    pins: [{ n: '1', x: 15, y: 45, d: 'b' }, { n: '2', x: 35, y: 45, d: 'b' }],
    label: P => (P.p.col === 'green' ? 'Yeşil' : 'Mavi') + ' Klemens',
    draw(P) {
      const isGrn = P.p.col === 'green';
      const bodyCol = isGrn ? '#1d784a' : '#1f5ba6';
      const darkWell = isGrn ? '#135433' : '#143e75';
      const i = P.st && P.st.i ? P.st.i : 0;
      const glow = i > 0.05 ? `<circle cx="15" cy="14" r="7" fill="none" stroke="#ffaa22" stroke-width="1.8" opacity="0.85"/><circle cx="35" cy="14" r="7" fill="none" stroke="#ffaa22" stroke-width="1.8" opacity="0.85"/>` : '';
      return lead(15, 38, 15, 45) + lead(35, 38, 35, 45) +
        `<rect x="4" y="4" width="42" height="34" rx="2.5" fill="${bodyCol}" stroke="#111" stroke-width="0.8"/>` +
        `<path d="M4 14 L1 17 L1 23 L4 26 Z" fill="${bodyCol}"/>` +
        `<rect x="8" y="7" width="14" height="14" rx="2" fill="${darkWell}"/>` +
        `<rect x="28" y="7" width="14" height="14" rx="2" fill="${darkWell}"/>` +
        `<circle cx="15" cy="14" r="5" fill="#d6dadf" stroke="#7e8996" stroke-width="0.8"/><line x1="12" y1="14" x2="18" y2="14" stroke="#333" stroke-width="1.3"/>` +
        `<circle cx="35" cy="14" r="5" fill="#d6dadf" stroke="#7e8996" stroke-width="0.8"/><line x1="32" y1="12" x2="38" y2="16" stroke="#333" stroke-width="1.3"/>` +
        `<rect x="9" y="24" width="12" height="10" rx="1.2" fill="#141416"/>` +
        `<rect x="11" y="28" width="8" height="4" rx="0.5" fill="#d4af37"/>` +
        `<rect x="29" y="24" width="12" height="10" rx="1.2" fill="#141416"/>` +
        `<rect x="31" y="28" width="8" height="4" rx="0.5" fill="#d4af37"/>` +
        T(15, 36, '1', { a: 'middle', fs: 6, fill: '#fff', c: 'pl' }) +
        T(35, 36, '2', { a: 'middle', fs: 6, fill: '#fff', c: 'pl' }) +
        glow;
    },
    build(P, B) {
      B.add({ t: 'R', a: B.pin(0), b: B.pin(1), G: 1e-7 });
    },
    step(P, S) {
      const st = P.st;
      const getI = pr => Math.abs((pr.P._is && pr.P._is[pr.i]) || (pr.P._ic && pr.P._ic[pr.i]) || 0);
      let maxI = Math.max(Math.abs(S.i(0)), Math.abs(S.i(1)));
      [0, 1].forEach(p => {
        const peers = S.peers(p);
        if (peers) { for (const pr of peers) if (pr.P) maxI = Math.max(maxI, getI(pr)); }
      });
      st.i = maxI;
    },
    info(P, S) {
      return [
        ['Tip', '2 kutuplu vidalı PCB klemens'],
        ['Hatve (pitch)', '5,08 mm (0,2 inç)'],
        ['Geçen akım', si(P.st && P.st.i ? P.st.i : 0, 'A')],
        ['Anma kapasitesi', '16 A / 300 V AC'],
        ['Pin 1 gerilimi', fx(S.vs(0), 2) + ' V'],
        ['Pin 2 gerilimi', fx(S.vs(1), 2) + ' V']
      ];
    },
    warn(P) {
      const w = [];
      if ((P.st.i || 0) > 16) w.push(`Klemens akımı anma sınırını (16 A) aşıyor (${fx(P.st.i, 1)} A)!`);
      return w;
    }
  });

  // Klemens-3: 3 kutuplu 5,08 mm vidalı klemens terminal bloğu
  D.def('klemens-3', {
    n: '3’lü PCB vidalı klemens (5,08 mm)', cat: 'anahtar', ref: 'TB', w: 70, h: 45, dyn: true,
    tags: 'klemens screw terminal pcb vidalı terminal blok 5.08mm 3 pin mavi yesil',
    desc: '5,08 mm bacak aralıklı 3 kutuplu PCB vidalı terminal bloğu. Güç girişleri, motor fazları (U-V-W) veya röle bağlantıları (NO-COM-NC) için 16 A / 300 V kapasiteli bağlantı.',
    p: { col: 'blue' },
    ui: [{ k: 'col', l: 'Gövde rengi', t: 'sel', o: [['blue', 'Mavi (Royal Blue)'], ['green', 'Yeşil (Emerald Green)']], live: true }],
    pins: [{ n: '1', x: 15, y: 45, d: 'b' }, { n: '2', x: 35, y: 45, d: 'b' }, { n: '3', x: 55, y: 45, d: 'b' }],
    label: P => (P.p.col === 'green' ? 'Yeşil' : 'Mavi') + ' Klemens',
    draw(P) {
      const isGrn = P.p.col === 'green';
      const bodyCol = isGrn ? '#1d784a' : '#1f5ba6';
      const darkWell = isGrn ? '#135433' : '#143e75';
      const i = P.st && P.st.i ? P.st.i : 0;
      const glow = i > 0.05 ? `<circle cx="15" cy="14" r="7" fill="none" stroke="#ffaa22" stroke-width="1.8" opacity="0.85"/><circle cx="35" cy="14" r="7" fill="none" stroke="#ffaa22" stroke-width="1.8" opacity="0.85"/><circle cx="55" cy="14" r="7" fill="none" stroke="#ffaa22" stroke-width="1.8" opacity="0.85"/>` : '';
      return lead(15, 38, 15, 45) + lead(35, 38, 35, 45) + lead(55, 38, 55, 45) +
        `<rect x="4" y="4" width="62" height="34" rx="2.5" fill="${bodyCol}" stroke="#111" stroke-width="0.8"/>` +
        `<path d="M4 14 L1 17 L1 23 L4 26 Z" fill="${bodyCol}"/>` +
        [15, 35, 55].map((x, idx) =>
          `<rect x="${x - 7}" y="7" width="14" height="14" rx="2" fill="${darkWell}"/>` +
          `<circle cx="${x}" cy="14" r="5" fill="#d6dadf" stroke="#7e8996" stroke-width="0.8"/>` +
          `<line x1="${x - 3}" y1="${14 - (idx % 2)}" x2="${x + 3}" y2="${14 + (idx % 2)}" stroke="#333" stroke-width="1.3"/>` +
          `<rect x="${x - 6}" y="24" width="12" height="10" rx="1.2" fill="#141416"/>` +
          `<rect x="${x - 4}" y="28" width="8" height="4" rx="0.5" fill="#d4af37"/>` +
          T(x, 36, String(idx + 1), { a: 'middle', fs: 6, fill: '#fff', c: 'pl' })
        ).join('') +
        glow;
    },
    build(P, B) {
      B.add({ t: 'R', a: B.pin(0), b: B.pin(1), G: 1e-7 });
      B.add({ t: 'R', a: B.pin(1), b: B.pin(2), G: 1e-7 });
    },
    step(P, S) {
      const st = P.st;
      const getI = pr => Math.abs((pr.P._is && pr.P._is[pr.i]) || (pr.P._ic && pr.P._ic[pr.i]) || 0);
      let maxI = Math.max(Math.abs(S.i(0)), Math.abs(S.i(1)), Math.abs(S.i(2)));
      [0, 1, 2].forEach(p => {
        const peers = S.peers(p);
        if (peers) { for (const pr of peers) if (pr.P) maxI = Math.max(maxI, getI(pr)); }
      });
      st.i = maxI;
    },
    info(P, S) {
      return [
        ['Tip', '3 kutuplu vidalı PCB klemens'],
        ['Hatve (pitch)', '5,08 mm (0,2 inç)'],
        ['Geçen akım', si(P.st && P.st.i ? P.st.i : 0, 'A')],
        ['Anma kapasitesi', '16 A / 300 V AC'],
        ['Pin 1 gerilimi', fx(S.vs(0), 2) + ' V'],
        ['Pin 2 gerilimi', fx(S.vs(1), 2) + ' V'],
        ['Pin 3 gerilimi', fx(S.vs(2), 2) + ' V']
      ];
    },
    warn(P) {
      const w = [];
      if ((P.st.i || 0) > 16) w.push(`Klemens akımı anma sınırını (16 A) aşıyor (${fx(P.st.i, 1)} A)!`);
      return w;
    }
  });

  // Header-pin: 2,54 mm breakaway erkek / dişi pin dizisi (4-pin ve 8-pin)
  D.def('header-pin', {
    n: 'Header pin dizisi (2,54 mm breakaway)', cat: 'anahtar', ref: 'JP', w: 90, h: 40, dyn: true,
    tags: 'header pin header breakaway erkek disi male female 2.54mm 4-pin 8-pin jumper soket',
    desc: 'Standart 2,54 mm (0,1 inç) hatveli breakaway erkek pin dizisi / dişi soket başlığı. 4-pin ve 8-pin seçenekleri; altın kaplama kontaklar, her pin için 3 A akım kapasitesi.',
    p: { count: 8, gender: 'male' },
    ui: [
      { k: 'count', l: 'Pin sayısı', t: 'sel', o: [[4, '4-pin'], [8, '8-pin']], live: true },
      { k: 'gender', l: 'Tip', t: 'sel', o: [['male', 'Erkek (Male Pin)'], ['female', 'Dişi (Female Socket)']], live: true }
    ],
    pins: [1, 2, 3, 4, 5, 6, 7, 8].map((n, i) => ({ n: String(n), x: 10 + i * 10, y: 40, d: 'b' })),
    label: P => `${P.p.count || 8}P ${P.p.gender === 'female' ? 'Dişi' : 'Erkek'}`,
    draw(P) {
      const cnt = P.p.count === 4 ? 4 : 8;
      const isFem = P.p.gender === 'female';
      const i = P.st && P.st.i ? P.st.i : 0;
      const glow = i > 0.05 ? [0, 1, 2, 3, 4, 5, 6, 7].slice(0, cnt).map(idx => `<circle cx="${10 + idx * 10}" cy="18" r="5" fill="none" stroke="#ffaa22" stroke-width="1.5" opacity="0.8"/>`).join('') : '';
      let s = '';
      for (let idx = 0; idx < 8; idx++) {
        const x = 10 + idx * 10;
        const active = idx < cnt;
        s += lead(x, 26, x, 40);
        s += `<rect x="${x - 4.5}" y="10" width="9" height="16" rx="1.5" fill="${active ? '#1c1c1e' : '#2a2a2a'}" stroke="#0f0f11"/>`;
        if (isFem) {
          s += `<rect x="${x - 2.5}" y="13.5" width="5" height="5" rx="0.5" fill="#0d0d0f" stroke="#38383a" stroke-width="0.8"/>`;
          if (active) s += `<circle cx="${x}" cy="16" r="1.1" fill="#deb355"/>`;
        } else {
          s += `<rect x="${x - 2}" y="14" width="4" height="4" rx="0.5" fill="${active ? '#deb355' : '#887035'}" stroke="${active ? '#997520' : '#554520'}"/>`;
        }
        if (active) s += T(x, 34, String(idx + 1), { a: 'middle', fs: 5.5, fill: '#888', c: 'pl' });
      }
      return s + glow;
    },
    build(P, B) {
      for (let i = 0; i < 7; i++) B.add({ t: 'R', a: B.pin(i), b: B.pin(i + 1), G: 1e-8 });
    },
    step(P, S) {
      const st = P.st;
      const getI = pr => Math.abs((pr.P._is && pr.P._is[pr.i]) || (pr.P._ic && pr.P._ic[pr.i]) || 0);
      let maxI = 0;
      for (let i = 0; i < 8; i++) {
        maxI = Math.max(maxI, Math.abs(S.i(i)));
        const peers = S.peers(i);
        if (peers) { for (const pr of peers) if (pr.P) maxI = Math.max(maxI, getI(pr)); }
      }
      st.i = maxI;
    },
    info(P, S) {
      const cnt = P.p.count === 4 ? 4 : 8;
      const isFem = P.p.gender === 'female';
      return [
        ['Tip', `${cnt} pinli 2,54 mm ${isFem ? 'dişi soket' : 'erkek header'}`],
        ['Hatve (pitch)', '2,54 mm (0,100 inç)'],
        ['Geçen akım', si(P.st && P.st.i ? P.st.i : 0, 'A')],
        ['Akım sınırı (pin başı)', '3 A'],
        ['Kontak kaplama', 'Altın kaplama (Gold-flash)']
      ];
    },
    warn(P) {
      const w = [];
      if ((P.st.i || 0) > 3) w.push(`Header pini akım sınırı (3 A) aşıldı (${fx(P.st.i, 1)} A)!`);
      return w;
    }
  });
})();
