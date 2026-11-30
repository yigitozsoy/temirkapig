/* Devre 3D Simülatörü · Göstergeler ve Çıktılar (LED, LCD, OLED, Buzzer, 7-Segment)
   - led: 5mm Through-hole LED (şeffaf/renkli kubbe, katot düz kenar, iç reflektör çanağı ve anvil/post, dinamik PointLight)
   - led-rgb: 5mm 4 bacaklı RGB LED (mat difüzör kubbe, 4 bacak, dinamik kanal akımı karışımı)
   - seg7: Tek haneli 7 segment gösterge (10 bacak, dinamik segment a-g + dp kontrolü)
   - tm1637: 4 haneli saat/sayaç modülü (kırmızı akrilik filtre, saat iki noktası ':', dinamik kanvas dokusu)
   - lcd1602: 16×2 Karakter LCD (I2C PCF8574 sırt kartı, mavi/yeşil arka ışık, 5×8 piksel matris yazı)
   - oled: 0.96 inç 128×64 I2C OLED (SSD1306, sarı/mavi çift renkli ekran, dinamik grafik ve telemetri)
   - lamba: 12V Akkor ampul (şeffaf cam küre, pirinç soket, korlaşan tungsten flaman ve sıcak akkor ışık)
   - buzzer-aktif: 5V Aktif piezo buzzer (ses deliği, koruyucu yıkama etiketi, (+) işareti, ses halkaları)
   - buzzer-pasif: Pasif manyetik hoparlör / dönüştürücü (titreşen metal diyafram, frekans dalgaları)
*/

