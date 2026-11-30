/* Devre 3D Simülatörü · Pasif ve Yarı İletken Parçalar
   Dirençler, Potansiyometreler, Trimpotlar, Kondansatörler, Bobinler,
   Diyotlar, Zenerler, Köprü Doğrultucular, Transistörler (TO-92, TO-220, SOT-23) ve Optokuplör (DIP-4)
*/
(function () {
  'use strict';

  const D = (typeof window !== 'undefined' && window.Devre) ? window.Devre : {};
  const D3 = (typeof window !== 'undefined') ? (window.Devre3D = window.Devre3D || {}) : {};
  D3.models = D3.models || {};
  D3.registerModel = D3.registerModel || function (type, builderFn) {
    D3.models[type] = builderFn;
  };

  // Safe reference to THREE
  const T3 = (typeof THREE !== 'undefined') ? THREE : (typeof window !== 'undefined' ? window.THREE : null);
  if (!T3) {
    console.warn('[Devre3D] THREE is not loaded yet. Models will be ready once THREE is initialized.');
  }

  /* ---------------- Renk Kodları ve Yardımcılar ---------------- */
  const IEC_COLORS = {
    siyah: 0x1b1b1b,
    kahverengi: 0x7b4a22,
    kırmızı: 0xc62a1f,
    turuncu: 0xec7a17,
    sarı: 0xf1cc1c,
    yeşil: 0x2e9a3c,
    mavi: 0x2b5fc9,
    mor: 0x8040b0,
    gri: 0x8d8d8d,
    beyaz: 0xf3f3f3,
    altın: 0xc9a227,
    gümüş: 0xbfc3c7
  };

  const CC = [
    ['siyah', '#1b1b1b'], ['kahverengi', '#7b4a22'], ['kırmızı', '#c62a1f'],
    ['turuncu', '#ec7a17'], ['sarı', '#f1cc1c'], ['yeşil', '#2e9a3c'],
    ['mavi', '#2b5fc9'], ['mor', '#8040b0'], ['gri', '#8d8d8d'], ['beyaz', '#f3f3f3']
  ];
  const GOLD = ['altın', '#c9a227'], SILV = ['gümüş', '#bfc3c7'];
  const TOLC = { 1: CC[1], 2: CC[2], 0.5: CC[5], 0.25: CC[6], 0.1: CC[7], 0.05: CC[8], 5: GOLD, 10: SILV };
  const TCC = { 100: CC[1], 50: CC[2], 15: CC[3], 25: CC[4], 10: CC[6], 5: CC[7], 1: CC[8] };

  function localBands(R, tol, nb, tc) {
    if (!nb || nb === 'oto') nb = (tol != null && tol <= 1) ? 5 : 4;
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

  function getBands(R, tol, nb, tc) {
    if (typeof window !== 'undefined' && window.Devre && typeof window.Devre.bands === 'function') {
      return window.Devre.bands(R, tol, nb, tc);
    }
    return localBands(R, tol, nb, tc);
  }

  function parseCapCode(c) {
    if (!c || isNaN(c)) return '104';
    const pf = c / 1e-12;
    if (pf < 100) return (Math.round(pf * 10) / 10).toString();
    const e = Math.floor(Math.log10(pf)) - 1;
    return String(Math.round(pf / Math.pow(10, e))).slice(0, 2) + e;
  }

  /* ---------------- Paylaşımlı Materyal Oluşturucu ---------------- */
  let _materials = null;
  function getSharedMaterials() {
    if (_materials) return _materials;
    const T = T3 || (typeof window !== 'undefined' ? window.THREE : null);
    if (!T) return {};

    _materials = {
      leads: new T.MeshStandardMaterial({ color: 0xd6d9dc, metalness: 0.9, roughness: 0.22 }),
      copper: new T.MeshStandardMaterial({ color: 0xbf5c28, metalness: 0.88, roughness: 0.25 }),
      brass: new T.MeshStandardMaterial({ color: 0xc89d3c, metalness: 0.85, roughness: 0.35 }),
      aluminum: new T.MeshStandardMaterial({ color: 0xcccccc, metalness: 0.85, roughness: 0.28 }),
      blackPlastic: new T.MeshStandardMaterial({ color: 0x181818, roughness: 0.65, metalness: 0.08 }),
      darkEpoxy: new T.MeshStandardMaterial({ color: 0x222222, roughness: 0.55, metalness: 0.1 }),
      resistorBeige: new T.MeshStandardMaterial({ color: 0xd8c18e, roughness: 0.72, metalness: 0.05 }),
      resistorBlue: new T.MeshStandardMaterial({ color: 0x3d7cb8, roughness: 0.6, metalness: 0.08 }),
      resistorWhite: new T.MeshStandardMaterial({ color: 0xe8e4dc, roughness: 0.9, metalness: 0.02 }),
      charredDmg: new T.MeshStandardMaterial({ color: 0x16120e, roughness: 0.95, metalness: 0.05 }),
      ceramicOrange: new T.MeshStandardMaterial({ color: 0xcd7d2b, roughness: 0.72, metalness: 0.05 }),
      filmYellow: new T.MeshStandardMaterial({ color: 0xd8b528, roughness: 0.45, metalness: 0.1 }),
      tantalAmber: new T.MeshStandardMaterial({ color: 0xd59b1e, roughness: 0.4, metalness: 0.08 }),
      trimpotBlue: new T.MeshStandardMaterial({ color: 0x1e50a2, roughness: 0.45, metalness: 0.08 }),
      elkoBlue: new T.MeshStandardMaterial({ color: 0x1e3e70, roughness: 0.5, metalness: 0.1 }),
      ferriteDark: new T.MeshStandardMaterial({ color: 0x242424, roughness: 0.75, metalness: 0.2 }),
      glassDO35: new T.MeshStandardMaterial({
        color: 0xeb7c28,
        transparent: true,
        opacity: 0.78,
        roughness: 0.15,
        metalness: 0.15
      }),
      cathodeBandBlack: new T.MeshStandardMaterial({ color: 0x111111, roughness: 0.5, metalness: 0.1 }),
      cathodeBandSilver: new T.MeshStandardMaterial({ color: 0xd0d4d8, roughness: 0.35, metalness: 0.7 })
    };
    return _materials;
  }

  /* ---------------- Doku Oluşturucular ---------------- */
  const _textureCache = {};
  function makeCanvasTexture(key, drawFn, width, height) {
    if (typeof document === 'undefined') return null;
    if (_textureCache[key]) return _textureCache[key];

    const w = width || 256;
    const h = height || 128;
    const canvas = document.createElement('canvas');
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext('2d');
    drawFn(ctx, w, h);

    const T = T3 || window.THREE;
    const texture = new T.CanvasTexture(canvas);
    texture.needsUpdate = true;
    _textureCache[key] = texture;
    return texture;
  }

  function getLaserMarkTexture(text, sub, bg) {
    const key = 'txt_' + text + '_' + (sub || '') + '_' + (bg || '');
    return makeCanvasTexture(key, (ctx, w, h) => {
      ctx.fillStyle = bg || '#1b1b1b';
      ctx.fillRect(0, 0, w, h);
      ctx.fillStyle = '#f0f0f0';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.font = 'bold 36px Arial, sans-serif';
      ctx.fillText(text, w / 2, sub ? h * 0.4 : h / 2);
      if (sub) {
        ctx.fillStyle = '#b0b0b0';
        ctx.font = '24px Arial, sans-serif';
        ctx.fillText(sub, w / 2, h * 0.75);
      }
    }, 256, 128);
  }

  function getCapacitorTexture(code, volt) {
    const key = 'cap_' + code + '_' + (volt || '');
    return makeCanvasTexture(key, (ctx, w, h) => {
      ctx.fillStyle = '#f5f5f5';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.font = 'bold 44px Arial, sans-serif';
      ctx.fillText(code, w / 2, volt ? h * 0.4 : h / 2);
      if (volt) {
        ctx.font = '28px Arial, sans-serif';
        ctx.fillText(volt, w / 2, h * 0.75);
      }
    }, 256, 128);
  }

  function getElkoSleeveTexture(val, volt) {
    const key = 'elko_' + val + '_' + volt;
    return makeCanvasTexture(key, (ctx, w, h) => {
      ctx.fillStyle = '#1e3e70';
      ctx.fillRect(0, 0, w, h);
      // Negatif şerit (sol 25%)
      ctx.fillStyle = '#d2d6db';
      ctx.fillRect(0, 0, w * 0.28, h);
      ctx.fillStyle = '#1e3e70';
      ctx.font = 'bold 42px Arial, sans-serif';
      ctx.textAlign = 'center';
      for (let y = 30; y < h; y += 45) {
        ctx.fillText('—', w * 0.14, y);
      }
      // Bilgi yazıları
      ctx.fillStyle = '#ffffff';
      ctx.textAlign = 'left';
      ctx.font = 'bold 28px Arial, sans-serif';
      ctx.fillText(val || '100µF', w * 0.35, h * 0.35);
      ctx.font = '22px Arial, sans-serif';
      ctx.fillText((volt || '25') + 'V  105°C', w * 0.35, h * 0.65);
    }, 256, 256);
  }

  /* ---------------- Tel Büküm Geometrisi Yardımcıları ---------------- */
  function createLeadWire(points, radius, material) {
    const T = T3 || window.THREE;
    const vectors = points.map(p => (p instanceof T.Vector3 ? p : new T.Vector3(p[0], p[1], p[2])));
    const curve = new T.CatmullRomCurve3(vectors, false, 'catmullrom', 0.2);
    const geometry = new T.TubeGeometry(curve, 18, radius || 0.45, 8, false);
    const mesh = new T.Mesh(geometry, material || getSharedMaterials().leads);
    mesh.castShadow = true;
    return mesh;
  }

  function createAxialLead(startX, startY, startZ, endX, endY, endZ, radius, material) {
    // Eksenel yatay hattan 90 derece PCB deliğine iniş
    const midX = endX * 0.95 + startX * 0.05;
    const points = [
      [startX, startY, startZ],
      [midX, startY, endZ],
      [endX, Math.max(0, startY - 2.5), endZ],
      [endX, endY, endZ]
    ];
    return createLeadWire(points, radius, material);
  }

  function createCrimpedLead(startX, startY, startZ, endX, endY, endZ, radius, material) {
    // Seramik kondansatör kıvrımı (stres giderici kink)
    const sign = startX <= endX ? 1 : -1;
    const points = [
      [startX, startY, startZ],
      [startX, 8, startZ],
      [startX + sign * 2.2, 5.2, startZ],
      [endX, 2.8, endZ],
      [endX, endY, endZ]
    ];
    return createLeadWire(points, radius, material);
  }

  function createStraightLead(startX, startY, startZ, endX, endY, endZ, radius, material) {
    const points = [
      [startX, startY, startZ],
      [endX, endY, endZ]
    ];
    return createLeadWire(points, radius, material);
  }

  /* ---------------- Temel Grup Standartlaştırma ---------------- */
  function initComponentGroup(P, type, w, h, pins) {
    const T = T3 || window.THREE;
    const group = new T.Group();
    group.name = type + '_' + (P.id || Math.floor(Math.random() * 10000));
    group.userData.type = type;
    group.userData.part = P;
    group.userData.width = w;
    group.userData.height = h;

    // Pin pozisyonları: merkez (w/2, h/2) referansına göre
    const pinVectors = pins.map(p => new T.Vector3(p.x - w / 2, 0, p.y - h / 2));
    group.userData.pins = pinVectors;

    group.getPinLocalPos = function (i) {
      if (this.userData.pins && this.userData.pins[i]) {
        return this.userData.pins[i].clone();
      }
      return new T.Vector3(0, 0, 0);
    };
    group.userData.getPinLocalPos = group.getPinLocalPos;

    group.getPinWorldPos = function (i, target) {
      target = target || new T.Vector3();
      const lp = this.getPinLocalPos(i);
      return target.copy(lp).applyMatrix4(this.matrixWorld);
    };
    group.userData.getPinWorldPos = group.getPinWorldPos;

    return group;
  }

  /* ======================================================================
     1. DİRENÇLER VE POTANSİYOMETRELER
     ====================================================================== */

  /**
   * Eksenel Direnç (`direnc`)
   * IEC 60062 renk bantları, flanşlı seramik kemik gövde, tünemiş eksenel bacaklar.
   */
  function buildResistor(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 50, h = 20;
    const pins = [{ x: 0, y: 10 }, { x: 50, y: 10 }];
    const group = initComponentGroup(P, 'direnc', w, h, pins);

    const isPowerResistor = (P.p && P.p.P >= 5);
    const bodyY = 5.0;

    if (isPowerResistor) {
      // 5W+ Taş/Seramik Güç Direnci (Beyaz blok)
      const stoneGeo = new T.BoxGeometry(28, 9, 9);
      const stoneMesh = new T.Mesh(stoneGeo, mats.resistorWhite);
      stoneMesh.position.set(0, bodyY, 0);
      stoneMesh.castShadow = true;
      group.add(stoneMesh);

      // Üst yazı
      const valStr = (D.si ? D.si(P.p?.R || 220, 'Ω') : (P.p?.R || 220) + 'Ω') + ' ' + (P.p?.P || 5) + 'W';
      const txt = getLaserMarkTexture(valStr, null, '#eae6df');
      if (txt) {
        const lblGeo = new T.PlaneGeometry(22, 6);
        const lblMat = new T.MeshBasicMaterial({ map: txt, transparent: true });
        const lblMesh = new T.Mesh(lblGeo, lblMat);
        lblMesh.rotation.x = -Math.PI / 2;
        lblMesh.position.set(0, bodyY + 4.52, 0);
        group.add(lblMesh);
      }

      // Kalın uç bacakları
      group.add(createAxialLead(-14, bodyY, 0, -25, 0, 0, 0.65, mats.leads));
      group.add(createAxialLead(14, bodyY, 0, 25, 0, 0, 0.65, mats.leads));
    } else {
      // Standart Eksenel Seramik Kemik Direnç (Flanşlı uçlar, silindirik gövde)
      const lathePts = [
        new T.Vector2(1.5, -8.0),
        new T.Vector2(2.4, -7.5),
        new T.Vector2(2.4, -6.5),
        new T.Vector2(2.05, -5.5),
        new T.Vector2(2.0, 0.0),
        new T.Vector2(2.05, 5.5),
        new T.Vector2(2.4, 6.5),
        new T.Vector2(2.4, 7.5),
        new T.Vector2(1.5, 8.0)
      ];
      const bodyGeo = new T.LatheGeometry(lathePts, 22);
      const bodyMesh = new T.Mesh(bodyGeo, mats.resistorBeige);
      bodyMesh.rotation.z = Math.PI / 2;
      bodyMesh.position.set(0, bodyY, 0);
      bodyMesh.castShadow = true;
      group.add(bodyMesh);
      group.userData.bodyMesh = bodyMesh;

      // Dinamik Renk Halkaları Grubu
      const bandsGroup = new T.Group();
      bandsGroup.position.set(0, bodyY, 0);
      group.add(bandsGroup);
      group.userData.bandsGroup = bandsGroup;

      function updateBands(part) {
        // Temizle
        while (bandsGroup.children.length > 0) {
          const c = bandsGroup.children.pop();
          if (c.geometry) c.geometry.dispose();
        }

        const r = part.p?.R || part.p?.r || 220;
        const tol = part.p?.tol != null ? +part.p.tol : 5;
        const nb = part.p?.nb;
        const tc = part.p?.tc;
        const bd = getBands(r, tol, nb, tc);
        const count = bd.b.length;

        // Gövde rengi: 4 bantta bej (karbon), 5-6 bantta metal film mavi
        if (part.st && part.st.dmg) {
          bodyMesh.material = mats.charredDmg;
        } else {
          bodyMesh.material = bd.nb === 4 ? mats.resistorBeige : mats.resistorBlue;
        }

        // Halka X pozisyonları
        let xs = [];
        if (count === 4) {
          xs = [-5.2, -2.4, 0.4, 5.4];
        } else if (count === 5) {
          xs = [-5.6, -3.2, -0.8, 1.6, 5.5];
        } else {
          xs = [-6.0, -3.8, -1.6, 0.6, 3.8, 6.0];
        }

        const ringGeo = new T.CylinderGeometry(2.14, 2.14, 1.15, 20, 1, true);
        ringGeo.rotateZ(Math.PI / 2);

        bd.b.forEach((item, idx) => {
          const colorHex = IEC_COLORS[item[0]] || (item[1] ? parseInt(item[1].replace('#', '0x')) : 0x111111);
          const isMetal = (item[0] === 'altın' || item[0] === 'gümüş');
          const ringMat = new T.MeshStandardMaterial({
            color: colorHex,
            roughness: isMetal ? 0.3 : 0.25,
            metalness: isMetal ? 0.8 : 0.1
          });
          const ringMesh = new T.Mesh(ringGeo, ringMat);
          ringMesh.position.set(xs[idx] || 0, 0, 0);
          bandsGroup.add(ringMesh);
        });
      }

      updateBands(P);
      group.userData.updateBands = updateBands;

      // İki eksenel gümüş teli (-25, 0) ve (+25, 0)
      group.add(createAxialLead(-8, bodyY, 0, -25, 0, 0, 0.45, mats.leads));
      group.add(createAxialLead(8, bodyY, 0, 25, 0, 0, 0.45, mats.leads));
    }

    group.update = function (part, simState) {
      if (group.userData.updateBands) {
        group.userData.updateBands(part);
      }
    };
    group.userData.update = group.update;

    return group;
  }

  /**
   * Döner Potansiyometre (`pot`)
   * Preslenmiş metal gövde, dişli pirinç bilezik, somun/pul, D-kesitli mil, 3 lehim pini.
   */
  function buildPotentiometer(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 60, h = 50;
    const pins = [{ x: 10, y: 50 }, { x: 30, y: 50 }, { x: 50, y: 50 }];
    const group = initComponentGroup(P, 'pot', w, h, pins);

    // Silindirik metal tencere kasa (16mm Alpha pot)
    const canGeo = new T.CylinderGeometry(11.5, 11.5, 8.5, 24);
    const canMesh = new T.Mesh(canGeo, mats.aluminum);
    canMesh.position.set(0, 8.0, 0);
    canMesh.castShadow = true;
    group.add(canMesh);

    // Dişli pirinç montaj bileziği (bushing)
    const bushGeo = new T.CylinderGeometry(4.2, 4.2, 7.5, 18);
    const bushMesh = new T.Mesh(bushGeo, mats.brass);
    bushMesh.position.set(0, 16.0, 0);
    group.add(bushMesh);

    // Pirinç altıgen somun
    const nutGeo = new T.CylinderGeometry(6.2, 6.2, 2.0, 6);
    const nutMesh = new T.Mesh(nutGeo, mats.brass);
    nutMesh.position.set(0, 14.5, 0);
    group.add(nutMesh);

    // Gümüş pul
    const washGeo = new T.CylinderGeometry(7.0, 7.0, 0.5, 18);
    const washMesh = new T.Mesh(washGeo, mats.aluminum);
    washMesh.position.set(0, 13.0, 0);
    group.add(washMesh);

    // Döner D-Şaft Grubu
    const shaftGroup = new T.Group();
    shaftGroup.position.set(0, 16.0, 0);

    // D kesitli mil profili
    const shaftShape = new T.Shape();
    const sr = 3.0;
    shaftShape.absarc(0, 0, sr, -Math.PI * 0.7, Math.PI * 0.7, false);
    shaftShape.closePath();
    const shaftExtrude = new T.ExtrudeGeometry(shaftShape, { depth: 15, bevelEnabled: true, bevelThickness: 0.4, bevelSize: 0.3 });
    shaftExtrude.rotateX(-Math.PI / 2);
    const shaftMesh = new T.Mesh(shaftExtrude, mats.aluminum);
    shaftMesh.castShadow = true;
    shaftGroup.add(shaftMesh);

    // Mil üstü siyah konum çentiği
    const indGeo = new T.BoxGeometry(0.8, 0.8, 4.5);
    const indMesh = new T.Mesh(indGeo, mats.blackPlastic);
    indMesh.position.set(0, 15.2, -0.5);
    shaftGroup.add(indMesh);

    group.add(shaftGroup);
    group.userData.shaftGroup = shaftGroup;

    // 3 Alt Bağlantı Pini (-20, 25), (0, 25), (20, 25)
    [-20, 0, 20].forEach((px, i) => {
      const pinPath = [
        [px * 0.45, 4.0, 0],
        [px * 0.75, 2.5, 14],
        [px, 0, 25]
      ];
      group.add(createLeadWire(pinPath, 0.55, mats.leads));
    });

    group.update = function (part) {
      const pos = (part.p && part.p.pos != null) ? part.p.pos : ((part.st && part.st.pos != null) ? part.st.pos : 50);
      // -135 ile +135 derece arası dönüş
      const angle = (-135 + pos * 2.7) * (Math.PI / 180);
      shaftGroup.rotation.y = -angle;
    };
    group.userData.update = group.update;

    group.update(P);
    return group;
  }

  /**
   * Çok Turlu Trimpot (`trimpot` - 3296W)
   * Mavi dikdörtgen kutu, pirinç ayar vidası, üçgen yerleşimli 3 bacak.
   */
  function buildTrimpot(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 60, h = 50;
    const pins = [{ x: 10, y: 50 }, { x: 30, y: 50 }, { x: 50, y: 50 }];
    const group = initComponentGroup(P, 'trimpot', w, h, pins);

    // Mavi plastik gövde
    const bodyGeo = new T.BoxGeometry(25, 19, 13);
    const bodyMesh = new T.Mesh(bodyGeo, mats.trimpotBlue);
    bodyMesh.position.set(0, 12.0, 0);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // Beyaz yazı etiketi
    const txt = getLaserMarkTexture('3296W', (D.si ? D.si(P.p?.R || 10000, 'Ω') : '10k'), '#1e50a2');
    if (txt) {
      const lblGeo = new T.PlaneGeometry(18, 9);
      const lblMat = new T.MeshBasicMaterial({ map: txt, transparent: true });
      const lblMesh = new T.Mesh(lblGeo, lblMat);
      lblMesh.position.set(0, 12.0, 6.55);
      group.add(lblMesh);
    }

    // Üstte pirinç ayar vidası
    const screwGroup = new T.Group();
    screwGroup.position.set(7.5, 21.6, 0);

    const screwHeadGeo = new T.CylinderGeometry(2.6, 2.6, 1.2, 16);
    const screwHead = new T.Mesh(screwHeadGeo, mats.brass);
    screwGroup.add(screwHead);

    // Düz tornavida yarığı
    const slotGeo = new T.BoxGeometry(4.2, 0.8, 0.75);
    const slotMesh = new T.Mesh(slotGeo, mats.darkEpoxy);
    slotMesh.position.set(0, 0.45, 0);
    screwGroup.add(slotMesh);

    group.add(screwGroup);
    group.userData.screwGroup = screwGroup;

    // 3 Alt Pin (-20, 25), (0, 25), (20, 25)
    [-20, 0, 20].forEach((px, i) => {
      const pts = [
        [px * 0.45, 2.5, (i === 1 ? -2.5 : 2.5)],
        [px, 0, 25]
      ];
      group.add(createLeadWire(pts, 0.45, mats.leads));
    });

    group.update = function (part) {
      const pos = (part.p && part.p.pos != null) ? part.p.pos : ((part.st && part.st.pos != null) ? part.st.pos : 50);
      screwGroup.rotation.y = (pos / 100) * Math.PI * 12;
    };
    group.userData.update = group.update;

    group.update(P);
    return group;
  }

  /* ======================================================================
     2. KONDANSATÖRLER VE BOBİNLER
     ====================================================================== */

  /**
   * Seramik Disk Kondansatör (`kond-seramik`)
   * Turuncu/hardal yuvarlak disk, 3 haneli kod ("104"), kıvrımlı bacaklar.
   */
  function buildCeramicCap(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 40, h = 40;
    const pins = [{ x: 10, y: 40 }, { x: 30, y: 40 }];
    const group = initComponentGroup(P, 'kond-seramik', w, h, pins);

    // Disk Gövde
    const discGeo = new T.CylinderGeometry(10.5, 10.5, 3.2, 24);
    discGeo.rotateX(Math.PI / 2);
    const isDmg = P.st && P.st.dmg;
    const discMesh = new T.Mesh(discGeo, isDmg ? mats.charredDmg : mats.ceramicOrange);
    discMesh.position.set(0, 16.5, 0);
    discMesh.castShadow = true;
    group.add(discMesh);
    group.userData.discMesh = discMesh;

    // Üzerindeki 3 haneli kod
    const code = parseCapCode(P.p?.C);
    const txt = getCapacitorTexture(code);
    if (txt) {
      const lblGeo = new T.PlaneGeometry(13, 8);
      const lblMat = new T.MeshBasicMaterial({ map: txt, transparent: true });
      const lblMesh = new T.Mesh(lblGeo, lblMat);
      lblMesh.position.set(0, 16.5, 1.65);
      group.add(lblMesh);
    }

    // İki kıvrımlı bacak (-10, 20) ve (+10, 20)
    group.add(createCrimpedLead(-5.5, 7.5, 0, -10, 0, 20, 0.42, mats.leads));
    group.add(createCrimpedLead(5.5, 7.5, 0, 10, 0, 20, 0.42, mats.leads));

    group.update = function (part) {
      if (part.st && part.st.dmg) {
        discMesh.material = mats.charredDmg;
      }
    };
    group.userData.update = group.update;

    return group;
  }

  /**
   * Film Kondansatör (`kond-film`)
   * Sarı kutu tipi MKT/MKP, baskılı kapasite/voltaj yazısı.
   */
  function buildFilmCap(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 40, h = 40;
    const pins = [{ x: 10, y: 40 }, { x: 30, y: 40 }];
    const group = initComponentGroup(P, 'kond-film', w, h, pins);

    // Epoksi kutu gövde
    const boxGeo = new T.BoxGeometry(24, 17, 13);
    const isDmg = P.st && P.st.dmg;
    const boxMesh = new T.Mesh(boxGeo, isDmg ? mats.charredDmg : mats.filmYellow);
    boxMesh.position.set(0, 10.5, 0);
    boxMesh.castShadow = true;
    group.add(boxMesh);
    group.userData.boxMesh = boxMesh;

    // Alt siyah sızdırmazlık tabanı
    const baseGeo = new T.BoxGeometry(23.5, 2.0, 12.5);
    const baseMesh = new T.Mesh(baseGeo, mats.blackPlastic);
    baseMesh.position.set(0, 2.2, 0);
    group.add(baseMesh);

    // Üst yazı
    const cStr = D.si ? D.si(P.p?.C || 470e-9, 'F') : '470nF';
    const vStr = (P.p?.V || 100) + 'V MKT';
    const txt = getCapacitorTexture(cStr, vStr);
    if (txt) {
      const lblGeo = new T.PlaneGeometry(19, 9);
      const lblMat = new T.MeshBasicMaterial({ map: txt, transparent: true });
      const lblMesh = new T.Mesh(lblGeo, lblMat);
      lblMesh.position.set(0, 11.5, 6.55);
      group.add(lblMesh);
    }

    // İki düz bacak (-10, 20) ve (+10, 20)
    group.add(createStraightLead(-8, 2.0, 0, -10, 0, 20, 0.45, mats.leads));
    group.add(createStraightLead(8, 2.0, 0, 10, 0, 20, 0.45, mats.leads));

    group.update = function (part) {
      if (part.st && part.st.dmg) {
        boxMesh.material = mats.charredDmg;
      }
    };
    group.userData.update = group.update;

    return group;
  }

  /**
   * Elektrolitik Kondansatör (`kond-elko`)
   * Koyu mavi/siyah kılıf, eksi kutup şeridi, gümüş patlama kanallı kubbe, patlama animasyonu.
   */
  function buildElkoCap(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 40, h = 60;
    const pins = [{ x: 10, y: 60 }, { x: 30, y: 60 }]; // [0]: +, [1]: -
    const group = initComponentGroup(P, 'kond-elko', w, h, pins);

    const radius = 9.5, height = 28;
    const canGroup = new T.Group();
    canGroup.position.set(0, 16.0, 0);
    group.add(canGroup);

    // Kılıf Dokulu Silindir
    const cStr = D.si ? D.si(P.p?.C || 100e-6, 'F') : '100µF';
    const vStr = (P.p?.V || 25);
    const sleeveTex = getElkoSleeveTexture(cStr, vStr);

    const cylGeo = new T.CylinderGeometry(radius, radius, height, 28, 1, true);
    const cylMat = sleeveTex
      ? new T.MeshStandardMaterial({ map: sleeveTex, roughness: 0.5, metalness: 0.1 })
      : mats.elkoBlue;
    const cylMesh = new T.Mesh(cylGeo, cylMat);
    cylMesh.rotation.y = Math.PI / 2; // Eksi şeridi +X tarafına hizala
    cylMesh.castShadow = true;
    canGroup.add(cylMesh);

    // Üst Alüminyum Kubbe
    const topGeo = new T.CylinderGeometry(radius * 0.98, radius, 1.5, 24);
    const topMesh = new T.Mesh(topGeo, mats.aluminum);
    topMesh.position.set(0, height / 2 + 0.6, 0);
    canGroup.add(topMesh);
    group.userData.topMesh = topMesh;

    // Üst "K" Havalandırma Çentiği (Vent Score)
    const ventLines = new T.Group();
    ventLines.position.set(0, height / 2 + 1.4, 0);
    const ventMat = new T.LineBasicMaterial({ color: 0x666666, linewidth: 2 });
    const score1 = new T.BufferGeometry().setFromPoints([new T.Vector3(-5, 0, 0), new T.Vector3(5, 0, 0)]);
    const score2 = new T.BufferGeometry().setFromPoints([new T.Vector3(0, 0, 0), new T.Vector3(3.5, 0, 3.5)]);
    const score3 = new T.BufferGeometry().setFromPoints([new T.Vector3(0, 0, 0), new T.Vector3(3.5, 0, -3.5)]);
    ventLines.add(new T.Line(score1, ventMat), new T.Line(score2, ventMat), new T.Line(score3, ventMat));
    canGroup.add(ventLines);
    group.userData.ventLines = ventLines;

    // Patlama Fluff Grubu (varsayılan gizli)
    const burstGroup = new T.Group();
    burstGroup.position.set(0, height / 2 + 1.0, 0);
    burstGroup.visible = false;
    const fluffMat = new T.MeshStandardMaterial({ color: 0xd9c298, roughness: 0.95 });
    for (let i = 0; i < 5; i++) {
      const puff = new T.Mesh(new T.SphereGeometry(3.5 + i * 0.6, 8, 8), fluffMat);
      puff.position.set((Math.random() - 0.5) * 4, 2 + i * 2, (Math.random() - 0.5) * 4);
      burstGroup.add(puff);
    }
    canGroup.add(burstGroup);
    group.userData.burstGroup = burstGroup;

    // Alt Kauçuk Tıpa
    const bungGeo = new T.CylinderGeometry(radius * 0.95, radius * 0.95, 2.5, 20);
    const bungMesh = new T.Mesh(bungGeo, mats.blackPlastic);
    bungMesh.position.set(0, -height / 2 - 1.0, 0);
    canGroup.add(bungMesh);

    // İki alt bacak: (+ bacak daha uzun): (-10, 30) ve (+10, 30)
    group.add(createStraightLead(-5.5, 2.0, 0, -10, 0, 30, 0.48, mats.leads));
    group.add(createStraightLead(5.5, 2.0, 0, 10, 0, 30, 0.48, mats.leads));

    group.update = function (part) {
      if (part.st && part.st.dmg === 'patladı') {
        burstGroup.visible = true;
        topMesh.position.y = height / 2 + 3.0;
        topMesh.rotation.z = 0.25;
        ventLines.visible = false;
      }
    };
    group.userData.update = group.update;

    group.update(P);
    return group;
  }

  /**
   * Tantal Kondansatör (`kond-tantal`)
   * Sarı/kehribar damla reçine gövde, (+) kutup işareti.
   */
  function buildTantalCap(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 40, h = 40;
    const pins = [{ x: 10, y: 40 }, { x: 30, y: 40 }];
    const group = initComponentGroup(P, 'kond-tantal', w, h, pins);

    // Damla Reçine Profili (Lathe)
    const pts = [
      new T.Vector2(0.5, 0),
      new T.Vector2(3.5, 2.5),
      new T.Vector2(6.2, 6.0),
      new T.Vector2(7.2, 11.0),
      new T.Vector2(6.5, 15.5),
      new T.Vector2(4.0, 18.5),
      new T.Vector2(0.2, 19.5)
    ];
    const dropGeo = new T.LatheGeometry(pts, 20);
    const isDmg = P.st && P.st.dmg;
    const dropMesh = new T.Mesh(dropGeo, isDmg ? mats.charredDmg : mats.tantalAmber);
    dropMesh.position.set(0, 4.0, 0);
    dropMesh.castShadow = true;
    group.add(dropMesh);
    group.userData.dropMesh = dropMesh;

    // (+) Polarite ve Değer Yazısı
    const cStr = D.si ? D.si(P.p?.C || 10e-6, 'F') : '10µF';
    const txt = getLaserMarkTexture('+ ' + cStr, (P.p?.V || 16) + 'V', '#df9a1b');
    if (txt) {
      const lblGeo = new T.PlaneGeometry(10, 6);
      const lblMat = new T.MeshBasicMaterial({ map: txt, transparent: true });
      const lblMesh = new T.Mesh(lblGeo, lblMat);
      lblMesh.position.set(0, 13.5, 6.2);
      group.add(lblMesh);
    }

    // İki bacak (-10, 20) ve (+10, 20)
    group.add(createStraightLead(-4, 4.0, 0, -10, 0, 20, 0.42, mats.leads));
    group.add(createStraightLead(4, 4.0, 0, 10, 0, 20, 0.42, mats.leads));

    group.update = function (part) {
      if (part.st && part.st.dmg) {
        dropMesh.material = mats.charredDmg;
      }
    };
    group.userData.update = group.update;

    return group;
  }

  /**
   * Süper Kondansatör (`kond-super`)
   * Ağır hizmet tipi çift düğme / mavi kutu EDLC süperkapasitör.
   */
  function buildSuperCap(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 40, h = 40;
    const pins = [{ x: 10, y: 40 }, { x: 30, y: 40 }];
    const group = initComponentGroup(P, 'kond-super', w, h, pins);

    // Geniş silindirik gövde
    const canGeo = new T.CylinderGeometry(13.0, 13.0, 11.5, 28);
    const canMesh = new T.Mesh(canGeo, mats.blackPlastic);
    canMesh.position.set(0, 9.0, 0);
    canMesh.castShadow = true;
    group.add(canMesh);

    // Metalik altın şerit halkası
    const ringGeo = new T.CylinderGeometry(13.1, 13.1, 3.0, 28, 1, true);
    const ringMesh = new T.Mesh(ringGeo, mats.brass);
    ringMesh.position.set(0, 9.0, 0);
    group.add(ringMesh);

    // Üst yazı
    const cVal = (P.p?.C || 1.0) + 'F ' + (P.p?.V || 5.5) + 'V';
    const txt = getLaserMarkTexture(cVal, 'SuperCap EDLC', '#1b1b1b');
    if (txt) {
      const lblGeo = new T.PlaneGeometry(18, 10);
      const lblMat = new T.MeshBasicMaterial({ map: txt, transparent: true });
      const lblMesh = new T.Mesh(lblGeo, lblMat);
      lblMesh.rotation.x = -Math.PI / 2;
      lblMesh.position.set(0, 14.8, 0);
      group.add(lblMesh);
    }

    // İki kalın terminal pabucu
    group.add(createStraightLead(-8, 3.5, 0, -10, 0, 20, 0.65, mats.leads));
    group.add(createStraightLead(8, 3.5, 0, 10, 0, 20, 0.65, mats.leads));

    return group;
  }

  /**
   * Toroid Güç Bobini / İndüktör (`bobin`)
   * Siyah ferrit halka (donut), üzerine sarılmış parlak emaye bakır tel spirali.
   */
  function buildInductor(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 80, h = 30;
    const pins = [{ x: 0, y: 15 }, { x: 80, y: 15 }];
    const group = initComponentGroup(P, 'bobin', w, h, pins);

    const R_major = 13.5, r_minor = 4.2;
    const coreY = 14.0;

    // Toroid Çekirdek (Yatay yatan donut)
    const torusGeo = new T.TorusGeometry(R_major, r_minor, 18, 32);
    torusGeo.rotateX(Math.PI / 2);
    const torusMesh = new T.Mesh(torusGeo, mats.ferriteDark);
    torusMesh.position.set(0, coreY, 0);
    torusMesh.castShadow = true;
    group.add(torusMesh);

    // Bakır Sargı Sarmalları (Gerçekçi 3D spiral sarım)
    const numTurns = 18;
    class TorusSpiralCurve extends T.Curve {
      getPoint(t) {
        const u = t * Math.PI * 2 * numTurns;
        const v = (t * 0.9 + 0.05) * Math.PI * 2 - Math.PI;
        const rCoil = r_minor + 0.45;
        const x = (R_major + rCoil * Math.cos(u)) * Math.cos(v);
        const z = (R_major + rCoil * Math.cos(u)) * Math.sin(v);
        const y = coreY + rCoil * Math.sin(u);
        return new T.Vector3(x, y, z);
      }
    }
    const coilPath = new TorusSpiralCurve();
    const coilGeo = new T.TubeGeometry(coilPath, 220, 0.48, 8, false);
    const coilMesh = new T.Mesh(coilGeo, mats.copper);
    coilMesh.castShadow = true;
    group.add(coilMesh);

    // Çekirdek ortasında beyaz endüktans etiketi
    const lStr = D.si ? D.si(P.p?.L || 100e-6, 'H') : '100µH';
    const txt = getLaserMarkTexture(lStr, null, '#242424');
    if (txt) {
      const lblGeo = new T.PlaneGeometry(12, 6);
      const lblMat = new T.MeshBasicMaterial({ map: txt, transparent: true });
      const lblMesh = new T.Mesh(lblGeo, lblMat);
      lblMesh.rotation.x = -Math.PI / 2;
      lblMesh.position.set(0, coreY + 0.5, 0);
      group.add(lblMesh);
    }

    // İki uç teli (-40, 0) ve (+40, 0)
    group.add(createAxialLead(-16, coreY - 3.5, 0, -40, 0, 0, 0.55, mats.copper));
    group.add(createAxialLead(16, coreY - 3.5, 0, 40, 0, 0, 0.55, mats.copper));

    return group;
  }

  /* ======================================================================
     3. DİYOTLAR VE DOĞRULTUCULAR
     ====================================================================== */

  /**
   * Eksenel Diyot (DO-35 Cam ve DO-41 Plastik)
   * `1N4148`, `1N4007`, `1N5819`, `SS34`, `Zenerler (z-*)`
   */
  function buildDiode(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 80, h = 20;
    const pins = [{ x: 0, y: 10 }, { x: 80, y: 10 }]; // [0]: Anot, [1]: Katot
    const group = initComponentGroup(P, 'diode', w, h, pins);

    const isGlass = !!(P.type === 'd-1n4148' || (P.type && P.type.startsWith('z-')));
    const bodyY = 5.0;

    if (isGlass) {
      // DO-35 Cam Kovan (Şeffaf amber cam, içte silisyum kristali ve kedi bıyığı teli)
      const glassGeo = new T.CylinderGeometry(2.4, 2.4, 13.0, 18);
      glassGeo.rotateZ(Math.PI / 2);
      const glassMesh = new T.Mesh(glassGeo, mats.glassDO35);
      glassMesh.position.set(0, bodyY, 0);
      group.add(glassMesh);

      // İç Silisyum Çip ve Altın Kontak Teli
      const dieGeo = new T.BoxGeometry(1.0, 1.0, 1.0);
      const dieMesh = new T.Mesh(dieGeo, mats.aluminum);
      dieMesh.position.set(1.5, bodyY, 0);
      group.add(dieMesh);

      const whiskerPath = [
        [-4.5, bodyY, 0],
        [-1.0, bodyY + 0.8, 0],
        [1.2, bodyY, 0]
      ];
      group.add(createLeadWire(whiskerPath, 0.18, mats.brass));

      // Siyah Katot Çizgisi (+X Katot ucu)
      const ringGeo = new T.CylinderGeometry(2.48, 2.48, 1.6, 18, 1, true);
      ringGeo.rotateZ(Math.PI / 2);
      const ringMesh = new T.Mesh(ringGeo, mats.cathodeBandBlack);
      ringMesh.position.set(4.0, bodyY, 0);
      group.add(ringMesh);
    } else {
      // DO-41 / DO-201 Siyah Plastik Gövde (1N4007, 1N5819, SS34)
      const bodyGeo = new T.CylinderGeometry(3.1, 3.1, 16.5, 20);
      bodyGeo.rotateZ(Math.PI / 2);
      const isDmg = P.st && P.st.dmg;
      const bodyMesh = new T.Mesh(bodyGeo, isDmg ? mats.charredDmg : mats.blackPlastic);
      bodyMesh.position.set(0, bodyY, 0);
      bodyMesh.castShadow = true;
      group.add(bodyMesh);
      group.userData.bodyMesh = bodyMesh;

      // Gümüş Katot Çizgisi (+X tarafı)
      const ringGeo = new T.CylinderGeometry(3.18, 3.18, 2.2, 20, 1, true);
      ringGeo.rotateZ(Math.PI / 2);
      const ringMesh = new T.Mesh(ringGeo, mats.cathodeBandSilver);
      ringMesh.position.set(5.2, bodyY, 0);
      group.add(ringMesh);

      // Gövdede Beyaz Lazer Yazısı
      const code = (P.type || '').replace('d-', '').toUpperCase();
      const txt = getLaserMarkTexture(code, null, '#181818');
      if (txt) {
        const lblGeo = new T.PlaneGeometry(9, 4.5);
        const lblMat = new T.MeshBasicMaterial({ map: txt, transparent: true });
        const lblMesh = new T.Mesh(lblGeo, lblMat);
        lblMesh.position.set(-1.0, bodyY + 3.15, 0);
        lblMesh.rotation.x = -Math.PI / 2;
        group.add(lblMesh);
      }
    }

    // İki eksenel bacak: Anot (-40, 0), Katot (+40, 0)
    group.add(createAxialLead(-7.5, bodyY, 0, -40, 0, 0, 0.45, mats.leads));
    group.add(createAxialLead(7.5, bodyY, 0, 40, 0, 0, 0.45, mats.leads));

    group.update = function (part) {
      if (group.userData.bodyMesh && part.st && part.st.dmg) {
        group.userData.bodyMesh.material = mats.charredDmg;
      }
    };
    group.userData.update = group.update;

    return group;
  }

  /**
   * Köprü Doğrultucu (`kopru` - DB107 / KBP307)
   * 4 bacaklı kare kılıf, pahlı (+) köşesi, ~, ~, +, - işaretleri.
   */
  function buildBridgeRectifier(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 60, h = 60;
    // Pinler: 0:~ AC1 (sol), 1:+ (üst), 2:~ AC2 (sağ), 3:- (alt)
    const pins = [{ x: 0, y: 30 }, { x: 30, y: 0 }, { x: 60, y: 30 }, { x: 30, y: 60 }];
    const group = initComponentGroup(P, 'kopru', w, h, pins);

    // Pahlı (+) köşeli kare gövde profili
    const shape = new T.Shape();
    const s = 16.0;
    shape.moveTo(-s, -s);
    shape.lineTo(s - 5.0, -s);
    shape.lineTo(s, -s + 5.0); // 45° pahlı (+) köşesi
    shape.lineTo(s, s);
    shape.lineTo(-s, s);
    shape.closePath();

    const extrudeGeo = new T.ExtrudeGeometry(shape, { depth: 10, bevelEnabled: true, bevelThickness: 0.6, bevelSize: 0.5 });
    extrudeGeo.rotateX(-Math.PI / 2);
    const bodyMesh = new T.Mesh(extrudeGeo, mats.blackPlastic);
    bodyMesh.position.set(0, 5.0, 0);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // Üstte ~, ~, +, - işaretleri
    const txt = makeCanvasTexture('bridge_mark', (ctx, width, height) => {
      ctx.fillStyle = '#1c1c1c';
      ctx.fillRect(0, 0, width, height);
      ctx.fillStyle = '#ffffff';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.font = 'bold 36px Arial';
      ctx.fillText('+', width * 0.5, height * 0.22);
      ctx.fillText('—', width * 0.5, height * 0.8);
      ctx.fillText('~', width * 0.18, height * 0.5);
      ctx.fillText('~', width * 0.82, height * 0.5);
      ctx.font = '22px Arial';
      ctx.fillText('DB107', width * 0.5, height * 0.5);
    }, 256, 256);

    if (txt) {
      const lblGeo = new T.PlaneGeometry(26, 26);
      const lblMat = new T.MeshBasicMaterial({ map: txt, transparent: true });
      const lblMesh = new T.Mesh(lblGeo, lblMat);
      lblMesh.rotation.x = -Math.PI / 2;
      lblMesh.position.set(0, 15.65, 0);
      group.add(lblMesh);
    }

    // 4 Pin Bacağı:
    // Pin 0 (~ AC1): (-30, 0, 0)
    group.add(createAxialLead(-16, 5.0, 0, -30, 0, 0, 0.52, mats.leads));
    // Pin 1 (+): (0, 0, -30)
    group.add(createAxialLead(0, 5.0, -16, 0, 0, -30, 0.52, mats.leads));
    // Pin 2 (~ AC2): (+30, 0, 0)
    group.add(createAxialLead(16, 5.0, 0, 30, 0, 0, 0.52, mats.leads));
    // Pin 3 (-): (0, 0, +30)
    group.add(createAxialLead(0, 5.0, 16, 0, 0, 30, 0.52, mats.leads));

    return group;
  }

  /* ======================================================================
     4. TRANSİSTÖRLER VE MOSFETLER
     ====================================================================== */

  /**
   * TO-92 Paketi (BJT & Küçük MOSFET)
   * `q-2n2222`, `q-bc547`, `q-2n3904`, `q-bc337`, `q-2n2907`, `q-bc557`, `q-2n3906`, `m-2n7000`, `m-bs170`
   * D kesitli yarım silindir gövde, lazer etiket, 3 gümüş bacak.
   */
  function buildTO92(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 40, h = 40;
    const pins = [{ x: 10, y: 40 }, { x: 20, y: 40 }, { x: 30, y: 40 }];
    const group = initComponentGroup(P, 'to92', w, h, pins);

    // D profilli yarım silindir
    const shape = new T.Shape();
    const sx = 7.5, sy = 5.0;
    shape.moveTo(-sx, 0);
    shape.lineTo(sx, 0);
    shape.bezierCurveTo(sx, -sy * 1.8, -sx, -sy * 1.8, -sx, 0);
    shape.closePath();

    const extrudeGeo = new T.ExtrudeGeometry(shape, { depth: 15, bevelEnabled: true, bevelThickness: 0.4, bevelSize: 0.3 });
    extrudeGeo.rotateX(-Math.PI / 2);
    const isDmg = P.st && P.st.dmg;
    const bodyMesh = new T.Mesh(extrudeGeo, isDmg ? mats.charredDmg : mats.blackPlastic);
    bodyMesh.position.set(0, 7.5, 0);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);
    group.userData.bodyMesh = bodyMesh;

    // Düz ön yüzde lazer parça kodu
    const code = (D.LIB && D.LIB[P.type]?.code) || P.type?.replace(/^[qm]-/, '').toUpperCase() || '2N2222';
    const txt = getLaserMarkTexture(code, null, '#181818');
    if (txt) {
      const lblGeo = new T.PlaneGeometry(12, 6);
      const lblMat = new T.MeshBasicMaterial({ map: txt, transparent: true });
      const lblMesh = new T.Mesh(lblGeo, lblMat);
      lblMesh.position.set(0, 15.0, 0.45);
      group.add(lblMesh);
    }

    // 3 Gümüş Bacak: (-10, 20), (0, 20), (+10, 20)
    [-10, 0, 10].forEach((px, i) => {
      const leadPath = [
        [px * 0.4, 7.5, 0],
        [px, 0, 20]
      ];
      group.add(createLeadWire(leadPath, 0.42, mats.leads));
    });

    group.update = function (part) {
      if (part.st && part.st.dmg) {
        bodyMesh.material = mats.charredDmg;
      }
    };
    group.userData.update = group.update;

    return group;
  }

  /**
   * TO-220 Paketi (Güç BJT & Güç MOSFET)
   * `q-tip120`, `q-tip31`, `q-tip42`, `m-irf540n`, `m-irlz44n`, `m-irf520`, `m-irf3205`, `m-irlb8721`, `m-irf9540n`, `m-irf4905`
   * Siyah dikdörtgen epoksi gövde, delikli alüminyum soğutucu tabaka, 3 düz pin.
   */
  function buildTO220(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 60, h = 60;
    const pins = [{ x: 15, y: 60 }, { x: 30, y: 60 }, { x: 45, y: 60 }];
    const group = initComponentGroup(P, 'to220', w, h, pins);

    // Siyah Epoksi Gövde
    const bodyGeo = new T.BoxGeometry(28, 19, 9);
    const isDmg = P.st && P.st.dmg;
    const bodyMesh = new T.Mesh(bodyGeo, isDmg ? mats.charredDmg : mats.blackPlastic);
    bodyMesh.position.set(0, 14.5, 0);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);
    group.userData.bodyMesh = bodyMesh;

    // Arka Alüminyum Soğutucu Tabaka (Montaj Delikli)
    const tabShape = new T.Shape();
    const tw = 14.0, th = 33.0;
    tabShape.moveTo(-tw, 0);
    tabShape.lineTo(tw, 0);
    tabShape.lineTo(tw, th - 3.0);
    tabShape.lineTo(tw - 3.0, th); // Pahlı üst köşe
    tabShape.lineTo(-tw + 3.0, th);
    tabShape.lineTo(-tw, th - 3.0);
    tabShape.closePath();

    // 3.6mm Montaj Deliği
    const holePath = new T.Path();
    holePath.absarc(0, 25.5, 3.2, 0, Math.PI * 2, true);
    tabShape.holes.push(holePath);

    const tabExtrude = new T.ExtrudeGeometry(tabShape, { depth: 2.2, bevelEnabled: false });
    const tabMesh = new T.Mesh(tabExtrude, mats.aluminum);
    tabMesh.position.set(0, 5.0, -4.6);
    tabMesh.castShadow = true;
    group.add(tabMesh);

    // Ön Yüzde Beyaz Lazer Markalama
    const code = (D.LIB && D.LIB[P.type]?.code) || P.type?.replace(/^[qm]-/, '').toUpperCase() || 'IRF540N';
    const txt = getLaserMarkTexture(code, 'IOR / ST', '#181818');
    if (txt) {
      const lblGeo = new T.PlaneGeometry(20, 9);
      const lblMat = new T.MeshBasicMaterial({ map: txt, transparent: true });
      const lblMesh = new T.Mesh(lblGeo, lblMat);
      lblMesh.position.set(0, 14.5, 4.55);
      group.add(lblMesh);
    }

    // 3 Düz Güç Pini: (-15, 30), (0, 30), (+15, 30)
    [-15, 0, 15].forEach((px, i) => {
      const pinGeo = new T.BoxGeometry(1.6, 6.0, 0.7);
      const pinMesh = new T.Mesh(pinGeo, mats.leads);
      pinMesh.position.set(px, 2.5, 15);
      group.add(pinMesh);

      const leadPath = [
        [px, 5.0, 0],
        [px, 0, 30]
      ];
      group.add(createLeadWire(leadPath, 0.55, mats.leads));
    });

    group.update = function (part) {
      if (part.st && part.st.dmg) {
        bodyMesh.material = mats.charredDmg;
      }
    };
    group.userData.update = group.update;

    return group;
  }

  /**
   * SOT-23 SMD Paketi (`m-ao3400`, `m-si2301`)
   * Minyatür SMD gövde, martı kanatlı 3 ayak.
   */
  function buildSOT23(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 40, h = 40;
    const pins = [{ x: 10, y: 40 }, { x: 20, y: 40 }, { x: 30, y: 40 }];
    const group = initComponentGroup(P, 'sot23', w, h, pins);

    // Minik gövde
    const bodyGeo = new T.BoxGeometry(14, 5.5, 8);
    const bodyMesh = new T.Mesh(bodyGeo, mats.blackPlastic);
    bodyMesh.position.set(0, 3.5, 0);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // Üst kod ("A09T", "A1SHB")
    const code = (D.LIB && D.LIB[P.type]?.code) || (P.type === 'm-ao3400' ? 'A09T' : 'A1SHB');
    const txt = getLaserMarkTexture(code, null, '#1c1c1c');
    if (txt) {
      const lblGeo = new T.PlaneGeometry(10, 4);
      const lblMat = new T.MeshBasicMaterial({ map: txt, transparent: true });
      const lblMesh = new T.Mesh(lblGeo, lblMat);
      lblMesh.rotation.x = -Math.PI / 2;
      lblMesh.position.set(0, 6.3, 0);
      group.add(lblMesh);
    }

    // 3 Martı Kanat Bacak (-10, 20), (0, 20), (+10, 20)
    [-10, 0, 10].forEach((px, i) => {
      const leadPath = [
        [px * 0.45, 2.8, (i === 1 ? -4.5 : 4.5)],
        [px * 0.75, 1.2, 12],
        [px, 0, 20]
      ];
      group.add(createLeadWire(leadPath, 0.4, mats.leads));
    });

    return group;
  }

  /**
   * DIP-4 Optokuplör (`pc817`)
   * Siyah 4-pin Dual-in-line paket, 1. pin indeks noktası, gümüş bacaklar.
   */
  function buildDIP4(P) {
    const T = T3 || window.THREE;
    const mats = getSharedMaterials();
    const w = 60, h = 50;
    // Pinler: 0: Anot (0, 15), 1: Katot (0, 35), 2: Kollektör (60, 15), 3: Emiter (60, 35)
    const pins = [{ x: 0, y: 15 }, { x: 0, y: 35 }, { x: 60, y: 15 }, { x: 60, y: 35 }];
    const group = initComponentGroup(P, 'pc817', w, h, pins);

    // DIP-4 Kılıf
    const bodyGeo = new T.BoxGeometry(26, 9.5, 18);
    const bodyMesh = new T.Mesh(bodyGeo, mats.blackPlastic);
    bodyMesh.position.set(0, 6.0, 0);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // Pin 1 İndeks Çentiği / Noktası
    const dotGeo = new T.CylinderGeometry(1.2, 1.2, 0.6, 16);
    const dotMesh = new T.Mesh(dotGeo, mats.darkEpoxy);
    dotMesh.position.set(-9.5, 10.8, -5.5);
    group.add(dotMesh);

    // Üst Yazı: SHARP PC817
    const txt = getLaserMarkTexture('SHARP', 'PC817', '#181818');
    if (txt) {
      const lblGeo = new T.PlaneGeometry(16, 11);
      const lblMat = new T.MeshBasicMaterial({ map: txt, transparent: true });
      const lblMesh = new T.Mesh(lblGeo, lblMat);
      lblMesh.rotation.x = -Math.PI / 2;
      lblMesh.position.set(1.5, 10.85, 0);
      group.add(lblMesh);
    }

    // 4 Pin Bacakları:
    // Pin 0 (A): (-30, 0, -10)
    // Pin 1 (K): (-30, 0, +10)
    // Pin 2 (C): (+30, 0, -10)
    // Pin 3 (E): (+30, 0, +10)
    const pinCoords = [
      [-13, 5.0, -5.0, -30, 0, -10],
      [-13, 5.0, 5.0, -30, 0, 10],
      [13, 5.0, -5.0, 30, 0, -10],
      [13, 5.0, 5.0, 30, 0, 10]
    ];
    pinCoords.forEach(c => {
      const p = [
        [c[0], c[1], c[2]],
        [c[3] * 0.65, c[1] - 1.5, c[5]],
        [c[3], 0, c[5]]
      ];
      group.add(createLeadWire(p, 0.48, mats.leads));
    });

    return group;
  }

  /* ======================================================================
     5. MODELLERİN KAYDI (REGISTER MODELS)
     ====================================================================== */

  // 1. Dirençler & Potlar
  D3.registerModel('direnc', buildResistor);
  D3.registerModel('pot', buildPotentiometer);
  D3.registerModel('trimpot', buildTrimpot);

  // 2. Kondansatörler & Bobinler
  D3.registerModel('kond-seramik', buildCeramicCap);
  D3.registerModel('kond-film', buildFilmCap);
  D3.registerModel('kond-elko', buildElkoCap);
  D3.registerModel('kond-tantal', buildTantalCap);
  D3.registerModel('kond-super', buildSuperCap);
  D3.registerModel('bobin', buildInductor);

  // 3. Diyotlar & Doğrultucular
  ['d-1n4148', 'd-1n4007', 'd-1n5819', 'd-ss34', 'z-3v3', 'z-5v1', 'z-9v1', 'z-12v', 'z-15v'].forEach(id => {
    D3.registerModel(id, buildDiode);
  });
  D3.registerModel('kopru', buildBridgeRectifier);

  // 4. TO-92 Transistörler & MOSFET'ler
  [
    'q-2n2222', 'q-bc547', 'q-2n3904', 'q-bc337',
    'q-2n2907', 'q-bc557', 'q-2n3906',
    'm-2n7000', 'm-bs170'
  ].forEach(id => {
    D3.registerModel(id, buildTO92);
  });

  // 5. TO-220 Güç Transistörleri & Güç MOSFET'leri
  [
    'q-tip120', 'q-tip31', 'q-tip42',
    'm-irf540n', 'm-irlz44n', 'm-irf520', 'm-irf3205',
    'm-irlb8721', 'm-irf9540n', 'm-irf4905'
  ].forEach(id => {
    D3.registerModel(id, buildTO220);
  });

  // 6. SOT-23 SMD MOSFET'ler
  ['m-ao3400', 'm-si2301'].forEach(id => {
    D3.registerModel(id, buildSOT23);
  });

  // 7. DIP-4 Optokuplör
  D3.registerModel('pc817', buildDIP4);

  /* ======================================================================
     8. PROTOTİP PLAKETLERİ (BREADBOARD & DELİKLİ PERTİNAKS)
     ====================================================================== */

  function getBreadboardPinDefs() {
    if (typeof window !== 'undefined' && window.Devre && window.Devre.LIB && window.Devre.LIB.breadboard && window.Devre.LIB.breadboard.pins) {
      return window.Devre.LIB.breadboard.pins;
    }
    const pins = [];
    const startX = 29.5, pitchX = 9.0;
    const colX = c => Math.round((startX + (c - 1) * pitchX) * 10) / 10;
    const powerCols = [1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 19, 20, 21, 22, 23, 25, 26, 27, 28, 29];
    powerCols.forEach((c, idx) => pins.push({ n: 'TP+' + (idx + 1), x: colX(c), y: 14 }));
    powerCols.forEach((c, idx) => pins.push({ n: 'TP-' + (idx + 1), x: colX(c), y: 24 }));
    const rowsTop = ['a', 'b', 'c', 'd', 'e'];
    const yTop = [42, 51, 60, 69, 78];
    for (let c = 1; c <= 30; c++) rowsTop.forEach((r, ri) => pins.push({ n: c + r, x: colX(c), y: yTop[ri] }));
    const rowsBot = ['f', 'g', 'h', 'i', 'j'];
    const yBot = [102, 111, 120, 129, 138];
    for (let c = 1; c <= 30; c++) rowsBot.forEach((r, ri) => pins.push({ n: c + r, x: colX(c), y: yBot[ri] }));
    powerCols.forEach((c, idx) => pins.push({ n: 'BP+' + (idx + 1), x: colX(c), y: 156 }));
    powerCols.forEach((c, idx) => pins.push({ n: 'BP-' + (idx + 1), x: colX(c), y: 166 }));
    return pins;
  }

  function getPertinaksPinDefs() {
    if (typeof window !== 'undefined' && window.Devre && window.Devre.LIB && window.Devre.LIB.pertinaks && window.Devre.LIB.pertinaks.pins) {
      return window.Devre.LIB.pertinaks.pins;
    }
    const pins = [];
    for (let r = 0; r < 6; r++) {
      const rowLetter = String.fromCharCode(65 + r);
      const y = 20 + r * 20;
      for (let c = 1; c <= 9; c++) {
        pins.push({ n: rowLetter + c, x: 20 + (c - 1) * 20, y });
      }
    }
    return pins;
  }

  function getBreadboardSilkscreenTexture(T) {
    return makeCanvasTexture('bb_silkscreen_v2', (ctx, cw, ch) => {
      const sx = cw / 320, sy = ch / 180;
      // 1. ABS krem taban rengi
      ctx.fillStyle = '#f6f4ed';
      ctx.fillRect(0, 0, cw, ch);

      // 2. Kırmızı ve mavi besleme hatları
      ctx.lineWidth = 3.2;
      // Üst hatlar
      ctx.strokeStyle = '#dc2626';
      ctx.beginPath();
      ctx.moveTo(25 * sx, 11 * sy);
      ctx.lineTo(295 * sx, 11 * sy);
      ctx.stroke();

      ctx.strokeStyle = '#2563eb';
      ctx.beginPath();
      ctx.moveTo(25 * sx, 27 * sy);
      ctx.lineTo(295 * sx, 27 * sy);
      ctx.stroke();

      // Alt hatlar
      ctx.strokeStyle = '#dc2626';
      ctx.beginPath();
      ctx.moveTo(25 * sx, 153 * sy);
      ctx.lineTo(295 * sx, 153 * sy);
      ctx.stroke();

      ctx.strokeStyle = '#2563eb';
      ctx.beginPath();
      ctx.moveTo(25 * sx, 169 * sy);
      ctx.lineTo(295 * sx, 169 * sy);
      ctx.stroke();

      // 3. '+' ve '−' sembolleri
      ctx.font = 'bold 22px Arial, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillStyle = '#dc2626';
      ctx.fillText('+', 15 * sx, 12 * sy);
      ctx.fillText('+', 305 * sx, 12 * sy);
      ctx.fillText('+', 15 * sx, 154 * sy);
      ctx.fillText('+', 305 * sx, 154 * sy);

      ctx.fillStyle = '#2563eb';
      ctx.fillText('−', 15 * sx, 28 * sy);
      ctx.fillText('−', 305 * sx, 28 * sy);
      ctx.fillText('−', 15 * sx, 170 * sy);
      ctx.fillText('−', 305 * sx, 170 * sy);

      // 4. Sütun numaraları (1, 5, 10, 15, 20, 25, 30)
      ctx.font = 'bold 15px monospace';
      ctx.fillStyle = '#7a756b';
      const labeledCols = [1, 5, 10, 15, 20, 25, 30];
      const startX = 29.5, pitchX = 9.0;
      const colX = c => (startX + (c - 1) * pitchX) * sx;
      labeledCols.forEach(c => {
        const cx = colX(c);
        ctx.fillText(String(c), cx, 36 * sy);
        ctx.fillText(String(c), cx, 145 * sy);
      });

      // 5. Satır harfleri (a–e ve f–j)
      const lettersTop = [['a', 44], ['b', 53], ['c', 62], ['d', 71], ['e', 80]];
      const lettersBot = [['f', 104], ['g', 113], ['h', 122], ['i', 131], ['j', 140]];
      lettersTop.forEach(([ch, cy]) => {
        ctx.fillText(ch, 17 * sx, cy * sy);
        ctx.fillText(ch, 303 * sx, cy * sy);
      });
      lettersBot.forEach(([ch, cy]) => {
        ctx.fillText(ch, 17 * sx, cy * sy);
        ctx.fillText(ch, 303 * sx, cy * sy);
      });

      // 6. Orta oluk zemini ve ipekbaskı metni
      ctx.fillStyle = '#dcd7cb';
      ctx.fillRect(8 * sx, 86 * sy, 304 * sx, 8 * sy);
      ctx.fillStyle = '#908a7e';
      ctx.font = 'bold 13px sans-serif';
      ctx.fillText('B R E A D B O A R D', 160 * sx, 90 * sy);

      // 7. Soket deliklerinin kare girintileri
      const pins = getBreadboardPinDefs();
      pins.forEach(p => {
        const px = p.x * sx, py = p.y * sy;
        ctx.fillStyle = '#eae6dc';
        ctx.fillRect(px - 5, py - 5, 10, 10);
        ctx.fillStyle = '#161616';
        ctx.fillRect(px - 3.8, py - 3.8, 7.6, 7.6);
        ctx.fillStyle = '#7a7a7a';
        ctx.fillRect(px - 1.2, py - 2.8, 2.4, 5.6);
      });
    }, 1024, 576);
  }

  function getPertinaksSilkscreenTexture(T, isFR4, isStrip) {
    const key = 'pertinaks_silkscreen_' + (isFR4 ? 'fr4' : 'phenolic') + '_' + (isStrip ? 'strip' : 'dot');
    return makeCanvasTexture(key, (ctx, cw, ch) => {
      const sx = cw / 200, sy = ch / 140;
      const bg = isFR4 ? '#184725' : '#733e1c';
      const silk = isFR4 ? '#e6f4ea' : '#f0cca5';

      // 1. Zemin
      ctx.fillStyle = bg;
      ctx.fillRect(0, 0, cw, ch);

      // 2. Kenarlık
      ctx.strokeStyle = silk;
      ctx.lineWidth = 1.5;
      ctx.setLineDash([8, 4]);
      ctx.strokeRect(4 * sx, 4 * sy, 192 * sx, 132 * sy);
      ctx.setLineDash([]);

      // 3. Şerit iletkenli modda bakır yollar
      if (isStrip) {
        ctx.fillStyle = '#b85f26';
        for (let r = 0; r < 6; r++) {
          const y = (20 + r * 20) * sy;
          ctx.fillRect(16 * sx, y - 4.5 * sy, 168 * sx, 9 * sy);
        }
      }

      // 4. Koordinatlar
      ctx.font = 'bold 15px monospace';
      ctx.fillStyle = silk;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      for (let c = 1; c <= 9; c++) {
        const x = (20 + (c - 1) * 20) * sx;
        ctx.fillText(String(c), x, 11 * sy);
        ctx.fillText(String(c), x, 137 * sy);
      }
      for (let r = 0; r < 6; r++) {
        const rowLetter = String.fromCharCode(65 + r);
        const y = (20 + r * 20) * sy;
        ctx.fillText(rowLetter, 9 * sx, y);
        ctx.fillText(rowLetter, 191 * sx, y);
      }

      // 5. Başlık
      ctx.font = 'bold 13px sans-serif';
      ctx.fillStyle = silk;
      ctx.globalAlpha = 0.55;
      ctx.fillText(isFR4 ? 'FR4 PROTO-BOARD · 2.54mm' : 'PERTINAKS PROTO-BOARD · 2.54mm', 100 * sx, 70 * sy);
      ctx.globalAlpha = 1.0;
    }, 1024, 716);
  }

  /**
   * Breadboard 3D Modeli (`breadboard`)
   * Lehimsiz 400 bağlantı noktalı prototip devre tahtası:
   * - Krem/bej renkli enjeksiyon kalıplı ABS plastik gövde ve pahlı üst kenarlar
   * - Birbirine geçme yan tırnakları (interlocking tabs & notches)
   * - DIP IC entegre montajı için merkez ayırıcı oluk
   * - Kırmızı (+) ve mavi (−) serigrafik güç hatları, sütun numaraları ve satır harfleri
   * - Her delik yuvası içinde nikel kaplamalı metal yaylı kontak klipsleri
   * - Dupont jumper kabloların tam delik yuvasına takılması için 400 pin haritalaması
   */
  function buildBreadboard(P, THREE, helpers) {
    const T = THREE || T3 || (typeof window !== 'undefined' ? window.THREE : null);
    if (!T) return null;

    const group = new T.Group();
    group.name = 'breadboard_' + (P.id || Math.floor(Math.random() * 10000));
    group.userData.type = 'breadboard';
    group.userData.part = P;
    group.userData.isPart = true;

    const w = 320, h = 180;
    const pinElevation = 8.82;

    // Özel PBR Materyalleri
    const absCream = new T.MeshStandardMaterial({
      color: 0xf5f3ea,
      roughness: 0.65,
      metalness: 0.04,
      name: 'bb_absCream'
    });
    const absDark = new T.MeshStandardMaterial({
      color: 0xd9d4c6,
      roughness: 0.78,
      metalness: 0.03,
      name: 'bb_absDark'
    });
    const clipMat = new T.MeshStandardMaterial({
      color: 0xdfdfdf,
      roughness: 0.20,
      metalness: 0.94,
      name: 'bb_clipNickel'
    });

    // 1. Taban Plakası (Alttan destekleyen 5.2 mm ABS ana blok)
    const baseGeo = new T.BoxGeometry(w, 5.2, h);
    const baseMesh = new T.Mesh(baseGeo, absCream);
    baseMesh.position.set(w / 2, 2.6, h / 2);
    baseMesh.castShadow = true;
    baseMesh.receiveShadow = true;
    group.add(baseMesh);

    // 2. Üst Klemens Bloğu (z: 2'den 86'ya; derinlik 84 mm, yükseklik 3.6 mm)
    const topBankGeo = new T.BoxGeometry(w - 6, 3.6, 84);
    const topBankMesh = new T.Mesh(topBankGeo, absCream);
    topBankMesh.position.set(w / 2, 5.2 + 1.8, 2 + 42); // y = 7.0, z = 44
    topBankMesh.castShadow = true;
    topBankMesh.receiveShadow = true;
    group.add(topBankMesh);

    // 3. Alt Klemens Bloğu (z: 94'ten 178'e; derinlik 84 mm, yükseklik 3.6 mm)
    const botBankGeo = new T.BoxGeometry(w - 6, 3.6, 84);
    const botBankMesh = new T.Mesh(botBankGeo, absCream);
    botBankMesh.position.set(w / 2, 5.2 + 1.8, 94 + 42); // y = 7.0, z = 136
    botBankMesh.castShadow = true;
    botBankMesh.receiveShadow = true;
    group.add(botBankMesh);

    // 4. Fiziksel Merkez Ayırıcı DIP IC Oluğu (z: 86 .. 94 arasında 8 mm genişlikte derin oluk)
    const troughGeo = new T.BoxGeometry(w - 10, 0.2, 8);
    const troughMesh = new T.Mesh(troughGeo, absDark);
    troughMesh.position.set(w / 2, 5.3, 90);
    group.add(troughMesh);

    // 5. Birbirine Geçme Yan Tırnakları ve Çentikleri (Interlocking Tabs & Notches)
    // Sağ kenar tırnakları (+X)
    const tabGeoX = new T.BoxGeometry(4.0, 4.2, 20);
    const tabR1 = new T.Mesh(tabGeoX, absCream);
    tabR1.position.set(w + 2.0, 3.2, 48);
    const tabR2 = new T.Mesh(tabGeoX, absCream);
    tabR2.position.set(w + 2.0, 3.2, 132);
    group.add(tabR1);
    group.add(tabR2);

    // Alt kenar tırnakları (+Z)
    const tabGeoZ = new T.BoxGeometry(20, 4.2, 4.0);
    const tabB1 = new T.Mesh(tabGeoZ, absCream);
    tabB1.position.set(90, 3.2, h + 2.0);
    const tabB2 = new T.Mesh(tabGeoZ, absCream);
    tabB2.position.set(230, 3.2, h + 2.0);
    group.add(tabB1);
    group.add(tabB2);

    // Sol kenar çentikleri (-X)
    const notchGeoX = new T.BoxGeometry(2.4, 4.4, 22);
    const notchL1 = new T.Mesh(notchGeoX, absDark);
    notchL1.position.set(1.2, 3.2, 48);
    const notchL2 = new T.Mesh(notchGeoX, absDark);
    notchL2.position.set(1.2, 3.2, 132);
    group.add(notchL1);
    group.add(notchL2);

    // Üst kenar çentikleri (-Z)
    const notchGeoZ = new T.BoxGeometry(22, 4.4, 2.4);
    const notchT1 = new T.Mesh(notchGeoZ, absDark);
    notchT1.position.set(90, 3.2, 1.2);
    const notchT2 = new T.Mesh(notchGeoZ, absDark);
    notchT2.position.set(230, 3.2, 1.2);
    group.add(notchT1);
    group.add(notchT2);

    // 6. Üst Yüzey İpekbaskı ve Delik Dokusu (Silkscreen Decal)
    const bbTex = getBreadboardSilkscreenTexture(T);
    if (bbTex) {
      const topDecalGeo = new T.PlaneGeometry(w, h);
      topDecalGeo.rotateX(-Math.PI / 2);
      const topDecalMat = new T.MeshStandardMaterial({
        map: bbTex,
        roughness: 0.65,
        metalness: 0.04
      });
      const topDecal = new T.Mesh(topDecalGeo, topDecalMat);
      topDecal.position.set(w / 2, pinElevation, h / 2);
      topDecal.receiveShadow = true;
      group.add(topDecal);
    }

    // 7. Metalik Yaylı Kontak Klipsleri (400 adet nikel kaplı kontak soketi - Tek InstancedMesh)
    const pins = getBreadboardPinDefs();
    const clipGeo = new T.BoxGeometry(1.6, 2.0, 1.6);
    const instancedClips = new T.InstancedMesh(clipGeo, clipMat, pins.length);
    instancedClips.name = 'breadboard_clips';
    const dummy = new T.Object3D();
    pins.forEach((p, idx) => {
      dummy.position.set(p.x, 7.7, p.y);
      dummy.updateMatrix();
      instancedClips.setMatrixAt(idx, dummy.matrix);
    });
    instancedClips.instanceMatrix.needsUpdate = true;
    instancedClips.castShadow = true;
    group.add(instancedClips);

    // 8. Pin Haritalama (Dupont kabloların tam delik yuvasına oturması için)
    const pinVectors = pins.map(p => new T.Vector3(p.x, pinElevation, p.y));

    const getPinLocalPos = function (i) {
      if (pinVectors[i]) return pinVectors[i].clone();
      return new T.Vector3(0, pinElevation, 0);
    };

    const getPinWorldPos = function (i, target) {
      target = target || new T.Vector3();
      const lp = getPinLocalPos(i);
      group.updateMatrixWorld(true);
      return target.copy(lp).applyMatrix4(group.matrixWorld);
    };

    group.getPinLocalPos = getPinLocalPos;
    group.getPinWorldPos = getPinWorldPos;
    group.userData.pins = pinVectors;
    group.userData.pinHeight = pinElevation;
    group.userData.getPinLocalPos = getPinLocalPos;
    group.userData.getPinWorldPos = getPinWorldPos;

    return { group, getPinLocalPos, getPinWorldPos };
  }

  /**
   * Delikli Pertinaks / Protoboard 3D Modeli (`pertinaks`)
   * Lehimlenebilir prototip plaketi:
   * - Sıcak yarı şeffaf kahverengi fenolik kağıt bakalit dokusu (Pertinaks) veya koyu zeytin yeşili FR4 fiberglas
   * - 20 mm ızgarada 54 adet dairesel bakır lehim adası (doughnut solder pads) ve delikleri
   * - 4 köşede pirinç montaj delikleri
   * - İsteğe bağlı şerit iletkenli mod (Stripboard)
   * - Bağlantı deliklerine doğrudan kablo ve parça montajı için pin haritalaması
   */
  function buildPertinaks(P, THREE, helpers) {
    const T = THREE || T3 || (typeof window !== 'undefined' ? window.THREE : null);
    if (!T) return null;

    const group = new T.Group();
    group.name = 'pertinaks_' + (P.id || Math.floor(Math.random() * 10000));
    group.userData.type = 'pertinaks';
    group.userData.part = P;
    group.userData.isPart = true;

    const w = 200, h = 140, thick = 1.6;
    const pinElevation = thick + 0.12;
    const isFR4 = (P.p && P.p.mat === 'fr4');
    const isStrip = (P.p && P.p.tip === 'serit');

    // Özel PBR Materyalleri
    const pcbMat = isFR4
      ? new T.MeshStandardMaterial({ color: 0x164a27, roughness: 0.38, metalness: 0.08, name: 'pb_fr4' })
      : new T.MeshStandardMaterial({ color: 0x763f1e, roughness: 0.48, metalness: 0.08, name: 'pb_phenolic' });
    const copperMat = new T.MeshStandardMaterial({
      color: 0xc86432,
      roughness: 0.32,
      metalness: 0.88,
      name: 'pb_copper'
    });
    const solderMat = new T.MeshStandardMaterial({
      color: 0xd4d8dc,
      roughness: 0.28,
      metalness: 0.84,
      name: 'pb_solder'
    });
    const brassMat = new T.MeshStandardMaterial({
      color: 0xc89d3c,
      roughness: 0.32,
      metalness: 0.86,
      name: 'pb_brass'
    });
    const holeDark = new T.MeshStandardMaterial({
      color: 0x120d09,
      roughness: 0.95,
      metalness: 0.05,
      name: 'pb_holeDark'
    });

    // 1. PCB Gövde Plakası
    const boardGeo = new T.BoxGeometry(w, thick, h);
    const boardMesh = new T.Mesh(boardGeo, pcbMat);
    boardMesh.position.set(w / 2, thick / 2, h / 2);
    boardMesh.castShadow = true;
    boardMesh.receiveShadow = true;
    group.add(boardMesh);

    // 2. 4 Köşe Pirinç Montaj Deliği
    const mHoles = [[10, 10], [190, 10], [10, 130], [190, 130]];
    const eyeletGeo = new T.CylinderGeometry(4.8, 4.8, thick + 0.25, 16);
    const innerHoleGeo = new T.CylinderGeometry(2.4, 2.4, thick + 0.4, 12);
    mHoles.forEach(([hx, hy]) => {
      const eyelet = new T.Mesh(eyeletGeo, brassMat);
      eyelet.position.set(hx, thick / 2, hy);
      const inner = new T.Mesh(innerHoleGeo, holeDark);
      inner.position.set(hx, thick / 2, hy);
      group.add(eyelet);
      group.add(inner);
    });

    // 3. İpekbaskı Koordinat Dokusu
    const pbTex = getPertinaksSilkscreenTexture(T, isFR4, isStrip);
    if (pbTex) {
      const silkGeo = new T.PlaneGeometry(w, h);
      silkGeo.rotateX(-Math.PI / 2);
      const silkMat = new T.MeshStandardMaterial({
        map: pbTex,
        roughness: 0.45,
        metalness: 0.08
      });
      const silkMesh = new T.Mesh(silkGeo, silkMat);
      silkMesh.position.set(w / 2, thick + 0.01, h / 2);
      silkMesh.receiveShadow = true;
      group.add(silkMesh);
    }

    // 4. Şerit İletkenli (Stripboard) Modunda 3D Bakır Yollar
    if (isStrip) {
      const stripGeo = new T.BoxGeometry(168, 0.08, 8);
      for (let r = 0; r < 6; r++) {
        const stripMesh = new T.Mesh(stripGeo, copperMat);
        stripMesh.position.set(100, thick + 0.05, 20 + r * 20);
        group.add(stripMesh);
      }
    }

    // 5. 54 Adet Dairesel Bakır Lehim Adası (InstancedMesh)
    const pins = getPertinaksPinDefs();
    const copperPadGeo = new T.CylinderGeometry(4.0, 4.0, 0.08, 16);
    const solderRingGeo = new T.CylinderGeometry(2.7, 2.7, 0.12, 16);
    const padHoleGeo = new T.CylinderGeometry(1.3, 1.3, 0.18, 12);

    const instCopper = new T.InstancedMesh(copperPadGeo, copperMat, pins.length);
    const instSolder = new T.InstancedMesh(solderRingGeo, solderMat, pins.length);
    const instHoles = new T.InstancedMesh(padHoleGeo, holeDark, pins.length);

    const dummy = new T.Object3D();
    pins.forEach((p, idx) => {
      dummy.position.set(p.x, thick + 0.04, p.y);
      dummy.updateMatrix();
      instCopper.setMatrixAt(idx, dummy.matrix);

      dummy.position.set(p.x, thick + 0.06, p.y);
      dummy.updateMatrix();
      instSolder.setMatrixAt(idx, dummy.matrix);

      dummy.position.set(p.x, thick + 0.09, p.y);
      dummy.updateMatrix();
      instHoles.setMatrixAt(idx, dummy.matrix);
    });

    instCopper.instanceMatrix.needsUpdate = true;
    instSolder.instanceMatrix.needsUpdate = true;
    instHoles.instanceMatrix.needsUpdate = true;

    group.add(instCopper);
    group.add(instSolder);
    group.add(instHoles);

    // 6. Pin Haritalama (Kabloların ve parçaların doğrudan deliklere bağlanması için)
    const pinVectors = pins.map(p => new T.Vector3(p.x, pinElevation, p.y));

    const getPinLocalPos = function (i) {
      if (pinVectors[i]) return pinVectors[i].clone();
      return new T.Vector3(0, pinElevation, 0);
    };

    const getPinWorldPos = function (i, target) {
      target = target || new T.Vector3();
      const lp = getPinLocalPos(i);
      group.updateMatrixWorld(true);
      return target.copy(lp).applyMatrix4(group.matrixWorld);
    };

    group.getPinLocalPos = getPinLocalPos;
    group.getPinWorldPos = getPinWorldPos;
    group.userData.pins = pinVectors;
    group.userData.pinHeight = pinElevation;
    group.userData.getPinLocalPos = getPinLocalPos;
    group.userData.getPinWorldPos = getPinWorldPos;

    return { group, getPinLocalPos, getPinWorldPos };
  }

  // 8. Prototip Plaketleri & Devre Tahtaları
  D3.registerModel('breadboard', buildBreadboard);
  D3.registerModel('pertinaks', buildPertinaks);

  // Dışa aktarım ve konsol bildirimi
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
      buildResistor,
      buildPotentiometer,
      buildTrimpot,
      buildCeramicCap,
      buildFilmCap,
      buildElkoCap,
      buildTantalCap,
      buildSuperCap,
      buildInductor,
      buildDiode,
      buildBridgeRectifier,
      buildTO92,
      buildTO220,
      buildSOT23,
      buildDIP4,
      buildBreadboard,
      buildPertinaks
    };
  }
})();
