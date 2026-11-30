/**
 * =========================================================================================
 * circuit-3d-switches.js · 3D Switches, Relays, Wireless & Peripheral Modules
 * Part of the Devre3D circuit simulation engine for yigitozsoy.net.
 * 
 * Implements photorealistic 3D procedural models for:
 * 1. Switches & Buttons:
 *    - 'buton': 2-pin tactile momentary push button with red plunger
 *    - 'buton4': 6x6 mm 4-pin tactile push button
 *    - 'anahtar': SPST bat toggle switch with knurled hex nut & threaded bushing
 *    - 'anahtar-spdt': Miniature slide switch with ribbed slider knob
 *    - 'limit': Miniature snap-action microswitch with roller lever arm
 *    - 'reed': Hermetic glass tube reed switch with moving reeds & hovering magnet
 *    - 'sigorta': 5x20 mm glass cartridge fuse (normal, blown with scorched glass, & PTC)
 * 2. Relays & Power Switching:
 *    - 'role-5v', 'role-12v', 'role-3v': Iconic royal blue Songle SPDT power relay cube
 *    - 'role-modul': 1-channel relay module (Songle relay, screw terminal, PC817, power & state LEDs)
 *    - 'irf520-modul': IRF520 MOSFET driver module (TO-220, heat tab, screw terminals)
 *    - 'mos-d4184': Dual AOD4184 DPAK MOSFET high-power trigger switch module
 *    - 'seviye-donust': 4-channel bidirectional I2C logic level converter board (BSS138 SMD)
 * 3. Wireless & Communication:
 *    - 'hc05': HC-05 / HC-06 Bluetooth serial module with carrier board & gold antenna
 *    - 'nrf24': nRF24L01+ 2.4 GHz RF transceiver module with serpentine trace antenna
 *    - 'rc522': MFRC522 RFID 13.56 MHz reader board with concentric copper coil loop antenna
 *    - 'neo6m': NEO-6M GPS receiver module with ceramic patch antenna & coin battery
 *    - 'sd-modul': MicroSD card breakout board with push-push socket & inserted SD card
 *    - 'sim800l': SIM800L GPRS/GSM module with vertical gold helical spring coil antenna
 *    - 'ds3231': High-precision RTC module with CR2032 coin battery & SO-16 TCXO chip
 *    - 'ws2812': 8-pixel WS2812B NeoPixel RGB LED stick with dynamic individual pixel illumination
 * =========================================================================================
 */