(function () {
  'use strict';

  // Global Devre3D nesnesi ve model kayıt defteri
  const Devre3D = window.Devre3D = window.Devre3D || {};
  Devre3D.models = Devre3D.models || {};
  if (!Devre3D.registerModel) {
    Devre3D.registerModel = function (type, builderFn) {
      Devre3D.models[type] = builderFn;
    };
  }

  /* ======================================================================
     YARDIMCI FONKSİYONLAR VE MATERYAL FABRİKASI
     ====================================================================== */

  const LED_COLORS = {
    kirmizi: { hex: 0xff2818, css: '#ff2818', name: 'Kırmızı' },
    turuncu: { hex: 0xff8010, css: '#ff8010', name: 'Turuncu' },
    sari:    { hex: 0xffd000, css: '#ffd000', name: 'Sarı' },
    yesil:   { hex: 0x30e030, css: '#30e030', name: 'Yeşil' },
    yesil3:  { hex: 0x00ff66, css: '#00ff66', name: 'Yeşil (Saf)' },
    mavi:    { hex: 0x2080ff, css: '#2080ff', name: 'Mavi' },
    beyaz:   { hex: 0xfffaea, css: '#fffaea', name: 'Beyaz' },
    pembe:   { hex: 0xff40b0, css: '#ff40b0', name: 'Pembe' },
    uv:      { hex: 0x9933ff, css: '#9933ff', name: 'UV (Mor Ötesi)' },
    ir:      { hex: 0x551111, css: '#551111', name: 'Kızılötesi (IR)' }
  };

  function resolveColor(key, defaultCol) {
    if (!key) return defaultCol || LED_COLORS.kirmizi;
    if (typeof key === 'string') {
      const lower = key.toLowerCase();
      if (LED_COLORS[lower]) return LED_COLORS[lower];
      if (lower.startsWith('#') || lower.startsWith('rgb')) {
        return { hex: parseInt(lower.replace('#', '0x'), 16) || 0xff2818, css: lower, name: 'Özel' };
      }
    }
    return defaultCol || LED_COLORS.kirmizi;
  }

  // Güvenli Tuval (Canvas) Üretici
  function safeCreateCanvas(w, h) {
    if (typeof document !== 'undefined' && document.createElement) {
      const c = document.createElement('canvas');
      c.width = w;
      c.height = h;
      return c;
    }
    return {
      width: w,
      height: h,
      getContext: () => ({
        fillRect: () => {},
        strokeRect: () => {},
        clearRect: () => {},
        beginPath: () => {},
        moveTo: () => {},
        lineTo: () => {},
        stroke: () => {},
        fill: () => {},
        arc: () => {},
        fillText: () => {},
        measureText: () => ({ width: 10 }),
        drawImage: () => {}
      })
    };
  }

  // Metalik bacak (pin wire) üretici
  function createLeadWire(THREE, x, z, yTop, yBottom, radius, isGold) {
    const len = Math.abs(yTop - yBottom);
    const geo = new THREE.CylinderGeometry(radius || 0.25, radius || 0.25, len, 10);
    const mat = new THREE.MeshStandardMaterial({
      color: isGold ? 0xdfb15b : 0xd2d6dc,
      metalness: 0.9,
      roughness: 0.25
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.set(x, (yTop + yBottom) / 2, z);
    mesh.castShadow = true;
    return mesh;
  }

  // Temiz kaynak serbest bırakma (dispose)
  function disposeThreeObject(obj) {
    if (!obj) return;
    obj.traverse(child => {
      if (child.geometry) child.geometry.dispose();
      if (child.material) {
        if (Array.isArray(child.material)) {
          child.material.forEach(m => {
            if (m.map) m.map.dispose();
            m.dispose();
          });
        } else {
          if (child.material.map) child.material.map.dispose();
          child.material.dispose();
        }
      }
    });
  }

  /* ======================================================================
     1. LED (5mm / 3mm Through-Hole LED)
     ====================================================================== */
  Devre3D.registerModel('led', function (P, THREE) {
    THREE = THREE || window.THREE;
    const group = new THREE.Group();
    group.name = 'LED_5mm_' + (P.id || '');

    const colorDef = resolveColor(P.p && (P.p.c || P.p.col || P.p.color), LED_COLORS.kirmizi);

    // 5mm (varsayılan) veya 3mm boyut desteği
    const is3mm = !!(P.p && (P.p.size === 3 || P.p.dia === 3 || (P.p.pkg && String(P.p.pkg).includes('3'))));
    const s = is3mm ? 0.65 : 1.0;

    // 1.1 Katot düz kenarlı (flat edge) taban flanşı (rim)
    const rimShape = new THREE.Shape();
    const R_rim = 2.85 * s;
    const flatX = 2.25 * s; // Katot tarafında (+X) düz kesik
    const flatAngle = Math.acos(flatX / R_rim);
    rimShape.absarc(0, 0, R_rim, flatAngle, Math.PI * 2 - flatAngle, false);
    rimShape.lineTo(flatX, -R_rim * Math.sin(flatAngle));
    rimShape.closePath();

    const rimGeo = new THREE.ExtrudeGeometry(rimShape, {
      depth: 1.0 * s,
      bevelEnabled: true,
      bevelSegments: 2,
      bevelSize: 0.15 * s,
      bevelThickness: 0.15 * s
    });
    rimGeo.rotateX(Math.PI / 2);
    rimGeo.translate(0, 0.5 * s, 0);

    // 1.2 Epoksi gövde silindiri ve tepe kubbesi (hemisphere)
    const bodyCylGeo = new THREE.CylinderGeometry(2.5 * s, 2.5 * s, 4.4 * s, 32);
    bodyCylGeo.translate(0, 3.2 * s, 0);

    const domeGeo = new THREE.SphereGeometry(2.5 * s, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2);
    domeGeo.translate(0, 5.4 * s, 0);

    // Yarı saydam parlak epoksi materyal
    const epoxyMat = new THREE.MeshPhysicalMaterial ? new THREE.MeshPhysicalMaterial({
      color: colorDef.hex,
      roughness: 0.1,
      metalness: 0.05,
      transmission: 0.82,
      thickness: 2.5 * s,
      transparent: true,
      opacity: 0.82,
      ior: 1.52,
      emissive: new THREE.Color(colorDef.hex),
      emissiveIntensity: 0
    }) : new THREE.MeshStandardMaterial({
      color: colorDef.hex,
      roughness: 0.18,
      metalness: 0.08,
      transparent: true,
      opacity: 0.78,
      emissive: new THREE.Color(colorDef.hex),
      emissiveIntensity: 0
    });

    const rimMesh = new THREE.Mesh(rimGeo, epoxyMat);
    const cylMesh = new THREE.Mesh(bodyCylGeo, epoxyMat);
    const domeMesh = new THREE.Mesh(domeGeo, epoxyMat);
    group.add(rimMesh);
    group.add(cylMesh);
    group.add(domeMesh);

    // 1.3 İç Reflektör Çanağı (Cathode Anvil) ve Anot Çubuğu (Anode Post)
    const metalMat = new THREE.MeshStandardMaterial({
      color: 0xd8dde4,
      metalness: 0.95,
      roughness: 0.2
    });

    // Katot tarafı: Anvil (geniş bayrak/çanak)
    const anvilGroup = new THREE.Group();
    const anvilStemGeo = new THREE.CylinderGeometry(0.25 * s, 0.25 * s, 3.2 * s, 8);
    anvilStemGeo.translate(1.0 * s, 2.1 * s, 0);
    const anvilStem = new THREE.Mesh(anvilStemGeo, metalMat);

    // Reflektör konisi/çanağı
    const cupGeo = new THREE.ConeGeometry(0.8 * s, 0.7 * s, 12, 1, true);
    cupGeo.translate(0.2 * s, 3.6 * s, 0);
    const cupMesh = new THREE.Mesh(cupGeo, metalMat);
    anvilGroup.add(anvilStem);
    anvilGroup.add(cupMesh);
    group.add(anvilGroup);

    // Anot tarafı: Post (ince direk)
    const postGeo = new THREE.CylinderGeometry(0.2 * s, 0.2 * s, 3.2 * s, 8);
    postGeo.translate(-1.0 * s, 2.1 * s, 0);
    const postMesh = new THREE.Mesh(postGeo, metalMat);
    group.add(postMesh);

    // Çanak içinde ışıyan minik LED kristali (die)
    const dieGeo = new THREE.BoxGeometry(0.35 * s, 0.2 * s, 0.35 * s);
    const dieMat = new THREE.MeshStandardMaterial({
      color: colorDef.hex,
      emissive: new THREE.Color(colorDef.hex),
      emissiveIntensity: 0,
      roughness: 0.3
    });
    const dieMesh = new THREE.Mesh(dieGeo, dieMat);
    dieMesh.position.set(0.2 * s, 3.6 * s, 0);
    group.add(dieMesh);

    // Altın mikron tel bağ (bond wire: kristalden anoda köprü)
    const wireCurve = new THREE.QuadraticBezierCurve3(
      new THREE.Vector3(0.2 * s, 3.7 * s, 0),
      new THREE.Vector3(-0.4 * s, 4.3 * s, 0),
      new THREE.Vector3(-1.0 * s, 3.6 * s, 0)
    );
    const wireGeo = new THREE.TubeGeometry(wireCurve, 8, 0.04 * s, 6, false);
    const wireMat = new THREE.MeshStandardMaterial({ color: 0xffd24d, metalness: 0.9, roughness: 0.2 });
    const wireMesh = new THREE.Mesh(wireGeo, wireMat);
    group.add(wireMesh);

    // 1.4 İki Bacak: Anot (uzun, x = -1.27), Katot (kısa, x = +1.27)
    // Stopper çentikleri (standoff crimp)
    const leadAnode = createLeadWire(THREE, -1.27, 0, 0.5 * s, -12.0, 0.25, false);
    const leadCathode = createLeadWire(THREE, 1.27, 0, 0.5 * s, -9.5, 0.25, false);
    group.add(leadAnode);
    group.add(leadCathode);

    // 1.5 Gerçek Işık Kaynağı (PointLight) ve Yanmış Çekirdek (Burnt Core)
    const pointLight = new THREE.PointLight(colorDef.hex, 0, 80, 1.6);
    pointLight.position.set(0, 5.2 * s, 0);
    group.add(pointLight);

    const burntGeo = new THREE.SphereGeometry(0.75 * s, 12, 10);
    const burntMat = new THREE.MeshStandardMaterial({
      color: 0x080503,
      roughness: 0.9,
      metalness: 0.1,
      visible: false
    });
    const burntMesh = new THREE.Mesh(burntGeo, burntMat);
    burntMesh.position.set(0.2 * s, 3.6 * s, 0);
    group.add(burntMesh);

    // Pin Konumları (Pin 0: Anot +, Pin 1: Katot -)
    const pinPositions = [
      new THREE.Vector3(-1.27, -12.0, 0),
      new THREE.Vector3(1.27, -9.5, 0)
    ];

    group.getPinLocalPos = function (i) {
      return (pinPositions[i] || new THREE.Vector3(0, 0, 0)).clone();
    };

    group.getPinWorldPos = function (i) {
      const lp = this.getPinLocalPos(i);
      this.updateMatrixWorld(true);
      return this.localToWorld(lp.clone());
    };

    group.userData.getPinLocalPos = group.getPinLocalPos;
    group.userData.getPinWorldPos = group.getPinWorldPos;
    group.userData.pins = [leadAnode, leadCathode];
    group.userData.part = P;

    // 1.6 Dinamik Güncelleme (Yüksek Işıma, Canlı PointLight & Hasar Görünümü)
    group.update = function (part, T3, dt) {
      const pData = part || P;
      const st = pData.st || {};
      const params = pData.p || {};
      const imax = params.imax || 0.02;

      // Akım tespiti (P._is, P._i, P.st.i, P.st.i0, P.st.on)
      let curI = 0;
      if (pData._is && typeof pData._is[0] === 'number') curI = Math.max(0, pData._is[0]);
      else if (pData._i != null) curI = Math.max(0, Math.abs(pData._i));
      else if (st.i != null) curI = Math.max(0, st.i);
      else if (st.i0 != null) curI = Math.max(0, st.i0);
      else if (st.on) curI = imax;

      // Ters polarite (reverse polarity) ve aşırı akım (overcurrent) tespiti
      let isReversePolarity = false;
      if (pData._vs && pData._vs.length >= 2) {
        const vDiff = pData._vs[0] - pData._vs[1];
        if (vDiff < -4.0) isReversePolarity = true;
      }
      const isOverCurrent = curI > (imax * 1.8);
      const isDamaged = !!(st.dmg || st.damaged || st.burn || st.pdmg || isReversePolarity || isOverCurrent);

      // Hasar / Yanma kontrolü (Burnt / Damaged state)
      if (isDamaged) {
        epoxyMat.color.setHex(0x1a120c);
        epoxyMat.emissive.setHex(0x000000);
        epoxyMat.emissiveIntensity = 0;
        epoxyMat.roughness = 0.85;
        epoxyMat.opacity = 0.92;
        dieMat.color.setHex(0x060302);
        dieMat.emissiveIntensity = 0;
        pointLight.intensity = 0;
        pointLight.visible = false;
        burntMesh.visible = true;
        burntMesh.scale.set(1.4, 1.4, 1.4);
        return;
      }
      burntMesh.visible = false;
      epoxyMat.roughness = 0.08;

      // Renk parametresi değiştiyse güncelle
      const curCol = resolveColor(params.c || params.col || params.color, LED_COLORS.kirmizi);
      if (epoxyMat.color.getHex() !== curCol.hex) {
        epoxyMat.color.setHex(curCol.hex);
        dieMat.color.setHex(curCol.hex);
        pointLight.color.setHex(curCol.hex);
      }

      // Canlı Işık Yayılımı (Akım > 0.001A olduğunda devreye girer)
      if (curI > 0.001) {
        const ratio = Math.min(2.5, curI / imax);
        const glow = Math.min(4.0, ratio * 2.0);
        epoxyMat.emissive.setHex(curCol.hex);
        epoxyMat.emissiveIntensity = glow * 3.5;
        dieMat.emissive.setHex(curCol.hex);
        dieMat.emissiveIntensity = glow * 10.0;
        pointLight.color.setHex(curCol.hex);
        pointLight.intensity = glow * 5.5;
        pointLight.distance = 55 + ratio * 45; // Breadboard deliklerini, telleri ve komşu elemanları aydınlatır!
        pointLight.decay = 1.6;
        pointLight.visible = true;
      } else {
        epoxyMat.emissiveIntensity = 0;
        dieMat.emissiveIntensity = 0;
        pointLight.intensity = 0;
        pointLight.visible = false;
      }
    };
    group.userData.update = group.update;

    group.dispose = function () {
      disposeThreeObject(group);
    };
    group.userData.dispose = group.dispose;

    return group;
  });

  /* ======================================================================
     2. LED-RGB (5mm 4-Bacaklı RGB LED)
     ====================================================================== */
  Devre3D.registerModel('led-rgb', function (P, THREE) {
    THREE = THREE || window.THREE;
    const group = new THREE.Group();
    group.name = 'LED_RGB_' + (P.id || '');

    // 2.1 Difüz Beyaz / Sütlü Epoksi Kubbe
    const rimShape = new THREE.Shape();
    const R_rim = 2.85;
    const flatX = 2.3;
    const flatAngle = Math.acos(flatX / R_rim);
    rimShape.absarc(0, 0, R_rim, flatAngle, Math.PI * 2 - flatAngle, false);
    rimShape.lineTo(flatX, -R_rim * Math.sin(flatAngle));
    rimShape.closePath();

    const rimGeo = new THREE.ExtrudeGeometry(rimShape, { depth: 0.9, bevelEnabled: false });
    rimGeo.rotateX(Math.PI / 2);
    rimGeo.translate(0, 0.45, 0);

    const bodyCylGeo = new THREE.CylinderGeometry(2.5, 2.5, 4.4, 32);
    bodyCylGeo.translate(0, 3.1, 0);
    const domeGeo = new THREE.SphereGeometry(2.5, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2);
    domeGeo.translate(0, 5.3, 0);

    const milkyMat = new THREE.MeshStandardMaterial({
      color: 0xf5f7fb,
      roughness: 0.3,
      metalness: 0.05,
      transparent: true,
      opacity: 0.88,
      emissive: new THREE.Color(0x000000),
      emissiveIntensity: 0
    });

    group.add(new THREE.Mesh(rimGeo, milkyMat));
    group.add(new THREE.Mesh(bodyCylGeo, milkyMat));
    group.add(new THREE.Mesh(domeGeo, milkyMat));

    // 2.2 İç reflektör çerçevesi ve 3 adet kristal (R, G, B)
    const frameMat = new THREE.MeshStandardMaterial({ color: 0xd4d8e0, metalness: 0.9, roughness: 0.25 });
    const frameGeo = new THREE.BoxGeometry(2.8, 1.4, 0.5);
    frameGeo.translate(0, 3.0, 0);
    group.add(new THREE.Mesh(frameGeo, frameMat));

    // 2.3 4 Bacak: Pin 0: R, Pin 1: Ortak (en uzun), Pin 2: G, Pin 3: B
    const xs = [-3.81, -1.27, 1.27, 3.81];
    const lens = [10.0, 13.5, 11.5, 10.0]; // Ortak bacak en uzun
    const leadMeshes = [];
    const pinPositions = [];

    for (let i = 0; i < 4; i++) {
      const lead = createLeadWire(THREE, xs[i], 0, 0.5, -lens[i], 0.22, false);
      group.add(lead);
      leadMeshes.push(lead);
      pinPositions.push(new THREE.Vector3(xs[i], -lens[i], 0));
    }

    // Gerçek Dinamik Işık (PointLight)
    const pointLight = new THREE.PointLight(0xffffff, 0, 60, 1.8);
    pointLight.position.set(0, 4.5, 0);
    group.add(pointLight);

    group.getPinLocalPos = function (i) {
      return (pinPositions[i] || new THREE.Vector3(0, 0, 0)).clone();
    };
    group.userData.getPinLocalPos = group.getPinLocalPos;
    group.userData.pins = leadMeshes;
    group.userData.part = P;

    // 2.4 Dinamik Güncelleme (Gerçek Zamanlı RGB Additive Color Blending)
    group.update = function (part, T3, dt) {
      const pData = part || P;
      const isArr = pData._is || [];
      // Pin 0: R, Pin 2: G, Pin 3: B
      let iR = 0, iG = 0, iB = 0;
      if (isArr.length >= 4) {
        iR = Math.max(0, Math.abs(isArr[0]));
        iG = Math.max(0, Math.abs(isArr[2]));
        iB = Math.max(0, Math.abs(isArr[3]));
      } else if (pData.st) {
        iR = Math.max(0, pData.st.iR || (pData.st.r ? 0.02 * pData.st.r : 0));
        iG = Math.max(0, pData.st.iG || (pData.st.g ? 0.02 * pData.st.g : 0));
        iB = Math.max(0, pData.st.iB || (pData.st.b ? 0.02 * pData.st.b : 0));
      }

      const r = Math.min(1.0, iR / 0.02);
      const g = Math.min(1.0, iG / 0.02);
      const b = Math.min(1.0, iB / 0.02);
      const maxCurrent = Math.max(iR, iG, iB);
      const total = Math.max(r, g, b);

      if (maxCurrent > 0.001 && total > 0.02) {
        const mixedCol = new THREE.Color(r, g, b);
        milkyMat.emissive.copy(mixedCol);
        milkyMat.emissiveIntensity = total * 3.5;
        milkyMat.color.setRGB(0.35 + 0.65 * r, 0.35 + 0.65 * g, 0.35 + 0.65 * b);
        pointLight.color.copy(mixedCol);
        pointLight.intensity = total * 5.0;
        pointLight.distance = 55 + total * 45;
        pointLight.decay = 1.6;
        pointLight.visible = true;
      } else {
        milkyMat.emissiveIntensity = 0;
        milkyMat.color.setHex(0xf5f7fb);
        pointLight.intensity = 0;
        pointLight.visible = false;
      }
    };
    group.userData.update = group.update;

    group.dispose = function () {
      disposeThreeObject(group);
    };
    group.userData.dispose = group.dispose;

    return group;
  });

  /* ======================================================================
     2.1 SMD LED (0805 / 1206 Paket SMD LED)
     ====================================================================== */
  function buildSMDLED(P, THREE) {
    THREE = THREE || window.THREE;
    const group = new THREE.Group();
    group.name = 'SMD_LED_' + (P.id || '');

    const colorDef = resolveColor(P.p && (P.p.c || P.p.col || P.p.color), LED_COLORS.yesil);

    // 0805 gövde: 2.0mm × 1.25mm × 0.8mm
    const bodyMat = new THREE.MeshStandardMaterial({ color: 0xf0f2f5, roughness: 0.4, metalness: 0.1 });
    const bodyMesh = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.8, 1.25), bodyMat);
    bodyMesh.position.y = 0.4;
    group.add(bodyMesh);

    // Uç lehim terminalleri (end caps)
    const capMat = new THREE.MeshStandardMaterial({ color: 0xd8dde4, metalness: 0.95, roughness: 0.2 });
    const leftCap = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.82, 1.27), capMat);
    leftCap.position.set(-0.85, 0.4, 0);
    const rightCap = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.82, 1.27), capMat);
    rightCap.position.set(0.85, 0.4, 0);
    group.add(leftCap);
    group.add(rightCap);

    // Katot polarite yeşil çizgisi
    const markMat = new THREE.MeshStandardMaterial({ color: 0x16a34a, roughness: 0.5 });
    const markMesh = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.05, 1.0), markMat);
    markMesh.position.set(0.55, 0.82, 0);
    group.add(markMesh);

    // Epoksi kubbe ve iç çip kristali
    const lensMat = new THREE.MeshStandardMaterial({
      color: colorDef.hex,
      roughness: 0.15,
      metalness: 0.05,
      transparent: true,
      opacity: 0.85,
      emissive: new THREE.Color(colorDef.hex),
      emissiveIntensity: 0
    });
    const lensMesh = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.35, 0.9), lensMat);
    lensMesh.position.set(-0.1, 0.9, 0);
    group.add(lensMesh);

    const pointLight = new THREE.PointLight(colorDef.hex, 0, 45, 1.8);
    pointLight.position.set(-0.1, 1.2, 0);
    group.add(pointLight);

    const pinPositions = [
      new THREE.Vector3(-0.85, 0, 0),
      new THREE.Vector3(0.85, 0, 0)
    ];
    group.getPinLocalPos = i => (pinPositions[i] || new THREE.Vector3(0, 0, 0)).clone();
    group.userData.getPinLocalPos = group.getPinLocalPos;
    group.userData.part = P;

    group.update = function (part, T3, dt) {
      const pData = part || P;
      const st = pData.st || {};
      const params = pData.p || {};
      const imax = params.imax || 0.02;

      let curI = 0;
      if (pData._is && typeof pData._is[0] === 'number') curI = Math.max(0, pData._is[0]);
      else if (pData._i != null) curI = Math.max(0, Math.abs(pData._i));
      else if (st.i != null) curI = Math.max(0, st.i);
      else if (st.on) curI = imax;

      if (curI > 0.001) {
        const ratio = Math.min(2.5, curI / imax);
        const glow = Math.min(4.0, ratio * 2.0);
        lensMat.emissive.setHex(colorDef.hex);
        lensMat.emissiveIntensity = glow * 3.5;
        pointLight.color.setHex(colorDef.hex);
        pointLight.intensity = glow * 4.0;
        pointLight.distance = 45 + ratio * 35;
        pointLight.visible = true;
      } else {
        lensMat.emissiveIntensity = 0;
        pointLight.intensity = 0;
        pointLight.visible = false;
      }
    };
    group.userData.update = group.update;
    group.dispose = () => disposeThreeObject(group);
    group.userData.dispose = group.dispose;
    return group;
  }
  Devre3D.registerModel('smd-led', buildSMDLED);
  Devre3D.registerModel('led-smd', buildSMDLED);

  /* ======================================================================
     3. SEG7 (Tek Haneli 7 Segment Gösterge 5161AS/BS)
     ====================================================================== */
  Devre3D.registerModel('seg7', function (P, THREE) {
    THREE = THREE || window.THREE;
    const group = new THREE.Group();
    group.name = 'SEG7_' + (P.id || '');

    // Standart 0.56 inç paket: 12.6mm En × 19.0mm Boy × 8.0mm Yükseklik
    const W = 12.6, H = 19.0, D = 8.0;

    // 3.1 Siyah Mat Plastik Gövde
    const bodyMat = new THREE.MeshStandardMaterial({
      color: 0x161618,
      roughness: 0.6,
      metalness: 0.1
    });
    const bodyGeo = new THREE.BoxGeometry(W, D, H);
    bodyGeo.translate(0, D / 2, 0);
    const bodyMesh = new THREE.Mesh(bodyGeo, bodyMat);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // Ön yüzeydeki hafif gri oyuk panel
    const faceMat = new THREE.MeshStandardMaterial({ color: 0x0f0f12, roughness: 0.7 });
    const faceGeo = new THREE.PlaneGeometry(W - 1.2, H - 1.2);
    faceGeo.rotateX(-Math.PI / 2);
    faceGeo.translate(0, D + 0.02, 0);
    group.add(new THREE.Mesh(faceGeo, faceMat));

    // 3.2 10 Adet DIP Bacak (5 üst sıra, 5 alt sıra)
    const pinPositions = [];
    const leadMeshes = [];
    // Üst sıra: g, f, COM, a, b (Z = -H/2 + 2, Y: 0 -> -6)
    // Alt sıra: e, d, COM2, c, dp (Z = +H/2 - 2, Y: 0 -> -6)
    const xP = [-5.08, -2.54, 0, 2.54, 5.08];
    const zTop = -7.62;
    const zBot = 7.62;

    for (let i = 0; i < 5; i++) {
      const pin = createLeadWire(THREE, xP[i], zTop, 0, -6.5, 0.25, false);
      group.add(pin);
      leadMeshes.push(pin);
      pinPositions.push(new THREE.Vector3(xP[i], -6.5, zTop));
    }
    for (let i = 0; i < 5; i++) {
      const pin = createLeadWire(THREE, xP[i], zBot, 0, -6.5, 0.25, false);
      group.add(pin);
      leadMeshes.push(pin);
      pinPositions.push(new THREE.Vector3(xP[i], -6.5, zBot));
    }

    // 3.3 7 Adet Segment Barı + 1 Adet DP Noktası
    // Segment renk tanımı (kırmızı varsayılan)
    const colorDef = resolveColor(P.p && P.p.c, LED_COLORS.kirmizi);

    const segMeshes = {};
    const segMats = {};

    function makeSegMat() {
      return new THREE.MeshStandardMaterial({
        color: 0x301010,
        emissive: new THREE.Color(colorDef.hex),
        emissiveIntensity: 0,
        roughness: 0.4
      });
    }

    // Segment çizim koordinatları (üst yüzeyde Y = D + 0.05)
    // İtalik eğim: 6 derece
    const slant = 0.08;
    const barThick = 1.05;
    const barLen = 4.2;

    const segDefs = {
      a: { x: 0, z: -5.6, w: barLen, h: barThick, rot: 0 },
      b: { x: 2.6, z: -2.8, w: barThick, h: barLen, rot: slant },
      c: { x: 2.3, z: 2.8, w: barThick, h: barLen, rot: slant },
      d: { x: 0, z: 5.6, w: barLen, h: barThick, rot: 0 },
      e: { x: -2.3, z: 2.8, w: barThick, h: barLen, rot: slant },
      f: { x: -2.6, z: -2.8, w: barThick, h: barLen, rot: slant },
      g: { x: 0, z: 0, w: barLen, h: barThick, rot: 0 }
    };

    Object.keys(segDefs).forEach(key => {
      const d = segDefs[key];
      const mat = makeSegMat();
      const geo = new THREE.BoxGeometry(d.w, 0.1, d.h);
      geo.translate(d.x, D + 0.06, d.z);
      if (d.rot) geo.rotateY(d.rot);
      const mesh = new THREE.Mesh(geo, mat);
      group.add(mesh);
      segMeshes[key] = mesh;
      segMats[key] = mat;
    });

    // DP (Ondalık Noktası)
    const dpMat = makeSegMat();
    const dpGeo = new THREE.CylinderGeometry(0.55, 0.55, 0.1, 16);
    dpGeo.translate(4.2, D + 0.06, 5.6);
    const dpMesh = new THREE.Mesh(dpGeo, dpMat);
    group.add(dpMesh);
    segMeshes.dp = dpMesh;
    segMats.dp = dpMat;

    // Yüzey Işığı
    const segLight = new THREE.PointLight(colorDef.hex, 0, 30, 2.0);
    segLight.position.set(0, D + 4, 0);
    group.add(segLight);

    group.getPinLocalPos = function (i) {
      return (pinPositions[i] || new THREE.Vector3(0, 0, 0)).clone();
    };
    group.userData.getPinLocalPos = group.getPinLocalPos;
    group.userData.pins = leadMeshes;
    group.userData.part = P;

    // 3.4 Dinamik Segment Güncelleme
    // Devre 2D pin haritası: a:3, b:4, c:8, d:6, e:5, f:1, g:0, dp:9
    const pinToSeg = { a: 3, b: 4, c: 8, d: 6, e: 5, f: 1, g: 0, dp: 9 };

    group.update = function (part, T3, dt) {
      const pData = part || P;
      const isArr = pData._is || [];
      const curCol = resolveColor(pData.p && pData.p.c, LED_COLORS.kirmizi);

      let anyLit = false;
      Object.keys(pinToSeg).forEach(k => {
        const pinIdx = pinToSeg[k];
        let lit = false;
        if (isArr[pinIdx] != null) {
          lit = Math.abs(isArr[pinIdx]) > 0.002;
        } else if (pData.st && pData.st.segs) {
          lit = !!pData.st.segs[k];
        }

        const mat = segMats[k];
        if (mat) {
          mat.emissive.setHex(curCol.hex);
          if (lit) {
            mat.emissiveIntensity = 2.0;
            mat.color.setHex(curCol.hex);
            anyLit = true;
          } else {
            mat.emissiveIntensity = 0;
            mat.color.setHex(0x241010);
          }
        }
      });

      segLight.color.setHex(curCol.hex);
      segLight.intensity = anyLit ? 1.5 : 0;
    };
    group.userData.update = group.update;

    group.dispose = function () {
      disposeThreeObject(group);
    };
    group.userData.dispose = group.dispose;

    return group;
  });

  /* ======================================================================
     4. TM1637 (4 Haneli 7 Segment Saat/Sayaç Modülü)
     ====================================================================== */
  Devre3D.registerModel('tm1637', function (P, THREE) {
    THREE = THREE || window.THREE;
    const group = new THREE.Group();
    group.name = 'TM1637_' + (P.id || '');

    // PCB: 42mm Genişlik × 24mm Derinlik × 1.6mm Kalınlık
    const pcbW = 42, pcbH = 1.6, pcbD = 24;

    // 4.1 Mavi/Siyah Lehim Maskeli PCB
    const pcbMat = new THREE.MeshStandardMaterial({
      color: 0x144280,
      roughness: 0.35,
      metalness: 0.15
    });
    const pcbGeo = new THREE.BoxGeometry(pcbW, pcbH, pcbD);
    pcbGeo.translate(0, pcbH / 2, 0);
    const pcbMesh = new THREE.Mesh(pcbGeo, pcbMat);
    group.add(pcbMesh);

    // 4 Köşede M2 montaj delikleri (gümüş halkalar)
    const holeMat = new THREE.MeshStandardMaterial({ color: 0xc8ced6, metalness: 0.9, roughness: 0.3 });
    [[-18, -9], [18, -9], [-18, 9], [18, 9]].forEach(([hx, hz]) => {
      const ringGeo = new THREE.RingGeometry(1.2, 1.8, 16);
      ringGeo.rotateX(-Math.PI / 2);
      ringGeo.translate(hx, pcbH + 0.01, hz);
      group.add(new THREE.Mesh(ringGeo, holeMat));
    });

    // 4.2 4 Haneli 0.36" Kırmızı Ekran Bloğu
    const dispW = 30, dispH = 7.0, dispD = 14;
    const dispBoxMat = new THREE.MeshStandardMaterial({ color: 0x1a1a1c, roughness: 0.5 });
    const dispBoxGeo = new THREE.BoxGeometry(dispW, dispH, dispD);
    dispBoxGeo.translate(-2, pcbH + dispH / 2, 0);
    group.add(new THREE.Mesh(dispBoxGeo, dispBoxMat));

    // Kırmızı Akrilik Filtre Camı
    const filterMat = new THREE.MeshPhysicalMaterial ? new THREE.MeshPhysicalMaterial({
      color: 0xaa0000,
      transparent: true,
      opacity: 0.45,
      roughness: 0.1,
      metalness: 0.1,
      transmission: 0.7
    }) : new THREE.MeshStandardMaterial({
      color: 0xaa0000,
      transparent: true,
      opacity: 0.5,
      roughness: 0.1
    });
    const filterGeo = new THREE.PlaneGeometry(dispW - 0.5, dispD - 0.5);
    filterGeo.rotateX(-Math.PI / 2);
    filterGeo.translate(-2, pcbH + dispH + 0.02, 0);
    group.add(new THREE.Mesh(filterGeo, filterMat));

    // 4.3 Dinamik Kanvas Ekran Dokusu
    const canvas = safeCreateCanvas(256, 128);
    canvas.width = 512;
    canvas.height = 240;
    const ctx = canvas.getContext('2d');

    const texture = new THREE.CanvasTexture(canvas);
    texture.minFilter = THREE.LinearFilter;
    texture.magFilter = THREE.LinearFilter;

    const screenMat = new THREE.MeshBasicMaterial({
      map: texture,
      transparent: false
    });
    const screenGeo = new THREE.PlaneGeometry(dispW - 1.2, dispD - 1.2);
    screenGeo.rotateX(-Math.PI / 2);
    screenGeo.translate(-2, pcbH + dispH + 0.01, 0);
    group.add(new THREE.Mesh(screenGeo, screenMat));

    // 4.4 Sağ Kenarda 4 Pinli Açılı Başlık (CLK, DIO, VCC, GND)
    // Pinler: x = +pcbW/2 (sağda), z boyunca sıralı
    const pinHeaders = [];
    const pinPositions = [];
    const zPins = [-3.81, -1.27, 1.27, 3.81];

    // Siyah plastik başlık bloğu
    const headerBlockMat = new THREE.MeshStandardMaterial({ color: 0x111111, roughness: 0.7 });
    const headerBlock = new THREE.Mesh(new THREE.BoxGeometry(2.5, 3.5, 11), headerBlockMat);
    headerBlock.position.set(pcbW / 2 - 1.5, pcbH + 1.75, 0);
    group.add(headerBlock);

    for (let i = 0; i < 4; i++) {
      // 90 derece bükük altın pin
      const pinV = createLeadWire(THREE, pcbW / 2 - 1.5, zPins[i], pcbH, pcbH + 3.0, 0.3, true);
      const pinH = createLeadWire(THREE, pcbW / 2 + 2.5, zPins[i], pcbH + 3.0, pcbH + 3.0, 0.3, true);
      pinH.rotation.z = Math.PI / 2;
      group.add(pinV);
      group.add(pinH);
      pinHeaders.push(pinV);
      pinPositions.push(new THREE.Vector3(pcbW / 2 + 5.0, pcbH + 3.0, zPins[i]));
    }

    // 4.5 PCB Arkasında TM1637 Sürücü Entegresi (SOIC-16)
    const icMat = new THREE.MeshStandardMaterial({ color: 0x1a1a1a, roughness: 0.4 });
    const icGeo = new THREE.BoxGeometry(9.5, 1.5, 5.0);
    icGeo.translate(2, -0.75, 0);
    group.add(new THREE.Mesh(icGeo, icMat));

    // Işık
    const dispLight = new THREE.PointLight(0xff2818, 0, 35, 2.0);
    dispLight.position.set(-2, pcbH + dispH + 3, 0);
    group.add(dispLight);

    group.getPinLocalPos = function (i) {
      return (pinPositions[i] || new THREE.Vector3(0, 0, 0)).clone();
    };
    group.userData.getPinLocalPos = group.getPinLocalPos;
    group.userData.pins = pinHeaders;
    group.userData.part = P;

    // 4.6 7-Segment Kanvas Çizim Fonksiyonu
    let lastDrawnText = null;
    let lastPower = null;

    function renderDisplay(text, isPowered) {
      if (text === lastDrawnText && isPowered === lastPower) return;
      lastDrawnText = text;
      lastPower = isPowered;

      // Arka plan: Koyu bordo/siyah
      ctx.fillStyle = '#080101';
      ctx.fillRect(0, 0, 512, 240);

      const str = String(text || '12:34').padStart(5, ' ');
      // 4 Hane + İki Nokta (Colon)
      const digitX = [50, 150, 290, 390];
      const colonX = 220;

      // Hane çizici
      const segCoords = {
        a: [10, 10, 50, 10],
        b: [60, 18, 10, 48],
        c: [60, 78, 10, 48],
        d: [10, 126, 50, 10],
        e: [0, 78, 10, 48],
        f: [0, 18, 10, 48],
        g: [10, 68, 50, 10]
      };

      const numMap = {
        '0': ['a', 'b', 'c', 'd', 'e', 'f'],
        '1': ['b', 'c'],
        '2': ['a', 'b', 'g', 'e', 'd'],
        '3': ['a', 'b', 'g', 'c', 'd'],
        '4': ['f', 'g', 'b', 'c'],
        '5': ['a', 'f', 'g', 'c', 'd'],
        '6': ['a', 'f', 'e', 'd', 'c', 'g'],
        '7': ['a', 'b', 'c'],
        '8': ['a', 'b', 'c', 'd', 'e', 'f', 'g'],
        '9': ['a', 'b', 'c', 'd', 'f', 'g'],
        '-': ['g'],
        ' ': []
      };

      let charIdx = 0;
      let hasColon = false;
      for (let i = 0; i < str.length && charIdx < 4; i++) {
        const ch = str[i];
        if (ch === ':') {
          hasColon = true;
          continue;
        }

        const ox = digitX[charIdx];
        const oy = 46;
        const active = numMap[ch] || numMap[' '];

        // Tüm segmentleri çiz (aktif olanlar parlak, pasifler silik hayalet)
        Object.keys(segCoords).forEach(seg => {
          const [sx, sy, sw, sh] = segCoords[seg];
          const on = isPowered && active.includes(seg);

          ctx.fillStyle = on ? '#ff2514' : '#220606';
          if (on) {
            ctx.shadowColor = '#ff3311';
            ctx.shadowBlur = 10;
          } else {
            ctx.shadowBlur = 0;
          }
          ctx.beginPath();
          ctx.roundRect ? ctx.roundRect(ox + sx, oy + sy, sw, sh, 4) : ctx.rect(ox + sx, oy + sy, sw, sh);
          ctx.fill();
        });

        charIdx++;
      }

      // Saat İki Noktası ':'
      if (hasColon || isPowered) {
        ctx.fillStyle = isPowered ? '#ff2514' : '#220606';
        ctx.shadowColor = isPowered ? '#ff3311' : 'transparent';
        ctx.shadowBlur = isPowered ? 8 : 0;
        ctx.beginPath();
        ctx.arc(colonX, 90, 7, 0, Math.PI * 2);
        ctx.arc(colonX, 150, 7, 0, Math.PI * 2);
        ctx.fill();
      }

      ctx.shadowBlur = 0;
      texture.needsUpdate = true;
    }

    // İlk render
    renderDisplay(P.p && P.p.t || '12:34', false);

    // Dinamik Güncelleme
    group.update = function (part, T3, dt) {
      const pData = part || P;
      const isPowered = pData.st && pData.st.ok && pData._bus !== false;
      const text = pData.p && pData.p.t != null ? pData.p.t : '12:34';

      renderDisplay(text, !!isPowered);
      dispLight.intensity = isPowered ? 1.4 : 0;
    };
    group.userData.update = group.update;

    group.dispose = function () {
      texture.dispose();
      disposeThreeObject(group);
    };
    group.userData.dispose = group.dispose;

    return group;
  });

  /* ======================================================================
     5. LCD1602 (16×2 Karakter LCD + I2C PCF8574 Sırt Kartı)
     ====================================================================== */
  Devre3D.registerModel('lcd1602', function (P, THREE) {
    THREE = THREE || window.THREE;
    const group = new THREE.Group();
    group.name = 'LCD1602_' + (P.id || '');

    // Standart 1602 Boyutları: 80mm Genişlik × 36mm Derinlik × 1.6mm PCB
    const pcbW = 80, pcbH = 1.6, pcbD = 36;

    // 5.1 Koyu Yeşil PCB
    const pcbMat = new THREE.MeshStandardMaterial({ color: 0x1a5c2d, roughness: 0.35, metalness: 0.1 });
    const pcbGeo = new THREE.BoxGeometry(pcbW, pcbH, pcbD);
    pcbGeo.translate(0, pcbH / 2, 0);
    group.add(new THREE.Mesh(pcbGeo, pcbMat));

    // 4 Montaj Deliği
    const holeMat = new THREE.MeshStandardMaterial({ color: 0xd0d8e2, metalness: 0.9, roughness: 0.3 });
    [[-37, -15], [37, -15], [-37, 15], [37, 15]].forEach(([hx, hz]) => {
      const rGeo = new THREE.RingGeometry(1.5, 2.5, 16);
      rGeo.rotateX(-Math.PI / 2);
      rGeo.translate(hx, pcbH + 0.01, hz);
      group.add(new THREE.Mesh(rGeo, holeMat));
    });

    // Üst kenar 16 pinlik konnektör lehim adacıkları
    for (let p = 0; p < 16; p++) {
      const pinPad = new THREE.Mesh(new THREE.RingGeometry(0.4, 0.9, 10), holeMat);
      pinPad.rotation.x = -Math.PI / 2;
      pinPad.position.set(-34 + p * 2.54, pcbH + 0.01, -15);
      group.add(pinPad);
    }

    // 5.2 Siyah Metal Bezel Çerçeve (71mm × 24mm × 4mm)
    const bezelW = 71, bezelH = 3.8, bezelD = 24;
    const bezelMat = new THREE.MeshStandardMaterial({
      color: 0x1b1c1e,
      metalness: 0.8,
      roughness: 0.3
    });
    const bezelGeo = new THREE.BoxGeometry(bezelW, bezelH, bezelD);
    bezelGeo.translate(0, pcbH + bezelH / 2, 0);
    group.add(new THREE.Mesh(bezelGeo, bezelMat));

    // 5.3 Karakter Ekranı Kanvas Dokusu (16 Karakter × 2 Satır 5×8 Matris)
    const canvas = safeCreateCanvas(256, 128);
    canvas.width = 512;
    canvas.height = 160;
    const ctx = canvas.getContext('2d');

    const texture = new THREE.CanvasTexture(canvas);
    texture.minFilter = THREE.LinearFilter;
    texture.magFilter = THREE.LinearFilter;

    const screenMat = new THREE.MeshBasicMaterial({ map: texture });
    const screenGeo = new THREE.PlaneGeometry(64, 15);
    screenGeo.rotateX(-Math.PI / 2);
    screenGeo.translate(0, pcbH + bezelH + 0.02, 0);
    group.add(new THREE.Mesh(screenGeo, screenMat));

    // 5.4 I2C PCF8574 Sırt Kartı (Piggyback)
    // LCD arkasında mavi modül + 4 pinli açı başlığı (GND, VCC, SDA, SCL)
    const i2cMat = new THREE.MeshStandardMaterial({ color: 0x1f4e9a, roughness: 0.4 });
    const i2cPcb = new THREE.Mesh(new THREE.BoxGeometry(40, 1.6, 18), i2cMat);
    i2cPcb.position.set(-15, -1.0, 0);
    group.add(i2cPcb);

    // Mavi kontrast potansiyometresi
    const potMat = new THREE.MeshStandardMaterial({ color: 0x2266cc, roughness: 0.5 });
    const potMesh = new THREE.Mesh(new THREE.BoxGeometry(6, 4, 6), potMat);
    potMesh.position.set(-22, -3.2, 0);
    group.add(potMesh);

    // Sol kenarda 4 pinli I2C başlığı (GND, VCC, SDA, SCL)
    const pinPositions = [];
    const leadMeshes = [];
    const zI2C = [-4.5, -1.5, 1.5, 4.5];

    for (let i = 0; i < 4; i++) {
      const pin = createLeadWire(THREE, -pcbW / 2 + 2, zI2C[i], 0, -8.0, 0.3, true);
      group.add(pin);
      leadMeshes.push(pin);
      pinPositions.push(new THREE.Vector3(-pcbW / 2 + 2, -8.0, zI2C[i]));
    }

    // Arka Işık Parlaması
    const bgLight = new THREE.PointLight(0x3a88ff, 0, 45, 2.0);
    bgLight.position.set(0, pcbH + bezelH + 4, 0);
    group.add(bgLight);

    group.getPinLocalPos = function (i) {
      return (pinPositions[i] || new THREE.Vector3(0, 0, 0)).clone();
    };
    group.userData.getPinLocalPos = group.getPinLocalPos;
    group.userData.pins = leadMeshes;
    group.userData.part = P;

    // 5.5 Ekran Yazı Render Fonksiyonu
    let lastL1 = null, lastL2 = null, lastState = null;

    function renderLcd(l1, l2, isPowerOn, isBusActive) {
      const stateKey = `${l1}_${l2}_${isPowerOn}_${isBusActive}`;
      if (stateKey === lastState) return;
      lastState = stateKey;

      if (!isPowerOn) {
        // Kapalı LCD ekranı
        ctx.fillStyle = '#142236';
        ctx.fillRect(0, 0, 512, 160);
        texture.needsUpdate = true;
        return;
      }

      // Mavi arka ışık
      ctx.fillStyle = '#1e68e0';
      ctx.fillRect(0, 0, 512, 160);

      // 16×2 5×8 Matris Karakter Blok Yuvaları
      ctx.fillStyle = '#1648a8';
      for (let r = 0; r < 2; r++) {
        for (let c = 0; c < 16; c++) {
          ctx.fillRect(20 + c * 29.5, 22 + r * 64, 25, 48);
        }
      }

      // I2C bağlı değilse açılışta 1. satırda dolu bloklar (klasik HD44780 davranışı)
      if (!isBusActive) {
        ctx.fillStyle = '#3a88ff';
        for (let c = 0; c < 16; c++) {
          ctx.fillRect(22 + c * 29.5, 24, 21, 44);
        }
        texture.needsUpdate = true;
        return;
      }

      // Gerçek Karakterler
      ctx.fillStyle = '#e8f4ff';
      ctx.font = 'bold 36px monospace';
      ctx.shadowColor = '#8bc0ff';
      ctx.shadowBlur = 4;

      const line1 = String(l1 || '').padEnd(16, ' ').slice(0, 16);
      const line2 = String(l2 || '').padEnd(16, ' ').slice(0, 16);

      for (let i = 0; i < 16; i++) {
        ctx.fillText(line1[i] || ' ', 24 + i * 29.5, 58);
        ctx.fillText(line2[i] || ' ', 24 + i * 29.5, 122);
      }

      ctx.shadowBlur = 0;
      texture.needsUpdate = true;
    }

    renderLcd(P.p && P.p.l1 || 'Merhaba Dunya!', P.p && P.p.l2 || 'Devre calisiyor', false, false);

    group.update = function (part, T3, dt) {
      const pData = part || P;
      const isPower = !!(pData.st && pData.st.ok);
      const isBus = pData._bus !== false;
      const l1 = pData.p && pData.p.l1 != null ? pData.p.l1 : 'Merhaba Dunya!';
      const l2 = pData.p && pData.p.l2 != null ? pData.p.l2 : 'Devre calisiyor';

      renderLcd(l1, l2, isPower, isBus);
      bgLight.intensity = isPower ? 1.5 : 0;
    };
    group.userData.update = group.update;

    group.dispose = function () {
      texture.dispose();
      disposeThreeObject(group);
    };
    group.userData.dispose = group.dispose;

    return group;
  });

  /* ======================================================================
     6. OLED (0.96 inç 128×64 SSD1306 I2C OLED Modülü)
     ====================================================================== */
  Devre3D.registerModel('oled', function (P, THREE) {
    THREE = THREE || window.THREE;
    const group = new THREE.Group();
    group.name = 'OLED_096_' + (P.id || '');

    // PCB: 27mm × 27mm × 1.2mm
    const pcbSize = 27;
    const pcbH = 1.2;

    // 6.1 Mavi PCB
    const pcbMat = new THREE.MeshStandardMaterial({ color: 0x1b468a, roughness: 0.35, metalness: 0.1 });
    const pcbGeo = new THREE.BoxGeometry(pcbSize, pcbH, pcbSize);
    pcbGeo.translate(0, pcbH / 2, 0);
    group.add(new THREE.Mesh(pcbGeo, pcbMat));

    // 6.2 Ultra İnce OLED Cam Substrat (26.7mm × 19.2mm × 1.0mm)
    const glassW = 26.0, glassD = 18.0, glassH = 0.9;
    const glassMat = new THREE.MeshStandardMaterial({
      color: 0x050507,
      roughness: 0.1,
      metalness: 0.2
    });
    const glassGeo = new THREE.BoxGeometry(glassW, glassH, glassD);
    glassGeo.translate(0, pcbH + glassH / 2, 2.5);
    group.add(new THREE.Mesh(glassGeo, glassMat));

    // Cam alt kenar flex ribon kablosu
    const flexMat = new THREE.MeshStandardMaterial({ color: 0xb87a28, roughness: 0.4, metalness: 0.7 });
    const flexMesh = new THREE.Mesh(new THREE.BoxGeometry(14, 0.2, 2.5), flexMat);
    flexMesh.position.set(0, pcbH + 0.1, 12.0);
    group.add(flexMesh);

    // 6.3 Üst Kenarda 4 Pinli Başlık (GND, VCC, SCL, SDA)
    const pinPositions = [];
    const leadMeshes = [];
    const xPins = [-3.81, -1.27, 1.27, 3.81];
    const zHeader = -10.5;

    // Siyah pin başlık yuvası
    const headerShroud = new THREE.Mesh(
      new THREE.BoxGeometry(11, 2.5, 2.5),
      new THREE.MeshStandardMaterial({ color: 0x151515, roughness: 0.6 })
    );
    headerShroud.position.set(0, pcbH + 1.25, zHeader);
    group.add(headerShroud);

    for (let i = 0; i < 4; i++) {
      const pin = createLeadWire(THREE, xPins[i], zHeader, pcbH + 4.0, -6.0, 0.3, true);
      group.add(pin);
      leadMeshes.push(pin);
      pinPositions.push(new THREE.Vector3(xPins[i], -6.0, zHeader));
    }

    // 6.4 Dinamik SSD1306 OLED Kanvas Dokusu (128×64 Piksel)
    const canvas = safeCreateCanvas(256, 128);
    canvas.width = 256;
    canvas.height = 128;
    const ctx = canvas.getContext('2d');

    const texture = new THREE.CanvasTexture(canvas);
    texture.minFilter = THREE.NearestFilter;
    texture.magFilter = THREE.NearestFilter;

    const oledMat = new THREE.MeshBasicMaterial({ map: texture });
    const oledGeo = new THREE.PlaneGeometry(glassW - 2.5, glassD - 2.5);
    oledGeo.rotateX(-Math.PI / 2);
    oledGeo.translate(0, pcbH + glassH + 0.01, 2.5);
    group.add(new THREE.Mesh(oledGeo, oledMat));

    // Canlı OLED ekran parıltısı (PointLight)
    const screenLight = new THREE.PointLight(0x3ad8ff, 0, 50, 1.8);
    screenLight.position.set(0, pcbH + glassH + 2.5, 2.5);
    group.add(screenLight);

    group.getPinLocalPos = function (i) {
      return (pinPositions[i] || new THREE.Vector3(0, 0, 0)).clone();
    };
    group.userData.getPinLocalPos = group.getPinLocalPos;
    group.userData.pins = leadMeshes;
    group.userData.part = P;

    // 6.5 Dinamik OLED Render (Sarı Üst Başlık + Mavi Gövde)
    let lastOledStr = null;
    let wavePhase = 0;

    function renderOled(l1, l2, isPowerOn, isBus, dt) {
      wavePhase += (dt || 0.02) * 4;
      const key = `${l1}_${l2}_${isPowerOn}_${isBus}_${Math.floor(wavePhase * 5)}`;
      if (key === lastOledStr) return;
      lastOledStr = key;

      // Sonsuz kontrast saf siyah OLED tabanı
      ctx.fillStyle = '#000000';
      ctx.fillRect(0, 0, 256, 128);

      if (!isPowerOn) {
        texture.needsUpdate = true;
        return;
      }

      // Üst 32 piksel: Parlak Kehribar Sarı Başlık Alanı
      ctx.fillStyle = '#ffd21a';
      ctx.font = 'bold 18px monospace';
      ctx.fillText(String(l1 || 'SISTEM OK').slice(0, 16), 8, 22);

      // Ayırıcı çizgi
      ctx.fillRect(4, 28, 248, 2);

      // Alt 96 piksel: Parlak Buz Mavisi Bilgi ve Grafik Alanı
      ctx.fillStyle = '#3ad8ff';
      ctx.strokeStyle = '#3ad8ff';

      if (!isBus) {
        ctx.font = '14px monospace';
        ctx.fillText('I2C BEKLENIYOR', 20, 68);
        ctx.fillText('SDA/SCL BAGLA', 20, 92);
      } else {
        ctx.font = 'bold 24px monospace';
        ctx.fillText(String(l2 || '24.5 C').slice(0, 10), 10, 62);

        // Canlı Mini Osiloskop / Telemetri Dalgası
        ctx.lineWidth = 2;
        ctx.beginPath();
        for (let x = 0; x < 240; x += 4) {
          const y = 98 + Math.sin((x * 0.06) + wavePhase) * 16 + Math.cos((x * 0.12) - wavePhase) * 6;
          if (x === 0) ctx.moveTo(8 + x, y);
          else ctx.lineTo(8 + x, y);
        }
        ctx.stroke();

        // Sağ alt köşe minik durum noktası
        ctx.beginPath();
        ctx.arc(242, 48, 4, 0, Math.PI * 2);
        ctx.fill();
      }

      texture.needsUpdate = true;
    }

    renderOled(P.p && P.p.l1 || 'Sicaklik', P.p && P.p.l2 || '24.5 C', false, false, 0);

    group.update = function (part, T3, dt) {
      const pData = part || P;
      const isPower = !!(pData.st && pData.st.ok);
      const isBus = pData._bus !== false;
      const l1 = pData.p && pData.p.l1 != null ? pData.p.l1 : 'Sicaklik';
      const l2 = pData.p && pData.p.l2 != null ? pData.p.l2 : '24.5 C';

      renderOled(l1, l2, isPower, isBus, dt || 0.02);
      screenLight.intensity = (isPower && isBus) ? 1.4 : 0;
      screenLight.visible = (isPower && isBus);
    };
    group.userData.update = group.update;

    group.dispose = function () {
      texture.dispose();
      disposeThreeObject(group);
    };
    group.userData.dispose = group.dispose;

    return group;
  });

  /* ======================================================================
     7. LAMBA (12V Akkor Otomotiv Ampulü)
     ====================================================================== */
  Devre3D.registerModel('lamba', function (P, THREE) {
    THREE = THREE || window.THREE;
    const group = new THREE.Group();
    group.name = 'Lamba_12V_' + (P.id || '');

    // 7.1 Pirinç Vidalı/Süngülü Duy Tabanı (Bayonet Base)
    const baseRadius = 4.8;
    const baseH = 9.0;
    const brassMat = new THREE.MeshStandardMaterial({
      color: 0xc4963a,
      metalness: 0.85,
      roughness: 0.35
    });
    const baseMesh = new THREE.Mesh(new THREE.CylinderGeometry(baseRadius, baseRadius, baseH, 24), brassMat);
    baseMesh.position.set(0, baseH / 2, 0);
    group.add(baseMesh);

    // Diş boğumları / süngü pimleri
    const pinPin = new THREE.Mesh(new THREE.CylinderGeometry(0.8, 0.8, baseRadius * 2 + 1.6, 12), brassMat);
    pinPin.rotation.z = Math.PI / 2;
    pinPin.position.set(0, baseH * 0.45, 0);
    group.add(pinPin);

    // Taban siyah seramik yalıtkan halkası ve lehim kontak noktası
    const insulatorMat = new THREE.MeshStandardMaterial({ color: 0x141414, roughness: 0.7 });
    const insMesh = new THREE.Mesh(new THREE.CylinderGeometry(baseRadius - 0.4, baseRadius - 0.4, 1.2, 20), insulatorMat);
    insMesh.position.set(0, 0.6, 0);
    group.add(insMesh);

    const contactMat = new THREE.MeshStandardMaterial({ color: 0xd8dde4, metalness: 0.9, roughness: 0.2 });
    const contactMesh = new THREE.Mesh(new THREE.SphereGeometry(1.6, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), contactMat);
    contactMesh.rotation.x = Math.PI;
    contactMesh.position.set(0, 0.1, 0);
    group.add(contactMesh);

    // 7.2 Şeffaf Cam Balon (Küre + Boyun)
    const bulbRadius = 8.0;
    const bulbY = baseH + bulbRadius - 1.5;

    const glassMat = new THREE.MeshPhysicalMaterial ? new THREE.MeshPhysicalMaterial({
      color: 0xffffff,
      roughness: 0.05,
      metalness: 0.05,
      transmission: 0.92,
      thickness: 1.2,
      transparent: true,
      opacity: 0.35,
      ior: 1.5
    }) : new THREE.MeshStandardMaterial({
      color: 0xeeeeee,
      roughness: 0.1,
      metalness: 0.1,
      transparent: true,
      opacity: 0.35
    });

    const glassSphere = new THREE.Mesh(new THREE.SphereGeometry(bulbRadius, 32, 24), glassMat);
    glassSphere.position.set(0, bulbY, 0);
    group.add(glassSphere);

    // Cam boğaz konisi
    const neckMesh = new THREE.Mesh(new THREE.CylinderGeometry(baseRadius - 0.2, bulbRadius * 0.85, 3.5, 24, 1, true), glassMat);
    neckMesh.position.set(0, baseH + 1.5, 0);
    group.add(neckMesh);

    // 7.3 İç Cam Direk (Stem) ve Destek Telleri
    const stemMat = new THREE.MeshStandardMaterial({ color: 0xddeeff, transparent: true, opacity: 0.6, roughness: 0.2 });
    const stemMesh = new THREE.Mesh(new THREE.CylinderGeometry(1.6, 2.2, 5.0, 12), stemMat);
    stemMesh.position.set(0, baseH + 2.5, 0);
    group.add(stemMesh);

    // İki Nikel Destek Teli
    const leadMat = new THREE.MeshStandardMaterial({ color: 0xb5bac4, metalness: 0.9, roughness: 0.3 });
    const leadL = createLeadWire(THREE, -1.8, 0, baseH + 4.5, baseH + 8.5, 0.22, false);
    const leadR = createLeadWire(THREE, 1.8, 0, baseH + 4.5, baseH + 8.5, 0.22, false);
    group.add(leadL);
    group.add(leadR);

    // 7.4 Helezonik Tungsten Flaman (Filament)
    // Ters V / W şeklinde zikzak flaman çizgisi
    const filamentCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-1.8, baseH + 8.5, 0),
      new THREE.Vector3(-0.9, baseH + 10.5, 0.6),
      new THREE.Vector3(0, baseH + 9.2, 0),
      new THREE.Vector3(0.9, baseH + 10.5, -0.6),
      new THREE.Vector3(1.8, baseH + 8.5, 0)
    ]);
    const filamentGeo = new THREE.TubeGeometry(filamentCurve, 20, 0.14, 8, false);
    const filamentMat = new THREE.MeshStandardMaterial({
      color: 0x333333,
      emissive: new THREE.Color(0x000000),
      emissiveIntensity: 0,
      roughness: 0.5
    });
    const filamentMesh = new THREE.Mesh(filamentGeo, filamentMat);
    group.add(filamentMesh);

    // 7.5 Sıcak Akkor Işık Kaynağı (PointLight)
    const bulbLight = new THREE.PointLight(0xffbe66, 0, 70, 1.8);
    bulbLight.position.set(0, bulbY + 1.0, 0);
    group.add(bulbLight);

    // 7.6 2 Alt Pin (Pin 0: Gövde/Yan Kontak, Pin 1: Dip Kontak)
    const pinL1 = createLeadWire(THREE, -3.0, 0, 0, -8.0, 0.3, false);
    const pinL2 = createLeadWire(THREE, 3.0, 0, 0, -8.0, 0.3, false);
    group.add(pinL1);
    group.add(pinL2);

    const pinPositions = [
      new THREE.Vector3(-3.0, -8.0, 0),
      new THREE.Vector3(3.0, -8.0, 0)
    ];

    group.getPinLocalPos = function (i) {
      return (pinPositions[i] || new THREE.Vector3(0, 0, 0)).clone();
    };
    group.userData.getPinLocalPos = group.getPinLocalPos;
    group.userData.pins = [pinL1, pinL2];
    group.userData.part = P;

    // 7.7 Dinamik Akkor Işıma (Kara Cisim Sıcaklık Eğrisi)
    group.update = function (part, T3, dt) {
      const pData = part || P;
      const st = pData.st || {};

      // Hasar / Flaman koptu
      if (st.dmg) {
        filamentMat.color.setHex(0x181818);
        filamentMat.emissive.setHex(0x000000);
        filamentMat.emissiveIntensity = 0;
        bulbLight.intensity = 0;
        glassMat.color.setHex(0x3a3a3a); // Kararmış cam
        return;
      }

      // Sıcaklık faktörü T (0 .. 1.2)
      let temp = st.T != null ? st.T : 0;
      if (temp <= 0 && pData._is) {
        const vDiff = Math.abs((st.v0 || 0) - (st.v1 || 0));
        temp = Math.min(1.2, vDiff / (pData.p && pData.p.V || 12));
      }

      if (temp > 0.05) {
        // Kara cisim renk geçişi: Kırmızı -> Turuncu -> Sarı -> Sıcak Beyaz
        let r = 1.0, g = 0.2, b = 0.02;
        if (temp > 0.3) { g = 0.2 + (temp - 0.3) * 0.8; }
        if (temp > 0.7) { b = 0.02 + (temp - 0.7) * 1.5; }

        const c = new THREE.Color(r, Math.min(1.0, g), Math.min(1.0, b));
        filamentMat.emissive.copy(c);
        filamentMat.emissiveIntensity = Math.min(4.0, Math.pow(temp, 1.8) * 3.5);

        bulbLight.color.copy(c);
        bulbLight.intensity = Math.min(3.5, temp * 2.8);
      } else {
        filamentMat.emissiveIntensity = 0;
        bulbLight.intensity = 0;
      }
    };
    group.userData.update = group.update;

    group.dispose = function () {
      disposeThreeObject(group);
    };
    group.userData.dispose = group.dispose;

    return group;
  });

  /* ======================================================================
     8. BUZZER-AKTIF (5V Aktif Piezo Buzzer)
     ====================================================================== */
  Devre3D.registerModel('buzzer-aktif', function (P, THREE) {
    THREE = THREE || window.THREE;
    const group = new THREE.Group();
    group.name = 'Buzzer_Aktif_' + (P.id || '');

    // Silindirik gövde: 12mm Çap × 9.5mm Yükseklik
    const radius = 6.0;
    const height = 9.5;

    // 8.1 Siyah Mat ABS/PBT Plastik Gövde
    const plasticMat = new THREE.MeshStandardMaterial({
      color: 0x18181a,
      roughness: 0.65,
      metalness: 0.08
    });
    const bodyMesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, height, 32), plasticMat);
    bodyMesh.position.set(0, height / 2, 0);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // Üst kenar pahı (chamfer)
    const bevelMesh = new THREE.Mesh(new THREE.TorusGeometry(radius - 0.4, 0.4, 8, 32), plasticMat);
    bevelMesh.rotation.x = Math.PI / 2;
    bevelMesh.position.set(0, height, 0);
    group.add(bevelMesh);

    // 8.2 Üst Merkezdeki Ses Deliği (Sound Aperture)
    const holeMat = new THREE.MeshStandardMaterial({ color: 0x050505, roughness: 0.9 });
    const holeMesh = new THREE.Mesh(new THREE.CylinderGeometry(1.3, 1.3, 0.5, 16), holeMat);
    holeMesh.position.set(0, height + 0.01, 0);
    group.add(holeMesh);

    // 8.3 Çıkarılabilir "REMOVE SEAL AFTER WASHING" Koruma Etiketi
    const stickerCanvas = safeCreateCanvas(128, 128);
    stickerCanvas.width = 128;
    stickerCanvas.height = 128;
    const sCtx = stickerCanvas.getContext('2d');
    sCtx.fillStyle = '#fffae0';
    sCtx.beginPath();
    sCtx.arc(64, 64, 58, 0, Math.PI * 2);
    sCtx.fill();
    sCtx.fillStyle = '#cc1111';
    sCtx.font = 'bold 10px sans-serif';
    sCtx.textAlign = 'center';
    sCtx.fillText('REMOVE SEAL', 64, 54);
    sCtx.fillText('AFTER WASHING', 64, 70);
    sCtx.strokeStyle = '#cc1111';
    sCtx.lineWidth = 3;
    sCtx.stroke();

    const stickerTex = new THREE.CanvasTexture(stickerCanvas);
    const stickerMat = new THREE.MeshBasicMaterial({ map: stickerTex, transparent: true });
    const stickerMesh = new THREE.Mesh(new THREE.PlaneGeometry(radius * 1.5, radius * 1.5), stickerMat);
    stickerMesh.rotation.x = -Math.PI / 2;
    stickerMesh.position.set(0, height + 0.03, 0);
    group.add(stickerMesh);

    // 8.4 Artı (+) Kutup İşareti
    const plusMat = new THREE.MeshStandardMaterial({ color: 0xeeeeee, roughness: 0.4 });
    const plusH = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.15, 0.5), plusMat);
    const plusV = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.15, 2.0), plusMat);
    plusH.position.set(-3.8, height + 0.05, 0);
    plusV.position.set(-3.8, height + 0.05, 0);
    group.add(plusH);
    group.add(plusV);

    // 8.5 İki Bacak: Pin 0: (+) Uzun (x = -3.81), Pin 1: (-) Kısa (x = +3.81)
    const pinPlus = createLeadWire(THREE, -3.81, 0, 0, -9.5, 0.3, false);
    const pinMinus = createLeadWire(THREE, 3.81, 0, 0, -7.5, 0.3, false);
    group.add(pinPlus);
    group.add(pinMinus);

    const pinPositions = [
      new THREE.Vector3(-3.81, -9.5, 0),
      new THREE.Vector3(3.81, -7.5, 0)
    ];

    // 8.6 Görsel Ses Dalgası Animasyonu (Akustik Halka Meshleri)
    const waveMat = new THREE.MeshBasicMaterial({
      color: 0x39d353,
      transparent: true,
      opacity: 0,
      side: THREE.DoubleSide
    });
    const waveRing1 = new THREE.Mesh(new THREE.RingGeometry(1.5, 2.4, 24), waveMat);
    const waveRing2 = new THREE.Mesh(new THREE.RingGeometry(2.6, 3.6, 24), waveMat.clone());
    waveRing1.rotation.x = -Math.PI / 2;
    waveRing2.rotation.x = -Math.PI / 2;
    waveRing1.position.set(0, height + 0.8, 0);
    waveRing2.position.set(0, height + 2.0, 0);
    group.add(waveRing1);
    group.add(waveRing2);

    group.getPinLocalPos = function (i) {
      return (pinPositions[i] || new THREE.Vector3(0, 0, 0)).clone();
    };
    group.userData.getPinLocalPos = group.getPinLocalPos;
    group.userData.pins = [pinPlus, pinMinus];
    group.userData.part = P;

    // 8.7 Dinamik Ses ve Titreşim Animasyonu
    let animT = 0;
    group.update = function (part, T3, dt) {
      const pData = part || P;
      const v0 = pData._is ? (pData.st && pData.st.v0 || 0) : 0;
      const v1 = pData._is ? (pData.st && pData.st.v1 || 0) : 0;
      const nomV = pData.p && pData.p.V || 5;

      const isSounding = (pData.st && pData.st.sound) ||
                         (pData.sound && pData.sound(pData, { vs: idx => idx === 0 ? nomV : 0 })) ||
                         (Math.abs(v0 - v1) > nomV * 0.45);

      if (isSounding) {
        animT += (dt || 0.02) * 12;
        // Mikro titreşim
        bodyMesh.position.y = (height / 2) + Math.sin(animT * 20) * 0.08;

        // Genişleyen ve sönen ses halkaları
        const pulse1 = (animT % 1.0);
        const pulse2 = ((animT + 0.5) % 1.0);

        waveRing1.scale.setScalar(1.0 + pulse1 * 1.6);
        waveRing1.material.opacity = (1.0 - pulse1) * 0.7;

        waveRing2.scale.setScalar(1.0 + pulse2 * 1.6);
        waveRing2.material.opacity = (1.0 - pulse2) * 0.7;
      } else {
        bodyMesh.position.y = height / 2;
        waveRing1.material.opacity = 0;
        waveRing2.material.opacity = 0;
      }
    };
    group.userData.update = group.update;

    group.dispose = function () {
      stickerTex.dispose();
      disposeThreeObject(group);
    };
    group.userData.dispose = group.dispose;

    return group;
  });

  /* ======================================================================
     9. BUZZER-PASIF (Pasif Manyetik Hoparlör / Transdüser)
     ====================================================================== */
  Devre3D.registerModel('buzzer-pasif', function (P, THREE) {
    THREE = THREE || window.THREE;
    const group = new THREE.Group();
    group.name = 'Buzzer_Pasif_' + (P.id || '');

    // Silindirik gövde: 12mm Çap × 8.5mm Yükseklik
    const radius = 6.0;
    const height = 8.5;

    // 9.1 Koyu Gri-Yeşil Plastik Gövde
    const bodyMat = new THREE.MeshStandardMaterial({
      color: 0x222a28,
      roughness: 0.55,
      metalness: 0.1
    });
    const bodyMesh = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, height, 32), bodyMat);
    bodyMesh.position.set(0, height / 2, 0);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // 9.2 Geniş Üst Akustik Izgara ve Titreşen Metal Diyafram
    const diaphragmMat = new THREE.MeshStandardMaterial({
      color: 0xd0d8e2,
      metalness: 0.95,
      roughness: 0.2
    });
    // Konsantrik kabartmalı metal disk
    const diaphragmMesh = new THREE.Mesh(new THREE.CylinderGeometry(radius - 1.2, radius - 1.2, 0.4, 24), diaphragmMat);
    diaphragmMesh.position.set(0, height - 0.2, 0);
    group.add(diaphragmMesh);

    // Merkezdeki mıknatıs kutup başı
    const poleMat = new THREE.MeshStandardMaterial({ color: 0x444444, metalness: 0.8, roughness: 0.4 });
    const poleMesh = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.2, 0.6, 16), poleMat);
    poleMesh.position.set(0, height - 0.1, 0);
    group.add(poleMesh);

    // 9.3 İki Bacak (+ ve -)
    const pin1 = createLeadWire(THREE, -3.81, 0, 0, -8.0, 0.3, false);
    const pin2 = createLeadWire(THREE, 3.81, 0, 0, -8.0, 0.3, false);
    group.add(pin1);
    group.add(pin2);

    const pinPositions = [
      new THREE.Vector3(-3.81, -8.0, 0),
      new THREE.Vector3(3.81, -8.0, 0)
    ];

    // 9.4 Akustik Dalga Halkası
    const waveMat = new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0,
      side: THREE.DoubleSide
    });
    const waveRing = new THREE.Mesh(new THREE.RingGeometry(2.0, 3.8, 24), waveMat);
    waveRing.rotation.x = -Math.PI / 2;
    waveRing.position.set(0, height + 1.0, 0);
    group.add(waveRing);

    group.getPinLocalPos = function (i) {
      return (pinPositions[i] || new THREE.Vector3(0, 0, 0)).clone();
    };
    group.userData.getPinLocalPos = group.getPinLocalPos;
    group.userData.pins = [pin1, pin2];
    group.userData.part = P;

    // 9.5 Dinamik Diyafram Titreşimi ve Frekans Göstergesi
    let animPhase = 0;
    group.update = function (part, T3, dt) {
      const pData = part || P;
      const freq = (pData.st && pData.st.f) || 0;
      const isSounding = freq > 20;

      if (isSounding) {
        animPhase += (dt || 0.02) * Math.min(60, freq * 0.1);
        // Metal diyaframın yüksek hızda eksenel titreşimi
        diaphragmMesh.position.y = (height - 0.2) + Math.sin(animPhase * 30) * 0.15;

        // Akustik dalga titreşimi
        const pulse = (animPhase % 1.0);
        waveRing.scale.setScalar(1.0 + pulse * 1.8);
        waveRing.material.opacity = (1.0 - pulse) * 0.65;
      } else {
        diaphragmMesh.position.y = height - 0.2;
        waveRing.material.opacity = 0;
      }
    };
    group.userData.update = group.update;

    group.dispose = function () {
      disposeThreeObject(group);
    };
    group.userData.dispose = group.dispose;

    return group;
  });

})();
