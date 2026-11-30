/* =====================================================================
   Devre 3D Simülatörü · Geliştirme Kartları 3D Modelleri
   yigitozsoy.net için yüksek detaylı ve 100% kalibre Three.js kart modelleri:
   - Arduino: Uno R3, Uno R4 Minima, Mega 2560, Nano, Nano Every,
     Leonardo, Micro, Pro Mini 5V / 3.3V
   - ESP32: DevKit V1 (30 pin), DevKitC (38 pin), S3 DevKitC-1,
     C3 SuperMini, CAM (OV2640 kameralı)
   - ESP8266: NodeMCU (v2/v3), Wemos D1 Mini, ESP-01
   - STM32: Blue Pill (F103), Black Pill (F401/F411), Nucleo-F401RE
   - Raspberry Pi: Pico, Pico W (Wi-Fi kalkanlı)
   - Digispark ATtiny85 (doğrudan PCB USB fişli)

   Özellikler:
   1. Gerçekçi Kart Et Kalınlığı & Pahlı FR-4 PCB:
      - 1:1 ölçekli 1.6mm FR-4 kompozit gövde kalınlığı (6.8 birim)
      - Üçgen/pahlı yuvarlatılmış kart köşeleri ve gerçekçi lehim maskesi
   2. Fiziksel Distans Delikleri & Pirinç Distans Donanımı:
      - Shape.holes ile PCB'yi gerçek anlamda delip geçen distans delikleri
      - Üst ve alt altın kaplama annular lehim pedleri ve çevre koruma vias'ları
      - Kartın altında konumlanan 6-köşeli parlak pirinç altıgen distans ayakları
      - M3 montaj vidaları ve havşa yuvaları
   3. Gerçekçi 2.54mm Dişi Pin Başlıkları (Female Headers):
      - Arduino Uno, Mega, Leonardo ve Nucleo'da standart 8.5mm boy (34 birim)
      - Siyah PBT termoplastik gövde, üst pahlı kılavuz boğazı
      - Derin kare soket yuvası ve içinde altın/fosfor-bronz çift yapraklı yay kontakları
      - Jumper kablo giriş seviyesi ile 0mm hata ile hizalı
   4. Yüksek Çözünürlüklü Vektörel İpekbaskı (2048x1024+ Canvas):
      - Tüm pin etiketleri, Arduino/ST/Espressif/Raspberry Pi logoları
   ===================================================================== */