(function () {
  'use strict';

  // Ensure window.Devre3D namespace
  window.Devre3D = window.Devre3D || {};
  window.Devre3D.models = window.Devre3D.models || {};

  if (!window.Devre3D.registerModel) {
    window.Devre3D.registerModel = function (type, builderFn) {
      window.Devre3D.models[type] = builderFn;
    };
  }

  /* -------------------------------------------------------------------------
     Texture & Material Caching
     ------------------------------------------------------------------------- */
  const textureCache = new Map();

  function getCanvasTexture(key, width, height, drawFn) {
    if (typeof THREE === 'undefined') return null;
    if (textureCache.has(key)) return textureCache.get(key);

    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext('2d');
    drawFn(ctx, width, height);

    const texture = new THREE.CanvasTexture(canvas);
    texture.anisotropy = 4;
    textureCache.set(key, texture);
    return texture;
  }

  // Common high-performance materials cache
  let matCache = null;
  function getSharedMaterials(THREE) {
    if (matCache) return matCache;

    matCache = {
      pcbBlue: new THREE.MeshStandardMaterial({ color: 0x184c98, roughness: 0.45, metalness: 0.15 }),
      pcbRed: new THREE.MeshStandardMaterial({ color: 0x9b1b1b, roughness: 0.45, metalness: 0.15 }),
      pcbBlack: new THREE.MeshStandardMaterial({ color: 0x161719, roughness: 0.55, metalness: 0.1 }),
      pcbWhite: new THREE.MeshStandardMaterial({ color: 0xeeeeee, roughness: 0.4, metalness: 0.05 }),
      fr4Substrate: new THREE.MeshStandardMaterial({ color: 0x988544, roughness: 0.8, metalness: 0.05 }),
      metalSilver: new THREE.MeshStandardMaterial({ color: 0xd6dadf, roughness: 0.22, metalness: 0.88 }),
      metalChrome: new THREE.MeshStandardMaterial({ color: 0xe8ecf0, roughness: 0.12, metalness: 0.95 }),
      metalGold: new THREE.MeshStandardMaterial({ color: 0xdeb355, roughness: 0.25, metalness: 0.85 }),
      metalBrass: new THREE.MeshStandardMaterial({ color: 0xc8a452, roughness: 0.32, metalness: 0.82 }),
      metalCopper: new THREE.MeshStandardMaterial({ color: 0xcc7744, roughness: 0.3, metalness: 0.8 }),
      blackPlastic: new THREE.MeshStandardMaterial({ color: 0x1f2022, roughness: 0.65, metalness: 0.1 }),
      smoothBlackPlastic: new THREE.MeshStandardMaterial({ color: 0x18191a, roughness: 0.4, metalness: 0.12 }),
      whitePlastic: new THREE.MeshStandardMaterial({ color: 0xf5f5f7, roughness: 0.35, metalness: 0.05 }),
      screwTerminalBlue: new THREE.MeshStandardMaterial({ color: 0x1e73be, roughness: 0.4, metalness: 0.1 }),
      screwTerminalGreen: new THREE.MeshStandardMaterial({ color: 0x2e8b57, roughness: 0.4, metalness: 0.1 }),
      headerPlastic: new THREE.MeshStandardMaterial({ color: 0x141416, roughness: 0.7, metalness: 0.05 }),
      solderPad: new THREE.MeshStandardMaterial({ color: 0xcfd5db, roughness: 0.35, metalness: 0.8 }),
      glassTube: new THREE.MeshPhysicalMaterial({
        color: 0xddf4fc,
        transparent: true,
        opacity: 0.38,
        roughness: 0.08,
        metalness: 0.1,
        transmission: 0.9,
        ior: 1.52,
        reflectivity: 0.6
      }),
      ceramicAntenna: new THREE.MeshStandardMaterial({ color: 0xc8baa2, roughness: 0.75, metalness: 0.05 }),
      yellowTantalum: new THREE.MeshStandardMaterial({ color: 0xd8a020, roughness: 0.5, metalness: 0.1 }),
      xtYellow: new THREE.MeshStandardMaterial({ color: 0xe8b724, roughness: 0.35, metalness: 0.08 }),
      heatshrinkRed: new THREE.MeshStandardMaterial({ color: 0xcc2222, roughness: 0.65, metalness: 0.05 }),
      heatshrinkBlack: new THREE.MeshStandardMaterial({ color: 0x181818, roughness: 0.65, metalness: 0.05 }),
      antiSparkGreen: new THREE.MeshStandardMaterial({ color: 0x27ae60, roughness: 0.35, metalness: 0.12 }),
      klemensBlue: new THREE.MeshStandardMaterial({ color: 0x1f5ba6, roughness: 0.38, metalness: 0.12 }),
      klemensGreen: new THREE.MeshStandardMaterial({ color: 0x1d784a, roughness: 0.38, metalness: 0.12 }),
      steelScrew: new THREE.MeshStandardMaterial({ color: 0xd8dde2, roughness: 0.28, metalness: 0.85 })
    };
    return matCache;
  }

  /* -------------------------------------------------------------------------
     Texture Generators for realistic silkscreen, markings & antennas
     ------------------------------------------------------------------------- */
  function getSongleRelayTexture(voltageText) {
    return getCanvasTexture('songle_' + voltageText, 512, 384, (ctx, w, h) => {
      // Royal blue base
      ctx.fillStyle = '#1c5cb5';
      ctx.fillRect(0, 0, w, h);

      // Fine textured surface grain
      ctx.fillStyle = 'rgba(255,255,255,0.03)';
      for (let i = 0; i < 400; i++) {
        ctx.fillRect(Math.random() * w, Math.random() * h, 2, 2);
      }

      // Border frame
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 4;
      ctx.strokeRect(16, 16, w - 32, h - 32);

      // SONGLE Logo
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 54px Arial, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('SONGLE', w / 2, 80);

      // Part code e.g. SRD-05VDC-SL-C
      ctx.font = 'bold 38px Arial, sans-serif';
      ctx.fillText('SRD-' + voltageText + 'VDC-SL-C', w / 2, 140);

      // Rating lines
      ctx.font = 'normal 26px Arial, sans-serif';
      ctx.fillStyle = '#e8f0fe';
      ctx.fillText('10A 250VAC   10A 125VAC', w / 2, 195);
      ctx.fillText('10A 30VDC    10A 28VDC', w / 2, 235);

      // Certification logos & schematic icon
      ctx.font = 'bold 24px Arial, sans-serif';
      ctx.fillStyle = '#ffffff';
      ctx.fillText('[RU]   [CQC]   [TUV]', w / 2, 285);

      // Wiring diagram graphic
      ctx.beginPath();
      ctx.lineWidth = 3;
      ctx.strokeStyle = '#ffffff';
      ctx.moveTo(w / 2 - 80, 330);
      ctx.lineTo(w / 2 - 20, 330);
      ctx.lineTo(w / 2 + 10, 315);
      ctx.moveTo(w / 2 + 30, 315);
      ctx.lineTo(w / 2 + 80, 315);
      ctx.moveTo(w / 2 + 30, 345);
      ctx.lineTo(w / 2 + 80, 345);
      ctx.stroke();
    });
  }

  function getRockerSwitchTexture() {
    return getCanvasTexture('rocker_labels', 512, 256, (ctx, w, h) => {
      // Matte dark charcoal background
      ctx.fillStyle = '#18191c';
      ctx.fillRect(0, 0, w, h);

      // Fine textured surface grain
      ctx.fillStyle = 'rgba(255,255,255,0.025)';
      for (let i = 0; i < 500; i++) {
        ctx.fillRect(Math.random() * w, Math.random() * h, 2, 2);
      }

      // Center dividing groove shadow
      ctx.strokeStyle = '#09090b';
      ctx.lineWidth = 6;
      ctx.beginPath();
      ctx.moveTo(w / 2, 8);
      ctx.lineTo(w / 2, h - 8);
      ctx.stroke();

      // Bevel highlight next to groove
      ctx.strokeStyle = '#27272a';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(w / 2 + 4, 8);
      ctx.lineTo(w / 2 + 4, h - 8);
      ctx.stroke();

      // 'O' symbol (Circle) on left wing (OFF)
      ctx.strokeStyle = '#f1f5f9';
      ctx.lineWidth = 14;
      ctx.beginPath();
      ctx.arc(w * 0.25, h / 2, 36, 0, Math.PI * 2);
      ctx.stroke();

      // 'I' symbol (Line) on right wing (ON)
      ctx.strokeStyle = '#f1f5f9';
      ctx.lineWidth = 16;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(w * 0.75, h / 2 - 38);
      ctx.lineTo(w * 0.75, h / 2 + 38);
      ctx.stroke();

      // Subtle green active indicator dot under 'I'
      ctx.fillStyle = '#22c55e';
      ctx.beginPath();
      ctx.arc(w * 0.75, h / 2 + 65, 8, 0, Math.PI * 2);
      ctx.fill();
    });
  }

  function getCoinCellTexture() {
    return getCanvasTexture('cr2032_coin', 256, 256, (ctx, w, h) => {
      const cx = w / 2, cy = h / 2;
      const grad = ctx.createRadialGradient(cx, cy, 10, cx, cy, w / 2);
      grad.addColorStop(0, '#f0f3f6');
      grad.addColorStop(0.75, '#cdd2d7');
      grad.addColorStop(1.0, '#a5abb1');
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(cx, cy, w / 2 - 4, 0, Math.PI * 2);
      ctx.fill();

      ctx.strokeStyle = '#858b92';
      ctx.lineWidth = 3;
      ctx.stroke();

      // Engraving
      ctx.fillStyle = '#4c525a';
      ctx.font = 'bold 28px Arial, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('+  CR2032  +', cx, cy - 20);
      ctx.font = 'bold 20px Arial, sans-serif';
      ctx.fillText('3V LITHIUM CELL', cx, cy + 18);
      ctx.font = 'normal 15px Arial, sans-serif';
      ctx.fillText('MADE IN JAPAN', cx, cy + 48);
    });
  }

  function getRfidAntennaTexture() {
    return getCanvasTexture('rc522_rfid_coils', 512, 512, (ctx, w, h) => {
      ctx.fillStyle = '#184c98';
      ctx.fillRect(0, 0, w, h);

      // Concentric rectangular spiral copper loops
      ctx.strokeStyle = '#dfb15b';
      ctx.lineWidth = 6;
      ctx.lineJoin = 'round';

      const pad = 24;
      const turns = 6;
      const step = 14;

      for (let t = 0; t < turns; t++) {
        const x = pad + t * step;
        const y = pad + t * step;
        const width = w - (pad + t * step) * 2;
        const height = h - (pad + t * step) * 2;
        if (width <= 0 || height <= 0) break;
        ctx.strokeRect(x, y, width, height);
      }

      // Corner fiducials & silkscreen
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 24px Arial, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('MIFARE RC522 RFID 13.56 MHz', w / 2, h / 2 + 10);
    });
  }

  function getNrf24AntennaTexture() {
    return getCanvasTexture('nrf24_antenna', 256, 128, (ctx, w, h) => {
      ctx.fillStyle = '#161719';
      ctx.fillRect(0, 0, w, h);

      // Gold serpentine trace
      ctx.strokeStyle = '#deb355';
      ctx.lineWidth = 7;
      ctx.lineCap = 'square';
      ctx.lineJoin = 'miter';

      ctx.beginPath();
      ctx.moveTo(15, 110);
      ctx.lineTo(15, 20);
      ctx.lineTo(240, 20);
      let x = 240, y = 20, dir = 1;
      while (x > 30) {
        x -= 24;
        ctx.lineTo(x, dir > 0 ? 95 : 20);
        x -= 8;
        ctx.lineTo(x, dir > 0 ? 95 : 20);
        dir = -dir;
      }
      ctx.stroke();
    });
  }

  function getHc05AntennaTexture() {
    return getCanvasTexture('hc05_antenna', 256, 128, (ctx, w, h) => {
      ctx.fillStyle = '#124285';
      ctx.fillRect(0, 0, w, h);

      // Meandering printed gold antenna
      ctx.strokeStyle = '#dfb15b';
      ctx.lineWidth = 6;
      ctx.lineCap = 'square';
      ctx.beginPath();
      ctx.moveTo(20, 110);
      ctx.lineTo(20, 30);
      ctx.lineTo(235, 30);
      ctx.lineTo(235, 80);
      ctx.lineTo(190, 80);
      ctx.lineTo(190, 45);
      ctx.lineTo(145, 45);
      ctx.lineTo(145, 80);
      ctx.lineTo(100, 80);
      ctx.lineTo(100, 45);
      ctx.lineTo(60, 45);
      ctx.lineTo(60, 110);
      ctx.stroke();
    });
  }

  /* -------------------------------------------------------------------------
     Helper Setup for Group, Pins & World Positions
     ------------------------------------------------------------------------- */
  function initGroupPins(group, pDef, pinElevation) {
    group.pins = [];
    const elev = typeof pinElevation === 'number' ? pinElevation : 6.0;

    if (pDef && pDef.pins) {
      pDef.pins.forEach((pin, i) => {
        // Pin mesh anchor: tiny invisible or visible anchor node at exact pin location
        const pinPos = new THREE.Vector3(pin.x, elev, pin.y);

        // Store reference
        const pinData = {
          name: pin.n || ('pin' + i),
          index: i,
          localPos: pinPos.clone(),
          pos: pinPos.clone()
        };
        group.pins.push(pinData);
      });
    }

    // Direct methods forDevre3D / wires interoperability
    group.getPinLocalPos = function (i) {
      if (group.pins[i]) return group.pins[i].localPos.clone();
      if (pDef && pDef.pins && pDef.pins[i]) {
        return new THREE.Vector3(pDef.pins[i].x, elev, pDef.pins[i].y);
      }
      return new THREE.Vector3(0, elev, 0);
    };

    group.getPinWorldPos = function (i) {
      const lp = group.getPinLocalPos(i);
      group.updateMatrixWorld(true);
      return group.localToWorld(lp.clone());
    };

    group.userData.pins = group.pins;
    group.userData.getPinLocalPos = group.getPinLocalPos;
    group.userData.getPinWorldPos = group.getPinWorldPos;
    group.userData.pinHeight = elev;
  }

  /* -------------------------------------------------------------------------
     Procedural 3D Subcomponents
     ------------------------------------------------------------------------- */

  // 1. Double-sided PCB with rounded corners & mounting holes
  function createPCB(THREE, w, h, thickness, mat, opts) {
    opts = opts || {};
    const group = new THREE.Group();
    const t = thickness || 1.8;
    const r = opts.radius || 2.5;

    // Use rounded box or extruded shape with holes
    const shape = new THREE.Shape();
    shape.moveTo(r, 0);
    shape.lineTo(w - r, 0);
    shape.quadraticCurveTo(w, 0, w, r);
    shape.lineTo(w, h - r);
    shape.quadraticCurveTo(w, h, w - r, h);
    shape.lineTo(r, h);
    shape.quadraticCurveTo(0, h, 0, h - r);
    shape.lineTo(0, r);
    shape.quadraticCurveTo(0, 0, r, 0);

    // Optional corner mounting holes
    if (opts.mountHoles) {
      const mPad = opts.holePad || 5;
      const mRad = opts.holeRad || 2.2;
      const holes = [
        [mPad, mPad],
        [w - mPad, mPad],
        [w - mPad, h - mPad],
        [mPad, h - mPad]
      ];
      holes.forEach(([hx, hy]) => {
        const holePath = new THREE.Path();
        holePath.absarc(hx, hy, mRad, 0, Math.PI * 2, true);
        shape.holes.push(holePath);
      });
    }

    const extrudeSettings = {
      depth: t,
      bevelEnabled: true,
      bevelSegments: 2,
      steps: 1,
      bevelSize: 0.3,
      bevelThickness: 0.3
    };

    const geom = new THREE.ExtrudeGeometry(shape, extrudeSettings);
    // Extrude builds along Z; rotate to lie flat on X-Z plane
    geom.rotateX(Math.PI / 2);
    // Center Y so top of PCB is at y = t
    geom.translate(0, t, 0);

    const mesh = new THREE.Mesh(geom, mat);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    group.add(mesh);

    // If silkscreen texture provided
    if (opts.texture) {
      const planeGeo = new THREE.PlaneGeometry(w - 2, h - 2);
      planeGeo.rotateX(-Math.PI / 2);
      const silkMat = new THREE.MeshBasicMaterial({
        map: opts.texture,
        transparent: true,
        opacity: 0.95
      });
      const silkMesh = new THREE.Mesh(planeGeo, silkMat);
      silkMesh.position.set(w / 2, t + 0.35, h / 2);
      group.add(silkMesh);
    }

    return group;
  }

  // 2. Screw terminal block (blue or green with slotted screws and brass wire cages)
  function createScrewTerminal(THREE, count, colorMat, pitch) {
    const group = new THREE.Group();
    const p = pitch || 14;
    const totalW = count * p + 4;
    const bodyH = 14;
    const bodyD = 12;

    const mats = getSharedMaterials(THREE);
    const bodyGeo = new THREE.BoxGeometry(totalW, bodyH, bodyD);
    const bodyMesh = new THREE.Mesh(bodyGeo, colorMat);
    bodyMesh.position.set(totalW / 2, bodyH / 2, bodyD / 2);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // Screws and wire holes for each terminal position
    const screwGeo = new THREE.CylinderGeometry(2.6, 2.6, 1.2, 16);
    const slotGeo = new THREE.BoxGeometry(4.2, 0.6, 0.8);
    const holeGeo = new THREE.BoxGeometry(3.6, 4.2, 3.0);

    for (let i = 0; i < count; i++) {
      const tx = 2 + (i + 0.5) * p;

      // Recessed top screw well
      const screw = new THREE.Mesh(screwGeo, mats.metalSilver);
      screw.position.set(tx, bodyH + 0.2, bodyD / 2);
      screw.castShadow = true;

      // Slot on screw head
      const slot = new THREE.Mesh(slotGeo, mats.blackPlastic);
      slot.position.set(tx, bodyH + 0.8, bodyD / 2);
      slot.rotation.y = (i * 0.7) % Math.PI; // varied angle
      group.add(screw);
      group.add(slot);

      // Wire entrance clamp hole on front face
      const hole = new THREE.Mesh(holeGeo, mats.blackPlastic);
      hole.position.set(tx, bodyH * 0.45, bodyD + 0.1);
      group.add(hole);

      // Brass clamp leaf inside hole
      const leafGeo = new THREE.BoxGeometry(3.2, 0.8, 2.5);
      const leaf = new THREE.Mesh(leafGeo, mats.metalGold);
      leaf.position.set(tx, bodyH * 0.35, bodyD - 0.8);
      group.add(leaf);
    }

    return group;
  }

  // 3. Pin Header Strip (0.1" / 2.54mm pitch)
  function createPinHeader(THREE, count, rows, angled, pitch) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const p = pitch || 10;
    const numRows = rows || 1;
    const baseH = 2.8;

    // Black plastic carrier block
    const baseW = count * p;
    const baseD = numRows * p;
    const baseGeo = new THREE.BoxGeometry(baseW, baseH, baseD);
    const baseMesh = new THREE.Mesh(baseGeo, mats.headerPlastic);
    baseMesh.position.set(baseW / 2, baseH / 2, baseD / 2);
    group.add(baseMesh);

    // Gold square pins
    const pinGeo = new THREE.BoxGeometry(1.2, angled ? 12 : 9, 1.2);
    for (let c = 0; c < count; c++) {
      for (let r = 0; r < numRows; r++) {
        const px = (c + 0.5) * p;
        const pz = (r + 0.5) * p;

        if (angled) {
          // Right-angle header pin
          const pinV = new THREE.Mesh(new THREE.BoxGeometry(1.2, 5, 1.2), mats.metalGold);
          pinV.position.set(px, 2.5, pz);
          const pinH = new THREE.Mesh(new THREE.BoxGeometry(1.2, 1.2, 8), mats.metalGold);
          pinH.position.set(px, 4.5, pz - 4);
          group.add(pinV);
          group.add(pinH);
        } else {
          // Vertical straight header pin
          const pin = new THREE.Mesh(pinGeo, mats.metalGold);
          pin.position.set(px, 5.5, pz);
          pin.castShadow = true;
          group.add(pin);
        }
      }
    }
    return group;
  }

  // 4. SMD / DIP IC Chip with laser etched markings & gull-wing or DIP legs
  function createICChip(THREE, w, length, height, pinCount, label, isDIP) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);

    // Molded plastic epoxy body
    const bodyGeo = new THREE.BoxGeometry(w, height, length);
    const bodyMesh = new THREE.Mesh(bodyGeo, mats.smoothBlackPlastic);
    bodyMesh.position.set(w / 2, height / 2, length / 2);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // Pin 1 orientation dot / dimple
    const dotGeo = new THREE.CylinderGeometry(0.8, 0.8, 0.4, 12);
    const dotMesh = new THREE.Mesh(dotGeo, mats.blackPlastic);
    dotMesh.position.set(w * 0.22, height + 0.05, length * 0.18);
    group.add(dotMesh);

    // Laser printed text label
    if (label) {
      const labelTex = getCanvasTexture('chip_label_' + label, 256, 128, (ctx, cw, ch) => {
        ctx.fillStyle = '#1c1c1e';
        ctx.fillRect(0, 0, cw, ch);
        ctx.fillStyle = '#b0b5ba';
        ctx.font = 'bold 36px monospace';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(label, cw / 2, ch / 2);
      });
      const lblMat = new THREE.MeshBasicMaterial({ map: labelTex });
      const lblGeo = new THREE.PlaneGeometry(w * 0.8, length * 0.65);
      lblGeo.rotateX(-Math.PI / 2);
      const lblMesh = new THREE.Mesh(lblGeo, lblMat);
      lblMesh.position.set(w / 2, height + 0.1, length / 2);
      group.add(lblMesh);
    }

    // Pins on sides
    const pinsPerSide = Math.floor(pinCount / 2);
    const pinPitch = (length - 4) / Math.max(1, pinsPerSide - 1);
    const pinLegGeo = new THREE.BoxGeometry(isDIP ? 1.0 : 1.4, 0.5, 0.8);

    for (let side = 0; side < 2; side++) {
      const px = side === 0 ? -0.4 : w + 0.4;
      for (let i = 0; i < pinsPerSide; i++) {
        const pz = 2 + i * pinPitch;
        const leg = new THREE.Mesh(pinLegGeo, mats.metalSilver);
        leg.position.set(px, isDIP ? 0.4 : 0.6, pz);
        group.add(leg);

        if (isDIP) {
          // Downward DIP pin going through board
          const downLeg = new THREE.Mesh(new THREE.BoxGeometry(0.6, 4.5, 0.6), mats.metalSilver);
          downLeg.position.set(side === 0 ? -0.8 : w + 0.8, -1.5, pz);
          group.add(downLeg);
        }
      }
    }
    return group;
  }

  // 5. SMD LED with emissive glow material & update helper
  function createSMDLED(THREE, colorHex) {
    const mats = getSharedMaterials(THREE);
    const group = new THREE.Group();

    // White ceramic package 0805
    const bodyGeo = new THREE.BoxGeometry(2.0, 0.8, 1.2);
    const bodyMesh = new THREE.Mesh(bodyGeo, mats.whitePlastic);
    bodyMesh.position.set(0, 0.4, 0);
    group.add(bodyMesh);

    // Tinted / clear optical lens with emissive capability
    const lensGeo = new THREE.BoxGeometry(1.2, 0.5, 0.8);
    const emissiveMat = new THREE.MeshStandardMaterial({
      color: colorHex,
      emissive: colorHex,
      emissiveIntensity: 0.1,
      roughness: 0.2,
      metalness: 0.1
    });
    const lensMesh = new THREE.Mesh(lensGeo, emissiveMat);
    lensMesh.position.set(0, 0.8, 0);
    group.add(lensMesh);

    // Glowing point light
    const pLight = new THREE.PointLight(colorHex, 0, 25);
    pLight.position.set(0, 3.5, 0);
    group.add(pLight);

    group.setIntensity = function (intensity) {
      const intClamped = Math.max(0, Math.min(2.5, intensity));
      emissiveMat.emissiveIntensity = intClamped > 0.02 ? intClamped * 1.5 + 0.2 : 0.05;
      pLight.intensity = intClamped * 0.85;
    };

    return group;
  }

  // 6. Helical Spring Antenna (for SIM800L)
  function createHelicalSpring(THREE, radius, height, turns, wireRad) {
    const r = radius || 2.4;
    const h = height || 24;
    const t = turns || 12;
    const wr = wireRad || 0.4;
    const mats = getSharedMaterials(THREE);

    const points = [];
    const steps = t * 24;
    for (let i = 0; i <= steps; i++) {
      const u = i / steps;
      const angle = u * t * Math.PI * 2;
      const x = Math.cos(angle) * r;
      const z = Math.sin(angle) * r;
      const y = u * h;
      points.push(new THREE.Vector3(x, y, z));
    }

    const curve = new THREE.CatmullRomCurve3(points);
    const tubeGeo = new THREE.TubeGeometry(curve, steps, wr, 8, false);
    const mesh = new THREE.Mesh(tubeGeo, mats.metalGold);
    mesh.castShadow = true;
    return mesh;
  }

  // 7. TO-220 Transistor Package (for IRF520)
  function createTO220(THREE, label) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);

    // Molded black plastic package
    const bodyGeo = new THREE.BoxGeometry(10, 9, 4.5);
    const bodyMesh = new THREE.Mesh(bodyGeo, mats.smoothBlackPlastic);
    bodyMesh.position.set(0, 8.5, 0);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // Silver metallic heat tab behind with mounting hole
    const tabShape = new THREE.Shape();
    tabShape.moveTo(-5, 0);
    tabShape.lineTo(5, 0);
    tabShape.lineTo(5, 15);
    tabShape.lineTo(-5, 15);
    tabShape.lineTo(-5, 0);

    const holePath = new THREE.Path();
    holePath.absarc(0, 11, 1.8, 0, Math.PI * 2, true);
    tabShape.holes.push(holePath);

    const tabExtrude = { depth: 1.2, bevelEnabled: false };
    const tabGeo = new THREE.ExtrudeGeometry(tabShape, tabExtrude);
    tabGeo.translate(0, 0, -2.8);
    const tabMesh = new THREE.Mesh(tabGeo, mats.metalSilver);
    tabMesh.castShadow = true;
    group.add(tabMesh);

    // 3 Silver terminal leads
    const leadGeo = new THREE.BoxGeometry(0.8, 6.5, 0.5);
    for (let i = 0; i < 3; i++) {
      const lx = (i - 1) * 2.54;
      const lead = new THREE.Mesh(leadGeo, mats.metalSilver);
      lead.position.set(lx, 2.5, 0);
      group.add(lead);
    }

    // Label
    if (label) {
      const lblTex = getCanvasTexture('to220_' + label, 256, 128, (ctx, cw, ch) => {
        ctx.fillStyle = '#1c1c1e';
        ctx.fillRect(0, 0, cw, ch);
        ctx.fillStyle = '#e0e4e8';
        ctx.font = 'bold 42px sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(label, cw / 2, ch / 2 - 10);
        ctx.font = '24px sans-serif';
        ctx.fillText('N-CHANNEL POWER', cw / 2, ch / 2 + 30);
      });
      const lblMat = new THREE.MeshBasicMaterial({ map: lblTex });
      const lblGeo = new THREE.PlaneGeometry(8.5, 5.5);
      const lblMesh = new THREE.Mesh(lblGeo, lblMat);
      lblMesh.position.set(0, 8.5, 2.3);
      group.add(lblMesh);
    }
    return group;
  }


  /* =========================================================================
     MODEL BUILDERS FOR Devre.LIB ELEMENTS
     ========================================================================= */

  /* -------------------------------------------------------------------------
     1. 'buton': 2-pin Tactile Momentary Push Button
     w: 50, h: 40, pins: [ (0, 30), (50, 30) ]
     ------------------------------------------------------------------------- */
  function buildButton(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['buton']) || { w: 50, h: 40 };

    const cx = 25, cz = 25;
    const bodyW = 22, bodyD = 22, bodyH = 7.5;

    // 4 Corner mounting feet
    const footGeo = new THREE.BoxGeometry(3.6, 1.2, 3.6);
    [-9, 9].forEach(fx => {
      [-9, 9].forEach(fz => {
        const foot = new THREE.Mesh(footGeo, mats.blackPlastic);
        foot.position.set(cx + fx, 0.6, cz + fz);
        group.add(foot);
      });
    });

    // Black thermoplastic base
    const baseGeo = new THREE.BoxGeometry(bodyW, bodyH, bodyD);
    const baseMesh = new THREE.Mesh(baseGeo, mats.blackPlastic);
    baseMesh.position.set(cx, bodyH / 2, cz);
    baseMesh.castShadow = true;
    group.add(baseMesh);

    // Stamped stainless steel top retention plate
    const plateShape = new THREE.Shape();
    plateShape.moveTo(-11.5, -11.5);
    plateShape.lineTo(11.5, -11.5);
    plateShape.lineTo(11.5, 11.5);
    plateShape.lineTo(-11.5, 11.5);
    plateShape.lineTo(-11.5, -11.5);

    const holePath = new THREE.Path();
    holePath.absarc(0, 0, 5.2, 0, Math.PI * 2, true);
    plateShape.holes.push(holePath);

    const plateGeo = new THREE.ExtrudeGeometry(plateShape, { depth: 0.8, bevelEnabled: false });
    plateGeo.rotateX(Math.PI / 2);
    const plateMesh = new THREE.Mesh(plateGeo, mats.metalSilver);
    plateMesh.position.set(cx, bodyH + 0.4, cz);
    plateMesh.castShadow = true;
    group.add(plateMesh);

    // 4 Corner rivet indent dots on metal plate
    const rivetGeo = new THREE.CylinderGeometry(0.8, 0.8, 0.3, 10);
    rivetGeo.rotateX(Math.PI / 2);
    [-9.2, 9.2].forEach(rx => {
      [-9.2, 9.2].forEach(rz => {
        const rivet = new THREE.Mesh(rivetGeo, mats.smoothBlackPlastic);
        rivet.position.set(cx + rx, bodyH + 0.85, cz + rz);
        group.add(rivet);
      });
    });

    // Plunger actuator / button cap (Red cylinder)
    const plungerH = 5.5;
    const plungerRad = 4.8;
    const plungerGeo = new THREE.CylinderGeometry(plungerRad, plungerRad, plungerH, 24);
    const plungerMat = new THREE.MeshStandardMaterial({
      color: 0xd92d20,
      roughness: 0.32,
      metalness: 0.08
    });
    const plunger = new THREE.Mesh(plungerGeo, plungerMat);
    const restY = bodyH + plungerH / 2;
    plunger.position.set(cx, restY, cz);
    plunger.castShadow = true;
    plunger.name = 'button_cap';
    plunger.userData.isButtonCap = true;
    plunger.userData.restY = restY;
    plunger.userData.interact = true;
    plunger.userData.onClick = function (down) {
      P.st = P.st || {};
      if (down === undefined) P.st.on = !P.st.on;
      else P.st.on = !!down;
      P.st.down = P.st.on;
    };
    group.add(plunger);

    // Solder leads curving from base to pins at (0, 30) and (50, 30)
    const leadMat = mats.metalSilver;
    const makeCurveLead = (x0, z0, x1, z1) => {
      const curve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(x0, 2.5, z0),
        new THREE.Vector3((x0 + x1) * 0.5, 1.8, (z0 + z1) * 0.5),
        new THREE.Vector3(x1, 0.4, z1)
      ]);
      const tube = new THREE.TubeGeometry(curve, 12, 0.85, 8, false);
      const mesh = new THREE.Mesh(tube, leadMat);
      mesh.castShadow = true;
      group.add(mesh);
    };

    makeCurveLead(cx - bodyW / 2, 30, 0, 30);
    makeCurveLead(cx + bodyW / 2, 30, 50, 30);

    initGroupPins(group, pDef, 4.0);

    // Update hook for physical button depress animation
    group.update = function (part, T3, dt) {
      const isPressed = !!(part.st && (part.st.on || part.st.down)) || !!(part.p && part.p.on);
      const targetY = isPressed ? restY - 1.5 : restY;
      plunger.position.y += (targetY - plunger.position.y) * 0.45;
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     2. 'buton4': 6x6 mm 4-pin Tactile Push Button
     w: 50, h: 50, pins: [ (0, 10), (50, 10), (0, 40), (50, 40) ]
     ------------------------------------------------------------------------- */
  function buildButton4(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['buton4']) || { w: 50, h: 50 };

    const cx = 25, cz = 25;
    const bodyW = 24, bodyD = 24, bodyH = 8.0;

    // 4 Corner mounting feet
    const footGeo = new THREE.BoxGeometry(3.8, 1.2, 3.8);
    [-10, 10].forEach(fx => {
      [-10, 10].forEach(fz => {
        const foot = new THREE.Mesh(footGeo, mats.smoothBlackPlastic);
        foot.position.set(cx + fx, 0.6, cz + fz);
        group.add(foot);
      });
    });

    // Molded black plastic base with corner feet
    const baseGeo = new THREE.BoxGeometry(bodyW, bodyH, bodyD);
    const baseMesh = new THREE.Mesh(baseGeo, mats.smoothBlackPlastic);
    baseMesh.position.set(cx, bodyH / 2, cz);
    baseMesh.castShadow = true;
    group.add(baseMesh);

    // Stainless steel retention cover clip
    const clipShape = new THREE.Shape();
    clipShape.moveTo(-12.5, -12.5);
    clipShape.lineTo(12.5, -12.5);
    clipShape.lineTo(12.5, 12.5);
    clipShape.lineTo(-12.5, 12.5);
    clipShape.lineTo(-12.5, -12.5);

    const holePath = new THREE.Path();
    holePath.absarc(0, 0, 5.8, 0, Math.PI * 2, true);
    clipShape.holes.push(holePath);

    const clipGeo = new THREE.ExtrudeGeometry(clipShape, { depth: 0.9, bevelEnabled: false });
    clipGeo.rotateX(Math.PI / 2);
    const clipMesh = new THREE.Mesh(clipGeo, mats.metalChrome);
    clipMesh.position.set(cx, bodyH + 0.45, cz);
    clipMesh.castShadow = true;
    group.add(clipMesh);

    // 4 Corner rivet indent dots
    const rivetGeo = new THREE.CylinderGeometry(0.9, 0.9, 0.3, 10);
    rivetGeo.rotateX(Math.PI / 2);
    [-10, 10].forEach(rx => {
      [-10, 10].forEach(rz => {
        const rivet = new THREE.Mesh(rivetGeo, mats.metalSilver);
        rivet.position.set(cx + rx, bodyH + 0.95, cz + rz);
        group.add(rivet);
      });
    });

    // Center button plunger / button cap (Dark charcoal / black)
    const plungerH = 6.0;
    const plungerRad = 5.2;
    const plungerGeo = new THREE.CylinderGeometry(plungerRad, plungerRad, plungerH, 24);
    const plungerMat = new THREE.MeshStandardMaterial({ color: 0x1a1a1c, roughness: 0.42, metalness: 0.12 });
    const plunger = new THREE.Mesh(plungerGeo, plungerMat);
    const restY = bodyH + plungerH / 2;
    plunger.position.set(cx, restY, cz);
    plunger.castShadow = true;
    plunger.name = 'button_cap';
    plunger.userData.isButtonCap = true;
    plunger.userData.restY = restY;
    plunger.userData.interact = true;
    plunger.userData.onClick = function (down) {
      P.st = P.st || {};
      if (down === undefined) P.st.on = !P.st.on;
      else P.st.on = !!down;
      P.st.down = P.st.on;
    };
    group.add(plunger);

    // 4 Bent silver pins leading to breadboard holes
    const makeBentPin = (x0, z0, x1, z1) => {
      const curve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(x0, 2.8, z0),
        new THREE.Vector3((x0 + x1) * 0.5, 1.8, z1),
        new THREE.Vector3(x1, 0.4, z1)
      ]);
      const tube = new THREE.TubeGeometry(curve, 10, 0.8, 8, false);
      const mesh = new THREE.Mesh(tube, mats.metalSilver);
      mesh.castShadow = true;
      group.add(mesh);
    };

    makeBentPin(cx - bodyW / 2, cz - 8, 0, 10);
    makeBentPin(cx + bodyW / 2, cz - 8, 50, 10);
    makeBentPin(cx - bodyW / 2, cz + 8, 0, 40);
    makeBentPin(cx + bodyW / 2, cz + 8, 50, 40);

    initGroupPins(group, pDef, 4.0);

    group.update = function (part, T3, dt) {
      const isPressed = !!(part.st && (part.st.on || part.st.down)) || !!(part.p && part.p.on);
      const targetY = isPressed ? restY - 1.5 : restY;
      plunger.position.y += (targetY - plunger.position.y) * 0.45;
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     3. 'anahtar': SPST Bat Toggle Switch (Mafsallı Bat Toggle Anahtar)
     w: 50, h: 40, pins: [ (0, 30), (50, 30) ]
     ------------------------------------------------------------------------- */
  function buildToggleSwitch(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['anahtar']) || { w: 50, h: 40 };

    const cx = 25, cz = 25;
    const bodyW = 20, bodyD = 18, bodyH = 12;

    // Dark blue / black phenolic lower casing
    const caseGeo = new THREE.BoxGeometry(bodyW, bodyH, bodyD);
    const caseMesh = new THREE.Mesh(caseGeo, mats.pcbBlue);
    caseMesh.position.set(cx, bodyH / 2, cz);
    caseMesh.castShadow = true;
    group.add(caseMesh);

    // Stamped metal top frame plate
    const topPlateGeo = new THREE.BoxGeometry(bodyW + 1.5, 1.2, bodyD + 1.5);
    const topPlate = new THREE.Mesh(topPlateGeo, mats.metalSilver);
    topPlate.position.set(cx, bodyH + 0.6, cz);
    group.add(topPlate);

    // Silindirik dişli pirinç boğaz (threaded brass bushing neck)
    const bushRad = 5.2, bushH = 8.5;
    const bushGeo = new THREE.CylinderGeometry(bushRad, bushRad, bushH, 24);
    const brassMat = mats.metalBrass || new THREE.MeshStandardMaterial({ color: 0xc8a452, roughness: 0.32, metalness: 0.82 });
    const bushMesh = new THREE.Mesh(bushGeo, brassMat);
    bushMesh.position.set(cx, bodyH + bushH / 2 + 0.6, cz);
    bushMesh.castShadow = true;
    group.add(bushMesh);

    // Threading rings along brass bushing
    for (let ti = 0; ti < 5; ti++) {
      const thGeo = new THREE.TorusGeometry(bushRad + 0.12, 0.22, 6, 24);
      thGeo.rotateX(Math.PI / 2);
      const thMesh = new THREE.Mesh(thGeo, brassMat);
      thMesh.position.set(cx, bodyH + 2.0 + ti * 1.3, cz);
      group.add(thMesh);
    }

    // Tırtıklı altıgen kilit somunu (knurled hex nut)
    const nutGeo = new THREE.CylinderGeometry(7.4, 7.4, 2.4, 6);
    const nutMesh = new THREE.Mesh(nutGeo, mats.metalChrome);
    nutMesh.position.set(cx, bodyH + 1.8, cz);
    group.add(nutMesh);

    // Star tooth lock washer underneath hex nut
    const washerGeo = new THREE.CylinderGeometry(8.0, 8.0, 0.5, 12);
    const washerMesh = new THREE.Mesh(washerGeo, mats.metalSilver);
    washerMesh.position.set(cx, bodyH + 0.9, cz);
    group.add(washerMesh);

    // Pivoting Bat Toggle Lever Assembly
    const pivotPivot = new THREE.Group();
    pivotPivot.position.set(cx, bodyH + bushH - 0.4, cz);
    pivotPivot.name = 'switch_lever';
    pivotPivot.userData.isSwitchLever = true;
    pivotPivot.userData.interact = true;
    pivotPivot.userData.onClick = function () {
      P.p = P.p || {};
      P.st = P.st || {};
      const next = !(P.p.on ?? P.st.on);
      P.p.on = next;
      P.st.on = next;
    };
    group.add(pivotPivot);

    // Chrome bat lever (tapered cylindrical shaft + ball tip)
    const batShaftGeo = new THREE.CylinderGeometry(2.3, 1.6, 14, 20);
    batShaftGeo.translate(0, 7, 0);
    const batTipGeo = new THREE.SphereGeometry(2.9, 20, 20);
    batTipGeo.translate(0, 14, 0);

    const batMat = mats.metalChrome;
    const batShaft = new THREE.Mesh(batShaftGeo, batMat);
    const batTip = new THREE.Mesh(batTipGeo, batMat);
    batShaft.castShadow = true;
    batTip.castShadow = true;
    pivotPivot.add(batShaft);
    pivotPivot.add(batTip);

    // 2 Bottom solder lugs with eyelets
    const makeLug = (x0, z0, x1, z1) => {
      const curve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(x0, 2.0, z0),
        new THREE.Vector3((x0 + x1) * 0.5, 1.2, z1),
        new THREE.Vector3(x1, 0.4, z1)
      ]);
      const tube = new THREE.TubeGeometry(curve, 10, 0.9, 8, false);
      const mesh = new THREE.Mesh(tube, mats.metalSilver);
      group.add(mesh);
    };
    makeLug(cx - bodyW / 2, 30, 0, 30);
    makeLug(cx + bodyW / 2, 30, 50, 30);

    initGroupPins(group, pDef, 4.0);

    // Update hook: Lever tilts ±25° (±0.436 rad)
    group.update = function (part, T3, dt) {
      const isOn = !!(part.p && part.p.on) || !!(part.st && part.st.on);
      const targetAngle = isOn ? 0.436 : -0.436; // ±25 degrees
      pivotPivot.rotation.z += (targetAngle - pivotPivot.rotation.z) * 0.42;
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     4. 'anahtar-spdt': Miniature Slide Switch (Sürgülü Anahtar)
     w: 60, h: 40, pins: [ (10, 40), (30, 40), (50, 40) ]
     ------------------------------------------------------------------------- */
  function buildSlideSwitch(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['anahtar-spdt']) || { w: 60, h: 40 };

    const cx = 30, cz = 20;
    const bodyW = 38, bodyD = 15, bodyH = 6.5;

    // Stamped nickel-plated sheet metal shell
    const shellGeo = new THREE.BoxGeometry(bodyW, bodyH, bodyD);
    const shellMesh = new THREE.Mesh(shellGeo, mats.metalSilver);
    shellMesh.position.set(cx, bodyH / 2, cz);
    shellMesh.castShadow = true;
    group.add(shellMesh);

    // Top cutout travel slot for slider
    const slotGeo = new THREE.BoxGeometry(22, 0.6, 6.2);
    const slotMesh = new THREE.Mesh(slotGeo, mats.smoothBlackPlastic);
    slotMesh.position.set(cx, bodyH + 0.05, cz);
    group.add(slotMesh);

    // Side mounting ears with tiny screw holes
    const earGeo = new THREE.BoxGeometry(6, 0.8, bodyD - 2);
    const earLeft = new THREE.Mesh(earGeo, mats.metalSilver);
    earLeft.position.set(cx - bodyW / 2 - 3, 0.4, cz);
    const earRight = new THREE.Mesh(earGeo, mats.metalSilver);
    earRight.position.set(cx + bodyW / 2 + 3, 0.4, cz);
    group.add(earLeft);
    group.add(earRight);

    // Mounting ear screw holes
    const earHoleGeo = new THREE.CylinderGeometry(1.1, 1.1, 1.0, 10);
    const earHoleLeft = new THREE.Mesh(earHoleGeo, mats.smoothBlackPlastic);
    earHoleLeft.position.set(cx - bodyW / 2 - 3, 0.5, cz);
    const earHoleRight = new THREE.Mesh(earHoleGeo, mats.smoothBlackPlastic);
    earHoleRight.position.set(cx + bodyW / 2 + 3, 0.5, cz);
    group.add(earHoleLeft);
    group.add(earHoleRight);

    // Ribbed black rectangular slider knob (switch_lever)
    const knobW = 7.5, knobD = 6.0, knobH = 6.0;
    const knobGeo = new THREE.BoxGeometry(knobW, knobH, knobD);
    const knobMesh = new THREE.Mesh(knobGeo, mats.blackPlastic);
    knobMesh.position.set(cx, bodyH + knobH / 2, cz);
    knobMesh.castShadow = true;
    knobMesh.name = 'switch_lever';
    knobMesh.userData.isSwitchLever = true;
    knobMesh.userData.restX = cx;
    knobMesh.userData.interact = true;
    knobMesh.userData.onClick = function () {
      if (P.p) P.p.pos = P.p.pos === 'A' ? 'B' : 'A';
    };
    group.add(knobMesh);

    // Grip ribs on top of slider knob
    const ribGeo = new THREE.BoxGeometry(0.8, 0.5, knobD - 1.0);
    [-2, 0, 2].forEach(rx => {
      const rib = new THREE.Mesh(ribGeo, mats.smoothBlackPlastic);
      rib.position.set(rx, knobH / 2 + 0.2, 0);
      knobMesh.add(rib);
    });

    // 3 Straight terminal pins extending to (10, 40), (30, 40), (50, 40)
    [10, 30, 50].forEach(px => {
      const pinCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(px, 1.5, cz + bodyD / 2),
        new THREE.Vector3(px, 1.0, 34),
        new THREE.Vector3(px, 0.4, 40)
      ]);
      const tube = new THREE.TubeGeometry(pinCurve, 8, 0.85, 8, false);
      const mesh = new THREE.Mesh(tube, mats.metalSilver);
      group.add(mesh);
    });

    initGroupPins(group, pDef, 4.0);

    // Update hook: slider moves linearly left and right along top slot
    group.update = function (part, T3, dt) {
      const isPosA = !(part.p && part.p.pos === 'B');
      const targetX = cx + (isPosA ? -6.0 : 6.0);
      knobMesh.position.x += (targetX - knobMesh.position.x) * 0.45;
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     4b. 'rocker-switch': Beşik Tipi On/Off Anahtarı (KCD1 Rocker Switch)
     w: 60, h: 45, pins: [ (0, 25), (60, 25) ]
     ------------------------------------------------------------------------- */
  function buildRockerSwitch(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['rocker-switch']) || { w: 60, h: 45 };

    const cx = 30, cz = 22.5;
    const bodyW = 32, bodyD = 18, bodyH = 13.5;

    // Outer rectangular mounting bezel / frame
    const bezelGeo = new THREE.BoxGeometry(bodyW, bodyH, bodyD);
    const bezelMesh = new THREE.Mesh(bezelGeo, mats.smoothBlackPlastic);
    bezelMesh.position.set(cx, bodyH / 2, cz);
    bezelMesh.castShadow = true;
    group.add(bezelMesh);

    // Top mounting lip / flange overlapping panel cutout
    const lipGeo = new THREE.BoxGeometry(bodyW + 3.5, 1.8, bodyD + 3.0);
    const lipMesh = new THREE.Mesh(lipGeo, mats.blackPlastic);
    lipMesh.position.set(cx, bodyH + 0.9, cz);
    group.add(lipMesh);

    // Side snap-in retention prongs (tırnaklar) on outer casing
    const prongGeo = new THREE.ConeGeometry(2.0, 3.5, 4);
    const prongLeft = new THREE.Mesh(prongGeo, mats.smoothBlackPlastic);
    prongLeft.rotation.z = Math.PI / 2;
    prongLeft.position.set(cx - bodyW / 2 - 0.8, 7.0, cz);
    const prongRight = new THREE.Mesh(prongGeo, mats.smoothBlackPlastic);
    prongRight.rotation.z = -Math.PI / 2;
    prongRight.position.set(cx + bodyW / 2 + 0.8, 7.0, cz);
    group.add(prongLeft);
    group.add(prongRight);

    // Inner cavity recess where rocker paddle sits
    const cavityGeo = new THREE.BoxGeometry(26.5, 3.0, 14.5);
    const cavityMesh = new THREE.Mesh(cavityGeo, mats.smoothBlackPlastic);
    cavityMesh.position.set(cx, bodyH + 0.5, cz);
    group.add(cavityMesh);

    // Pivoting Rocker Assembly Group (rocker cradle pivot)
    const rockerPivot = new THREE.Group();
    rockerPivot.position.set(cx, bodyH + 1.2, cz);
    rockerPivot.name = 'switch_lever';
    rockerPivot.userData.isSwitchLever = true;
    rockerPivot.userData.interact = true;
    rockerPivot.userData.onClick = function () {
      P.st = P.st || {};
      P.p = P.p || {};
      const next = !(P.st.on ?? P.p.on);
      P.st.on = next;
      P.p.on = next;
    };
    group.add(rockerPivot);

    // Ergonomic curved rocker paddle:
    // Left wing (O / OFF) and Right wing (I / ON) with angled concave cradle profile
    const paddleMat = mats.smoothBlackPlastic;
    const wingW = 12.5, wingD = 13.8, wingH = 4.5;
    const wingGeo = new THREE.BoxGeometry(wingW, wingH, wingD);

    const leftWing = new THREE.Mesh(wingGeo, paddleMat);
    leftWing.position.set(-wingW / 2, 0, 0);
    leftWing.rotation.z = 0.08;
    leftWing.castShadow = true;
    rockerPivot.add(leftWing);

    const rightWing = new THREE.Mesh(wingGeo, paddleMat);
    rightWing.position.set(wingW / 2, 0, 0);
    rightWing.rotation.z = -0.08;
    rightWing.castShadow = true;
    rockerPivot.add(rightWing);

    // Top label decal with crisp 'I' and 'O' symbols from canvas texture
    const decalTex = getRockerSwitchTexture();
    const decalMat = new THREE.MeshBasicMaterial({ map: decalTex, transparent: true });
    const decalGeo = new THREE.PlaneGeometry(24.5, 13.4);
    decalGeo.rotateX(-Math.PI / 2);
    const decalMesh = new THREE.Mesh(decalGeo, decalMat);
    decalMesh.position.set(0, wingH / 2 + 0.15, 0);
    rockerPivot.add(decalMesh);

    // Faston spade terminal pins (4.8mm brass/silver lugs) leading to (0, 25) and (60, 25)
    const makeSpadeLug = (x0, z0, x1, z1) => {
      const curve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(x0, 2.8, z0),
        new THREE.Vector3((x0 + x1) * 0.5, 1.4, (z0 + z1) * 0.5),
        new THREE.Vector3(x1, 0.4, z1)
      ]);
      const tube = new THREE.TubeGeometry(curve, 10, 0.9, 8, false);
      const mesh = new THREE.Mesh(tube, mats.metalSilver);
      group.add(mesh);
    };
    makeSpadeLug(cx - 9, cz, 0, 25);
    makeSpadeLug(cx + 9, cz, 60, 25);

    initGroupPins(group, pDef, 4.0);

    // Update hook: Pivot rotates ±18° (±0.314 rad) around Z axis
    group.update = function (part, T3, dt) {
      const isOn = !!(part.st && part.st.on) || !!(part.p && part.p.on);
      const targetAngle = isOn ? -0.314 : 0.314; // ±18°
      rockerPivot.rotation.z += (targetAngle - rockerPivot.rotation.z) * 0.45;
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     4c. 'buton-latch': Kilitlemeli Bas-Bırak Buton (Latching Push Button)
     w: 50, h: 50, pins: [ (0, 25), (50, 25) ]
     ------------------------------------------------------------------------- */
  function buildLatchButton(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['buton-latch']) || { w: 50, h: 50 };

    const cx = 25, cz = 25;
    const bodyRad = 11.5, bodyH = 12.0;

    // Stainless steel round threaded collar body
    const bodyGeo = new THREE.CylinderGeometry(bodyRad, bodyRad, bodyH, 28);
    const bodyMesh = new THREE.Mesh(bodyGeo, mats.metalSilver);
    bodyMesh.position.set(cx, bodyH / 2, cz);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // Knurled hexagonal collar nut underneath flange
    const nutGeo = new THREE.CylinderGeometry(14.0, 14.0, 2.5, 6);
    const nutMesh = new THREE.Mesh(nutGeo, mats.metalSilver);
    nutMesh.position.set(cx, bodyH - 2.5, cz);
    group.add(nutMesh);

    // Top chamfered bezel ring
    const bezelGeo = new THREE.CylinderGeometry(12.5, 12.0, 1.8, 28);
    const bezelMesh = new THREE.Mesh(bezelGeo, mats.metalChrome);
    bezelMesh.position.set(cx, bodyH + 0.9, cz);
    group.add(bezelMesh);

    // Actuator button cap (button_cap)
    const capRad = 7.5, capH = 4.5;
    const capGeo = new THREE.CylinderGeometry(capRad, capRad, capH, 28);
    const capMesh = new THREE.Mesh(capGeo, mats.metalSilver);
    const restY = bodyH + capH / 2 + 0.6;
    capMesh.position.set(cx, restY, cz);
    capMesh.castShadow = true;
    capMesh.name = 'button_cap';
    capMesh.userData.isButtonCap = true;
    capMesh.userData.restY = restY;
    capMesh.userData.interact = true;
    capMesh.userData.onClick = function () {
      P.p = P.p || {};
      P.st = P.st || {};
      const next = !(P.p.on ?? P.st.on);
      P.p.on = next;
      P.st.on = next;
    };
    group.add(capMesh);

    // LED illuminated ring around the button cap
    const ringGeo = new THREE.CylinderGeometry(9.2, 9.2, 0.4, 28);
    const ringMat = new THREE.MeshStandardMaterial({
      color: 0x14532d,
      emissive: 0x22c55e,
      emissiveIntensity: 0.08,
      roughness: 0.3
    });
    const ringMesh = new THREE.Mesh(ringGeo, ringMat);
    ringMesh.position.set(cx, bodyH + 1.85, cz);
    group.add(ringMesh);

    // Leads to (0, 25) and (50, 25)
    const makeLug = (x0, z0, x1, z1) => {
      const curve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(x0, 2.5, z0),
        new THREE.Vector3((x0 + x1) * 0.5, 1.4, (z0 + z1) * 0.5),
        new THREE.Vector3(x1, 0.4, z1)
      ]);
      const tube = new THREE.TubeGeometry(curve, 10, 0.9, 8, false);
      const mesh = new THREE.Mesh(tube, mats.metalSilver);
      group.add(mesh);
    };
    makeLug(cx - bodyRad, cz, 0, 25);
    makeLug(cx + bodyRad, cz, 50, 25);

    initGroupPins(group, pDef, 4.0);

    // Update hook: Button stays physically depressed (targetY = restY - 1.8) and ring glows when locked
    group.update = function (part, T3, dt) {
      const isOn = !!(part.st && part.st.on) || !!(part.p && part.p.on);
      const targetY = isOn ? restY - 1.8 : restY;
      capMesh.position.y += (targetY - capMesh.position.y) * 0.45;
      ringMat.emissiveIntensity = isOn ? 1.0 : 0.06;
    };
    group.userData.update = group.update;

    return group;
  }

  function buildLimitSwitch(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['limit']) || { w: 60, h: 50 };

    const cx = 30, cz = 25;
    const bodyW = 42, bodyD = 18, bodyH = 14;

    // Molded phenolic black microswitch body
    const bodyGeo = new THREE.BoxGeometry(bodyW, bodyH, bodyD);
    const bodyMesh = new THREE.Mesh(bodyGeo, mats.smoothBlackPlastic);
    bodyMesh.position.set(cx, bodyH / 2 + 3.0, cz);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // Two brass mounting hole eyelets through body
    const holeGeo = new THREE.CylinderGeometry(2.0, 2.0, bodyD + 0.5, 12);
    holeGeo.rotateX(Math.PI / 2);
    const hole1 = new THREE.Mesh(holeGeo, mats.metalSilver);
    hole1.position.set(cx - 12, bodyH / 2 + 3.0, cz);
    const hole2 = new THREE.Mesh(holeGeo, mats.metalSilver);
    hole2.position.set(cx + 12, bodyH / 2 + 3.0, cz);
    group.add(hole1);
    group.add(hole2);

    // Internal red plunger button
    const redBtnGeo = new THREE.BoxGeometry(3.5, 3.5, 3.5);
    const redMat = new THREE.MeshStandardMaterial({ color: 0xd92626, roughness: 0.3 });
    const redBtn = new THREE.Mesh(redBtnGeo, redMat);
    redBtn.position.set(cx + 6, bodyH + 3.5, cz);
    group.add(redBtn);

    // Flexible Stainless Steel Lever Arm + Roller Wheel Assembly
    const leverPivot = new THREE.Group();
    leverPivot.position.set(cx - bodyW / 2 + 4, bodyH + 3.0, cz);
    group.add(leverPivot);

    // Stainless steel spring arm
    const armGeo = new THREE.BoxGeometry(36, 0.9, 4.2);
    armGeo.translate(18, 0, 0);
    const armMesh = new THREE.Mesh(armGeo, mats.metalSilver);
    armMesh.castShadow = true;
    leverPivot.add(armMesh);

    // Brass roller wheel pinned at tip
    const wheelGeo = new THREE.CylinderGeometry(3.2, 3.2, 3.6, 16);
    wheelGeo.rotateX(Math.PI / 2);
    const wheelMesh = new THREE.Mesh(wheelGeo, mats.metalGold);
    wheelMesh.position.set(36, 1.2, 0);
    wheelMesh.castShadow = true;
    leverPivot.add(wheelMesh);

    // Interaction
    leverPivot.userData.interact = true;
    leverPivot.userData.onClick = function (down) {
      if (P.st) { P.st.on = !!down; P.st.down = !!down; }
    };

    // 3 Spade terminal lugs extending to (10, 50), (30, 50), (50, 50)
    [10, 30, 50].forEach(px => {
      const spadeCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(px, 3.0, cz + bodyD / 2),
        new THREE.Vector3(px, 1.8, 42),
        new THREE.Vector3(px, 0.4, 50)
      ]);
      const tube = new THREE.TubeGeometry(spadeCurve, 8, 1.0, 8, false);
      const mesh = new THREE.Mesh(tube, mats.metalSilver);
      group.add(mesh);
    });

    initGroupPins(group, pDef, 4.0);

    group.update = function (part, T3, dt) {
      const isPressed = !!(part.st && (part.st.on || part.st.down));
      const targetAngle = isPressed ? -0.22 : 0.08;
      leverPivot.rotation.z += (targetAngle - leverPivot.rotation.z) * 0.4;
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     6. 'reed': Hermetic Glass Tube Reed Switch
     w: 80, h: 30, pins: [ (0, 15), (80, 15) ]
     ------------------------------------------------------------------------- */
  function buildReedSwitch(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['reed']) || { w: 80, h: 30 };

    const cx = 40, cz = 15;
    const tubeL = 42, tubeR = 3.2;

    // Clear hermetic cylindrical glass capsule
    const glassGeo = new THREE.CylinderGeometry(tubeR, tubeR, tubeL - 6, 20);
    glassGeo.rotateZ(Math.PI / 2);
    const glassMesh = new THREE.Mesh(glassGeo, mats.glassTube);
    glassMesh.position.set(cx, 6.0, cz);
    group.add(glassMesh);

    // Sealed dome glass ends
    const endGeo = new THREE.SphereGeometry(tubeR, 16, 16);
    const endL = new THREE.Mesh(endGeo, mats.glassTube);
    endL.position.set(cx - tubeL / 2 + 3, 6.0, cz);
    const endR = new THREE.Mesh(endGeo, mats.glassTube);
    endR.position.set(cx + tubeL / 2 - 3, 6.0, cz);
    group.add(endL);
    group.add(endR);

    // Two overlapping ferromagnetic nickel-iron reeds inside
    const reedMat = mats.metalSilver;
    const reedLGeo = new THREE.BoxGeometry(20, 0.4, 1.4);
    reedLGeo.translate(10, 0, 0);
    const reedL = new THREE.Mesh(reedLGeo, reedMat);
    reedL.position.set(cx - 18, 6.0, cz);
    group.add(reedL);

    const reedRGeo = new THREE.BoxGeometry(20, 0.4, 1.4);
    reedRGeo.translate(-10, 0, 0);
    const reedR = new THREE.Mesh(reedRGeo, reedMat);
    reedR.position.set(cx + 18, 6.6, cz);
    group.add(reedR);

    // Permanent bar magnet that hovers above when P.p.mag is true
    const magnetGroup = new THREE.Group();
    const magW = 20, magH = 7, magD = 10;
    const magNMat = new THREE.MeshStandardMaterial({ color: 0xcc2828, roughness: 0.35 });
    const magSMat = new THREE.MeshStandardMaterial({ color: 0x245dc4, roughness: 0.35 });

    const magNGeo = new THREE.BoxGeometry(magW / 2, magH, magD);
    const magN = new THREE.Mesh(magNGeo, magNMat);
    magN.position.set(-magW / 4, 0, 0);
    const magSGeo = new THREE.BoxGeometry(magW / 2, magH, magD);
    const magS = new THREE.Mesh(magSGeo, magSMat);
    magS.position.set(magW / 4, 0, 0);

    magnetGroup.add(magN);
    magnetGroup.add(magS);
    magnetGroup.position.set(cx, 18.0, cz);
    group.add(magnetGroup);

    // Click to toggle magnet presence
    glassMesh.userData.interact = true;
    glassMesh.userData.onClick = function () {
      if (P.p) P.p.mag = !P.p.mag;
    };
    magnetGroup.userData.interact = true;
    magnetGroup.userData.onClick = glassMesh.userData.onClick;

    // Two axial wire leads extending to (0, 15) and (80, 15)
    const leadCurveL = new THREE.CatmullRomCurve3([
      new THREE.Vector3(cx - tubeL / 2, 6.0, cz),
      new THREE.Vector3(15, 3.5, cz),
      new THREE.Vector3(0, 0.4, cz)
    ]);
    const leadCurveR = new THREE.CatmullRomCurve3([
      new THREE.Vector3(cx + tubeL / 2, 6.0, cz),
      new THREE.Vector3(65, 3.5, cz),
      new THREE.Vector3(80, 0.4, cz)
    ]);
    group.add(new THREE.Mesh(new THREE.TubeGeometry(leadCurveL, 10, 0.75, 8, false), mats.metalSilver));
    group.add(new THREE.Mesh(new THREE.TubeGeometry(leadCurveR, 10, 0.75, 8, false), mats.metalSilver));

    initGroupPins(group, pDef, 4.0);

    group.update = function (part, T3, dt) {
      const hasMag = !!(part.p && part.p.mag);
      magnetGroup.visible = hasMag;
      // Close contact gap if magnet near
      const targetGapY = hasMag ? 6.1 : 6.6;
      reedR.position.y += (targetGapY - reedR.position.y) * 0.4;
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     7. 'sigorta': 5x20 mm Glass Cartridge Fuse & PTC Resettable
     w: 80, h: 20, pins: [ (0, 10), (80, 10) ]
     ------------------------------------------------------------------------- */
  function buildFuse(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['sigorta']) || { w: 80, h: 20 };

    const cx = 40, cz = 10;
    const isPTC = (P.p && P.p.t === 'ptc');

    if (isPTC) {
      // Polymeric PTC resettable radial disc fuse (Yellow disc)
      const ptcMat = new THREE.MeshStandardMaterial({ color: 0xdeb338, roughness: 0.65 });
      const discGeo = new THREE.CylinderGeometry(7.0, 7.0, 3.0, 24);
      discGeo.rotateZ(Math.PI / 2);
      const discMesh = new THREE.Mesh(discGeo, ptcMat);
      discMesh.position.set(cx, 8.5, cz);
      discMesh.castShadow = true;
      group.add(discMesh);

      // Radial leads
      const l1 = new THREE.Mesh(new THREE.CylinderGeometry(0.65, 0.65, 8.0), mats.metalSilver);
      l1.position.set(cx - 3.5, 4.0, cz);
      const l2 = new THREE.Mesh(new THREE.CylinderGeometry(0.65, 0.65, 8.0), mats.metalSilver);
      l2.position.set(cx + 3.5, 4.0, cz);
      group.add(l1);
      group.add(l2);

      group.update = function (part) {
        const isTripped = !!(part.st && (part.st.trip || part.st.dmg));
        ptcMat.color.setHex(isTripped ? 0x7a441e : 0xdeb338);
      };
    } else {
      // 5x20 mm Glass Cartridge Fuse
      const tubeL = 36, tubeR = 3.6;

      // Clear cylindrical glass tube
      const glassGeo = new THREE.CylinderGeometry(tubeR, tubeR, tubeL - 10, 20);
      glassGeo.rotateZ(Math.PI / 2);
      const glassMesh = new THREE.Mesh(glassGeo, mats.glassTube);
      glassMesh.position.set(cx, 6.0, cz);
      group.add(glassMesh);

      // Nickel-plated brass end caps
      const capGeo = new THREE.CylinderGeometry(tubeR + 0.3, tubeR + 0.3, 5.5, 20);
      capGeo.rotateZ(Math.PI / 2);
      const capL = new THREE.Mesh(capGeo, mats.metalSilver);
      capL.position.set(cx - tubeL / 2 + 2.75, 6.0, cz);
      const capR = new THREE.Mesh(capGeo, mats.metalSilver);
      capR.position.set(cx + tubeL / 2 - 2.75, 6.0, cz);
      group.add(capL);
      group.add(capR);

      // Fuse wire filament inside
      const wireMat = new THREE.MeshBasicMaterial({ color: 0xcccccc });
      const wireGeo = new THREE.CylinderGeometry(0.25, 0.25, tubeL - 10, 8);
      wireGeo.rotateZ(Math.PI / 2);
      const wireMesh = new THREE.Mesh(wireGeo, wireMat);
      wireMesh.position.set(cx, 6.0, cz);
      group.add(wireMesh);

      // Scorched / blown carbon soot ring (visible when blown)
      const sootMat = new THREE.MeshBasicMaterial({
        color: 0x111111,
        transparent: true,
        opacity: 0.85
      });
      const sootGeo = new THREE.CylinderGeometry(tubeR - 0.2, tubeR - 0.2, 8.0, 16, 1, true);
      sootGeo.rotateZ(Math.PI / 2);
      const sootMesh = new THREE.Mesh(sootGeo, sootMat);
      sootMesh.position.set(cx, 6.0, cz);
      sootMesh.visible = false;
      group.add(sootMesh);

      // Axial clips/leads to pins (0, 10) and (80, 10)
      const leadCurveL = new THREE.CatmullRomCurve3([
        new THREE.Vector3(cx - tubeL / 2, 6.0, cz),
        new THREE.Vector3(16, 3.5, cz),
        new THREE.Vector3(0, 0.4, cz)
      ]);
      const leadCurveR = new THREE.CatmullRomCurve3([
        new THREE.Vector3(cx + tubeL / 2, 6.0, cz),
        new THREE.Vector3(64, 3.5, cz),
        new THREE.Vector3(80, 0.4, cz)
      ]);
      group.add(new THREE.Mesh(new THREE.TubeGeometry(leadCurveL, 10, 0.85, 8, false), mats.metalSilver));
      group.add(new THREE.Mesh(new THREE.TubeGeometry(leadCurveR, 10, 0.85, 8, false), mats.metalSilver));

      group.update = function (part) {
        const isBlown = !!(part.st && (part.st.dmg || part.st.blown));
        sootMesh.visible = isBlown;
        wireMesh.visible = !isBlown;
      };
    }

    initGroupPins(group, pDef, 4.0);
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     8, 9, 10. 'role-5v', 'role-12v', 'role-3v': Songle SPDT Power Relay
     w: 80, h: 70, pins: [ A1(0,15), A2(0,55), COM(80,35), NC(80,15), NO(80,55) ]
     ------------------------------------------------------------------------- */
  function buildSongleRelay(P, THREE, voltStr) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB[P.t]) || { w: 80, h: 70 };

    const cx = 40, cz = 35;
    const bodyW = 60, bodyD = 48, bodyH = 36;

    // Iconic Songle Blue Relay Cube
    const cubeGeo = new THREE.BoxGeometry(bodyW, bodyH, bodyD);
    const cubeMesh = new THREE.Mesh(cubeGeo, mats.pcbBlue);
    cubeMesh.position.set(cx, bodyH / 2 + 1.0, cz);
    cubeMesh.castShadow = true;
    group.add(cubeMesh);

    // Top face silkscreen texture
    const silkTex = getSongleRelayTexture(voltStr || '05');
    const silkMat = new THREE.MeshBasicMaterial({ map: silkTex });
    const silkGeo = new THREE.PlaneGeometry(bodyW - 2, bodyD - 2);
    silkGeo.rotateX(-Math.PI / 2);
    const silkMesh = new THREE.Mesh(silkGeo, silkMat);
    silkMesh.position.set(cx, bodyH + 1.15, cz);
    group.add(silkMesh);

    // Mechanical click indicator pip on top
    const indGeo = new THREE.BoxGeometry(4.0, 0.6, 4.0);
    const indMat = new THREE.MeshBasicMaterial({ color: 0x333333 });
    const indMesh = new THREE.Mesh(indGeo, indMat);
    indMesh.position.set(cx + bodyW * 0.35, bodyH + 1.25, cz + bodyD * 0.3);
    group.add(indMesh);

    // 5 Through-hole silver pins protruding underneath
    const pinCoords = [
      [cx - bodyW / 2 + 4, cz - 16], // A1
      [cx - bodyW / 2 + 4, cz + 16], // A2
      [cx + bodyW / 2 - 4, cz],      // COM
      [cx + bodyW / 2 - 4, cz - 16], // NC
      [cx + bodyW / 2 - 4, cz + 16]  // NO
    ];
    pinCoords.forEach(([px, pz]) => {
      const pin = new THREE.Mesh(new THREE.CylinderGeometry(0.85, 0.85, 4.0), mats.metalSilver);
      pin.position.set(px, 0.5, pz);
      group.add(pin);
    });

    // Outer lead wires connecting from relay pins to outer component pin coordinates
    const targetPins = [[0, 15], [0, 55], [80, 35], [80, 15], [80, 55]];
    targetPins.forEach(([tx, tz], i) => {
      const [sx, sz] = pinCoords[i];
      const curve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(sx, 1.0, sz),
        new THREE.Vector3((sx + tx) * 0.5, 0.8, (sz + tz) * 0.5),
        new THREE.Vector3(tx, 0.4, tz)
      ]);
      const tube = new THREE.TubeGeometry(curve, 8, 0.8, 6, false);
      group.add(new THREE.Mesh(tube, mats.metalSilver));
    });

    initGroupPins(group, pDef, 4.0);

    group.update = function (part) {
      const isOn = !!(part.st && part.st.on);
      indMat.color.setHex(isOn ? 0xffd21a : 0x222222);
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     11. 'role-modul': 1-Channel Relay Module (Optocoupled)
     w: 130, h: 80, pins: [ VCC(0,20), GND(0,40), IN(0,60), NO(130,20), COM(130,40), NC(130,60) ]
     ------------------------------------------------------------------------- */
  function buildRelayModule(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['role-modul']) || { w: 130, h: 80 };

    // Blue PCB carrier board
    const pcb = createPCB(THREE, 126, 76, 2.0, mats.pcbBlue, { radius: 3.5, mountHoles: true });
    pcb.position.set(2, 0, 2);
    group.add(pcb);

    // Blue Songle Relay in center
    const relayW = 54, relayD = 46, relayH = 34;
    const relayGeo = new THREE.BoxGeometry(relayW, relayH, relayD);
    const relayMesh = new THREE.Mesh(relayGeo, mats.pcbBlue);
    relayMesh.position.set(66, relayH / 2 + 2.0, 38);
    relayMesh.castShadow = true;
    group.add(relayMesh);

    // Relay top label
    const relayTex = getSongleRelayTexture('05');
    const rSilk = new THREE.Mesh(new THREE.PlaneGeometry(relayW - 2, relayD - 2), new THREE.MeshBasicMaterial({ map: relayTex }));
    rSilk.geometry.rotateX(-Math.PI / 2);
    rSilk.position.set(66, relayH + 2.15, 38);
    group.add(rSilk);

    // 3-screw terminal block on right (NO, COM, NC)
    const term = createScrewTerminal(THREE, 3, mats.screwTerminalBlue, 18);
    term.rotation.y = Math.PI / 2;
    term.position.set(124, 2.0, 11);
    group.add(term);

    // 3-pin male header on left (VCC, GND, IN)
    const header = createPinHeader(THREE, 3, 1, false, 18);
    header.rotation.y = Math.PI / 2;
    header.position.set(8, 2.0, 11);
    group.add(header);

    // Optical Isolator PC817 (DIP-4)
    const opto = createICChip(THREE, 8, 12, 5.0, 4, 'PC817', true);
    opto.position.set(22, 2.0, 18);
    group.add(opto);

    // S8050 Transistor and flyback diode
    const diodeGeo = new THREE.CylinderGeometry(1.2, 1.2, 5.5, 12);
    diodeGeo.rotateZ(Math.PI / 2);
    const diodeMesh = new THREE.Mesh(diodeGeo, mats.blackPlastic);
    diodeMesh.position.set(28, 3.2, 38);
    group.add(diodeMesh);

    // Power LED (Red) & Relay State LED (Green)
    const pwrLED = createSMDLED(THREE, 0xff2828);
    pwrLED.position.set(18, 2.0, 64);
    group.add(pwrLED);

    const stateLED = createSMDLED(THREE, 0x2cd945);
    stateLED.position.set(32, 2.0, 64);
    group.add(stateLED);

    initGroupPins(group, pDef, 7.5);

    group.update = function (part) {
      const isPower = !!(part.st && part.st.pw);
      const isOn = !!(part.st && part.st.on);
      pwrLED.setIntensity(isPower ? 1.0 : 0.0);
      stateLED.setIntensity(isOn ? 1.0 : 0.0);
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     12. 'irf520-modul': IRF520 MOSFET Driver Module
     w: 120, h: 70
     ------------------------------------------------------------------------- */
  function buildIrf520Module(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['irf520-modul']) || { w: 120, h: 70 };

    // Deep Red / Magenta PCB
    const pcb = createPCB(THREE, 116, 66, 2.0, mats.pcbRed, { radius: 3.0, mountHoles: true });
    pcb.position.set(2, 0, 2);
    group.add(pcb);

    // TO-220 IRF520 MOSFET standing upright
    const to220 = createTO220(THREE, 'IRF520');
    to220.position.set(65, 2.0, 36);
    to220.rotation.y = -Math.PI / 2;
    group.add(to220);

    // Two 2-position blue screw terminals on right (V+/V- and VIN/GND)
    const term1 = createScrewTerminal(THREE, 2, mats.screwTerminalBlue, 15);
    term1.rotation.y = Math.PI / 2;
    term1.position.set(114, 2.0, 6);
    group.add(term1);

    const term2 = createScrewTerminal(THREE, 2, mats.screwTerminalBlue, 15);
    term2.rotation.y = Math.PI / 2;
    term2.position.set(114, 2.0, 38);
    group.add(term2);

    // 3-pin male header on left (SIG, VCC, GND)
    const header = createPinHeader(THREE, 3, 1, false, 18);
    header.rotation.y = Math.PI / 2;
    header.position.set(8, 2.0, 8);
    group.add(header);

    // Red Gate Drive / Signal LED
    const sigLED = createSMDLED(THREE, 0xff2b2b);
    sigLED.position.set(24, 2.0, 52);
    group.add(sigLED);

    initGroupPins(group, pDef, 7.5);

    group.update = function (part) {
      const isDrive = !!(part.st && part.st.led);
      sigLED.setIntensity(isDrive ? 1.0 : 0.0);
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     13. 'mos-d4184': Dual AOD4184 MOSFET High-Power Trigger Switch Module
     w: 120, h: 70
     ------------------------------------------------------------------------- */
  function buildD4184Module(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['mos-d4184']) || { w: 120, h: 70 };

    // Blue PCB
    const pcb = createPCB(THREE, 116, 66, 2.0, mats.pcbBlue, { radius: 3.0, mountHoles: true });
    pcb.position.set(2, 0, 2);
    group.add(pcb);

    // Two TO-252 (DPAK) AOD4184 SMD Power MOSFETs
    const createDPAK = (label) => {
      const dpGroup = new THREE.Group();
      const body = new THREE.Mesh(new THREE.BoxGeometry(6.5, 2.4, 6.0), mats.smoothBlackPlastic);
      body.position.set(0, 1.2, 0);
      const tab = new THREE.Mesh(new THREE.BoxGeometry(6.6, 0.4, 3.2), mats.metalSilver);
      tab.position.set(0, 0.2, -2.8);
      dpGroup.add(body);
      dpGroup.add(tab);
      return dpGroup;
    };

    const mos1 = createDPAK('D4184');
    mos1.position.set(52, 2.0, 26);
    const mos2 = createDPAK('D4184');
    mos2.position.set(52, 2.0, 44);
    group.add(mos1);
    group.add(mos2);

    // Two heavy-duty 2-screw terminals on right (DC IN and OUT)
    const term1 = createScrewTerminal(THREE, 2, mats.screwTerminalBlue, 15);
    term1.rotation.y = Math.PI / 2;
    term1.position.set(114, 2.0, 6);
    group.add(term1);

    const term2 = createScrewTerminal(THREE, 2, mats.screwTerminalBlue, 15);
    term2.rotation.y = Math.PI / 2;
    term2.position.set(114, 2.0, 38);
    group.add(term2);

    // Trigger Header on left (TRIG/PWM, GND)
    const trigHeader = createPinHeader(THREE, 2, 1, false, 28);
    trigHeader.rotation.y = Math.PI / 2;
    trigHeader.position.set(8, 2.0, 12);
    group.add(trigHeader);

    // Red Trigger LED
    const trigLED = createSMDLED(THREE, 0xff2828);
    trigLED.position.set(78, 2.0, 52);
    group.add(trigLED);

    initGroupPins(group, pDef, 7.5);

    group.update = function (part) {
      const isDrive = !!(part.st && part.st.led);
      trigLED.setIntensity(isDrive ? 1.0 : 0.0);
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     14. 'seviye-donust': 4-channel Logic Level Converter (BSS138)
     w: 110, h: 110
     ------------------------------------------------------------------------- */
  function buildLevelConverter(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['seviye-donust']) || { w: 110, h: 110 };

    // Compact Red PCB
    const pcb = createPCB(THREE, 106, 106, 1.8, mats.pcbRed, { radius: 2.5 });
    pcb.position.set(2, 0, 2);
    group.add(pcb);

    // Two 6-pin male header rows (0.1" pitch) on left and right
    const hdrL = createPinHeader(THREE, 6, 1, false, 18);
    hdrL.rotation.y = Math.PI / 2;
    hdrL.position.set(6, 1.8, 2);
    group.add(hdrL);

    const hdrR = createPinHeader(THREE, 6, 1, false, 18);
    hdrR.rotation.y = Math.PI / 2;
    hdrR.position.set(104, 1.8, 2);
    group.add(hdrR);

    // 4 Miniature SOT-23 SMD MOSFETs (BSS138)
    const createSOT23 = () => {
      const sot = new THREE.Group();
      const body = new THREE.Mesh(new THREE.BoxGeometry(3.0, 1.1, 1.4), mats.smoothBlackPlastic);
      body.position.set(0, 0.55, 0);
      sot.add(body);
      return sot;
    };

    for (let i = 0; i < 4; i++) {
      const yPos = 18 + i * 22;
      const mos = createSOT23();
      mos.position.set(55, 1.8, yPos);
      group.add(mos);

      // Resistor networks on both sides
      const r1 = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.6, 1.2), mats.blackPlastic);
      r1.position.set(38, 2.1, yPos);
      const r2 = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.6, 1.2), mats.blackPlastic);
      r2.position.set(72, 2.1, yPos);
      group.add(r1);
      group.add(r2);
    }

    initGroupPins(group, pDef, 7.5);

    return group;
  }

  /* -------------------------------------------------------------------------
     15. 'hc05': HC-05 / HC-06 Bluetooth Serial Module
     w: 120, h: 80, pins: 6-pin right-angle header
     ------------------------------------------------------------------------- */
  function buildHc05Module(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['hc05']) || { w: 120, h: 80 };

    // Blue base carrier board (ZS-040)
    const basePcb = createPCB(THREE, 116, 76, 1.8, mats.pcbBlue, { radius: 2.5 });
    basePcb.position.set(2, 0, 2);
    group.add(basePcb);

    // 6-pin right-angle header on left
    const header = createPinHeader(THREE, 6, 1, true, 12);
    header.rotation.y = Math.PI / 2;
    header.position.set(8, 1.8, 5);
    group.add(header);

    // Bluetooth daughterboard sub-module (Blue PCB soldered flat)
    const subW = 56, subD = 66, subH = 1.2;
    const subPcb = new THREE.Mesh(new THREE.BoxGeometry(subW, subH, subD), mats.pcbBlue);
    subPcb.position.set(62, 1.8 + subH / 2, 40);
    subPcb.castShadow = true;
    group.add(subPcb);

    // Meandering gold antenna trace at top of sub-module
    const antMat = new THREE.MeshBasicMaterial({ map: getHc05AntennaTexture() });
    const antGeo = new THREE.PlaneGeometry(subW - 4, 18);
    antGeo.rotateX(-Math.PI / 2);
    const antMesh = new THREE.Mesh(antGeo, antMat);
    antMesh.position.set(62, 1.8 + subH + 0.1, 18);
    group.add(antMesh);

    // BC417 CSR Bluetooth QFN chip
    const bc417 = createICChip(THREE, 12, 12, 1.4, 28, 'CSR');
    bc417.position.set(45, 1.8 + subH, 36);
    group.add(bc417);

    // 8Mbit Flash chip
    const flash = createICChip(THREE, 8, 10, 1.2, 8, 'FLASH');
    flash.position.set(64, 1.8 + subH, 48);
    group.add(flash);

    // Crystal Oscillator can (Silver cylinder)
    const xtalGeo = new THREE.CylinderGeometry(1.6, 1.6, 5.0, 12);
    xtalGeo.rotateZ(Math.PI / 2);
    const xtal = new THREE.Mesh(xtalGeo, mats.metalSilver);
    xtal.position.set(62, 1.8 + subH + 1.2, 34);
    group.add(xtal);

    // Status LED (Red)
    const statusLED = createSMDLED(THREE, 0xff2828);
    statusLED.position.set(24, 1.8, 64);
    group.add(statusLED);

    initGroupPins(group, pDef, 7.5);

    let blinkTime = 0;
    group.update = function (part, T3, dt) {
      const isOk = !!(part.st && part.st.ok);
      blinkTime += dt || 0.016;
      // Fast pairing blink (5 Hz) when ok
      const blink = isOk ? (Math.sin(blinkTime * 25) > 0 ? 1.0 : 0.0) : 0.0;
      statusLED.setIntensity(blink);
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     16. 'nrf24': nRF24L01+ 2.4 GHz RF Transceiver Module
     w: 110, h: 70
     ------------------------------------------------------------------------- */
  function buildNrf24Module(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['nrf24']) || { w: 110, h: 70 };

    // Matte black PCB
    const pcb = createPCB(THREE, 106, 66, 1.8, mats.pcbBlack, { radius: 2.0 });
    pcb.position.set(2, 0, 2);
    group.add(pcb);

    // Serpentine gold PCB trace antenna along top
    const antMat = new THREE.MeshBasicMaterial({ map: getNrf24AntennaTexture() });
    const antGeo = new THREE.PlaneGeometry(54, 20);
    antGeo.rotateX(-Math.PI / 2);
    const antMesh = new THREE.Mesh(antGeo, antMat);
    antMesh.position.set(66, 1.9, 14);
    group.add(antMesh);

    // nRF24L01+ QFN-20 chip in center
    const chip = createICChip(THREE, 10, 10, 1.4, 20, 'nRF24');
    chip.position.set(54, 1.8, 38);
    group.add(chip);

    // 16.000 MHz Crystal can (oval metal)
    const xtalGeo = new THREE.BoxGeometry(9.0, 3.0, 4.0);
    const xtal = new THREE.Mesh(xtalGeo, mats.metalSilver);
    xtal.position.set(78, 3.2, 44);
    group.add(xtal);

    // 2x4 Dual-Row Black Header Pins
    const header = createPinHeader(THREE, 4, 2, false, 8);
    header.position.set(6, 1.8, 14);
    group.add(header);

    initGroupPins(group, pDef, 7.5);

    return group;
  }

  /* -------------------------------------------------------------------------
     17. 'rc522': MFRC522 RFID 13.56 MHz Reader Board
     w: 130, h: 110
     ------------------------------------------------------------------------- */
  function buildRc522Module(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['rc522']) || { w: 130, h: 110 };

    // Blue PCB with concentric spiral loop antenna texture
    const pcb = createPCB(THREE, 126, 106, 1.8, mats.pcbBlue, {
      radius: 3.5,
      mountHoles: true,
      texture: getRfidAntennaTexture()
    });
    pcb.position.set(2, 0, 2);
    group.add(pcb);

    // NXP MFRC522 TSSOP-32 chip
    const chip = createICChip(THREE, 12, 12, 1.5, 32, 'RC522');
    chip.position.set(48, 1.8, 48);
    group.add(chip);

    // 27.120 MHz crystal
    const xtalGeo = new THREE.BoxGeometry(8, 2.8, 3.8);
    const xtal = new THREE.Mesh(xtalGeo, mats.metalSilver);
    xtal.position.set(48, 3.0, 72);
    group.add(xtal);

    // 8-pin right-angle header on left
    const header = createPinHeader(THREE, 8, 1, true, 13);
    header.rotation.y = Math.PI / 2;
    header.position.set(8, 1.8, 4);
    group.add(header);

    // Red Power LED
    const pwrLED = createSMDLED(THREE, 0xff2828);
    pwrLED.position.set(24, 1.8, 20);
    group.add(pwrLED);

    initGroupPins(group, pDef, 7.5);

    group.update = function (part) {
      const isOk = !(part.st && part.st.dmg);
      pwrLED.setIntensity(isOk ? 1.0 : 0.0);
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     18. 'neo6m': NEO-6M GPS Receiver Module
     w: 100, h: 80
     ------------------------------------------------------------------------- */
  function buildNeo6mModule(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['neo6m']) || { w: 100, h: 80 };

    // Blue PCB
    const pcb = createPCB(THREE, 96, 76, 1.8, mats.pcbBlue, { radius: 3.0, mountHoles: true });
    pcb.position.set(2, 0, 2);
    group.add(pcb);

    // Large square ceramic patch antenna (25x25 mm) stacked on top
    const antW = 38, antD = 38, antH = 6.5;
    const antGeo = new THREE.BoxGeometry(antW, antH, antD);
    const antMesh = new THREE.Mesh(antGeo, mats.ceramicAntenna);
    antMesh.position.set(58, 1.8 + antH / 2, 40);
    antMesh.castShadow = true;
    group.add(antMesh);

    // Gold solder pip in center of ceramic antenna
    const pipGeo = new THREE.CylinderGeometry(1.2, 1.2, 0.6, 12);
    const pipMesh = new THREE.Mesh(pipGeo, mats.metalGold);
    pipMesh.position.set(58, 1.8 + antH + 0.3, 40);
    group.add(pipMesh);

    // Metal shield enclosure under the ceramic block
    const shieldGeo = new THREE.BoxGeometry(antW + 2, 2.5, antD + 2);
    const shieldMesh = new THREE.Mesh(shieldGeo, mats.metalSilver);
    shieldMesh.position.set(58, 1.8 + 1.25, 40);
    group.add(shieldMesh);

    // Backup Coin Battery (MS621FE silver coin cell)
    const batGeo = new THREE.CylinderGeometry(4.0, 4.0, 1.8, 16);
    const batMesh = new THREE.Mesh(batGeo, mats.metalSilver);
    batMesh.position.set(24, 2.6, 22);
    group.add(batMesh);

    // 4-pin male header on left
    const header = createPinHeader(THREE, 4, 1, false, 16);
    header.rotation.y = Math.PI / 2;
    header.position.set(8, 1.8, 8);
    group.add(header);

    // Green PPS lock pulse LED
    const ppsLED = createSMDLED(THREE, 0x2ee045);
    ppsLED.position.set(24, 1.8, 62);
    group.add(ppsLED);

    initGroupPins(group, pDef, 7.5);

    let ppsTimer = 0;
    group.update = function (part, T3, dt) {
      ppsTimer += dt || 0.016;
      // 1 Hz PPS GPS pulse
      const pulse = (ppsTimer % 1.0 < 0.15) ? 1.0 : 0.0;
      ppsLED.setIntensity(pulse);
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     19. 'sd-modul': MicroSD Card Breakout Board
     w: 100, h: 90
     ------------------------------------------------------------------------- */
  function buildSdModule(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['sd-modul']) || { w: 100, h: 90 };

    // Blue PCB
    const pcb = createPCB(THREE, 96, 86, 1.8, mats.pcbBlue, { radius: 3.0, mountHoles: true });
    pcb.position.set(2, 0, 2);
    group.add(pcb);

    // Push-Push Stainless Steel MicroSD Socket
    const sockW = 34, sockD = 38, sockH = 3.6;
    const sockGeo = new THREE.BoxGeometry(sockW, sockH, sockD);
    const sockMesh = new THREE.Mesh(sockGeo, mats.metalSilver);
    sockMesh.position.set(56, 1.8 + sockH / 2, 44);
    sockMesh.castShadow = true;
    group.add(sockMesh);

    // Inserted black MicroSD Card edge protruding slightly
    const cardGeo = new THREE.BoxGeometry(26, 1.4, 18);
    const cardMesh = new THREE.Mesh(cardGeo, mats.blackPlastic);
    cardMesh.position.set(56, 1.8 + sockH / 2, 56);
    group.add(cardMesh);

    // 74LVC125A Level Shifter IC
    const ic = createICChip(THREE, 8, 14, 1.4, 14, 'LVC125A');
    ic.position.set(22, 1.8, 36);
    group.add(ic);

    // 6-pin male header on left
    const header = createPinHeader(THREE, 6, 1, false, 14);
    header.rotation.y = Math.PI / 2;
    header.position.set(8, 1.8, 5);
    group.add(header);

    initGroupPins(group, pDef, 7.5);

    return group;
  }

  /* -------------------------------------------------------------------------
     20. 'sim800l': SIM800L GPRS/GSM Module (with helical spring antenna)
     w: 100, h: 90
     ------------------------------------------------------------------------- */
  function buildSim800lModule(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['sim800l']) || { w: 100, h: 90 };

    // Deep Red PCB
    const pcb = createPCB(THREE, 96, 86, 1.8, mats.pcbRed, { radius: 3.0, mountHoles: true });
    pcb.position.set(2, 0, 2);
    group.add(pcb);

    // SIMCom SIM800L Metal Shield Enclosure
    const shieldW = 44, shieldD = 44, shieldH = 3.4;
    const shieldGeo = new THREE.BoxGeometry(shieldW, shieldH, shieldD);
    const shieldMesh = new THREE.Mesh(shieldGeo, mats.metalSilver);
    shieldMesh.position.set(52, 1.8 + shieldH / 2, 44);
    shieldMesh.castShadow = true;
    group.add(shieldMesh);

    // Vertical Gold Helical Spring Antenna in corner
    const springAnt = createHelicalSpring(THREE, 2.6, 26, 12, 0.45);
    springAnt.position.set(82, 1.8, 14);
    group.add(springAnt);

    // Yellow Tantalum Filter Capacitor (for 2A GSM burst transmission)
    const tantGeo = new THREE.BoxGeometry(7.0, 3.6, 4.2);
    const tantMesh = new THREE.Mesh(tantGeo, mats.yellowTantalum);
    tantMesh.position.set(22, 3.6, 22);
    group.add(tantMesh);

    // 6-pin header on left
    const header = createPinHeader(THREE, 6, 1, false, 14);
    header.rotation.y = Math.PI / 2;
    header.position.set(8, 1.8, 5);
    group.add(header);

    // NET Status LED (Red)
    const netLED = createSMDLED(THREE, 0xff2828);
    netLED.position.set(22, 1.8, 72);
    group.add(netLED);

    initGroupPins(group, pDef, 7.5);

    let netTimer = 0;
    group.update = function (part, T3, dt) {
      netTimer += dt || 0.016;
      // Network search: fast blink; registered: slow pulse every 3s
      const blink = (netTimer % 3.0 < 0.12) ? 1.0 : 0.0;
      netLED.setIntensity(blink);
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     21. 'ds3231': High-Precision RTC Module (with CR2032 Battery)
     w: 100, h: 80
     ------------------------------------------------------------------------- */
  function buildDs3231Module(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['ds3231']) || { w: 100, h: 80 };

    // Blue PCB
    const pcb = createPCB(THREE, 96, 76, 1.8, mats.pcbBlue, { radius: 3.0, mountHoles: true });
    pcb.position.set(2, 0, 2);
    group.add(pcb);

    // CR2032 Coin Cell Battery Holder & Battery
    const batR = 14, batH = 4.0;
    const batGeo = new THREE.CylinderGeometry(batR, batR, batH, 32);
    const coinTex = getCoinCellTexture();
    const coinMat = new THREE.MeshStandardMaterial({
      map: coinTex,
      metalness: 0.85,
      roughness: 0.25
    });
    const batMesh = new THREE.Mesh(batGeo, coinMat);
    batMesh.position.set(65, 1.8 + batH / 2, 48);
    batMesh.castShadow = true;
    group.add(batMesh);

    // Spring clip holder tab
    const clipGeo = new THREE.BoxGeometry(6.0, 1.2, 18);
    const clipMesh = new THREE.Mesh(clipGeo, mats.metalSilver);
    clipMesh.position.set(65, 1.8 + batH + 0.6, 48);
    group.add(clipMesh);

    // DS3231 SO-16 Wide-Body Chip with TCXO
    const dsChip = createICChip(THREE, 12, 16, 2.2, 16, 'DS3231');
    dsChip.position.set(50, 1.8, 18);
    group.add(dsChip);

    // AT24C32 EEPROM chip (SO-8)
    const eeprom = createICChip(THREE, 8, 8, 1.4, 8, '24C32');
    eeprom.position.set(26, 1.8, 36);
    group.add(eeprom);

    // 6-pin right-angle header on left
    const header = createPinHeader(THREE, 6, 1, true, 12);
    header.rotation.y = Math.PI / 2;
    header.position.set(8, 1.8, 5);
    group.add(header);

    initGroupPins(group, pDef, 7.5);

    return group;
  }

  /* -------------------------------------------------------------------------
     22. 'ws2812': 8-Pixel WS2812B NeoPixel RGB LED Stick
     w: 160, h: 40, pins: [ DIN(0,10), VCC(0,20), GND(0,30) ]
     ------------------------------------------------------------------------- */
  function buildWs2812Stick(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['ws2812']) || { w: 160, h: 40 };

    // Elongated white/black PCB strip
    const pcb = createPCB(THREE, 156, 36, 1.8, mats.pcbBlack, { radius: 2.0 });
    pcb.position.set(2, 0, 2);
    group.add(pcb);

    // 3 Input solder pads / header pins on left
    const inHdr = createPinHeader(THREE, 3, 1, false, 10);
    inHdr.rotation.y = Math.PI / 2;
    inHdr.position.set(6, 1.8, 5);
    group.add(inHdr);

    // 8 SMD 5050 RGB LEDs spaced evenly
    const pixelMeshes = [];
    const pixelLights = [];
    const ledW = 6.5, ledD = 6.5, ledH = 2.0;

    for (let i = 0; i < 8; i++) {
      const px = 22 + i * 16.5;
      const pz = 20;

      // White plastic 5050 carrier frame
      const frameGeo = new THREE.BoxGeometry(ledW, ledH, ledD);
      const frameMesh = new THREE.Mesh(frameGeo, mats.whitePlastic);
      frameMesh.position.set(px, 1.8 + ledH / 2, pz);
      frameMesh.castShadow = true;
      group.add(frameMesh);

      // Recessed optical lens / silicon die with dynamic emissive color
      const lensGeo = new THREE.CylinderGeometry(2.3, 2.3, 0.6, 16);
      const pixelMat = new THREE.MeshStandardMaterial({
        color: 0x111111,
        emissive: 0x000000,
        emissiveIntensity: 0.0,
        roughness: 0.1,
        metalness: 0.1
      });
      const lensMesh = new THREE.Mesh(lensGeo, pixelMat);
      lensMesh.position.set(px, 1.8 + ledH + 0.1, pz);
      group.add(lensMesh);

      // Local point light for illumination
      const pLight = new THREE.PointLight(0xffffff, 0, 16);
      pLight.position.set(px, 1.8 + ledH + 2.5, pz);
      group.add(pLight);

      pixelMeshes.push(pixelMat);
      pixelLights.push(pLight);

      // 0603 Decoupling capacitor next to each LED
      const capGeo = new THREE.BoxGeometry(2.0, 0.8, 1.2);
      const capMesh = new THREE.Mesh(capGeo, mats.yellowTantalum);
      capMesh.position.set(px, 1.8 + 0.4, pz - 6.5);
      group.add(capMesh);
    }

    initGroupPins(group, pDef, 7.5);

    let animTime = 0;
    group.update = function (part, T3, dt) {
      animTime += dt || 0.016;
      const isPowered = !(part.st && part.st.ok === false);

      for (let i = 0; i < 8; i++) {
        const mat = pixelMeshes[i];
        const light = pixelLights[i];

        if (!isPowered) {
          mat.emissive.setHex(0x000000);
          mat.emissiveIntensity = 0;
          light.intensity = 0;
          continue;
        }

        // Custom pixel colors from simulator or rainbow data-flow
        if (part.st && part.st.colors && part.st.colors[i]) {
          const c = part.st.colors[i];
          mat.emissive.setRGB(c.r, c.g, c.b);
          mat.emissiveIntensity = 1.2;
          light.color.setRGB(c.r, c.g, c.b);
          light.intensity = 0.6;
        } else {
          // Dynamic rainbow wave animation
          const hue = (animTime * 0.4 + i * 0.125) % 1.0;
          const color = new THREE.Color().setHSL(hue, 1.0, 0.55);
          mat.emissive.copy(color);
          mat.emissiveIntensity = 1.4;
          light.color.copy(color);
          light.intensity = 0.65;
        }
      }
    };
    group.userData.update = group.update;

    return group;
  }

  /* =========================================================================
     4. HIGH-POWER CONNECTORS & HEADERS
     'xt60', 'xt90', 'klemens-2', 'klemens-3', 'header-pin'
     ========================================================================= */

  /* -------------------------------------------------------------------------
     22. 'xt60': XT60 High-Current Connector Pair (60A)
     w: 70, h: 50. Pins at (0, 25) [+] and (70, 25) [−]
     ------------------------------------------------------------------------- */
  function buildXT60(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['xt60']) || { w: 70, h: 50 };

    const cx = 35, cz = 25;
    const bodyW = 24, bodyD = 16, bodyH = 11;

    // 1. Polarized Chamfered Yellow Nylon Body
    const shape = new THREE.Shape();
    const hw = bodyW / 2, hd = bodyD / 2, ch = 3.6;
    // Positive terminal side (left: -hw) has 45-degree chamfers
    shape.moveTo(-hw + ch, -hd);
    shape.lineTo(hw - 1.2, -hd);
    shape.quadraticCurveTo(hw, -hd, hw, -hd + 1.2);
    shape.lineTo(hw, hd - 1.2);
    shape.quadraticCurveTo(hw, hd, hw - 1.2, hd);
    shape.lineTo(-hw + ch, hd);
    shape.lineTo(-hw, hd - ch);
    shape.lineTo(-hw, -hd + ch);
    shape.closePath();

    const extGeo = new THREE.ExtrudeGeometry(shape, {
      depth: bodyH,
      bevelEnabled: true,
      bevelThickness: 0.6,
      bevelSize: 0.6,
      bevelSegments: 2
    });
    extGeo.rotateX(Math.PI / 2);
    const bodyMesh = new THREE.Mesh(extGeo, mats.xtYellow);
    bodyMesh.position.set(cx, bodyH + 1.5, cz);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // Front mating shroud rim & recess
    const shroudGeo = new THREE.BoxGeometry(bodyW - 3, 2, bodyD - 3);
    const shroudMesh = new THREE.Mesh(shroudGeo, mats.xtYellow);
    shroudMesh.position.set(cx, bodyH + 2.5, cz);
    group.add(shroudMesh);

    // 2. Solid Gold-Plated 3.5mm Bullet Pins
    const bulletMat = mats.metalGold.clone();
    bulletMat.emissive = new THREE.Color(0x000000);
    bulletMat.emissiveIntensity = 0;

    const pinRadius = 1.75; // 3.5mm diameter
    const pinH = 8.5;
    const pinGeo = new THREE.CylinderGeometry(pinRadius, pinRadius, pinH, 24);
    const tipGeo = new THREE.CylinderGeometry(pinRadius * 0.75, pinRadius, 1.4, 24);
    const slotGeo = new THREE.BoxGeometry(pinRadius * 2.2, 3.5, 0.4);

    const leftX = cx - 6.2;  // Positive pin
    const rightX = cx + 6.2; // Negative pin

    [leftX, rightX].forEach(px => {
      const pMesh = new THREE.Mesh(pinGeo, bulletMat);
      pMesh.position.set(px, bodyH + pinH / 2 + 1.2, cz);
      pMesh.castShadow = true;
      group.add(pMesh);

      const tMesh = new THREE.Mesh(tipGeo, bulletMat);
      tMesh.position.set(px, bodyH + pinH + 1.8, cz);
      group.add(tMesh);

      const s1 = new THREE.Mesh(slotGeo, mats.blackPlastic);
      s1.position.set(px, bodyH + pinH + 0.4, cz);
      group.add(s1);

      const s2 = new THREE.Mesh(slotGeo, mats.blackPlastic);
      s2.position.set(px, bodyH + pinH + 0.4, cz);
      s2.rotation.y = Math.PI / 2;
      group.add(s2);
    });

    // 3. Molded (+) and (−) Polarity Symbols on Top Face
    const symMat = mats.xtYellow;
    const plusH = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.4, 0.7), symMat);
    plusH.position.set(leftX, bodyH + 2.4, cz - 4.5);
    const plusV = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.4, 2.4), symMat);
    plusV.position.set(leftX, bodyH + 2.4, cz - 4.5);
    group.add(plusH);
    group.add(plusV);

    const minus = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.4, 0.7), symMat);
    minus.position.set(rightX, bodyH + 2.4, cz - 4.5);
    group.add(minus);

    // Molded "XT60" relief branding on side
    const logoPlate = new THREE.Mesh(new THREE.BoxGeometry(10, 3.5, 0.4), mats.xtYellow);
    logoPlate.position.set(cx, 7, cz + bodyD / 2 + 0.5);
    group.add(logoPlate);

    // 4. Rear Solder Cup Terminals & Heatshrink Tubing
    const cupH = 7.5;
    const cupRadius = 2.4;
    const cupGeo = new THREE.CylinderGeometry(cupRadius, cupRadius, cupH, 18);
    cupGeo.rotateX(Math.PI / 2);

    const redShrink = new THREE.Mesh(cupGeo, mats.heatshrinkRed);
    redShrink.position.set(leftX, 7, cz - bodyD / 2 - cupH / 2 + 0.5);
    redShrink.castShadow = true;
    group.add(redShrink);

    const blkShrink = new THREE.Mesh(cupGeo, mats.heatshrinkBlack);
    blkShrink.position.set(rightX, 7, cz - bodyD / 2 - cupH / 2 + 0.5);
    blkShrink.castShadow = true;
    group.add(blkShrink);

    // 5. Heavy AWG 12 Flexible Silicone Lead Wires to Pins
    const wireRad = 1.4;
    const redCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(leftX, 7.0, cz - bodyD / 2 - cupH),
      new THREE.Vector3(leftX - 8, 6.0, cz - 8),
      new THREE.Vector3(8, 4.8, 20),
      new THREE.Vector3(0, 4.0, 25)
    ]);
    const redWireGeo = new THREE.TubeGeometry(redCurve, 16, wireRad, 10, false);
    const redWireMesh = new THREE.Mesh(redWireGeo, mats.heatshrinkRed);
    redWireMesh.castShadow = true;
    group.add(redWireMesh);

    const blkCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(rightX, 7.0, cz - bodyD / 2 - cupH),
      new THREE.Vector3(rightX + 8, 6.0, cz - 8),
      new THREE.Vector3(62, 4.8, 20),
      new THREE.Vector3(70, 4.0, 25)
    ]);
    const blkWireGeo = new THREE.TubeGeometry(blkCurve, 16, wireRad, 10, false);
    const blkWireMesh = new THREE.Mesh(blkWireGeo, mats.heatshrinkBlack);
    blkWireMesh.castShadow = true;
    group.add(blkWireMesh);

    const glowLight = new THREE.PointLight(0xff6600, 0, 24);
    glowLight.position.set(cx, bodyH + 3, cz);
    group.add(glowLight);

    initGroupPins(group, pDef, 4.0);

    // 6. Live Current Indication
    group.update = function (part, T3, dt) {
      const cur = Math.abs((part.st && part.st.i) || (part._is && part._is[0]) || 0);
      if (cur > 0.05) {
        const glow = Math.min(1.0, 0.25 + cur * 0.035);
        bulletMat.emissive.setRGB(1.0, 0.40, 0.08);
        bulletMat.emissiveIntensity = glow * 1.5;
        glowLight.intensity = glow * 0.85;
      } else {
        bulletMat.emissive.setHex(0x000000);
        bulletMat.emissiveIntensity = 0;
        glowLight.intensity = 0;
      }
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     23. 'xt90': XT90 Heavy-Duty Anti-Spark Connector (90A)
     w: 80, h: 55. Pins at (0, 27) [+] and (80, 27) [−]
     ------------------------------------------------------------------------- */
  function buildXT90(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['xt90']) || { w: 80, h: 55 };

    const cx = 40, cz = 27;
    const bodyW = 30, bodyD = 20, bodyH = 14;

    // 1. Heavy-Duty Polarized Chamfered Yellow Nylon Body
    const shape = new THREE.Shape();
    const hw = bodyW / 2, hd = bodyD / 2, ch = 4.8;
    shape.moveTo(-hw + ch, -hd);
    shape.lineTo(hw - 1.6, -hd);
    shape.quadraticCurveTo(hw, -hd, hw, -hd + 1.6);
    shape.lineTo(hw, hd - 1.6);
    shape.quadraticCurveTo(hw, hd, hw - 1.6, hd);
    shape.lineTo(-hw + ch, hd);
    shape.lineTo(-hw, hd - ch);
    shape.lineTo(-hw, -hd + ch);
    shape.closePath();

    const extGeo = new THREE.ExtrudeGeometry(shape, {
      depth: bodyH,
      bevelEnabled: true,
      bevelThickness: 0.8,
      bevelSize: 0.8,
      bevelSegments: 2
    });
    extGeo.rotateX(Math.PI / 2);
    const bodyMesh = new THREE.Mesh(extGeo, mats.xtYellow);
    bodyMesh.position.set(cx, bodyH + 1.8, cz);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    const collarGeo = new THREE.BoxGeometry(bodyW - 3.5, 2.5, bodyD - 3.5);
    const collarMesh = new THREE.Mesh(collarGeo, mats.xtYellow);
    collarMesh.position.set(cx, bodyH + 3.0, cz);
    group.add(collarMesh);

    // 2. Solid Gold-Plated 4.5mm Heavy Bullet Pins
    const bulletMat = mats.metalGold.clone();
    bulletMat.emissive = new THREE.Color(0x000000);
    bulletMat.emissiveIntensity = 0;

    const pinRadius = 2.25; // 4.5mm diameter
    const pinH = 11.0;
    const pinGeo = new THREE.CylinderGeometry(pinRadius, pinRadius, pinH, 28);
    const tipGeo = new THREE.CylinderGeometry(pinRadius * 0.72, pinRadius, 1.8, 28);
    const slotGeo = new THREE.BoxGeometry(pinRadius * 2.2, 4.0, 0.5);

    const leftX = cx - 7.8;  // Positive pin
    const rightX = cx + 7.8; // Negative pin

    [leftX, rightX].forEach(px => {
      const pMesh = new THREE.Mesh(pinGeo, bulletMat);
      pMesh.position.set(px, bodyH + pinH / 2 + 1.5, cz);
      pMesh.castShadow = true;
      group.add(pMesh);

      const tMesh = new THREE.Mesh(tipGeo, bulletMat);
      tMesh.position.set(px, bodyH + pinH + 2.3, cz);
      group.add(tMesh);

      const s1 = new THREE.Mesh(slotGeo, mats.blackPlastic);
      s1.position.set(px, bodyH + pinH + 0.5, cz);
      group.add(s1);

      const s2 = new THREE.Mesh(slotGeo, mats.blackPlastic);
      s2.position.set(px, bodyH + pinH + 0.5, cz);
      s2.rotation.y = Math.PI / 2;
      group.add(s2);
    });

    // 3. Iconic Anti-Spark Green Collar Ring (On Negative Shroud)
    const ringGeo = new THREE.CylinderGeometry(pinRadius + 1.2, pinRadius + 1.2, 2.6, 24, 1, true);
    const antiSparkMesh = new THREE.Mesh(ringGeo, mats.antiSparkGreen);
    antiSparkMesh.position.set(rightX, bodyH + 3.2, cz);
    group.add(antiSparkMesh);

    // 4. Molded Markings: (+), (−) and "XT90-S"
    const symMat = mats.xtYellow;
    const plusH = new THREE.Mesh(new THREE.BoxGeometry(3.0, 0.45, 0.8), symMat);
    plusH.position.set(leftX, bodyH + 2.8, cz - 6.0);
    const plusV = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.45, 3.0), symMat);
    plusV.position.set(leftX, bodyH + 2.8, cz - 6.0);
    group.add(plusH);
    group.add(plusV);

    const minus = new THREE.Mesh(new THREE.BoxGeometry(3.0, 0.45, 0.8), symMat);
    minus.position.set(rightX, bodyH + 2.8, cz - 6.0);
    group.add(minus);

    const logoPlate = new THREE.Mesh(new THREE.BoxGeometry(14, 4.0, 0.5), mats.xtYellow);
    logoPlate.position.set(cx, 8.5, cz + bodyD / 2 + 0.6);
    group.add(logoPlate);

    // 5. Heavy Rear Solder Cups & Thick Heatshrink Sleeves
    const cupH = 9.5;
    const cupRadius = 3.2;
    const cupGeo = new THREE.CylinderGeometry(cupRadius, cupRadius, cupH, 20);
    cupGeo.rotateX(Math.PI / 2);

    const redShrink = new THREE.Mesh(cupGeo, mats.heatshrinkRed);
    redShrink.position.set(leftX, 8.5, cz - bodyD / 2 - cupH / 2 + 0.6);
    redShrink.castShadow = true;
    group.add(redShrink);

    const blkShrink = new THREE.Mesh(cupGeo, mats.heatshrinkBlack);
    blkShrink.position.set(rightX, 8.5, cz - bodyD / 2 - cupH / 2 + 0.6);
    blkShrink.castShadow = true;
    group.add(blkShrink);

    // 6. Heavy AWG 10 Silicone Wires to Pin Anchors
    const wireRad = 1.75;
    const redCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(leftX, 8.5, cz - bodyD / 2 - cupH),
      new THREE.Vector3(leftX - 10, 7.0, cz - 8),
      new THREE.Vector3(10, 5.0, 22),
      new THREE.Vector3(0, 4.0, 27)
    ]);
    const redWireGeo = new THREE.TubeGeometry(redCurve, 16, wireRad, 10, false);
    const redWireMesh = new THREE.Mesh(redWireGeo, mats.heatshrinkRed);
    redWireMesh.castShadow = true;
    group.add(redWireMesh);

    const blkCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(rightX, 8.5, cz - bodyD / 2 - cupH),
      new THREE.Vector3(rightX + 10, 7.0, cz - 8),
      new THREE.Vector3(70, 5.0, 22),
      new THREE.Vector3(80, 4.0, 27)
    ]);
    const blkWireGeo = new THREE.TubeGeometry(blkCurve, 16, wireRad, 10, false);
    const blkWireMesh = new THREE.Mesh(blkWireGeo, mats.heatshrinkBlack);
    blkWireMesh.castShadow = true;
    group.add(blkWireMesh);

    const glowLight = new THREE.PointLight(0xff6600, 0, 26);
    glowLight.position.set(cx, bodyH + 4, cz);
    group.add(glowLight);

    initGroupPins(group, pDef, 4.0);

    // 7. Live Current Indication
    group.update = function (part, T3, dt) {
      const cur = Math.abs((part.st && part.st.i) || (part._is && part._is[0]) || 0);
      if (cur > 0.05) {
        const glow = Math.min(1.0, 0.25 + cur * 0.025);
        bulletMat.emissive.setRGB(1.0, 0.40, 0.08);
        bulletMat.emissiveIntensity = glow * 1.6;
        glowLight.intensity = glow * 0.9;
      } else {
        bulletMat.emissive.setHex(0x000000);
        bulletMat.emissiveIntensity = 0;
        glowLight.intensity = 0;
      }
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     Shared Helper: buildKlemens (2-pole or 3-pole 5.08mm PCB Screw Terminal)
     ------------------------------------------------------------------------- */
  function buildKlemens(P, THREE, poles) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const typeId = poles === 3 ? 'klemens-3' : 'klemens-2';
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB[typeId]) || { w: poles === 3 ? 70 : 50, h: 45 };

    const isGreen = P.p && P.p.col === 'green';
    const bodyMat = isGreen ? mats.klemensGreen : mats.klemensBlue;

    const pitch = 20.0;
    const bodyW = poles * pitch;
    const bodyH = 15.5;
    const bodyD = 18.0;
    const cx = (pDef.w || (poles * pitch)) / 2;
    const cz = 22.0;

    // 1. Modular Polycarbonate Housing Block with Chamfered Corners
    const bodyGeo = new THREE.BoxGeometry(bodyW, bodyH, bodyD);
    const bodyMesh = new THREE.Mesh(bodyGeo, bodyMat);
    bodyMesh.position.set(cx, bodyH / 2 + 1.0, cz - 2);
    bodyMesh.castShadow = true;
    group.add(bodyMesh);

    // Side dovetail interlocking tongue & groove
    const tongueGeo = new THREE.BoxGeometry(2.0, 10.0, 4.5);
    const tongue = new THREE.Mesh(tongueGeo, bodyMat);
    tongue.position.set(cx - bodyW / 2 - 1.0, bodyH / 2 + 1.0, cz - 2);
    group.add(tongue);

    const grooveGeo = new THREE.BoxGeometry(2.0, 10.0, 5.0);
    const groove = new THREE.Mesh(grooveGeo, mats.blackPlastic);
    groove.position.set(cx + bodyW / 2 - 0.2, bodyH / 2 + 1.0, cz - 2);
    group.add(groove);

    // Dynamic Materials for Screws and Clamping Cages
    const screwMat = mats.steelScrew.clone();
    screwMat.emissive = new THREE.Color(0x000000);
    screwMat.emissiveIntensity = 0;

    const cageMat = mats.metalSilver.clone();
    cageMat.emissive = new THREE.Color(0x000000);
    cageMat.emissiveIntensity = 0;

    const screwGeo = new THREE.CylinderGeometry(3.0, 3.0, 1.6, 20);
    const slotGeo = new THREE.BoxGeometry(5.0, 0.6, 0.9);
    const crossGeo = new THREE.BoxGeometry(0.9, 0.6, 5.0);
    const cageGeo = new THREE.BoxGeometry(6.4, 6.4, 5.5);
    const leafGeo = new THREE.BoxGeometry(5.6, 1.0, 4.8);
    const portHoleGeo = new THREE.BoxGeometry(7.0, 7.0, 6.0);

    const glowLights = [];

    for (let p = 0; p < poles; p++) {
      const pinX = pDef.pins && pDef.pins[p] ? pDef.pins[p].x : (15 + p * pitch);

      // Top rectangular screw cavity well
      const wellGeo = new THREE.BoxGeometry(13.5, 4.5, 13.5);
      const wellMesh = new THREE.Mesh(wellGeo, mats.blackPlastic);
      wellMesh.position.set(pinX, bodyH + 1.0, cz - 2);
      group.add(wellMesh);

      // Nickel-plated steel screw with cross/slotted head
      const screw = new THREE.Mesh(screwGeo, screwMat);
      screw.position.set(pinX, bodyH + 0.2, cz - 2);
      screw.castShadow = true;
      group.add(screw);

      const slot = new THREE.Mesh(slotGeo, mats.blackPlastic);
      slot.position.set(pinX, bodyH + 0.9, cz - 2);
      slot.rotation.y = (p * 0.75) % Math.PI;
      group.add(slot);

      const cross = new THREE.Mesh(crossGeo, mats.blackPlastic);
      cross.position.set(pinX, bodyH + 0.9, cz - 2);
      cross.rotation.y = (p * 0.75) % Math.PI;
      group.add(cross);

      // Front wire entry port tunnel
      const hole = new THREE.Mesh(portHoleGeo, mats.blackPlastic);
      hole.position.set(pinX, bodyH * 0.45 + 1.0, cz + bodyD / 2 - 2.8);
      group.add(hole);

      // Clamping elevator steel cage
      const cage = new THREE.Mesh(cageGeo, cageMat);
      cage.position.set(pinX, bodyH * 0.45 + 1.0, cz + bodyD / 2 - 4.5);
      group.add(cage);

      // Brass clamp leaf inside cage
      const leaf = new THREE.Mesh(leafGeo, mats.metalGold);
      leaf.position.set(pinX, bodyH * 0.3 + 1.0, cz + bodyD / 2 - 4.5);
      group.add(leaf);

      // Bottom through-hole solder pin extending down to board
      const pinLeadGeo = new THREE.BoxGeometry(1.1, 5.5, 1.1);
      const pinLead = new THREE.Mesh(pinLeadGeo, mats.metalSilver);
      pinLead.position.set(pinX, 2.5, cz - 2);
      group.add(pinLead);

      // Trace curve from bottom of block to pin anchor at (pinX, 4.0, 45)
      const leadCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(pinX, 1.0, cz - 2),
        new THREE.Vector3(pinX, 1.8, 32),
        new THREE.Vector3(pinX, 3.2, 40),
        new THREE.Vector3(pinX, 4.0, 45)
      ]);
      const leadMesh = new THREE.Mesh(new THREE.TubeGeometry(leadCurve, 12, 0.7, 8, false), mats.metalSilver);
      leadMesh.castShadow = true;
      group.add(leadMesh);

      // Micro point light for current delivery glow
      const pLight = new THREE.PointLight(0xff7711, 0, 16);
      pLight.position.set(pinX, bodyH + 2, cz - 2);
      group.add(pLight);
      glowLights.push(pLight);
    }

    initGroupPins(group, pDef, 4.0);

    // Live Current Indication
    group.update = function (part, T3, dt) {
      const cur = Math.abs((part.st && part.st.i) || (part._is && part._is[0]) || 0);
      if (cur > 0.05) {
        const glow = Math.min(1.0, 0.25 + cur * 0.06);
        screwMat.emissive.setRGB(1.0, 0.45, 0.1);
        screwMat.emissiveIntensity = glow * 1.4;
        cageMat.emissive.setRGB(1.0, 0.45, 0.1);
        cageMat.emissiveIntensity = glow * 0.9;
        glowLights.forEach(l => { l.intensity = glow * 0.75; });
      } else {
        screwMat.emissive.setHex(0x000000);
        screwMat.emissiveIntensity = 0;
        cageMat.emissive.setHex(0x000000);
        cageMat.emissiveIntensity = 0;
        glowLights.forEach(l => { l.intensity = 0; });
      }
    };
    group.userData.update = group.update;

    return group;
  }

  /* -------------------------------------------------------------------------
     24. 'klemens-2': 2-Position 5.08mm Screw Terminal
     ------------------------------------------------------------------------- */
  function buildKlemens2(P, THREE) {
    return buildKlemens(P, THREE, 2);
  }

  /* -------------------------------------------------------------------------
     25. 'klemens-3': 3-Position 5.08mm Screw Terminal
     ------------------------------------------------------------------------- */
  function buildKlemens3(P, THREE) {
    return buildKlemens(P, THREE, 3);
  }

  /* -------------------------------------------------------------------------
     26. 'header-pin': 2.54mm Breakaway Male / Female Pin Header Strip
     w: 90, h: 40. Supports 4-pin and 8-pin configurations.
     ------------------------------------------------------------------------- */
  function buildHeaderPin(P, THREE) {
    const group = new THREE.Group();
    const mats = getSharedMaterials(THREE);
    const pDef = (window.Devre && window.Devre.LIB && window.Devre.LIB['header-pin']) || { w: 90, h: 40 };

    const pinCount = (P.p && P.p.count === 4) ? 4 : 8;
    const isFemale = P.p && P.p.gender === 'female';
    const pitch = 10.0;
    const cz = 22.0;

    const pinMat = mats.metalGold.clone();
    pinMat.emissive = new THREE.Color(0x000000);
    pinMat.emissiveIntensity = 0;

    const baseH = isFemale ? 8.5 : 2.8;
    const cubeW = 9.2, cubeD = 9.2;
    const cubeGeo = new THREE.BoxGeometry(cubeW, baseH, cubeD);
    const notchGeo = new THREE.BoxGeometry(1.0, baseH + 0.2, 1.5);
    const footGeo = new THREE.BoxGeometry(1.5, 0.5, 1.5);

    const malePinGeo = new THREE.BoxGeometry(1.2, 12.0, 1.2);
    const pyramidTipGeo = new THREE.ConeGeometry(0.85, 1.2, 4);
    pyramidTipGeo.rotateY(Math.PI / 4);

    const femHoleGeo = new THREE.BoxGeometry(2.4, 4.0, 2.4);

    const glowLights = [];

    for (let i = 0; i < 8; i++) {
      const px = 10 + i * pitch;
      const isActive = i < pinCount;

      const cubeMesh = new THREE.Mesh(cubeGeo, isActive ? mats.headerPlastic : mats.blackPlastic);
      cubeMesh.position.set(px, baseH / 2 + 0.5, cz);
      cubeMesh.castShadow = true;
      group.add(cubeMesh);

      const f1 = new THREE.Mesh(footGeo, mats.headerPlastic);
      f1.position.set(px - 3.2, 0.25, cz - 3.2);
      const f2 = new THREE.Mesh(footGeo, mats.headerPlastic);
      f2.position.set(px + 3.2, 0.25, cz + 3.2);
      group.add(f1);
      group.add(f2);

      if (i < 7) {
        const notch1 = new THREE.Mesh(notchGeo, mats.blackPlastic);
        notch1.position.set(px + pitch / 2, baseH / 2 + 0.5, cz - cubeD / 2 + 0.7);
        const notch2 = new THREE.Mesh(notchGeo, mats.blackPlastic);
        notch2.position.set(px + pitch / 2, baseH / 2 + 0.5, cz + cubeD / 2 - 0.7);
        group.add(notch1);
        group.add(notch2);
      }

      if (isFemale) {
        const hole = new THREE.Mesh(femHoleGeo, mats.blackPlastic);
        hole.position.set(px, baseH - 1.2, cz);
        group.add(hole);

        if (isActive) {
          const contact = new THREE.Mesh(new THREE.BoxGeometry(1.6, 4.0, 0.6), pinMat);
          contact.position.set(px, baseH - 2.0, cz);
          group.add(contact);
        }

        const botPin = new THREE.Mesh(new THREE.BoxGeometry(1.0, 4.5, 1.0), pinMat);
        botPin.position.set(px, 1.0, cz);
        group.add(botPin);
      } else {
        const pinMesh = new THREE.Mesh(malePinGeo, isActive ? pinMat : mats.metalGold);
        pinMesh.position.set(px, baseH + 3.5, cz);
        pinMesh.castShadow = true;
        group.add(pinMesh);

        const tipMesh = new THREE.Mesh(pyramidTipGeo, isActive ? pinMat : mats.metalGold);
        tipMesh.position.set(px, baseH + 9.8, cz);
        group.add(tipMesh);
      }

      const leadCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(px, 0.6, cz),
        new THREE.Vector3(px, 1.8, 28),
        new THREE.Vector3(px, 3.2, 35),
        new THREE.Vector3(px, 4.0, 40)
      ]);
      const leadMesh = new THREE.Mesh(new THREE.TubeGeometry(leadCurve, 10, 0.65, 8, false), mats.metalSilver);
      leadMesh.castShadow = true;
      group.add(leadMesh);

      if (isActive) {
        const pLight = new THREE.PointLight(0xff9922, 0, 14);
        pLight.position.set(px, baseH + 3, cz);
        group.add(pLight);
        glowLights.push(pLight);
      }
    }

    initGroupPins(group, pDef, 4.0);

    // Live Current Indication
    group.update = function (part, T3, dt) {
      const cur = Math.abs((part.st && part.st.i) || (part._is && part._is[0]) || 0);
      if (cur > 0.05) {
        const glow = Math.min(1.0, 0.3 + cur * 0.15);
        pinMat.emissive.setRGB(1.0, 0.55, 0.1);
        pinMat.emissiveIntensity = glow * 1.5;
        glowLights.forEach(l => { l.intensity = glow * 0.7; });
      } else {
        pinMat.emissive.setHex(0x000000);
        pinMat.emissiveIntensity = 0;
        glowLights.forEach(l => { l.intensity = 0; });
      }
    };
    group.userData.update = group.update;

    return group;
  }


  /* =========================================================================
     REGISTRATION IN Devre3D ENGINE
     ========================================================================= */

  // Switches & Buttons
  window.Devre3D.registerModel('buton', buildButton);
  window.Devre3D.registerModel('buton4', buildButton4);
  window.Devre3D.registerModel('anahtar', buildToggleSwitch);
  window.Devre3D.registerModel('anahtar-spdt', buildSlideSwitch);
  window.Devre3D.registerModel('rocker-switch', buildRockerSwitch);
  window.Devre3D.registerModel('buton-latch', buildLatchButton);
  window.Devre3D.registerModel('limit', buildLimitSwitch);
  window.Devre3D.registerModel('reed', buildReedSwitch);
  window.Devre3D.registerModel('sigorta', buildFuse);

  // Relays & Power Switching
  window.Devre3D.registerModel('role-5v', (P, T3) => buildSongleRelay(P, T3, '05'));
  window.Devre3D.registerModel('role-12v', (P, T3) => buildSongleRelay(P, T3, '12'));
  window.Devre3D.registerModel('role-3v', (P, T3) => buildSongleRelay(P, T3, '03'));
  window.Devre3D.registerModel('role-modul', buildRelayModule);
  window.Devre3D.registerModel('irf520-modul', buildIrf520Module);
  window.Devre3D.registerModel('mos-d4184', buildD4184Module);
  window.Devre3D.registerModel('seviye-donust', buildLevelConverter);

  // Wireless, Storage, Sensors & Peripherals
  window.Devre3D.registerModel('hc05', buildHc05Module);
  window.Devre3D.registerModel('nrf24', buildNrf24Module);
  window.Devre3D.registerModel('rc522', buildRc522Module);
  window.Devre3D.registerModel('neo6m', buildNeo6mModule);
  window.Devre3D.registerModel('sd-modul', buildSdModule);
  window.Devre3D.registerModel('sim800l', buildSim800lModule);
  window.Devre3D.registerModel('ds3231', buildDs3231Module);
  window.Devre3D.registerModel('ws2812', buildWs2812Stick);

  // High-Power Connectors & Headers
  window.Devre3D.registerModel('xt60', buildXT60);
  window.Devre3D.registerModel('xt90', buildXT90);
  window.Devre3D.registerModel('klemens-2', buildKlemens2);
  window.Devre3D.registerModel('klemens-3', buildKlemens3);
  window.Devre3D.registerModel('header-pin', buildHeaderPin);

})();
