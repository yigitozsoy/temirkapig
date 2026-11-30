/* Devre 3D Simülatörü · 3D Sahne, Kamera, Işıklandırma ve Çalışma Masası
   yigitozsoy.net devre simülatörü için Three.js tabanlı 3D görselleştirme motoru. */
(function () {
  'use strict';

  // Global ad alanı
  const Devre3D = window.Devre3D = window.Devre3D || {};
  Devre3D.models = Devre3D.models || {};
  Devre3D.registerModel = Devre3D.registerModel || function(type, builderFn) {
    Devre3D.models[type] = builderFn;
  };

  // Dahili durum değişkenleri
  let container = null;
  let renderer = null;
  let scene = null;
  let camera = null;
  let controls = null;
  let animFrameId = null;
  let isRunning = false;
  let activeCameraPreset = 'iso';
  let isCameraTweening = false;
  let showGrid = true;
  let shadowsEnabled = true;
  let resizeObserver = null;

  // Üç boyutlu nesne grupları
  let worldGroup = null;
  let partsGroup = null;
  let wiresGroup = null;
  let tableGroup = null;
  let matMesh = null;
  let matMaterial = null;

  // Işık kaynakları
  let lights = {
    key: null,
    fill: null,
    rim: null,
    hemi: null,
    amb: null
  };

  // Parça ve pin referans haritası
  const partMeshes = new Map(); // id -> { group, part, update, pinHeights }
  const interactiveObjects = []; // Raycasting için taranacak pin ve parçalar

  // Bounding box ve merkez
  let circuitCenter = { x: 0, y: 0, z: 0 };
  let lastDocHash = '';

  /* ======================================================================
     1. ORTAK MALZEMELER (MATERIALS) KÜTÜPHANESİ
     ====================================================================== */
  const materials = {};

  function initMaterials() {
    if (materials._ready) return;

    // PCB Renkleri
    materials.pcbGreen = new THREE.MeshStandardMaterial({
      color: 0x145a32,
      roughness: 0.55,
      metalness: 0.12,
      name: 'pcbGreen'
    });
    materials.pcbBlue = new THREE.MeshStandardMaterial({
      color: 0x104f8b,
      roughness: 0.52,
      metalness: 0.14,
      name: 'pcbBlue'
    });
    materials.pcbBlack = new THREE.MeshStandardMaterial({
      color: 0x1c1e22,
      roughness: 0.65,
      metalness: 0.18,
      name: 'pcbBlack'
    });
    materials.pcbRed = new THREE.MeshStandardMaterial({
      color: 0x9b1c1c,
      roughness: 0.52,
      metalness: 0.12,
      name: 'pcbRed'
    });
    materials.pcbWhite = new THREE.MeshStandardMaterial({
      color: 0xeeeeee,
      roughness: 0.45,
      metalness: 0.08,
      name: 'pcbWhite'
    });

    // Entegre Çip ve Gövde Plastikleri
    materials.chipBody = new THREE.MeshStandardMaterial({
      color: 0x222428,
      roughness: 0.78,
      metalness: 0.15,
      name: 'chipBody'
    });
    materials.headerPlastic = new THREE.MeshStandardMaterial({
      color: 0x1a1c1e,
      roughness: 0.6,
      metalness: 0.08,
      name: 'headerPlastic'
    });
    materials.breadboardBody = new THREE.MeshStandardMaterial({
      color: 0xf5f6f8,
      roughness: 0.7,
      metalness: 0.05,
      name: 'breadboardBody'
    });

    // Metaller (Lehim, Altın, Bakır, Alüminyum, Krom)
    materials.metalSilver = new THREE.MeshStandardMaterial({
      color: 0xe2e8f0,
      roughness: 0.22,
      metalness: 0.95,
      name: 'metalSilver'
    });
    materials.metalLead = new THREE.MeshStandardMaterial({
      color: 0xc8d1dc,
      roughness: 0.32,
      metalness: 0.88,
      name: 'metalLead'
    });
    materials.metalGold = new THREE.MeshStandardMaterial({
      color: 0xe5c158,
      roughness: 0.26,
      metalness: 0.92,
      name: 'metalGold'
    });
    materials.copper = new THREE.MeshStandardMaterial({
      color: 0xc86432,
      roughness: 0.35,
      metalness: 0.86,
      name: 'copper'
    });
    materials.aluminum = new THREE.MeshStandardMaterial({
      color: 0xc2c8d2,
      roughness: 0.42,
      metalness: 0.78,
      name: 'aluminum'
    });

    // Göstergeler ve Şeffaf Öğeler
    materials.clearGlass = new THREE.MeshStandardMaterial({
      color: 0xddeeff,
      roughness: 0.12,
      metalness: 0.1,
      transparent: true,
      opacity: 0.55,
      name: 'clearGlass'
    });
    materials.displayOled = new THREE.MeshStandardMaterial({
      color: 0x070a0e,
      roughness: 0.2,
      metalness: 0.85,
      name: 'displayOled'
    });
    materials.displayLcd = new THREE.MeshStandardMaterial({
      color: 0x184218,
      roughness: 0.35,
      metalness: 0.2,
      name: 'displayLcd'
    });

    materials._ready = true;
    Devre3D.materials = materials;
  }

  /* ======================================================================
     2. MODEL GELİŞTİRME YARDIMCILARI (HELPERS)
     ====================================================================== */
  const helpers = {
    // 2D Canvas üzerinden dinamik yazı / etiket dokusu üretir
    createTextTexture(text, opts = {}) {
      const canvas = document.createElement('canvas');
      const w = opts.width || 256;
      const h = opts.height || 128;
      canvas.width = w;
      canvas.height = h;
      const ctx = canvas.getContext('2d');

      // Arka plan
      if (opts.bg) {
        ctx.fillStyle = opts.bg;
        ctx.fillRect(0, 0, w, h);
      } else {
        ctx.clearRect(0, 0, w, h);
      }

      // Kenar çizgisi
      if (opts.border) {
        ctx.strokeStyle = opts.border;
        ctx.lineWidth = opts.borderWidth || 2;
        ctx.strokeRect(4, 4, w - 8, h - 8);
      }

      // Yazı stili
      ctx.fillStyle = opts.color || '#ffffff';
      ctx.font = `${opts.weight || 'bold'} ${opts.fontSize || 28}px ${opts.fontFamily || 'monospace'}`;
      ctx.textAlign = opts.align || 'center';
      ctx.textBaseline = opts.baseline || 'middle';

      const x = opts.align === 'left' ? 12 : opts.align === 'right' ? w - 12 : w / 2;
      const y = h / 2;
      ctx.fillText(text, x, y);

      if (opts.subText) {
        ctx.fillStyle = opts.subColor || '#8899aa';
        ctx.font = `normal ${Math.round((opts.fontSize || 28) * 0.65)}px monospace`;
        ctx.fillText(opts.subText, x, y + (opts.fontSize || 28) * 0.85);
      }

      const tex = new THREE.CanvasTexture(canvas);
      tex.needsUpdate = true;
      return tex;
    },

    // Kutu geometrisi üretici
    createBox(w, h, d, material) {
      const geom = new THREE.BoxGeometry(w, h, d);
      const mesh = new THREE.Mesh(geom, material || materials.chipBody);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      return mesh;
    },

    // Silindir üretici
    createCylinder(rTop, rBottom, height, segments, material) {
      const geom = new THREE.CylinderGeometry(rTop, rBottom, height, segments || 16);
      const mesh = new THREE.Mesh(geom, material || materials.metalSilver);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      return mesh;
    },

    // PCB Plakası üretici
    createPCB(w, h, thickness = 1.6, material = null, radius = 2) {
      const group = new THREE.Group();
      const geom = new THREE.BoxGeometry(w, thickness, h);
      const mat = material || materials.pcbGreen;
      const pcb = new THREE.Mesh(geom, mat);
      pcb.position.set(w / 2, thickness / 2, h / 2);
      pcb.castShadow = true;
      pcb.receiveShadow = true;
      group.add(pcb);
      return group;
    },

    // DIP Entegre Devre Gövdesi ve Bacakları
    createDIP(pinCount = 8, w = 30, h = 18, text = 'IC') {
      const group = new THREE.Group();
      const bodyH = 4.2;
      const bodyW = w - 4;
      const bodyD = h - 6;

      // Çip üst dokusu
      const chipTex = helpers.createTextTexture(text, {
        width: 256,
        height: 128,
        bg: '#1c1e22',
        color: '#e0e6ed',
        border: '#444c56',
        fontSize: 32,
        subText: `DIP-${pinCount}`
      });
      const topMat = new THREE.MeshStandardMaterial({
        map: chipTex,
        roughness: 0.65,
        metalness: 0.2
      });

      const bodyMats = [
        materials.chipBody,
        materials.chipBody,
        topMat,
        materials.chipBody,
        materials.chipBody,
        materials.chipBody
      ];

      const bodyGeom = new THREE.BoxGeometry(bodyW, bodyH, bodyD);
      const body = new THREE.Mesh(bodyGeom, bodyMats);
      body.position.set(w / 2, bodyH / 2 + 1.2, h / 2);
      body.castShadow = true;
      body.receiveShadow = true;
      group.add(body);

      // Pin 1 çentiği
      const notchGeom = new THREE.CylinderGeometry(1.2, 1.2, 0.5, 12, 1, false, 0, Math.PI);
      const notch = new THREE.Mesh(notchGeom, materials.chipBody);
      notch.rotation.x = Math.PI / 2;
      notch.position.set(4, bodyH + 1.2, h / 2);
      group.add(notch);

      return group;
    },

    // Pin başlığı (Header / Male / Female)
    createHeader(count, pitch = 2.54, isFemale = false) {
      const group = new THREE.Group();
      const totalW = count * pitch;
      const height = isFemale ? 8.5 : 2.5;

      const bodyGeom = new THREE.BoxGeometry(totalW, height, 2.54);
      const body = new THREE.Mesh(bodyGeom, materials.headerPlastic);
      body.position.set(totalW / 2, height / 2, 1.27);
      body.castShadow = true;
      body.receiveShadow = true;
      group.add(body);

      // Metal pinler
      const pinGeom = new THREE.BoxGeometry(0.64, isFemale ? 3.5 : 9.5, 0.64);
      for (let i = 0; i < count; i++) {
        const pin = new THREE.Mesh(pinGeom, materials.metalGold);
        const px = i * pitch + pitch / 2;
        pin.position.set(px, isFemale ? height + 1 : 4.5, 1.27);
        pin.castShadow = true;
        group.add(pin);
      }

      return group;
    }
  };
  Devre3D.helpers = helpers;

  /* ======================================================================
     3. GERÇEKÇİ ÇALIŞMA MASASI VE ANTİSTATİK ESD KESİM MATI
     ====================================================================== */
  function createESDMatTexture(widthMm, heightMm) {
    const canvas = document.createElement('canvas');
    const res = 2048;
    canvas.width = res;
    canvas.height = res;
    const ctx = canvas.getContext('2d');

    // 1. Antistatik Mat Rengi (Koyu profesyonel mühendislik mavisi)
    ctx.fillStyle = '#0f385c';
    ctx.fillRect(0, 0, res, res);

    // Hafif zemin gren/doku efekti
    ctx.fillStyle = 'rgba(255, 255, 255, 0.025)';
    for (let i = 0; i < 4000; i++) {
      const rx = Math.random() * res;
      const ry = Math.random() * res;
      ctx.fillRect(rx, ry, 1.5, 1.5);
    }

    // 2. Kılavuz Çizgileri
    const scaleX = res / widthMm;
    const scaleY = res / heightMm;

    // 10 mm ince ızgara çizgileri
    ctx.lineWidth = 1;
    ctx.strokeStyle = 'rgba(40, 110, 175, 0.35)';
    ctx.beginPath();
    for (let x = 0; x <= widthMm; x += 10) {
      const px = x * scaleX;
      ctx.moveTo(px, 0);
      ctx.lineTo(px, res);
    }
    for (let y = 0; y <= heightMm; y += 10) {
      const py = y * scaleY;
      ctx.moveTo(0, py);
      ctx.lineTo(res, py);
    }
    ctx.stroke();

    // 50 mm orta ızgara çizgileri
    ctx.lineWidth = 1.8;
    ctx.strokeStyle = 'rgba(65, 145, 215, 0.55)';
    ctx.beginPath();
    for (let x = 0; x <= widthMm; x += 50) {
      const px = x * scaleX;
      ctx.moveTo(px, 0);
      ctx.lineTo(px, res);
    }
    for (let y = 0; y <= heightMm; y += 50) {
      const py = y * scaleY;
      ctx.moveTo(0, py);
      ctx.lineTo(res, py);
    }
    ctx.stroke();

    // 100 mm ana çizgiler ve cetvel işaretleri
    ctx.lineWidth = 2.4;
    ctx.strokeStyle = 'rgba(120, 190, 255, 0.8)';
    ctx.beginPath();
    for (let x = 0; x <= widthMm; x += 100) {
      const px = x * scaleX;
      ctx.moveTo(px, 0);
      ctx.lineTo(px, res);
    }
    for (let y = 0; y <= heightMm; y += 100) {
      const py = y * scaleY;
      ctx.moveTo(0, py);
      ctx.lineTo(res, py);
    }
    ctx.stroke();

    // 3. Kenar Cetvelleri ve Santimetre Rakamları
    ctx.fillStyle = '#d0e4f7';
    ctx.font = 'bold 22px monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';

    // Üst ve alt kenar rakamları (cm)
    for (let x = 50; x < widthMm; x += 50) {
      const cm = Math.round(x / 10);
      const px = x * scaleX;
      ctx.fillText(`${cm}`, px, 24);
      ctx.fillText(`${cm}`, px, res - 24);
    }

    // Sol ve sağ kenar rakamları (cm)
    ctx.textAlign = 'left';
    for (let y = 50; y < heightMm; y += 50) {
      const cm = Math.round(y / 10);
      const py = y * scaleY;
      ctx.fillText(`${cm}`, 18, py);
      ctx.fillText(`${cm}`, res - 45, py);
    }

    // 4. ESD Güvenlik Logosu & Standart Damgası
    ctx.save();
    ctx.translate(res - 380, res - 120);

    // ESD üçgen logosu
    ctx.fillStyle = '#ffc83b';
    ctx.beginPath();
    ctx.moveTo(35, 10);
    ctx.lineTo(65, 60);
    ctx.lineTo(5, 60);
    ctx.closePath();
    ctx.fill();

    // Yıldırım / el simgesi
    ctx.fillStyle = '#111';
    ctx.font = 'bold 28px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('⚡', 35, 52);

    // Metin
    ctx.fillStyle = '#e8f2fc';
    ctx.textAlign = 'left';
    ctx.font = 'bold 20px monospace';
    ctx.fillText('ESD PROTECTED AREA', 80, 32);
    ctx.font = '14px monospace';
    ctx.fillStyle = '#9fc4e8';
    ctx.fillText('IEC 61340-5-1 · 10⁶ - 10⁹ Ω', 80, 52);
    ctx.restore();

    // 5. Açı Kılavuzları (30°, 45°, 60°)
    ctx.save();
    ctx.translate(120, res - 120);
    ctx.strokeStyle = 'rgba(255, 200, 60, 0.45)';
    ctx.lineWidth = 1.5;
    ctx.setLineDash([6, 6]);

    [30, 45, 60].forEach(deg => {
      const rad = deg * (Math.PI / 180);
      const len = 220;
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(Math.cos(rad) * len, -Math.sin(rad) * len);
      ctx.stroke();

      ctx.fillStyle = '#ffd15c';
      ctx.font = '14px monospace';
      ctx.fillText(`${deg}°`, Math.cos(rad) * (len + 15), -Math.sin(rad) * (len + 15));
    });
    ctx.restore();

    const tex = new THREE.CanvasTexture(canvas);
    tex.wrapS = THREE.ClampToEdgeWrapping;
    tex.wrapT = THREE.ClampToEdgeWrapping;
    tex.anisotropy = 8;
    tex.needsUpdate = true;
    return tex;
  }

  function setupWorkbench(width = 1600, height = 1100) {
    if (tableGroup) {
      scene.remove(tableGroup);
      tableGroup.traverse(child => {
        if (child.geometry) child.geometry.dispose();
      });
    }

    tableGroup = new THREE.Group();
    tableGroup.name = 'workbench';

    // 1. ESD Kesim Matı (Y = 0 düzeyinde)
    const matThickness = 4.0;
    const matGeom = new THREE.BoxGeometry(width, matThickness, height);
    const matTex = createESDMatTexture(width, height);

    matMaterial = new THREE.MeshStandardMaterial({
      map: matTex,
      roughness: 0.72,
      metalness: 0.08,
      name: 'esdMat'
    });

    matMesh = new THREE.Mesh(matGeom, matMaterial);
    matMesh.position.set(circuitCenter.x, -matThickness / 2, circuitCenter.z);
    matMesh.receiveShadow = true;
    tableGroup.add(matMesh);

    // Mat Kenar Pahı / Çerçevesi
    const borderMat = new THREE.MeshStandardMaterial({
      color: 0x092640,
      roughness: 0.6,
      metalness: 0.2
    });
    const borderGeom = new THREE.BoxGeometry(width + 4, matThickness - 0.5, height + 4);
    const borderMesh = new THREE.Mesh(borderGeom, borderMat);
    borderMesh.position.set(circuitCenter.x, -matThickness / 2 - 0.25, circuitCenter.z);
    borderMesh.receiveShadow = true;
    tableGroup.add(borderMesh);

    // 2. Alt Çalışma Masası Ahşap / Kompozit Yüzeyi
    const tableWidth = width + 600;
    const tableHeight = height + 500;
    const tableThickness = 30.0;

    const tableMat = new THREE.MeshStandardMaterial({
      color: 0x16181d,
      roughness: 0.85,
      metalness: 0.15,
      name: 'workbenchTable'
    });

    const tableGeom = new THREE.BoxGeometry(tableWidth, tableThickness, tableHeight);
    const tableMesh = new THREE.Mesh(tableGeom, tableMat);
    tableMesh.position.set(circuitCenter.x, -matThickness - tableThickness / 2, circuitCenter.z);
    tableMesh.receiveShadow = true;
    tableGroup.add(tableMesh);

    scene.add(tableGroup);
  }

  /* ======================================================================
     4. STÜDYO IŞIKLANDIRMASI (STUDIO LIGHTING)
     ====================================================================== */
  function setupLighting() {
    // 1. Hemisferik Ortam Işığı (Gökyüzü mavi-beyaz gün ışığı, zemin sıcak yansıma)
    lights.hemi = new THREE.HemisphereLight(0xe8f2ff, 0x181c22, 0.75);
    lights.hemi.position.set(0, 500, 0);
    scene.add(lights.hemi);

    // 2. Ana Işık (Key Light) - Yumuşak ve belirgin gölgeler
    lights.key = new THREE.DirectionalLight(0xffffff, 1.35);
    lights.key.position.set(350, 520, 300);
    lights.key.castShadow = true;
    lights.key.shadow.mapSize.width = 2048;
    lights.key.shadow.mapSize.height = 2048;
    lights.key.shadow.camera.near = 50;
    lights.key.shadow.camera.far = 1800;
    lights.key.shadow.camera.left = -650;
    lights.key.shadow.camera.right = 650;
    lights.key.shadow.camera.top = 650;
    lights.key.shadow.camera.bottom = -650;
    lights.key.shadow.bias = -0.0004;
    lights.key.shadow.radius = 2.5;
    scene.add(lights.key);

    // 3. Dolgu Işığı (Fill Light) - Gölgeleri yumuşatan sıcak ikincil ışık
    lights.fill = new THREE.DirectionalLight(0xffebd8, 0.65);
    lights.fill.position.set(-350, 380, -200);
    lights.fill.castShadow = false;
    scene.add(lights.fill);

    // 4. Kenar / Yansıma Işığı (Rim Light) - Çip ve pin kenarlarını vurgular
    lights.rim = new THREE.DirectionalLight(0xd4e8ff, 0.5);
    lights.rim.position.set(0, 320, -500);
    lights.rim.castShadow = false;
    scene.add(lights.rim);

    // 5. Genel Ortam Işığı (Ambient)
    lights.amb = new THREE.AmbientLight(0xffffff, 0.22);
    scene.add(lights.amb);
  }

  /* ======================================================================
     5. GENEL YEDEK PARÇA MODELİ (FALLBACK GENERIC PART)
     ====================================================================== */
  function createGenericPart(P) {
    const d = (window.Devre && window.Devre.LIB[P.type]) || { w: 40, h: 40, n: P.type, pins: [] };
    const w = d.w || 40;
    const h = d.h || 40;
    const thickness = 5.0;

    const group = new THREE.Group();
    group.name = `part_${P.id}`;
    group.userData = { isPart: true, partId: P.id, part: P };

    // Gövde dokusu (Silkscreen etiket)
    const tex = helpers.createTextTexture(P.ref || 'U?', {
      width: 256,
      height: 128,
      bg: '#1b1d22',
      color: '#00d2ff',
      border: '#3a414b',
      fontSize: 34,
      subText: d.n || P.type
    });

    const topMat = new THREE.MeshStandardMaterial({
      map: tex,
      roughness: 0.6,
      metalness: 0.15
    });

    const geom = new THREE.BoxGeometry(w - 2, thickness, h - 2);
    const mats = [
      materials.chipBody,
      materials.chipBody,
      topMat,
      materials.chipBody,
      materials.chipBody,
      materials.chipBody
    ];

    const body = new THREE.Mesh(geom, mats);
    body.position.set(w / 2, thickness / 2, h / 2);
    body.castShadow = true;
    body.receiveShadow = true;
    body.userData = { isPart: true, partId: P.id, part: P };
    group.add(body);

    // Pinler
    const pinGeom = new THREE.CylinderGeometry(1.2, 1.2, 5.5, 12);
    (d.pins || []).forEach((pin, i) => {
      const pinMesh = new THREE.Mesh(pinGeom, materials.metalSilver);
      pinMesh.position.set(pin.x, 2.75, pin.y);
      pinMesh.castShadow = true;
      pinMesh.userData = {
        isPin: true,
        partId: P.id,
        pinIndex: i,
        pinName: pin.n || `${i}`,
        part: P
      };
      group.add(pinMesh);
      interactiveObjects.push(pinMesh);
    });

    interactiveObjects.push(body);
    return group;
  }

  /* ======================================================================
     6. PARÇA KONUM VE ROTASYON MATEMATİĞİ
     ====================================================================== */
  function applyPartTransform(group, P) {
    const d = (window.Devre && window.Devre.LIB[P.type]) || { w: 40, h: 40 };
    const w = d.w || 40;
    const h = d.h || 40;
    const r = (P.r || 0) & 3;

    // 2D şemadaki rotasyon ofseti ile 1:1 uyum
    const o = r === 0 ? [0, 0] : r === 1 ? [h, 0] : r === 2 ? [w, h] : [0, w];
    group.position.set(P.x + o[0], 0, P.y + o[1]);
    group.rotation.y = -r * (Math.PI / 2);
  }

  /* ======================================================================
     7. BELGEDEN SENKRONİZASYON (syncFromDoc)
     ====================================================================== */
  function syncFromDoc() {
    const editor = window.DevreEditor;
    const doc = editor ? editor.doc : null;
    if (!doc || !scene) return;

    // Eski parçaları temizle
    interactiveObjects.length = 0;
    partMeshes.clear();
    while (partsGroup.children.length > 0) {
      const obj = partsGroup.children[0];
      partsGroup.remove(obj);
      if (obj.geometry) obj.geometry.dispose();
    }

    if (!doc.parts || doc.parts.length === 0) {
      if (Devre3D.Wires && typeof Devre3D.Wires.sync === 'function') {
        Devre3D.Wires.sync([]);
      }
      return;
    }

    // Devre merkezini ve sınırlarını hesapla
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    doc.parts.forEach(P => {
      const b = (window.Devre && window.Devre.partBox) ? window.Devre.partBox(P) : [P.x, P.y, 40, 40];
      minX = Math.min(minX, b[0]);
      minY = Math.min(minY, b[1]);
      maxX = Math.max(maxX, b[0] + b[2]);
      maxY = Math.max(maxY, b[1] + b[3]);
    });

    const cX = (minX + maxX) / 2;
    const cZ = (minY + maxY) / 2;
    circuitCenter = { x: cX, y: 0, z: cZ };

    // Masayı devreye göre orantılı ayarla (Gereksiz devasa boyut yerine şık kesim matı)
    const matW = Math.max(680, Math.min(1800, (maxX - minX) + 260));
    const matH = Math.max(500, Math.min(1300, (maxY - minY) + 200));
    setupWorkbench(matW, matH);

    // OrbitControls hedefini hemen devre merkezine sabitle (0,0,0 etrafında savrulmayı önler)
    if (controls && !isCameraTweening) {
      controls.target.set(cX, 12, cZ);
    }

    // Her parçayı 3D olarak oluştur
    doc.parts.forEach(P => {
      let partGroup = null;
      let updateFn = null;
      const modelDef = Devre3D.models[P.type];

      if (typeof modelDef === 'function') {
        try {
          const res = modelDef(P, THREE, helpers);
          if (res && res.group) {
            partGroup = res.group;
            updateFn = res.update || (partGroup.userData && partGroup.userData.update);
            if (typeof res.getPinLocalPos === 'function') partGroup.getPinLocalPos = res.getPinLocalPos;
            if (typeof res.getPinWorldPos === 'function') partGroup.getPinWorldPos = res.getPinWorldPos;
          } else if (res && res.isObject3D) {
            partGroup = res;
            updateFn = (partGroup.userData && partGroup.userData.update) || (typeof partGroup.update === 'function' ? partGroup.update : null);
          } else {
            partGroup = res;
            updateFn = (partGroup && partGroup.update) || (partGroup && partGroup.userData && partGroup.userData.update);
          }
        } catch (e) {
          console.warn(`[Devre3D] ${P.type} modeli oluşturulurken hata:`, e);
          partGroup = createGenericPart(P);
        }
      } else if (modelDef && typeof modelDef.build === 'function') {
        try {
          const res = modelDef.build(P, THREE, helpers);
          if (res && res.group) {
            partGroup = res.group;
            updateFn = res.update || (partGroup.userData && partGroup.userData.update);
            if (typeof res.getPinLocalPos === 'function') partGroup.getPinLocalPos = res.getPinLocalPos;
            if (typeof res.getPinWorldPos === 'function') partGroup.getPinWorldPos = res.getPinWorldPos;
          } else if (res && res.isObject3D) {
            partGroup = res;
            updateFn = (partGroup.userData && partGroup.userData.update) || (typeof partGroup.update === 'function' ? partGroup.update : null);
          } else {
            partGroup = res;
            updateFn = (partGroup && partGroup.update) || (partGroup && partGroup.userData && partGroup.userData.update);
          }
        } catch (e) {
          console.warn(`[Devre3D] ${P.type} build hatası:`, e);
          partGroup = createGenericPart(P);
        }
      } else {
        partGroup = createGenericPart(P);
      }

      if (partGroup) {
        applyPartTransform(partGroup, P);
        partsGroup.add(partGroup);

        // Etkileşim için pinleri kaydet
        partGroup.traverse(child => {
          if (child.userData && (child.userData.isPin || child.userData.isPart)) {
            interactiveObjects.push(child);
          }
        });

        partMeshes.set(P.id, {
          group: partGroup,
          part: P,
          update: updateFn
        });
      }
    });

    // Kabloları senkronize et
    if (Devre3D.Wires && typeof Devre3D.Wires.sync === 'function') {
      Devre3D.Wires.sync(doc.wires);
    }

    // 3D Bilgi panelini güncelle
    updateInfoHUD();
  }

  /* ======================================================================
     8. KAMERA KONTROLLERİ VE ANİMASYONLARI
     ====================================================================== */
  let currentTweenCancel = null;

  function animateCameraTo(targetPos, targetLookAt, duration = 480) {
    if (!camera || !controls) return;
    if (currentTweenCancel) {
      currentTweenCancel();
      currentTweenCancel = null;
    }

    isCameraTweening = true;
    let cancelled = false;
    currentTweenCancel = () => {
      cancelled = true;
      isCameraTweening = false;
    };

    const startPos = camera.position.clone();
    const startTarget = controls.target.clone();
    const startTime = performance.now();

    function easeOutCubic(t) {
      return 1 - Math.pow(1 - t, 3);
    }

    function tweenStep(now) {
      if (cancelled) return;
      const elapsed = now - startTime;
      const progress = Math.min(1, elapsed / duration);
      const ease = easeOutCubic(progress);

      camera.position.lerpVectors(startPos, targetPos, ease);
      controls.target.lerpVectors(startTarget, targetLookAt, ease);
      controls.update();

      if (progress < 1) {
        requestAnimationFrame(tweenStep);
      } else {
        isCameraTweening = false;
        currentTweenCancel = null;
        camera.position.copy(targetPos);
        controls.target.copy(targetLookAt);
        controls.update();
      }
    }

    requestAnimationFrame(tweenStep);
  }

  function setCameraPreset(preset) {
    activeCameraPreset = preset;
    const cx = circuitCenter.x;
    const cz = circuitCenter.z;

    // HUD buton aktiflik durumunu güncelle
    document.querySelectorAll('.dv-3d-hud-btn').forEach(btn => {
      btn.classList.remove('active');
    });
    const activeBtn = document.getElementById(`dv-3d-btn-${preset}`);
    if (activeBtn) activeBtn.classList.add('active');

    const editor = window.DevreEditor;
    const doc = editor ? editor.doc : null;
    let span = 320;
    if (doc && doc.parts && doc.parts.length > 0) {
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      doc.parts.forEach(P => {
        const b = (window.Devre && window.Devre.partBox) ? window.Devre.partBox(P) : [P.x, P.y, 40, 40];
        minX = Math.min(minX, b[0]);
        minY = Math.min(minY, b[1]);
        maxX = Math.max(maxX, b[0] + b[2]);
        maxY = Math.max(maxY, b[1] + b[3]);
      });
      span = Math.max(maxX - minX, maxY - minY, 200);
    }
    const dist = Math.max(220, span * 1.05);

    let targetCamPos = new THREE.Vector3();
    let targetLook = new THREE.Vector3(cx, 10, cz);

    switch (preset) {
      case 'iso':
        // Gerçekçi ve yakın izometrik perspektif (Learn Arduino kalibrasyonu)
        targetCamPos.set(cx + dist * 0.72, dist * 0.76, cz + dist * 0.72);
        break;
      case 'top':
        // Kuşbakışı dik açı
        targetCamPos.set(cx, dist * 1.35, cz + 0.1);
        break;
      case 'front':
        // Önden masa hizası bakış açısı
        targetCamPos.set(cx, dist * 0.28, cz + dist * 1.05);
        targetLook.set(cx, 16, cz);
        break;
      case 'orbit':
        // Serbest mod: mevcut konumu korur
        return;
      case 'reset':
      default:
        fitCircuit(false);
        return;
    }

    animateCameraTo(targetCamPos, targetLook, 480);
  }

  function fitCircuit(immediate = false) {
    const editor = window.DevreEditor;
    const doc = editor ? editor.doc : null;
    const cx = circuitCenter.x;
    const cz = circuitCenter.z;

    let span = 320;
    if (doc && doc.parts && doc.parts.length > 0) {
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      doc.parts.forEach(P => {
        const b = (window.Devre && window.Devre.partBox) ? window.Devre.partBox(P) : [P.x, P.y, 40, 40];
        minX = Math.min(minX, b[0]);
        minY = Math.min(minY, b[1]);
        maxX = Math.max(maxX, b[0] + b[2]);
        maxY = Math.max(maxY, b[1] + b[3]);
      });
      span = Math.max(maxX - minX, maxY - minY, 200);
    }

    // Devreyi ekranın yaklaşık %70-75'ini dolduracak yakınlıkta kadrajla
    const dist = Math.max(220, span * 1.05);
    const targetPos = new THREE.Vector3(cx + dist * 0.72, dist * 0.76, cz + dist * 0.72);
    const targetLook = new THREE.Vector3(cx, 10, cz);

    if (immediate) {
      if (currentTweenCancel) currentTweenCancel();
      isCameraTweening = false;
      camera.position.copy(targetPos);
      controls.target.copy(targetLook);
      controls.update();
    } else {
      animateCameraTo(targetPos, targetLook, 480);
    }
  }

  /* ======================================================================
     9. HUD VE RAYCASTING (TOOLTIP & PIN BİLGİSİ)
     ====================================================================== */
  const raycaster = new THREE.Raycaster();
  const mouse = new THREE.Vector2();

  function setupInteractions() {
    // Devre3D.Interact zengin etkileşim modülü varsa çakışmayı önlemek için basit tooltip'i pas geç
    if (Devre3D.Interact && typeof Devre3D.Interact.init === 'function') return;
    const tipEl = document.getElementById('dv-3d-pin-tip');
    if (!container || !tipEl) return;

    container.addEventListener('pointermove', e => {
      if (!Devre3D.active || isCameraTweening) return;

      const rect = container.getBoundingClientRect();
      mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;

      raycaster.setFromCamera(mouse, camera);
      const intersects = raycaster.intersectObjects(interactiveObjects, false);

      if (intersects.length > 0) {
        const hit = intersects[0].object;
        const u = hit.userData;

        if (u && u.isPin) {
          const P = u.part;
          const v = (P && P._vs && P._vs[u.pinIndex] != null) ? P._vs[u.pinIndex] : null;
          const i = (P && P._is && P._is[u.pinIndex] != null) ? P._is[u.pinIndex] : null;

          let valHtml = '';
          if (v !== null || i !== null) {
            valHtml = `<div class="tip-metrics">
              ${v !== null ? `<span class="tip-v">${v.toFixed(2)} V</span>` : ''}
              ${i !== null ? `<span class="tip-i">${(i * 1000).toFixed(1)} mA</span>` : ''}
            </div>`;
          }

          tipEl.innerHTML = `
            <div class="tip-pin">📌 Pin: ${u.pinName || u.pinIndex}</div>
            <div class="tip-part">${P ? P.ref : ''} (${(P && window.Devre.LIB[P.type]) ? window.Devre.LIB[P.type].n : ''})</div>
            ${valHtml}
          `;
          tipEl.style.left = `${e.clientX - rect.left}px`;
          tipEl.style.top = `${e.clientY - rect.top}px`;
          tipEl.style.display = 'block';
          return;
        } else if (u && u.isPart) {
          const P = u.part;
          const lib = (P && window.Devre.LIB[P.type]) || {};
          tipEl.innerHTML = `
            <div class="tip-pin">📦 ${P.ref}</div>
            <div class="tip-part">${lib.n || P.type}</div>
          `;
          tipEl.style.left = `${e.clientX - rect.left}px`;
          tipEl.style.top = `${e.clientY - rect.top}px`;
          tipEl.style.display = 'block';
          return;
        }
      }

      tipEl.style.display = 'none';
    });

    container.addEventListener('pointerleave', () => {
      tipEl.style.display = 'none';
    });
  }

  function setupHUDControls() {
    // 3D Görünüm Aç/Kapa Butonu (Toolbar)
    const btnToggle = document.getElementById('dv-btn-3d');
    if (btnToggle) {
      btnToggle.addEventListener('click', () => {
        Devre3D.toggle();
      });
    }

    // Kamera HUD Butonları
    const btnIso = document.getElementById('dv-3d-btn-iso');
    if (btnIso) btnIso.addEventListener('click', () => setCameraPreset('iso'));

    const btnTop = document.getElementById('dv-3d-btn-top');
    if (btnTop) btnTop.addEventListener('click', () => setCameraPreset('top'));

    const btnFront = document.getElementById('dv-3d-btn-front');
    if (btnFront) btnFront.addEventListener('click', () => setCameraPreset('front'));

    const btnOrbit = document.getElementById('dv-3d-btn-orbit');
    if (btnOrbit) btnOrbit.addEventListener('click', () => setCameraPreset('orbit'));

    const btnReset = document.getElementById('dv-3d-btn-reset');
    if (btnReset) btnReset.addEventListener('click', () => setCameraPreset('reset'));

    // Mat Kılavuz Aç/Kapat Butonu
    const btnGrid = document.getElementById('dv-3d-btn-grid');
    if (btnGrid) {
      btnGrid.addEventListener('click', () => {
        showGrid = !showGrid;
        btnGrid.classList.toggle('active', showGrid);
        if (matMesh) matMesh.visible = showGrid;
      });
    }

    // Gölgeleri Aç/Kapat Butonu
    const btnShadows = document.getElementById('dv-3d-btn-shadows');
    if (btnShadows) {
      btnShadows.addEventListener('click', () => {
        shadowsEnabled = !shadowsEnabled;
        btnShadows.classList.toggle('active', shadowsEnabled);
        renderer.shadowMap.enabled = shadowsEnabled;
        scene.traverse(obj => {
          if (obj.material) obj.material.needsUpdate = true;
        });
      });
    }

    // 3D Kabloları Düzenle Butonu (Yay yükseklikleri ve yanal yayılımı optimize et)
    let btnOrganize = document.getElementById('dv-3d-btn-organize-wires');
    if (!btnOrganize) {
      const hud = document.getElementById('dv-3d-hud');
      if (hud) {
        let group = hud.querySelector('.dv-3d-hud-group:last-child');
        if (!group) {
          group = document.createElement('div');
          group.className = 'dv-3d-hud-group';
          hud.appendChild(group);
        }
        btnOrganize = document.createElement('button');
        btnOrganize.className = 'dv-3d-hud-btn';
        btnOrganize.id = 'dv-3d-btn-organize-wires';
        btnOrganize.type = 'button';
        btnOrganize.title = '3D Kabloları Düzenle: Yay yüksekliklerini ve yanal yayılımı optimize et';
        btnOrganize.textContent = '⚡ Kabloları Düzenle';
        group.appendChild(btnOrganize);
      }
    }

    if (btnOrganize) {
      btnOrganize.addEventListener('click', () => {
        btnOrganize.classList.add('active');
        setTimeout(() => btnOrganize.classList.remove('active'), 600);
        if (window.Devre3D && window.Devre3D.Wires && typeof window.Devre3D.Wires.organizeWires === 'function') {
          window.Devre3D.Wires.organizeWires();
        } else if (window.Devre3D && typeof window.Devre3D.organizeWires === 'function') {
          window.Devre3D.organizeWires();
        }
      });
    }
  }

  function updateInfoHUD() {
    const infoEl = document.getElementById('dv-3d-info');
    if (!infoEl) return;
    const doc = window.DevreEditor ? window.DevreEditor.doc : null;
    const partCount = (doc && doc.parts) ? doc.parts.length : 0;
    const wireCount = (doc && doc.wires) ? doc.wires.length : 0;

    infoEl.innerHTML = `
      <div class="dv-3d-info-title">⚡ 3D Elektronik Masası</div>
      <div class="dv-3d-info-help">${partCount} parça · ${wireCount} kablo · Sol tık: Döndür · Sağ tık: Kaydır</div>
    `;
  }

  /* ======================================================================
     10. THREE.JS SAHNE VE RENDER DÖNGÜSÜ (INIT & RENDER)
     ====================================================================== */
  function init(containerElement) {
    if (renderer) return; // Zaten başlatılmışsa çık

    container = containerElement || document.getElementById('dv-3d-container');
    if (!container) return;

    // 1. Renderer Kurulumu (Gelişmiş ton eşleme ve yumuşak gölgeler)
    renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: false,
      powerPreference: 'high-performance'
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    const width = container.clientWidth || 800;
    const height = container.clientHeight || 600;
    renderer.setSize(width, height, false);

    // Renk uzayı ve gerçekçi tonlama
    if (THREE.SRGBColorSpace) {
      renderer.outputColorSpace = THREE.SRGBColorSpace;
    } else if (THREE.sRGBEncoding) {
      renderer.outputEncoding = THREE.sRGBEncoding;
    }
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.15;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    container.appendChild(renderer.domElement);

    // 2. Sahne
    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0e1217);

    // 3. Kamera (İzometrik varsayılan bakış açısı)
    camera = new THREE.PerspectiveCamera(35, width / height, 10, 5000);
    camera.position.set(340, 360, 360);

    // 4. OrbitControls (F1 simülasyonu kararlılığında pürüzsüz sönümleme ve kontrol)
    if (THREE.OrbitControls) {
      controls = new THREE.OrbitControls(camera, renderer.domElement);
      controls.enableDamping = true;
      controls.dampingFactor = 0.05; // F1 ile birebir aynı pürüzsüz atalet
      controls.rotateSpeed = 0.75;    // Aşırı hızlı kontrolsüz fırlamayı önler
      controls.panSpeed = 0.85;
      controls.zoomSpeed = 0.85;
      controls.screenSpacePanning = true;
      controls.minDistance = 60;
      controls.maxDistance = 2000;
      // Masanın altına girmeyi ve ters takla atmayı engelle
      controls.maxPolarAngle = Math.PI / 2 - 0.02;
      controls.minPolarAngle = 0.04;
      controls.autoRotate = false;
      controls.target.set(circuitCenter.x || 0, 12, circuitCenter.z || 0);

      // Kullanıcı fareye dokunduğu anda otomatik kamera animasyonunu hemen iptal et
      controls.addEventListener('start', () => {
        if (currentTweenCancel) currentTweenCancel();
        isCameraTweening = false;
      });
    }

    // 2D SVG çizim alanının fare ve tekerlek olaylarını kapmasını engelle
    container.addEventListener('pointerdown', e => e.stopPropagation());
    container.addEventListener('wheel', e => e.stopPropagation(), { passive: false });
    container.addEventListener('contextmenu', e => e.stopPropagation());

    // 5. Gruplar
    worldGroup = new THREE.Group();
    partsGroup = new THREE.Group();
    wiresGroup = new THREE.Group();
    worldGroup.add(partsGroup);
    worldGroup.add(wiresGroup);
    scene.add(worldGroup);

    // 6. Malzemeler, Işıklar, Çalışma Masası
    initMaterials();
    setupLighting();
    setupWorkbench();
    setupInteractions();
    setupHUDControls();

    // 7. Dışarıya referansları bağla
    Devre3D.scene = scene;
    Devre3D.camera = camera;
    Devre3D.renderer = renderer;
    Devre3D.controls = controls;
    Devre3D.container = container;
    Devre3D.partMeshes = partMeshes;
    Devre3D.partsGroup = partsGroup;
    Devre3D.wiresGroup = wiresGroup;
    Devre3D.worldGroup = worldGroup;

    // Yeniden boyutlandırma dinleyicisi
    window.addEventListener('resize', onResize);

    // ResizeObserver ile tam duyarlı ve esnek 3D tuval boyutlandırması
    if (typeof ResizeObserver !== 'undefined' && !resizeObserver) {
      resizeObserver = new ResizeObserver(() => {
        if (Devre3D.active) {
          onResize();
        }
      });
      resizeObserver.observe(container);
    }

    // Etkileşim modülü varsa başlat
    if (Devre3D.Interact && typeof Devre3D.Interact.init === 'function') {
      Devre3D.Interact.init(scene, camera, renderer, container);
    }

    // Editor kancaları
    hookEditor();
  }

  function onResize() {
    if (!container || !renderer || !camera) return;
    const w = container.clientWidth || 800;
    const h = container.clientHeight || 600;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h, false);
  }

  let lastTime = performance.now();
  function renderLoop(time) {
    if (!isRunning) return;
    animFrameId = requestAnimationFrame(renderLoop);

    const dt = Math.min(0.1, (time - lastTime) / 1000);
    lastTime = time;

    // OrbitControls güncellemesi
    if (controls) controls.update();

    // Dinamik parça güncellemeleri (dönen motor milleri, yanan LED'ler vb.)
    partMeshes.forEach(item => {
      if (item && typeof item.update === 'function') {
        try {
          item.update(item.part, THREE, dt);
        } catch (e) { }
      }
    });

    // Kablo simülasyonu / akım noktacıkları
    if (Devre3D.Wires && typeof Devre3D.Wires.update === 'function') {
      Devre3D.Wires.update(dt);
    }

    // Etkileşim güncellemesi
    if (Devre3D.Interact && typeof Devre3D.Interact.update === 'function') {
      Devre3D.Interact.update(dt);
    }

    renderer.render(scene, camera);
  }

  /* ======================================================================
     11. GÖRÜNÜM GEÇİŞİ (SHOW / HIDE / TOGGLE)
     ====================================================================== */
  function show() {
    if (!container) {
      init();
    }
    if (!container) return;

    Devre3D.active = true;
    container.style.display = 'block';

    const dvEl = document.getElementById('dv');
    if (dvEl) {
      dvEl.classList.add('mode-3d');
    }

    const btnToggle = document.getElementById('dv-btn-3d');
    if (btnToggle) {
      btnToggle.classList.add('active');
      btnToggle.innerHTML = '📐 2D Şema';
      btnToggle.title = '2D Şematik Çizim Moduna Geri Dön';
    }

    // Mikrodenetleyici kart veya hazır kod varsa sağ kod editörünü yan panelde açık tut
    const editor = window.DevreEditor;
    const doc = editor ? editor.doc : null;
    const hasBoard = doc && doc.parts && doc.parts.some(P => {
      const lib = window.Devre && window.Devre.LIB ? window.Devre.LIB[P.type] : null;
      return lib && lib.cat === 'kart';
    });

    if (hasBoard && dvEl) {
      dvEl.classList.add('code-open');
      dvEl.classList.add('ins-open');
      const bCode = document.getElementById('dv-btn-code');
      if (bCode) bCode.classList.add('on');
      if (editor && typeof editor.setTab === 'function') {
        editor.setTab('code');
      }
    }

    hookEditor();
    onResize();
    syncFromDoc();
    fitCircuit(true); // Açılışta doğrudan mükemmel izometrik kadraj (beklemesiz/titremesiz)

    // Grid genişleme animasyonu ve canvas boyutlandırma senkronizasyonu
    setTimeout(() => {
      onResize();
      fitCircuit(true);
    }, 180);

    isRunning = true;
    lastTime = performance.now();
    animFrameId = requestAnimationFrame(renderLoop);
  }

  function hide() {
    Devre3D.active = false;
    isRunning = false;
    if (animFrameId) {
      cancelAnimationFrame(animFrameId);
      animFrameId = null;
    }

    if (container) {
      container.style.display = 'none';
    }

    const dvEl = document.getElementById('dv');
    if (dvEl) {
      dvEl.classList.remove('mode-3d');
      dvEl.classList.remove('code-open');
    }

    const tipEl = document.getElementById('dv-3d-pin-tip');
    if (tipEl) tipEl.style.display = 'none';

    const btnToggle = document.getElementById('dv-btn-3d');
    if (btnToggle) {
      btnToggle.classList.remove('active');
      btnToggle.innerHTML = '🧊 3D Görünüm';
      btnToggle.title = '3D Gerçekçi Çalışma Masası Görünümüne Geç';
    }

    if (window.DevreEditor && typeof window.DevreEditor.fit === 'function') {
      window.DevreEditor.fit();
    }
  }

  function toggle() {
    if (Devre3D.active) {
      hide();
    } else {
      show();
    }
  }

  /* ======================================================================
     12. DEVRE EDİTÖRÜ KANCASI (HOOKS)
     ====================================================================== */
  function hookEditor() {
    const editor = window.DevreEditor;
    if (!editor) return;

    // Belge yüklendiğinde (load)
    const origLoad = editor.load;
    if (origLoad && !editor._hooked3DLoad) {
      editor.load = function (...args) {
        const res = origLoad.apply(this, args);
        if (Devre3D.active) {
          syncFromDoc();
          fitCircuit();
        }
        return res;
      };
      editor._hooked3DLoad = true;
    }

    // Devre derlendiğinde veya değiştiğinde (compile)
    const origCompile = editor.compile;
    if (origCompile && !editor._hooked3DCompile) {
      editor.compile = function (...args) {
        const res = origCompile.apply(this, args);
        if (Devre3D.active) {
          syncFromDoc();
        }
        return res;
      };
      editor._hooked3DCompile = true;
    }

    // Tab değişimi (setTab)
    const origSetTab = editor.setTab;
    if (origSetTab && !editor._hooked3DSetTab) {
      editor.setTab = function (tab) {
        const res = origSetTab.apply(this, arguments);
        if (Devre3D.active) {
          const dv = document.getElementById('dv');
          if (tab === 'code' && dv) {
            dv.classList.add('code-open');
            dv.classList.add('ins-open');
            const b = document.getElementById('dv-btn-code');
            if (b) b.classList.add('on');
          }
          setTimeout(() => {
            onResize();
            fitCircuit();
          }, 240);
        }
        return res;
      };
      editor._hooked3DSetTab = true;
    }

    // #dv grid animasyonu bittiğinde kamera ve render boyutunu tazele
    const dvEl = document.getElementById('dv');
    if (dvEl && !dvEl._hooked3DGrid) {
      dvEl.addEventListener('transitionend', (e) => {
        if (e.propertyName === 'grid-template-columns' && Devre3D.active) {
          onResize();
          fitCircuit();
        }
      });
      dvEl._hooked3DGrid = true;
    }

    // Kod ve Sekme butonları dinleyicileri
    const btnCode = document.getElementById('dv-btn-code');
    if (btnCode && !btnCode._hooked3D) {
      btnCode.addEventListener('click', () => {
        if (Devre3D.active) {
          setTimeout(() => {
            onResize();
            fitCircuit();
          }, 240);
        }
      });
      btnCode._hooked3D = true;
    }

    const rtabCode = document.getElementById('rtab-code');
    if (rtabCode && !rtabCode._hooked3D) {
      rtabCode.addEventListener('click', () => {
        if (Devre3D.active) {
          setTimeout(() => {
            onResize();
            fitCircuit();
          }, 240);
        }
      });
      rtabCode._hooked3D = true;
    }

    const rtabIns = document.getElementById('rtab-ins');
    if (rtabIns && !rtabIns._hooked3D) {
      rtabIns.addEventListener('click', () => {
        if (Devre3D.active) {
          setTimeout(() => {
            onResize();
            fitCircuit();
          }, 240);
        }
      });
      rtabIns._hooked3D = true;
    }

    const rtabExpand = document.getElementById('dv-rtab-expand');
    if (rtabExpand && !rtabExpand._hooked3D) {
      rtabExpand.addEventListener('click', () => {
        if (Devre3D.active) {
          setTimeout(() => {
            onResize();
            fitCircuit();
          }, 240);
        }
      });
      rtabExpand._hooked3D = true;
    }

    const rtabClose = document.getElementById('dv-rtab-close');
    if (rtabClose && !rtabClose._hooked3D) {
      rtabClose.addEventListener('click', () => {
        if (Devre3D.active) {
          setTimeout(() => {
            onResize();
            fitCircuit();
          }, 240);
        }
      });
      rtabClose._hooked3D = true;
    }

    // Simülasyon Çalıştır / Durdur senkronu
    const runBtn = document.querySelector('#dv-tb [data-act="run"]');
    if (runBtn && !runBtn._hooked3DRun) {
      runBtn.addEventListener('click', () => {
        const statusTxt = document.getElementById('code-status-txt');
        const codeBadge = document.getElementById('dv-code-badge');
        const interp = editor.interp || (window.Devre && window.Devre.interp);
        setTimeout(() => {
          const isRunning = editor.running !== undefined ? editor.running : runBtn.classList.contains('on');
          if (statusTxt && interp) {
            if (!isRunning && interp.running) {
              statusTxt.textContent = '❚❚ Simülasyon duraklatıldı (Kod beklemede)';
              if (codeBadge) codeBadge.className = 'dv-code-badge';
            } else if (isRunning && interp.running) {
              statusTxt.textContent = `▶ Çalışıyor · ${interp.boardPart ? interp.boardPart.ref : 'Kart'}`;
              if (codeBadge) codeBadge.className = 'dv-code-badge running';
            }
          }
        }, 50);
      });
      runBtn._hooked3DRun = true;
    }
  }

  // Pin dünya koordinatlarını döndüren API (devre-3d-wires ve interact için)
  Devre3D.getPinWorldPosition = function (partId, pinIndex) {
    const editor = window.DevreEditor;
    const doc = editor ? editor.doc : null;
    if (!doc || !window.Devre || !window.Devre.pinPos) {
      return new THREE.Vector3(0, 5, 0);
    }
    const P = doc.parts.find(p => p.id === partId);
    if (!P) return new THREE.Vector3(0, 5, 0);

    const [px, pz] = window.Devre.pinPos(P, pinIndex);
    let py = 5.0; // Varsayılan pin yüksekliği (masadan mm)

    const meshObj = partMeshes.get(P.id);
    if (meshObj && meshObj.pinHeights && meshObj.pinHeights[pinIndex] != null) {
      py = meshObj.pinHeights[pinIndex];
    }
    return new THREE.Vector3(px, py, pz);
  };

  // Dışa aktarılan metodlar
  Devre3D.init = init;
  Devre3D.show = show;
  Devre3D.hide = hide;
  Devre3D.toggle = toggle;
  Devre3D.render = renderLoop;
  Devre3D.syncFromDoc = syncFromDoc;
  Devre3D.setCameraPreset = setCameraPreset;
  Devre3D.fitCircuit = fitCircuit;
  Devre3D.onResize = onResize;
  Devre3D.animateCameraTo = animateCameraTo;
  Devre3D.active = false;

  // DOM Yüklendiğinde başlatma hazırlığı
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      init();
    });
  } else {
    setTimeout(init, 50);
  }

})();
