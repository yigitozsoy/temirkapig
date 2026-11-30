/* Devre simülatörü · parça kütüphanesi: Motorlar & Sürücüler
   - dc-motor: Standart Fırçalı DC Motor (Back-EMF, armatür direnci, dönen mil, RPM ve yön animasyonu)
   - tt-motor: Redüktörlü Sarı Robot DC Motoru (1:48 redüktör, robot tekerleği, tork ve RPM)
   - step-28byj: 28BYJ-48 5-Telli Unipolar Step Motor (4 faz bobin aktivasyonu, dönen D-şaft, adım açısı)
   - step-nema17: NEMA 17 4-Telli Bipolar Step Motor (Endüstriyel 1.8° adım açısı, A/B bobinleri)
   - a4988: A4988 Step Motor Sürücü Modülü (STEP/DIR arayüzü, mikro-adım)
   - bldc-motor: 3-Fazlı Fırçasız (BLDC) Motor (U-V-W fazları, KV katsayısı, fırçasız rotor animasyonu)
   - bldc-esc: ESC Entegreli Drone BLDC Motoru (1000-2000 µs RC PWM sinyali, pervane, itki gücü)
   - servo-360: 360° Sürekli Dönen Servo Motor (1.5 ms nötr, hız ve yön kontrollü)
*/
(function () {
  'use strict';
  const D = window.Devre, LIB = D.LIB;
  const { T, chip, ledDot } = D.H, si = D.si, fx = D.fx;

  const lead = (x1, y1, x2, y2) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#888" stroke-width="2.2" stroke-linecap="round"/>`;

  /* ======================================================================
     1. STANDART FIRÇALI DC MOTOR (dc-motor)
     ====================================================================== */
  D.def('dc-motor', {
    n: 'DC Motor (Fırçalı)', cat: 'cikis', ref: 'M', w: 80, h: 70, dyn: true,
    tags: 'dc motor elektrik motoru fircali mil rpm pervane saft',
    desc: 'Standart fırçalı DC motor: Gerilim uygulandığında döner; zıt kutuplandığında yönü tersine döner. Zıt-EMF (Back-EMF) modeli: motor hızlandıkça akım düşer, mil zorlandığında (stall) maksimum akım çeker. Nominal gerilim, armatür direnci ve mekanik yük ayarlanabilir.',
    pins: [
      { n: '+ (Pozitif)', l: '+', x: 0, y: 25, d: 'l' },
      { n: '− (Negatif)', l: '−', x: 0, y: 45, d: 'l' }
    ],
    p: { vn: 6, r: 3.5, rpmMax: 6000, load: 15 },
    ui: [
      { k: 'vn', l: 'Nominal Gerilim', t: 'sel', o: [[3, '3 V (Mikro/Hobi)'], [6, '6 V (Standart)'], [12, '12 V (Endüstriyel)'], [24, '24 V (Güçlü)']] },
      { k: 'r', l: 'Armatür Direnci', t: 'num', u: 'Ω', min: 0.5, max: 50, step: 0.5, d: 3.5 },
      { k: 'rpmMax', l: 'Boşta Maksimum Devir', t: 'num', u: 'RPM', min: 500, max: 25000, step: 500, d: 6000 },
      { k: 'load', l: 'Mekanik Yük', t: 'rng', u: '%', min: 0, max: 100, step: 5, d: 15 }
    ],
    draw(P) {
      const st = P.st;
      const ang = st.ang || 0;
      const rpm = st.rpm || 0;
      const dir = st.dir || 0; // 1: CW, -1: CCW, 0: stop
      const isStall = st.stall;

      // Motor gövdesi: yuvarlak silindirik metal can
      let s = `<rect x="10" y="10" width="46" height="50" rx="6" fill="#2c3440" stroke="#4a5568" stroke-width="1.5"/>` +
              `<rect x="14" y="14" width="38" height="42" rx="3" fill="#1a202c"/>` +
              `<path d="M12 24h6M12 34h6M12 44h6" stroke="#4a5568" stroke-width="1.5"/>` +
              // Ön rulman flanşı
              `<rect x="56" y="24" width="8" height="22" rx="2" fill="#718096"/>` +
              // Dönen mil ve çapraz çubuk
              `<g transform="rotate(${ang} 68 35)">` +
                `<line x1="58" y1="35" x2="78" y2="35" stroke="#cbd5e0" stroke-width="4.5" stroke-linecap="round"/>` +
                `<circle cx="68" cy="35" r="7" fill="#4a5568"/>` +
                `<line x1="68" y1="23" x2="68" y2="47" stroke="#e2e8f0" stroke-width="3" stroke-linecap="round"/>` +
                `<line x1="56" y1="35" x2="80" y2="35" stroke="#e2e8f0" stroke-width="3" stroke-linecap="round"/>` +
                `<circle cx="68" cy="35" r="2.5" fill="#e53e3e"/>` +
              `</g>` +
              // Giriş pin bağlantı kulakları
              lead(0, 25, 10, 25) + lead(0, 45, 10, 45) +
              `<rect x="8" y="22" width="4" height="6" fill="#e53e3e"/>` +
              `<rect x="8" y="42" width="4" height="6" fill="#3182ce"/>` +
              // Etiket ve RPM
              T(33, 26, P.p.vn + 'V DC', { a: 'middle', fs: 6.5, fill: '#a0aec0', c: 'pl', w: 600 }) +
              T(33, 40, isStall ? 'STALL!' : Math.abs(rpm) > 10 ? (Math.round(Math.abs(rpm)) + ' RPM') : 'DURUYOR', {
                a: 'middle', fs: 6, fill: isStall ? '#fc8181' : Math.abs(rpm) > 10 ? '#68d391' : '#718096', c: 'pl', w: 700
              });

      if (dir !== 0 && Math.abs(rpm) > 10) {
        s += T(33, 50, dir > 0 ? '↻ İLERİ' : '↺ GERİ', { a: 'middle', fs: 5.5, fill: '#cbd5e0', c: 'pl' });
      }
      return s;
    },
    build(P, B) {
      const p1 = B.pin(0), p2 = B.pin(1);
      const st = P.st;
      if (st.ang == null) st.ang = 0;
      if (st.w == null) st.w = 0;

      const R = Math.max(0.5, P.p.r || 3.5);
      const Vn = P.p.vn || 6;
      const rpmMax = P.p.rpmMax || 6000;
      const wMax = (rpmMax * 2 * Math.PI) / 60; // rad/s
      const Ke = (Vn * 0.85) / wMax; // Back-EMF sabiti (V/(rad/s))

      // Ara düğüm (zıt EMF için)
      const m = B.node();
      // Armatür direnci ve endüktansı
      B.add({ t: 'R', a: p1, b: m, G: 1 / R });
      // Zıt-EMF kontrollü gerilim kaynağı: Vemf = Ke * w
      B.add({
        t: 'BV', a: m, b: p2, r: 0.1, lag: true,
        s: [p1, p2],
        f: () => {
          const w = st.w || 0;
          return Ke * w;
        }
      });
    },
    step(P, S) {
      const st = P.st;
      const v = S.v(0) - S.v(1); // uygulanan gerilim
      const R = Math.max(0.5, P.p.r || 3.5);
      const Vn = P.p.vn || 6;
      const rpmMax = P.p.rpmMax || 6000;
      const wMax = (rpmMax * 2 * Math.PI) / 60;
      const Ke = (Vn * 0.85) / wMax;
      const Kt = Ke; // ideal DC motorda Kt ≈ Ke (Nm/A)

      // Anlık akım
      const wCurrent = st.w || 0;
      const vEmf = Ke * wCurrent;
      const i = (v - vEmf) / R;

      // Mekanik denklem: J * dw/dt = T_elektrik - T_sürtünme - T_yük
      const J = 1.5e-5; // rotor eylemsizliği (kg·m²)
      const T_motor = Kt * i;
      const loadFrac = (P.p.load || 15) / 100;
      const T_friction = 0.0005 * Math.sign(wCurrent);
      const T_load = loadFrac * 0.005 * Math.sign(wCurrent);
      const T_net = T_motor - (Math.abs(wCurrent) > 0.1 ? (T_friction + T_load) : 0);

      // Açısal hız entegrasyonu
      const alpha = T_net / J;
      let wNew = wCurrent + alpha * S.dt;

      // Voltaj yokken sürtünmeyle durma
      if (Math.abs(v) < 0.2 && Math.abs(wNew) < 2) wNew = 0;
      // Ters yöne kaçmayı engelleme
      if (Math.abs(v) < 0.2 && Math.sign(wNew) !== Math.sign(wCurrent) && Math.abs(wCurrent) < 5) wNew = 0;

      st.w = wNew;
      st.rpm = (wNew * 60) / (2 * Math.PI);
      st.dir = Math.abs(st.rpm) > 5 ? Math.sign(st.rpm) : 0;
      st.stall = Math.abs(v) > (Vn * 0.4) && Math.abs(st.rpm) < (rpmMax * 0.05);

      // Açı artışı (görsel hız faktörü ile normalize)
      const dAng = (st.w * 180 / Math.PI) * S.dt;
      st.ang = ((st.ang || 0) + dAng) % 360;
    },
    info(P, S) {
      const v = S.vs(0) - S.vs(1);
      const i = S.is(0);
      const rpm = Math.round(Math.abs(P.st.rpm || 0));
      return [
        ['Devir Hızı', rpm + ' RPM · ' + (P.st.dir > 0 ? 'İleri (CW)' : P.st.dir < 0 ? 'Geri (CCW)' : 'Duruyor')],
        ['Motor Gerilimi', fx(v, 2) + ' V'],
        ['Çekilen Akım', si(Math.abs(i), 'A')],
        ['Mekanik Güç', si(Math.abs(v * i * 0.75), 'W')],
        ['Durum', P.st.stall ? 'STALL (Kilitli / Zorlanıyor)' : rpm > 0 ? 'Dönüyor' : 'Boşta']
      ];
    },
    warn(P, S) {
      const v = Math.abs(S.vs(0) - S.vs(1));
      const i = Math.abs(S.is(0));
      const w = [];
      if (v > P.p.vn * 1.5) w.push(`Gerilim nominal değerin (${P.p.vn} V) %50 üzerinde: sargı yanma riski!`);
      if (P.st.stall) w.push(`Motor kilitli (Stall)! Yüksek akım (${si(i, 'A')}) sargıları hızla ısıtır.`);
      return w;
    }
  });

  /* ======================================================================
     2. REDÜKTÖRLÜ TT DC MOTOR (tt-motor)
     ====================================================================== */
  D.def('tt-motor', {
    n: 'Redüktörlü TT DC Motor (Sarı)', cat: 'cikis', ref: 'M', w: 100, h: 70, dyn: true,
    tags: 'tt motor robot redüktör dişli sarı tekerlek teker',
    desc: 'Robot projelerinde en sık kullanılan 1:48 redüktörlü TT motor ve kauçuk tekerlek. Dişli kutusu torku artırırken çıkış mil devrini düşürür (örn. 6 V altında ≈ 120-200 RPM). Çift yönlü çalışır.',
    pins: [
      { n: '+ (Kırmızı)', l: '+', x: 0, y: 25, d: 'l' },
      { n: '− (Siyah)', l: '−', x: 0, y: 45, d: 'l' }
    ],
    p: { vn: 6, ratio: 48 },
    ui: [
      { k: 'vn', l: 'Nominal Gerilim', t: 'sel', o: [[3, '3 V'], [6, '6 V']] },
      { k: 'ratio', l: 'Dişli Oranı', t: 'sel', o: [[48, '1:48 (Standart Robot)'], [120, '1:120 (Yüksek Tork)']] }
    ],
    draw(P) {
      const st = P.st;
      const ang = st.ang || 0;
      const rpm = st.rpm || 0;

      return `<rect x="10" y="12" width="46" height="46" rx="4" fill="#d69e2e" stroke="#b7791f" stroke-width="1.5"/>` +
             `<rect x="16" y="18" width="34" height="34" rx="2" fill="#ecc94b"/>` +
             // Dişli şeffaf penceresi
             `<circle cx="33" cy="35" r="11" fill="#f6e05e" stroke="#d69e2e"/>` +
             `<circle cx="33" cy="35" r="5" fill="#b7791f"/>` +
             // Tekerlek göbeği ve kauçuk lastik
             `<rect x="62" y="8" width="28" height="54" rx="6" fill="#1a202c" stroke="#2d3748" stroke-width="2"/>` +
             `<rect x="66" y="14" width="20" height="42" rx="3" fill="#edf2f7"/>` +
             // Lastik diş desenleri
             `<path d="M62 16h28M62 26h28M62 36h28M62 46h28M62 56h28" stroke="#4a5568" stroke-width="1.5"/>` +
             // Dönen jant kolları
             `<g transform="rotate(${ang} 76 35)">` +
               `<circle cx="76" cy="35" r="7" fill="#cbd5e0"/>` +
               `<line x1="76" y1="20" x2="76" y2="50" stroke="#4a5568" stroke-width="3" stroke-linecap="round"/>` +
               `<line x1="61" y1="35" x2="91" y2="35" stroke="#4a5568" stroke-width="3" stroke-linecap="round"/>` +
               `<circle cx="76" cy="35" r="3" fill="#e53e3e"/>` +
             `</g>` +
             lead(0, 25, 10, 25) + lead(0, 45, 10, 45) +
             T(33, 26, '1:' + P.p.ratio, { a: 'middle', fs: 6, fill: '#744210', c: 'pl', w: 700 }) +
             T(33, 48, Math.abs(rpm) > 1 ? (Math.round(Math.abs(rpm)) + ' RPM') : '0 RPM', { a: 'middle', fs: 6, fill: '#744210', c: 'pl', w: 700 });
    },
    build(P, B) {
      const p1 = B.pin(0), p2 = B.pin(1);
      const st = P.st; if (st.ang == null) st.ang = 0; if (st.w == null) st.w = 0;
      B.add({ t: 'R', a: p1, b: p2, G: 1 / 4.5 }); // TT motor sargı direnci ≈ 4.5 Ω
    },
    step(P, S) {
      const st = P.st;
      const v = S.v(0) - S.v(1);
      const ratio = P.p.ratio || 48;
      // Boşta motor devri ≈ 6V'ta 6000 RPM / ratio ≈ 125 RPM
      const baseRpm = (v / (P.p.vn || 6)) * (6000 / ratio);
      st.rpm = baseRpm;
      st.dir = Math.abs(baseRpm) > 1 ? Math.sign(baseRpm) : 0;
      const dAng = (baseRpm * 360 / 60) * S.dt;
      st.ang = ((st.ang || 0) + dAng) % 360;
    },
    info(P, S) {
      const v = S.vs(0) - S.vs(1);
      return [
        ['Tekerlek Hızı', Math.round(Math.abs(P.st.rpm || 0)) + ' RPM'],
        ['Yön', P.st.dir > 0 ? 'İleri (CW)' : P.st.dir < 0 ? 'Geri (CCW)' : 'Duruyor'],
        ['Gerilim & Akım', fx(v, 2) + ' V · ' + si(Math.abs(S.is(0)), 'A')],
        ['Redüksiyon Oranı', '1:' + P.p.ratio]
      ];
    }
  });

  /* ======================================================================
     3. 28BYJ-48 5-TELLİ UNIPOLAR STEP MOTOR (step-28byj)
     ====================================================================== */
  D.def('step-28byj', {
    n: 'Step Motor (28BYJ-48 5V)', cat: 'cikis', ref: 'M', w: 90, h: 85, dyn: true,
    tags: 'step motor stepper 28byj 28byj-48 uln2003 adim unipolar',
    desc: '5 telli redüktörlü unipolar step motor (1:64 redüksiyon). ULN2003 sürücü veya transistörlerle sürülür. VCC ortak +5V hattıdır; IN1, IN2, IN3, IN4 sırayla toprağa (GND) çekildiğinde motor adım adım döner. Tam adımda 2048 adım/tur hassasiyet.',
    pins: [
      { n: 'VCC (Kırmızı / +5V Ortak)', l: '+V', x: 0, y: 15, d: 'l' },
      { n: 'IN1 (Mavi / Faz A)', l: '1', x: 0, y: 30, d: 'l' },
      { n: 'IN2 (Pembe / Faz B)', l: '2', x: 0, y: 45, d: 'l' },
      { n: 'IN3 (Sarı / Faz C)', l: '3', x: 0, y: 60, d: 'l' },
      { n: 'IN4 (Turuncu / Faz D)', l: '4', x: 0, y: 75, d: 'l' }
    ],
    p: { v: 5, rCoil: 50 },
    ui: [
      { k: 'v', l: 'Nominal Gerilim', t: 'sel', o: [[5, '5 V DC (Standart)'], [12, '12 V DC']] },
      { k: 'rCoil', l: 'Faz Başına Bobin Direnci', t: 'num', u: 'Ω', min: 20, max: 200, step: 5, d: 50 }
    ],
    draw(P) {
      const st = P.st;
      const ang = Math.round(st.ang || 0);
      const act = st.act || [0, 0, 0, 0];

      return `<circle cx="55" cy="45" r="32" fill="#3182ce" stroke="#2b6cb0" stroke-width="2"/>` +
             `<rect x="18" y="25" width="10" height="40" fill="#2b6cb0"/>` +
             // Montaj kulakları
             `<circle cx="55" cy="10" r="5" fill="#cbd5e0" stroke="#718096"/><circle cx="55" cy="10" r="2.5" fill="#2d3748"/>` +
             `<circle cx="55" cy="80" r="5" fill="#cbd5e0" stroke="#718096"/><circle cx="55" cy="80" r="2.5" fill="#2d3748"/>` +
             // Dönen şaft (flat-D shaft)
             `<g transform="rotate(${ang} 55 45)">` +
               `<circle cx="55" cy="45" r="13" fill="#cbd5e0" stroke="#4a5568" stroke-width="1.5"/>` +
               `<rect x="52" y="32" width="6" height="26" fill="#e2e8f0"/>` +
               `<circle cx="55" cy="45" r="4" fill="#b7791f"/>` +
               `<line x1="55" y1="32" x2="55" y2="45" stroke="#e53e3e" stroke-width="2.5" stroke-linecap="round"/>` +
             `</g>` +
             // 4 Faz LED göstergeleri
             `<circle cx="34" cy="25" r="3" fill="${act[0] ? '#68d391' : '#4a5568'}"/>` +
             `<circle cx="34" cy="38" r="3" fill="${act[1] ? '#68d391' : '#4a5568'}"/>` +
             `<circle cx="34" cy="51" r="3" fill="${act[2] ? '#68d391' : '#4a5568'}"/>` +
             `<circle cx="34" cy="64" r="3" fill="${act[3] ? '#68d391' : '#4a5568'}"/>` +
             // Giriş hatları
             [15, 30, 45, 60, 75].map((y, i) => lead(0, y, 18, y)).join('') +
             T(55, 68, ang + '°', { a: 'middle', fs: 7, fill: '#fff', c: 'pl', w: 700 }) +
             T(55, 27, (st.rpm ? Math.round(st.rpm) : 0) + ' RPM', { a: 'middle', fs: 6, fill: '#bee3f8', c: 'pl' });
    },
    build(P, B) {
      const vcc = B.pin(0);
      const r = P.p.rCoil || 50;
      // 4 faz bobini: VCC'den her bir INx pinine bağlı sargı direnci
      [1, 2, 3, 4].forEach(i => {
        B.add({ t: 'R', a: vcc, b: B.pin(i), G: 1 / r });
      });
    },
    step(P, S) {
      const st = P.st;
      if (st.ang == null) { st.ang = 0; st.stepCount = 0; st.lastPhase = -1; st.act = [0,0,0,0]; }
      const vcc = S.v(0);
      // IN1..IN4 pin gerilimleri: LOW (V < 1.5V) ve VCC > 3.5V ise bobin aktiftir
      const act = [1, 2, 3, 4].map(i => (vcc - S.v(i) > 3.0 ? 1 : 0));
      st.act = act;

      // Hangi fazın aktif olduğunu bul
      let activePhase = -1;
      if (act[0]) activePhase = 0;
      else if (act[1]) activePhase = 1;
      else if (act[2]) activePhase = 2;
      else if (act[3]) activePhase = 3;

      if (activePhase !== -1 && activePhase !== st.lastPhase) {
        if (st.lastPhase !== -1) {
          const diff = (activePhase - st.lastPhase + 4) % 4;
          if (diff === 1) {
            // İleri adım (CW)
            st.stepCount = (st.stepCount || 0) + 1;
            st.ang = (st.ang + 5.625 / 64) % 360; // 28BYJ çıkış mili adım açısı
            st.dir = 1;
          } else if (diff === 3) {
            // Geri adım (CCW)
            st.stepCount = (st.stepCount || 0) - 1;
            st.ang = (st.ang - 5.625 / 64 + 360) % 360;
            st.dir = -1;
          }
          // Adım hızından RPM hesabı
          const dt = Math.max(0.001, S.dt);
          st.rpm = (st.dir || 1) * (1 / dt) * (60 / 2048);
        }
        st.lastPhase = activePhase;
        st.idleTimer = 0;
      } else {
        st.idleTimer = (st.idleTimer || 0) + S.dt;
        if (st.idleTimer > 0.05) st.rpm = 0;
      }
    },
    info(P, S) {
      const vcc = S.vs(0);
      const totalI = [1, 2, 3, 4].reduce((sum, i) => sum + Math.abs(S.is(i)), 0);
      return [
        ['Şaft Açısı', fx(P.st.ang || 0, 1) + '°'],
        ['Hız', (P.st.rpm ? Math.round(P.st.rpm) : 0) + ' RPM'],
        ['Aktif Bobinler', (P.st.act || []).map((a, i) => a ? ('IN' + (i+1)) : '').filter(Boolean).join(', ') || 'Yok (Boşta)'],
        ['Besleme Gerilimi', fx(vcc, 2) + ' V'],
        ['Toplam Akım', si(totalI, 'A')]
      ];
    }
  });

  /* ======================================================================
     4. NEMA 17 BIPOLAR STEP MOTOR (step-nema17)
     ====================================================================== */
  D.def('step-nema17', {
    n: 'Step Motor (NEMA 17 Bipolar)', cat: 'cikis', ref: 'M', w: 90, h: 90, dyn: true,
    tags: 'step motor nema17 nema bipolar a4988 3d yazici cnc',
    desc: '3D yazıcılar ve CNC makinelerinde kullanılan endüstriyel 4 telli bipolar step motor. Bobin A (A+/A-) ve Bobin B (B+/B-) fazlarına sahiptir. 1.8° adım açısıyla 200 tam adım/tur üretir. A4988 veya L298N sürücüler ile sürülür.',
    pins: [
      { n: 'A+ (Bobin 1A)', l: 'A+', x: 0, y: 20, d: 'l' },
      { n: 'A− (Bobin 1B)', l: 'A−', x: 0, y: 40, d: 'l' },
      { n: 'B+ (Bobin 2A)', l: 'B+', x: 0, y: 60, d: 'l' },
      { n: 'B− (Bobin 2B)', l: 'B−', x: 0, y: 80, d: 'l' }
    ],
    p: { deg: 1.8, rCoil: 2.2 },
    ui: [
      { k: 'deg', l: 'Adım Açısı', t: 'sel', o: [[1.8, '1.8° (200 adım/tur)'], [0.9, '0.9° (400 adım/tur)']] },
      { k: 'rCoil', l: 'Faz Direnci', t: 'num', u: 'Ω', min: 0.5, max: 20, step: 0.1, d: 2.2 }
    ],
    draw(P) {
      const st = P.st;
      const ang = Math.round(st.ang || 0);
      const iA = st.iA || 0;
      const iB = st.iB || 0;

      return `<rect x="14" y="6" width="70" height="78" rx="5" fill="#2d3748" stroke="#1a202c" stroke-width="2"/>` +
             // 4 köşe montaj cıvata delikleri
             `<circle cx="20" cy="12" r="3" fill="#cbd5e0"/><circle cx="78" cy="12" r="3" fill="#cbd5e0"/>` +
             `<circle cx="20" cy="78" r="3" fill="#cbd5e0"/><circle cx="78" cy="78" r="3" fill="#cbd5e0"/>` +
             // Dönen dairesel rotor
             `<circle cx="49" cy="45" r="26" fill="#1a202c" stroke="#4a5568" stroke-width="2"/>` +
             `<g transform="rotate(${ang} 49 45)">` +
               `<circle cx="49" cy="45" r="14" fill="#a0aec0"/>` +
               `<rect x="46.5" y="28" width="5" height="34" rx="2" fill="#edf2f7"/>` +
               `<circle cx="49" cy="45" r="5" fill="#e53e3e"/>` +
               `<line x1="49" y1="28" x2="49" y2="45" stroke="#e53e3e" stroke-width="2.5" stroke-linecap="round"/>` +
             `</g>` +
             // Bobin akım barları
             `<rect x="18" y="27" width="4" height="12" fill="${Math.abs(iA) > 0.05 ? (iA > 0 ? '#48bb78' : '#e53e3e') : '#4a5568'}"/>` +
             `<rect x="18" y="57" width="4" height="12" fill="${Math.abs(iB) > 0.05 ? (iB > 0 ? '#48bb78' : '#e53e3e') : '#4a5568'}"/>` +
             [20, 40, 60, 80].map(y => lead(0, y, 14, y)).join('') +
             T(49, 48, ang + '°', { a: 'middle', fs: 7, fill: '#fff', c: 'pl', w: 700 }) +
             T(49, 72, 'NEMA 17', { a: 'middle', fs: 6, fill: '#cbd5e0', c: 'pl', w: 700 });
    },
    build(P, B) {
      const a1 = B.pin(0), a2 = B.pin(1), b1 = B.pin(2), b2 = B.pin(3);
      const r = P.p.rCoil || 2.2;
      // İki bağımsız sargı: Bobin A ve Bobin B
      B.add({ t: 'R', a: a1, b: a2, G: 1 / r });
      B.add({ t: 'R', a: b1, b: b2, G: 1 / r });
    },
    step(P, S) {
      const st = P.st;
      if (st.ang == null) { st.ang = 0; st.lastA = 0; st.lastB = 0; }
      const iA = S.is(0);
      const iB = S.is(2);
      st.iA = iA;
      st.iB = iB;

      // Akım polaritelerine göre elektriksel açı
      if (Math.abs(iA) > 0.05 || Math.abs(iB) > 0.05) {
        const thetaE = Math.atan2(iB, iA); // Elektriksel açı (-PI .. PI)
        if (st.lastTheta != null) {
          let dTheta = thetaE - st.lastTheta;
          if (dTheta > Math.PI) dTheta -= 2 * Math.PI;
          if (dTheta < -Math.PI) dTheta += 2 * Math.PI;
          if (Math.abs(dTheta) > 0.01 && Math.abs(dTheta) < 2.5) {
            const stepDeg = P.p.deg || 1.8;
            st.ang = (st.ang + (dTheta * (stepDeg / (Math.PI / 2))) + 360) % 360;
          }
        }
        st.lastTheta = thetaE;
      }
    },
    info(P, S) {
      return [
        ['Pozisyon Açısı', fx(P.st.ang || 0, 1) + '°'],
        ['Bobin A Akımı', si(P.st.iA || 0, 'A')],
        ['Bobin B Akımı', si(P.st.iB || 0, 'A')],
        ['Adım Çözünürlüğü', (P.p.deg || 1.8) + '° (200 adım/tur)']
      ];
    }
  });

  /* ======================================================================
     5. A4988 STEP MOTOR SÜRÜCÜ MODÜLÜ (a4988)
     ====================================================================== */
  D.def('a4988', {
    n: 'A4988 Step Motor Sürücü', cat: 'cikis', ref: 'U', w: 100, h: 90, dyn: true,
    tags: 'a4988 step surucu motor driver nema17 step dir',
    desc: 'Bipolar step motor sürücü modülü: Mikrodenetleyiciden yalnızca STEP (Adım) ve DIR (Yön) sinyali alarak NEMA 17 motor bobinlerini sürer. VMOT (8-35 V) motor beslemesi, VDD (3.3-5 V) mantık beslemesidir.',
    pins: [
      { n: 'ENABLE', l: 'EN', x: 0, y: 15, d: 'l' },
      { n: 'MS1', l: 'M1', x: 0, y: 25, d: 'l' },
      { n: 'MS2', l: 'M2', x: 0, y: 35, d: 'l' },
      { n: 'MS3', l: 'M3', x: 0, y: 45, d: 'l' },
      { n: 'RESET', l: 'RST', x: 0, y: 55, d: 'l' },
      { n: 'SLEEP', l: 'SLP', x: 0, y: 65, d: 'l' },
      { n: 'STEP', l: 'STP', x: 0, y: 75, d: 'l' },
      { n: 'DIR', l: 'DIR', x: 0, y: 85, d: 'l' },
      { n: 'VMOT (8–35V)', l: 'VM', x: 100, y: 15, d: 'r' },
      { n: 'GND (Güç)', l: 'GND', x: 100, y: 25, d: 'r', g: true },
      { n: '2B', l: '2B', x: 100, y: 35, d: 'r' },
      { n: '2A', l: '2A', x: 100, y: 45, d: 'r' },
      { n: '1A', l: '1A', x: 100, y: 55, d: 'r' },
      { n: '1B', l: '1B', x: 100, y: 65, d: 'r' },
      { n: 'VDD (3.3–5V)', l: 'VDD', x: 100, y: 75, d: 'r' },
      { n: 'GND (Mantık)', l: 'GND', x: 100, y: 85, d: 'r', g: true }
    ],
    p: { currentLimit: 1.0 },
    draw(P) {
      return `<rect x="0" y="0" width="100" height="90" rx="4" fill="#b8262c" stroke="#901a1e" stroke-width="1.5"/>` +
             `<rect x="30" y="20" width="40" height="45" rx="3" fill="#1a202c"/>` +
             `<rect x="36" y="26" width="28" height="30" fill="#2d3748"/>` +
             T(50, 42, 'A4988', { a: 'middle', fs: 7, fill: '#fff', c: 'pttl', w: 700 }) +
             // Pin etiketleri
             ['EN', 'M1', 'M2', 'M3', 'RST', 'SLP', 'STP', 'DIR'].map((l, i) => T(12, 17 + i * 10, l, { fs: 5, fill: '#fff', c: 'pl' })).join('') +
             ['VM', 'GND', '2B', '2A', '1A', '1B', 'VDD', 'GND'].map((l, i) => T(88, 17 + i * 10, l, { a: 'end', fs: 5, fill: '#fff', c: 'pl' })).join('');
    },
    build(P, B) {
      const gnd = B.pin(9);
      // Mantık girişleri (pull-down)
      [0, 1, 2, 3, 4, 5, 6, 7].forEach(p => B.add({ t: 'R', a: B.pin(p), b: gnd, G: 1 / 100e3 }));
      // Çıkış H-köprüleri: 1A-1B ve 2A-2B
      const vmot = B.pin(8);
      B.add({ t: 'R', a: vmot, b: gnd, G: 1 / 1000 }); // Boşta tüketim
      // Bobin çıkışları için kontrollü voltaj kaynakları
      const st = P.st;
      if (st.stepIdx == null) st.stepIdx = 0;
      B.add({ t: 'BV', a: B.pin(12), b: B.pin(13), r: 0.5, lag: true, s: [vmot, gnd], f: V => (st.vCoilA || 0) });
      B.add({ t: 'BV', a: B.pin(11), b: B.pin(10), r: 0.5, lag: true, s: [vmot, gnd], f: V => (st.vCoilB || 0) });
    },
    step(P, S) {
      const st = P.st;
      const stepV = S.v(6); // STEP pini
      const dirV = S.v(7);  // DIR pini
      const vmot = Math.max(0, S.v(8) - S.v(9));
      const isHigh = stepV > 2.0;

      // STEP pini yükselen kenar algılama
      if (isHigh && !st.lastStep) {
        const dir = dirV > 1.5 ? 1 : -1;
        st.stepIdx = ((st.stepIdx || 0) + dir + 4) % 4;
        st.lastStep = true;
      } else if (!isHigh) {
        st.lastStep = false;
      }

      // 4 adımlı tam adım dizisi
      const seq = [
        [1, 1],   // Adım 0: A+, B+
        [-1, 1],  // Adım 1: A-, B+
        [-1, -1], // Adım 2: A-, B-
        [1, -1]   // Adım 3: A+, B-
      ];
      const cur = seq[st.stepIdx || 0];
      st.vCoilA = cur[0] * vmot;
      st.vCoilB = cur[1] * vmot;
    },
    info(P, S) {
      return [
        ['Motor Beslemesi (VMOT)', fx(S.vs(8) - S.vs(9), 1) + ' V'],
        ['Mantık Beslemesi (VDD)', fx(S.vs(14) - S.vs(15), 1) + ' V'],
        ['Yön (DIR)', S.v(7) > 1.5 ? 'CW (Saat Yönü)' : 'CCW (Ters Yön)'],
        ['Adım İndeksi', P.st.stepIdx || 0]
      ];
    }
  });

  /* ======================================================================
     6. 3-FAZLI BLDC MOTOR (bldc-motor)
     ====================================================================== */
  D.def('bldc-motor', {
    n: 'BLDC Motor (3-Fazlı Fırçasız)', cat: 'cikis', ref: 'M', w: 90, h: 85, dyn: true,
    tags: 'bldc motor fircasiz brushless drone gimbal 3 faz',
    desc: '3 fazlı fırçasız DC motor (Yıldız / Star sargılı). U, V, W fazlarına 120° faz farkıyla uygulanan gerilim ile döner. Yüksek verim, yüksek tork ve uzun ömür sunar. KV katsayısı (RPM/V) ayarlanabilir.',
    pins: [
      { n: 'Faz U (Sarı)', l: 'U', x: 0, y: 25, d: 'l' },
      { n: 'Faz V (Kırmızı)', l: 'V', x: 0, y: 45, d: 'l' },
      { n: 'Faz W (Siyah)', l: 'W', x: 0, y: 65, d: 'l' }
    ],
    p: { kv: 1000, poles: 14, r: 0.18 },
    ui: [
      { k: 'kv', l: 'KV Katsayısı (Devir/V)', t: 'sel', o: [[600, '600 KV (Gimbal / Büyük İHA)'], [1000, '1000 KV (Standart Drone)'], [1400, '1400 KV (Hızlı)'], [2300, '2300 KV (Yarış Drone / FPV)']] },
      { k: 'poles', l: 'Kutup Sayısı', t: 'sel', o: [[12, '12 Kutuplu'], [14, '14 Kutuplu (Standart 2212)']] },
      { k: 'r', l: 'Faz-Faz Direnci', t: 'num', u: 'Ω', min: 0.05, max: 2.0, step: 0.05, d: 0.18 }
    ],
    draw(P) {
      const st = P.st;
      const ang = Math.round(st.ang || 0);
      const rpm = Math.round(Math.abs(st.rpm || 0));

      return `<circle cx="55" cy="45" r="32" fill="#2d3748" stroke="#1a202c" stroke-width="2"/>` +
             // Dış rotor zil kovanı (Outrunner bell)
             `<circle cx="55" cy="45" r="28" fill="#1a202c"/>` +
             // Havalandırma radyal yarıkları
             `<circle cx="55" cy="45" r="20" fill="#2b6cb0" stroke="#4299e1" stroke-width="1.5"/>` +
             // Dönen 3 kanatlı pervane / mil
             `<g transform="rotate(${ang} 55 45)">` +
               `<circle cx="55" cy="45" r="8" fill="#cbd5e0"/>` +
               `<path d="M55 45 L50 20 L60 20 Z" fill="#e2e8f0"/>` +
               `<path d="M55 45 L76 57 L71 66 Z" fill="#e2e8f0"/>` +
               `<path d="M55 45 L34 57 L39 66 Z" fill="#e2e8f0"/>` +
               `<circle cx="55" cy="45" r="4" fill="#e53e3e"/>` +
             `</g>` +
             [25, 45, 65].map(y => lead(0, y, 23, y)).join('') +
             T(55, 47, rpm > 0 ? (rpm + ' RPM') : 'BLDC', { a: 'middle', fs: 6.5, fill: '#fff', c: 'pl', w: 700 }) +
             T(55, 66, P.p.kv + ' KV', { a: 'middle', fs: 6, fill: '#63b3ed', c: 'pl' });
    },
    build(P, B) {
      const u = B.pin(0), v = B.pin(1), w = B.pin(2);
      const r = (P.p.r || 0.18) / 2; // Yıldız noktasına direnç
      // Yıldız (Star / Y) nötr noktası
      const n = B.node();
      B.add({ t: 'R', a: u, b: n, G: 1 / r });
      B.add({ t: 'R', a: v, b: n, G: 1 / r });
      B.add({ t: 'R', a: w, b: n, G: 1 / r });
    },
    step(P, S) {
      const st = P.st;
      if (st.ang == null) { st.ang = 0; st.rpm = 0; }
      const vu = S.v(0), vv = S.v(1), vw = S.v(2);
      // Faz-faz gerilimleri RMS eşdeğeri
      const vAvg = (Math.abs(vu - vv) + Math.abs(vv - vw) + Math.abs(vw - vu)) / 3;
      const kv = P.p.kv || 1000;
      // Dönen manyetik alan frekansı
      const targetRpm = vAvg * kv * 0.85;
      st.rpm = (st.rpm || 0) + (targetRpm - (st.rpm || 0)) * Math.min(1, S.dt * 10);
      const dAng = (st.rpm * 360 / 60) * S.dt;
      st.ang = ((st.ang || 0) + dAng) % 360;
    },
    info(P, S) {
      const vu = S.v(0), vv = S.v(1), vw = S.v(2);
      const vRMS = fx((Math.abs(vu - vv) + Math.abs(vv - vw) + Math.abs(vw - vu)) / 3, 2);
      return [
        ['Rotor Hızı', Math.round(P.st.rpm || 0) + ' RPM'],
        ['Ortalama Faz Gerilimi', vRMS + ' V'],
        ['KV Katsayısı', P.p.kv + ' RPM/V'],
        ['Kutup Sayısı', (P.p.poles || 14) + ' Kutup']
      ];
    }
  });

  /* ======================================================================
     7. ESC ENTEGRELİ DRONE BLDC MOTORU (bldc-esc)
     ====================================================================== */
  D.def('bldc-esc', {
    n: 'BLDC Drone Motoru (ESC Entegreli)', cat: 'cikis', ref: 'M', w: 100, h: 90, dyn: true,
    tags: 'bldc drone pervane esc motor fircasiz pwm itki',
    desc: 'Elektronik Hız Kontrolcüsü (ESC) entegreli fırçasız drone motoru. Doğrudan mikrodenetleyiciden standart servo/ESC PWM darbesi (1000 µs = Duruyor / %0 gaz, 2000 µs = Tam gaz / %100) ile kontrol edilir. Güç, RPM ve gram cinsinden itki kuvvetini canlı hesaplar.',
    pins: [
      { n: 'GND (Siyah / Güç & Sinyal)', l: 'GND', x: 0, y: 25, d: 'l', g: true },
      { n: '+V Besleme (Kırmızı / 7.4–16.8V)', l: '+V', x: 0, y: 45, d: 'l' },
      { n: 'Sinyal (Beyaz / 50–400Hz PWM)', l: 'S', x: 0, y: 65, d: 'l' }
    ],
    p: { vnom: 11.1, maxThrust: 950 },
    ui: [
      { k: 'vnom', l: 'Pil Gerilimi', t: 'sel', o: [[7.4, '7.4 V (2S LiPo)'], [11.1, '11.1 V (3S LiPo)'], [14.8, '14.8 V (4S LiPo)']] },
      { k: 'maxThrust', l: 'Maksimum İtki Kuvveti', t: 'num', u: 'g', min: 200, max: 3000, step: 50, d: 950 }
    ],
    draw(P) {
      const st = P.st;
      const ang = Math.round(st.ang || 0);
      const thr = Math.round(st.throttle || 0);
      const rpm = Math.round(st.rpm || 0);

      return `<rect x="10" y="14" width="45" height="62" rx="4" fill="#1a202c" stroke="#2d3748" stroke-width="1.5"/>` +
             // ESC devre kartı
             `<rect x="14" y="18" width="37" height="18" rx="2" fill="#2b6cb0"/>` +
             T(32, 30, 'ESC', { a: 'middle', fs: 6, fill: '#fff', c: 'pttl', w: 700 }) +
             // Motor kovanı
             `<circle cx="70" cy="45" r="22" fill="#2d3748" stroke="#cbd5e0" stroke-width="1.5"/>` +
             // 3 palli drone pervanesi
             `<g transform="rotate(${ang} 70 45)">` +
               `<circle cx="70" cy="45" r="6" fill="#e53e3e"/>` +
               `<path d="M70 45 Q75 25 80 15 Q75 12 70 20 Z" fill="#e2e8f0" opacity="0.9"/>` +
               `<path d="M70 45 Q90 55 95 65 Q90 68 85 60 Z" fill="#e2e8f0" opacity="0.9"/>` +
               `<path d="M70 45 Q50 60 40 68 Q38 62 48 55 Z" fill="#e2e8f0" opacity="0.9"/>` +
             `</g>` +
             lead(0, 25, 10, 25) + lead(0, 45, 10, 45) + lead(0, 65, 10, 65) +
             T(32, 52, thr + '% Gaz', { a: 'middle', fs: 6.5, fill: thr > 0 ? '#68d391' : '#a0aec0', c: 'pl', w: 700 }) +
             T(32, 64, rpm > 0 ? (rpm + ' RPM') : '0 RPM', { a: 'middle', fs: 6, fill: '#fff', c: 'pl', w: 700 });
    },
    build(P, B) {
      const gnd = B.pin(0), vcc = B.pin(1), sig = B.pin(2);
      const st = P.st;
      if (st.ang == null) { st.ang = 0; st.throttle = 0; st.rpm = 0; }
      // Sinyal giriş direnci
      B.add({ t: 'R', a: sig, b: gnd, G: 1 / 100e3 });
      // Gaz durumuna göre güç tüketimi (akım çeken yük)
      B.add({
        t: 'BI', a: vcc, b: gnd, lag: true, s: [vcc, gnd],
        f: V => {
          const v = Math.max(0, V[0] - V[1]);
          if (v < 5) return 0.02; // boşta 20 mA
          const thr = (st.throttle || 0) / 100;
          return 0.03 + Math.pow(thr, 2.5) * 12.0; // Maksimum 12 A akım
        }
      });
    },
    step(P, S) {
      const st = P.st;
      const gnd = S.v(0), vcc = S.v(1) - gnd, sig = S.v(2) - gnd;
      const isHigh = sig > 1.8;

      // PWM Darbe Genişliği Ölçümü
      st.tw = (st.tw || 0) + S.dt;
      if (isHigh) st.th = (st.th || 0) + S.dt;

      if (isHigh && !st.lastHigh) {
        // Yükselen kenar: önceki periyot bitti
        if (st.lastW != null && st.lastW >= 0.0008 && st.lastW <= 0.0024 && st.tw > 0.002) {
          // 1000 µs (0%) - 2000 µs (100%) dönüşümü
          const wUs = st.lastW * 1e6;
          const thr = Math.max(0, Math.min(100, ((wUs - 1000) / 1000) * 100));
          st.throttle = thr;
        }
        st.tw = 0;
      }
      if (!isHigh && st.lastHigh) {
        st.lastW = st.th;
        st.th = 0;
      }
      st.lastHigh = isHigh;

      if (vcc > 6.0) {
        const targetRpm = ((st.throttle || 0) / 100) * 12500;
        st.rpm = (st.rpm || 0) + (targetRpm - (st.rpm || 0)) * Math.min(1, S.dt * 12);
        st.thrust = Math.pow((st.throttle || 0) / 100, 2) * (P.p.maxThrust || 950);
      } else {
        st.rpm = 0;
        st.thrust = 0;
      }

      const dAng = ((st.rpm || 0) * 360 / 60) * S.dt;
      st.ang = ((st.ang || 0) + dAng) % 360;
    },
    info(P, S) {
      const v = S.vs(1) - S.vs(0);
      const i = S.is(1);
      return [
        ['Gaz Seviyesi', Math.round(P.st.throttle || 0) + ' %'],
        ['Pervane Devri', Math.round(P.st.rpm || 0) + ' RPM'],
        ['İtki Kuvveti', Math.round(P.st.thrust || 0) + ' gram'],
        ['Besleme Gerilimi', fx(v, 2) + ' V'],
        ['Motor Akımı', si(Math.abs(i), 'A')],
        ['Güç Tüketimi', si(Math.abs(v * i), 'W')]
      ];
    }
  });

  /* ======================================================================
     8. 360° SÜREKLİ DÖNEN SERVO MOTOR (servo-360)
     ====================================================================== */
  D.def('servo-360', {
    n: 'Servo Motor 360° (Sürekli Dönen)', cat: 'cikis', ref: 'M', w: 80, h: 60, dyn: true,
    tags: 'servo 360 sürekli donen tekerlek continuous rotation',
    desc: '360 derece sürekli dönebilen servo motor. Açı konumu yerine hız ve yön kontrol edilir: 1.5 ms darbede durur, 1.0 ms darbede saat yönünün tersine tam hız, 2.0 ms darbede saat yönünde tam hız döner.',
    pins: [
      { n: 'GND (Kahverengi)', l: 'GND', x: 0, y: 20, d: 'l', g: true },
      { n: '+V (Kırmızı / 4.8–6V)', l: '+', x: 0, y: 30, d: 'l' },
      { n: 'Sinyal (Turuncu)', l: 'S', x: 0, y: 40, d: 'l' }
    ],
    p: { rpmMax: 60 },
    ui: [
      { k: 'rpmMax', l: 'Maksimum Dönüş Hızı', t: 'num', u: 'RPM', min: 20, max: 150, step: 10, d: 60 }
    ],
    draw(P) {
      const st = P.st;
      const ang = Math.round(st.ang || 0);
      const spd = Math.round(st.speed || 0);

      return `<rect x="10" y="12" width="60" height="36" rx="2" fill="#1a202c" stroke="#2d3748"/>` +
             `<rect x="4" y="26" width="72" height="8" fill="#2d3748"/>` +
             `<circle cx="55" cy="30" r="10" fill="#cbd5e0"/>` +
             // 360 Tekerlek / Servo Horn
             `<g transform="rotate(${ang} 55 30)">` +
               `<circle cx="55" cy="30" r="8" fill="#e2e8f0"/>` +
               `<line x1="55" y1="18" x2="55" y2="42" stroke="#4a5568" stroke-width="3" stroke-linecap="round"/>` +
               `<line x1="43" y1="30" x2="67" y2="30" stroke="#4a5568" stroke-width="3" stroke-linecap="round"/>` +
               `<circle cx="55" cy="30" r="3" fill="#e53e3e"/>` +
             `</g>` +
             T(28, 25, '360°', { a: 'middle', fs: 6, fill: '#cbd5e0', c: 'pl', w: 700 }) +
             T(28, 40, Math.abs(spd) > 0 ? (spd + '%') : 'DURUYOR', { a: 'middle', fs: 6, fill: Math.abs(spd) > 0 ? '#68d391' : '#a0aec0', c: 'pl', w: 700 }) +
             lead(0, 20, 10, 20) + lead(0, 30, 10, 30) + lead(0, 40, 10, 40);
    },
    build(P, B) {
      const g = B.pin(0), v = B.pin(1), s = B.pin(2);
      const st = P.st;
      if (st.ang == null) { st.ang = 0; st.speed = 0; }
      B.add({ t: 'R', a: s, b: g, G: 1 / 50e3 });
      B.add({
        t: 'BI', a: v, b: g, lag: true, s: [v, g],
        f: V => {
          const vv = V[0] - V[1];
          if (vv < 3) return 0.005;
          return 0.01 + (Math.abs(st.speed || 0) / 100) * 0.25;
        }
      });
    },
    step(P, S) {
      const st = P.st;
      const v = S.v(2) - S.v(0), vcc = S.v(1) - S.v(0);
      const hi = v > 1.4;

      st.tw = (st.tw || 0) + S.dt;
      if (hi) st.th = (st.th || 0) + S.dt;
      if (hi && !st.hi) {
        if (st.lastW != null && st.lastW > 0.0008 && st.lastW < 0.0022 && st.tw > 0.01) {
          // 1.5 ms nötr (durma noktası), 1.0 ms = -100%, 2.0 ms = +100%
          const delta = (st.lastW - 0.0015) / 0.0005;
          st.speed = Math.abs(delta) < 0.05 ? 0 : Math.max(-100, Math.min(100, delta * 100));
        }
        st.tw = 0;
      }
      if (!hi && st.hi) st.lastW = st.th, st.th = 0;
      st.hi = hi;

      if (vcc > 4.0) {
        const rpm = ((st.speed || 0) / 100) * (P.p.rpmMax || 60);
        st.rpm = rpm;
        const dAng = (rpm * 360 / 60) * S.dt;
        st.ang = ((st.ang || 0) + dAng) % 360;
      } else {
        st.rpm = 0;
      }
    },
    info(P, S) {
      return [
        ['Hız & Yön', Math.round(P.st.speed || 0) + ' % (' + (P.st.speed > 0 ? 'İleri / CW' : P.st.speed < 0 ? 'Geri / CCW' : 'Duruyor') + ')'],
        ['Devir', Math.round(Math.abs(P.st.rpm || 0)) + ' RPM'],
        ['Darbe Genişliği', P.st.lastW ? fx(P.st.lastW * 1e3, 2) + ' ms' : '—'],
        ['Besleme Gerilimi', fx(S.vs(1) - S.vs(0), 2) + ' V']
      ];
    }
  });

})();