(function () {
  'use strict';

  window.Devre3D = window.Devre3D || {};
  window.Devre3D.models = window.Devre3D.models || {};
  window.Devre3D.registerModel = window.Devre3D.registerModel || function (type, factory) {
    window.Devre3D.models[type] = factory;
  };

  /* -------------------------------------------------------------------
     1. PAYLAŞILAN MALZEME ÖNBELLEĞİ (PBR MATERIALS)
     ------------------------------------------------------------------- */
  let _mats = null;
  function getMaterials(THREE) {
    if (_mats) return _mats;
    _mats = {
      // Lehim maskeleri (Özgün renkler)
      pcbUno: new THREE.MeshStandardMaterial({ color: 0x006d75, roughness: 0.32, metalness: 0.08 }),
      pcbBlack: new THREE.MeshStandardMaterial({ color: 0x141518, roughness: 0.40, metalness: 0.06 }),
      pcbGreen: new THREE.MeshStandardMaterial({ color: 0x0c542a, roughness: 0.34, metalness: 0.08 }),
      pcbWhite: new THREE.MeshStandardMaterial({ color: 0xedf0f4, roughness: 0.42, metalness: 0.04 }),
      pcbBluePill: new THREE.MeshStandardMaterial({ color: 0x16468e, roughness: 0.36, metalness: 0.07 }),
      pcbNanoBlue: new THREE.MeshStandardMaterial({ color: 0x12528a, roughness: 0.36, metalness: 0.07 }),
      pcbPurple: new THREE.MeshStandardMaterial({ color: 0x241632, roughness: 0.38, metalness: 0.07 }),
      pcbDigispark: new THREE.MeshStandardMaterial({ color: 0x163e78, roughness: 0.38, metalness: 0.08 }),
      pcbProMiniRed: new THREE.MeshStandardMaterial({ color: 0xa81c22, roughness: 0.38, metalness: 0.07 }),

      // Metaller
      metalBrass: new THREE.MeshStandardMaterial({ color: 0xcda235, roughness: 0.25, metalness: 0.90 }), // Pirinç distans
      metalSilver: new THREE.MeshStandardMaterial({ color: 0xdcdedf, metalness: 0.90, roughness: 0.20 }),
      metalChrome: new THREE.MeshStandardMaterial({ color: 0xf0f0f0, metalness: 0.96, roughness: 0.10 }),
      metalGold: new THREE.MeshStandardMaterial({ color: 0xd8b13c, metalness: 0.88, roughness: 0.24 }),
      metalCopper: new THREE.MeshStandardMaterial({ color: 0xc87533, metalness: 0.82, roughness: 0.30 }),
      metalTin: new THREE.MeshStandardMaterial({ color: 0xc4c8cc, metalness: 0.80, roughness: 0.28 }),
      metalDarkSteel: new THREE.MeshStandardMaterial({ color: 0x2d3138, metalness: 0.85, roughness: 0.35 }),

      // Plastikler ve Gövdeler
      plasticBlack: new THREE.MeshStandardMaterial({ color: 0x161619, roughness: 0.72, metalness: 0.08 }),
      plasticDarkGray: new THREE.MeshStandardMaterial({ color: 0x28282c, roughness: 0.65, metalness: 0.10 }),
      plasticCavity: new THREE.MeshBasicMaterial({ color: 0x060608 }), // Dişi soket iç derinlik
      plasticCream: new THREE.MeshStandardMaterial({ color: 0xe8e4d0, roughness: 0.55, metalness: 0.05 }),
      jumperYellow: new THREE.MeshStandardMaterial({ color: 0xe0b420, roughness: 0.45, metalness: 0.10 }),
      ceramicCaramel: new THREE.MeshStandardMaterial({ color: 0xc69255, roughness: 0.50, metalness: 0.05 }),

      // Buton renkleri
      btnPlungerRed: new THREE.MeshStandardMaterial({ color: 0xcc292b, roughness: 0.40, metalness: 0.05 }),
      btnPlungerYellow: new THREE.MeshStandardMaterial({ color: 0xe6b800, roughness: 0.40, metalness: 0.05 }),
      btnPlungerBlue: new THREE.MeshStandardMaterial({ color: 0x1976d2, roughness: 0.40, metalness: 0.05 }),
      btnPlungerBlack: new THREE.MeshStandardMaterial({ color: 0x1a1a1a, roughness: 0.45, metalness: 0.05 }),
      btnPlungerWhite: new THREE.MeshStandardMaterial({ color: 0xf0f0f0, roughness: 0.40, metalness: 0.05 }),

      // Optik & Kamera
      lensGlass: new THREE.MeshStandardMaterial({ color: 0x112233, roughness: 0.10, metalness: 0.20 }),
      cameraRibbon: new THREE.MeshStandardMaterial({ color: 0xc8963e, roughness: 0.50, metalness: 0.30 })
    };
    return _mats;
  }

  /* -------------------------------------------------------------------
     2. DİNAMİK YÜKSEK ÇÖZÜNÜRLÜKLÜ İPEKBASKI DOKUSU (SILKSCREEN)
     2048x1024+ çözünürlük ile kristal netliğinde pin etiketleri ve grafikler.
     ------------------------------------------------------------------- */
  function createSilkscreenTexture(THREE, boardType, w, h, bgCol, libPins, holes) {
    if (typeof document === 'undefined') return null;
    try {
      const cw = 2048;
      const ch = Math.max(1024, Math.round(2048 * (h / w)));
      const canvas = document.createElement('canvas');
      canvas.width = cw;
      canvas.height = ch;
      const ctx = canvas.getContext('2d');
      if (!ctx) return null;

      const toX = x => (x / w) * cw;
      const toY = y => (y / h) * ch;
      const toS = s => (s / w) * cw;

      // 1. Zemin Solder Mask Boyama
      ctx.fillStyle = bgCol || '#006d75';
      ctx.fillRect(0, 0, cw, ch);

      // 2. Bakır İletken Yollar (Subtle Trace Aesthetics)
      ctx.save();
      ctx.strokeStyle = bgCol === '#141518' ? '#202026' : (bgCol === '#edf0f4' ? '#d8dae0' : 'rgba(255,255,255,0.06)');
      ctx.lineWidth = toS(1.8);
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';

      for (let i = 1; i <= 6; i++) {
        ctx.beginPath();
        ctx.moveTo(toX(20 + i * 25), toY(20));
        ctx.lineTo(toX(50 + i * 25), toY(h * 0.45));
        ctx.lineTo(toX(w * 0.55), toY(h * 0.45 + i * 12));
        ctx.stroke();
      }
      ctx.restore();

      // 3. Montaj Deliklerini Şeffaflaştır (Destination-out ile gerçek delik)
      const holeList = holes || [];
      if (holeList.length) {
        ctx.save();
        ctx.globalCompositeOperation = 'destination-out';
        holeList.forEach(hole => {
          const hr = hole.r || 6.8;
          ctx.beginPath();
          ctx.arc(toX(hole.x), toY(hole.z), toS(hr), 0, Math.PI * 2);
          ctx.fill();
        });
        ctx.restore();

        // Delik Çevresi Altın Halka ve Koruma Çemberi
        ctx.save();
        holeList.forEach(hole => {
          const hr = hole.r || 6.8;
          const padR = hr + 4.5;
          // Altın halka
          ctx.strokeStyle = '#d4af37';
          ctx.lineWidth = toS(padR - hr);
          ctx.beginPath();
          ctx.arc(toX(hole.x), toY(hole.z), toS((hr + padR) / 2), 0, Math.PI * 2);
          ctx.stroke();

          // Dış kesikli distans oturma dairesi
          ctx.strokeStyle = (boardType.indexOf('nucleo') >= 0) ? '#181818' : 'rgba(255,255,255,0.7)';
          ctx.lineWidth = toS(0.8);
          ctx.setLineDash([toS(2.0), toS(2.0)]);
          ctx.beginPath();
          ctx.arc(toX(hole.x), toY(hole.z), toS(padR + 2.5), 0, Math.PI * 2);
          ctx.stroke();
          ctx.setLineDash([]);
        });
        ctx.restore();
      }

      // 4. Altın Kaplama Ground Vias
      ctx.fillStyle = '#d4af37';
      const vias = [
        [w * 0.15, h * 0.2], [w * 0.18, h * 0.22], [w * 0.28, h * 0.75],
        [w * 0.32, h * 0.78], [w * 0.72, h * 0.25], [w * 0.85, h * 0.65],
        [w * 0.92, h * 0.4], [w * 0.08, h * 0.85]
      ];
      vias.forEach(([vx, vy]) => {
        ctx.beginPath();
        ctx.arc(toX(vx), toY(vy), toS(1.8), 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = '#111111';
        ctx.beginPath();
        ctx.arc(toX(vx), toY(vy), toS(0.9), 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = '#d4af37';
      });

      // 5. İpekbaskı Beyaz Çizgiler & Metinler
      const isLightBoard = (boardType.indexOf('nucleo') >= 0);
      ctx.fillStyle = isLightBoard ? '#181818' : '#ffffff';
      ctx.strokeStyle = isLightBoard ? '#181818' : '#ffffff';
      ctx.lineWidth = Math.max(2, toS(0.8));

      // Dış Çerçeve Çizgisi
      const mPad = toS(3.0);
      const bRad = toS(6.0);
      ctx.beginPath();
      if (typeof ctx.roundRect === 'function') {
        ctx.roundRect(mPad, mPad, cw - mPad * 2, ch - mPad * 2, bRad);
      } else {
        ctx.rect(mPad, mPad, cw - mPad * 2, ch - mPad * 2);
      }
      ctx.stroke();

      // -------------------------------------------------------------
      // KART TİPİNE GÖRE ÖZEL GRAFİKLER
      // -------------------------------------------------------------
      if (boardType === 'arduino-uno' || boardType === 'arduino-uno-r4' || boardType === 'arduino-leonardo') {
        // Header Çerçeveleri
        ctx.lineWidth = toS(0.8);
        // Üst header kutuları
        ctx.strokeRect(toX(95), toY(2.8), toS(102), toS(9.4));
        ctx.strokeRect(toX(205), toY(2.8), toS(82), toS(9.4));
        // Alt header kutuları
        ctx.strokeRect(toX(115), toY(197.8), toS(82), toS(9.4));
        ctx.strokeRect(toX(205), toY(197.8), toS(62), toS(9.4));

        // Bölüm Başlıkları
        ctx.font = `bold ${Math.round(toS(4.2))}px monospace`;
        ctx.fillText('DIGITAL (PWM ~)', toX(120), toY(24));
        ctx.fillText('POWER', toX(135), toY(188));
        ctx.fillText('ANALOG IN', toX(210), toY(188));

        // Üst Pin Etiketleri
        ctx.font = `bold ${Math.round(toS(3.4))}px monospace`;
        ctx.textAlign = 'center';
        const topLabels = {
          100: 'SCL', 110: 'SDA', 120: 'AREF', 130: 'GND',
          140: '13', 150: '12', 160: '~11', 170: '~10', 180: '~9', 190: '8',
          210: '7', 220: '~6', 230: '~5', 240: '4', 250: '~3', 260: '2',
          270: 'TX>1', 280: 'RX<0'
        };
        for (const px in topLabels) {
          ctx.fillText(topLabels[px], toX(Number(px)), toY(16));
        }

        // Alt Pin Etiketleri
        const botLabels = {
          120: 'NC', 130: 'IOREF', 140: 'RESET', 150: '3V3', 160: '5V',
          170: 'GND', 180: 'GND', 190: 'VIN',
          210: 'A0', 220: 'A1', 230: 'A2', 240: 'A3', 250: 'A4', 260: 'A5'
        };
        for (const px in botLabels) {
          ctx.fillText(botLabels[px], toX(Number(px)), toY(194));
        }

        // Kart Başlığı ve Logo
        ctx.textAlign = 'left';
        ctx.font = `900 ${Math.round(toS(9.0))}px sans-serif`;
        ctx.fillText('ARDUINO', toX(115), toY(76));

        ctx.font = `900 ${Math.round(toS(7.2))}px sans-serif`;
        const subName = boardType === 'arduino-uno-r4' ? 'UNO R4' : boardType === 'arduino-leonardo' ? 'LEONARDO' : 'UNO';
        ctx.fillText(subName, toX(115), toY(86));

        ctx.font = `bold ${Math.round(toS(2.8))}px sans-serif`;
        ctx.fillText('MADE IN ITALY', toX(115), toY(92));

        // Arduino Infinity Logosu
        const infCX1 = toX(86), infCX2 = toX(102), infCY = toY(80), infR = toS(6.2);
        ctx.lineWidth = toS(1.2);
        ctx.beginPath();
        ctx.arc(infCX1, infCY, infR, 0, Math.PI * 2);
        ctx.arc(infCX2, infCY, infR, 0, Math.PI * 2);
        ctx.stroke();

        ctx.font = `bold ${Math.round(toS(4.5))}px sans-serif`;
        ctx.textAlign = 'center';
        ctx.fillText('−', infCX1, infCY + toS(1.5));
        ctx.fillText('+', infCX2, infCY + toS(1.5));

        // Açık Kaynak Donanım Dişli Logosu
        const gearX = toX(245), gearY = toY(76);
        ctx.beginPath();
        ctx.arc(gearX, gearY, toS(4.5), 0, Math.PI * 2);
        ctx.stroke();
        ctx.beginPath();
        ctx.arc(gearX, gearY, toS(1.8), 0, Math.PI * 2);
        ctx.fill();

        // Çip Soketi Çerçevesi
        ctx.textAlign = 'center';
        if (boardType === 'arduino-uno') {
          ctx.lineWidth = toS(0.8);
          ctx.strokeRect(toX(105), toY(108), toS(90), toS(24));
          ctx.beginPath();
          ctx.arc(toX(105), toY(120), toS(3.5), -Math.PI / 2, Math.PI / 2);
          ctx.stroke();
          ctx.font = `bold ${Math.round(toS(3.4))}px monospace`;
          ctx.fillText('ATMEGA328P-PU', toX(150), toY(121));
        } else if (boardType === 'arduino-uno-r4') {
          ctx.strokeRect(toX(135), toY(105), toS(30), toS(30));
          ctx.font = `bold ${Math.round(toS(3.4))}px monospace`;
          ctx.fillText('RA4M1 48MHz', toX(150), toY(121));
        } else {
          ctx.strokeRect(toX(138), toY(108), toS(24), toS(24));
          ctx.font = `bold ${Math.round(toS(3.4))}px monospace`;
          ctx.fillText('ATMEGA32U4', toX(150), toY(121));
        }

        // LED Etiketleri
        ctx.font = `bold ${Math.round(toS(2.8))}px monospace`;
        ctx.textAlign = 'left';
        ctx.fillText('ON', toX(268), toY(66));
        ctx.fillText('L', toX(138), toY(66));
        ctx.fillText('TX', toX(128), toY(88));
        ctx.fillText('RX', toX(128), toY(100));

        // Kristal ve Regülatör Çerçeveleri
        ctx.strokeRect(toX(78), toY(114), toS(20), toS(12));
        ctx.fillText('16.000', toX(80), toY(121));
        ctx.strokeRect(toX(56), toY(148), toS(18), toS(24));
        ctx.fillText('AMS1117', toX(58), toY(162));

        // Reset Butonu Çerçevesi
        ctx.beginPath();
        ctx.arc(toX(25), toY(22), toS(6.0), 0, Math.PI * 2);
        ctx.stroke();
        ctx.fillText('RESET', toX(18), toY(34));

      } else if (boardType === 'arduino-mega') {
        ctx.font = `bold ${Math.round(toS(4.5))}px monospace`;
        ctx.fillText('ARDUINO MEGA 2560', toX(130), toY(50));
        ctx.fillText('DIGITAL', toX(130), toY(20));
        ctx.fillText('POWER', toX(130), toY(360));
        ctx.fillText('COMMUNICATION', toX(300), toY(20));
        ctx.fillText('ANALOG IN', toX(230), toY(360));

      } else if (boardType.indexOf('esp32') >= 0) {
        ctx.font = `bold ${Math.round(toS(4.0))}px sans-serif`;
        ctx.fillText('ESPRESSIF', toX(16), toY(18));
        ctx.fillText('ESP32', toX(16), toY(28));
        ctx.font = `${Math.round(toS(2.8))}px monospace`;
        ctx.fillText('Wi-Fi + BT + BLE', toX(16), toY(36));

      } else if (boardType.indexOf('pico') >= 0) {
        ctx.font = `bold ${Math.round(toS(4.2))}px sans-serif`;
        ctx.fillText('Raspberry Pi Pico', toX(16), toY(20));
        ctx.font = `${Math.round(toS(2.8))}px monospace`;
        ctx.fillText('RP2040 Dual ARM', toX(16), toY(28));

      } else if (boardType.indexOf('bluepill') >= 0) {
        ctx.font = `bold ${Math.round(toS(4.0))}px sans-serif`;
        ctx.fillText('STM32F103C8T6', toX(16), toY(20));
        ctx.font = `${Math.round(toS(2.6))}px monospace`;
        ctx.fillText('ARM Cortex-M3', toX(16), toY(28));
      }

      // 6. Genel Pin Etiketleri Fallback
      if (boardType !== 'arduino-uno' && boardType !== 'arduino-uno-r4' && boardType !== 'arduino-leonardo') {
        ctx.font = `bold ${Math.round(toS(3.2))}px monospace`;
        ctx.textAlign = 'center';
        (libPins || []).forEach(p => {
          const lbl = p.n || p.l || '';
          if (!lbl || lbl === 'null') return;
          const px = toX(p.x);
          const py = toY(p.y);
          if (p.d === 't' || p.y <= 5) {
            ctx.fillText(lbl, px, py + toS(12.0));
          } else if (p.d === 'b' || p.y >= h - 5) {
            ctx.fillText(lbl, px, py - toS(8.0));
          } else if (p.d === 'l' || p.x <= 5) {
            ctx.textAlign = 'left';
            ctx.fillText(lbl, px + toS(8.0), py + toS(1.0));
          } else if (p.d === 'r' || p.x >= w - 5) {
            ctx.textAlign = 'right';
            ctx.fillText(lbl, px - toS(8.0), py + toS(1.0));
          }
        });
      }

      const tex = new THREE.CanvasTexture(canvas);
      tex.anisotropy = 8;
      tex.generateMipmaps = true;
      tex.minFilter = THREE.LinearMipmapLinearFilter;
      tex.magFilter = THREE.LinearFilter;
      tex.needsUpdate = true;
      return tex;
    } catch (e) {
      console.warn('[Devre3D] Silkscreen dokusu oluşturulamadı:', e);
      return null;
    }
  }

  /* -------------------------------------------------------------------
     3. 3D PROSEDÜREL ELEMAN OLUŞTURUCULARI (1:1 Gerçekçi Ölçek)
     ------------------------------------------------------------------- */

  // PCB Gövdesi: Gerçekçi kalınlık (6.8 birim = 1.6mm), yuvarlatılmış köşeler ve fiziksel delikler
  function createPCB(THREE, w, h, thickness, colorMat, silkscreenTex, holes) {
    const group = new THREE.Group();
    const cornerR = Math.min(8.0, w * 0.05, h * 0.05);

    // 1. Dış hatlar ve köşe yuvarlatmaları (Shape)
    const shape = new THREE.Shape();
    shape.moveTo(cornerR, 0);
    shape.lineTo(w - cornerR, 0);
    shape.quadraticCurveTo(w, 0, w, cornerR);
    shape.lineTo(w, h - cornerR);
    shape.quadraticCurveTo(w, h, w - cornerR, h);
    shape.lineTo(cornerR, h);
    shape.quadraticCurveTo(0, h, 0, h - cornerR);
    shape.lineTo(0, cornerR);
    shape.quadraticCurveTo(0, 0, cornerR, 0);

    // Gerçek montaj delikleri (Shape.holes ile fiziksel olarak kesilir)
    if (holes && holes.length) {
      holes.forEach(hole => {
        const hr = hole.r || 6.8;
        const hPath = new THREE.Path();
        hPath.absarc(hole.x, hole.z, hr, 0, Math.PI * 2, true);
        shape.holes.push(hPath);
      });
    }

    const extrudeSettings = {
      depth: thickness,
      bevelEnabled: true,
      bevelSegments: 2,
      steps: 1,
      bevelSize: 0.35,
      bevelThickness: 0.35
    };

    const pcbGeo = new THREE.ExtrudeGeometry(shape, extrudeSettings);
    // Extrude Z yönünde üretilir; X-Z düzlemine yatırmak için rotateX yapılır:
    pcbGeo.rotateX(Math.PI / 2);
    // Tabanı Y=0, üstü Y=thickness düzeyine getir
    pcbGeo.translate(0, thickness, 0);

    const pcbMesh = new THREE.Mesh(pcbGeo, colorMat);
    pcbMesh.castShadow = true;
    pcbMesh.receiveShadow = true;
    group.add(pcbMesh);

    // 2. Üst Yüzey Yüksek Çözünürlüklü İpekbaskı (Silkscreen)
    if (silkscreenTex) {
      const topMat = colorMat.clone();
      topMat.map = silkscreenTex;
      topMat.roughness = 0.35;
      topMat.metalness = 0.05;
      topMat.transparent = true;
      topMat.alphaTest = 0.4;
      topMat.polygonOffset = true;
      topMat.polygonOffsetFactor = -1;
      topMat.polygonOffsetUnits = -1;
      topMat.needsUpdate = true;

      const planeGeo = new THREE.PlaneGeometry(w, h);
      planeGeo.rotateX(-Math.PI / 2);
      const topPlane = new THREE.Mesh(planeGeo, topMat);
      topPlane.position.set(w / 2, thickness + 0.04, h / 2);
      topPlane.receiveShadow = true;
      group.add(topPlane);
    }
    return group;
  }

  // Montaj Deliği ve Pirinç Distans Donanımı (M3 Plated Through Hole & Brass Hex Standoff)
  function createMountingHole(THREE, x, z, radius, pcbThick, mats, opts) {
    const group = new THREE.Group();
    const r = radius || 6.8; // M3 standart montaj deliği yarıçapı
    const padR = r + 4.5;    // Annular lehim halkası
    const opt = opts || {};

    // 1. Üst Altın Lehim Pedi Halkası
    const topRingGeo = new THREE.RingGeometry(r, padR, 32);
    topRingGeo.rotateX(-Math.PI / 2);
    const topRing = new THREE.Mesh(topRingGeo, mats.metalGold);
    topRing.position.set(x, pcbThick + 0.04, z);
    group.add(topRing);

    // 2. Alt Altın Lehim Pedi Halkası
    const botRingGeo = new THREE.RingGeometry(r, padR, 32);
    botRingGeo.rotateX(Math.PI / 2);
    const botRing = new THREE.Mesh(botRingGeo, mats.metalGold);
    botRing.position.set(x, -0.04, z);
    group.add(botRing);

    // 3. Delik İçi Metal Kaplama (Plated Through-Hole Barrel)
    const barrelGeo = new THREE.CylinderGeometry(r, r, pcbThick, 32, 1, true);
    const barrel = new THREE.Mesh(barrelGeo, mats.metalGold);
    barrel.position.set(x, pcbThick / 2, z);
    group.add(barrel);

    // 4. Çevre Topraklama Viası Noktaları (6 dairesel via)
    const viaDist = padR + 2.2;
    for (let i = 0; i < 6; i++) {
      const angle = (i * Math.PI) / 3;
      const vx = x + Math.cos(angle) * viaDist;
      const vz = z + Math.sin(angle) * viaDist;

      const vRingGeo = new THREE.RingGeometry(0.8, 1.8, 16);
      vRingGeo.rotateX(-Math.PI / 2);
      const vRing = new THREE.Mesh(vRingGeo, mats.metalGold);
      vRing.position.set(vx, pcbThick + 0.045, vz);
      group.add(vRing);

      const vCoreGeo = new THREE.CylinderGeometry(0.7, 0.7, pcbThick + 0.1, 12);
      const vCore = new THREE.Mesh(vCoreGeo, mats.plasticDarkGray);
      vCore.position.set(vx, pcbThick / 2, vz);
      group.add(vCore);
    }

    // 5. Pirinç Altıgen Distans Ayağı (Hex Brass Standoff)
    // Kartın altında konumlanan 6-köşeli pirinç yükseltici ayak
    const standoffH = opt.standoffH || 14.0;
    const hexRadius = Math.max(7.5, r + 2.0);
    const hexGeo = new THREE.CylinderGeometry(hexRadius, hexRadius, standoffH, 6);
    const hexMesh = new THREE.Mesh(hexGeo, mats.metalBrass || mats.metalGold);
    hexMesh.position.set(x, -standoffH / 2, z);
    hexMesh.castShadow = true;
    hexMesh.receiveShadow = true;
    group.add(hexMesh);

    // Distans içi vida diş kanalı (delikten bakınca görünen vida kanalı)
    const hexBoreGeo = new THREE.CylinderGeometry(r - 1.2, r - 1.2, standoffH * 0.6, 20);
    const hexBore = new THREE.Mesh(hexBoreGeo, mats.metalDarkSteel);
    hexBore.position.set(x, -standoffH * 0.3, z);
    group.add(hexBore);

    return group;
  }

  // Pin Başlığı Soket Yuvası (Authentic Female Header Socket / Male Header Pin)
  function createPinSocket(THREE, x, z, headerHeight, pcbThick, isMale, mats, pinName) {
    const group = new THREE.Group();
    const hH = headerHeight - pcbThick;

    if (!isMale) {
      // ===============================================================
      // DİŞİ SOKET (Authentic 2.54mm Female Header Socket Strip)
      // Arduino Uno / Mega / Leonardo / Nucleo'da standart 8.5mm boy (34 birim)
      // ===============================================================
      const pitch = 9.2;
      const bodyDepth = 9.2;

      // 1. Ana PBT Termoplastik Soket Gövdesi
      const bodyGeo = new THREE.BoxGeometry(pitch - 0.5, hH, bodyDepth - 0.5);
      const bodyMesh = new THREE.Mesh(bodyGeo, mats.plasticBlack);
      bodyMesh.position.set(0, hH / 2, 0);
      bodyMesh.castShadow = true;
      bodyMesh.receiveShadow = true;
      group.add(bodyMesh);

      // 2. Üst Pahlı Kılavuz Giriş Boğazı (Chamfered Lead-in Funnel)
      const rimH = 1.4;
      const rimGeo = new THREE.BoxGeometry(pitch - 0.3, rimH, bodyDepth - 0.3);
      const rimMesh = new THREE.Mesh(rimGeo, mats.plasticDarkGray);
      rimMesh.position.set(0, hH - rimH / 2, 0);
      group.add(rimMesh);

      // 3. Derin Kare Soket Yuvası Boşluğu (Cavity Mouth)
      const cavSize = 4.8;
      const cavDepth = Math.min(18.0, hH - 2.0);
      const cavGeo = new THREE.BoxGeometry(cavSize, cavDepth, cavSize);
      const cavMesh = new THREE.Mesh(cavGeo, mats.plasticCavity);
      cavMesh.position.set(0, hH - cavDepth / 2, 0);
      group.add(cavMesh);

      // 4. Çift Yapraklı Yay Kontağı (Dual Leaf Spring Contacts - Altın/Fosfor Bronz)
      // Jumper kablo erkek pinini kavrayan iç metal yay klipsleri
      const springW = 1.0;
      const springH = 8.0;
      const springD = 3.6;
      const springGeo = new THREE.BoxGeometry(springW, springH, springD);

      const springLeft = new THREE.Mesh(springGeo, mats.metalGold);
      springLeft.position.set(-1.6, hH - 8.0, 0);
      group.add(springLeft);

      const springRight = new THREE.Mesh(springGeo, mats.metalGold);
      springRight.position.set(1.6, hH - 8.0, 0);
      group.add(springRight);

      // 5. Gövde Yanında Ayırıcı Çentikler (Ribbed Header Strip Texture)
      const grooveGeo = new THREE.BoxGeometry(0.35, hH - 2.0, 0.4);
      const groove = new THREE.Mesh(grooveGeo, mats.plasticDarkGray);
      groove.position.set(0, hH / 2, (bodyDepth - 0.5) / 2 + 0.05);
      group.add(groove);

    } else {
      // ===============================================================
      // ERKEK BAŞLIK (Male Header Pin)
      // Nano, Pico, BluePill, ESP32'de standart erkek pinler
      // ===============================================================
      const baseH = 9.0;
      const baseGeo = new THREE.BoxGeometry(8.6, baseH, 8.6);
      const baseMesh = new THREE.Mesh(baseGeo, mats.plasticBlack);
      baseMesh.position.set(0, baseH / 2, 0);
      baseMesh.castShadow = true;
      group.add(baseMesh);

      // Taban ayırıcı çentik
      const notchGeo = new THREE.BoxGeometry(8.8, 1.2, 0.6);
      const notch = new THREE.Mesh(notchGeo, mats.plasticDarkGray);
      notch.position.set(0, baseH / 2, 0);
      group.add(notch);

      // Kare Altın/Kalay Pin
      const pinH = hH;
      const pinSize = 2.4;
      const pinGeo = new THREE.BoxGeometry(pinSize, pinH, pinSize);
      const pinMesh = new THREE.Mesh(pinGeo, mats.metalGold);
      pinMesh.position.set(0, pinH / 2, 0);
      pinMesh.castShadow = true;
      group.add(pinMesh);

      // Pin ucu 4 yüzlü piramit pah (Pyramid tip)
      const tipGeo = new THREE.ConeGeometry(pinSize * 0.707, 2.2, 4);
      tipGeo.rotateY(Math.PI / 4);
      const tipMesh = new THREE.Mesh(tipGeo, mats.metalGold);
      tipMesh.position.set(0, pinH + 1.1, 0);
      group.add(tipMesh);
    }

    group.position.set(x, pcbThick, z);
    return group;
  }

  // USB Type-B Portu (Uno R3 & Mega)
  function createUSBTypeB(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    // Dış metal gövde (28 x 26 x 24 mm)
    const shellGeo = new THREE.BoxGeometry(28, 25, 24);
    const shell = new THREE.Mesh(shellGeo, mats.metalSilver);
    shell.position.y = 12.5;
    group.add(shell);

    // Ön giriş boşluğu
    const cavGeo = new THREE.BoxGeometry(2.5, 18, 16);
    const cav = new THREE.Mesh(cavGeo, mats.plasticDarkGray);
    cav.position.set(-13, 12.5, 0);
    group.add(cav);

    // Beyaz iç plastik dil
    const tongueGeo = new THREE.BoxGeometry(10, 4.0, 12);
    const tongue = new THREE.Mesh(tongueGeo, mats.plasticCream);
    tongue.position.set(-10, 10, 0);
    group.add(tongue);

    // 4 adet altın temas pini
    for (let i = 0; i < 4; i++) {
      const pinGeo = new THREE.BoxGeometry(8, 0.8, 1.2);
      const pin = new THREE.Mesh(pinGeo, mats.metalGold);
      pin.position.set(-10, 12.2, -4.5 + i * 3.0);
      group.add(pin);
    }
    return group;
  }

  // USB Type-C Portu (Uno R4, ESP32-S3, C3, Black Pill)
  function createUSBTypeC(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const shellGeo = new THREE.BoxGeometry(18, 7.5, 16);
    const shell = new THREE.Mesh(shellGeo, mats.metalSilver);
    shell.position.y = 3.75;
    group.add(shell);

    // Ağız boşluğu
    const cavGeo = new THREE.BoxGeometry(2.2, 5.0, 13);
    const cav = new THREE.Mesh(cavGeo, mats.plasticDarkGray);
    cav.position.set(-8.5, 3.75, 0);
    group.add(cav);

    // İç orta dil
    const tongueGeo = new THREE.BoxGeometry(6, 1.0, 11);
    const tongue = new THREE.Mesh(tongueGeo, mats.plasticBlack);
    tongue.position.set(-6, 3.75, 0);
    group.add(tongue);
    return group;
  }

  // Micro-USB Portu (NodeMCU, ESP32 DevKit, Nano Every, Blue Pill)
  function createMicroUSB(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const shellGeo = new THREE.BoxGeometry(16, 6.0, 14);
    const shell = new THREE.Mesh(shellGeo, mats.metalSilver);
    shell.position.y = 3.0;
    group.add(shell);

    const cavGeo = new THREE.BoxGeometry(2.0, 3.8, 11);
    const cav = new THREE.Mesh(cavGeo, mats.plasticBlack);
    cav.position.set(-7.5, 3.0, 0);
    group.add(cav);
    return group;
  }

  // Mini-USB Portu (Arduino Nano V3)
  function createMiniUSB(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const shellGeo = new THREE.BoxGeometry(18, 8.5, 16);
    const shell = new THREE.Mesh(shellGeo, mats.metalSilver);
    shell.position.y = 4.25;
    group.add(shell);

    const cavGeo = new THREE.BoxGeometry(2.0, 5.5, 12);
    const cav = new THREE.Mesh(cavGeo, mats.plasticBlack);
    cav.position.set(-8, 4.25, 0);
    group.add(cav);
    return group;
  }

  // DC Barrel Jack (2.1 mm merkez pinli güç jakı)
  function createDCBarrelJack(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    // Siyah plastik ana gövde
    const bodyGeo = new THREE.BoxGeometry(34, 22, 22);
    const body = new THREE.Mesh(bodyGeo, mats.plasticBlack);
    body.position.y = 11;
    group.add(body);

    // Ön yuvarlak namlu
    const barrelGeo = new THREE.CylinderGeometry(8.5, 8.5, 6, 24);
    barrelGeo.rotateZ(Math.PI / 2);
    const barrel = new THREE.Mesh(barrelGeo, mats.plasticBlack);
    barrel.position.set(-17, 11, 0);
    group.add(barrel);

    // İç delik
    const holeGeo = new THREE.CylinderGeometry(5.5, 5.5, 6.2, 24);
    holeGeo.rotateZ(Math.PI / 2);
    const hole = new THREE.Mesh(holeGeo, mats.plasticDarkGray);
    hole.position.set(-17.2, 11, 0);
    group.add(hole);

    // 2.1 mm merkez metal pin
    const pinGeo = new THREE.CylinderGeometry(2.1, 2.1, 12, 16);
    pinGeo.rotateZ(Math.PI / 2);
    const pin = new THREE.Mesh(pinGeo, mats.metalSilver);
    pin.position.set(-15, 11, 0);
    group.add(pin);
    return group;
  }

  // DIP-28 Soket ve ATmega328P Çip (Uno R3)
  // Ultra-gerçekçi DIP soket çerçevesi, çift sıralı kontak yuvaları, lazer kazıma Atmel logosu, pin 1 çentiği ve kademeli bacaklar
  function createDIPSocketAndChip(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    // 1. DIP-28 Soket Çerçevesi (Merkez Açıklığı ve Çapraz Destek Kaburgalı)
    const sockW = 94.0;
    const sockH = 5.2;
    const sockD = 23.0;

    // Dış plastik çerçeve
    const sockFrame = new THREE.Mesh(new THREE.BoxGeometry(sockW, sockH, sockD), mats.plasticDarkGray);
    sockFrame.position.y = sockH / 2;
    sockFrame.castShadow = true;
    group.add(sockFrame);

    // Merkez gömme boşluk (recessed bridge trough)
    const trough = new THREE.Mesh(new THREE.BoxGeometry(sockW - 12, sockH * 0.6, 12.0), mats.plasticBlack);
    trough.position.y = sockH * 0.72;
    group.add(trough);

    // Merkez 2 adet güçlendirme kaburgası
    [-sockW * 0.18, sockW * 0.18].forEach(rx => {
      const rib = new THREE.Mesh(new THREE.BoxGeometry(3.0, sockH, 12.0), mats.plasticDarkGray);
      rib.position.set(rx, sockH / 2, 0);
      group.add(rib);
    });

    // Soket Pin 1 Yarım Ay Hizalama Çentiği
    const sockNotch = new THREE.Mesh(new THREE.CylinderGeometry(3.2, 3.2, sockH + 0.1, 16, 1, false, 0, Math.PI), mats.plasticBlack);
    sockNotch.rotation.z = Math.PI / 2;
    sockNotch.position.set(-sockW / 2 + 1.2, sockH / 2, 0);
    group.add(sockNotch);

    // 28 Adet Soket Kontak Deliği (14x2 çift silme kontak yarığı)
    const pinPitch = 6.0;
    for (let i = 0; i < 14; i++) {
      const px = -39 + i * pinPitch;
      [-sockD / 2 + 3.2, sockD / 2 - 3.2].forEach(pz => {
        const pinHole = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.6, 2.4), mats.metalTin);
        pinHole.position.set(px, sockH + 0.05, pz);
        group.add(pinHole);
      });
    }

    // 2. ATmega328P-PU Çip Gövdesi (Molded Thermoset Black Epoxy)
    const chipW = 90.0;
    const chipH = 7.8;
    const chipD = 18.0;
    const chipY = sockH + chipH / 2;

    const chip = new THREE.Mesh(new THREE.BoxGeometry(chipW, chipH, chipD), mats.plasticBlack);
    chip.position.y = chipY;
    chip.castShadow = true;
    group.add(chip);

    // Çip Üst Pahlı Kenarlar (Beveled Perimeter)
    const chipCap = new THREE.Mesh(new THREE.BoxGeometry(chipW - 1.2, 0.8, chipD - 1.2), mats.plasticBlack);
    chipCap.position.y = chipY + chipH / 2 + 0.4;
    group.add(chipCap);

    // Pin 1 Yarım Ay Çentiği (IC End Notch)
    const notchGeo = new THREE.CylinderGeometry(2.8, 2.8, chipH * 0.92, 16, 1, false, 0, Math.PI);
    notchGeo.rotateZ(Math.PI / 2);
    const notch = new THREE.Mesh(notchGeo, mats.plasticDarkGray);
    notch.position.set(-chipW / 2 + 0.2, chipY, 0);
    group.add(notch);

    // Pin 1 Noktası (Dot Indent on Top Face)
    const dotGeo = new THREE.CylinderGeometry(1.2, 1.2, 0.4, 16);
    const dot = new THREE.Mesh(dotGeo, mats.plasticDarkGray);
    dot.position.set(-chipW / 2 + 5.0, chipY + chipH / 2 + 0.45, chipD / 2 - 4.2);
    group.add(dot);

    // Lazer Kazıma Atmel Markalama & Parça Kodu (Laser Etching)
    if (typeof document !== 'undefined') {
      const c = document.createElement('canvas');
      c.width = 512; c.height = 128;
      const ctx = c.getContext('2d');
      if (ctx) {
        ctx.fillStyle = '#141517';
        ctx.fillRect(0, 0, 512, 128);

        // Atmel Logo & Text
        ctx.fillStyle = '#b8c2cc';
        ctx.font = 'bold 32px sans-serif';
        ctx.textAlign = 'left';
        ctx.fillText('AIMEL', 32, 42);

        // Part Code
        ctx.fillStyle = '#f0f4fa';
        ctx.font = 'bold 44px monospace';
        ctx.textAlign = 'center';
        ctx.fillText('ATMEGA328P-PU', 256, 74);

        // Production Date & Foundry Code
        ctx.font = '22px monospace';
        ctx.fillStyle = '#828c98';
        ctx.fillText('2148 TH · 21484C2', 256, 110);

        const tex = new THREE.CanvasTexture(c);
        const labelMat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.55 });
        const labelMesh = new THREE.Mesh(new THREE.PlaneGeometry(chipW * 0.88, chipD * 0.72), labelMat);
        labelMesh.rotateX(-Math.PI / 2);
        labelMesh.position.set(0, chipY + chipH / 2 + 0.48, 0);
        group.add(labelMesh);
      }
    }

    // 3. 28 Adet Kademeli Kalay/Gümüş Lehim Bacakları (Stepped Stamped Leadframe Pins)
    for (let i = 0; i < 14; i++) {
      const px = -39 + i * pinPitch;

      // Sol Pin Sırası: Gövdeden yatay çıkış omzu + sokete dik iniş
      const sh1 = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.7, 2.5), mats.metalTin);
      sh1.position.set(px, chipY, -chipD / 2 - 1.25);
      group.add(sh1);

      const leg1 = new THREE.Mesh(new THREE.BoxGeometry(1.0, chipH + sockH + 1.0, 0.6), mats.metalTin);
      leg1.position.set(px, (chipH + sockH) / 2, -chipD / 2 - 2.5);
      group.add(leg1);

      // Sağ Pin Sırası
      const sh2 = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.7, 2.5), mats.metalTin);
      sh2.position.set(px, chipY, chipD / 2 + 1.25);
      group.add(sh2);

      const leg2 = new THREE.Mesh(new THREE.BoxGeometry(1.0, chipH + sockH + 1.0, 0.6), mats.metalTin);
      leg2.position.set(px, (chipH + sockH) / 2, chipD / 2 + 2.5);
      group.add(leg2);
    }
    return group;
  }

  // Düzlemsel Çip Lazer Yazı Etiketi
  function createTextPlane(THREE, text, width, height, mats, subText) {
    if (typeof document === 'undefined') return null;
    try {
      const c = document.createElement('canvas');
      c.width = 512; c.height = 256;
      const ctx = c.getContext('2d');
      if (!ctx) return null;

      ctx.fillStyle = '#141518';
      ctx.fillRect(0, 0, 512, 256);

      ctx.fillStyle = '#f0f4fa';
      ctx.font = 'bold 52px monospace';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(text, 256, subText ? 100 : 128);

      if (subText) {
        ctx.fillStyle = '#8e98a6';
        ctx.font = 'bold 30px monospace';
        ctx.fillText(subText, 256, 175);
      }

      const tex = new THREE.CanvasTexture(c);
      tex.anisotropy = 4;
      tex.needsUpdate = true;

      const mat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.52 });
      const plane = new THREE.Mesh(new THREE.PlaneGeometry(width, height), mat);
      plane.rotateX(-Math.PI / 2);
      return plane;
    } catch (e) {
      return null;
    }
  }

  // QFP Mikrodenetleyici Çip (Uno R4, Mega, Nano, Blue Pill, Black Pill, Nucleo)
  // Martı kanadı (gull-wing) bacaklar, köşe pin 1 çentik/noktası ve lazer markalama
  function createQFPChip(THREE, x, z, size, pinCount, label, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const chipH = 3.2;
    const bodyGeo = new THREE.BoxGeometry(size, chipH, size);
    const body = new THREE.Mesh(bodyGeo, mats.plasticBlack);
    body.position.y = chipH / 2;
    body.castShadow = true;
    group.add(body);

    // Üst pahlı gövde kapağı (Beveled Top Chamfer)
    const capGeo = new THREE.BoxGeometry(size - 1.2, 0.4, size - 1.2);
    const cap = new THREE.Mesh(capGeo, mats.plasticBlack);
    cap.position.y = chipH + 0.2;
    group.add(cap);

    // Pin 1 noktası ve köşe pahı
    const dotGeo = new THREE.CylinderGeometry(1.2, 1.2, 0.4, 16);
    const dot = new THREE.Mesh(dotGeo, mats.plasticDarkGray);
    dot.position.set(-size * 0.38, chipH + 0.3, size * 0.38);
    group.add(dot);

    // Lazer Çip Etiketi
    if (label) {
      const lbl = createTextPlane(THREE, label, size * 0.8, size * 0.5, mats, 'ARM / AVR');
      if (lbl) {
        lbl.position.set(0, chipH + 0.32, 0);
        group.add(lbl);
      }
    }

    // 4 Kenardaki Martı Kanadı (Gull-Wing) Kalay Bacaklar ve Lehim Pedleri
    const pinsPerSide = Math.floor(pinCount / 4);
    const pitch = (size * 0.82) / Math.max(1, pinsPerSide - 1);
    const start = -(pinsPerSide - 1) * pitch / 2;

    for (let i = 0; i < pinsPerSide; i++) {
      const p = start + i * pitch;

      // Ön ve Arka Kenarlar
      for (const s of [-1, 1]) {
        // Gövdeden çıkan yatay bacak
        const pinHoriz = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.4, 1.4), mats.metalTin);
        pinHoriz.position.set(p, 1.6, s * (size / 2 + 0.7));
        group.add(pinHoriz);

        // Kademeli aşağı inen ve lehim pedine basan ayak (Gull-wing foot)
        const pinFoot = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.35, 1.5), mats.metalTin);
        pinFoot.position.set(p, 0.2, s * (size / 2 + 1.8));
        group.add(pinFoot);

        // Lehim Pedi (Solder Pad)
        const pad = new THREE.Mesh(new THREE.BoxGeometry(0.85, 0.15, 2.2), mats.metalTin);
        pad.position.set(p, 0.08, s * (size / 2 + 1.8));
        group.add(pad);
      }

      // Sol ve Sağ Kenarlar
      for (const s of [-1, 1]) {
        const pinHoriz = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.4, 0.7), mats.metalTin);
        pinHoriz.position.set(s * (size / 2 + 0.7), 1.6, p);
        group.add(pinHoriz);

        const pinFoot = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.35, 0.7), mats.metalTin);
        pinFoot.position.set(s * (size / 2 + 1.8), 0.2, p);
        group.add(pinFoot);

        const pad = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.15, 0.85), mats.metalTin);
        pad.position.set(s * (size / 2 + 1.8), 0.08, p);
        group.add(pad);
      }
    }
    return group;
  }

  // QFN / RP2040 / ESP32-C3 Çip
  // Kenar açık lehim pedleri (wettable flanks), köşe pin 1 indikatörü ve lazer baskı
  function createQFNChip(THREE, x, z, size, label, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const chipH = 1.9;
    const bodyGeo = new THREE.BoxGeometry(size, chipH, size);
    const body = new THREE.Mesh(bodyGeo, mats.plasticBlack);
    body.position.y = chipH / 2;
    body.castShadow = true;
    group.add(body);

    const dotGeo = new THREE.CylinderGeometry(0.9, 0.9, 0.3, 16);
    const dot = new THREE.Mesh(dotGeo, mats.plasticDarkGray);
    dot.position.set(-size * 0.38, chipH + 0.05, size * 0.38);
    group.add(dot);

    if (label) {
      const sub = label === 'RP2040' ? 'RPI 2020' : 'ESPRESSIF';
      const lbl = createTextPlane(THREE, label, size * 0.8, size * 0.45, mats, sub);
      if (lbl) {
        lbl.position.set(0, chipH + 0.06, 0);
        group.add(lbl);
      }
    }

    // 4 Kenarda Açıkta Kalan Kalay Lehim Pedleri (Exposed Wettable Flank Contacts)
    const pinsPerSide = 14;
    const pitch = (size * 0.85) / Math.max(1, pinsPerSide - 1);
    const start = -(pinsPerSide - 1) * pitch / 2;

    for (let i = 0; i < pinsPerSide; i++) {
      const p = start + i * pitch;
      // Ön & Arka kenar pedleri
      for (const s of [-1, 1]) {
        const contact = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.7, 0.8), mats.metalTin);
        contact.position.set(p, 0.35, s * (size / 2 - 0.2));
        group.add(contact);
      }
      // Sol & Sağ kenar pedleri
      for (const s of [-1, 1]) {
        const contact = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.7, 0.55), mats.metalTin);
        contact.position.set(s * (size / 2 - 0.2), 0.35, p);
        group.add(contact);
      }
    }

    return group;
  }

  // SOIC-8 Çip (Digispark ATtiny85)
  function createSOICChip(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const bodyGeo = new THREE.BoxGeometry(14, 2.8, 12);
    const body = new THREE.Mesh(bodyGeo, mats.plasticBlack);
    body.position.y = 1.4;
    group.add(body);

    const lbl = createTextPlane(THREE, 'TINY85', 11, 6, mats, '20SU');
    if (lbl) {
      lbl.position.set(0, 2.85, 0);
      group.add(lbl);
    }

    for (let i = 0; i < 4; i++) {
      const px = -4.5 + i * 3.0;
      for (const s of [-1, 1]) {
        const pinGeo = new THREE.BoxGeometry(0.8, 0.6, 2.0);
        const pinMesh = new THREE.Mesh(pinGeo, mats.metalTin);
        pinMesh.position.set(px, 0.4, s * 7.0);
        group.add(pinMesh);
      }
    }
    return group;
  }

  // 16.000 MHz HC-49/S Metal Kristal Osilatör
  function createHC49Crystal(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const canGeo = new THREE.BoxGeometry(22, 7.0, 10);
    const can = new THREE.Mesh(canGeo, mats.metalSilver);
    can.position.y = 3.5;
    group.add(can);

    // Üst oval kapak yuvarlakları
    for (const sx of [-11, 11]) {
      const cylGeo = new THREE.CylinderGeometry(5.0, 5.0, 7.0, 16);
      const cyl = new THREE.Mesh(cylGeo, mats.metalSilver);
      cyl.position.set(sx, 3.5, 0);
      group.add(cyl);
    }
    return group;
  }

  // 32.768 kHz RTC Silindir Kristal
  function createCylinderCrystal(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const cylGeo = new THREE.CylinderGeometry(2.2, 2.2, 14, 16);
    cylGeo.rotateZ(Math.PI / 2);
    const cyl = new THREE.Mesh(cylGeo, mats.metalSilver);
    cyl.position.y = 2.2;
    group.add(cyl);
    return group;
  }

  // RF Metal Kalkan Kutusu (ESP-WROOM-32 / ESP-12E / Pico W)
  // Damgalı metal kalkan, kenar lehim kanatları ve FCC/CE/Espressif lazer baskı
  function createRFShieldCan(THREE, x, z, w, l, h, label, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const canGeo = new THREE.BoxGeometry(w, h, l);
    const can = new THREE.Mesh(canGeo, mats.metalSilver);
    can.position.y = h / 2;
    can.castShadow = true;
    group.add(can);

    // Kenar Lehim Klipsleri / Damga Kulakçıkları (Shield Solder Tabs)
    [[-w / 2, 0], [w / 2, 0], [0, -l / 2], [0, l / 2]].forEach(([tx, tz]) => {
      const tabGeo = new THREE.BoxGeometry(tx !== 0 ? 0.8 : 8.0, 1.2, tz !== 0 ? 0.8 : 8.0);
      const tab = new THREE.Mesh(tabGeo, mats.metalTin);
      tab.position.set(tx, 0.6, tz);
      group.add(tab);
    });

    // Lazer Kazıma RF Etiketi (FCC ID, CE, Espressif)
    if (typeof document !== 'undefined') {
      const c = document.createElement('canvas');
      c.width = 512; c.height = 384;
      const ctx = c.getContext('2d');
      if (ctx) {
        ctx.fillStyle = '#c8ced6'; // Brushed Nickel/Silver Can
        ctx.fillRect(0, 0, 512, 384);

        // Logo & Title
        ctx.fillStyle = '#1c2024';
        ctx.font = 'bold 36px sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText('ESPRESSIF', 256, 60);

        ctx.font = 'bold 46px monospace';
        ctx.fillText(label || 'ESP32-WROOM-32', 256, 128);

        ctx.font = 'bold 24px monospace';
        ctx.fillStyle = '#374151';
        ctx.fillText('FCC ID: 2AC7Z-ESPWROOM32', 256, 190);
        ctx.fillText('CE 1313 · RoHS · 2.4GHz', 256, 235);

        // 2D QR / Data Matrix simgesi
        ctx.fillStyle = '#111827';
        ctx.fillRect(216, 270, 80, 80);
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(226, 280, 20, 20);
        ctx.fillRect(266, 280, 20, 20);
        ctx.fillRect(226, 320, 20, 20);

        const tex = new THREE.CanvasTexture(c);
        const lblMat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.35, metalness: 0.5 });
        const lbl = new THREE.Mesh(new THREE.PlaneGeometry(w * 0.88, l * 0.82), lblMat);
        lbl.rotateX(-Math.PI / 2);
        lbl.position.set(0, h + 0.05, 0);
        group.add(lbl);
      }
    }
    return group;
  }

  // PCB Meander Wi-Fi Anteni (ESP32 / NodeMCU / Pico W)
  function createAntennaTrace(THREE, x, z, w, l, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const traceGeo = new THREE.BoxGeometry(w, 0.4, l);
    const trace = new THREE.Mesh(traceGeo, mats.metalCopper);
    trace.position.y = 0.2;
    group.add(trace);
    return group;
  }

  // Tactile Reset / Boot Butonu
  function createTactileButton(THREE, x, z, plungerMat, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    // Metal/Plastik Gövde (12 x 5 x 12 mm)
    const baseGeo = new THREE.BoxGeometry(14, 5.0, 14);
    const base = new THREE.Mesh(baseGeo, mats.metalDarkSteel);
    base.position.y = 2.5;
    group.add(base);

    // Üst metal kapak
    const coverGeo = new THREE.BoxGeometry(14.2, 0.4, 14.2);
    const cover = new THREE.Mesh(coverGeo, mats.metalSilver);
    cover.position.y = 5.2;
    group.add(cover);

    // Buton pimi (Plunger)
    const plungerGeo = new THREE.CylinderGeometry(4.2, 4.2, 4.0, 20);
    const plunger = new THREE.Mesh(plungerGeo, plungerMat);
    plunger.position.y = 6.5;
    group.add(plunger);

    // 4 Adet Köşe Lehim Ayağı
    for (const sx of [-7.5, 7.5]) {
      for (const sz of [-5, 5]) {
        const legGeo = new THREE.BoxGeometry(2.0, 0.6, 2.0);
        const leg = new THREE.Mesh(legGeo, mats.metalTin);
        leg.position.set(sx, 0.3, sz);
        group.add(leg);
      }
    }
    return group;
  }

  // Voltaj Regülatörü (SOT-223 AMS1117 / NCP1117)
  function createVoltageRegulator(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const bodyGeo = new THREE.BoxGeometry(14, 3.2, 10);
    const body = new THREE.Mesh(bodyGeo, mats.plasticBlack);
    body.position.y = 1.6;
    group.add(body);

    // Üst geniş soğutucu metal kanat
    const tabGeo = new THREE.BoxGeometry(10, 0.8, 6.0);
    const tab = new THREE.Mesh(tabGeo, mats.metalTin);
    tab.position.set(0, 0.5, -6.5);
    group.add(tab);

    // 3 Adet Ön Çıkış Pini
    for (let i = -1; i <= 1; i++) {
      const pinGeo = new THREE.BoxGeometry(2.0, 0.6, 5.0);
      const pinMesh = new THREE.Mesh(pinGeo, mats.metalTin);
      pinMesh.position.set(i * 4.0, 0.4, 6.5);
      group.add(pinMesh);
    }
    return group;
  }

  // 0805 SMD Direnç
  function createSMDResistor(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const bodyGeo = new THREE.BoxGeometry(4.0, 1.8, 2.5);
    const body = new THREE.Mesh(bodyGeo, mats.plasticBlack);
    body.position.y = 0.9;
    group.add(body);

    for (const lx of [-2.2, 2.2]) {
      const capGeo = new THREE.BoxGeometry(0.8, 1.9, 2.6);
      const cap = new THREE.Mesh(capGeo, mats.metalTin);
      cap.position.set(lx, 0.95, 0);
      group.add(cap);
    }
    return group;
  }

  // 0805 SMD Kondansatör
  function createSMDCapacitor(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const bodyGeo = new THREE.BoxGeometry(3.6, 1.6, 2.5);
    const body = new THREE.Mesh(bodyGeo, mats.ceramicCaramel);
    body.position.y = 0.8;
    group.add(body);

    for (const lx of [-2.1, 2.1]) {
      const capGeo = new THREE.BoxGeometry(0.8, 1.7, 2.6);
      const cap = new THREE.Mesh(capGeo, mats.metalTin);
      cap.position.set(lx, 0.85, 0);
      group.add(cap);
    }
    return group;
  }

  // SMD LED (Dinamik Emissive Materyal)
  function createSMDLED(THREE, x, z, colorHex, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const baseGeo = new THREE.BoxGeometry(5.0, 1.2, 3.2);
    const base = new THREE.Mesh(baseGeo, mats.plasticCream);
    base.position.y = 0.6;
    group.add(base);

    for (const lx of [-2.2, 2.2]) {
      const capGeo = new THREE.BoxGeometry(0.8, 1.3, 3.2);
      const cap = new THREE.Mesh(capGeo, mats.metalTin);
      cap.position.set(lx, 0.65, 0);
      group.add(cap);
    }

    const ledMat = new THREE.MeshStandardMaterial({
      color: colorHex,
      emissive: colorHex,
      emissiveIntensity: 0.0,
      roughness: 0.2,
      metalness: 0.1
    });
    const lensGeo = new THREE.BoxGeometry(3.0, 1.2, 2.8);
    const lens = new THREE.Mesh(lensGeo, ledMat);
    lens.position.y = 1.3;
    group.add(lens);

    return { group, mat: ledMat, hex: colorHex };
  }

  // Kamera Modülü (ESP32-CAM OV2640)
  function createCameraModule(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const ribbonGeo = new THREE.BoxGeometry(26, 0.8, 36);
    const ribbon = new THREE.Mesh(ribbonGeo, mats.cameraRibbon);
    ribbon.position.y = 0.4;
    group.add(ribbon);

    const baseGeo = new THREE.BoxGeometry(18, 5.0, 18);
    const base = new THREE.Mesh(baseGeo, mats.plasticBlack);
    base.position.y = 2.9;
    group.add(base);

    const lensCylGeo = new THREE.CylinderGeometry(7.5, 8.5, 10, 24);
    const lensCyl = new THREE.Mesh(lensCylGeo, mats.plasticDarkGray);
    lensCyl.position.y = 8.0;
    group.add(lensCyl);

    const glassGeo = new THREE.CylinderGeometry(5.0, 5.0, 1.0, 20);
    const glass = new THREE.Mesh(glassGeo, mats.lensGlass);
    glass.position.y = 13.0;
    group.add(glass);
    return group;
  }

  // MicroSD Kart Yuvası (ESP32-CAM)
  function createMicroSDSlot(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    const slotGeo = new THREE.BoxGeometry(28, 3.0, 29);
    const slot = new THREE.Mesh(slotGeo, mats.metalSilver);
    slot.position.y = 1.5;
    group.add(slot);

    const mouthGeo = new THREE.BoxGeometry(24, 1.6, 3.0);
    const mouth = new THREE.Mesh(mouthGeo, mats.plasticBlack);
    mouth.position.set(0, 1.5, 14.5);
    group.add(mouth);
    return group;
  }

  // STM32 Blue Pill BOOT Jumper'ı
  function createJumper(THREE, x, z, pcbThick, mats) {
    const group = new THREE.Group();
    group.position.set(x, pcbThick, z);

    for (let i = -1; i <= 1; i++) {
      const pin = createPinSocket(THREE, 0, i * 8.5, pcbThick + 22, pcbThick, true, mats, 'BOOT');
      group.add(pin);
    }
    const shuntGeo = new THREE.BoxGeometry(7.5, 10.0, 12.0);
    const shunt = new THREE.Mesh(shuntGeo, mats.jumperYellow);
    shunt.position.set(0, 5.0, -4.25);
    group.add(shunt);
    return group;
  }

  /* -------------------------------------------------------------------
     4. GENEL KART MONTAJ FABRİKASI (assembleBoardModel)
     Şematik 2D ile 100% 1:1 ölçek ve koordinat uyumu sağlar.
     ------------------------------------------------------------------- */
  function assembleBoardModel(P, THREE, cfg) {
    const mats = getMaterials(THREE);
    const group = new THREE.Group();
    group.name = `board_${P.id || P.type}`;

    const def = (window.Devre && window.Devre.LIB && window.Devre.LIB[P.type]) || {};
    const libPins = P.pins || def.pins || [];

    const w = cfg.w || P.w || def.w || 290;
    const h = cfg.h || P.h || def.h || 210;
    // Gerçekçi PCB et kalınlığı: 1.6mm FR-4 standart (6.8 birim)
    const pcbThick = cfg.pcbThickness || 6.8;
    const isMale = !!cfg.maleHeaders;
    // Dişi başlıklar standart 8.5mm boy (34 birim), erkek başlıklar 26 birim
    const headerH = cfg.headerH || (isMale ? 26.0 : 34.0);
    const headerHeight = pcbThick + headerH;

    // 1. PCB ve Yüksek Çözünürlüklü İpekbaskı (Montaj delikleriyle birlikte)
    const silkscreenTex = createSilkscreenTexture(THREE, P.type, w, h, cfg.pcbColorHex, libPins, cfg.holes);
    const pcbMat = cfg.pcbMat || mats.pcbUno;
    const pcbObj = createPCB(THREE, w, h, pcbThick, pcbMat, silkscreenTex, cfg.holes);
    group.add(pcbObj);

    // 2. Montaj Delikleri ve Pirinç Distans Donanımları
    (cfg.holes || []).forEach(hPos => {
      group.add(createMountingHole(THREE, hPos.x, hPos.z, hPos.r || 6.8, pcbThick, mats, {
        standoffH: 14.0
      }));
    });

    // 3. Konnektörler
    if (cfg.usb === 'B' && cfg.usbPos) group.add(createUSBTypeB(THREE, cfg.usbPos.x, cfg.usbPos.z, pcbThick, mats));
    else if (cfg.usb === 'C' && cfg.usbPos) group.add(createUSBTypeC(THREE, cfg.usbPos.x, cfg.usbPos.z, pcbThick, mats));
    else if (cfg.usb === 'micro' && cfg.usbPos) group.add(createMicroUSB(THREE, cfg.usbPos.x, cfg.usbPos.z, pcbThick, mats));
    else if (cfg.usb === 'mini' && cfg.usbPos) group.add(createMiniUSB(THREE, cfg.usbPos.x, cfg.usbPos.z, pcbThick, mats));

    if (cfg.hasDCJack && cfg.dcJackPos) {
      group.add(createDCBarrelJack(THREE, cfg.dcJackPos.x, cfg.dcJackPos.z, pcbThick, mats));
    }

    // 4. Mikrodenetleyici ve Ana Çipler
    if (cfg.mcuType === 'DIP-28' && cfg.mcuPos) {
      group.add(createDIPSocketAndChip(THREE, cfg.mcuPos.x, cfg.mcuPos.z, pcbThick, mats));
    } else if (cfg.mcuType === 'QFP' && cfg.mcuPos) {
      group.add(createQFPChip(THREE, cfg.mcuPos.x, cfg.mcuPos.z, cfg.mcuSize || 28, cfg.mcuPins || 32, cfg.mcuLabel || 'MCU', pcbThick, mats));
    } else if (cfg.mcuType === 'QFN' && cfg.mcuPos) {
      group.add(createQFNChip(THREE, cfg.mcuPos.x, cfg.mcuPos.z, cfg.mcuSize || 20, cfg.mcuLabel || 'MCU', pcbThick, mats));
    } else if (cfg.mcuType === 'SOIC' && cfg.mcuPos) {
      group.add(createSOICChip(THREE, cfg.mcuPos.x, cfg.mcuPos.z, pcbThick, mats));
    }

    // 5. Kristaller
    if (cfg.hasCrystal && cfg.crystalPos) group.add(createHC49Crystal(THREE, cfg.crystalPos.x, cfg.crystalPos.z, pcbThick, mats));
    if (cfg.hasRtcCrystal && cfg.rtcCrystalPos) group.add(createCylinderCrystal(THREE, cfg.rtcCrystalPos.x, cfg.rtcCrystalPos.z, pcbThick, mats));

    // 6. Kalkan ve Anten (ESP / Pico W)
    if (cfg.hasShieldCan && cfg.shieldPos) {
      group.add(createRFShieldCan(THREE, cfg.shieldPos.x, cfg.shieldPos.z, cfg.shieldW || 52, cfg.shieldL || 52, cfg.shieldH || 6.5, cfg.shieldLabel || 'RF MODULE', pcbThick, mats));
    }
    if (cfg.hasAntenna && cfg.antPos) {
      group.add(createAntennaTrace(THREE, cfg.antPos.x, cfg.antPos.z, cfg.antW || 42, cfg.antL || 22, pcbThick, mats));
    }

    // 7. Kamera ve MicroSD (ESP32-CAM)
    if (cfg.hasCamera && cfg.camPos) group.add(createCameraModule(THREE, cfg.camPos.x, cfg.camPos.z, pcbThick, mats));
    if (cfg.hasMicroSD && cfg.sdPos) group.add(createMicroSDSlot(THREE, cfg.sdPos.x, cfg.sdPos.z, pcbThick, mats));

    // 8. Butonlar
    (cfg.buttons || []).forEach(b => {
      const plungerMat = b.color === 'red' ? mats.btnPlungerRed
        : b.color === 'yellow' ? mats.btnPlungerYellow
          : b.color === 'blue' ? mats.btnPlungerBlue
            : b.color === 'white' ? mats.btnPlungerWhite : mats.btnPlungerBlack;
      group.add(createTactileButton(THREE, b.x, b.z, plungerMat, pcbThick, mats));
    });

    // 9. Jumper'lar (Blue Pill vb.)
    (cfg.jumpers || []).forEach(j => {
      group.add(createJumper(THREE, j.x, j.z, pcbThick, mats));
    });

    // 10. Voltaj Regülatörü
    if (cfg.hasRegulator && cfg.regPos) {
      group.add(createVoltageRegulator(THREE, cfg.regPos.x, cfg.regPos.z, pcbThick, mats));
    }

    // 10b. 2x3 Erkek ICSP Başlıkları (Arduino Uno / Mega / Leonardo)
    if (cfg.hasICSP && cfg.icspPos) {
      for (let r = 0; r < 3; r++) {
        for (let c = 0; c < 2; c++) {
          group.add(createPinSocket(THREE, cfg.icspPos.x + (c - 0.5) * 8.5, cfg.icspPos.z + (r - 1) * 8.5, pcbThick + 26.0, pcbThick, true, mats, 'ICSP'));
        }
      }
    }
    if (cfg.hasUsbIcsp && cfg.usbIcspPos) {
      for (let r = 0; r < 3; r++) {
        for (let c = 0; c < 2; c++) {
          group.add(createPinSocket(THREE, cfg.usbIcspPos.x + (c - 0.5) * 8.5, cfg.usbIcspPos.z + (r - 1) * 8.5, pcbThick + 26.0, pcbThick, true, mats, 'USB_ICSP'));
        }
      }
    }

    // 11. Built-in SMD Pasif Bileşenler
    (cfg.smdPassives || []).forEach(sp => {
      if (sp.t === 'c') group.add(createSMDCapacitor(THREE, sp.x, sp.z, pcbThick, mats));
      else group.add(createSMDResistor(THREE, sp.x, sp.z, pcbThick, mats));
    });

    // 12. Built-in SMD LED'ler
    const leds = {};
    if (cfg.leds) {
      for (const k in cfg.leds) {
        const item = cfg.leds[k];
        const ledObj = createSMDLED(THREE, item.x, item.z, item.colorHex || 0xffaa00, pcbThick, mats);
        group.add(ledObj.group);
        leds[k] = { mat: ledObj.mat, pinName: item.pinName, inv: !!item.inv, colorHex: item.colorHex };
      }
    }

    // 13. HER PİN İÇİN 1:1 ŞEMATİK BAŞLIK SOKET YUVALARI
    // Kenar sınırındaki pinleri kartın güvenli iç bölgesine ve ipekbaskı kutusuna hizalar
    group.pins = [];
    libPins.forEach((p, idx) => {
      let sockX = p.x;
      let sockZ = p.y;
      if (p.d === 't' || p.y <= 2) {
        sockZ = 7.5;
      } else if (p.d === 'b' || p.y >= h - 2) {
        sockZ = h - 7.5;
      } else if (p.d === 'l' || p.x <= 2) {
        sockX = 7.5;
      } else if (p.d === 'r' || p.x >= w - 2) {
        sockX = w - 7.5;
      }

      const socket = createPinSocket(THREE, sockX, sockZ, headerHeight, pcbThick, isMale, mats, p.n);
      socket.userData = {
        isPin: true,
        partId: P.id,
        pinIndex: idx,
        pinName: p.n || `${idx}`,
        part: P
      };

      // Raycasting alt eleman tespiti için alt Mesh'lere userData kopyala
      socket.traverse(child => {
        if (child.isMesh) {
          child.userData = socket.userData;
        }
      });

      socket._localPos = new THREE.Vector3(sockX, headerHeight, sockZ);
      group.add(socket);
      group.pins[idx] = socket;
    });

    // 14. getPinLocalPos & getPinWorldPos Fonksiyonları (Jumper kablolar için 0mm hata)
    group.getPinLocalPos = function (i) {
      if (group.pins[i] && group.pins[i]._localPos) {
        return group.pins[i]._localPos.clone();
      }
      if (libPins[i]) {
        let sockX = libPins[i].x;
        let sockZ = libPins[i].y;
        if (libPins[i].d === 't' || libPins[i].y <= 2) sockZ = 7.5;
        else if (libPins[i].d === 'b' || libPins[i].y >= h - 2) sockZ = h - 7.5;
        else if (libPins[i].d === 'l' || libPins[i].x <= 2) sockX = 7.5;
        else if (libPins[i].d === 'r' || libPins[i].x >= w - 2) sockX = w - 7.5;
        return new THREE.Vector3(sockX, headerHeight, sockZ);
      }
      return new THREE.Vector3(0, headerHeight, 0);
    };

    group.getPinWorldPos = function (i) {
      const lp = this.getPinLocalPos(i);
      this.updateMatrixWorld(true);
      return this.localToWorld(lp.clone());
    };

    group.userData.getPinLocalPos = group.getPinLocalPos;
    group.userData.getPinWorldPos = group.getPinWorldPos;
    group.userData.pinHeight = headerHeight;
    group.userData.pins = group.pins;

    // 15. Update Fonksiyonu (Dinamik LED Animasyonları ve MCU Durum Takibi)
    function update(instP, T3, dt) {
      const st = (instP && instP.st) || {};
      const p = (instP && instP.p) || {};
      const isPowered = (st.vl > 1.8) || !!p.usb || (st.v != null && st.v > 2.0);

      // Power LED
      if (leds.power) {
        leds.power.mat.emissiveIntensity = isPowered ? 2.8 : 0.0;
      }

      // User LED (L / GPIO2 / GP25 / PC13 / D13 vb.)
      if (leds.user) {
        let level = 0;
        if (isPowered) {
          const pinName = leds.user.pinName;
          try {
            if (instP.mcu && instP.mcu.lvl) {
              const t = (instP.sim && instP.sim.t != null) ? instP.sim.t : (Date.now() * 0.001);
              level = instP.mcu.lvl(instP, pinName, t) || 0;
            } else if (instP._io && instP._io[pinName]) {
              level = instP._io[pinName].v > 2.0 ? 1 : 0;
            } else if (st.din && st.din[pinName]) {
              level = 1;
            }
          } catch (e) {
            level = 0;
          }
          if (leds.user.inv) level = 1 - level;
        }
        leds.user.mat.emissiveIntensity = isPowered ? level * 3.5 : 0.0;
      }

      // TX & RX LED'leri (Seri haberleşmede canlı yanıp sönme)
      if (leds.tx) {
        const active = isPowered && ((instP._codeState && instP._codeState.serialActive) || (st.din && (st.din.D1 || st.din.TX)));
        leds.tx.mat.emissiveIntensity = active ? (Math.random() > 0.3 ? 2.5 : 0.2) : 0.0;
      }
      if (leds.rx) {
        const active = isPowered && ((instP._codeState && instP._codeState.serialActive) || (st.din && (st.din.D0 || st.din.RX)));
        leds.rx.mat.emissiveIntensity = active ? (Math.random() > 0.4 ? 2.5 : 0.1) : 0.0;
      }

      // WS2812 RGB LED (ESP32-S3)
      if (leds.rgb) {
        if (isPowered) {
          const hue = ((Date.now() * 0.0006) % 1.0);
          leds.rgb.mat.color.setHSL(hue, 0.95, 0.5);
          leds.rgb.mat.emissive.setHSL(hue, 0.95, 0.5);
          leds.rgb.mat.emissiveIntensity = 3.0;
        } else {
          leds.rgb.mat.emissiveIntensity = 0.0;
        }
      }

      // Flaş LED'i (ESP32-CAM)
      if (leds.flash) {
        let flvl = 0;
        if (isPowered) {
          try {
            if (instP.mcu && instP.mcu.lvl) {
              flvl = instP.mcu.lvl(instP, 'IO4', (instP.sim && instP.sim.t != null) ? instP.sim.t : (Date.now() * 0.001)) || 0;
            }
          } catch (e) {
            flvl = 0;
          }
        }
        leds.flash.mat.emissiveIntensity = isPowered ? flvl * 6.0 : 0.0;
      }
    }

    return { group, update, getPinLocalPos: group.getPinLocalPos, getPinWorldPos: group.getPinWorldPos };
  }

  /* ===================================================================
     5. TÜM 20 GELİŞTİRME KARTININ KAYDI
     =================================================================== */

  // 1. Arduino Uno R3 (DIP-28 Çipli, 4 M3 Distans Delikli, Dişi Başlıklı)
  window.Devre3D.registerModel('arduino-uno', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 290, h: 210,
      pcbThickness: 6.8,
      pcbColorHex: '#006d75',
      pcbMat: mats.pcbUno,
      holes: [{ x: 35, z: 35, r: 6.8 }, { x: 35, z: 175, r: 6.8 }, { x: 270, z: 35, r: 6.8 }, { x: 270, z: 160, r: 6.8 }],
      usb: 'B', usbPos: { x: 20, z: 48 },
      hasDCJack: true, dcJackPos: { x: 22, z: 160 },
      hasICSP: true, icspPos: { x: 270, z: 120 },
      hasUsbIcsp: true, usbIcspPos: { x: 75, z: 42 },
      mcuType: 'DIP-28', mcuPos: { x: 150, z: 120 },
      hasCrystal: true, crystalPos: { x: 88, z: 120 },
      hasRegulator: true, regPos: { x: 65, z: 160 },
      buttons: [{ x: 25, z: 22, color: 'red' }],
      maleHeaders: false, // DİŞİ PİN BAŞLIKLARI
      smdPassives: [
        { t: 'r', x: 115, z: 64 }, { t: 'r', x: 115, z: 86 }, { t: 'r', x: 115, z: 98 }, { t: 'r', x: 250, z: 64 },
        { t: 'c', x: 75, z: 150 }, { t: 'c', x: 75, z: 170 }, { t: 'c', x: 105, z: 110 }, { t: 'c', x: 105, z: 130 }
      ],
      leds: {
        power: { x: 262, z: 64, colorHex: 0x39d353 },
        user: { x: 130, z: 64, colorHex: 0xffaa00, pinName: 'D13' },
        tx: { x: 120, z: 86, colorHex: 0xffaa00 },
        rx: { x: 120, z: 98, colorHex: 0xffaa00 }
      }
    });
  });

  // 2. Arduino Uno R4 Minima (Renesas RA4M1 QFP, USB-C, Dişi Başlıklı)
  window.Devre3D.registerModel('arduino-uno-r4', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 290, h: 210,
      pcbThickness: 6.8,
      pcbColorHex: '#006d75',
      pcbMat: mats.pcbUno,
      holes: [{ x: 35, z: 35, r: 6.8 }, { x: 35, z: 175, r: 6.8 }, { x: 270, z: 35, r: 6.8 }, { x: 270, z: 160, r: 6.8 }],
      usb: 'C', usbPos: { x: 16, z: 48 },
      hasDCJack: true, dcJackPos: { x: 22, z: 160 },
      hasICSP: true, icspPos: { x: 270, z: 120 },
      mcuType: 'QFP', mcuSize: 30, mcuPins: 64, mcuLabel: 'RA4M1', mcuPos: { x: 150, z: 120 },
      buttons: [{ x: 25, z: 22, color: 'blue' }],
      maleHeaders: false, // DİŞİ PİN BAŞLIKLARI
      smdPassives: [
        { t: 'r', x: 115, z: 64 }, { t: 'r', x: 250, z: 64 },
        { t: 'c', x: 75, z: 150 }, { t: 'c', x: 130, z: 140 }
      ],
      leds: {
        power: { x: 262, z: 64, colorHex: 0x39d353 },
        user: { x: 130, z: 64, colorHex: 0xffaa00, pinName: 'D13' },
        tx: { x: 120, z: 86, colorHex: 0xffaa00 },
        rx: { x: 120, z: 98, colorHex: 0xffaa00 }
      }
    });
  });

  // 3. Arduino Leonardo (ATmega32U4 QFP, Micro-USB, Dişi Başlıklı)
  window.Devre3D.registerModel('arduino-leonardo', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 290, h: 210,
      pcbThickness: 6.8,
      pcbColorHex: '#006d75',
      pcbMat: mats.pcbUno,
      holes: [{ x: 35, z: 35, r: 6.8 }, { x: 35, z: 175, r: 6.8 }, { x: 270, z: 35, r: 6.8 }, { x: 270, z: 160, r: 6.8 }],
      usb: 'micro', usbPos: { x: 14, z: 48 },
      hasDCJack: true, dcJackPos: { x: 22, z: 160 },
      hasICSP: true, icspPos: { x: 270, z: 120 },
      mcuType: 'QFP', mcuSize: 26, mcuPins: 44, mcuLabel: '32U4', mcuPos: { x: 150, z: 120 },
      hasCrystal: true, crystalPos: { x: 95, z: 120 },
      hasRegulator: true, regPos: { x: 65, z: 160 },
      buttons: [{ x: 25, z: 22, color: 'red' }],
      maleHeaders: false, // DİŞİ PİN BAŞLIKLARI
      smdPassives: [{ t: 'r', x: 115, z: 64 }, { t: 'c', x: 75, z: 150 }],
      leds: {
        power: { x: 262, z: 64, colorHex: 0x39d353 },
        user: { x: 130, z: 64, colorHex: 0xffaa00, pinName: 'D13' },
        tx: { x: 120, z: 86, colorHex: 0xffaa00 },
        rx: { x: 120, z: 98, colorHex: 0xffaa00 }
      }
    });
  });

  // 4. Arduino Mega 2560 (54 Pin, 6 M3 Distans Delikli, Dişi Başlıklı)
  window.Devre3D.registerModel('arduino-mega', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 420, h: 380,
      pcbThickness: 6.8,
      pcbColorHex: '#006d75',
      pcbMat: mats.pcbUno,
      holes: [
        { x: 35, z: 35, r: 6.8 }, { x: 35, z: 345, r: 6.8 },
        { x: 270, z: 35, r: 6.8 }, { x: 270, z: 345, r: 6.8 },
        { x: 385, z: 35, r: 6.8 }, { x: 385, z: 345, r: 6.8 }
      ],
      usb: 'B', usbPos: { x: 20, z: 60 },
      hasDCJack: true, dcJackPos: { x: 22, z: 300 },
      hasICSP: true, icspPos: { x: 370, z: 200 },
      mcuType: 'QFP', mcuSize: 45, mcuPins: 100, mcuLabel: 'ATMEGA2560', mcuPos: { x: 190, z: 190 },
      hasCrystal: true, crystalPos: { x: 135, z: 190 },
      hasRegulator: true, regPos: { x: 70, z: 280 },
      buttons: [{ x: 25, z: 25, color: 'red' }],
      maleHeaders: false, // DİŞİ PİN BAŞLIKLARI
      smdPassives: [
        { t: 'r', x: 135, z: 70 }, { t: 'r', x: 350, z: 70 },
        { t: 'c', x: 80, z: 270 }, { t: 'c', x: 150, z: 220 }
      ],
      leds: {
        power: { x: 370, z: 70, colorHex: 0x39d353 },
        user: { x: 150, z: 70, colorHex: 0xffaa00, pinName: 'D13' },
        tx: { x: 190, z: 140, colorHex: 0xffaa00 },
        rx: { x: 190, z: 155, colorHex: 0xffaa00 }
      }
    });
  });

  // 5. Arduino Nano & Nano Every
  const buildNano = (P, THREE, isEvery) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 180, h: 80,
      pcbThickness: 6.4,
      pcbColorHex: '#12528a',
      pcbMat: mats.pcbNanoBlue,
      holes: [{ x: 14, z: 14, r: 4.5 }, { x: 14, z: 66, r: 4.5 }],
      usb: isEvery ? 'micro' : 'mini', usbPos: { x: 14, z: 40 },
      mcuType: 'QFP', mcuSize: 20, mcuPins: 32, mcuLabel: isEvery ? '4809' : '328P', mcuPos: { x: 80, z: 40 },
      hasCrystal: !isEvery, crystalPos: { x: 115, z: 40 },
      hasRegulator: true, regPos: { x: 45, z: 25 },
      buttons: [{ x: 95, z: 40, color: 'yellow' }],
      maleHeaders: true,
      smdPassives: [{ t: 'r', x: 120, z: 36 }, { t: 'c', x: 55, z: 25 }],
      leds: {
        power: { x: 130, z: 36, colorHex: 0x39d353 },
        user: { x: 130, z: 48, colorHex: 0xffaa00, pinName: 'D13' },
        tx: { x: 56, z: 36, colorHex: 0xffaa00 },
        rx: { x: 56, z: 48, colorHex: 0xffaa00 }
      }
    });
  };
  window.Devre3D.registerModel('arduino-nano', (P, THREE) => buildNano(P, THREE, false));
  window.Devre3D.registerModel('arduino-nano-every', (P, THREE) => buildNano(P, THREE, true));

  // 6. Arduino Micro
  window.Devre3D.registerModel('arduino-micro', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 190, h: 80,
      pcbThickness: 6.4,
      pcbColorHex: '#006d75',
      pcbMat: mats.pcbUno,
      holes: [{ x: 14, z: 14, r: 4.5 }, { x: 14, z: 66, r: 4.5 }],
      usb: 'micro', usbPos: { x: 14, z: 40 },
      mcuType: 'QFP', mcuSize: 22, mcuPins: 44, mcuLabel: '32U4', mcuPos: { x: 90, z: 40 },
      hasCrystal: true, crystalPos: { x: 120, z: 40 },
      buttons: [{ x: 105, z: 40, color: 'white' }],
      maleHeaders: true,
      leds: {
        power: { x: 140, z: 36, colorHex: 0x39d353 },
        user: { x: 140, z: 48, colorHex: 0xffaa00, pinName: 'D13' },
        tx: { x: 56, z: 36, colorHex: 0xffaa00 },
        rx: { x: 56, z: 48, colorHex: 0xffaa00 }
      }
    });
  });

  // 7. Arduino Pro Mini (5V & 3.3V)
  const buildProMini = (P, THREE, is33) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 130, h: 80,
      pcbThickness: 6.4,
      pcbColorHex: is33 ? '#12528a' : '#a81c22',
      pcbMat: is33 ? mats.pcbNanoBlue : mats.pcbProMiniRed,
      holes: [{ x: 12, z: 14, r: 4.2 }, { x: 12, z: 66, r: 4.2 }],
      mcuType: 'QFP', mcuSize: 18, mcuPins: 32, mcuLabel: '328P', mcuPos: { x: 50, z: 40 },
      hasRegulator: true, regPos: { x: 80, z: 25 },
      buttons: [{ x: 20, z: 40, color: 'white' }],
      maleHeaders: true,
      leds: {
        power: { x: 100, z: 34, colorHex: 0x39d353 },
        user: { x: 100, z: 46, colorHex: 0xffaa00, pinName: 'D13' }
      }
    });
  };
  window.Devre3D.registerModel('arduino-pro-mini-5', (P, THREE) => buildProMini(P, THREE, false));
  window.Devre3D.registerModel('arduino-pro-mini-33', (P, THREE) => buildProMini(P, THREE, true));

  // 8. ESP32 DevKit V1 (30 pin)
  window.Devre3D.registerModel('esp32-devkit-v1', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 120, h: 230,
      pcbThickness: 6.4,
      pcbColorHex: '#141518',
      pcbMat: mats.pcbBlack,
      holes: [{ x: 14, z: 16, r: 5.5 }, { x: 106, z: 16, r: 5.5 }, { x: 14, z: 214, r: 5.5 }, { x: 106, z: 214, r: 5.5 }],
      usb: 'micro', usbPos: { x: 60, z: 222 },
      hasShieldCan: true, shieldPos: { x: 60, z: 55 }, shieldW: 76, shieldL: 60, shieldH: 3.5, shieldLabel: 'ESP-WROOM-32',
      hasAntenna: true, antPos: { x: 60, z: 12 }, antW: 70, antL: 18,
      hasRegulator: true, regPos: { x: 60, z: 160 },
      buttons: [{ x: 28, z: 218, color: 'black' }, { x: 92, z: 218, color: 'black' }],
      maleHeaders: true,
      smdPassives: [{ t: 'c', x: 45, z: 160 }, { t: 'c', x: 75, z: 160 }],
      leds: {
        power: { x: 30, z: 200, colorHex: 0xef4444 },
        user: { x: 86, z: 200, colorHex: 0x3b82f6, pinName: 'IO2' }
      }
    });
  });

  // 9. ESP32 DevKitC (38 pin)
  window.Devre3D.registerModel('esp32-devkitc', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 130, h: 270,
      pcbThickness: 6.4,
      pcbColorHex: '#141518',
      pcbMat: mats.pcbBlack,
      holes: [{ x: 14, z: 16, r: 5.5 }, { x: 116, z: 16, r: 5.5 }, { x: 14, z: 254, r: 5.5 }, { x: 116, z: 254, r: 5.5 }],
      usb: 'micro', usbPos: { x: 65, z: 262 },
      hasShieldCan: true, shieldPos: { x: 65, z: 55 }, shieldW: 78, shieldL: 60, shieldH: 3.5, shieldLabel: 'ESP-WROOM-32D',
      hasAntenna: true, antPos: { x: 65, z: 12 }, antW: 74, antL: 18,
      hasRegulator: true, regPos: { x: 65, z: 200 },
      buttons: [{ x: 30, z: 256, color: 'black' }, { x: 100, z: 256, color: 'black' }],
      maleHeaders: true,
      leds: {
        power: { x: 36, z: 240, colorHex: 0xef4444 }
      }
    });
  });

  // 10. ESP32-S3 DevKitC-1 (USB-C)
  window.Devre3D.registerModel('esp32-s3', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 130, h: 300,
      pcbThickness: 6.4,
      pcbColorHex: '#141518',
      pcbMat: mats.pcbBlack,
      holes: [{ x: 14, z: 16, r: 5.5 }, { x: 116, z: 16, r: 5.5 }, { x: 14, z: 284, r: 5.5 }, { x: 116, z: 284, r: 5.5 }],
      usb: 'C', usbPos: { x: 45, z: 292 },
      hasShieldCan: true, shieldPos: { x: 65, z: 55 }, shieldW: 78, shieldL: 60, shieldH: 3.5, shieldLabel: 'ESP32-S3-WROOM-1',
      hasAntenna: true, antPos: { x: 65, z: 12 }, antW: 74, antL: 18,
      hasRegulator: true, regPos: { x: 65, z: 220 },
      buttons: [{ x: 30, z: 284, color: 'black' }, { x: 100, z: 284, color: 'black' }],
      maleHeaders: true,
      leds: {
        power: { x: 36, z: 260, colorHex: 0xef4444 },
        rgb: { x: 96, z: 260 }
      }
    });
  });

  // 11. ESP32-C3 SuperMini
  window.Devre3D.registerModel('esp32-c3-mini', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 90, h: 110,
      pcbThickness: 6.2,
      pcbColorHex: '#22152d',
      pcbMat: mats.pcbPurple,
      holes: [{ x: 12, z: 12, r: 4.8 }, { x: 78, z: 12, r: 4.8 }, { x: 12, z: 98, r: 4.8 }, { x: 78, z: 98, r: 4.8 }],
      usb: 'C', usbPos: { x: 45, z: 8 },
      mcuType: 'QFN', mcuSize: 18, mcuLabel: 'C3', mcuPos: { x: 45, z: 50 },
      hasRegulator: true, regPos: { x: 45, z: 75 },
      buttons: [{ x: 20, z: 92, color: 'black' }, { x: 70, z: 92, color: 'black' }],
      maleHeaders: true,
      leds: {
        power: { x: 30, z: 82, colorHex: 0xef4444 },
        user: { x: 56, z: 82, colorHex: 0x3b82f6, pinName: 'IO8', inv: true }
      }
    });
  });

  // 12. ESP32-CAM (Kameralı & SD Kart Yuvalı)
  window.Devre3D.registerModel('esp32-cam', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 110, h: 170,
      pcbThickness: 6.4,
      pcbColorHex: '#141518',
      pcbMat: mats.pcbBlack,
      holes: [{ x: 14, z: 156, r: 5.2 }, { x: 96, z: 156, r: 5.2 }],
      hasCamera: true, camPos: { x: 55, z: 40 },
      hasMicroSD: true, sdPos: { x: 55, z: 125 },
      hasShieldCan: true, shieldPos: { x: 55, z: 88 }, shieldW: 55, shieldL: 42, shieldH: 2.8, shieldLabel: 'ESP32-S',
      hasRegulator: true, regPos: { x: 25, z: 155 },
      maleHeaders: true,
      leds: {
        flash: { x: 55, z: 72, colorHex: 0xffffff, pinName: 'IO4' },
        power: { x: 20, z: 160, colorHex: 0xef4444 }
      }
    });
  });

  // 13. NodeMCU (ESP8266 v2/v3)
  window.Devre3D.registerModel('nodemcu', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 120, h: 230,
      pcbThickness: 6.4,
      pcbColorHex: '#141518',
      pcbMat: mats.pcbBlack,
      holes: [{ x: 14, z: 18, r: 6.5 }, { x: 106, z: 18, r: 6.5 }, { x: 14, z: 212, r: 6.5 }, { x: 106, z: 212, r: 6.5 }],
      usb: 'micro', usbPos: { x: 60, z: 222 },
      hasShieldCan: true, shieldPos: { x: 60, z: 50 }, shieldW: 76, shieldL: 52, shieldH: 3.0, shieldLabel: 'ESP-12E',
      hasAntenna: true, antPos: { x: 60, z: 12 }, antW: 70, antL: 16,
      hasRegulator: true, regPos: { x: 60, z: 160 },
      buttons: [{ x: 28, z: 218, color: 'black' }, { x: 92, z: 218, color: 'black' }],
      maleHeaders: true,
      leds: {
        power: { x: 30, z: 200, colorHex: 0xef4444 },
        user: { x: 86, z: 200, colorHex: 0x3b82f6, pinName: 'D4', inv: true }
      }
    });
  });

  // 14. Wemos D1 Mini
  window.Devre3D.registerModel('wemos-d1-mini', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 100, h: 130,
      pcbThickness: 6.4,
      pcbColorHex: '#16468e',
      pcbMat: mats.pcbBluePill,
      holes: [{ x: 14, z: 16, r: 5.5 }, { x: 86, z: 16, r: 5.5 }],
      usb: 'micro', usbPos: { x: 50, z: 124 },
      hasShieldCan: true, shieldPos: { x: 50, z: 42 }, shieldW: 64, shieldL: 36, shieldH: 2.8, shieldLabel: 'ESP-12F',
      hasAntenna: true, antPos: { x: 50, z: 12 }, antW: 58, antL: 14,
      hasRegulator: true, regPos: { x: 50, z: 85 },
      buttons: [{ x: 18, z: 110, color: 'black' }],
      maleHeaders: true,
      leds: {
        power: { x: 26, z: 112, colorHex: 0xef4444 },
        user: { x: 74, z: 112, colorHex: 0x3b82f6, pinName: 'D4', inv: true }
      }
    });
  });

  // 15. ESP-01 (Kompakt Wi-Fi)
  window.Devre3D.registerModel('esp-01', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 90, h: 110,
      pcbThickness: 5.4,
      pcbColorHex: '#141518',
      pcbMat: mats.pcbBlack,
      hasShieldCan: true, shieldPos: { x: 35, z: 35 }, shieldW: 46, shieldL: 40, shieldH: 2.8, shieldLabel: 'ESP8266',
      hasAntenna: true, antPos: { x: 70, z: 16 }, antW: 24, antL: 20,
      maleHeaders: true,
      leds: {
        user: { x: 70, z: 96, colorHex: 0x3b82f6, pinName: 'IO2', inv: true }
      }
    });
  });

  // 16. STM32 Blue Pill (STM32F103C8T6)
  window.Devre3D.registerModel('stm32-bluepill', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 210, h: 90,
      pcbThickness: 6.4,
      pcbColorHex: '#16468e',
      pcbMat: mats.pcbBluePill,
      holes: [{ x: 14, z: 16, r: 5.0 }, { x: 196, z: 16, r: 5.0 }, { x: 14, z: 74, r: 5.0 }, { x: 196, z: 74, r: 5.0 }],
      usb: 'micro', usbPos: { x: 202, z: 45 },
      mcuType: 'QFP', mcuSize: 26, mcuPins: 48, mcuLabel: 'F103C8', mcuPos: { x: 86, z: 45 },
      hasCrystal: true, crystalPos: { x: 50, z: 45 },
      hasRtcCrystal: true, rtcCrystalPos: { x: 120, z: 35 },
      hasRegulator: true, regPos: { x: 170, z: 25 },
      buttons: [{ x: 25, z: 45, color: 'yellow' }],
      jumpers: [{ x: 140, z: 35 }, { x: 140, z: 55 }],
      maleHeaders: true,
      leds: {
        power: { x: 150, z: 38, colorHex: 0xef4444 },
        user: { x: 150, z: 52, colorHex: 0x22c55e, pinName: 'C13', inv: true }
      }
    });
  });

  // 17. STM32 Black Pill (F401CC / F411CE, USB-C)
  window.Devre3D.registerModel('stm32-blackpill', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 210, h: 90,
      pcbThickness: 6.4,
      pcbColorHex: '#141518',
      pcbMat: mats.pcbBlack,
      holes: [{ x: 14, z: 16, r: 5.0 }, { x: 196, z: 16, r: 5.0 }, { x: 14, z: 74, r: 5.0 }, { x: 196, z: 74, r: 5.0 }],
      usb: 'C', usbPos: { x: 202, z: 45 },
      mcuType: 'QFP', mcuSize: 28, mcuPins: 48, mcuLabel: 'F411CE', mcuPos: { x: 86, z: 45 },
      hasCrystal: true, crystalPos: { x: 50, z: 45 },
      hasRtcCrystal: true, rtcCrystalPos: { x: 120, z: 35 },
      hasRegulator: true, regPos: { x: 170, z: 25 },
      buttons: [{ x: 25, z: 35, color: 'black' }, { x: 25, z: 55, color: 'black' }],
      maleHeaders: true,
      leds: {
        power: { x: 150, z: 38, colorHex: 0xef4444 },
        user: { x: 150, z: 52, colorHex: 0x3b82f6, pinName: 'C13', inv: true }
      }
    });
  });

  // 18. STM32 Nucleo-F401RE (Dişi Başlıklı & Arduino Shield Uyumlu)
  window.Devre3D.registerModel('stm32-nucleo-f401', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 290, h: 280,
      pcbThickness: 6.8,
      pcbColorHex: '#edf0f4',
      pcbMat: mats.pcbWhite,
      holes: [{ x: 25, z: 25, r: 6.8 }, { x: 265, z: 25, r: 6.8 }, { x: 25, z: 255, r: 6.8 }, { x: 265, z: 255, r: 6.8 }],
      usb: 'mini', usbPos: { x: 145, z: 14 },
      mcuType: 'QFP', mcuSize: 34, mcuPins: 64, mcuLabel: 'F401RE', mcuPos: { x: 145, z: 170 },
      hasRegulator: true, regPos: { x: 65, z: 210 },
      buttons: [{ x: 50, z: 40, color: 'blue' }, { x: 240, z: 40, color: 'black' }],
      maleHeaders: false, // DİŞİ PİN BAŞLIKLARI
      leds: {
        power: { x: 262, z: 64, colorHex: 0x39d353 },
        user: { x: 130, z: 64, colorHex: 0x22c55e, pinName: 'D13' }
      }
    });
  });

  // 19. Raspberry Pi Pico & Pico W (RP2040, 4 M2 Distans Delikli)
  const buildPico = (P, THREE, isW) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 100, h: 230,
      pcbThickness: 6.4,
      pcbColorHex: '#0c542a',
      pcbMat: mats.pcbGreen,
      holes: [{ x: 10, z: 10, r: 5.0 }, { x: 90, z: 10, r: 5.0 }, { x: 10, z: 220, r: 5.0 }, { x: 90, z: 220, r: 5.0 }],
      usb: 'micro', usbPos: { x: 50, z: 8 },
      mcuType: 'QFN', mcuSize: 22, mcuLabel: 'RP2040', mcuPos: { x: 50, z: 120 },
      hasShieldCan: isW, shieldPos: { x: 50, z: 45 }, shieldW: 36, shieldL: 36, shieldH: 2.4, shieldLabel: 'CYW43439',
      buttons: [{ x: 35, z: 75, color: 'white' }], // BOOTSEL
      maleHeaders: true,
      leds: {
        user: { x: 76, z: 40, colorHex: 0x22c55e, pinName: isW ? 'LED' : 'GP25' }
      }
    });
  };
  window.Devre3D.registerModel('rpi-pico', (P, THREE) => buildPico(P, THREE, false));
  window.Devre3D.registerModel('rpi-pico-w', (P, THREE) => buildPico(P, THREE, true));

  // 20. Digispark (ATtiny85 Doğrudan USB Fişli)
  window.Devre3D.registerModel('digispark', (P, THREE) => {
    const mats = getMaterials(THREE);
    return assembleBoardModel(P, THREE, {
      w: 100, h: 70,
      pcbThickness: 5.6,
      pcbColorHex: '#163e78',
      pcbMat: mats.pcbDigispark,
      mcuType: 'SOIC', mcuPos: { x: 42, z: 26 },
      hasRegulator: true, regPos: { x: 75, z: 26 },
      maleHeaders: true,
      leds: {
        power: { x: 20, z: 40, colorHex: 0xef4444 },
        user: { x: 76, z: 40, colorHex: 0xef4444, pinName: 'P1' }
      }
    });
  });

})();
