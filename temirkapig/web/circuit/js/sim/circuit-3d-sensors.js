/* Devre 3D Simülatörü · Sensörler, Yük Hücreleri ve Ölçü Aletleri 3D Modelleri
 * yigitozsoy.net için Three.js tabanlı yüksek detaylı 3D devre elemanları.
 *
 * Kapsanan elemanlar:
 * 1. Mesafe, Hareket ve Çevre Sensörleri:
 *    - hcsr04, pir, mq2, dht11, dht22, ds18b20, bme280, bmp280-33, mpu6050,
 *      ldr, ldr-modul, alev, ses-modul, ir-engel, hall, ttp223, joystick,
 *      adxl335, toprak-nem, su-seviye, gerilim-sensor, lm35, tmp36, ntc,
 *      max6675, bh1750, yagmur
 * 2. Kuvvet, Akım ve Amplifikatörler:
 *    - yuk-hucresi, strain-gauge, hx711, ina219, acs712-5, acs712-20, acs712-30,
 *      ads1115, ad620, max9814, lm358, tl072, mcp6002, lm741, lm393
 * 3. Test ve Ölçü Aletleri:
 *    - voltmetre, ampermetre, osiloskop
 */

(function () {
  'use strict';

  window.Devre3D = window.Devre3D || {};
  window.Devre3D.models = window.Devre3D.models || {};

  if (!window.Devre3D.registerModel) {
    window.Devre3D.registerModel = function (type, builderFn) {
      window.Devre3D.models[type] = builderFn;
    };
  }

  /* =========================================================================
   * YARDIMCI GÜVENLİK VE ÇİZİM FONKSİYONLARI
   * ========================================================================= */

  function makeCanvas(w, h) {
    if (typeof document !== 'undefined' && document.createElement) {
      var c = document.createElement('canvas');
      c.width = w;
      c.height = h;
      return c;
    }
    return {
      width: w,
      height: h,
      getContext: function () {
        return {
          fillRect: function () {},
          strokeRect: function () {},
          clearRect: function () {},
          beginPath: function () {},
          moveTo: function () {},
          lineTo: function () {},
          stroke: function () {},
          fill: function () {},
          arc: function () {},
          fillText: function () {},
          measureText: function () { return { width: 10 }; },
          drawImage: function () {}
        };
      }
    };
  }

  // Varsayılan malzeme oluşturucu
  function getMats(T) {
    return {
      pcbBlue: new T.MeshStandardMaterial({ color: 0x0f4c81, roughness: 0.35, metalness: 0.1 }),
      pcbGreen: new T.MeshStandardMaterial({ color: 0x145a32, roughness: 0.38, metalness: 0.1 }),
      pcbRed: new T.MeshStandardMaterial({ color: 0x922b21, roughness: 0.35, metalness: 0.1 }),
      pcbPurple: new T.MeshStandardMaterial({ color: 0x4a235a, roughness: 0.35, metalness: 0.1 }),
      pcbBlack: new T.MeshStandardMaterial({ color: 0x1c1d1f, roughness: 0.6, metalness: 0.15 }),
      pcbWhite: new T.MeshStandardMaterial({ color: 0xe5e7eb, roughness: 0.4, metalness: 0.05 }),
      goldPad: new T.MeshStandardMaterial({ color: 0xf59e0b, roughness: 0.25, metalness: 0.85 }),
      tinPad: new T.MeshStandardMaterial({ color: 0xcfd8dc, roughness: 0.3, metalness: 0.9 }),
      silverMetal: new T.MeshStandardMaterial({ color: 0xdde2e5, roughness: 0.2, metalness: 0.95 }),
      chromeMetal: new T.MeshStandardMaterial({ color: 0xf1f5f9, roughness: 0.1, metalness: 0.98 }),
      brassMetal: new T.MeshStandardMaterial({ color: 0xd4af37, roughness: 0.3, metalness: 0.85 }),
      icBlack: new T.MeshStandardMaterial({ color: 0x1a1a1a, roughness: 0.7, metalness: 0.05 }),
      pinHeaderBlack: new T.MeshStandardMaterial({ color: 0x212121, roughness: 0.8, metalness: 0.1 }),
      termBlue: new T.MeshStandardMaterial({ color: 0x1e40af, roughness: 0.4, metalness: 0.1 }),
      termGreen: new T.MeshStandardMaterial({ color: 0x166534, roughness: 0.4, metalness: 0.1 }),
      trimmerBlue: new T.MeshStandardMaterial({ color: 0x2563eb, roughness: 0.4, metalness: 0.1 }),
      trimmerYellow: new T.MeshStandardMaterial({ color: 0xca8a04, roughness: 0.4, metalness: 0.1 }),
      trimmerOrange: new T.MeshStandardMaterial({ color: 0xe65100, roughness: 0.45, metalness: 0.1 }),
      cdsPattern: new T.MeshStandardMaterial({ color: 0xd9480f, roughness: 0.4, metalness: 0.15 }),
      steatiteCeramic: new T.MeshStandardMaterial({ color: 0xf5f3ee, roughness: 0.3, metalness: 0.05 }),
      clearEpoxyGlaze: new T.MeshStandardMaterial({ color: 0xffffff, roughness: 0.08, metalness: 0.1, transparent: true, opacity: 0.72 }),
      bakeliteDark: new T.MeshStandardMaterial({ color: 0x1c140d, roughness: 0.65, metalness: 0.1 }),
      to92Body: new T.MeshStandardMaterial({ color: 0x141416, roughness: 0.55, metalness: 0.15 }),
      quartzMetal: new T.MeshStandardMaterial({ color: 0xccd1d9, roughness: 0.25, metalness: 0.92 }),
      aluminumAlloy: new T.MeshStandardMaterial({ color: 0xcccccc, roughness: 0.35, metalness: 0.8 }),
      darkRubber: new T.MeshStandardMaterial({ color: 0x18181b, roughness: 0.9, metalness: 0.02 }),
      whitePlastic: new T.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.3, metalness: 0.05 }),
      dhtBluePlastic: new T.MeshStandardMaterial({ color: 0x38bdf8, roughness: 0.4, metalness: 0.05 }),
      siliconeWhite: new T.MeshStandardMaterial({ color: 0xf1f5f9, roughness: 0.85, metalness: 0.02 }),
      kaptonAmber: new T.MeshStandardMaterial({ color: 0xd97706, roughness: 0.2, metalness: 0.3, transparent: true, opacity: 0.88 }),
      lensFresnel: new T.MeshStandardMaterial({ color: 0xffffff, roughness: 0.45, metalness: 0.05, transparent: true, opacity: 0.82, side: T.DoubleSide }),
      domeDiffuser: new T.MeshStandardMaterial({ color: 0xf8fafc, roughness: 0.6, metalness: 0.02, transparent: true, opacity: 0.9 }),
      meshScreen: new T.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.5, metalness: 0.8, wireframe: true }),
      meterYellow: new T.MeshStandardMaterial({ color: 0xf59e0b, roughness: 0.5, metalness: 0.05 }),
      meterOrange: new T.MeshStandardMaterial({ color: 0xea580c, roughness: 0.5, metalness: 0.05 }),
      scopeGrey: new T.MeshStandardMaterial({ color: 0x334155, roughness: 0.45, metalness: 0.2 }),
      scopeBezel: new T.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.6, metalness: 0.1 }),
      ledOff: new T.MeshStandardMaterial({ color: 0x3f3f46, roughness: 0.3, metalness: 0.2 }),
      wireRed: new T.MeshStandardMaterial({ color: 0xdc2626, roughness: 0.5, metalness: 0.1 }),
      wireBlack: new T.MeshStandardMaterial({ color: 0x111827, roughness: 0.5, metalness: 0.1 }),
      wireGreen: new T.MeshStandardMaterial({ color: 0x16a34a, roughness: 0.5, metalness: 0.1 }),
      wireWhite: new T.MeshStandardMaterial({ color: 0xf3f4f6, roughness: 0.5, metalness: 0.1 })
    };
  }

  // PCB Kart tabanı oluşturucu
  function createPCB(T, w, h, thickness, mat) {
    var geom = new T.BoxGeometry(w, thickness || 1.6, h);
    var mesh = new T.Mesh(geom, mat);
    mesh.position.y = (thickness || 1.6) / 2;
    return mesh;
  }

  // Köşe montaj delikleri
  function addMountingHoles(T, group, w, h, inset, radius, padMat) {
    var ringGeom = new T.CylinderGeometry(radius * 1.8, radius * 1.8, 1.65, 16);
    var holeGeom = new T.CylinderGeometry(radius, radius, 1.7, 16);
    var holeMat = new T.MeshBasicMaterial({ color: 0x050505 });
    var pos = [
      [-w / 2 + inset, -h / 2 + inset],
      [w / 2 - inset, -h / 2 + inset],
      [-w / 2 + inset, h / 2 - inset],
      [w / 2 - inset, h / 2 - inset]
    ];
    pos.forEach(function (p) {
      var pad = new T.Mesh(ringGeom, padMat);
      pad.position.set(p[0], 0.8, p[1]);
      var hole = new T.Mesh(holeGeom, holeMat);
      hole.position.set(p[0], 0.81, p[1]);
      group.add(pad);
      group.add(hole);
    });
  }

  // Pin başlığı (Header Pins)
  function createPinHeader(T, count, pitch, mats, isAngled, pinLen) {
    var g = new T.Group();
    var bodyW = count * pitch;
    var plasticGeom = new T.BoxGeometry(bodyW, 2.5, 2.5);
    var plastic = new T.Mesh(plasticGeom, mats.pinHeaderBlack);
    plastic.position.y = 1.25;
    g.add(plastic);

    var pinGeom = new T.BoxGeometry(0.64, pinLen || 6, 0.64);
    for (var i = 0; i < count; i++) {
      var px = -bodyW / 2 + pitch / 2 + i * pitch;
      if (isAngled) {
        var pVertical = new T.Mesh(new T.BoxGeometry(0.64, 3, 0.64), mats.goldPad);
        pVertical.position.set(px, 1.5, 0);
        var pHoriz = new T.Mesh(new T.BoxGeometry(0.64, 0.64, pinLen || 6), mats.goldPad);
        pHoriz.position.set(px, 2.5, (pinLen || 6) / 2);
        g.add(pVertical);
        g.add(pHoriz);
      } else {
        var pin = new T.Mesh(pinGeom, mats.goldPad);
        pin.position.set(px, (pinLen || 6) / 2 - 2, 0);
        g.add(pin);
      }
    }
    return g;
  }

  // Vidalı Terminal Bloğu
  function createScrewTerminal(T, poles, mats, colorMat) {
    var g = new T.Group();
    var w = poles * 5.08 + 2;
    var h = 10;
    var d = 8;
    var body = new T.Mesh(new T.BoxGeometry(w, h, d), colorMat || mats.termBlue);
    body.position.set(0, h / 2, 0);
    g.add(body);

    var screwGeom = new T.CylinderGeometry(1.6, 1.6, 0.6, 16);
    var slotGeom = new T.BoxGeometry(2.4, 0.7, 0.4);
    for (var i = 0; i < poles; i++) {
      var px = -w / 2 + 3.5 + i * 5.08;
      var screw = new T.Mesh(screwGeom, mats.silverMetal);
      screw.position.set(px, h + 0.1, -0.5);
      var slot = new T.Mesh(slotGeom, mats.darkRubber);
      slot.position.set(px, h + 0.2, -0.5);
      g.add(screw);
      g.add(slot);

      // Tel giriş delikleri ön yüzde
      var wireHole = new T.Mesh(new T.BoxGeometry(3, 3, 1), mats.darkRubber);
      wireHole.position.set(px, h / 2 - 1, d / 2 + 0.1);
      g.add(wireHole);
    }
    return g;
  }

  // SOIC / DIP Entegre Devre Gövdesi
  function createIC(T, w, d, h, pinCount, label, mats, isDIP) {
    var g = new T.Group();
    var bodyGeom = new T.BoxGeometry(w, h, d);
    var body = new T.Mesh(bodyGeom, mats.icBlack);
    body.position.y = isDIP ? h / 2 + 1.5 : h / 2;
    g.add(body);

    // Pin 1 indeksi / çentiği
    var dot = new T.Mesh(new T.CylinderGeometry(0.5, 0.5, 0.2, 12), mats.silverMetal);
    dot.position.set(-w / 2 + 1.2, (isDIP ? h + 1.5 : h) + 0.05, -d / 2 + 1.2);
    g.add(dot);

    // Bacaklar
    var perSide = Math.floor(pinCount / 2);
    var pitch = (w - 2) / Math.max(1, perSide - 1);
    for (var i = 0; i < perSide; i++) {
      var px = -w / 2 + 1 + i * pitch;
      // Yan 1 (üst / sol)
      var leg1 = new T.Mesh(new T.BoxGeometry(0.5, isDIP ? 2.5 : 0.3, isDIP ? 1.5 : 1.2), mats.silverMetal);
      leg1.position.set(px, isDIP ? 1 : 0.15, -d / 2 - 0.5);
      g.add(leg1);
      // Yan 2 (alt / sağ)
      var leg2 = new T.Mesh(new T.BoxGeometry(0.5, isDIP ? 2.5 : 0.3, isDIP ? 1.5 : 1.2), mats.silverMetal);
      leg2.position.set(px, isDIP ? 1 : 0.15, d / 2 + 0.5);
      g.add(leg2);
    }
    return g;
  }

  // 3296 Çok turlu trimpot
  function createTrimmerPot(T, mats, isYellow) {
    var g = new T.Group();
    var body = new T.Mesh(new T.BoxGeometry(9.5, 9.5, 4.8), isYellow ? mats.trimmerYellow : mats.trimmerBlue);
    body.position.y = 4.75;
    g.add(body);

    var screw = new T.Mesh(new T.CylinderGeometry(1.2, 1.2, 0.8, 12), mats.brassMetal);
    screw.position.set(2.5, 9.6, 0);
    g.add(screw);

    var slot = new T.Mesh(new T.BoxGeometry(1.8, 0.9, 0.3), mats.darkRubber);
    slot.position.set(2.5, 9.7, 0);
    g.add(slot);
    return g;
  }

  // Turuncu ayar vidalı trimpot (HC-SR501 PIR için)
  function createOrangeTrimmer(T, mats) {
    var g = new T.Group();
    var body = new T.Mesh(new T.BoxGeometry(7.0, 4.2, 7.0), mats.trimmerOrange || mats.trimmerYellow);
    body.position.y = 2.1;
    g.add(body);

    var rotor = new T.Mesh(new T.CylinderGeometry(2.5, 2.5, 1.2, 16), mats.whitePlastic);
    rotor.position.y = 4.3;
    g.add(rotor);

    var screw = new T.Mesh(new T.CylinderGeometry(1.6, 1.6, 1.3, 12), mats.brassMetal);
    screw.position.y = 4.4;
    g.add(screw);

    var slotX = new T.Mesh(new T.BoxGeometry(2.5, 0.4, 0.5), mats.darkRubber);
    slotX.position.y = 5.0;
    var slotY = new T.Mesh(new T.BoxGeometry(0.5, 0.4, 2.5), mats.darkRubber);
    slotY.position.y = 5.0;
    g.add(slotX);
    g.add(slotY);
    return g;
  }

  // Ultra-Gerçekçi TO-92 Gövde (LM35 / DS18B20 için)
  function createTO92Package(T, codeText, mats) {
    var g = new T.Group();
    var r = 2.4;
    var h = 5.0;
    var bodyMat = mats.to92Body || mats.icBlack;

    // Arka yarım silindir
    var backGeo = new T.CylinderGeometry(r, r, h, 16, 1, false, Math.PI / 2, Math.PI);
    var backMesh = new T.Mesh(backGeo, bodyMat);
    backMesh.position.set(0, h / 2, 0);
    g.add(backMesh);

    // Ön düz yüzey + pah
    var frontGeo = new T.BoxGeometry(r * 2, h, 1.2);
    frontGeo.translate(0, h / 2, 0.6);
    var frontMesh = new T.Mesh(frontGeo, bodyMat);
    g.add(frontMesh);

    // Üst kubbe pahı (beveled dome)
    var capGeo = new T.SphereGeometry(r, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2);
    capGeo.scale(1, 0.4, 0.8);
    var capMesh = new T.Mesh(capGeo, bodyMat);
    capMesh.position.set(0, h, 0);
    g.add(capMesh);

    // Ön lazer parça kodu etiketi
    var c = makeCanvas(128, 64);
    var ctx = c.getContext('2d');
    ctx.fillStyle = '#141416';
    ctx.fillRect(0, 0, 128, 64);
    ctx.fillStyle = '#cbd5e1';
    ctx.font = 'bold 22px monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(codeText || 'TO-92', 64, 32);
    var tex = new T.CanvasTexture(c);
    var labelMat = new T.MeshBasicMaterial({ map: tex });
    var labelPlane = new T.Mesh(new T.PlaneGeometry(r * 1.8, h * 0.7), labelMat);
    labelPlane.position.set(0, h * 0.5, 1.22);
    g.add(labelPlane);

    // 3 kademeli bacak (staggered standoff crimp leads)
    var leadXs = [-1.27, 0, 1.27];
    var leadMeshes = [];
    var pinPositions = [];
    leadXs.forEach(function (lx, idx) {
      var leadGeo = new T.CylinderGeometry(0.22, 0.22, 12, 8);
      var lead = new T.Mesh(leadGeo, mats.tinPad || mats.silverMetal);
      var zOff = (idx === 1) ? 0.8 : 0;
      lead.position.set(lx, -6.0, zOff);
      g.add(lead);
      leadMeshes.push(lead);
      pinPositions.push(new T.Vector3(lx, -12.0, zOff));
    });

    g.getPinLocalPos = function (i) {
      return (pinPositions[i] || new T.Vector3(0, 0, 0)).clone();
    };
    g.userData.pins = leadMeshes;
    return g;
  }

  // Gösterge LED'i (SMD veya Mantar LED - Canlı Işık ve PointLight)
  function createIndicatorLED(T, colorHex, isThroughHole, mats) {
    var ledMat = new T.MeshStandardMaterial({
      color: colorHex,
      roughness: 0.2,
      metalness: 0.1,
      emissive: colorHex,
      emissiveIntensity: 0.1
    });
    var mesh;
    var pointLight = new T.PointLight(colorHex, 0, 25, 2.0);
    if (isThroughHole) {
      mesh = new T.Group();
      var dome = new T.Mesh(new T.SphereGeometry(2.5, 16, 16, 0, Math.PI * 2, 0, Math.PI / 2), ledMat);
      dome.position.y = 6;
      var cyl = new T.Mesh(new T.CylinderGeometry(2.5, 2.5, 4, 16), ledMat);
      cyl.position.y = 4;
      var rim = new T.Mesh(new T.CylinderGeometry(2.8, 2.8, 0.8, 16), ledMat);
      rim.position.y = 2;
      mesh.add(dome);
      mesh.add(cyl);
      mesh.add(rim);
      pointLight.position.set(0, 6.5, 0);
    } else {
      mesh = new T.Group();
      var smdBody = new T.Mesh(new T.BoxGeometry(2.0, 0.6, 1.25), mats.whitePlastic || mats.pcbWhite);
      smdBody.position.y = 0.3;
      var capL = new T.Mesh(new T.BoxGeometry(0.35, 0.62, 1.27), mats.tinPad || mats.silverMetal);
      capL.position.set(-0.85, 0.3, 0);
      var capR = new T.Mesh(new T.BoxGeometry(0.35, 0.62, 1.27), mats.tinPad || mats.silverMetal);
      capR.position.set(0.85, 0.3, 0);
      var lens = new T.Mesh(new T.BoxGeometry(1.2, 0.4, 0.9), ledMat);
      lens.position.set(0, 0.6, 0);
      mesh.add(smdBody);
      mesh.add(capL);
      mesh.add(capR);
      mesh.add(lens);
      pointLight.position.set(0, 1.0, 0);
    }
    mesh.add(pointLight);
    mesh.userData = {
      ledMat: ledMat,
      pointLight: pointLight,
      baseColor: colorHex,
      setLit: function (lit, glowMult) {
        var intensity = lit ? (glowMult || 3.5) : 0.05;
        ledMat.emissiveIntensity = intensity;
        pointLight.intensity = lit ? (glowMult || 2.5) : 0;
        pointLight.visible = !!lit;
      }
    };
    return mesh;
  }

  // Varsayılan getPinLocalPos hesaplayıcı
  function bindPinHelper(group, P, W, H, yElevation) {
    var def = (window.Devre && window.Devre.LIB && window.Devre.LIB[P.type]) || {};
    var w = def.w || P.w || W;
    var h = def.h || P.h || H;
    group.getPinLocalPos = function (i) {
      if (def.pins && def.pins[i]) {
        var pin = def.pins[i];
        return new (window.THREE || Object).Vector3(
          pin.x - w / 2,
          yElevation != null ? yElevation : 0,
          pin.y - h / 2
        );
      }
      return new (window.THREE || Object).Vector3(0, 0, 0);
    };
  }

  /* =========================================================================
   * 1. MESAFE, HAREKET VE ÇEVRE SENSÖRLERİ
   * ========================================================================= */

  // --- HC-SR04 Ultrasonik Mesafe Sensörü ---
  function buildHCSR04(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 120, H = 70;

    // Mat Mavi PCB (110mm x 45mm x 1.6mm)
    var pcb = createPCB(T, 110, 45, 1.6, mats.pcbBlue);
    g.add(pcb);
    addMountingHoles(T, g, 110, 45, 4, 1.2, mats.tinPad);

    // Beyaz serigrafi sınır ve yazı çizgileri
    var silkscreenMat = new T.MeshBasicMaterial({ color: 0xffffff });
    var titleMesh = new T.Mesh(new T.PlaneGeometry(28, 4), silkscreenMat);
    titleMesh.rotation.x = -Math.PI / 2;
    titleMesh.position.set(0, 1.61, -16);
    g.add(titleMesh);

    // Çift Silindirik Alüminyum Transdüser Kovanı (T = Transmitter, R = Receiver)
    function createTransducer(label) {
      var tg = new T.Group();

      // Dış alüminyum silindirik kovan
      var can = new T.Mesh(new T.CylinderGeometry(16, 16, 12, 32), mats.aluminumAlloy);
      can.rotation.x = Math.PI / 2;
      tg.add(can);

      // Pahlı dış metal bilezik (chamfered bevel rim)
      var rim = new T.Mesh(new T.TorusGeometry(15.6, 0.7, 8, 32), mats.chromeMetal);
      rim.position.z = 6.0;
      tg.add(rim);

      // İnce delikli kafes tel örgü (mesh screen)
      var screen = new T.Mesh(new T.CircleGeometry(14.8, 32), mats.meshScreen);
      screen.position.z = 6.05;
      tg.add(screen);

      // İç piezo kristal diski ve 'T' / 'R' akustik damgası
      var tc = makeCanvas(128, 128);
      var tctx = tc.getContext('2d');
      tctx.fillStyle = '#b8c0c8';
      tctx.fillRect(0, 0, 128, 128);
      // Dairesel akustik konsantrik halkalar
      tctx.strokeStyle = '#64748b';
      tctx.lineWidth = 3;
      tctx.beginPath();
      tctx.arc(64, 64, 52, 0, Math.PI * 2);
      tctx.stroke();
      tctx.beginPath();
      tctx.arc(64, 64, 38, 0, Math.PI * 2);
      tctx.stroke();
      // 'T' veya 'R' kabartma damga
      tctx.fillStyle = '#0f172a';
      tctx.font = 'bold 56px sans-serif';
      tctx.textAlign = 'center';
      tctx.textBaseline = 'middle';
      tctx.fillText(label, 64, 64);

      var ttex = new T.CanvasTexture(tc);
      var stampMesh = new T.Mesh(new T.CircleGeometry(5.0, 24), new T.MeshBasicMaterial({ map: ttex }));
      stampMesh.position.z = 6.15;
      tg.add(stampMesh);

      return tg;
    }

    var tx = createTransducer('T');
    tx.position.set(-26, 17, -2);
    g.add(tx);

    var rx = createTransducer('R');
    rx.position.set(26, 17, -2);
    g.add(rx);

    // 4.0 MHz Metalik Kuvars Kristal Osilatör (HC-49S metal kutu)
    var qGroup = new T.Group();
    var qBody = new T.Mesh(new T.BoxGeometry(10.5, 3.8, 3.2), mats.quartzMetal || mats.silverMetal);
    var qCapL = new T.Mesh(new T.CylinderGeometry(1.6, 1.6, 3.8, 16), mats.quartzMetal || mats.silverMetal);
    qCapL.position.x = -5.25;
    var qCapR = new T.Mesh(new T.CylinderGeometry(1.6, 1.6, 3.8, 16), mats.quartzMetal || mats.silverMetal);
    qCapR.position.x = 5.25;
    qGroup.add(qBody);
    qGroup.add(qCapL);
    qGroup.add(qCapR);

    var qc = makeCanvas(128, 64);
    var qctx = qc.getContext('2d');
    qctx.fillStyle = '#ccd1d9';
    qctx.fillRect(0, 0, 128, 64);
    qctx.fillStyle = '#1e293b';
    qctx.font = 'bold 26px monospace';
    qctx.textAlign = 'center';
    qctx.textBaseline = 'middle';
    qctx.fillText('4.000', 64, 32);
    var qLabel = new T.Mesh(new T.PlaneGeometry(8.5, 2.8), new T.MeshBasicMaterial({ map: new T.CanvasTexture(qc) }));
    qLabel.rotation.x = -Math.PI / 2;
    qLabel.position.y = 1.95;
    qGroup.add(qLabel);
    qGroup.position.set(0, 3.2, -6);
    g.add(qGroup);

    // LM324 (Quad Op-Amp) ve MAX232 Entegreleri
    var icLM324 = createIC(T, 11, 6, 1.8, 14, 'LM324', mats, false);
    icLM324.position.set(0, 1.6, 8);
    g.add(icLM324);

    var icMAX = createIC(T, 12, 6, 1.8, 16, 'MAX232', mats, false);
    icMAX.position.set(0, 1.6, -14);
    g.add(icMAX);

    // SMD 0805 Pasif Elemanlar
    [-18, 18].forEach(function (x) {
      var rMesh = new T.Mesh(new T.BoxGeometry(2.0, 0.6, 1.25), mats.icBlack);
      rMesh.position.set(x, 1.9, 8);
      g.add(rMesh);
    });

    // 4 Altın Bacak (VCC, TRIG, ECHO, GND)
    var header = createPinHeader(T, 4, 20, mats, true, 8);
    header.position.set(0, 1.6, 21);
    g.add(header);

    // Canlı Simülasyon: Ultrasonik Ses Dalgaları (Sonic Pulse Waves)
    var waveGroup = new T.Group();
    var waveRings = [];
    var waveMat = new T.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0, side: T.DoubleSide });
    for (var wIdx = 0; wIdx < 3; wIdx++) {
      var wMesh = new T.Mesh(new T.RingGeometry(1.5, 3.2, 32), waveMat.clone());
      wMesh.rotation.x = Math.PI / 2;
      wMesh.position.set(-26, 17, 10);
      waveGroup.add(wMesh);
      waveRings.push(wMesh);
    }
    // Hedef Yansıma Diski (Distance Marker)
    var targetMat = new T.MeshBasicMaterial({ color: 0x0ea5e9, transparent: true, opacity: 0.6, side: T.DoubleSide });
    var targetDisk = new T.Mesh(new T.CircleGeometry(12, 24), targetMat);
    targetDisk.rotation.x = Math.PI;
    targetDisk.position.set(-26, 17, 60);
    waveGroup.add(targetDisk);
    g.add(waveGroup);

    bindPinHelper(g, P, W, H, 0);

    var pulsePhase = 0;
    g.update = function (part, T_inst, dt) {
      var pData = part || P;
      var params = pData.p || {};
      var st = pData.st || {};
      pulsePhase += (dt || 0.016) * 3.5;

      // Mesafe parametresi (P.p.dist veya P.p.d veya P.st.dist)
      var dist = params.dist != null ? params.dist : (params.d != null ? params.d : (st.dist != null ? st.dist : 50));
      dist = Math.max(2, Math.min(400, dist));

      // Hedef yansıma düzlemi konumu
      var targetZ = 12 + Math.min(180, dist * 0.8);
      targetDisk.position.z = targetZ;

      // Dalga yayılma animasyonu
      for (var k = 0; k < waveRings.length; k++) {
        var ring = waveRings[k];
        var cycle = (pulsePhase + k * 0.33) % 1.0;
        ring.position.z = 10 + cycle * (targetZ - 10);
        var scale = 1.0 + cycle * 4.5;
        ring.scale.set(scale, scale, 1);
        ring.material.opacity = Math.max(0, (1.0 - cycle) * 0.75);
      }
    };

    g.group = g;
    return g;
  }

  // --- HC-SR501 PIR Hareket Sensörü ---
  function buildPIR(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 90, H = 80;

    // Mat Yeşil PCB (80mm x 50mm x 1.6mm)
    var pcb = createPCB(T, 80, 50, 1.6, mats.pcbGreen);
    g.add(pcb);
    addMountingHoles(T, g, 80, 50, 4, 1.2, mats.goldPad);

    // Beyaz Çok Yüzlü Yarım Küre Fresnel Mercek Kubbesi
    var domeGeom = new T.SphereGeometry(18, 16, 10, 0, Math.PI * 2, 0, Math.PI / 2);
    var fresnelMat = new T.MeshStandardMaterial({
      color: 0xffffff,
      roughness: 0.35,
      metalness: 0.05,
      transparent: true,
      opacity: 0.85,
      flatShading: true
    });
    var dome = new T.Mesh(domeGeom, fresnelMat);
    dome.position.set(0, 1.6, -4);
    g.add(dome);

    // Fresnel konsantrik kademe halkaları (Fresnel stepped rings)
    [10, 14, 17.5].forEach(function (rStep, idx) {
      var fRing = new T.Mesh(new T.TorusGeometry(rStep, 0.45, 6, 24), mats.whitePlastic);
      fRing.rotation.x = Math.PI / 2;
      fRing.position.set(0, 2.5 + (2 - idx) * 4.5, -4);
      g.add(fRing);
    });

    // Kubbe montaj halkası / flanşı (snap collar)
    var ring = new T.Mesh(new T.CylinderGeometry(19, 19, 2.2, 32), mats.whitePlastic);
    ring.position.set(0, 2.2, -4);
    g.add(ring);

    // Kubbe içi D203S Pyroelektrik Sensör TO-5 Metal Kutusu
    var pyroCan = new T.Mesh(new T.CylinderGeometry(4.6, 4.6, 4.0, 16), mats.silverMetal);
    pyroCan.position.set(0, 3.6, -4);
    var pyroWindow = new T.Mesh(new T.BoxGeometry(4.0, 0.3, 3.0), mats.darkRubber);
    pyroWindow.position.set(0, 5.7, -4);
    g.add(pyroCan);
    g.add(pyroWindow);

    // Çift Hassasiyet ve Zaman Trimpotu (Turuncu ayar vidaları)
    var potSens = createOrangeTrimmer(T, mats);
    potSens.position.set(-25, 1.6, 14);
    potSens.scale.set(0.85, 0.85, 0.85);
    g.add(potSens);

    var potTime = createOrangeTrimmer(T, mats);
    potTime.position.set(25, 1.6, 14);
    potTime.scale.set(0.85, 0.85, 0.85);
    g.add(potTime);

    // 3 Pinli Tetikleyici Jumper Seçici (Trigger Jumper Selector: L / H)
    var jGroup = new T.Group();
    for (var j = 0; j < 3; j++) {
      var jPin = new T.Mesh(new T.BoxGeometry(0.64, 4.5, 0.64), mats.goldPad);
      jPin.position.set(-2.54 + j * 2.54, 2.25, 0);
      jGroup.add(jPin);
    }
    // Sarı mini jumper bloğu (H konumunda takılı)
    var jCap = new T.Mesh(new T.BoxGeometry(4.8, 4.2, 2.8), mats.trimmerYellow);
    jCap.position.set(1.27, 2.5, 0);
    jGroup.add(jCap);
    jGroup.position.set(-28, 1.6, -12);
    g.add(jGroup);

    // CDS Fotosel Yuvası (Köşede minik LDR fotosel)
    var cdsDisc = new T.Mesh(new T.CylinderGeometry(2.5, 2.5, 1.0, 16), mats.steatiteCeramic || mats.whitePlastic);
    cdsDisc.position.set(28, 2.0, -12);
    var cdsTrack = new T.Mesh(new T.BoxGeometry(3.2, 0.2, 3.2), mats.cdsPattern || mats.meterOrange);
    cdsTrack.position.set(28, 2.6, -12);
    g.add(cdsDisc);
    g.add(cdsTrack);

    // BISS0001 PIR Entegresi ve 7133 Regülatör
    var icBISS = createIC(T, 11, 5.5, 1.6, 16, 'BISS0001', mats, false);
    icBISS.position.set(0, 1.6, 14);
    g.add(icBISS);

    // 3 Pinli Başlık (VCC, OUT, GND) alt kenarda
    var header = createPinHeader(T, 3, 20, mats, false, 7);
    header.position.set(0, 1.6, 22);
    g.add(header);

    // Hareket Algılama Mini SMD Gösterge LED'i (Canlı PointLight'lı)
    var motionLED = createIndicatorLED(T, 0xef4444, false, mats);
    motionLED.position.set(-14, 1.8, 18);
    g.add(motionLED);

    bindPinHelper(g, P, W, H, 0);

    g.update = function (part, T_inst, dt) {
      var pData = part || P;
      var params = pData.p || {};
      var st = pData.st || {};
      var motion = !!(params.m || params.motion || st.m || st.motion || st.on);

      motionLED.userData.setLit(motion, 3.5);
      fresnelMat.emissive.setHex(motion ? 0xff4500 : 0x000000);
      fresnelMat.emissiveIntensity = motion ? 0.35 : 0;
    };

    g.group = g;
    return g;
  }

  // --- MQ-2 Yanıcı Gaz ve Duman Sensörü ---
  function buildMQ2(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 90, H = 50;

    // Mat Mavi PCB (80mm x 45mm x 1.6mm)
    var pcb = createPCB(T, 80, 45, 1.6, mats.pcbBlue);
    g.add(pcb);
    addMountingHoles(T, g, 80, 45, 3.5, 1.2, mats.tinPad);

    // Dairesel Bakalit Taban Gövdesi (phenolic bakelite collar with notch)
    var collarMat = mats.bakeliteDark || mats.icBlack;
    var collar = new T.Mesh(new T.CylinderGeometry(17, 17.5, 4.5, 32), collarMat);
    collar.position.set(-16, 3.8, 0);
    g.add(collar);

    // Bakalit konumlandırma çentiği
    var notch = new T.Mesh(new T.BoxGeometry(1.6, 4.5, 2.5), collarMat);
    notch.position.set(-16 + 17.2, 3.8, 0);
    g.add(notch);

    // 6 Adet Altın Bacak (sensörü PCB'ye bağlar)
    for (var b = 0; b < 6; b++) {
      var ang = (b * Math.PI) / 3;
      var bPin = new T.Mesh(new T.CylinderGeometry(0.35, 0.35, 2.5, 8), mats.goldPad);
      bPin.position.set(-16 + Math.cos(ang) * 11, 1.25, Math.sin(ang) * 11);
      g.add(bPin);
    }

    // Çift Katmanlı Paslanmaz Çelik Patlamaya Dayanıklı Tel Örgü Kubbe
    // Dış kafes silindiri ve kubbesi
    var meshDome = new T.Mesh(new T.CylinderGeometry(15.2, 15.2, 12, 32), mats.meshScreen);
    meshDome.position.set(-16, 12, 0);
    g.add(meshDome);

    var meshCap = new T.Mesh(new T.SphereGeometry(15.2, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), mats.meshScreen);
    meshCap.position.set(-16, 18, 0);
    g.add(meshCap);

    // İç patlama önleyici ikinci katman ince tel örgü (inner mesh flame arrestor)
    var innerMesh = new T.Mesh(new T.CylinderGeometry(12.5, 12.5, 11, 24), mats.meshScreen);
    innerMesh.position.set(-16, 12, 0);
    g.add(innerMesh);

    // İçte Nikel-Krom Isıtıcı Bobini ve Kalay Oksit (SnO2) Sensör Tüpü
    var heaterMat = new T.MeshStandardMaterial({
      color: 0x9a3412,
      roughness: 0.6,
      metalness: 0.2,
      emissive: 0xff4500,
      emissiveIntensity: 0.4
    });
    var heaterTube = new T.Mesh(new T.CylinderGeometry(4.8, 4.8, 9, 16), heaterMat);
    heaterTube.position.set(-16, 12, 0);
    g.add(heaterTube);

    // İç nikel-krom spiral ısıtıcı teli (nichrome heater coil)
    var coilCurve = new T.CatmullRomCurve3([
      new T.Vector3(-16, 8, 2.5),
      new T.Vector3(-14, 10, -2.5),
      new T.Vector3(-18, 12, 2.5),
      new T.Vector3(-14, 14, -2.5),
      new T.Vector3(-16, 16, 2.5)
    ]);
    var coilMesh = new T.Mesh(new T.TubeGeometry(coilCurve, 24, 0.35, 6, false), new T.MeshStandardMaterial({
      color: 0xff3b00,
      emissive: 0xff3b00,
      emissiveIntensity: 0.6
    }));
    g.add(coilMesh);

    // Isıtıcı Gerçek Işık Kaynağı (PointLight)
    var heaterLight = new T.PointLight(0xff4500, 0.8, 35, 1.8);
    heaterLight.position.set(-16, 13, 0);
    g.add(heaterLight);

    // LM393 Karşılaştırıcı IC ve Mavi Trimpot
    var ic = createIC(T, 6, 4, 1.5, 8, 'LM393', mats, false);
    ic.position.set(16, 1.6, -10);
    g.add(ic);

    var pot = createTrimmerPot(T, mats, false);
    pot.position.set(18, 1.6, 6);
    pot.scale.set(0.7, 0.7, 0.7);
    g.add(pot);

    // Güç ve DO Alarm LED'leri
    var pwrLED = createIndicatorLED(T, 0x22c55e, false, mats);
    pwrLED.position.set(28, 1.8, -12);
    g.add(pwrLED);

    var alarmLED = createIndicatorLED(T, 0xef4444, false, mats);
    alarmLED.position.set(28, 1.8, -6);
    g.add(alarmLED);

    // 4 Pinli Başlık Sağ Kenarda (VCC, GND, DO, AO)
    var header = createPinHeader(T, 4, 10, mats, false, 6);
    header.rotation.y = Math.PI / 2;
    header.position.set(38, 1.6, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);

    g.update = function (part, T_inst, dt) {
      var pData = part || P;
      var params = pData.p || {};
      var st = pData.st || {};
      var ppm = params.ppm != null ? params.ppm : (params.gas != null ? params.gas : 200);
      var thr = params.thr != null ? params.thr : 50;

      var isPower = (st.ok != null) ? st.ok : true;
      pwrLED.userData.setLit(isPower, 2.5);

      var isAlert = !!(st.dON != null ? st.dON : (ppm > (thr * 10)));
      alarmLED.userData.setLit(isPower && isAlert, 3.8);

      // Isıtıcı incandescence ve iç ışık yoğunluğu
      var glow = isPower ? (0.4 + Math.min(0.8, ppm / 800)) : 0;
      heaterMat.emissiveIntensity = glow;
      heaterLight.intensity = glow * 1.5;
      heaterLight.visible = isPower;
    };

    g.group = g;
    return g;
  }

  // --- DHT11 Sıcaklık ve Nem Sensörü ---
  function buildDHT11(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 60, H = 80;

    // Açık Mavi Plastik Havalandırmalı Gövde
    var bodyGeom = new T.BoxGeometry(45, 55, 12);
    var body = new T.Mesh(bodyGeom, mats.dhtBluePlastic);
    body.position.set(0, 28, -5);
    g.add(body);

    // Ön Havalandırma Izgara Yarıkları (Louvers)
    var slotMat = new T.MeshStandardMaterial({ color: 0x0284c7, roughness: 0.9, metalness: 0.1 });
    var slotGeom = new T.BoxGeometry(32, 2.2, 0.8);
    for (var s = 0; s < 6; s++) {
      var slot = new T.Mesh(slotGeom, slotMat);
      slot.position.set(0, 16 + s * 5.2, 1.2);
      g.add(slot);
    }

    // Izgara içinden görünen polimer kapasitif nem algılama yüzeyi & NTC termistör
    var capPlate = new T.Mesh(new T.BoxGeometry(26, 24, 0.6), mats.goldPad);
    capPlate.position.set(0, 29, 0.4);
    g.add(capPlate);

    var ntcBead = new T.Mesh(new T.SphereGeometry(1.6, 12, 12), mats.icBlack);
    ntcBead.position.set(6, 22, 0.6);
    g.add(ntcBead);

    // "DHT11" Kabartma Marka Yazıtı
    var bc = makeCanvas(128, 64);
    var bctx = bc.getContext('2d');
    bctx.fillStyle = '#38bdf8';
    bctx.fillRect(0, 0, 128, 64);
    bctx.fillStyle = '#ffffff';
    bctx.font = 'bold 36px sans-serif';
    bctx.textAlign = 'center';
    bctx.textBaseline = 'middle';
    bctx.fillText('DHT11', 64, 32);
    var brandPlane = new T.Mesh(new T.PlaneGeometry(28, 8), new T.MeshBasicMaterial({ map: new T.CanvasTexture(bc) }));
    brandPlane.position.set(0, 48, 1.25);
    g.add(brandPlane);

    // 4 Adet Kalaylı Bacak (alttan çıkar: Pin 1 VCC, Pin 2 DATA, Pin 3 NC, Pin 4 GND)
    var pinPitch = 12;
    var pinXs = [-18, -6, 6, 18];
    var leadMeshes = [];
    var pinPositions = [];
    for (var i = 0; i < 4; i++) {
      var px = pinXs[i];
      var leg = new T.Mesh(new T.CylinderGeometry(0.35, 0.35, 16, 8), mats.tinPad);
      leg.position.set(px, -6, -5);
      g.add(leg);
      leadMeshes.push(leg);
      pinPositions.push(new T.Vector3(px, -14, -5));
    }

    // Tek hatlı veri aktivite ışığı (One-Wire Data Pulse Simulation)
    var dataLED = createIndicatorLED(T, 0x38bdf8, false, mats);
    dataLED.position.set(0, 52, 1.2);
    dataLED.scale.set(0.6, 0.6, 0.6);
    g.add(dataLED);

    bindPinHelper(g, P, W, H, 0);

    var pulseTimer = 0;
    g.update = function (part, T_inst, dt) {
      pulseTimer += (dt || 0.016) * 4;
      var isPower = (part && part.st && part.st.ok != null) ? part.st.ok : true;
      var isBurst = isPower && (pulseTimer % 2.0 < 0.15);
      dataLED.userData.setLit(isBurst, 3.5);
    };

    g.group = g;
    return g;
  }

  // --- DHT22 / AM2302 Hassas Sıcaklık ve Nem Sensörü ---
  function buildDHT22(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 70, H = 80;

    // Beyaz Geniş ABS Gövde
    var bodyGeom = new T.BoxGeometry(52, 60, 14);
    var body = new T.Mesh(bodyGeom, mats.whitePlastic);
    body.position.set(0, 30, -5);
    g.add(body);

    // Üst Montaj Kulağı ve Vida Deliği
    var ear = new T.Mesh(new T.CylinderGeometry(5.5, 5.5, 4.0, 16), mats.whitePlastic);
    ear.rotation.x = Math.PI / 2;
    ear.position.set(0, 62, -5);
    var earHole = new T.Mesh(new T.CylinderGeometry(2.4, 2.4, 4.5, 16), mats.darkRubber);
    earHole.rotation.x = Math.PI / 2;
    earHole.position.set(0, 62, -5);
    g.add(ear);
    g.add(earHole);

    // Ön Havalandırma Elmas Izgara Ağı (Diamond Grille Lattice)
    var gridMat = new T.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.6, metalness: 0.2, wireframe: true });
    var grille = new T.Mesh(new T.PlaneGeometry(36, 36, 12, 12), gridMat);
    grille.position.set(0, 32, 2.1);
    g.add(grille);

    // İçte Kapasitif Sensör ve Hassas NTC
    var capPlate = new T.Mesh(new T.BoxGeometry(28, 28, 0.6), mats.goldPad);
    capPlate.position.set(0, 32, 0.8);
    g.add(capPlate);

    // "DHT22" Lazer Markalama
    var dc = makeCanvas(128, 64);
    var dctx = dc.getContext('2d');
    dctx.fillStyle = '#f8fafc';
    dctx.fillRect(0, 0, 128, 64);
    dctx.fillStyle = '#334155';
    dctx.font = 'bold 28px sans-serif';
    dctx.textAlign = 'center';
    dctx.textBaseline = 'middle';
    dctx.fillText('DHT22', 64, 32);
    var dBrand = new T.Mesh(new T.PlaneGeometry(30, 8), new T.MeshBasicMaterial({ map: new T.CanvasTexture(dc) }));
    dBrand.position.set(0, 10, 2.15);
    g.add(dBrand);

    // 4 Adet Pin (veya 3 Pin)
    var pinXs = [-20, -6.6, 6.6, 20];
    for (var i = 0; i < 4; i++) {
      var px = pinXs[i];
      var leg = new T.Mesh(new T.CylinderGeometry(0.35, 0.35, 16, 8), mats.tinPad);
      leg.position.set(px, -6, -5);
      g.add(leg);
    }

    bindPinHelper(g, P, W, H, 0);

    var pulseTimer = 0;
    g.update = function (part, T_inst, dt) {
      pulseTimer += (dt || 0.016) * 3;
    };

    g.group = g;
    return g;
  }

  // --- DS18B20 1-Wire Dijital Sıcaklık Sensörü (TO-92 veya Su Geçirmez Prob) ---
  function buildDS18B20(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 110, H = 40;

    // TO-92 Gövde veya Paslanmaz Çelik Su Geçirmez Kovan Prob Seçeneği
    var isTO92 = !!(P.p && (P.p.pkg === 'to92' || P.p.probe === false));

    if (isTO92) {
      var to92 = createTO92Package(T, 'DS18B20', mats);
      to92.position.set(0, 5, 0);
      g.add(to92);
      g.getPinLocalPos = to92.getPinLocalPos;
      g.userData.pins = to92.userData.pins;
    } else {
      // Paslanmaz Çelik Su Geçirmez Prob (6mm çap x 50mm boy)
      var probe = new T.Mesh(new T.CylinderGeometry(4.5, 4.5, 45, 24), mats.chromeMetal);
      probe.rotation.z = Math.PI / 2;
      probe.position.set(22, 4.5, 0);
      g.add(probe);

      var tip = new T.Mesh(new T.SphereGeometry(4.5, 16, 16, 0, Math.PI * 2, 0, Math.PI / 2), mats.chromeMetal);
      tip.rotation.z = -Math.PI / 2;
      tip.position.set(44.5, 4.5, 0);
      g.add(tip);

      // Siyah su geçirmez daralan makaron (Heat shrink sleeve)
      var shrink = new T.Mesh(new T.CylinderGeometry(5.2, 5.0, 14, 20), mats.darkRubber);
      shrink.rotation.z = Math.PI / 2;
      shrink.position.set(-4, 4.5, 0);
      g.add(shrink);

      // Siyah esnek kablo
      var cable = new T.Mesh(new T.CylinderGeometry(2.5, 2.5, 28, 16), mats.darkRubber);
      cable.rotation.z = Math.PI / 2;
      cable.position.set(-24, 4.5, 0);
      g.add(cable);

      // 3 damarlı uç (GND-Siyah, DQ-Sarı, VDD-Kırmızı)
      var wireDefs = [
        { yOffset: -12, mat: mats.wireBlack },
        { yOffset: 0, mat: mats.wireWhite },
        { yOffset: 12, mat: mats.wireRed }
      ];
      wireDefs.forEach(function (wd) {
        var wMesh = new T.Mesh(new T.CylinderGeometry(0.9, 0.9, 12, 12), wd.mat);
        wMesh.rotation.z = Math.PI / 2;
        wMesh.position.set(-44, 4.5, wd.yOffset);
        var tipPin = new T.Mesh(new T.BoxGeometry(4, 0.8, 0.8), mats.tinPad);
        tipPin.position.set(-51, 4.5, wd.yOffset);
        g.add(wMesh);
        g.add(tipPin);
      });
      bindPinHelper(g, P, W, H, 4.5);
    }

    g.update = function (part, T_inst, dt) {};
    g.group = g;
    return g;
  }

  // --- BME280 ve BMP280-33 Minyatür Çevre / Basınç Sensörleri ---
  function buildBME280(P, THREE, isBMP) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 80, H = isBMP ? 80 : 70;

    // Mor / Lacivert minyatür PCB
    var pcb = createPCB(T, 40, isBMP ? 60 : 50, 1.2, isBMP ? mats.pcbBlue : mats.pcbPurple);
    g.add(pcb);

    // Metalik gümüş sensör kapağı (Bosch Sensortec metal kap)
    var lid = new T.Mesh(new T.BoxGeometry(10, 1.8, 10), mats.silverMetal);
    lid.position.set(6, 1.5, 0);
    g.add(lid);

    // Lazer delikli barometrik havalandırma deliği
    var vent = new T.Mesh(new T.CylinderGeometry(0.7, 0.7, 2.0, 12), mats.darkRubber);
    vent.position.set(8.5, 1.5, -2.5);
    g.add(vent);

    // SMD Regülatör ve dirençler
    var reg = new T.Mesh(new T.BoxGeometry(4, 1.0, 2.5), mats.icBlack);
    reg.position.set(6, 1.1, 14);
    g.add(reg);

    // Pin başlıkları sol kenarda (BME280: 4 pin, BMP280: 6 pin)
    var pinCount = isBMP ? 6 : 4;
    var header = createPinHeader(T, pinCount, isBMP ? 12 : 16, mats, false, 6);
    header.rotation.y = Math.PI / 2;
    header.position.set(-14, 1.2, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- MPU6050 6 Eksen Gyro ve İvmeölçer Modülü ---
  function buildMPU6050(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 90, H = 100;

    // Mavi PCB
    var pcb = createPCB(T, 65, 85, 1.6, mats.pcbBlue);
    g.add(pcb);
    addMountingHoles(T, g, 65, 85, 4, 1.2, mats.goldPad);

    // QFN-24 MPU6050 çip paketi
    var chip = new T.Mesh(new T.BoxGeometry(14, 1.5, 14), mats.icBlack);
    chip.position.set(10, 1.4, 0);
    g.add(chip);

    var pin1 = new T.Mesh(new T.CylinderGeometry(0.6, 0.6, 0.2, 12), mats.goldPad);
    pin1.position.set(4, 2.2, -5);
    g.add(pin1);

    // Koordinat ekseni okları (X, Y serigrafi okları)
    var arrowX = new T.Mesh(new T.BoxGeometry(16, 0.2, 1.2), mats.whitePlastic);
    arrowX.position.set(10, 1.6, -16);
    var arrowY = new T.Mesh(new T.BoxGeometry(1.2, 0.2, 16), mats.whitePlastic);
    arrowY.position.set(24, 1.6, 0);
    g.add(arrowX);
    g.add(arrowY);

    // Güç LED'i
    var pwrLED = createIndicatorLED(T, 0xdc2626, false, mats);
    pwrLED.position.set(10, 1.6, 22);
    g.add(pwrLED);

    // 8 pinli I2C başlığı sol kenarda
    var header = createPinHeader(T, 8, 12, mats, false, 6);
    header.rotation.y = Math.PI / 2;
    header.position.set(-26, 1.6, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);

    g.update = function (part, T_inst, dt) {
      var pitch = (part.p && part.p.pitch != null) ? part.p.pitch : 0;
      var roll = (part.p && part.p.roll != null) ? part.p.roll : 0;
      chip.rotation.x = (pitch * Math.PI) / 180 * 0.15;
      chip.rotation.z = (roll * Math.PI) / 180 * 0.15;
    };

    g.group = g;
    return g;
  }

  // --- LDR Foto Direnç (5mm CdS Hücre GL5528) ---
  function buildLDR(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 40, H = 50;

    // Beyaz seramik disk taban (steatite ceramic base)
    var disc = new T.Mesh(new T.CylinderGeometry(5.2, 5.2, 1.8, 24), mats.steatiteCeramic || mats.whitePlastic);
    disc.position.y = 10;
    g.add(disc);

    // Kıvrımlı Kadmiyum Sülfit (CdS) Fotodirenç Deseni
    var c = makeCanvas(128, 128);
    var ctx = c.getContext('2d');
    ctx.fillStyle = '#f1ece1';
    ctx.fillRect(0, 0, 128, 128);
    // Gümüş elektrot kontakları
    ctx.strokeStyle = '#94a3b8';
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.arc(64, 64, 58, 0, Math.PI * 2);
    ctx.stroke();
    // Kadmiyum sülfit kıvrımlı zikzak deseni
    ctx.strokeStyle = '#d9480f';
    ctx.lineWidth = 8;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.beginPath();
    ctx.moveTo(32, 28);
    ctx.lineTo(96, 28);
    ctx.lineTo(96, 44);
    ctx.lineTo(32, 44);
    ctx.lineTo(32, 60);
    ctx.lineTo(96, 60);
    ctx.lineTo(96, 76);
    ctx.lineTo(32, 76);
    ctx.lineTo(32, 92);
    ctx.lineTo(96, 92);
    ctx.lineTo(96, 108);
    ctx.stroke();

    var trackMat = new T.MeshStandardMaterial({
      map: new T.CanvasTexture(c),
      roughness: 0.35,
      metalness: 0.15
    });
    var track = new T.Mesh(new T.CircleGeometry(4.8, 24), trackMat);
    track.rotation.x = -Math.PI / 2;
    track.position.set(0, 10.95, 0);
    g.add(track);

    // Şeffaf Koruyucu Epoksi Damla Kubbesi
    var glazeMat = new T.MeshPhysicalMaterial ? new T.MeshPhysicalMaterial({
      color: 0xffffff,
      roughness: 0.05,
      metalness: 0.05,
      transmission: 0.85,
      thickness: 1.5,
      transparent: true,
      opacity: 0.75,
      ior: 1.52,
      emissive: new T.Color(0xfff7d6),
      emissiveIntensity: 0
    }) : new T.MeshStandardMaterial({
      color: 0xffffff,
      roughness: 0.1,
      metalness: 0.05,
      transparent: true,
      opacity: 0.7,
      emissive: new T.Color(0xfff7d6),
      emissiveIntensity: 0
    });
    var glaze = new T.Mesh(new T.SphereGeometry(4.9, 24, 16, 0, Math.PI * 2, 0, Math.PI / 2), glazeMat);
    glaze.position.set(0, 10.9, 0);
    g.add(glaze);

    // İki Kademeli Bacak (Standoff crimped leads)
    var leg1 = new T.Mesh(new T.CylinderGeometry(0.35, 0.35, 18, 12), mats.silverMetal);
    leg1.position.set(-2.54, 1, 0);
    var leg2 = new T.Mesh(new T.CylinderGeometry(0.35, 0.35, 18, 12), mats.silverMetal);
    leg2.position.set(2.54, 1, 0);
    g.add(leg1);
    g.add(leg2);

    bindPinHelper(g, P, W, H, 0);

    g.update = function (part, T_inst, dt) {
      var pData = part || P;
      var params = pData.p || {};
      var lux = params.lux != null ? params.lux : 100;
      var b = Math.min(1.0, Math.log10(lux + 1) / 5.0);
      glazeMat.emissiveIntensity = b * 0.45;
    };

    g.group = g;
    return g;
  }

  // --- LDR Modülü (LM393 Karşılaştırıcılı Işık Sensörü) ---
  function buildLDRModul(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 90, H = 50;

    var pcb = createPCB(T, 70, 40, 1.6, mats.pcbBlue);
    g.add(pcb);
    addMountingHoles(T, g, 70, 40, 3, 1.2, mats.tinPad);

    // Ön kenarda dik duran LDR (seramik disk + CdS zikzak deseni)
    var ldrDisc = new T.Mesh(new T.CylinderGeometry(3.6, 3.6, 1.4, 20), mats.steatiteCeramic || mats.whitePlastic);
    ldrDisc.rotation.x = Math.PI / 2;
    ldrDisc.position.set(-26, 6, 0);
    var ldrFace = new T.Mesh(new T.CylinderGeometry(3.2, 3.2, 1.5, 20), mats.cdsPattern || mats.meterOrange);
    ldrFace.rotation.x = Math.PI / 2;
    ldrFace.position.set(-26, 6, -0.1);
    g.add(ldrDisc);
    g.add(ldrFace);

    // LM393 Karşılaştırıcı Entegre ve Mavi 3296 Trimpot
    var ic = createIC(T, 6, 4, 1.5, 8, 'LM393', mats, false);
    ic.position.set(-4, 1.6, -6);
    g.add(ic);

    var pot = createTrimmerPot(T, mats, false);
    pot.position.set(8, 1.6, 0);
    pot.scale.set(0.65, 0.65, 0.65);
    g.add(pot);

    // Güç ve DO Durum LED'leri (Canlı PointLight'lı)
    var pwrLED = createIndicatorLED(T, 0xdc2626, false, mats);
    pwrLED.position.set(20, 1.8, -10);
    g.add(pwrLED);

    var doLED = createIndicatorLED(T, 0x16a34a, false, mats);
    doLED.position.set(20, 1.8, 10);
    g.add(doLED);

    // 4 Pinli Başlık (VCC, GND, DO, AO)
    var header = createPinHeader(T, 4, 10, mats, false, 6);
    header.rotation.y = Math.PI / 2;
    header.position.set(32, 1.6, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);

    g.update = function (part, T_inst, dt) {
      var pData = part || P;
      var params = pData.p || {};
      var st = pData.st || {};
      var lux = params.lux != null ? params.lux : 100;
      var thr = params.thr != null ? params.thr : 50;

      var isPower = (st.ok != null) ? st.ok : true;
      pwrLED.userData.setLit(isPower, 2.5);

      var isDO = (st.dON != null) ? st.dON : (lux > (thr * 4));
      doLED.userData.setLit(isPower && isDO, 3.5);
    };

    g.group = g;
    return g;
  }

  // --- Alev Sensörü Modülü (IR Fotodiyot) ---
  function buildAlev(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 90, H = 50;

    var pcb = createPCB(T, 70, 40, 1.6, mats.pcbBlue);
    g.add(pcb);
    addMountingHoles(T, g, 70, 40, 3, 1.2, mats.tinPad);

    // Siyah / Koyu mor IR alıcı LED
    var irMat = new T.MeshStandardMaterial({ color: 0x09090b, roughness: 0.1, metalness: 0.1 });
    var bulb = new T.Mesh(new T.SphereGeometry(3, 16, 16), irMat);
    bulb.position.set(-28, 5, 0);
    var bulbBase = new T.Mesh(new T.CylinderGeometry(3, 3, 4, 16), irMat);
    bulbBase.rotation.z = Math.PI / 2;
    bulbBase.position.set(-25, 5, 0);
    g.add(bulb);
    g.add(bulbBase);

    var ic = createIC(T, 6, 4, 1.5, 8, 'LM393', mats, false);
    ic.position.set(-4, 1.6, -6);
    g.add(ic);

    var pot = createTrimmerPot(T, mats, false);
    pot.position.set(8, 1.6, 0);
    pot.scale.set(0.65, 0.65, 0.65);
    g.add(pot);

    var pwrLED = createIndicatorLED(T, 0xdc2626, false, mats);
    pwrLED.position.set(20, 1.8, -10);
    g.add(pwrLED);

    var flameLED = createIndicatorLED(T, 0x16a34a, false, mats);
    flameLED.position.set(20, 1.8, 10);
    g.add(flameLED);

    var header = createPinHeader(T, 4, 10, mats, false, 6);
    header.rotation.y = Math.PI / 2;
    header.position.set(32, 1.6, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);

    g.update = function (part, T_inst, dt) {
      var f = (part.p && part.p.f != null) ? part.p.f : 0;
      var thr = (part.p && part.p.thr != null) ? part.p.thr : 50;
      var hasFlame = f > thr;
      flameLED.userData.ledMat.emissiveIntensity = hasFlame ? 1.0 : 0.05;
    };

    g.group = g;
    return g;
  }

  // --- Ses Sensörü Modülü (Elektret Mikrofon Kapsülü) ---
  function buildSesModul(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 90, H = 50;

    var pcb = createPCB(T, 70, 40, 1.6, mats.pcbBlue);
    g.add(pcb);
    addMountingHoles(T, g, 70, 40, 3, 1.2, mats.tinPad);

    // Gümüş alüminyum elektret mikrofon kapsülü
    var micCan = new T.Mesh(new T.CylinderGeometry(5.5, 5.5, 6, 24), mats.silverMetal);
    micCan.rotation.z = Math.PI / 2;
    micCan.position.set(-25, 5, 0);
    g.add(micCan);

    // Ön yüzeyde siyah keçe akustik giriş deliği
    var micPort = new T.Mesh(new T.CircleGeometry(2.5, 16), mats.darkRubber);
    micPort.rotation.y = -Math.PI / 2;
    micPort.position.set(-28.1, 5, 0);
    g.add(micPort);

    var ic = createIC(T, 6, 4, 1.5, 8, 'LM393', mats, false);
    ic.position.set(-4, 1.6, -6);
    g.add(ic);

    var pot = createTrimmerPot(T, mats, false);
    pot.position.set(8, 1.6, 0);
    pot.scale.set(0.65, 0.65, 0.65);
    g.add(pot);

    var pwrLED = createIndicatorLED(T, 0xdc2626, false, mats);
    pwrLED.position.set(20, 1.8, -10);
    g.add(pwrLED);

    var soundLED = createIndicatorLED(T, 0x22c55e, false, mats);
    soundLED.position.set(20, 1.8, 10);
    g.add(soundLED);

    var header = createPinHeader(T, 4, 10, mats, false, 6);
    header.rotation.y = Math.PI / 2;
    header.position.set(32, 1.6, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);

    g.update = function (part, T_inst, dt) {
      var s = (part.p && part.p.s != null) ? part.p.s : 20;
      var thr = (part.p && part.p.thr != null) ? part.p.thr : 50;
      var detect = s > thr;
      soundLED.userData.ledMat.emissiveIntensity = detect ? 1.0 : 0.05;
    };

    g.group = g;
    return g;
  }

  // --- FC-51 Kızılötesi Engel Sensörü ---
  function buildIREngel(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 90, H = 50;

    var pcb = createPCB(T, 70, 45, 1.6, mats.pcbBlue);
    g.add(pcb);
    addMountingHoles(T, g, 70, 45, 3.5, 1.2, mats.tinPad);

    // Çift ileriye bakan 5mm LED: Şeffaf IR verici ve siyah IR alıcı
    var emitterMat = new T.MeshStandardMaterial({ color: 0x93c5fd, roughness: 0.1, transparent: true, opacity: 0.7 });
    var em = new T.Mesh(new T.SphereGeometry(2.5, 16, 16), emitterMat);
    em.position.set(-28, 4.5, -8);
    var emBody = new T.Mesh(new T.CylinderGeometry(2.5, 2.5, 5, 16), emitterMat);
    emBody.rotation.z = Math.PI / 2;
    emBody.position.set(-25, 4.5, -8);
    g.add(em);
    g.add(emBody);

    var recMat = new T.MeshStandardMaterial({ color: 0x09090b, roughness: 0.1 });
    var rec = new T.Mesh(new T.SphereGeometry(2.5, 16, 16), recMat);
    rec.position.set(-28, 4.5, 8);
    var recBody = new T.Mesh(new T.CylinderGeometry(2.5, 2.5, 5, 16), recMat);
    recBody.rotation.z = Math.PI / 2;
    recBody.position.set(-25, 4.5, 8);
    g.add(rec);
    g.add(recBody);

    var pot = createTrimmerPot(T, mats, false);
    pot.position.set(0, 1.6, 0);
    pot.scale.set(0.7, 0.7, 0.7);
    g.add(pot);

    var detLED = createIndicatorLED(T, 0x22c55e, false, mats);
    detLED.position.set(16, 1.8, 10);
    g.add(detLED);

    var header = createPinHeader(T, 3, 20, mats, false, 6);
    header.rotation.y = Math.PI / 2;
    header.position.set(32, 1.6, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);

    g.update = function (part, T_inst, dt) {
      var e = (part.p && part.p.e);
      detLED.userData.ledMat.emissiveIntensity = e ? 1.0 : 0.05;
    };

    g.group = g;
    return g;
  }

  // --- A3144 Hall Etkisi Sensörü (TO-92) ---
  function buildHall(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 40, H = 40;

    // TO-92 Gövde
    var body = new T.Mesh(new T.CylinderGeometry(2.5, 2.5, 5, 16, 1, false, 0, Math.PI), mats.icBlack);
    body.position.y = 8;
    var flat = new T.Mesh(new T.BoxGeometry(5, 5, 1.5), mats.icBlack);
    flat.position.set(0, 8, -0.75);
    g.add(body);
    g.add(flat);

    // 3 Bacak
    [-10, 0, 10].forEach(function (x) {
      var pin = new T.Mesh(new T.CylinderGeometry(0.35, 0.35, 14, 12), mats.silverMetal);
      pin.position.set(x, 4, 15);
      pin.rotation.x = Math.PI / 2;
      g.add(pin);
    });

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- TTP223 Kapasitif Dokunmatik Buton ---
  function buildTTP223(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 60, H = 60;

    // Kırmızı kare PCB
    var pcb = createPCB(T, 45, 45, 1.2, mats.pcbRed);
    g.add(pcb);

    // Altın kaplama konsantrik dokunma çemberi (Touch pad)
    var pad = new T.Mesh(new T.CylinderGeometry(14, 14, 1.25, 32), mats.goldPad);
    pad.position.set(0, 0.65, -4);
    var padInner = new T.Mesh(new T.CylinderGeometry(9, 9, 1.28, 32), mats.pcbRed);
    padInner.position.set(0, 0.67, -4);
    var padCenter = new T.Mesh(new T.CylinderGeometry(4, 4, 1.3, 32), mats.goldPad);
    padCenter.position.set(0, 0.68, -4);
    g.add(pad);
    g.add(padInner);
    g.add(padCenter);

    // SOT-23 TTP223 IC ve Kırmızı Durum LED'i
    var ic = new T.Mesh(new T.BoxGeometry(3, 1, 2), mats.icBlack);
    ic.position.set(-10, 1.2, 12);
    g.add(ic);

    var touchLED = createIndicatorLED(T, 0xef4444, false, mats);
    touchLED.position.set(10, 1.3, 12);
    g.add(touchLED);

    // 3 pinli başlık
    var header = createPinHeader(T, 3, 20, mats, false, 6);
    header.position.set(0, 1.2, 20);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);

    g.update = function (part, T_inst, dt) {
      var touched = (part.st && part.st.ok) || (part.st && part.st.hold);
      touchLED.userData.ledMat.emissiveIntensity = touched ? 1.0 : 0.05;
    };

    g.group = g;
    return g;
  }

  // --- KY-023 Çift Eksenli Analog Joystick ---
  function buildJoystick(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 90, H = 90;

    var pcb = createPCB(T, 80, 80, 1.6, mats.pcbBlack);
    g.add(pcb);
    addMountingHoles(T, g, 80, 80, 5, 1.5, mats.tinPad);

    // Metal gimbal muhafaza kutusu
    var gimbalBox = new T.Mesh(new T.BoxGeometry(32, 16, 32), mats.silverMetal);
    gimbalBox.position.set(8, 8, 0);
    g.add(gimbalBox);

    // İki yan potansiyometre (X ve Y)
    var potX = new T.Mesh(new T.BoxGeometry(8, 12, 16), mats.pcbGreen);
    potX.position.set(24.5, 8, 0);
    var potY = new T.Mesh(new T.BoxGeometry(16, 12, 8), mats.pcbGreen);
    potY.position.set(8, 8, 20.5);
    g.add(potX);
    g.add(potY);

    // Hareketli başparmak çubuğu ve konkav kauçuk başlık
    var stickPivot = new T.Group();
    stickPivot.position.set(8, 16, 0);

    var stem = new T.Mesh(new T.CylinderGeometry(2, 2, 12, 16), mats.silverMetal);
    stem.position.y = 6;
    stickPivot.add(stem);

    var cap = new T.Mesh(new T.CylinderGeometry(15, 12, 6, 32), mats.darkRubber);
    cap.position.y = 13;
    var dish = new T.Mesh(new T.SphereGeometry(12, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), mats.darkRubber);
    dish.position.y = 15;
    dish.rotation.x = Math.PI;
    stickPivot.add(cap);
    stickPivot.add(dish);
    g.add(stickPivot);

    // 5 pinli başlık sol kenarda
    var header = createPinHeader(T, 5, 15, mats, false, 6);
    header.rotation.y = Math.PI / 2;
    header.position.set(-28, 1.6, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);

    g.update = function (part, T_inst, dt) {
      var jx = (part.p && part.p.x != null) ? part.p.x : 50;
      var jy = (part.p && part.p.y != null) ? part.p.y : 50;
      // 0-100 aralığını -0.3 ila +0.3 radyan açısına haritala
      stickPivot.rotation.z = -((jx - 50) / 50) * 0.35;
      stickPivot.rotation.x = ((jy - 50) / 50) * 0.35;
    };

    g.group = g;
    return g;
  }

  // --- ADXL335 Üç Eksenli Analog İvmeölçer ---
  function buildADXL335(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 80, H = 70;

    var pcb = createPCB(T, 55, 45, 1.6, mats.pcbPurple);
    g.add(pcb);
    addMountingHoles(T, g, 55, 45, 4, 1.2, mats.goldPad);

    // LFCSP-16 çip
    var chip = new T.Mesh(new T.BoxGeometry(8, 1.2, 8), mats.icBlack);
    chip.position.set(6, 1.2, 0);
    g.add(chip);

    // 3 filtreleme kondansatörü (X, Y, Z çıkış bant genişliği için)
    [-5, 0, 5].forEach(function (z) {
      var cap = new T.Mesh(new T.BoxGeometry(2, 0.8, 1.2), mats.brassMetal);
      cap.position.set(15, 1.0, z);
      g.add(cap);
    });

    // 5 pinli başlık
    var header = createPinHeader(T, 5, 13, mats, false, 6);
    header.rotation.y = Math.PI / 2;
    header.position.set(-18, 1.6, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- Kapasitif Toprak Nem Sensörü (v1.2) ---
  function buildToprakNem(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 50, H = 130;

    // Üst elektronik alanı + Alt uzun daldırma bıçağı
    var topPcb = createPCB(T, 40, 35, 1.6, mats.pcbBlack);
    topPcb.position.set(0, 0.8, 45);
    g.add(topPcb);

    var bladePcb = createPCB(T, 28, 85, 1.6, mats.pcbBlack);
    bladePcb.position.set(0, 0.8, -15);
    g.add(bladePcb);

    // Bıçak üzerindeki kapasitif bakır levhalar
    var traceMat = new T.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.3, metalness: 0.8 });
    var traceL = new T.Mesh(new T.BoxGeometry(8, 0.1, 75), traceMat);
    traceL.position.set(-8, 1.65, -15);
    var traceR = new T.Mesh(new T.BoxGeometry(8, 0.1, 75), traceMat);
    traceR.position.set(8, 1.65, -15);
    g.add(traceL);
    g.add(traceR);

    // Beyaz derinlik seviye çizgileri ("MIN", "MAX")
    var lineMat = new T.MeshStandardMaterial({ color: 0xffffff });
    var minLine = new T.Mesh(new T.BoxGeometry(24, 0.1, 1), lineMat);
    minLine.position.set(0, 1.66, 15);
    var maxLine = new T.Mesh(new T.BoxGeometry(24, 0.1, 1), lineMat);
    maxLine.position.set(0, 1.66, -45);
    g.add(minLine);
    g.add(maxLine);

    // Üst osilatör IC (555 Timer)
    var ic = createIC(T, 5, 4, 1.4, 8, '555', mats, false);
    ic.position.set(0, 1.6, 45);
    g.add(ic);

    // 3 pinli başlık altta
    var header = createPinHeader(T, 3, 20, mats, false, 6);
    header.position.set(0, 1.6, 60);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- Su Seviye Sensörü (Paralel İletken Yollar) ---
  function buildSuSeviye(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 50, H = 120;

    var pcb = createPCB(T, 36, 110, 1.6, mats.pcbRed);
    g.add(pcb);

    // 10 adet paralel kalaylı bakır algılama yolu
    var traceMat = new T.MeshStandardMaterial({ color: 0xdde2e5, roughness: 0.2, metalness: 0.9 });
    for (var i = 0; i < 10; i++) {
      var px = -13.5 + i * 3.0;
      var tr = new T.Mesh(new T.BoxGeometry(1.2, 0.1, 75), traceMat);
      tr.position.set(px, 1.65, -12);
      g.add(tr);
    }

    // Üstte güç LED'i ve transistör
    var pwrLED = createIndicatorLED(T, 0xdc2626, false, mats);
    pwrLED.position.set(8, 1.7, 36);
    g.add(pwrLED);

    var trans = new T.Mesh(new T.BoxGeometry(3, 1.2, 2), mats.icBlack);
    trans.position.set(-8, 1.5, 36);
    g.add(trans);

    // 3 pinli başlık
    var header = createPinHeader(T, 3, 20, mats, false, 6);
    header.position.set(0, 1.6, 52);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- Gerilim Sensörü Modülü (0-25V Gerilim Bölücü) ---
  function buildGerilimSensor(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 90, H = 60;

    var pcb = createPCB(T, 70, 48, 1.6, mats.pcbBlue);
    g.add(pcb);

    // Sol tarafta 2 kutuplu mavi klemens (Giriş: VCC / GND)
    var term = createScrewTerminal(T, 2, mats, mats.termBlue);
    term.rotation.y = -Math.PI / 2;
    term.position.set(-24, 0, 0);
    g.add(term);

    // Hassas dirençler (7.5k ve 30k 1% SMD direnç)
    var r1 = new T.Mesh(new T.BoxGeometry(4, 1.0, 2), mats.icBlack);
    r1.position.set(4, 1.1, -8);
    var r2 = new T.Mesh(new T.BoxGeometry(4, 1.0, 2), mats.icBlack);
    r2.position.set(4, 1.1, 8);
    g.add(r1);
    g.add(r2);

    // Sağ tarafta 3 pinli başlık (S, +, -)
    var header = createPinHeader(T, 3, 20, mats, false, 6);
    header.rotation.y = Math.PI / 2;
    header.position.set(26, 1.6, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- LM35 ve TMP36 Hassas Sıcaklık Sensörleri (TO-92) ---
  function buildLM35(P, THREE, isTMP) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 40, H = 40;

    var code = isTMP ? 'TMP36' : 'LM35DZ';
    var to92 = createTO92Package(T, code, mats);
    to92.position.set(0, 6, 0);
    g.add(to92);

    g.getPinLocalPos = to92.getPinLocalPos;
    g.userData.pins = to92.userData.pins;

    g.update = function (part, T_inst, dt) {};
    g.group = g;
    return g;
  }

  // --- NTC Termistör (10k Boncuk) ---
  function buildNTC(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 40, H = 50;

    // Yeşil / Koyu epoksi damla boncuk
    var beadMat = new T.MeshStandardMaterial({ color: 0x15803d, roughness: 0.2, metalness: 0.1 });
    var bead = new T.Mesh(new T.SphereGeometry(3.5, 16, 16), beadMat);
    bead.scale.set(1, 1.3, 0.9);
    bead.position.y = 12;
    g.add(bead);

    // İki ince bakır bacak
    [-5, 5].forEach(function (x) {
      var leg = new T.Mesh(new T.CylinderGeometry(0.35, 0.35, 16, 12), mats.brassMetal);
      leg.position.set(x, 5, 10);
      leg.rotation.x = Math.PI / 4;
      g.add(leg);
    });

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- MAX6675 K-Tipi Termokupl Amplifikatör Modülü ---
  function buildMAX6675(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 90, H = 80;

    var pcb = createPCB(T, 70, 60, 1.6, mats.pcbRed);
    g.add(pcb);
    addMountingHoles(T, g, 70, 60, 4, 1.2, mats.tinPad);

    // Termokupl sarı/kırmızı kablo girişi için 2'li klemens sağda
    var term = createScrewTerminal(T, 2, mats, mats.termBlue);
    term.rotation.y = Math.PI / 2;
    term.position.set(24, 0, 0);
    g.add(term);

    // MAX6675 SOIC-8 Entegresi
    var ic = createIC(T, 6, 4, 1.5, 8, 'MAX6675', mats, false);
    ic.position.set(-2, 1.6, 0);
    g.add(ic);

    // 5 pinli SPI başlığı solda (GND, VCC, SCK, CS, SO)
    var header = createPinHeader(T, 5, 15, mats, false, 6);
    header.rotation.y = -Math.PI / 2;
    header.position.set(-26, 1.6, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- BH1750 Işık Şiddeti Sensörü (GY-30) ---
  function buildBH1750(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 80, H = 70;

    var pcb = createPCB(T, 55, 48, 1.6, mats.pcbBlue);
    g.add(pcb);

    // Beyaz buzlu ışık difüzör kubbesi
    var dome = new T.Mesh(new T.SphereGeometry(7, 24, 16, 0, Math.PI * 2, 0, Math.PI / 2), mats.domeDiffuser);
    dome.position.set(8, 1.6, 0);
    var rim = new T.Mesh(new T.CylinderGeometry(7.5, 7.5, 1.2, 24), mats.whitePlastic);
    rim.position.set(8, 1.2, 0);
    g.add(dome);
    g.add(rim);

    // 5 pinli I2C başlığı
    var header = createPinHeader(T, 5, 13, mats, false, 6);
    header.rotation.y = Math.PI / 2;
    header.position.set(-18, 1.6, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- Yağmur Damlası Sensörü Modülü ---
  function buildYagmur(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 90, H = 80;

    var pcb = createPCB(T, 75, 65, 1.6, mats.pcbBlue);
    g.add(pcb);

    // İç içe geçmiş nikel/altın kaplama zikzak yağmur yolları
    var traceMat = new T.MeshStandardMaterial({ color: 0xdde2e5, roughness: 0.25, metalness: 0.9 });
    for (var i = 0; i < 14; i++) {
      var pz = -22 + i * 3.5;
      var track = new T.Mesh(new T.BoxGeometry(50, 0.1, 1.5), traceMat);
      track.position.set(0, 1.65, pz);
      g.add(track);
    }

    var header = createPinHeader(T, 2, 20, mats, false, 6);
    header.position.set(0, 1.6, 28);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  /* =========================================================================
   * 2. KUVVET, AKIM VE AMPLİFİKATÖRLER
   * ========================================================================= */

  // --- Yük Hücresi (Load Cell - Anodize Alüminyum Kiriş) ---
  function buildYukHucresi(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 140, H = 50;

    // Eloksallı alüminyum gövde kirişi (12.7 x 12.7 x 80 mm orantısı)
    var beam = new T.Mesh(new T.BoxGeometry(110, 16, 22), mats.aluminumAlloy);
    beam.position.y = 8;
    g.add(beam);

    // 4 adet M4 montaj vidası havşa deliği (iki uçta)
    var holeMat = new T.MeshBasicMaterial({ color: 0x1f2937 });
    var holeGeom = new T.CylinderGeometry(2.2, 2.2, 17, 16);
    [
      [-45, -6], [-45, 6],
      [45, -6], [45, 6]
    ].forEach(function (hp) {
      var hMesh = new T.Mesh(holeGeom, holeMat);
      hMesh.position.set(hp[0], 8, hp[1]);
      g.add(hMesh);
    });

    // Orta kısımda gerinim pulu köprü haznesi ve beyaz RTV silikon dolgusu
    var silicone = new T.Mesh(new T.BoxGeometry(36, 16.2, 22.2), mats.siliconeWhite);
    silicone.position.set(0, 8, 0);
    g.add(silicone);

    // Kuvvet yönü oku kabartması ("↓ FORCE")
    var arrow = new T.Mesh(new T.BoxGeometry(3, 16.4, 12), mats.wireRed);
    arrow.position.set(30, 8, 0);
    g.add(arrow);

    // 4 damarlı renk kodlu ekranlı kablo çıkışı (Kırmızı, Siyah, Yeşil, Beyaz)
    var cable = new T.Mesh(new T.CylinderGeometry(2.5, 2.5, 15, 16), mats.darkRubber);
    cable.rotation.z = Math.PI / 2;
    cable.position.set(-58, 8, 0);
    g.add(cable);

    var wires = [
      { z: -8, mat: mats.wireRed },
      { z: -3, mat: mats.wireBlack },
      { z: 3, mat: mats.wireGreen },
      { z: 8, mat: mats.wireWhite }
    ];
    wires.forEach(function (w) {
      var wMesh = new T.Mesh(new T.CylinderGeometry(0.7, 0.7, 14, 12), w.mat);
      wMesh.rotation.z = Math.PI / 2;
      wMesh.position.set(-68, 8, w.z);
      g.add(wMesh);
    });

    bindPinHelper(g, P, W, H, 8);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- Gerinim Pulu (Strain Gauge - Folyo Izgara) ---
  function buildStrainGauge(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 60, H = 40;

    // Esnek amber Kapton / Poliimid taşıyıcı film
    var film = new T.Mesh(new T.BoxGeometry(45, 0.4, 25), mats.kaptonAmber);
    film.position.y = 0.2;
    g.add(film);

    // Altın / Bakır mikro zikzak direnç teli ızgarası
    var gridMat = new T.MeshStandardMaterial({ color: 0xb45309, roughness: 0.2, metalness: 0.9 });
    for (var i = 0; i < 8; i++) {
      var pz = -8 + i * 2.3;
      var wire = new T.Mesh(new T.BoxGeometry(26, 0.1, 0.6), gridMat);
      wire.position.set(0, 0.45, pz);
      g.add(wire);
    }

    // İki lehim temas kulakçığı ve bakır teller
    var pad1 = new T.Mesh(new T.BoxGeometry(6, 0.2, 4), mats.goldPad);
    pad1.position.set(-18, 0.5, 0);
    var pad2 = new T.Mesh(new T.BoxGeometry(6, 0.2, 4), mats.goldPad);
    pad2.position.set(18, 0.5, 0);
    g.add(pad1);
    g.add(pad2);

    var lead1 = new T.Mesh(new T.CylinderGeometry(0.3, 0.3, 10, 12), mats.brassMetal);
    lead1.rotation.z = Math.PI / 2;
    lead1.position.set(-25, 0.5, 0);
    var lead2 = new T.Mesh(new T.CylinderGeometry(0.3, 0.3, 10, 12), mats.brassMetal);
    lead2.rotation.z = Math.PI / 2;
    lead2.position.set(25, 0.5, 0);
    g.add(lead1);
    g.add(lead2);

    bindPinHelper(g, P, W, H, 0.5);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- HX711 24-Bit ADC Yük Hücresi Modülü ---
  function buildHX711(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 120, H = 80;

    var procGroup = new T.Group();
    procGroup.name = 'hx711_procedural';

    var pcb = createPCB(T, 100, 65, 1.6, mats.pcbRed);
    procGroup.add(pcb);
    addMountingHoles(T, procGroup, 100, 65, 4, 1.2, mats.tinPad);

    // SOP-16 HX711 24-bit ADC Çipi
    var ic = createIC(T, 10, 6, 1.8, 16, 'HX711', mats, false);
    ic.position.set(0, 1.6, 0);
    procGroup.add(ic);

    // Elektrolitik filtre kondansatörü
    var cap = new T.Mesh(new T.CylinderGeometry(3, 3, 7, 16), mats.icBlack);
    cap.position.set(-18, 4.5, 14);
    procGroup.add(cap);

    // Güç gösterge LED'i
    var pwrLED = createIndicatorLED(T, 0xef4444, false, mats);
    pwrLED.position.set(30, 1.8, 20);
    procGroup.add(pwrLED);

    // Sol kenarda 6'lı yük hücresi lehim padleri (E+, E-, A-, A+, B-, B+)
    var padHeader = createPinHeader(T, 6, 12, mats, false, 5);
    padHeader.rotation.y = -Math.PI / 2;
    padHeader.position.set(-42, 1.6, 0);
    procGroup.add(padHeader);

    // Sağ kenarda 4'lü dijital bağlantı başlığı (GND, DT, SCK, VCC)
    var outHeader = createPinHeader(T, 4, 20, mats, false, 6);
    outHeader.rotation.y = Math.PI / 2;
    outHeader.position.set(42, 1.6, 0);
    procGroup.add(outHeader);

    g.add(procGroup);

    // GrabCAD CAD GLB Model Integration
    if (typeof THREE !== 'undefined' && THREE.GLTFLoader) {
      if (!buildHX711._glbCache) {
        new THREE.GLTFLoader().load('../assets/models/hx711.glb', function (gltf) {
          buildHX711._glbCache = gltf.scene;
          applyCAD(gltf.scene);
        }, undefined, function (err) {
          // Keep procedural on load error
        });
      } else {
        applyCAD(buildHX711._glbCache);
      }
    }

    function applyCAD(scene) {
      if (!scene) return;
      var cad = scene.clone();
      cad.scale.set(4.2, 4.2, 4.2);
      cad.position.set(0, 0.8, 0);
      procGroup.visible = false;
      g.add(cad);
    }

    bindPinHelper(g, P, W, H, 0);

    g.update = function (part, T_inst, dt) {
      var ok = part.st && part.st.ok;
      if (pwrLED && pwrLED.userData && pwrLED.userData.ledMat) {
        pwrLED.userData.ledMat.emissiveIntensity = ok ? 1.0 : 0.05;
      }
    };

    g.group = g;
    return g;
  }

  // --- INA219 Akım ve Güç Sensörü Modülü ---
  function buildINA219(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 100, H = 70;

    var pcb = createPCB(T, 80, 55, 1.6, mats.pcbPurple);
    g.add(pcb);
    addMountingHoles(T, g, 80, 55, 4, 1.2, mats.goldPad);

    // Dev metal şönt direnci: R100 (0.1 ohm)
    var shuntBody = new T.Mesh(new T.BoxGeometry(16, 2.5, 8), mats.darkRubber);
    shuntBody.position.set(8, 2.0, 0);
    var shuntCapL = new T.Mesh(new T.BoxGeometry(2.5, 2.6, 8.2), mats.silverMetal);
    shuntCapL.position.set(0, 2.0, 0);
    var shuntCapR = new T.Mesh(new T.BoxGeometry(2.5, 2.6, 8.2), mats.silverMetal);
    shuntCapR.position.set(16, 2.0, 0);
    g.add(shuntBody);
    g.add(shuntCapL);
    g.add(shuntCapR);

    // INA219 SOT-23 entegresi
    var ic = new T.Mesh(new T.BoxGeometry(4, 1.2, 3), mats.icBlack);
    ic.position.set(-12, 1.2, -12);
    g.add(ic);

    // Sağ tarafta VIN+ ve VIN- için 2'li yeşil klemens
    var term = createScrewTerminal(T, 2, mats, mats.termGreen);
    term.rotation.y = Math.PI / 2;
    term.position.set(30, 0, 0);
    g.add(term);

    // Sol tarafta 4 pinli I2C başlığı
    var header = createPinHeader(T, 4, 16, mats, false, 6);
    header.rotation.y = -Math.PI / 2;
    header.position.set(-32, 1.6, 0);
    g.add(header);

    // Durum LED'i
    var okLED = createIndicatorLED(T, 0x22c55e, false, mats);
    okLED.position.set(-12, 1.8, 16);
    g.add(okLED);

    bindPinHelper(g, P, W, H, 0);

    g.update = function (part, T_inst, dt) {
      var ok = part.st && part.st.ok;
      okLED.userData.ledMat.emissiveIntensity = ok ? 1.0 : 0.05;
    };

    g.group = g;
    return g;
  }

  // --- ACS712 Akım Sensörü Modülü (±5A, ±20A, ±30A) ---
  function buildACS712(P, THREE, rating) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 110, H = 60;

    var pcb = createPCB(T, 90, 48, 1.6, mats.pcbRed);
    g.add(pcb);
    addMountingHoles(T, g, 90, 48, 4, 1.2, mats.tinPad);

    // Sol kenarda ağır akım için büyük 2 kutuplu mavi klemens (IP+, IP-)
    var term = createScrewTerminal(T, 2, mats, mats.termBlue);
    term.rotation.y = -Math.PI / 2;
    term.position.set(-32, 0, 0);
    g.add(term);

    // Allegro ACS712 SOIC-8 Hall akım entegresi
    var ic = createIC(T, 6, 4, 1.5, 8, 'ACS712', mats, false);
    ic.position.set(0, 1.6, 0);
    g.add(ic);

    // Güç LED'i
    var pwrLED = createIndicatorLED(T, 0xdc2626, false, mats);
    pwrLED.position.set(16, 1.8, 14);
    g.add(pwrLED);

    // Sağ tarafta 3 pinli başlık (VCC, OUT, GND)
    var header = createPinHeader(T, 3, 20, mats, false, 6);
    header.rotation.y = Math.PI / 2;
    header.position.set(36, 1.6, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);

    g.update = function (part, T_inst, dt) {
      var ok = part.st && part.st.ok;
      pwrLED.userData.ledMat.emissiveIntensity = ok ? 1.0 : 0.05;
    };

    g.group = g;
    return g;
  }

  // --- ADS1115 16-Bit 4 Kanallı ADC Kartı ---
  function buildADS1115(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 100, H = 110;

    var pcb = createPCB(T, 75, 95, 1.6, mats.pcbPurple);
    g.add(pcb);
    addMountingHoles(T, g, 75, 95, 4, 1.2, mats.goldPad);

    // MSOP-10 ADS1115 çip
    var chip = new T.Mesh(new T.BoxGeometry(4, 1.0, 4), mats.icBlack);
    chip.position.set(10, 1.2, 0);
    g.add(chip);

    // 10 pinli altın başlık (VDD, GND, SCL, SDA, ADDR, ALRT, A0..A3)
    var header = createPinHeader(T, 10, 10, mats, false, 6);
    header.rotation.y = Math.PI / 2;
    header.position.set(-28, 1.6, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- AD620 Enstrümantasyon Amplifikatörü Modülü ---
  function buildAD620(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 100, H = 70;

    var pcb = createPCB(T, 80, 55, 1.6, mats.pcbBlue);
    g.add(pcb);
    addMountingHoles(T, g, 80, 55, 4, 1.2, mats.tinPad);

    // AD620 SOIC-8 Entegresi
    var ic = createIC(T, 6, 4, 1.5, 8, 'AD620', mats, false);
    ic.position.set(-6, 1.6, 0);
    g.add(ic);

    // Çift çok turlu mavi trimpot (Kazanç ve Sıfır ayarı)
    var pot1 = createTrimmerPot(T, mats, false);
    pot1.position.set(14, 1.6, -12);
    pot1.scale.set(0.65, 0.65, 0.65);
    g.add(pot1);

    var pot2 = createTrimmerPot(T, mats, false);
    pot2.position.set(14, 1.6, 12);
    pot2.scale.set(0.65, 0.65, 0.65);
    g.add(pot2);

    // Sol 4 pinli başlık (VCC, GND, IN+, IN-)
    var headerL = createPinHeader(T, 4, 16, mats, false, 6);
    headerL.rotation.y = -Math.PI / 2;
    headerL.position.set(-32, 1.6, 0);
    g.add(headerL);

    // Sağ 1 pin (OUT)
    var headerR = createPinHeader(T, 1, 10, mats, false, 6);
    headerR.position.set(32, 1.6, 0);
    g.add(headerR);

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- MAX9814 AGC'li Mikrofon Amplifikatörü Modülü ---
  function buildMAX9814(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 90, H = 60;

    var pcb = createPCB(T, 70, 48, 1.6, mats.pcbPurple);
    g.add(pcb);

    // Dikey duran silindirik elektret mikrofon kapsülü
    var micCan = new T.Mesh(new T.CylinderGeometry(5, 5, 7, 24), mats.silverMetal);
    micCan.position.set(-18, 5, 0);
    g.add(micCan);

    var felt = new T.Mesh(new T.CircleGeometry(2.5, 16), mats.darkRubber);
    felt.rotation.x = -Math.PI / 2;
    felt.position.set(-18, 8.55, 0);
    g.add(felt);

    // MAX9814 DFN IC
    var ic = new T.Mesh(new T.BoxGeometry(4, 1.0, 4), mats.icBlack);
    ic.position.set(6, 1.2, 0);
    g.add(ic);

    // 5 pinli başlık (AR, OUT, GAIN, VDD, GND)
    var header = createPinHeader(T, 5, 10, mats, false, 6);
    header.rotation.y = Math.PI / 2;
    header.position.set(28, 1.6, 0);
    g.add(header);

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- Tırtıklı Ayar Topuzu (Knurled Potentiometer Knob) ---
  function createKnurledKnob(T, mats, radius, height, isMetal) {
    radius = radius || 6.0;
    height = height || 8.0;
    var kg = new T.Group();

    var knobMat = isMetal ? mats.aluminumAlloy : mats.darkRubber;

    // Ana silindir gövde
    var core = new T.Mesh(new T.CylinderGeometry(radius * 0.95, radius, height, 32), knobMat);
    core.position.y = height / 2;
    kg.add(core);

    // Dış çevre boyunca ince tırtık kanalları (Knurled splines)
    var numSplines = 24;
    var ribGeom = new T.CylinderGeometry(0.35, 0.35, height * 0.85, 8);
    for (var i = 0; i < numSplines; i++) {
      var angle = (i / numSplines) * Math.PI * 2;
      var rib = new T.Mesh(ribGeom, knobMat);
      rib.position.set(Math.cos(angle) * (radius * 0.96), height * 0.48, Math.sin(angle) * (radius * 0.96));
      kg.add(rib);
    }

    // Üst pahlı kapak ve ayar çizgisi / gösterge noktası
    var topCap = new T.Mesh(new T.CylinderGeometry(radius * 0.85, radius * 0.95, 1.0, 32), knobMat);
    topCap.position.y = height + 0.5;
    kg.add(topCap);

    var ptr = new T.Mesh(new T.BoxGeometry(0.8, 1.2, radius * 0.65), mats.whitePlastic);
    ptr.position.set(0, height + 0.6, radius * 0.45);
    kg.add(ptr);

    // Alt montaj somunu / pirinç şaft bileziği
    var collar = new T.Mesh(new T.CylinderGeometry(radius * 0.6, radius * 0.6, 2.0, 16), mats.brassMetal);
    collar.position.y = 1.0;
    kg.add(collar);

    return kg;
  }

  // --- 3.5mm Stereo Ses Giriş Jakı Soketi (Audio Jack) ---
  function createAudioJack35mm(T, mats) {
    var jg = new T.Group();
    // Koyu plastik soket gövdesi
    var body = new T.Mesh(new T.BoxGeometry(13.5, 5.5, 6.8), mats.darkRubber);
    body.position.set(0, 2.75, 0);
    jg.add(body);

    // Ön metal vidalı bilezik / jak girişi (3.5mm Barrel)
    var barrel = new T.Mesh(new T.CylinderGeometry(3.0, 3.0, 3.5, 20), mats.silverMetal);
    barrel.rotation.z = Math.PI / 2;
    barrel.position.set(-8.0, 2.75, 0);
    jg.add(barrel);

    // Jak delik boşluğu
    var hole = new T.Mesh(new T.CylinderGeometry(1.75, 1.75, 3.8, 16), mats.darkRubber);
    hole.rotation.z = Math.PI / 2;
    hole.position.set(-8.1, 2.75, 0);
    jg.add(hole);

    // Alt lehim pinleri
    [-3, 0, 3].forEach(function (px) {
      var pin = new T.Mesh(new T.BoxGeometry(0.5, 2.5, 0.8), mats.silverMetal);
      pin.position.set(px, -1.0, 0);
      jg.add(pin);
    });

    return jg;
  }

  // --- LM386 Ses Yükselteç Modülü (LM386 Audio Power Amplifier Module) ---
  function buildLM386(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 100, H = 70;

    // Mavi Çift Taraflı FR4 PCB
    var pcb = createPCB(T, 86, 56, 1.6, mats.pcbBlue);
    g.add(pcb);
    addMountingHoles(T, g, 86, 56, 4, 1.4, mats.tinPad);

    // Silkscreen Etiketleme
    if (typeof document !== 'undefined') {
      var c = document.createElement('canvas');
      c.width = 512; c.height = 256;
      var ctx = c.getContext('2d');
      if (ctx) {
        ctx.fillStyle = '#0f3a74';
        ctx.fillRect(0, 0, 512, 256);

        ctx.fillStyle = '#ffffff';
        ctx.font = 'bold 24px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('LM386 AUDIO POWER AMPLIFIER', 256, 36);

        ctx.font = 'bold 20px monospace';
        ctx.fillText('IN', 42, 70);
        ctx.fillText('GND', 42, 130);
        ctx.fillText('VCC', 42, 190);

        ctx.fillText('SPK+', 460, 95);
        ctx.fillText('SPK−', 460, 165);

        ctx.font = '16px monospace';
        ctx.fillStyle = '#a6b8d0';
        ctx.fillText('GAIN: 200X · VOL ADJ', 256, 230);

        var tex = new T.CanvasTexture(c);
        var silkMat = new T.MeshStandardMaterial({ map: tex, roughness: 0.45 });
        var silkMesh = new T.Mesh(new T.PlaneGeometry(84, 54), silkMat);
        silkMesh.rotation.x = -Math.PI / 2;
        silkMesh.position.set(0, 1.62, 0);
        g.add(silkMesh);
      }
    }

    // 1. LM386 DIP-8 Ses Güç Entegresi
    var icGroup = buildOpAmpDIP8(P, T, 'LM386');
    icGroup.scale.set(0.65, 0.65, 0.65);
    icGroup.position.set(-6, 1.6, 2);
    g.add(icGroup);

    // 2. Döner Potansiyometre ve Tırtıklı Metal Ayar Topuzu (Volume Control)
    var potBase = new T.Mesh(new T.BoxGeometry(10, 8, 9.5), mats.silverMetal);
    potBase.position.set(16, 5.6, -15);
    g.add(potBase);

    var knob = createKnurledKnob(T, mats, 6.5, 9.0, true);
    knob.position.set(16, 9.6, -15);
    g.add(knob);

    // 3. 3.5mm Stereo Ses Giriş Jakı Yuvası
    var jack = createAudioJack35mm(T, mats);
    jack.position.set(-28, 1.6, -14);
    jack.rotation.y = Math.PI;
    g.add(jack);

    // 4. Hoparlör Çıkışı İçin Vidalı Klemens (2-pin Speaker Terminal)
    var terminal = createScrewTerminal(T, 2, mats, mats.termGreen || mats.termBlue);
    terminal.position.set(34, 1.6, 5);
    terminal.rotation.y = Math.PI / 2;
    g.add(terminal);

    // 5. Büyük Elektrolitik Filtre Kondansatörü (1000µF / 220µF Metal Can with Negative Stripe)
    var capGeom = new T.CylinderGeometry(5.2, 5.2, 13.5, 20);
    var cap = new T.Mesh(capGeom, mats.darkRubber);
    cap.position.set(-18, 8.35, 14);
    g.add(cap);

    // Kondansatör eksi şeridi
    var stripeGeom = new T.CylinderGeometry(5.22, 5.22, 13.5, 8, 1, false, 0, Math.PI / 3);
    var stripe = new T.Mesh(stripeGeom, mats.silverMetal);
    stripe.position.set(-18, 8.35, 14);
    g.add(stripe);

    // Kondansatör üst alüminyum güvenlik çentiği (Vent)
    var vent = new T.Mesh(new T.CircleGeometry(4.8, 16), mats.aluminumAlloy);
    vent.rotation.x = -Math.PI / 2;
    vent.position.set(-18, 15.15, 14);
    g.add(vent);

    // Kazanç By-pass Kondansatörü (10µF)
    var smallCap = new T.Mesh(new T.CylinderGeometry(2.5, 2.5, 6.5, 16), mats.darkRubber);
    smallCap.position.set(4, 4.85, 16);
    g.add(smallCap);

    // Seramik Gürültü Filtre Kondansatörleri (104 Sarı Mercimek)
    [-8, 10].forEach(function (cx) {
      var disc = new T.Mesh(new T.CylinderGeometry(2.2, 2.2, 1.2, 12), mats.trimmerYellow);
      disc.rotation.x = Math.PI / 2;
      disc.position.set(cx, 4.2, 16);
      g.add(disc);
    });

    // 6. Güç Gösterge LED'i (Yeşil) ve Direnç
    var led = createIndicatorLED(T, 0x22c55e, true, mats);
    led.position.set(-34, 1.6, 18);
    g.add(led);

    // Besleme ve Giriş Pin Başlığı
    var pwrHeader = createPinHeader(T, 3, 2.54, mats, false, 6);
    pwrHeader.rotation.y = Math.PI / 2;
    pwrHeader.position.set(-38, 1.6, 0);
    g.add(pwrHeader);

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- PAM8403 Mini Dijital Stereo Amfi Modülü (2x3W Class-D Mini Digital Amplifier) ---
  function buildPAM8403(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 100, H = 70;

    // Kırmızı Kompakt Çift Taraflı PCB
    var pcb = createPCB(T, 72, 52, 1.6, mats.pcbRed);
    g.add(pcb);
    addMountingHoles(T, g, 72, 52, 3.5, 1.2, mats.tinPad);

    // Silkscreen
    if (typeof document !== 'undefined') {
      var c = document.createElement('canvas');
      c.width = 512; c.height = 256;
      var ctx = c.getContext('2d');
      if (ctx) {
        ctx.fillStyle = '#8f1616'; // Deep red
        ctx.fillRect(0, 0, 512, 256);

        ctx.fillStyle = '#ffffff';
        ctx.font = 'bold 26px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('PAM8403 MINI 5V STEREO AMP', 256, 36);

        ctx.font = 'bold 20px monospace';
        ctx.fillText('L-IN', 45, 68);
        ctx.fillText('GND', 45, 130);
        ctx.fillText('R-IN', 45, 192);

        ctx.fillText('5V', 256, 60);

        ctx.fillText('L+', 460, 68);
        ctx.fillText('L−', 460, 108);
        ctx.fillText('R+', 460, 158);
        ctx.fillText('R−', 460, 198);

        ctx.font = '16px monospace';
        ctx.fillStyle = '#ffcccc';
        ctx.fillText('CLASS-D 2x3W HIGH EFFICIENCY', 256, 230);

        var tex = new T.CanvasTexture(c);
        var silkMat = new T.MeshStandardMaterial({ map: tex, roughness: 0.45 });
        var silkMesh = new T.Mesh(new T.PlaneGeometry(70, 50), silkMat);
        silkMesh.rotation.x = -Math.PI / 2;
        silkMesh.position.set(0, 1.62, 0);
        g.add(silkMesh);
      }
    }

    // 1. Döner Potansiyometre ve Tırtıklı Plastik/Metal Ayar Topuzu (Power Switch + Volume)
    var potBase = new T.Mesh(new T.BoxGeometry(11, 8.5, 9.5), mats.silverMetal);
    potBase.position.set(0, 5.85, -13);
    g.add(potBase);

    var knob = createKnurledKnob(T, mats, 6.2, 8.5, false);
    knob.position.set(0, 10.1, -13);
    g.add(knob);

    // 2. 3.5mm Stereo Ses Giriş Jakı Yuvası
    var jack = createAudioJack35mm(T, mats);
    jack.position.set(-22, 1.6, -11);
    jack.rotation.y = Math.PI;
    g.add(jack);

    // 3. PAM8403 SOP-16 Dijital Amfi Çipi (Entegre Soğutucu Metal Termal Tabanlı)
    var icBase = new T.Mesh(new T.BoxGeometry(10.5, 2.2, 6.2), mats.icBlack);
    icBase.position.set(0, 2.7, 8);
    icBase.castShadow = true;
    g.add(icBase);

    // Çip üzerindeki laser etiket
    if (typeof document !== 'undefined') {
      var icCanvas = document.createElement('canvas');
      icCanvas.width = 128; icCanvas.height = 64;
      var icCtx = icCanvas.getContext('2d');
      if (icCtx) {
        icCtx.fillStyle = '#1c1c1f';
        icCtx.fillRect(0, 0, 128, 64);
        icCtx.fillStyle = '#d5dbe4';
        icCtx.font = 'bold 22px monospace';
        icCtx.textAlign = 'center';
        icCtx.fillText('PAM8403', 64, 28);
        icCtx.font = '16px monospace';
        icCtx.fillText('D7812', 64, 50);

        var icTex = new T.CanvasTexture(icCanvas);
        var icTopMat = new T.MeshStandardMaterial({ map: icTex, roughness: 0.5 });
        var icTop = new T.Mesh(new T.PlaneGeometry(9.8, 5.6), icTopMat);
        icTop.rotation.x = -Math.PI / 2;
        icTop.position.set(0, 3.82, 8);
        g.add(icTop);
      }
    }

    // 16 Adet Martı Kanadı (Gull-Wing) Lehim Bacakları
    for (var p = 0; p < 8; p++) {
      var px = -4.2 + p * 1.2;
      // Üst bacak sırası
      var leg1 = new T.Mesh(new T.BoxGeometry(0.5, 0.4, 1.6), mats.silverMetal);
      leg1.position.set(px, 1.8, 4.3);
      g.add(leg1);
      // Alt bacak sırası
      var leg2 = new T.Mesh(new T.BoxGeometry(0.5, 0.4, 1.6), mats.silverMetal);
      leg2.position.set(px, 1.8, 11.7);
      g.add(leg2);
    }

    // 4. Hoparlör Bağlantıları İçin Vidalı Klemensler veya Lehim Pedleri (Sol & Sağ Hoparlör)
    var termL = createScrewTerminal(T, 2, mats, mats.termBlue);
    termL.scale.set(0.7, 0.8, 0.8);
    termL.position.set(28, 1.6, -4);
    termL.rotation.y = Math.PI / 2;
    g.add(termL);

    var termR = createScrewTerminal(T, 2, mats, mats.termBlue);
    termR.scale.set(0.7, 0.8, 0.8);
    termR.position.set(28, 1.6, 14);
    termR.rotation.y = Math.PI / 2;
    g.add(termR);

    // 5. Filtre ve Besleme Elektrolitik Kondansatörleri (470µF / 16V)
    var pwrCap = new T.Mesh(new T.CylinderGeometry(3.8, 3.8, 9.0, 16), mats.darkRubber);
    pwrCap.position.set(-18, 6.1, 10);
    g.add(pwrCap);

    var pwrVent = new T.Mesh(new T.CircleGeometry(3.5, 14), mats.aluminumAlloy);
    pwrVent.rotation.x = -Math.PI / 2;
    pwrVent.position.set(-18, 10.62, 10);
    g.add(pwrVent);

    // SMD LC filtre bobinleri / kondansatörleri
    [-8, 8].forEach(function (fx) {
      var smdInductor = new T.Mesh(new T.BoxGeometry(3.5, 2.0, 3.5), mats.scopeGrey);
      smdInductor.position.set(fx, 2.6, 18);
      g.add(smdInductor);
    });

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  // --- DIP-8 Çift Op-Amp ve Karşılaştırıcı Entegreleri (LM358, TL072, MCP6002, LM741, LM393) ---
  // Gerçekçi DIP-8 soket, mat siyah epoksi gövde, lazer parça numarası baskısı, pin 1 çentiği ve kademeli bacaklar
  function buildOpAmpDIP8(P, THREE, chipName) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 80, H = 60;
    var label = chipName || 'LM358';

    var socketW = 34.0;
    var socketH = 4.2;
    var socketD = 18.0;

    // 1. Hassas DIP-8 Soket Gövdesi (Orta Köprü Çukuru ile)
    var socketFrame = new T.Mesh(new T.BoxGeometry(socketW, socketH, socketD), mats.pinHeaderBlack || mats.darkRubber);
    socketFrame.position.y = socketH / 2;
    socketFrame.castShadow = true;
    g.add(socketFrame);

    // Soket orta boşluk oluğu
    var socketGroove = new T.Mesh(new T.BoxGeometry(socketW - 8, socketH * 0.45, 8.5), mats.darkRubber);
    socketGroove.position.y = socketH * 0.8;
    g.add(socketGroove);

    // Soket Pin 1 Yarım Ay Çentiği
    var sockNotch = new T.Mesh(new T.CylinderGeometry(1.8, 1.8, socketH + 0.1, 16, 1, false, 0, Math.PI), mats.scopeGrey);
    sockNotch.rotation.z = Math.PI / 2;
    sockNotch.position.set(-socketW / 2 + 0.5, socketH / 2, 0);
    g.add(sockNotch);

    // Soket pin yuvaları (8 adet kontak yarığı)
    for (var sp = 0; sp < 4; sp++) {
      var spx = -socketW / 2 + 5.0 + sp * 7.62;
      [-socketD / 2 + 2.5, socketD / 2 - 2.5].forEach(function (spz) {
        var contactHole = new T.Mesh(new T.BoxGeometry(1.6, 0.4, 2.2), mats.silverMetal);
        contactHole.position.set(spx, socketH + 0.05, spz);
        g.add(contactHole);
      });
    }

    // 2. DIP-8 Entegre Devre Gövdesi (Molded Epoxy Body)
    var icW = 30.0;
    var icH = 6.2;
    var icD = 14.0;
    var icY = socketH + icH / 2;

    var icBody = new T.Mesh(new T.BoxGeometry(icW, icH, icD), mats.icBlack);
    icBody.position.y = icY;
    icBody.castShadow = true;
    g.add(icBody);

    // Pin 1 Yarım Ay Çentiği (IC End Notch)
    var notch = new T.Mesh(new T.CylinderGeometry(1.8, 1.8, icH * 0.9, 16, 1, false, 0, Math.PI), mats.darkRubber);
    notch.rotation.z = Math.PI / 2;
    notch.position.set(-icW / 2 + 0.1, icY, 0);
    g.add(notch);

    // Pin 1 İndikatör Noktası (Dot Indent)
    var dot = new T.Mesh(new T.CylinderGeometry(0.8, 0.8, 0.4, 16), mats.darkRubber);
    dot.position.set(-icW / 2 + 3.8, icY + icH / 2 + 0.05, icD / 2 - 3.2);
    g.add(dot);

    // Lazer Kazıma Parça Numarası Baskısı (Laser Etched IC Markings)
    if (typeof document !== 'undefined') {
      var c = document.createElement('canvas');
      c.width = 256; c.height = 128;
      var ctx = c.getContext('2d');
      if (ctx) {
        ctx.fillStyle = '#18191c';
        ctx.fillRect(0, 0, 256, 128);

        // ST / TI Marka Logosu & Kodu
        var isTI = label.indexOf('TL') >= 0 || label.indexOf('741') >= 0 || label.indexOf('393') >= 0;
        ctx.fillStyle = '#cfd7e3';
        ctx.textAlign = 'left';
        ctx.font = 'bold 22px sans-serif';
        ctx.fillText(isTI ? 'Ti' : 'ST', 24, 34);

        // Çip Adı
        ctx.fillStyle = '#f0f4fa';
        ctx.font = 'bold 36px monospace';
        ctx.textAlign = 'center';
        ctx.fillText(label, 128, 68);

        // Üretim Lot Kodu & RoHS
        ctx.font = '18px monospace';
        ctx.fillStyle = '#8e98a6';
        ctx.fillText('2304TG · e3', 128, 102);

        var tex = new T.CanvasTexture(c);
        var labelMat = new T.MeshStandardMaterial({ map: tex, roughness: 0.55 });
        var labelMesh = new T.Mesh(new T.PlaneGeometry(icW * 0.85, icD * 0.75), labelMat);
        labelMesh.rotation.x = -Math.PI / 2;
        labelMesh.position.set(0, icY + icH / 2 + 0.06, 0);
        g.add(labelMesh);
      }
    }

    // 3. Kademeli Stamped DIP-8 Bacakları (8 Adet Bükülmüş Lehim Bacağı)
    for (var i = 0; i < 4; i++) {
      var px = -icW / 2 + 4.5 + i * 7.0;

      // Sol Pin Sırası (Gövdeden çıkıp sokete ve PCB'ye inen bacak)
      var leg1Horiz = new T.Mesh(new T.BoxGeometry(1.2, 0.5, 2.2), mats.silverMetal);
      leg1Horiz.position.set(px, icY, -icD / 2 - 1.0);
      g.add(leg1Horiz);

      var leg1Vert = new T.Mesh(new T.BoxGeometry(1.0, icH + socketH, 0.5), mats.silverMetal);
      leg1Vert.position.set(px, (icH + socketH) / 2, -icD / 2 - 2.0);
      g.add(leg1Vert);

      // Sağ Pin Sırası
      var leg2Horiz = new T.Mesh(new T.BoxGeometry(1.2, 0.5, 2.2), mats.silverMetal);
      leg2Horiz.position.set(px, icY, icD / 2 + 1.0);
      g.add(leg2Horiz);

      var leg2Vert = new T.Mesh(new T.BoxGeometry(1.0, icH + socketH, 0.5), mats.silverMetal);
      leg2Vert.position.set(px, (icH + socketH) / 2, icD / 2 + 2.0);
      g.add(leg2Vert);
    }

    bindPinHelper(g, P, W, H, 0);
    g.update = function () {};
    g.group = g;
    return g;
  }

  /* =========================================================================
   * 3. TEST VE ÖLÇÜ ALETLERİ
   * ========================================================================= */

  // --- Voltmetre ve Ampermetre (Dijital Multimetre Gövdesi ve LCD) ---
  function buildMultimeter(P, THREE, isAmperemeter) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 70, H = 90;

    // Multimetre kauçuk dış koruma kılıfı (Volt: Sarı, Amper: Turuncu)
    var holsterMat = isAmperemeter ? mats.meterOrange : mats.meterYellow;
    var holster = new T.Mesh(new T.BoxGeometry(64, 18, 80), holsterMat);
    holster.position.y = 9;
    g.add(holster);

    // İç koyu gri cihaz gövdesi
    var innerCase = new T.Mesh(new T.BoxGeometry(58, 19, 74), mats.darkRubber);
    innerCase.position.y = 9.2;
    g.add(innerCase);

    // Büyük siyah kademeli döner seçici komütatör anahtarı
    var dial = new T.Mesh(new T.CylinderGeometry(11, 12, 5, 24), mats.darkRubber);
    dial.position.set(0, 19, 8);
    var dialIndicator = new T.Mesh(new T.BoxGeometry(2, 5.2, 7), mats.whitePlastic);
    dialIndicator.position.set(0, 19, 4);
    g.add(dial);
    g.add(dialIndicator);

    // Kırmızı ve Siyah banana prob giriş jakları
    var jackRed = new T.Mesh(new T.CylinderGeometry(3.5, 3.5, 4, 16), mats.wireRed);
    jackRed.position.set(-15, 17, 30);
    var jackBlack = new T.Mesh(new T.CylinderGeometry(3.5, 3.5, 4, 16), mats.wireBlack);
    jackBlack.position.set(15, 17, 30);
    g.add(jackRed);
    g.add(jackBlack);

    // Jak delikleri
    var holeGeom = new T.CylinderGeometry(1.8, 1.8, 5, 16);
    var h1 = new T.Mesh(holeGeom, mats.silverMetal);
    h1.position.set(-15, 17.5, 30);
    var h2 = new T.Mesh(holeGeom, mats.silverMetal);
    h2.position.set(15, 17.5, 30);
    g.add(h1);
    g.add(h2);

    // Dışarıya uzanan kırmızı ve siyah prob kabloları
    var leadRed = new T.Mesh(new T.CylinderGeometry(1.2, 1.2, 16, 12), mats.wireRed);
    leadRed.rotation.x = Math.PI / 2;
    leadRed.position.set(-15, 12, 38);
    var leadBlack = new T.Mesh(new T.CylinderGeometry(1.2, 1.2, 16, 12), mats.wireBlack);
    leadBlack.rotation.x = Math.PI / 2;
    leadBlack.position.set(15, 12, 38);
    g.add(leadRed);
    g.add(leadBlack);

    // Yüksek kontrastlı canlı LCD Ekran
    var canvas = makeCanvas(256, 128);
    var ctx = canvas.getContext('2d');
    var texture = new T.CanvasTexture(canvas);
    texture.minFilter = T.LinearFilter;

    var screenMat = new T.MeshBasicMaterial({ map: texture });
    var screenMesh = new T.Mesh(new T.PlaneGeometry(50, 24), screenMat);
    screenMesh.rotation.x = -Math.PI / 2;
    screenMesh.position.set(0, 19.1, -22);
    g.add(screenMesh);

    // Şeffaf LCD koruma camı
    var glass = new T.Mesh(new T.BoxGeometry(52, 1, 26), new T.MeshStandardMaterial({
      color: 0xffffff,
      roughness: 0.1,
      metalness: 0.1,
      transparent: true,
      opacity: 0.25
    }));
    glass.position.set(0, 19.3, -22);
    g.add(glass);

    bindPinHelper(g, P, W, H, 0);

    var lastVal = null;
    var lastUpdate = 0;

    g.update = function (part, T_inst, dt) {
      lastUpdate += (dt || 0.016);
      if (lastUpdate < 0.05) return;
      lastUpdate = 0;

      var valStr = '0.000';
      var unitStr = isAmperemeter ? 'mA DC' : 'V DC';

      if (isAmperemeter) {
        var current = (part._is && part._is[0] != null) ? part._is[0] : 0;
        if (Math.abs(current) < 1) {
          valStr = (current * 1000).toFixed(1);
          unitStr = 'mA DC';
        } else {
          valStr = current.toFixed(3);
          unitStr = 'A DC';
        }
      } else {
        var v = (part._vs && part._vs[0] != null && part._vs[1] != null) ? (part._vs[0] - part._vs[1]) : 0;
        valStr = (Math.abs(v) < 10) ? v.toFixed(3) : v.toFixed(2);
      }

      if (valStr === lastVal) return;
      lastVal = valStr;

      // LCD Ekranını yeniden çiz
      ctx.fillStyle = '#bfcab0'; // Klasik yeşilimsi gri LCD arka planı
      ctx.fillRect(0, 0, 256, 128);

      // Üst semboller (AUTO, Pil simgesi)
      ctx.fillStyle = '#222222';
      ctx.font = 'bold 16px monospace';
      ctx.fillText('AUTO', 16, 26);
      ctx.fillText('HOLD', 80, 26);
      ctx.fillText('[■+]', 210, 26);

      // Ana 7 segment / dijital gösterge değeri
      ctx.font = 'bold 54px monospace';
      ctx.textAlign = 'right';
      ctx.fillText(valStr, 240, 84);

      // Birim yazısı
      ctx.font = 'bold 22px monospace';
      ctx.textAlign = 'right';
      ctx.fillText(unitStr, 240, 116);
      ctx.textAlign = 'left';

      texture.needsUpdate = true;
    };

    g.group = g;
    return g;
  }

  // --- Osiloskop (2 Kanallı Laboratuvar Tipi Masaüstü Ünitesi) ---
  function buildOsiloskop(P, THREE) {
    var T = THREE || window.THREE;
    var mats = getMats(T);
    var g = new T.Group();
    var W = 160, H = 120;

    // Masaüstü cihaz kasası (Gri endüstriyel boyalı sac kasa)
    var chassis = new T.Mesh(new T.BoxGeometry(152, 40, 110), mats.scopeGrey);
    chassis.position.y = 20;
    g.add(chassis);

    // Üst katlanabilir taşıma kolu
    var handle = new T.Mesh(new T.BoxGeometry(80, 5, 8), mats.darkRubber);
    handle.position.set(0, 42, 0);
    g.add(handle);

    // Ön panel çerçevesi (Bezel)
    var bezel = new T.Mesh(new T.BoxGeometry(148, 2, 106), mats.scopeBezel);
    bezel.position.set(0, 40.5, 0);
    g.add(bezel);

    // Renkli TFT Osiloskop Ekranı (Canlı Canvas Dokusu)
    var canvas = makeCanvas(320, 200);
    var ctx = canvas.getContext('2d');
    var texture = new T.CanvasTexture(canvas);
    texture.minFilter = T.LinearFilter;

    var screenMesh = new T.Mesh(new T.PlaneGeometry(94, 64), new T.MeshBasicMaterial({ map: texture }));
    screenMesh.rotation.x = -Math.PI / 2;
    screenMesh.position.set(-22, 41.7, -12);
    g.add(screenMesh);

    // Sağ taraftaki kontrol paneli ve ayar düğmeleri
    // Büyük Time/Div düğmesi
    var knobTime = new T.Mesh(new T.CylinderGeometry(5.5, 6, 8, 24), mats.silverMetal);
    knobTime.position.set(48, 44, -28);
    g.add(knobTime);

    // CH1 Volts/Div düğmesi (Sarı)
    var knobCH1 = new T.Mesh(new T.CylinderGeometry(4.5, 5, 7, 24), new T.MeshStandardMaterial({ color: 0xeab308 }));
    knobCH1.position.set(48, 44, -10);
    g.add(knobCH1);

    // CH2 Volts/Div düğmesi (Camgöbeği)
    var knobCH2 = new T.Mesh(new T.CylinderGeometry(4.5, 5, 7, 24), new T.MeshStandardMaterial({ color: 0x06b6d4 }));
    knobCH2.position.set(48, 44, 8);
    g.add(knobCH2);

    // Butonlar (RUN/STOP yeşil butonu, menü tuşları)
    var btnRun = new T.Mesh(new T.BoxGeometry(5, 3, 4), new T.MeshStandardMaterial({ color: 0x22c55e }));
    btnRun.position.set(48, 42, 24);
    g.add(btnRun);

    // 3 Adet metal krom BNC Prob Konnektörü (CH1, CH2, GND)
    function createBNC(ringColor) {
      var bg = new T.Group();
      var collar = new T.Mesh(new T.CylinderGeometry(4.5, 4.5, 6, 24), mats.chromeMetal);
      var innerPin = new T.Mesh(new T.CylinderGeometry(0.8, 0.8, 8, 12), mats.goldPad);
      var colorRing = new T.Mesh(new T.CylinderGeometry(4.8, 4.8, 1.5, 24), new T.MeshStandardMaterial({ color: ringColor }));
      colorRing.position.y = 1;
      bg.add(collar);
      bg.add(innerPin);
      bg.add(colorRing);
      return bg;
    }

    var bncCH1 = createBNC(0xeab308);
    bncCH1.position.set(-50, 42, 38);
    var bncCH2 = createBNC(0x06b6d4);
    bncCH2.position.set(0, 42, 38);
    var bncGND = createBNC(0x475569);
    bncGND.position.set(50, 42, 38);
    g.add(bncCH1);
    g.add(bncCH2);
    g.add(bncGND);

    // BNC çıkış kabloları
    [-50, 0, 50].forEach(function (x) {
      var wire = new T.Mesh(new T.CylinderGeometry(1.4, 1.4, 18, 12), mats.darkRubber);
      wire.rotation.x = Math.PI / 2;
      wire.position.set(x, 40, 48);
      g.add(wire);
    });

    bindPinHelper(g, P, W, H, 0);

    var lastRenderTime = 0;
    var simTime = 0;

    g.update = function (part, T_inst, dt) {
      lastRenderTime += (dt || 0.016);
      simTime += (dt || 0.016);
      if (lastRenderTime < 0.04) return;
      lastRenderTime = 0;

      // Osiloskop Ekranını Çiz
      ctx.fillStyle = '#06110c'; // Koyu fosfor yeşili / gece siyahı arka plan
      ctx.fillRect(0, 0, 320, 200);

      // Izgara (Reticle Grid) 10 x 8 bölme
      ctx.strokeStyle = '#153e28';
      ctx.lineWidth = 1;
      for (var i = 1; i < 10; i++) {
        var gx = (i * 320) / 10;
        ctx.beginPath();
        ctx.moveTo(gx, 0);
        ctx.lineTo(gx, 200);
        ctx.stroke();
      }
      for (var j = 1; j < 8; j++) {
        var gy = (j * 200) / 8;
        ctx.beginPath();
        ctx.moveTo(0, gy);
        ctx.lineTo(320, gy);
        ctx.stroke();
      }

      // Merkez eksenler (Daha belirgin noktalı çizgiler)
      ctx.strokeStyle = '#226340';
      ctx.beginPath();
      ctx.moveTo(160, 0);
      ctx.lineTo(160, 200);
      ctx.moveTo(0, 100);
      ctx.lineTo(320, 100);
      ctx.stroke();

      // Canlı Dalga Şekillerini Çiz (CH1: Sarı, CH2: Camgöbeği)
      var buf = (part.st && part.st.buf) ? part.st.buf : [];
      var vdiv = (part.p && part.p.vdiv) ? part.p.vdiv : 2;
      var tdiv = (part.p && part.p.tdiv) ? part.p.tdiv : 0.005;

      if (buf.length > 1) {
        // Simülasyonun kaydettiği gerçek tampondan çiz
        [0, 1].forEach(function (ch) {
          ctx.strokeStyle = ch === 0 ? '#ffd21a' : '#38bdf8';
          ctx.lineWidth = 2;
          ctx.beginPath();
          buf.forEach(function (pt, idx) {
            var x = pt[0] * 320;
            var val = pt[1 + ch] || 0;
            var y = 100 - (val / vdiv) * 25;
            y = Math.max(4, Math.min(196, y));
            if (idx === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
          });
          ctx.stroke();
        });
      } else {
        // Canlı simülasyon sinyali veya sentetik sinüs dalgası
        var curV1 = (part.st && part.st.ch1 != null) ? part.st.ch1 : Math.sin(simTime * 8) * 3;
        var curV2 = Math.cos(simTime * 8) * 2;

        ctx.strokeStyle = '#ffd21a';
        ctx.lineWidth = 2;
        ctx.beginPath();
        for (var x1 = 0; x1 < 320; x1 += 3) {
          var y1 = 100 - (Math.sin(simTime * 10 + x1 * 0.05) * curV1 / vdiv) * 25;
          if (x1 === 0) ctx.moveTo(x1, y1);
          else ctx.lineTo(x1, y1);
        }
        ctx.stroke();

        ctx.strokeStyle = '#38bdf8';
        ctx.beginPath();
        for (var x2 = 0; x2 < 320; x2 += 3) {
          var y2 = 100 - (Math.cos(simTime * 10 + x2 * 0.05) * curV2 / vdiv) * 25;
          if (x2 === 0) ctx.moveTo(x2, y2);
          else ctx.lineTo(x2, y2);
        }
        ctx.stroke();
      }

      // OSD Metinleri (Durum, Zaman/bölme, Volt/bölme)
      ctx.fillStyle = '#22c55e';
      ctx.font = 'bold 12px monospace';
      ctx.fillText('RUN', 12, 18);

      ctx.fillStyle = '#ffd21a';
      ctx.fillText('CH1: ' + vdiv + 'V/d', 60, 18);

      ctx.fillStyle = '#38bdf8';
      ctx.fillText('CH2: ' + vdiv + 'V/d', 160, 18);

      ctx.fillStyle = '#cbd5e1';
      ctx.fillText('M: ' + (tdiv * 1000).toFixed(1) + 'ms', 245, 18);

      texture.needsUpdate = true;
    };

    g.group = g;
    return g;
  }

  /* =========================================================================
   * DEVRE3D MODELLERİNİ KAYDET
   * ========================================================================= */

  // 1. Mesafe, Hareket ve Çevre Sensörleri
  window.Devre3D.registerModel('hcsr04', buildHCSR04);
  window.Devre3D.registerModel('pir', buildPIR);
  window.Devre3D.registerModel('mq2', buildMQ2);
  window.Devre3D.registerModel('dht11', buildDHT11);
  window.Devre3D.registerModel('dht22', buildDHT22);
  window.Devre3D.registerModel('ds18b20', buildDS18B20);
  window.Devre3D.registerModel('bme280', function (P, T) { return buildBME280(P, T, false); });
  window.Devre3D.registerModel('bmp280-33', function (P, T) { return buildBME280(P, T, true); });
  window.Devre3D.registerModel('mpu6050', buildMPU6050);
  window.Devre3D.registerModel('ldr', buildLDR);
  window.Devre3D.registerModel('ldr-modul', buildLDRModul);
  window.Devre3D.registerModel('alev', buildAlev);
  window.Devre3D.registerModel('ses-modul', buildSesModul);
  window.Devre3D.registerModel('ir-engel', buildIREngel);
  window.Devre3D.registerModel('hall', buildHall);
  window.Devre3D.registerModel('ttp223', buildTTP223);
  window.Devre3D.registerModel('joystick', buildJoystick);
  window.Devre3D.registerModel('adxl335', buildADXL335);
  window.Devre3D.registerModel('toprak-nem', buildToprakNem);
  window.Devre3D.registerModel('su-seviye', buildSuSeviye);
  window.Devre3D.registerModel('gerilim-sensor', buildGerilimSensor);
  window.Devre3D.registerModel('lm35', function (P, T) { return buildLM35(P, T, false); });
  window.Devre3D.registerModel('tmp36', function (P, T) { return buildLM35(P, T, true); });
  window.Devre3D.registerModel('ntc', buildNTC);
  window.Devre3D.registerModel('max6675', buildMAX6675);
  window.Devre3D.registerModel('bh1750', buildBH1750);
  window.Devre3D.registerModel('yagmur', buildYagmur);

  // 2. Kuvvet, Akım ve Amplifikatörler
  window.Devre3D.registerModel('yuk-hucresi', buildYukHucresi);
  window.Devre3D.registerModel('strain-gauge', buildStrainGauge);
  window.Devre3D.registerModel('hx711', buildHX711);
  window.Devre3D.registerModel('ina219', buildINA219);
  window.Devre3D.registerModel('acs712-5', function (P, T) { return buildACS712(P, T, 5); });
  window.Devre3D.registerModel('acs712-20', function (P, T) { return buildACS712(P, T, 20); });
  window.Devre3D.registerModel('acs712-30', function (P, T) { return buildACS712(P, T, 30); });
  window.Devre3D.registerModel('ads1115', buildADS1115);
  window.Devre3D.registerModel('ad620', buildAD620);
  window.Devre3D.registerModel('max9814', buildMAX9814);
  window.Devre3D.registerModel('lm386', buildLM386);
  window.Devre3D.registerModel('pam8403', buildPAM8403);
  window.Devre3D.registerModel('lm358', function (P, T) { return buildOpAmpDIP8(P, T, 'LM358'); });
  window.Devre3D.registerModel('tl072', function (P, T) { return buildOpAmpDIP8(P, T, 'TL072'); });
  window.Devre3D.registerModel('mcp6002', function (P, T) { return buildOpAmpDIP8(P, T, 'MCP6002'); });
  window.Devre3D.registerModel('lm741', function (P, T) { return buildOpAmpDIP8(P, T, 'uA741'); });
  window.Devre3D.registerModel('lm393', function (P, T) { return buildOpAmpDIP8(P, T, 'LM393'); });

  // 3. Test ve Ölçü Aletleri
  window.Devre3D.registerModel('voltmetre', function (P, T) { return buildMultimeter(P, T, false); });
  window.Devre3D.registerModel('ampermetre', function (P, T) { return buildMultimeter(P, T, true); });
  window.Devre3D.registerModel('osiloskop', buildOsiloskop);

})();
