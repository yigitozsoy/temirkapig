/* =========================================================================================
   circuit-3d-power.js · Power Supplies, Batteries & Voltage Regulators 3D Models
   Part of the Devre3D circuit simulation engine for yigitozsoy.net.
   ========================================================================================= */

(function () {
  'use strict';

  // Ensure window.Devre3D namespace exists
  window.Devre3D = window.Devre3D || {};
  const Devre3D = window.Devre3D;
  let THREE = (typeof window !== 'undefined' && window.THREE) ||
              (typeof globalThis !== 'undefined' && globalThis.THREE) ||
              (typeof global !== 'undefined' && global.THREE) ||
              null;

  function resolveTHREE() {
    if (!THREE) {
      THREE = (typeof window !== 'undefined' && window.THREE) ||
              (typeof globalThis !== 'undefined' && globalThis.THREE) ||
              (typeof global !== 'undefined' && global.THREE) ||
              null;
    }
    return THREE;
  }

  Devre3D.models = Devre3D.models || {};
  Devre3D.registerModel = Devre3D.registerModel || function (type, builderFn) {
    Devre3D.models[type] = builderFn;
  };

  /* -------------------------------------------------------------------------
     Shared Procedural Materials & Textures Cache
     ------------------------------------------------------------------------- */
  const M = {};

  function initSharedMaterials() {
    resolveTHREE();
    if (M._ready || !THREE) return;
    M._ready = true;

    // Metals
    M.silver = new THREE.MeshStandardMaterial({
      color: 0xdddfec,
      roughness: 0.22,
      metalness: 0.92,
      name: 'metalSilver'
    });
    M.gold = new THREE.MeshStandardMaterial({
      color: 0xecb842,
      roughness: 0.28,
      metalness: 0.88,
      name: 'metalGold'
    });
    M.copper = new THREE.MeshStandardMaterial({
      color: 0xca6834,
      roughness: 0.32,
      metalness: 0.85,
      name: 'copperMagnetWire'
    });
    M.brass = new THREE.MeshStandardMaterial({
      color: 0xd4af37,
      roughness: 0.35,
      metalness: 0.82,
      name: 'brass'
    });
    M.aluminum = new THREE.MeshStandardMaterial({
      color: 0xd0d5dd,
      roughness: 0.45,
      metalness: 0.75,
      name: 'aluminumHeatsink'
    });
    M.darkMetal = new THREE.MeshStandardMaterial({
      color: 0x484d54,
      roughness: 0.5,
      metalness: 0.85,
      name: 'darkSteel'
    });

    // Bright Tinned Solder Pins & Heatsink Tabs
    M.solderPin = new THREE.MeshStandardMaterial({
      color: 0xebf1f8,
      roughness: 0.14,
      metalness: 0.95,
      name: 'solderPin'
    });
    M.heatsinkTab = new THREE.MeshStandardMaterial({
      color: 0xdce2ea,
      roughness: 0.28,
      metalness: 0.92,
      name: 'heatsinkTab'
    });
    M.copperCore = new THREE.MeshStandardMaterial({
      color: 0xdf6e2f,
      roughness: 0.24,
      metalness: 0.9,
      name: 'copperCore'
    });
    M.pcbGoldPad = new THREE.MeshStandardMaterial({
      color: 0xe6b93d,
      roughness: 0.26,
      metalness: 0.88,
      name: 'pcbGoldPad'
    });

    // Plastics & Enclosures
    M.absBlack = new THREE.MeshStandardMaterial({
      color: 0x16181b,
      roughness: 0.55,
      metalness: 0.08,
      name: 'absBlack'
    });
    M.nickelSpring = new THREE.MeshStandardMaterial({
      color: 0xe2e6ec,
      roughness: 0.18,
      metalness: 0.92,
      name: 'nickelSpring'
    });
    M.nickelPlate = new THREE.MeshStandardMaterial({
      color: 0xd8dde5,
      roughness: 0.22,
      metalness: 0.92,
      name: 'nickelPlate'
    });
    M.goldLeaf = new THREE.MeshStandardMaterial({
      color: 0xecb842,
      roughness: 0.24,
      metalness: 0.88,
      name: 'goldLeaf'
    });
    M.blackPlastic = new THREE.MeshStandardMaterial({
      color: 0x1b1c1e,
      roughness: 0.65,
      metalness: 0.12,
      name: 'blackABS'
    });
    M.matteCharcoal = new THREE.MeshStandardMaterial({
      color: 0x24282f,
      roughness: 0.75,
      metalness: 0.2,
      name: 'matteCharcoal'
    });
    M.darkEpoxy = new THREE.MeshStandardMaterial({
      color: 0x1e2024,
      roughness: 0.82,
      metalness: 0.15,
      name: 'darkEpoxy'
    });
    M.whitePlastic = new THREE.MeshStandardMaterial({
      color: 0xf2f4f7,
      roughness: 0.45,
      metalness: 0.05,
      name: 'whitePlastic'
    });
    M.terminalGreen = new THREE.MeshStandardMaterial({
      color: 0x1e7838,
      roughness: 0.55,
      metalness: 0.1,
      name: 'screwTerminalGreen'
    });
    M.trimpotBlue = new THREE.MeshStandardMaterial({
      color: 0x1558b0,
      roughness: 0.52,
      metalness: 0.12,
      name: 'trimpotBlue'
    });
    M.nomexYellow = new THREE.MeshStandardMaterial({
      color: 0xe0ad1e,
      roughness: 0.6,
      metalness: 0.05,
      transparent: true,
      opacity: 0.92,
      name: 'nomexTape'
    });

    // PCBs
    M.pcbBlue = new THREE.MeshStandardMaterial({
      color: 0x134888,
      roughness: 0.5,
      metalness: 0.15,
      name: 'pcbBlue'
    });
    M.pcbGreen = new THREE.MeshStandardMaterial({
      color: 0x156336,
      roughness: 0.5,
      metalness: 0.15,
      name: 'pcbGreen'
    });
    M.pcbRed = new THREE.MeshStandardMaterial({
      color: 0x9e2020,
      roughness: 0.5,
      metalness: 0.15,
      name: 'pcbRed'
    });
    M.pcbBlack = new THREE.MeshStandardMaterial({
      color: 0x161719,
      roughness: 0.65,
      metalness: 0.15,
      name: 'pcbBlack'
    });

    // Color-coded mains wires and cable jackets
    M.wireBrown = new THREE.MeshStandardMaterial({
      color: 0x7c3f1d,
      roughness: 0.5,
      metalness: 0.1,
      name: 'wireBrown'
    });
    M.wireBlue = new THREE.MeshStandardMaterial({
      color: 0x1e6bb8,
      roughness: 0.5,
      metalness: 0.1,
      name: 'wireBlue'
    });
    M.wireEarthGreen = new THREE.MeshStandardMaterial({
      color: 0x2e7d32,
      roughness: 0.5,
      metalness: 0.1,
      name: 'wireEarthGreen'
    });
    M.cableJacketBlack = new THREE.MeshStandardMaterial({
      color: 0x181a1d,
      roughness: 0.72,
      metalness: 0.08,
      name: 'cableJacketBlack'
    });
    M.ferruleSilver = new THREE.MeshStandardMaterial({
      color: 0xecf0f5,
      roughness: 0.22,
      metalness: 0.94,
      name: 'ferruleSilver'
    });

    // Acrylic / Display Smoked Glass
    M.smokedAcrylic = new THREE.MeshPhysicalMaterial ? new THREE.MeshPhysicalMaterial({
      color: 0x080a0e,
      roughness: 0.15,
      metalness: 0.1,
      transparent: true,
      opacity: 0.88,
      transmission: 0.45,
      ior: 1.5
    }) : new THREE.MeshStandardMaterial({
      color: 0x080a0e,
      roughness: 0.15,
      metalness: 0.2,
      transparent: true,
      opacity: 0.88
    });
  }

  /* -------------------------------------------------------------------------
     General 2D Canvas Silkscreen / Texture Generators
     ------------------------------------------------------------------------- */
  function makeCanvasTexture(w, h, drawFn) {
    const canvas = document.createElement('canvas');
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext('2d');
    drawFn(ctx, w, h);
    const tex = new THREE.CanvasTexture(canvas);
    tex.anisotropy = 4;
    tex.needsUpdate = true;
    return { tex, canvas, ctx };
  }

  /* -------------------------------------------------------------------------
     7-Segment LED Display Canvas Helper
     ------------------------------------------------------------------------- */
  const SEG_MAP = {
    '0': [1,1,1,1,1,1,0],
    '1': [0,1,1,0,0,0,0],
    '2': [1,1,0,1,1,0,1],
    '3': [1,1,1,1,0,0,1],
    '4': [0,1,1,0,0,1,1],
    '5': [1,0,1,1,0,1,1],
    '6': [1,0,1,1,1,1,1],
    '7': [1,1,1,0,0,0,0],
    '8': [1,1,1,1,1,1,1],
    '9': [1,1,1,1,0,1,1],
    '-': [0,0,0,0,0,0,1],
    ' ': [0,0,0,0,0,0,0]
  };

  function draw7SegmentDigit(ctx, x, y, w, h, char, hasDP, litColor, unlitColor, glow) {
    const t = Math.max(3, Math.round(w * 0.18)); // segment thickness
    const segs = SEG_MAP[char] || [0,0,0,0,0,0,0];
    const hw = w;
    const hh = h;
    const midY = y + hh / 2;

    const drawSeg = (isLit, p1, p2, isHoriz) => {
      ctx.save();
      ctx.fillStyle = isLit ? litColor : unlitColor;
      if (isLit && glow) {
        ctx.shadowColor = litColor;
        ctx.shadowBlur = 10;
      }
      ctx.beginPath();
      if (isHoriz) {
        const sx = p1.x + t * 0.5, ex = p2.x - t * 0.5, sy = p1.y;
        ctx.moveTo(sx, sy);
        ctx.lineTo(sx + t * 0.4, sy - t * 0.45);
        ctx.lineTo(ex - t * 0.4, sy - t * 0.45);
        ctx.lineTo(ex, sy);
        ctx.lineTo(ex - t * 0.4, sy + t * 0.45);
        ctx.lineTo(sx + t * 0.4, sy + t * 0.45);
        ctx.closePath();
      } else {
        const sx = p1.x, sy = p1.y + t * 0.5, ey = p2.y - t * 0.5;
        ctx.moveTo(sx, sy);
        ctx.lineTo(sx - t * 0.45, sy + t * 0.4);
        ctx.lineTo(sx - t * 0.45, ey - t * 0.4);
        ctx.lineTo(sx, ey);
        ctx.lineTo(sx + t * 0.45, ey - t * 0.4);
        ctx.lineTo(sx + t * 0.45, sy + t * 0.4);
        ctx.closePath();
      }
      ctx.fill();
      ctx.restore();
    };

    // A: top
    drawSeg(segs[0], { x: x, y: y + t * 0.5 }, { x: x + hw, y: y + t * 0.5 }, true);
    // B: top right
    drawSeg(segs[1], { x: x + hw - t * 0.5, y: y }, { x: x + hw - t * 0.5, y: midY }, false);
    // C: bottom right
    drawSeg(segs[2], { x: x + hw - t * 0.5, y: midY }, { x: x + hw - t * 0.5, y: y + hh }, false);
    // D: bottom
    drawSeg(segs[3], { x: x, y: y + hh - t * 0.5 }, { x: x + hw, y: y + hh - t * 0.5 }, true);
    // E: bottom left
    drawSeg(segs[4], { x: x + t * 0.5, y: midY }, { x: x + t * 0.5, y: y + hh }, false);
    // F: top left
    drawSeg(segs[5], { x: x + t * 0.5, y: y }, { x: x + t * 0.5, y: midY }, false);
    // G: middle
    drawSeg(segs[6], { x: x, y: midY }, { x: x + hw, y: midY }, true);

    // Decimal Point
    if (hasDP) {
      ctx.save();
      ctx.fillStyle = litColor;
      if (glow) {
        ctx.shadowColor = litColor;
        ctx.shadowBlur = 8;
      }
      ctx.beginPath();
      ctx.arc(x + hw + t * 0.7, y + hh - t * 0.6, t * 0.45, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
  }

  /* -------------------------------------------------------------------------
     Component Sub-Part Builders
     ------------------------------------------------------------------------- */

  /**
   * Builds standardized pin meshes and registers them onto the group.
   * Ensures getPinLocalPos(i) and getPinWorldPos(i) work seamlessly.
   */
  function setupPins(group, P, pinHeight, customPositions) {
    const d = (window.Devre && window.Devre.LIB && window.Devre.LIB[P.type]) || { pins: [] };
    const pins = d.pins || [];
    group.pins = [];

    const pinGeom = new THREE.CylinderGeometry(1.2, 1.2, 5.0, 12);
    pins.forEach((pinDef, i) => {
      let px = pinDef.x;
      let py = pinHeight;
      let pz = pinDef.y;

      if (customPositions && customPositions[i]) {
        px = customPositions[i].x;
        py = customPositions[i].y !== undefined ? customPositions[i].y : pinHeight;
        pz = customPositions[i].z !== undefined ? customPositions[i].z : pinDef.y;
      }

      const pinMesh = new THREE.Mesh(pinGeom, M.silver);
      pinMesh.name = 'pin_' + i;
      pinMesh.position.set(px, py, pz);
      pinMesh.castShadow = true;
      pinMesh.userData = {
        isPin: true,
        partId: P.id,
        pinIndex: i,
        pinName: pinDef.n || `${i}`,
        part: P
      };
      group.add(pinMesh);
      group.pins[i] = pinMesh;
    });

    group.getPinLocalPos = function (i) {
      if (group.pins[i]) return group.pins[i].position.clone();
      const p = pins[i] || { x: 0, y: 0 };
      return new THREE.Vector3(p.x, pinHeight, p.y);
    };

    group.getPinWorldPos = function (i) {
      const target = (this && typeof this.localToWorld === 'function') ? this : group;
      return target.localToWorld(group.getPinLocalPos(i).clone());
    };

    group.userData.getPinLocalPos = group.getPinLocalPos;
    group.userData.getPinWorldPos = group.getPinWorldPos;
  }

  /**
   * Aluminum Electrolytic Filter Capacitor (Radial Can with Embossed Safety Vent & Markings)
   */
  function createElectrolyticCap(radius, height, topScore = true, valText = '220µF 35V') {
    const capGroup = new THREE.Group();
    // Sleeve Canvas Texture with Negative Polarity Stripe & Specifications
    const { tex: sleeveTex } = makeCanvasTexture(256, 128, (ctx, cw, ch) => {
      ctx.fillStyle = '#101d2c'; // Dark metallic blue-black sleeve
      ctx.fillRect(0, 0, cw, ch);

      // White/Silver Negative Cathode Stripe
      const stripeW = cw * 0.22;
      const stripeX = cw * 0.72;
      ctx.fillStyle = '#d2d8e2';
      ctx.fillRect(stripeX, 0, stripeW, ch);

      // Minus "-" Signs in Stripe
      ctx.fillStyle = '#101d2c';
      ctx.font = 'bold 36px monospace';
      ctx.textAlign = 'center';
      for (let y = ch * 0.22; y < ch; y += ch * 0.32) {
        ctx.fillText('−', stripeX + stripeW / 2, y);
      }

      // Ratings & Branding
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 22px sans-serif';
      ctx.textAlign = 'left';
      ctx.fillText(valText, 14, ch * 0.42);

      ctx.font = '16px sans-serif';
      ctx.fillStyle = '#b0b8c4';
      ctx.fillText('105°C Low ESR', 14, ch * 0.72);
    });

    const sleeveMat = new THREE.MeshStandardMaterial({
      map: sleeveTex,
      roughness: 0.42,
      metalness: 0.22
    });

    // Cylindrical Can Body
    const bodyGeom = new THREE.CylinderGeometry(radius, radius, height, 24);
    const body = new THREE.Mesh(bodyGeom, sleeveMat);
    body.position.y = height / 2;
    body.castShadow = true;
    capGroup.add(body);

    // Aluminum top with safety score (Cross Vent / K-Vent Çentik)
    const { tex: ventTex } = makeCanvasTexture(128, 128, (ctx, cw, ch) => {
      ctx.fillStyle = '#c5ccd6';
      ctx.fillRect(0, 0, cw, ch);

      // Embossed Safety Score Lines (K-Vent / Cross)
      ctx.strokeStyle = '#4a525d';
      ctx.lineWidth = 3;
      ctx.lineCap = 'round';

      // Cross vent
      ctx.beginPath();
      ctx.moveTo(cw * 0.2, ch * 0.5);
      ctx.lineTo(cw * 0.8, ch * 0.5);
      ctx.moveTo(cw * 0.5, ch * 0.2);
      ctx.lineTo(cw * 0.5, ch * 0.8);
      ctx.stroke();

      // Outer safety circle groove
      ctx.strokeStyle = '#7c8592';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(cw / 2, ch / 2, cw * 0.42, 0, Math.PI * 2);
      ctx.stroke();
    });

    const topMat = new THREE.MeshStandardMaterial({
      map: ventTex,
      roughness: 0.28,
      metalness: 0.88
    });
    const topGeom = new THREE.CircleGeometry(radius * 0.96, 24);
    topGeom.rotateX(-Math.PI / 2);
    const topMesh = new THREE.Mesh(topGeom, topMat);
    topMesh.position.y = height + 0.03;
    capGroup.add(topMesh);

    // Bottom Rubber Bung Seal
    const bungGeom = new THREE.CylinderGeometry(radius * 0.94, radius * 0.94, 0.8, 20);
    const bung = new THREE.Mesh(bungGeom, M.blackPlastic);
    bung.position.y = 0.4;
    capGroup.add(bung);

    // 2 Tinned Solder Leads
    const leadGeom = new THREE.CylinderGeometry(0.35, 0.35, 3.5, 8);
    [-radius * 0.45, radius * 0.45].forEach(lx => {
      const lead = new THREE.Mesh(leadGeom, M.solderPin || M.silver);
      lead.position.set(lx, -1.0, 0);
      capGroup.add(lead);
    });

    return capGroup;
  }

  /**
   * Toroidal Power Inductor (Ferrite Toroid wound with Thick Enameled Copper Wire)
   */
  function createToroidInductor(outerR, tubeR, turns = 16) {
    const toroidGroup = new THREE.Group();
    // Toroidal Ferrite Core (Dark Iron-Powder / Green-Yellow Lacquer)
    const coreGeom = new THREE.TorusGeometry(outerR, tubeR, 16, 32);
    coreGeom.rotateX(Math.PI / 2);
    const coreMat = new THREE.MeshStandardMaterial({
      color: 0x1e241c, // Dark green/iron ferrite
      roughness: 0.55,
      metalness: 0.25
    });
    const core = new THREE.Mesh(coreGeom, coreMat);
    core.position.y = tubeR + 0.3;
    toroidGroup.add(core);

    // Thick Glossy Enameled Copper Magnet Wire Turns
    const wireGeom = new THREE.TorusGeometry(tubeR * 1.16, 0.65, 10, 20);
    wireGeom.rotateY(Math.PI / 2);
    const copperMat = M.copperCore || M.copper;

    for (let i = 0; i < turns; i++) {
      const angle = (i / turns) * Math.PI * 2;
      const turnMesh = new THREE.Mesh(wireGeom, copperMat);
      turnMesh.position.set(
        Math.cos(angle) * outerR,
        tubeR + 0.3,
        Math.sin(angle) * outerR
      );
      turnMesh.rotation.y = -angle;
      turnMesh.castShadow = true;
      toroidGroup.add(turnMesh);
    }

    // Lead wire terminations into PCB pads
    const leadGeom = new THREE.CylinderGeometry(0.65, 0.65, tubeR + 2.0, 8);
    const leadL = new THREE.Mesh(leadGeom, copperMat);
    leadL.position.set(-outerR * 0.7, (tubeR + 2.0) / 2, outerR * 0.7);
    toroidGroup.add(leadL);

    const leadR = new THREE.Mesh(leadGeom, copperMat);
    leadR.position.set(outerR * 0.7, (tubeR + 2.0) / 2, outerR * 0.7);
    toroidGroup.add(leadR);

    return toroidGroup;
  }

  /**
   * Blue Multi-turn Trimming Potentiometer (Bourns 3296W Precision Trimpot)
   */
  function createTrimmerPot(w = 10, h = 9.5, d = 4.8) {
    const potGroup = new THREE.Group();

    // Silkscreened Bourns 3296 Front Face
    const { tex: trimpotTex } = makeCanvasTexture(256, 256, (ctx, cw, ch) => {
      ctx.fillStyle = '#0d5cb6'; // Iconic Bourns Royal Blue
      ctx.fillRect(0, 0, cw, ch);

      // Silkscreen Markings
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 30px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('BOURNS', cw / 2, ch * 0.32);

      ctx.font = 'bold 26px monospace';
      ctx.fillText('3296', cw / 2, ch * 0.50);

      ctx.font = '22px sans-serif';
      ctx.fillStyle = '#dbe4f0';
      ctx.fillText('W 103', cw / 2, ch * 0.68); // 10k potentiometer

      // Wiper circuit schematic icon
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(cw * 0.3, ch * 0.85);
      ctx.lineTo(cw * 0.7, ch * 0.85);
      ctx.moveTo(cw * 0.5, ch * 0.85);
      ctx.lineTo(cw * 0.5, ch * 0.78);
      ctx.stroke();
    });

    const frontMat = new THREE.MeshStandardMaterial({
      map: trimpotTex,
      roughness: 0.48,
      metalness: 0.12
    });

    // Rectangular Casing
    const bodyGeom = new THREE.BoxGeometry(w, h, d);
    const bodyMats = [M.trimpotBlue, M.trimpotBlue, M.trimpotBlue, M.trimpotBlue, frontMat, M.trimpotBlue];
    const body = new THREE.Mesh(bodyGeom, bodyMats);
    body.position.set(0, h / 2, 0);
    body.castShadow = true;
    potGroup.add(body);

    // Brass Adjustment Screw on Top (Slotted Gear Head)
    const screwGeom = new THREE.CylinderGeometry(1.3, 1.3, 1.2, 16);
    const screw = new THREE.Mesh(screwGeom, M.brass);
    screw.position.set(w * 0.28, h + 0.6, 0);
    screw.castShadow = true;
    potGroup.add(screw);

    // Slotted Screwdriver Notch
    const slotGeom = new THREE.BoxGeometry(2.0, 0.45, 0.45);
    const slot = new THREE.Mesh(slotGeom, M.darkMetal);
    slot.position.set(w * 0.28, h + 1.1, 0);
    potGroup.add(slot);

    // Screwdriver Dial Alignment Dot
    const dotGeom = new THREE.CylinderGeometry(0.35, 0.35, 0.2, 8);
    const dot = new THREE.Mesh(dotGeom, M.whitePlastic);
    dot.position.set(w * 0.28, h + 1.15, 0.8);
    potGroup.add(dot);

    // 3 Tinned Solder Leads Underneath
    [-w * 0.3, 0, w * 0.3].forEach(px => {
      const pinGeom = new THREE.CylinderGeometry(0.35, 0.35, 3.0, 8);
      const pin = new THREE.Mesh(pinGeom, M.solderPin || M.silver);
      pin.position.set(px, -1.0, 0);
      potGroup.add(pin);
    });

    return potGroup;
  }

  /**
   * Screw Terminal Block (Green Pluggable or PCB type)
   */
  function createScrewTerminal(w = 16, h = 12, d = 10, poles = 2) {
    const termGroup = new THREE.Group();
    const bodyGeom = new THREE.BoxGeometry(w, h, d);
    const body = new THREE.Mesh(bodyGeom, M.terminalGreen);
    body.position.set(0, h / 2, 0);
    body.castShadow = true;
    termGroup.add(body);

    const step = w / poles;
    const startX = -w / 2 + step / 2;
    for (let i = 0; i < poles; i++) {
      const px = startX + i * step;
      // Front wire entry cage hole
      const holeGeom = new THREE.BoxGeometry(step * 0.65, h * 0.45, 1.2);
      const hole = new THREE.Mesh(holeGeom, M.darkMetal);
      hole.position.set(px, h * 0.42, d / 2 + 0.1);
      termGroup.add(hole);

      // Top clamping screw
      const screwGeom = new THREE.CylinderGeometry(1.6, 1.6, 0.6, 12);
      const screw = new THREE.Mesh(screwGeom, M.silver);
      screw.position.set(px, h + 0.2, 0);
      termGroup.add(screw);
    }
    return termGroup;
  }

  /* =========================================================================
     1. BATTERIES & HOLDERS
     ========================================================================= */

  /**
   * Konik Sarmal Çelik Tel Helezon Yay (Coiled Helical Spring)
   * Katot (-) terminali için parlak nikel kaplı TubeGeometry spiral yay
   */
  function createHelicalSpringMesh(radius, length, turns = 5, taper = 0.35, wireRadius = 0.45) {
    resolveTHREE();
    class SpringCurve extends THREE.Curve {
      constructor(r, len, tCount, tap) {
        super();
        this.r = r;
        this.len = len;
        this.turns = tCount;
        this.taper = tap;
      }
      getPoint(t, opt = new THREE.Vector3()) {
        const a = t * this.turns * Math.PI * 2;
        const cr = this.r * (1 - t * this.taper);
        return opt.set(t * this.len, cr * Math.sin(a), cr * Math.cos(a));
      }
    }
    const path = new SpringCurve(radius, length, turns, taper);
    const geom = new THREE.TubeGeometry(path, Math.max(32, Math.round(turns * 12)), wireRadius, 8, false);
    const mesh = new THREE.Mesh(geom, M.nickelSpring || M.silver);
    mesh.castShadow = true;
    return mesh;
  }

  /**
   * Preslenmiş Nikel Kaplı Kontak Plakası ve Çıkıntılı Temas Bombesi
   * Anot (+) terminali için temas plakası
   */
  function createNickelContactPlate(w, h, thick = 0.8, hasDimple = true) {
    resolveTHREE();
    const plateGroup = new THREE.Group();
    const plateGeom = new THREE.BoxGeometry(thick, h, w);
    const plate = new THREE.Mesh(plateGeom, M.nickelPlate || M.silver);
    plate.castShadow = true;
    plateGroup.add(plate);

    if (hasDimple) {
      const dimpleGeom = new THREE.CylinderGeometry(w * 0.22, w * 0.28, 1.4, 16);
      dimpleGeom.rotateZ(Math.PI / 2);
      const dimple = new THREE.Mesh(dimpleGeom, M.nickelSpring || M.silver);
      dimple.position.set(thick * 0.6, 0, 0);
      dimple.castShadow = true;
      plateGroup.add(dimple);
    }
    return plateGroup;
  }

  /**
   * Esnek Kavisli Çıkış Kablosu (Kırmızı +, Siyah -)
   */
  function createWireLeadMesh(pStart, pEnd, colorHex, wireRadius = 0.85) {
    resolveTHREE();
    const dx = pEnd.x - pStart.x;
    const dy = pEnd.y - pStart.y;
    const dz = pEnd.z - pStart.z;
    const pMid1 = new THREE.Vector3(
      pStart.x + dx * 0.35,
      pStart.y - 1.2,
      pStart.z + dz * 0.2
    );
    const pMid2 = new THREE.Vector3(
      pStart.x + dx * 0.75,
      pStart.y + 0.8,
      pStart.z + dz * 0.75
    );
    const curve = new THREE.CatmullRomCurve3([pStart, pMid1, pMid2, pEnd]);
    const geom = new THREE.TubeGeometry(curve, 18, wireRadius, 8, false);
    const mat = new THREE.MeshStandardMaterial({
      color: colorHex,
      roughness: 0.52,
      metalness: 0.08
    });
    const wireMesh = new THREE.Mesh(geom, mat);
    wireMesh.castShadow = true;

    // Uçta kalaylı lehim pini
    const tipGeom = new THREE.CylinderGeometry(0.5, 0.5, 3.5, 8);
    tipGeom.rotateZ(Math.PI / 2);
    const tipMesh = new THREE.Mesh(tipGeom, M.solderPin);
    tipMesh.position.copy(pEnd);
    tipMesh.position.x += 1.5;

    const leadGroup = new THREE.Group();
    leadGroup.add(wireMesh);
    leadGroup.add(tipMesh);
    return leadGroup;
  }

  /**
   * Taban Plastik Zemininde Kabartmalı + / - İşaretleri ve Yön Oku
   */
  function addHolderFloorMarkings(group, xCenter, yFloor, zCenter, isReversed, cellLen = 48) {
    resolveTHREE();
    const markMat = new THREE.MeshStandardMaterial({
      color: 0x2e3238,
      roughness: 0.6,
      metalness: 0.1
    });

    const plusX = isReversed ? (xCenter - cellLen * 0.36) : (xCenter + cellLen * 0.36);
    const minusX = isReversed ? (xCenter + cellLen * 0.36) : (xCenter - cellLen * 0.36);

    // Artı (+) işareti
    const p1 = new THREE.Mesh(new THREE.BoxGeometry(3.8, 0.35, 1.1), markMat);
    p1.position.set(plusX, yFloor + 0.18, zCenter);
    const p2 = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.35, 3.8), markMat);
    p2.position.set(plusX, yFloor + 0.18, zCenter);
    group.add(p1);
    group.add(p2);

    // Eksi (-) işareti
    const m1 = new THREE.Mesh(new THREE.BoxGeometry(3.8, 0.35, 1.1), markMat);
    m1.position.set(minusX, yFloor + 0.18, zCenter);
    group.add(m1);

    // Yön oku (Anota doğru yönlenir)
    const arrowDir = isReversed ? -1 : 1;
    const arrowShaft = new THREE.Mesh(new THREE.BoxGeometry(7.0, 0.3, 0.9), markMat);
    arrowShaft.position.set(xCenter, yFloor + 0.15, zCenter);
    group.add(arrowShaft);

    const arrowHeadGeom = new THREE.ConeGeometry(1.6, 2.6, 3);
    arrowHeadGeom.rotateZ(-arrowDir * Math.PI / 2);
    const arrowHead = new THREE.Mesh(arrowHeadGeom, markMat);
    arrowHead.position.set(xCenter + arrowDir * 4.2, yFloor + 0.15, zCenter);
    group.add(arrowHead);
  }

  /**
   * Yuva Tabanı Montaj Vida Delikleri (Havşalı)
   */
  function addCountersunkScrewHole(group, x, yFloor, z) {
    resolveTHREE();
    const holeGeom = new THREE.CylinderGeometry(1.4, 1.4, 2.8, 16);
    const holeMat = new THREE.MeshBasicMaterial({ color: 0x050506 });
    const hole = new THREE.Mesh(holeGeom, holeMat);
    hole.position.set(x, yFloor, z);
    group.add(hole);

    const bevelGeom = new THREE.CylinderGeometry(2.6, 1.6, 0.6, 16);
    const bevel = new THREE.Mesh(bevelGeom, M.absBlack || M.blackPlastic);
    bevel.position.set(x, yFloor + 0.3, z);
    group.add(bevel);
  }

  /**
   * Duracell Alkalin AA Pil Hücresi (Aşırı Gerçekçi Çift Tonlu Gövde)
   */
  function buildDuracellAACellMesh(radius = 7.0, length = 49, isReversed = false) {
    resolveTHREE();
    const cellGroup = new THREE.Group();

    const { tex } = makeCanvasTexture(512, 256, (ctx, cw, ch) => {
      ctx.fillStyle = '#1c1e22';
      ctx.fillRect(0, 0, cw, ch);

      // Bakır / Altın tepe başlığı (+ kutup)
      ctx.fillStyle = '#cfa32b';
      ctx.fillRect(cw * 0.72, 0, cw * 0.28, ch);

      // Gümüş ayrım çizgisi
      ctx.fillStyle = '#e2e7ee';
      ctx.fillRect(cw * 0.71, 0, 4, ch);

      // Marka & Tip yazıları
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 38px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('DURACELL', cw * 0.38, ch * 0.42);

      ctx.font = 'bold 26px monospace';
      ctx.fillStyle = '#cbd5e1';
      ctx.fillText('ALKALINE AA 1.5V', cw * 0.38, ch * 0.66);

      // Polarite sembolleri
      ctx.font = 'bold 44px sans-serif';
      ctx.fillStyle = '#ffffff';
      ctx.fillText('+', cw * 0.86, ch * 0.58);
      ctx.fillStyle = '#94a3b8';
      ctx.fillText('−', cw * 0.12, ch * 0.58);
    });

    const cylinderGeom = new THREE.CylinderGeometry(radius, radius, length, 32);
    cylinderGeom.rotateZ(Math.PI / 2);

    const bodyMat = new THREE.MeshStandardMaterial({
      map: tex,
      roughness: 0.45,
      metalness: 0.32
    });

    const bodyMesh = new THREE.Mesh(cylinderGeom, bodyMat);
    bodyMesh.castShadow = true;
    bodyMesh.receiveShadow = true;
    cellGroup.add(bodyMesh);

    // Negatif taban nikel diski (-x)
    const negDiscGeom = new THREE.CylinderGeometry(radius * 0.84, radius * 0.84, 1.0, 24);
    negDiscGeom.rotateZ(Math.PI / 2);
    const negDisc = new THREE.Mesh(negDiscGeom, M.silver);
    negDisc.position.set(-length / 2 - 0.3, 0, 0);
    negDisc.castShadow = true;
    cellGroup.add(negDisc);

    // Pozitif terminal tepe düğmesi (+x)
    const posPipGeom = new THREE.CylinderGeometry(radius * 0.38, radius * 0.38, 2.4, 24);
    posPipGeom.rotateZ(Math.PI / 2);
    const posPip = new THREE.Mesh(posPipGeom, M.silver);
    posPip.position.set(length / 2 + 1.0, 0, 0);
    posPip.castShadow = true;
    cellGroup.add(posPip);

    if (isReversed) {
      cellGroup.rotation.y = Math.PI;
    }
    return cellGroup;
  }

  /**
   * INR18650 Li-ion Pil Hücresi (Yeşil PVC Shrink Kaplama)
   */
  function buildINR18650CellMesh(radius = 9.0, length = 65, isReversed = false) {
    resolveTHREE();
    const cellGroup = new THREE.Group();

    const { tex } = makeCanvasTexture(512, 256, (ctx, cw, ch) => {
      ctx.fillStyle = '#22a857';
      ctx.fillRect(0, 0, cw, ch);

      ctx.fillStyle = '#1b8a46';
      ctx.fillRect(cw * 0.05, 0, cw * 0.03, ch);

      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 36px monospace';
      ctx.textAlign = 'center';
      ctx.fillText('INR18650-25R', cw * 0.5, ch * 0.38);

      ctx.font = 'bold 26px sans-serif';
      ctx.fillStyle = '#f0fdf4';
      ctx.fillText('SAMSUNG SDI · 3.7V 2500mAh', cw * 0.5, ch * 0.6);

      ctx.font = '18px monospace';
      ctx.fillStyle = '#e2e8f0';
      ctx.fillText('HIGH DISCHARGE LI-ION CELL', cw * 0.5, ch * 0.78);

      ctx.font = 'bold 40px sans-serif';
      ctx.fillStyle = '#ffffff';
      ctx.fillText('+', cw * 0.9, ch * 0.55);
      ctx.fillText('−', cw * 0.1, ch * 0.55);
    });

    const cylinderGeom = new THREE.CylinderGeometry(radius, radius, length, 32);
    cylinderGeom.rotateZ(Math.PI / 2);

    const bodyMat = new THREE.MeshStandardMaterial({
      map: tex,
      roughness: 0.38,
      metalness: 0.15
    });

    const bodyMesh = new THREE.Mesh(cylinderGeom, bodyMat);
    bodyMesh.castShadow = true;
    bodyMesh.receiveShadow = true;
    cellGroup.add(bodyMesh);

    // Pozitif terminal siyah yalıtım rondelası
    const washerGeom = new THREE.CylinderGeometry(radius * 0.88, radius * 0.88, 0.6, 24);
    washerGeom.rotateZ(Math.PI / 2);
    const washer = new THREE.Mesh(washerGeom, M.blackPlastic);
    washer.position.set(length / 2 + 0.1, 0, 0);
    cellGroup.add(washer);

    // Pozitif 3 delikli nikel kafa düğmesi
    const posPipGeom = new THREE.CylinderGeometry(radius * 0.45, radius * 0.45, 1.8, 20);
    posPipGeom.rotateZ(Math.PI / 2);
    const posPip = new THREE.Mesh(posPipGeom, M.silver);
    posPip.position.set(length / 2 + 0.8, 0, 0);
    posPip.castShadow = true;
    cellGroup.add(posPip);

    // Negatif terminal nikel düz disk
    const negDiscGeom = new THREE.CylinderGeometry(radius * 0.82, radius * 0.82, 0.8, 24);
    negDiscGeom.rotateZ(Math.PI / 2);
    const negDisc = new THREE.Mesh(negDiscGeom, M.silver);
    negDisc.position.set(-length / 2 - 0.2, 0, 0);
    negDisc.castShadow = true;
    cellGroup.add(negDisc);

    if (isReversed) {
      cellGroup.rotation.y = Math.PI;
    }
    return cellGroup;
  }

  /**
   * Cylindrical Battery Cell (Tekil Standart Pil: AA, AAA, 18650)
   */
  function buildCylindricalBattery(P, opts) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = opts.w || 100;
    const h = opts.h || 40;
    const radius = opts.radius || 11;
    const length = opts.length || (w - 18);
    const centerY = radius + 2.5;

    const { tex } = makeCanvasTexture(512, 256, (ctx, cw, ch) => {
      ctx.fillStyle = opts.bodyCol || '#1d1f22';
      ctx.fillRect(0, 0, cw, ch);

      ctx.fillStyle = opts.capCol || '#c89d28';
      ctx.fillRect(cw * 0.76, 0, cw * 0.24, ch);

      ctx.fillStyle = '#ffffff';
      ctx.fillRect(cw * 0.75, 0, 4, ch);

      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 36px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText(opts.title || 'ALKALINE', cw * 0.42, ch * 0.42);

      ctx.font = 'bold 28px monospace';
      ctx.fillStyle = '#d0d8e2';
      ctx.fillText(opts.sub || '1.5V BATTERY', cw * 0.42, ch * 0.64);

      ctx.font = 'bold 44px sans-serif';
      ctx.fillStyle = '#ffffff';
      ctx.fillText('+', cw * 0.88, ch * 0.56);
      ctx.fillStyle = '#888888';
      ctx.fillText('−', cw * 0.12, ch * 0.56);
    });

    const cylinderGeom = new THREE.CylinderGeometry(radius, radius, length, 32);
    cylinderGeom.rotateZ(Math.PI / 2);

    const bodyMat = new THREE.MeshStandardMaterial({
      map: tex,
      roughness: 0.45,
      metalness: 0.35
    });

    const batteryMesh = new THREE.Mesh(cylinderGeom, bodyMat);
    batteryMesh.position.set(w / 2, centerY, h / 2);
    batteryMesh.castShadow = true;
    batteryMesh.receiveShadow = true;
    batteryMesh.userData = { isPart: true, partId: P.id, part: P };
    group.add(batteryMesh);

    const negDiscGeom = new THREE.CylinderGeometry(radius * 0.82, radius * 0.82, 1.2, 24);
    negDiscGeom.rotateZ(Math.PI / 2);
    const negDisc = new THREE.Mesh(negDiscGeom, M.silver);
    negDisc.position.set(w / 2 - length / 2 - 0.4, centerY, h / 2);
    negDisc.castShadow = true;
    group.add(negDisc);

    const posPipGeom = new THREE.CylinderGeometry(radius * 0.35, radius * 0.35, 3.2, 24);
    posPipGeom.rotateZ(Math.PI / 2);
    const posPip = new THREE.Mesh(posPipGeom, M.silver);
    posPip.position.set(w / 2 + length / 2 + 1.2, centerY, h / 2);
    posPip.castShadow = true;
    group.add(posPip);

    const cradleGeom = new THREE.BoxGeometry(w - 6, 2.5, h - 8);
    const cradle = new THREE.Mesh(cradleGeom, M.blackPlastic);
    cradle.position.set(w / 2, 1.25, h / 2);
    cradle.castShadow = true;
    cradle.receiveShadow = true;
    group.add(cradle);

    setupPins(group, P, centerY);
    return group;
  }

  /**
   * 1×AA Tekli Pil Yuvası ('pil-aa-yuva')
   * Mat siyah ABS kalıplı gövde, konik helezon yay, nikel sac temas bombesi, Duracell pil ve kablo çıkışları
   */
  function buildAASingleHolder(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 100;
    const h = 44;
    const cageH = 15;
    const cellRadius = 7.0;
    const cellLen = 49;
    const centerY = cellRadius + 2.5;

    // Mat Siyah ABS Plastik Kasa Tabanı
    const floorGeom = new THREE.BoxGeometry(w - 14, 2.5, h - 8);
    const floorMesh = new THREE.Mesh(floorGeom, M.absBlack || M.blackPlastic);
    floorMesh.position.set((w - 14) / 2 + 2, 1.25, h / 2);
    floorMesh.castShadow = true;
    floorMesh.receiveShadow = true;
    floorMesh.userData = { isPart: true, partId: P.id, part: P };
    group.add(floorMesh);

    // Sol ve Sağ Uç Duvarları
    const endWallGeom = new THREE.BoxGeometry(3.0, cageH, h - 8);
    const leftWall = new THREE.Mesh(endWallGeom, M.absBlack || M.blackPlastic);
    leftWall.position.set(3.5, cageH / 2, h / 2);
    leftWall.castShadow = true;
    group.add(leftWall);

    const rightWall = new THREE.Mesh(endWallGeom, M.absBlack || M.blackPlastic);
    rightWall.position.set(w - 13.5, cageH / 2, h / 2);
    rightWall.castShadow = true;
    group.add(rightWall);

    // Ön ve Arka Yan Duvarlar (Parmak oyuklu)
    const sideWallGeom = new THREE.BoxGeometry(w - 20, cageH * 0.72, 3.0);
    const frontWall = new THREE.Mesh(sideWallGeom, M.absBlack || M.blackPlastic);
    frontWall.position.set((w - 14) / 2 + 2, (cageH * 0.72) / 2, 4 + 1.5);
    frontWall.castShadow = true;
    group.add(frontWall);

    const backWall = new THREE.Mesh(sideWallGeom, M.absBlack || M.blackPlastic);
    backWall.position.set((w - 14) / 2 + 2, (cageH * 0.72) / 2, h - 4 - 1.5);
    backWall.castShadow = true;
    group.add(backWall);

    // Montaj Vida Delikleri & Taban Kabartmaları
    addCountersunkScrewHole(group, 22, 1.3, h / 2);
    addCountersunkScrewHole(group, 66, 1.3, h / 2);
    addHolderFloorMarkings(group, (w - 14) / 2 + 2, 2.5, h / 2, false, cellLen);

    // Katot (-) Konik Sarmal Helezon Yay (Sol uçta)
    const springMesh = createHelicalSpringMesh(cellRadius * 0.72, 7.5, 5, 0.4, 0.48);
    springMesh.position.set(5.2, centerY, h / 2);
    group.add(springMesh);

    const springBaseGeom = new THREE.BoxGeometry(0.8, cellRadius * 1.5, cellRadius * 1.5);
    const springBase = new THREE.Mesh(springBaseGeom, M.nickelPlate || M.silver);
    springBase.position.set(5.0, centerY, h / 2);
    group.add(springBase);

    // Anot (+) Preslenmiş Nikel Kontak Plakası ve Temas Bombesi (Sağ uçta)
    const contactPlate = createNickelContactPlate(cellRadius * 1.5, cellRadius * 1.5, 0.8, true);
    contactPlate.position.set(w - 15.0, centerY, h / 2);
    contactPlate.rotation.y = Math.PI;
    group.add(contactPlate);

    // İçine yerleştirilmiş gerçekçi Duracell AA Alkalin Pil
    const cellMesh = buildDuracellAACellMesh(cellRadius, cellLen, false);
    cellMesh.position.set((w - 14) / 2 + 2, centerY, h / 2);
    group.add(cellMesh);

    // Kırmızı (+) ve Siyah (−) Esnek Çıkış Kabloları
    const wireRed = createWireLeadMesh(
      new THREE.Vector3(w - 14.5, centerY + 2, h / 2 - 6),
      new THREE.Vector3(w, centerY, 14),
      0xd92d20, 0.85
    );
    group.add(wireRed);

    const wireBlack = createWireLeadMesh(
      new THREE.Vector3(6.0, centerY - 2, 4 + 4),
      new THREE.Vector3(w, centerY, 30),
      0x1c1e22, 0.85
    );
    group.add(wireBlack);

    setupPins(group, P, centerY, [
      { x: 100, y: centerY, z: 14 },
      { x: 100, y: centerY, z: 30 }
    ]);
    return group;
  }

  /**
   * 2×AA & 4×AA Seri Pil Kutusu ('pil-2aa', 'pil-2aa-yuva', 'pil-4aa', 'pil-4aa-yuva')
   * Bölmeli mat siyah ABS kasa, ara kaburgalar, helezon yaylar, nikel köprüler ve piller
   */
  function buildAABatteryCage(P, cellCount) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const bayCount = cellCount === 4 ? 4 : 2;
    const w = bayCount === 4 ? 108 : 100;
    const h = bayCount === 4 ? 68 : 56;
    const cageH = 15;
    const cellRadius = 7.0;
    const cellLen = 49;
    const centerY = cellRadius + 2.5;

    // Mat Siyah ABS Plastik Kasa Tabanı
    const floorGeom = new THREE.BoxGeometry(w - 14, 2.5, h - 6);
    const floorMesh = new THREE.Mesh(floorGeom, M.absBlack || M.blackPlastic);
    floorMesh.position.set((w - 14) / 2 + 2, 1.25, h / 2);
    floorMesh.castShadow = true;
    floorMesh.receiveShadow = true;
    floorMesh.userData = { isPart: true, partId: P.id, part: P };
    group.add(floorMesh);

    // Kasa Dış Çerçeve Duvarları
    const endWallGeom = new THREE.BoxGeometry(3.0, cageH, h - 6);
    const leftWall = new THREE.Mesh(endWallGeom, M.absBlack || M.blackPlastic);
    leftWall.position.set(3.5, cageH / 2, h / 2);
    leftWall.castShadow = true;
    group.add(leftWall);

    const rightWall = new THREE.Mesh(endWallGeom, M.absBlack || M.blackPlastic);
    rightWall.position.set(w - 13.5, cageH / 2, h / 2);
    rightWall.castShadow = true;
    group.add(rightWall);

    const sideWallGeom = new THREE.BoxGeometry(w - 14, cageH, 3.0);
    const topWall = new THREE.Mesh(sideWallGeom, M.absBlack || M.blackPlastic);
    topWall.position.set((w - 14) / 2 + 2, cageH / 2, 3 + 1.5);
    group.add(topWall);

    const bottomWall = new THREE.Mesh(sideWallGeom, M.absBlack || M.blackPlastic);
    bottomWall.position.set((w - 14) / 2 + 2, cageH / 2, h - 3 - 1.5);
    group.add(bottomWall);

    // İç Bölme Kaburgaları (Compartment Divider Ribs)
    const baySpacing = (h - 12) / bayCount;
    const startZ = 6 + baySpacing / 2;

    for (let r = 1; r < bayCount; r++) {
      const ribZ = 6 + r * baySpacing;
      const ribGeom = new THREE.BoxGeometry(w - 20, cageH * 0.85, 2.0);
      const rib = new THREE.Mesh(ribGeom, M.absBlack || M.blackPlastic);
      rib.position.set((w - 14) / 2 + 2, (cageH * 0.85) / 2, ribZ);
      rib.castShadow = true;
      group.add(rib);
    }

    // Montaj Vida Delikleri
    addCountersunkScrewHole(group, (w - 14) / 2 + 2, 1.3, h / 2);

    // Her Bölme İçin Yaylar, Nikel Plakalar, Piller ve Köprüler
    for (let c = 0; c < bayCount; c++) {
      const zPos = startZ + c * baySpacing;
      const isReversed = c % 2 === 1;

      // Taban yön kabartması
      addHolderFloorMarkings(group, (w - 14) / 2 + 2, 2.5, zPos, isReversed, cellLen);

      // Katot (-) Helezon Yay & Anot (+) Kontak Sacı
      if (!isReversed) {
        const spring = createHelicalSpringMesh(cellRadius * 0.72, 7.5, 5, 0.4, 0.48);
        spring.position.set(5.2, centerY, zPos);
        group.add(spring);

        const plate = createNickelContactPlate(cellRadius * 1.5, cellRadius * 1.5, 0.8, true);
        plate.position.set(w - 15.0, centerY, zPos);
        plate.rotation.y = Math.PI;
        group.add(plate);
      } else {
        const plate = createNickelContactPlate(cellRadius * 1.5, cellRadius * 1.5, 0.8, true);
        plate.position.set(5.0, centerY, zPos);
        group.add(plate);

        const spring = createHelicalSpringMesh(cellRadius * 0.72, 7.5, 5, 0.4, 0.48);
        spring.position.set(w - 15.2, centerY, zPos);
        spring.rotation.y = Math.PI;
        group.add(spring);
      }

      // Bölmeler arası nikel seri interconnect köprü sacları
      if (c < bayCount - 1) {
        const nextZ = startZ + (c + 1) * baySpacing;
        const bridgeX = c % 2 === 0 ? 4.5 : (w - 14.5);
        const bridgeGeom = new THREE.BoxGeometry(0.8, cellRadius * 1.2, nextZ - zPos);
        const bridge = new THREE.Mesh(bridgeGeom, M.nickelPlate || M.silver);
        bridge.position.set(bridgeX, centerY, (zPos + nextZ) / 2);
        group.add(bridge);
      }

      // İçine yerleştirilmiş gerçekçi Duracell AA Alkalin Pil
      const cellMesh = buildDuracellAACellMesh(cellRadius, cellLen, isReversed);
      cellMesh.position.set((w - 14) / 2 + 2, centerY, zPos);
      group.add(cellMesh);
    }

    // Kırmızı (+) ve Siyah (−) Çıkış Kabloları
    const redPinZ = bayCount === 4 ? 10 : 16;
    const blackPinZ = bayCount === 4 ? 58 : 40;

    const wireRed = createWireLeadMesh(
      new THREE.Vector3(w - 14.5, centerY + 2, startZ),
      new THREE.Vector3(w, centerY, redPinZ),
      0xd92d20, 0.88
    );
    group.add(wireRed);

    const lastZ = startZ + (bayCount - 1) * baySpacing;
    const lastX = (bayCount % 2 === 1) ? 5.0 : (w - 14.5);
    const wireBlack = createWireLeadMesh(
      new THREE.Vector3(lastX, centerY - 2, lastZ),
      new THREE.Vector3(w, centerY, blackPinZ),
      0x1c1e22, 0.88
    );
    group.add(wireBlack);

    setupPins(group, P, centerY, [
      { x: w, y: centerY, z: redPinZ },
      { x: w, y: centerY, z: blackPinZ }
    ]);
    return group;
  }

  /**
   * 9V Standart Transistör Pili (6LR61 / PP3)
   */
  function build9VBattery(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 60;
    const h = 80;
    const thick = 32;

    const { tex } = makeCanvasTexture(512, 512, (ctx, cw, ch) => {
      ctx.fillStyle = '#22252a';
      ctx.fillRect(0, 0, cw, ch);

      ctx.fillStyle = '#cda22b';
      ctx.fillRect(0, 0, cw, ch * 0.32);

      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 76px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('9V', cw / 2, ch * 0.58);

      ctx.font = 'bold 36px monospace';
      ctx.fillStyle = '#e4ebf5';
      ctx.fillText('6LR61 ALKALINE', cw / 2, ch * 0.74);

      ctx.font = '24px sans-serif';
      ctx.fillStyle = '#9aa4b2';
      ctx.fillText('HEAVY DUTY POWER', cw / 2, ch * 0.85);

      ctx.font = 'bold 50px monospace';
      ctx.fillStyle = '#ffffff';
      ctx.fillText('+', cw * 0.32, ch * 0.22);
      ctx.fillText('−', cw * 0.68, ch * 0.22);
    });

    const bodyGeom = new THREE.BoxGeometry(w - 8, thick, h - 14);
    const bodyMat = new THREE.MeshStandardMaterial({
      map: tex,
      roughness: 0.42,
      metalness: 0.35
    });

    const body = new THREE.Mesh(bodyGeom, bodyMat);
    body.position.set(w / 2, thick / 2, h / 2 + 4);
    body.castShadow = true;
    body.receiveShadow = true;
    body.userData = { isPart: true, partId: P.id, part: P };
    group.add(body);

    const topCapGeom = new THREE.BoxGeometry(w - 7, 2.5, 12);
    const topCap = new THREE.Mesh(topCapGeom, M.blackPlastic);
    topCap.position.set(w / 2, thick / 2, 7);
    group.add(topCap);

    // Snap terminalleri (Artı yuvarlak erkek stud, Eksi taç dişi soket)
    const maleStudGeom = new THREE.CylinderGeometry(3.5, 3.8, 6.0, 16);
    const maleStud = new THREE.Mesh(maleStudGeom, M.silver);
    maleStud.position.set(20, thick / 2, 3);
    maleStud.rotation.x = Math.PI / 2;
    maleStud.castShadow = true;
    group.add(maleStud);

    const femaleSocketGeom = new THREE.CylinderGeometry(4.8, 4.8, 5.5, 8);
    const femaleSocket = new THREE.Mesh(femaleSocketGeom, M.silver);
    femaleSocket.position.set(40, thick / 2, 3);
    femaleSocket.rotation.x = Math.PI / 2;
    femaleSocket.castShadow = true;
    group.add(femaleSocket);

    setupPins(group, P, thick / 2);
    return group;
  }

  /**
   * 9V Kutulu Pil Yuvası ('pil-9v-yuva')
   * Sürgülü açma/kapama ON-OFF anahtarlı, kapaklı ABS gövde ve kablo çıkışları
   */
  function build9VHolder(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 84;
    const h = 64;
    const cageH = 22;

    // Mat Siyah ABS Kutu Gövdesi
    const boxGeom = new THREE.BoxGeometry(w - 14, cageH, h - 4);
    const boxMesh = new THREE.Mesh(boxGeom, M.absBlack || M.blackPlastic);
    boxMesh.position.set((w - 14) / 2 + 2, cageH / 2, h / 2);
    boxMesh.castShadow = true;
    boxMesh.receiveShadow = true;
    boxMesh.userData = { isPart: true, partId: P.id, part: P };
    group.add(boxMesh);

    // Kutu Kapak Yivleri & Vidalı Montaj Çıkıntıları
    const ridgeGeom = new THREE.BoxGeometry(w - 16, 1.2, 1.4);
    const ridge1 = new THREE.Mesh(ridgeGeom, M.matteCharcoal);
    ridge1.position.set((w - 14) / 2 + 2, cageH + 0.6, 20);
    group.add(ridge1);

    const ridge2 = new THREE.Mesh(ridgeGeom, M.matteCharcoal);
    ridge2.position.set((w - 14) / 2 + 2, cageH + 0.6, 44);
    group.add(ridge2);

    // 9V Kutu Etiketi
    const { tex: labelTex } = makeCanvasTexture(256, 128, (ctx, cw, ch) => {
      ctx.fillStyle = '#1c1e22';
      ctx.fillRect(0, 0, cw, ch);
      ctx.strokeStyle = '#cda22b';
      ctx.lineWidth = 4;
      ctx.strokeRect(4, 4, cw - 8, ch - 8);
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 30px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('9V BATTERY', cw / 2, ch * 0.44);
      ctx.font = 'bold 22px monospace';
      ctx.fillStyle = '#cda22b';
      ctx.fillText('HEAVY DUTY BOX', cw / 2, ch * 0.72);
    });
    const labelGeom = new THREE.PlaneGeometry(36, 18);
    labelGeom.rotateX(-Math.PI / 2);
    const labelMat = new THREE.MeshStandardMaterial({ map: labelTex, roughness: 0.4 });
    const labelMesh = new THREE.Mesh(labelGeom, labelMat);
    labelMesh.position.set(30, cageH + 0.65, 32);
    group.add(labelMesh);

    // Minyatür Sürgülü ON/OFF Switch
    const swX = 60, swZ = 32, swY = cageH + 1.2;
    const swFrameGeom = new THREE.BoxGeometry(8, 2.5, 20);
    const swFrame = new THREE.Mesh(swFrameGeom, M.nickelPlate || M.silver);
    swFrame.position.set(swX, swY, swZ);
    group.add(swFrame);

    // Switch sürgü kolu (Hareketli Parça: P.p.on ile dinamik kayar)
    const knobGeom = new THREE.BoxGeometry(5.5, 5.0, 6.0);
    const knobMat = new THREE.MeshStandardMaterial({ color: 0xd32f2f, roughness: 0.45 });
    const switchKnob = new THREE.Mesh(knobGeom, knobMat);
    switchKnob.name = 'switchKnob';
    const isSwOn = P.p.on !== undefined ? !!P.p.on : true;
    switchKnob.position.set(swX, swY + 2.5, isSwOn ? (swZ - 4.5) : (swZ + 4.5));
    switchKnob.castShadow = true;
    group.add(switchKnob);

    // ON / OFF metin plakası
    const { tex: swTex } = makeCanvasTexture(128, 64, (ctx, cw, ch) => {
      ctx.fillStyle = '#111';
      ctx.fillRect(0, 0, cw, ch);
      ctx.fillStyle = '#4caf50';
      ctx.font = 'bold 22px sans-serif';
      ctx.fillText('ON', 8, 38);
      ctx.fillStyle = '#e53935';
      ctx.fillText('OFF', 64, 38);
    });
    const swLabelGeom = new THREE.PlaneGeometry(12, 6);
    swLabelGeom.rotateX(-Math.PI / 2);
    const swLabelMesh = new THREE.Mesh(swLabelGeom, new THREE.MeshBasicMaterial({ map: swTex }));
    swLabelMesh.position.set(swX, swY + 1.3, swZ);
    group.add(swLabelMesh);

    // Kırmızı (+) ve Siyah (−) Çıkış Kabloları (Sağ kenar)
    const wireRed = createWireLeadMesh(
      new THREE.Vector3(w - 14, cageH * 0.7, 20),
      new THREE.Vector3(w, cageH * 0.7, 20),
      0xd92d20, 0.85
    );
    group.add(wireRed);

    const wireBlack = createWireLeadMesh(
      new THREE.Vector3(w - 14, cageH * 0.7, 44),
      new THREE.Vector3(w, cageH * 0.7, 44),
      0x1c1e22, 0.85
    );
    group.add(wireBlack);

    setupPins(group, P, cageH * 0.7, [
      { x: w, y: cageH * 0.7, z: 20 },
      { x: w, y: cageH * 0.7, z: 44 }
    ]);

    // Dinamik Operability Güncellemesi (Tıklama / Değer değiştiğinde switch tetiği kayar)
    function update(part) {
      const curOn = part.p.on !== undefined ? !!part.p.on : true;
      switchKnob.position.z = curOn ? (swZ - 4.5) : (swZ + 4.5);
      switchKnob.material.color.setHex(curOn ? 0xd32f2f : 0x555a64);
    }
    group.userData.update = update;
    return { group, update, getPinLocalPos: i => group.getPinLocalPos(i), getPinWorldPos: i => group.getPinWorldPos(i) };
  }

  /**
   * 18650 Li-ion Pil Yuvası ('pil-18650-yuva')
   * 1S (3.7V) / 2S (7.4V) mat siyah endüstriyel gövde, altın/nikel kontaklar, yeşil piller ve silikon kablolar
   */
  function build18650Holder(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const is2S = +P.p.cell === 2;
    const w = 108;
    const h = 54;
    const cageH = 20;
    const cellRadius = 9.0;
    const cellLen = 65;
    const centerY = cellRadius + 2.5;

    // Mat Siyah Ağır Hizmet ABS Gövde
    const floorGeom = new THREE.BoxGeometry(w - 14, 2.5, h - 4);
    const floorMesh = new THREE.Mesh(floorGeom, M.absBlack || M.blackPlastic);
    floorMesh.position.set((w - 14) / 2 + 2, 1.25, h / 2);
    floorMesh.castShadow = true;
    floorMesh.receiveShadow = true;
    floorMesh.userData = { isPart: true, partId: P.id, part: P };
    group.add(floorMesh);

    // Kasa Duvarları
    const endWallGeom = new THREE.BoxGeometry(3.5, cageH, h - 4);
    const leftWall = new THREE.Mesh(endWallGeom, M.absBlack || M.blackPlastic);
    leftWall.position.set(3.75, cageH / 2, h / 2);
    group.add(leftWall);

    const rightWall = new THREE.Mesh(endWallGeom, M.absBlack || M.blackPlastic);
    rightWall.position.set(w - 13.75, cageH / 2, h / 2);
    group.add(rightWall);

    const sideWallGeom = new THREE.BoxGeometry(w - 14, cageH * 0.8, 3.0);
    const topWall = new THREE.Mesh(sideWallGeom, M.absBlack || M.blackPlastic);
    topWall.position.set((w - 14) / 2 + 2, (cageH * 0.8) / 2, 3.5);
    group.add(topWall);

    const bottomWall = new THREE.Mesh(sideWallGeom, M.absBlack || M.blackPlastic);
    bottomWall.position.set((w - 14) / 2 + 2, (cageH * 0.8) / 2, h - 3.5);
    group.add(bottomWall);

    // Orta ayırıcı kaburga
    const midRibGeom = new THREE.BoxGeometry(w - 20, cageH * 0.75, 2.5);
    const midRib = new THREE.Mesh(midRibGeom, M.absBlack || M.blackPlastic);
    midRib.position.set((w - 14) / 2 + 2, (cageH * 0.75) / 2, h / 2);
    group.add(midRib);

    // Montaj Vida Delikleri
    addCountersunkScrewHole(group, 22, 1.3, h / 2);
    addCountersunkScrewHole(group, 76, 1.3, h / 2);

    // Hücre 1 (Üst: z = 16, Sol -, Sağ +)
    const z1 = 16;
    addHolderFloorMarkings(group, (w - 14) / 2 + 2, 2.5, z1, false, cellLen);

    const spring1 = createHelicalSpringMesh(cellRadius * 0.75, 8.5, 5, 0.35, 0.55);
    spring1.position.set(5.5, centerY, z1);
    group.add(spring1);

    const contactPlate1 = createNickelContactPlate(cellRadius * 1.5, cellRadius * 1.5, 0.9, true);
    contactPlate1.position.set(w - 15.5, centerY, z1);
    contactPlate1.rotation.y = Math.PI;
    group.add(contactPlate1);

    const cellMesh1 = buildINR18650CellMesh(cellRadius, cellLen, false);
    cellMesh1.position.set((w - 14) / 2 + 2, centerY, z1);
    group.add(cellMesh1);

    // Hücre 2 (Alt: z = 38)
    const z2 = 38;
    addHolderFloorMarkings(group, (w - 14) / 2 + 2, 2.5, z2, true, cellLen);

    const contactPlate2 = createNickelContactPlate(cellRadius * 1.5, cellRadius * 1.5, 0.9, true);
    contactPlate2.position.set(5.5, centerY, z2);
    group.add(contactPlate2);

    const spring2 = createHelicalSpringMesh(cellRadius * 0.75, 8.5, 5, 0.35, 0.55);
    spring2.position.set(w - 15.5, centerY, z2);
    spring2.rotation.y = Math.PI;
    group.add(spring2);

    // Seri bağlantı köprüsü (Altın kaplı sac)
    const bridgeGeom = new THREE.BoxGeometry(0.9, cellRadius * 1.2, z2 - z1);
    const bridge = new THREE.Mesh(bridgeGeom, M.goldLeaf || M.gold);
    bridge.position.set(5.2, centerY, (z1 + z2) / 2);
    group.add(bridge);

    // Hücre 2 Grubu (2S seçildiğinde görünür)
    const cellGroup2 = new THREE.Group();
    cellGroup2.name = 'cell2Group';
    const cellMesh2 = buildINR18650CellMesh(cellRadius, cellLen, true);
    cellMesh2.position.set((w - 14) / 2 + 2, centerY, z2);
    cellGroup2.add(cellMesh2);
    cellGroup2.visible = is2S;
    group.add(cellGroup2);

    // Kalın Silikon Çıkış Kabloları
    const wireRed = createWireLeadMesh(
      new THREE.Vector3(w - 15, centerY + 2, z1),
      new THREE.Vector3(w, centerY, 16),
      0xd92d20, 1.1
    );
    group.add(wireRed);

    const wireBlack = createWireLeadMesh(
      new THREE.Vector3(w - 15, centerY - 2, z2),
      new THREE.Vector3(w, centerY, 38),
      0x1c1e22, 1.1
    );
    group.add(wireBlack);

    setupPins(group, P, centerY, [
      { x: w, y: centerY, z: 16 },
      { x: w, y: centerY, z: 38 }
    ]);

    function update(part) {
      const cur2S = +part.p.cell === 2;
      cellGroup2.visible = cur2S;
    }
    group.userData.update = update;
    return { group, update, getPinLocalPos: i => group.getPinLocalPos(i), getPinWorldPos: i => group.getPinWorldPos(i) };
  }

  /**
   * CR2032 Düğme Pil SMD/DIP Yuvası ('pil-cr2032', 'pil-cr2032-yuva')
   * Termoplastik soket, altın taban kontağı, üst yay klipsi ve lazer markalamalı ayna pil
   */
  function buildCR2032(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 60;
    const h = 60;
    const radius = 10.5;
    const cellThick = 3.2;
    const holderH = 6.0;

    // Siyah Termoplastik Taban Soketi
    const baseGeom = new THREE.CylinderGeometry(radius * 1.25, radius * 1.28, 4.5, 32);
    const base = new THREE.Mesh(baseGeom, M.absBlack || M.blackPlastic);
    base.position.set(w / 2, 2.25, h / 2);
    base.castShadow = true;
    base.receiveShadow = true;
    base.userData = { isPart: true, partId: P.id, part: P };
    group.add(base);

    // Yan Tutma Tırnakları
    for (let a = 0; a < 3; a++) {
      const angle = (a * 2 * Math.PI) / 3 + 0.4;
      const tabGeom = new THREE.BoxGeometry(2.0, holderH, 3.5);
      const tab = new THREE.Mesh(tabGeom, M.absBlack || M.blackPlastic);
      tab.position.set(
        w / 2 + Math.cos(angle) * (radius * 1.18),
        holderH / 2,
        h / 2 + Math.sin(angle) * (radius * 1.18)
      );
      tab.rotation.y = -angle;
      group.add(tab);
    }

    // Taban Nikel/Altın Eksi Kontak Sacı (Merkez)
    const floorPlateGeom = new THREE.CylinderGeometry(radius * 0.7, radius * 0.7, 0.8, 20);
    const floorPlate = new THREE.Mesh(floorPlateGeom, M.goldLeaf || M.gold);
    floorPlate.position.set(w / 2, 3.8, h / 2);
    group.add(floorPlate);

    // CR2032 Lityum Düğme Pil (Ayna Parlaklığında Nikel/Krom)
    const { tex: coinTex } = makeCanvasTexture(512, 512, (ctx, cw, ch) => {
      ctx.fillStyle = '#e8ecf2';
      ctx.fillRect(0, 0, cw, ch);
      ctx.strokeStyle = '#c4ccd6';
      ctx.lineWidth = 6;
      ctx.beginPath();
      ctx.arc(cw / 2, ch / 2, cw * 0.44, 0, Math.PI * 2);
      ctx.stroke();

      ctx.fillStyle = '#2d3238';
      ctx.font = 'bold 54px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('+ CR2032', cw / 2, ch * 0.42);
      ctx.font = 'bold 40px sans-serif';
      ctx.fillText('3V LITHIUM', cw / 2, ch * 0.60);
      ctx.font = '24px monospace';
      ctx.fillStyle = '#64748b';
      ctx.fillText('MADE IN JAPAN', cw / 2, ch * 0.74);
    });

    const cellGeom = new THREE.CylinderGeometry(radius, radius, cellThick, 36);
    const topMat = new THREE.MeshStandardMaterial({
      map: coinTex,
      roughness: 0.16,
      metalness: 0.95
    });
    const sideMat = new THREE.MeshStandardMaterial({
      color: 0xecf0f6,
      roughness: 0.15,
      metalness: 0.95
    });
    const cell = new THREE.Mesh(cellGeom, [sideMat, topMat, sideMat]);
    cell.position.set(w / 2, 4.0 + cellThick / 2, h / 2);
    cell.castShadow = true;
    group.add(cell);

    // Üst Yay Çeliği Klipsi (Pozitif kontak kolu)
    const armGeom = new THREE.BoxGeometry(14, 1.0, 3.2);
    const arm = new THREE.Mesh(armGeom, M.nickelSpring || M.silver);
    arm.position.set(w / 2 + 7.0, 4.0 + cellThick + 0.5, h / 2);
    group.add(arm);

    // DIP / SMD Lehim Bacakları (Sol eksi, sağ artı)
    const solderPinGeom = new THREE.BoxGeometry(8, 0.8, 3.0);
    const pinNeg = new THREE.Mesh(solderPinGeom, M.solderPin);
    pinNeg.position.set(w / 2 - radius * 1.35 - 3, 2.5, h / 2);
    group.add(pinNeg);

    const pinPos = new THREE.Mesh(solderPinGeom, M.solderPin);
    pinPos.position.set(w / 2 + radius * 1.35 + 3, 2.5, h / 2);
    group.add(pinPos);

    setupPins(group, P, 3.5, [
      { x: 60, y: 3.5, z: 30 },
      { x: 0, y: 3.5, z: 30 }
    ]);
    return group;
  }

  /**
   * LiPo Battery Pack (1S - 6S Pouch Cell)
   */
  function buildLiPoBattery(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 110;
    const h = 50;
    const packH = 22;

    const cellCount = (P && P.p && P.p.cell) || 3;

    // Foil pouch texture with warning label
    const { tex } = makeCanvasTexture(512, 256, (ctx, cw, ch) => {
      // Blue/Silver foil wrap
      ctx.fillStyle = '#1c3d73';
      ctx.fillRect(0, 0, cw, ch);

      // Caution stripe
      ctx.fillStyle = '#e63946';
      ctx.fillRect(0, 0, cw, 28);
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 18px monospace';
      ctx.textAlign = 'center';
      ctx.fillText('⚠ HIGH DISCHARGE LIPO BATTERY', cw / 2, 20);

      // Specs
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 44px sans-serif';
      ctx.fillText(`${cellCount}S 11.1V 2200mAh`, cw / 2, ch * 0.48);

      ctx.font = 'bold 30px monospace';
      ctx.fillStyle = '#ffd166';
      ctx.fillText('45C DISCHARGE · 98Wh', cw / 2, ch * 0.72);

      ctx.font = '16px sans-serif';
      ctx.fillStyle = '#ccd9ea';
      ctx.fillText('NEVER CHARGE UNATTENDED · USE BALANCER', cw / 2, ch * 0.88);
    });

    const pouchGeom = new THREE.BoxGeometry(w - 18, packH, h - 8);
    const pouchMat = new THREE.MeshStandardMaterial({
      map: tex,
      roughness: 0.35,
      metalness: 0.55
    });
    const pouch = new THREE.Mesh(pouchGeom, pouchMat);
    pouch.position.set((w - 18) / 2 + 4, packH / 2, h / 2);
    pouch.castShadow = true;
    pouch.receiveShadow = true;
    pouch.userData = { isPart: true, partId: P.id, part: P };
    group.add(pouch);

    // Thick silicone discharge cables (Red & Black) extending to right pins
    const redCableGeom = new THREE.CylinderGeometry(2.0, 2.0, 18, 12);
    redCableGeom.rotateZ(Math.PI / 2);
    const redCableMat = new THREE.MeshStandardMaterial({ color: 0xdf2020, roughness: 0.6 });
    const redCable = new THREE.Mesh(redCableGeom, redCableMat);
    redCable.position.set(w - 12, packH * 0.6, 15);
    group.add(redCable);

    const blackCableGeom = new THREE.CylinderGeometry(2.0, 2.0, 18, 12);
    blackCableGeom.rotateZ(Math.PI / 2);
    const blackCableMat = new THREE.MeshStandardMaterial({ color: 0x121316, roughness: 0.6 });
    const blackCable = new THREE.Mesh(blackCableGeom, blackCableMat);
    blackCable.position.set(w - 12, packH * 0.6, 35);
    group.add(blackCable);

    // White JST-XH multi-pin balance tap connector
    const balanceTapGeom = new THREE.BoxGeometry(10, 4.5, 12);
    const balanceTap = new THREE.Mesh(balanceTapGeom, M.whitePlastic);
    balanceTap.position.set((w - 18) / 2 + 10, packH + 2.4, h / 2 - 12);
    group.add(balanceTap);

    setupPins(group, P, packH * 0.6);
    return group;
  }

  /**
   * 12V Sealed Lead-Acid Battery (VRLA / AGM 7Ah)
   */
  function buildLeadAcidBattery(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 110;
    const h = 70;
    const caseH = 48;

    // Front specification label
    const { tex } = makeCanvasTexture(512, 256, (ctx, cw, ch) => {
      ctx.fillStyle = '#16171a';
      ctx.fillRect(0, 0, cw, ch);

      // Warning top bar
      ctx.fillStyle = '#c52828';
      ctx.fillRect(0, 0, cw, 22);

      // Title & Specs
      ctx.fillStyle = '#f0f4f8';
      ctx.font = 'bold 48px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('12V 7.0Ah / 20HR', cw / 2, ch * 0.38);

      ctx.font = 'bold 26px monospace';
      ctx.fillStyle = '#9aa5b4';
      ctx.fillText('VALVE REGULATED RECHARGEABLE', cw / 2, ch * 0.58);

      ctx.font = 'bold 22px monospace';
      ctx.fillStyle = '#5bc0be';
      ctx.fillText('CONSTANT VOLTAGE CHARGE: 14.4-15.0V', cw / 2, ch * 0.74);

      ctx.fillStyle = '#e0a928';
      ctx.fillText('Pb  RECYCLE · NON-SPILLABLE', cw / 2, ch * 0.90);
    });

    const caseGeom = new THREE.BoxGeometry(w - 6, caseH, h - 8);
    const caseMat = new THREE.MeshStandardMaterial({
      color: 0x18191c,
      roughness: 0.7,
      metalness: 0.15
    });
    const labelMat = new THREE.MeshStandardMaterial({
      map: tex,
      roughness: 0.5,
      metalness: 0.2
    });

    const mats = [caseMat, caseMat, caseMat, caseMat, labelMat, caseMat];
    const caseMesh = new THREE.Mesh(caseGeom, mats);
    caseMesh.position.set(w / 2, caseH / 2, h / 2 + 2);
    caseMesh.castShadow = true;
    caseMesh.receiveShadow = true;
    caseMesh.userData = { isPart: true, partId: P.id, part: P };
    group.add(caseMesh);

    // Faston 0.25" Spade Terminals at z=0 (top edge)
    // Red Collar (+) at x=30
    const redCollarGeom = new THREE.BoxGeometry(10, 4, 8);
    const redCollarMat = new THREE.MeshStandardMaterial({ color: 0xd62828, roughness: 0.6 });
    const redCollar = new THREE.Mesh(redCollarGeom, redCollarMat);
    redCollar.position.set(30, caseH + 2, 4);
    group.add(redCollar);

    const posSpadeGeom = new THREE.BoxGeometry(6.35, 8.0, 0.8);
    const posSpade = new THREE.Mesh(posSpadeGeom, M.silver);
    posSpade.position.set(30, caseH + 6.0, 4);
    group.add(posSpade);

    // Black Collar (-) at x=80
    const blackCollarGeom = new THREE.BoxGeometry(10, 4, 8);
    const blackCollar = new THREE.Mesh(blackCollarGeom, M.blackPlastic);
    blackCollar.position.set(80, caseH + 2, 4);
    group.add(blackCollar);

    const negSpadeGeom = new THREE.BoxGeometry(6.35, 8.0, 0.8);
    const negSpade = new THREE.Mesh(negSpadeGeom, M.silver);
    negSpade.position.set(80, caseH + 6.0, 4);
    group.add(negSpade);

    // Center folding carrying handle
    const handleGeom = new THREE.BoxGeometry(50, 4.5, 6);
    const handle = new THREE.Mesh(handleGeom, M.blackPlastic);
    handle.position.set(w / 2, caseH + 2.5, h / 2);
    group.add(handle);

    setupPins(group, P, caseH + 6.0);
    return group;
  }

  /* =========================================================================
     2. POWER SOURCES & GENERATORS
     ========================================================================= */

  /**
   * Benchtop Regulated DC Power Supply (CV / CC)
   */
  function buildLabPowerSupply(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 120;
    const h = 80;
    const chassisH = 55;

    // Metal Instrument Cabinet
    const cabinetGeom = new THREE.BoxGeometry(w, chassisH, h - 8);
    const cabinetMat = new THREE.MeshStandardMaterial({
      color: 0x30353c,
      roughness: 0.65,
      metalness: 0.45
    });
    const cabinet = new THREE.Mesh(cabinetGeom, cabinetMat);
    cabinet.position.set(w / 2, chassisH / 2, (h - 8) / 2);
    cabinet.castShadow = true;
    cabinet.receiveShadow = true;
    cabinet.userData = { isPart: true, partId: P.id, part: P };
    group.add(cabinet);

    // Front Bezel Frame
    const bezelGeom = new THREE.BoxGeometry(w - 4, chassisH - 4, 3);
    const bezel = new THREE.Mesh(bezelGeom, M.blackPlastic);
    bezel.position.set(w / 2, chassisH / 2, h - 7);
    group.add(bezel);

    // Smoked Acrylic Display Panel with Live Canvas Readouts
    const dispW = 400;
    const dispH = 160;
    const { tex: dispTex, canvas: dispCanvas, ctx: dispCtx } = makeCanvasTexture(dispW, dispH, (ctx, cw, ch) => {
      ctx.fillStyle = '#0a0d10';
      ctx.fillRect(0, 0, cw, ch);

      // Voltage LED display (Red)
      ctx.fillStyle = '#ff2a2a';
      ctx.font = 'bold 56px monospace';
      ctx.textAlign = 'right';
      ctx.fillText('05.00', cw * 0.44, ch * 0.65);
      ctx.font = 'bold 22px monospace';
      ctx.fillText('V', cw * 0.48, ch * 0.65);

      // Current LED display (Green)
      ctx.fillStyle = '#39e75f';
      ctx.font = 'bold 56px monospace';
      ctx.fillText('0.000', cw * 0.92, ch * 0.65);
      ctx.font = 'bold 22px monospace';
      ctx.fillText('A', cw * 0.96, ch * 0.65);

      // Header Labels
      ctx.fillStyle = '#8e9aa8';
      ctx.font = '16px sans-serif';
      ctx.textAlign = 'left';
      ctx.fillText('VOLTAGE', 24, 28);
      ctx.fillText('CURRENT', cw * 0.54, 28);
    });

    const dispMat = new THREE.MeshStandardMaterial({
      map: dispTex,
      roughness: 0.2,
      metalness: 0.1
    });
    const dispMesh = new THREE.Mesh(new THREE.BoxGeometry(w - 18, 22, 1), dispMat);
    dispMesh.position.set(w / 2, chassisH - 16, h - 5.2);
    group.add(dispMesh);

    // CC & CV Indicator LEDs
    const ledGeom = new THREE.CylinderGeometry(1.6, 1.6, 1.8, 16);
    ledGeom.rotateX(Math.PI / 2);

    const cvLedMat = new THREE.MeshStandardMaterial({
      color: 0x22cc44,
      emissive: 0x22cc44,
      emissiveIntensity: 0.8
    });
    const cvLed = new THREE.Mesh(ledGeom, cvLedMat);
    cvLed.position.set(w / 2 - 24, chassisH - 30, h - 5.2);
    group.add(cvLed);

    const ccLedMat = new THREE.MeshStandardMaterial({
      color: 0x330000,
      emissive: 0x000000,
      emissiveIntensity: 0.0
    });
    const ccLed = new THREE.Mesh(ledGeom, ccLedMat);
    ccLed.position.set(w / 2 - 6, chassisH - 30, h - 5.2);
    group.add(ccLed);

    // Rotary Adjustment Knobs (Voltage & Current)
    const knobGeom = new THREE.CylinderGeometry(5.5, 6.0, 6.0, 20);
    knobGeom.rotateX(Math.PI / 2);

    const vKnob = new THREE.Mesh(knobGeom, M.blackPlastic);
    vKnob.position.set(w / 2 + 16, chassisH - 32, h - 4);
    group.add(vKnob);

    const cKnob = new THREE.Mesh(knobGeom, M.blackPlastic);
    cKnob.position.set(w / 2 + 36, chassisH - 32, h - 4);
    group.add(cKnob);

    // 4mm Banana Binding Posts at bottom (Red +, Black -, Green Earth)
    const postGeom = new THREE.CylinderGeometry(4.2, 4.2, 8.0, 18);
    postGeom.rotateX(Math.PI / 2);

    // Red post (+) at x=40, y=80
    const redPostMat = new THREE.MeshStandardMaterial({ color: 0xd92d20, roughness: 0.4 });
    const redPost = new THREE.Mesh(postGeom, redPostMat);
    redPost.position.set(40, 11, h - 4);
    group.add(redPost);

    // Green post (GND) in center at x=60
    const gndPostMat = new THREE.MeshStandardMaterial({ color: 0x16a34a, roughness: 0.4 });
    const gndPost = new THREE.Mesh(postGeom, gndPostMat);
    gndPost.position.set(60, 11, h - 4);
    group.add(gndPost);

    // Black post (-) at x=80, y=80
    const blackPostMat = new THREE.MeshStandardMaterial({ color: 0x161719, roughness: 0.4 });
    const blackPost = new THREE.Mesh(postGeom, blackPostMat);
    blackPost.position.set(80, 11, h - 4);
    group.add(blackPost);

    // Top Folding Carrying Handle
    const handleGeom = new THREE.BoxGeometry(64, 4.0, 8.0);
    const handle = new THREE.Mesh(handleGeom, M.darkMetal);
    handle.position.set(w / 2, chassisH + 3.0, (h - 8) / 2);
    group.add(handle);

    setupPins(group, P, 11.0);

    // Live update function: updates 7-segment readouts & CC/CV LEDs
    group.update = function (part, arg2, arg3) {
      const v = (part._vs && part._vs[0] != null && part._vs[1] != null) ?
                Math.abs(part._vs[0] - part._vs[1]) : (part.p ? part.p.V : 5.0);
      const i = (part._is && part._is[0] != null) ?
                Math.abs(part._is[0]) : 0;
      const on = part.p ? !!part.p.on : true;
      const cc = on && part.p && Math.abs(i) > (part.p.I || 1.0) * 0.96;

      // Update canvas texture
      dispCtx.fillStyle = '#0a0d10';
      dispCtx.fillRect(0, 0, dispW, dispH);

      // Voltage (Red LED)
      dispCtx.fillStyle = on ? '#ff3030' : '#441010';
      dispCtx.font = 'bold 56px monospace';
      dispCtx.textAlign = 'right';
      dispCtx.fillText((on ? v : 0).toFixed(2).padStart(5, '0'), dispW * 0.44, dispH * 0.65);
      dispCtx.font = 'bold 22px monospace';
      dispCtx.fillText('V', dispW * 0.48, dispH * 0.65);

      // Current (Green LED)
      dispCtx.fillStyle = on ? '#36df58' : '#104018';
      dispCtx.font = 'bold 56px monospace';
      dispCtx.fillText((on ? i : 0).toFixed(3).padStart(5, '0'), dispW * 0.92, dispH * 0.65);
      dispCtx.font = 'bold 22px monospace';
      dispCtx.fillText('A', dispW * 0.96, dispH * 0.65);

      dispCtx.fillStyle = '#8e9aa8';
      dispCtx.font = '16px sans-serif';
      dispCtx.textAlign = 'left';
      dispCtx.fillText('VOLTAGE', 24, 28);
      dispCtx.fillText('CURRENT', dispW * 0.54, 28);

      dispTex.needsUpdate = true;

      // Update CC/CV LED status
      if (on && cc) {
        ccLedMat.emissive.setHex(0xff2222);
        ccLedMat.emissiveIntensity = 0.9;
        cvLedMat.emissive.setHex(0x000000);
        cvLedMat.emissiveIntensity = 0.0;
      } else if (on) {
        ccLedMat.emissive.setHex(0x000000);
        ccLedMat.emissiveIntensity = 0.0;
        cvLedMat.emissive.setHex(0x22cc44);
        cvLedMat.emissiveIntensity = 0.9;
      } else {
        ccLedMat.emissiveIntensity = 0.0;
        cvLedMat.emissiveIntensity = 0.0;
      }
    };
    group.userData.update = group.update;

    return group;
  }

  /**
   * USB-C 5V Breakout Board (`usb-guc`)
   */
  function buildUSBCBreakout(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 70;
    const h = 50;
    const pcbThick = 1.6;

    // Blue FR4 PCB with silkscreen
    const { tex } = makeCanvasTexture(256, 256, (ctx, cw, ch) => {
      ctx.fillStyle = '#114488';
      ctx.fillRect(0, 0, cw, ch);

      // Gold ground plane & traces
      ctx.strokeStyle = '#c49a30';
      ctx.lineWidth = 4;
      ctx.strokeRect(8, 8, cw - 16, ch - 16);

      // Silkscreen
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 24px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('USB-C 5V', cw * 0.45, ch * 0.36);

      ctx.font = 'bold 20px monospace';
      ctx.fillText('VBUS', cw * 0.78, ch * 0.32);
      ctx.fillText('GND', cw * 0.78, ch * 0.72);
      ctx.fillText('CC1/CC2', cw * 0.45, ch * 0.68);
    });

    const pcbGeom = new THREE.BoxGeometry(w - 10, pcbThick, h - 8);
    const pcbMat = new THREE.MeshStandardMaterial({
      map: tex,
      roughness: 0.5,
      metalness: 0.15
    });
    const pcb = new THREE.Mesh(pcbGeom, pcbMat);
    pcb.position.set((w - 10) / 2 + 2, pcbThick / 2, h / 2);
    pcb.castShadow = true;
    pcb.receiveShadow = true;
    pcb.userData = { isPart: true, partId: P.id, part: P };
    group.add(pcb);

    // Stainless Steel USB-C Receptacle on left edge
    const usbcGeom = new THREE.BoxGeometry(10, 3.2, 9.2);
    const usbc = new THREE.Mesh(usbcGeom, M.silver);
    usbc.position.set(0, pcbThick + 1.6, h / 2);
    usbc.castShadow = true;
    group.add(usbc);

    // Port aperture hole
    const holeGeom = new THREE.BoxGeometry(1.2, 1.8, 7.5);
    const hole = new THREE.Mesh(holeGeom, M.blackPlastic);
    hole.position.set(-4.6, pcbThick + 1.6, h / 2);
    group.add(hole);

    // SMD 5.1k CC pull-down resistors
    const smdGeom = new THREE.BoxGeometry(2.0, 0.8, 1.2);
    const r1 = new THREE.Mesh(smdGeom, M.darkMetal);
    r1.position.set(16, pcbThick + 0.4, h / 2 - 5);
    group.add(r1);

    const r2 = new THREE.Mesh(smdGeom, M.darkMetal);
    r2.position.set(16, pcbThick + 0.4, h / 2 + 5);
    group.add(r2);

    // Header Pins at right edge (VBUS & GND)
    setupPins(group, P, 6.0);
    return group;
  }

  /**
   * Wall Mains Outlet Socket (`sebeke`) - Type F Schuko with Inserted Plug & Stripped Mains Cable
   */
  function buildMainsOutlet(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 70;
    const h = 70;
    const plateH = 12;

    // 1. Socket Base & Beveled Wall Faceplate
    const plateGeom = new THREE.BoxGeometry(w - 4, plateH, h - 4);
    const plate = new THREE.Mesh(plateGeom, M.whitePlastic);
    plate.position.set(w / 2, plateH / 2, h / 2);
    plate.castShadow = true;
    plate.receiveShadow = true;
    plate.userData = { isPart: true, partId: P.id, part: P };
    group.add(plate);

    // Recessed Circular Socket Well (~40mm diameter)
    const wellGeom = new THREE.CylinderGeometry(20, 19, 7.5, 32);
    const wellMat = new THREE.MeshStandardMaterial({ color: 0xdee2e6, roughness: 0.6 });
    const well = new THREE.Mesh(wellGeom, wellMat);
    well.position.set(w / 2, plateH - 3.7, h / 2 - 4);
    group.add(well);

    // Brass Earthing Ground Clips (Top & Bottom of well)
    const clipGeom = new THREE.BoxGeometry(2.5, 3.5, 5.0);
    const topClip = new THREE.Mesh(clipGeom, M.brass);
    topClip.position.set(w / 2, plateH - 1.5, h / 2 - 4 - 17.5);
    group.add(topClip);

    const botClip = new THREE.Mesh(clipGeom, M.brass);
    botClip.position.set(w / 2, plateH - 1.5, h / 2 - 4 + 17.5);
    group.add(botClip);

    // 2. Schuko Male Plug (Erkek Fiş) inserted firmly into the socket well
    const plugGroup = new THREE.Group();
    plugGroup.name = 'schuko_plug';

    // Plug Collar seated inside the well
    const plugBaseGeom = new THREE.CylinderGeometry(18.2, 18.0, 11, 32);
    const plugBodyMat = M.blackPlastic;
    const plugBase = new THREE.Mesh(plugBaseGeom, plugBodyMat);
    plugBase.position.set(w / 2, plateH + 2.5, h / 2 - 4);
    plugBase.castShadow = true;
    plugGroup.add(plugBase);

    // Plug Grip Hood with ergonomic contour
    const plugHoodGeom = new THREE.CylinderGeometry(19.2, 18.2, 12, 32);
    const plugHood = new THREE.Mesh(plugHoodGeom, plugBodyMat);
    plugHood.position.set(w / 2, plateH + 13, h / 2 - 4);
    plugHood.castShadow = true;
    plugGroup.add(plugHood);

    // Nickel Grounding side strips
    const sideStripGeom = new THREE.BoxGeometry(2.6, 14, 4.0);
    const strip1 = new THREE.Mesh(sideStripGeom, M.silver);
    strip1.position.set(w / 2, plateH + 6, h / 2 - 4 - 17.8);
    plugGroup.add(strip1);
    const strip2 = new THREE.Mesh(sideStripGeom, M.silver);
    strip2.position.set(w / 2, plateH + 6, h / 2 - 4 + 17.8);
    plugGroup.add(strip2);

    // Angled Neck / Cable exit elbow pointing towards +Z (forward towards table)
    const elbowGeom = new THREE.CylinderGeometry(6.2, 6.5, 12, 20);
    elbowGeom.rotateX(Math.PI / 3);
    const elbow = new THREE.Mesh(elbowGeom, plugBodyMat);
    elbow.position.set(w / 2, plateH + 12, h / 2 + 5);
    elbow.castShadow = true;
    plugGroup.add(elbow);

    // Segmented Rubber Strain Relief (3 ribbed rings tapering down)
    for (let r = 0; r < 3; r++) {
      const ringGeom = new THREE.CylinderGeometry(5.2 - r * 0.4, 5.6 - r * 0.4, 2.5, 16);
      ringGeom.rotateX(Math.PI / 2.8);
      const ring = new THREE.Mesh(ringGeom, plugBodyMat);
      ring.position.set(w / 2, plateH + 8 - r * 2.2, h / 2 + 11 + r * 3.2);
      plugGroup.add(ring);
    }
    group.add(plugGroup);

    // 3. Thick Black Mains Power Cable (H05VV-F 3G1.5, ~7.5mm diameter)
    const cablePoints = [
      new THREE.Vector3(w / 2, plateH + 4, h / 2 + 18),
      new THREE.Vector3(w / 2, 4.5, h / 2 + 23),
      new THREE.Vector3(w / 2, 3.8, 62)
    ];
    const cableCurve = new THREE.CatmullRomCurve3(cablePoints);
    const cableGeom = new THREE.TubeGeometry(cableCurve, 16, 3.6, 14, false);
    const cableMesh = new THREE.Mesh(cableGeom, M.cableJacketBlack || M.blackPlastic);
    cableMesh.castShadow = true;
    group.add(cableMesh);

    // Stripped Jacket Collar / Ring at z = 62
    const jacketCollarGeom = new THREE.CylinderGeometry(4.0, 4.0, 2.2, 16);
    jacketCollarGeom.rotateX(Math.PI / 2);
    const jacketCollar = new THREE.Mesh(jacketCollarGeom, M.cableJacketBlack || M.blackPlastic);
    jacketCollar.position.set(w / 2, 3.8, 62);
    group.add(jacketCollar);

    // 4. Exposed Color-Coded Wires Emerging from the Stripped Jacket ("Uçlarını Açıp Bağladık")
    // Brown Wire (Faz / Live / L) -> curves to (x: 20, y: 3.5, z: 74)
    const brownPoints = [
      new THREE.Vector3(w / 2 - 1.5, 3.8, 62.5),
      new THREE.Vector3(26, 3.6, 68),
      new THREE.Vector3(20, 3.5, 74)
    ];
    const brownCurve = new THREE.CatmullRomCurve3(brownPoints);
    const brownGeom = new THREE.TubeGeometry(brownCurve, 12, 1.4, 12, false);
    const brownMesh = new THREE.Mesh(brownGeom, M.wireBrown);
    brownMesh.castShadow = true;
    group.add(brownMesh);

    // Blue Wire (Nötr / Neutral / N) -> curves to (x: 50, y: 3.5, z: 74)
    const bluePoints = [
      new THREE.Vector3(w / 2 + 1.5, 3.8, 62.5),
      new THREE.Vector3(44, 3.6, 68),
      new THREE.Vector3(50, 3.5, 74)
    ];
    const blueCurve = new THREE.CatmullRomCurve3(bluePoints);
    const blueGeom = new THREE.TubeGeometry(blueCurve, 12, 1.4, 12, false);
    const blueMesh = new THREE.Mesh(blueGeom, M.wireBlue);
    blueMesh.castShadow = true;
    group.add(blueMesh);

    // Green/Yellow Earth Wire curled neatly between them
    const earthPoints = [
      new THREE.Vector3(w / 2, 4.8, 62.5),
      new THREE.Vector3(w / 2 - 2, 5.0, 65.5),
      new THREE.Vector3(w / 2, 4.2, 67.5)
    ];
    const earthCurve = new THREE.CatmullRomCurve3(earthPoints);
    const earthGeom = new THREE.TubeGeometry(earthCurve, 8, 1.3, 10, false);
    const earthMesh = new THREE.Mesh(earthGeom, M.wireEarthGreen);
    group.add(earthMesh);

    // 5. Crimped Metallic Wire End Ferrules (Kablo Yüksüğü) on Faz & Nötr
    // Brown Wire Ferrule
    const ferruleBrownCollar = new THREE.Mesh(new THREE.CylinderGeometry(1.8, 1.8, 3.0, 12), M.wireBrown);
    ferruleBrownCollar.rotation.x = Math.PI / 2;
    ferruleBrownCollar.position.set(20, 3.5, 74.5);
    group.add(ferruleBrownCollar);

    const ferruleBrownPin = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 0.95, 6.5, 12), M.ferruleSilver);
    ferruleBrownPin.rotation.x = Math.PI / 2;
    ferruleBrownPin.position.set(20, 3.5, 78.0);
    ferruleBrownPin.castShadow = true;
    group.add(ferruleBrownPin);

    // Blue Wire Ferrule
    const ferruleBlueCollar = new THREE.Mesh(new THREE.CylinderGeometry(1.8, 1.8, 3.0, 12), M.wireBlue);
    ferruleBlueCollar.rotation.x = Math.PI / 2;
    ferruleBlueCollar.position.set(50, 3.5, 74.5);
    group.add(ferruleBlueCollar);

    const ferruleBluePin = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 0.95, 6.5, 12), M.ferruleSilver);
    ferruleBluePin.rotation.x = Math.PI / 2;
    ferruleBluePin.position.set(50, 3.5, 78.0);
    ferruleBluePin.castShadow = true;
    group.add(ferruleBluePin);

    // Setup interactive pins right at the ferrule tips
    const customPositions = [
      new THREE.Vector3(20, 3.5, 78.0),
      new THREE.Vector3(50, 3.5, 78.0)
    ];
    setupPins(group, P, 3.5, customPositions);

    return group;
  }

  /**
   * AC Wall Adapter / Power Brick (`adaptor-12v` & `adaptor-5v`)
   */
  function buildWallAdapter(P, is12V) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = is12V ? 100 : 90;
    const h = 60;
    const bodyH = 34;

    const bodyGeom = new THREE.BoxGeometry(w - 18, bodyH, h - 8);
    const bodyMat = is12V ? M.blackPlastic : M.whitePlastic;
    const body = new THREE.Mesh(bodyGeom, bodyMat);
    body.position.set(w / 2, bodyH / 2, h / 2);
    body.castShadow = true;
    body.receiveShadow = true;
    body.userData = { isPart: true, partId: P.id, part: P };
    group.add(body);

    // Europlug AC Prongs extending left (AC L and AC N)
    const prongGeom = new THREE.CylinderGeometry(2.0, 2.0, 16, 16);
    prongGeom.rotateZ(Math.PI / 2);

    const p1 = new THREE.Mesh(prongGeom, M.silver);
    p1.position.set(2, bodyH / 2, 15);
    group.add(p1);

    const p2 = new THREE.Mesh(prongGeom, M.silver);
    p2.position.set(2, bodyH / 2, 45);
    group.add(p2);

    // DC Cable & Strain Relief on right (+Vo and -Vo)
    const reliefGeom = new THREE.CylinderGeometry(4.0, 3.0, 8, 12);
    reliefGeom.rotateZ(-Math.PI / 2);
    const relief = new THREE.Mesh(reliefGeom, bodyMat);
    relief.position.set(w - 6, bodyH / 2, h / 2);
    group.add(relief);

    setupPins(group, P, bodyH / 2);
    return group;
  }

  /**
   * Mean Well 24V Enclosed Industrial SMPS (`meanwell-24`)
   */
  function buildMeanWellSMPS(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 120;
    const h = 60;
    const smpsH = 30;

    // Perforated Honeycomb Metal Mesh Texture
    const { tex: meshTex } = makeCanvasTexture(512, 256, (ctx, cw, ch) => {
      ctx.fillStyle = '#b8c0cc';
      ctx.fillRect(0, 0, cw, ch);

      // Honeycomb holes
      ctx.fillStyle = '#22252a';
      const r = 8;
      const dx = r * 2.8;
      const dy = r * 2.4;
      for (let y = 14; y < ch - 14; y += dy) {
        const offset = ((y / dy) % 2 === 0) ? 0 : dx / 2;
        for (let x = 14 + offset; x < cw - 14; x += dx) {
          ctx.beginPath();
          ctx.arc(x, y, r, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // Mean Well Silkscreen label strip
      ctx.fillStyle = '#1c2430';
      ctx.fillRect(cw * 0.15, ch * 0.65, cw * 0.7, 50);
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 28px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('MEAN WELL LRS-50-24', cw / 2, ch * 0.78);
    });

    const meshGeom = new THREE.BoxGeometry(w - 4, smpsH, h - 6);
    const topMat = new THREE.MeshStandardMaterial({
      map: meshTex,
      roughness: 0.42,
      metalness: 0.75
    });
    const sideMat = new THREE.MeshStandardMaterial({
      color: 0xc2c8d2,
      roughness: 0.45,
      metalness: 0.78
    });

    const mats = [sideMat, sideMat, topMat, sideMat, sideMat, sideMat];
    const smpsMesh = new THREE.Mesh(meshGeom, mats);
    smpsMesh.position.set(w / 2, smpsH / 2, h / 2);
    smpsMesh.castShadow = true;
    smpsMesh.receiveShadow = true;
    smpsMesh.userData = { isPart: true, partId: P.id, part: P };
    group.add(smpsMesh);

    // Terminal Barrier Strip with Transparent Hinged Cover
    const termGeom = new THREE.BoxGeometry(w - 10, 10, 8);
    const term = new THREE.Mesh(termGeom, M.blackPlastic);
    term.position.set(w / 2, 6, 6);
    group.add(term);

    const coverGeom = new THREE.BoxGeometry(w - 8, 11, 9);
    const coverMat = new THREE.MeshStandardMaterial({
      color: 0x48a0dc,
      roughness: 0.2,
      metalness: 0.1,
      transparent: true,
      opacity: 0.55
    });
    const cover = new THREE.Mesh(coverGeom, coverMat);
    cover.position.set(w / 2, 7, 6);
    group.add(cover);

    // Green DC OK Indicator LED
    const ledGeom = new THREE.CylinderGeometry(1.4, 1.4, 2, 12);
    const ledMat = new THREE.MeshStandardMaterial({
      color: 0x22c55e,
      emissive: 0x22c55e,
      emissiveIntensity: 0.75
    });
    const led = new THREE.Mesh(ledGeom, ledMat);
    led.position.set(w - 14, smpsH + 0.5, h / 2);
    group.add(led);

    setupPins(group, P, 6.0);
    return group;
  }

  /**
   * Weko 12V 3A Metal Cased Industrial SMPS (`smps-12v-3a`)
   * Photorealistic galvanized perforated cage, 5-pole barrier terminal block,
   * internal components (yellow Mylar transformer, 400V elko, choke, heatsink),
   * blue Bourns trimpot, live DC OK green LED, 4 mounting ears.
   */
  function buildWeko12V3A(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 140;
    const h = 84;
    const smpsH = 32;

    // 1. Galvanized Sheet Metal Base Tray & Flanges with 4 Mounting Holes
    const baseGeom = new THREE.BoxGeometry(w, 1.6, h);
    const baseMat = new THREE.MeshStandardMaterial({
      color: 0xc4cbd4,
      roughness: 0.44,
      metalness: 0.82,
      name: 'galvanizedZincBase'
    });
    const baseMesh = new THREE.Mesh(baseGeom, baseMat);
    baseMesh.position.set(w / 2, 0.8, h / 2);
    baseMesh.receiveShadow = true;
    baseMesh.castShadow = true;
    group.add(baseMesh);

    // 4 Corner Mounting Ear Holes
    const holeGeom = new THREE.CylinderGeometry(2.2, 2.2, 1.8, 14);
    const holeMat = new THREE.MeshStandardMaterial({ color: 0x181a1f, roughness: 0.9, metalness: 0.1 });
    const earPositions = [
      [5, 5],
      [w - 5, 5],
      [5, h - 5],
      [w - 5, h - 5]
    ];
    earPositions.forEach(([ex, ez]) => {
      const hole = new THREE.Mesh(holeGeom, holeMat);
      hole.position.set(ex, 0.9, ez);
      group.add(hole);
      // Silver eyelet ring
      const ringGeom = new THREE.RingGeometry(2.2, 3.8, 14);
      ringGeom.rotateX(-Math.PI / 2);
      const ring = new THREE.Mesh(ringGeom, M.silver);
      ring.position.set(ex, 1.65, ez);
      group.add(ring);
    });

    // 2. Internal FR-4 PCB Substrate
    const pcbGeom = new THREE.BoxGeometry(w - 14, 1.6, 50);
    const pcbMesh = new THREE.Mesh(pcbGeom, M.pcbGreen);
    pcbMesh.position.set(w / 2, 1.8, 29);
    pcbMesh.receiveShadow = true;
    group.add(pcbMesh);

    // 3. Internal Components (visible through perforated holes and front)
    // A) Yellow Nomex/Mylar High-Frequency SMPS Transformer
    const transGroup = new THREE.Group();
    // Yellow coil winding body
    const coilGeom = new THREE.BoxGeometry(26, 21, 24);
    const coilMesh = new THREE.Mesh(coilGeom, M.nomexYellow);
    coilMesh.position.set(0, 10.5, 0);
    coilMesh.castShadow = true;
    transGroup.add(coilMesh);
    // Dark Ferrite Core (EE / EI clamp)
    const ferriteGeom = new THREE.BoxGeometry(27, 22, 10);
    const ferrite = new THREE.Mesh(ferriteGeom, M.darkMetal);
    ferrite.position.set(0, 10.5, 0);
    ferrite.castShadow = true;
    transGroup.add(ferrite);
    // Silver Core Spring Clamp Band
    const bandGeom = new THREE.BoxGeometry(27.4, 2.2, 24.4);
    const band = new THREE.Mesh(bandGeom, M.silver);
    band.position.set(0, 21.5, 0);
    transGroup.add(band);
    transGroup.position.set(65, 2.4, 28);
    group.add(transGroup);

    // B) 400V Primary High-Voltage Electrolytic Filter Capacitor
    const primCap = createElectrolyticCap(7.5, 22, true);
    primCap.position.set(24, 2.4, 25);
    group.add(primCap);

    // C) Secondary Low-ESR Filter Electrolytic Capacitor
    const secCap = createElectrolyticCap(5.5, 16, true);
    secCap.position.set(118, 2.4, 28);
    group.add(secCap);

    // D) Toroidal Output Filter Inductor (Copper Magnet Wire wound on Ferrite Toroid)
    const toroid = createToroidInductor(7.5, 3.2, 16);
    toroid.position.set(100, 2.4, 30);
    group.add(toroid);

    // E) Extruded Aluminum Heatsink Bracket with Clamped TO-220 Power MOSFET
    const hsGeom = new THREE.BoxGeometry(4, 22, 28);
    const heatsink = new THREE.Mesh(hsGeom, M.aluminum);
    heatsink.position.set(44, 13.5, 28);
    heatsink.castShadow = true;
    group.add(heatsink);
    // Heatsink cooling fins
    for (let f = 0; f < 3; f++) {
      const fin = new THREE.Mesh(new THREE.BoxGeometry(1.2, 22, 4), M.aluminum);
      fin.position.set(46.5, 13.5, 18 + f * 9);
      group.add(fin);
    }
    // TO-220 MOSFET package clamped to heatsink
    const to220Mesh = new THREE.Mesh(new THREE.BoxGeometry(2, 13, 8), M.darkEpoxy);
    to220Mesh.position.set(41.5, 12, 28);
    group.add(to220Mesh);
    const to220Screw = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.2, 2, 10), M.silver);
    to220Screw.rotation.z = Math.PI / 2;
    to220Screw.position.set(40.5, 15, 28);
    group.add(to220Screw);

    // F) Yellow Safety X2 Suppression Capacitor & EMI Choke
    const x2Mesh = new THREE.Mesh(new THREE.BoxGeometry(13, 10, 6), new THREE.MeshStandardMaterial({ color: 0xca8a04, roughness: 0.5 }));
    x2Mesh.position.set(24, 7, 43);
    group.add(x2Mesh);

    // 4. Perforated Galvanized Sheet Metal Ventilation Cage (Top and Sides)
    const { tex: meshTex } = makeCanvasTexture(1024, 512, (ctx, cw, ch) => {
      // Galvanized metal background with procedural zinc spangle grain
      ctx.fillStyle = '#bcc4ce';
      ctx.fillRect(0, 0, cw, ch);

      // Subtle metallic noise/crystal patches
      for (let i = 0; i < 400; i++) {
        ctx.fillStyle = i % 2 === 0 ? 'rgba(235, 240, 248, 0.18)' : 'rgba(150, 160, 175, 0.22)';
        const gx = Math.random() * cw, gy = Math.random() * ch;
        ctx.fillRect(gx, gy, 8 + Math.random() * 20, 6 + Math.random() * 14);
      }

      // Perforated circular holes grid (hexagonal/staggered)
      ctx.fillStyle = '#14171c';
      const r = 9;
      const dx = 26;
      const dy = 22;
      const badgeX = cw * 0.18, badgeW = cw * 0.64;
      const badgeY = ch * 0.18, badgeH = ch * 0.64;

      for (let y = 14; y < ch - 14; y += dy) {
        const offset = ((y / dy) % 2 === 0) ? 0 : dx / 2;
        for (let x = 14 + offset; x < cw - 14; x += dx) {
          // Leave room for Weko nameplate label
          if (x >= badgeX - 8 && x <= badgeX + badgeW + 8 && y >= badgeY - 8 && y <= badgeY + badgeH + 8) continue;
          ctx.beginPath();
          ctx.arc(x, y, r, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      // Weko WK-20420 Industrial Silkscreen Nameplate
      ctx.fillStyle = '#0f172a';
      ctx.fillRect(badgeX, badgeY, badgeW, badgeH);
      ctx.strokeStyle = '#475569';
      ctx.lineWidth = 4;
      ctx.strokeRect(badgeX, badgeY, badgeW, badgeH);

      // Top title bar
      ctx.fillStyle = '#1e293b';
      ctx.fillRect(badgeX, badgeY, badgeW, 58);

      // Texts
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 44px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('WEKO', cw / 2, badgeY + 44);

      ctx.fillStyle = '#38bdf8';
      ctx.font = 'bold 24px sans-serif';
      ctx.fillText('SWITCHING POWER SUPPLY · WK-20420', cw / 2, badgeY + 98);

      ctx.fillStyle = '#f1f5f9';
      ctx.font = 'bold 22px sans-serif';
      ctx.fillText('AC INPUT: 100-240V ~ 50/60Hz', cw / 2, badgeY + 138);

      ctx.fillStyle = '#4ade80';
      ctx.font = 'bold 26px sans-serif';
      ctx.fillText('DC OUTPUT: +12V ⎓ 3.0A (36W)', cw / 2, badgeY + 180);

      ctx.fillStyle = '#fbbf24';
      ctx.font = 'bold 18px sans-serif';
      ctx.fillText('V ADJ: 10.8V – 13.2V · OCP / SHORT PROTECTED', cw / 2, badgeY + 218);

      ctx.fillStyle = '#94a3b8';
      ctx.font = '16px sans-serif';
      ctx.fillText('⚡ CAUTION: HIGH VOLTAGE · CE RoHS · MADE IN PRC', cw / 2, badgeY + 254);
    });

    const cageW = w - 4;
    const cageD = 52;
    const cageGeom = new THREE.BoxGeometry(cageW, smpsH - 1.5, cageD);

    const topMat = new THREE.MeshStandardMaterial({
      map: meshTex,
      roughness: 0.42,
      metalness: 0.78
    });
    const sideMat = new THREE.MeshStandardMaterial({
      color: 0xc4cbd4,
      roughness: 0.45,
      metalness: 0.78
    });
    // Materials: +X, -X, +Y (top), -Y (bottom), +Z (front), -Z (back)
    const cageMats = [sideMat, sideMat, topMat, sideMat, sideMat, sideMat];
    const cageMesh = new THREE.Mesh(cageGeom, cageMats);
    cageMesh.position.set(w / 2, (smpsH + 1.5) / 2, 4 + cageD / 2);
    cageMesh.castShadow = true;
    cageMesh.receiveShadow = true;
    cageMesh.userData = { isPart: true, partId: P.id, part: P };
    group.add(cageMesh);

    // 5. Front 5-Pole Black Barrier Terminal Block
    const termBaseW = 100;
    const termBaseGeom = new THREE.BoxGeometry(termBaseW, 11, 20);
    const termBase = new THREE.Mesh(termBaseGeom, M.blackPlastic);
    termBase.position.set(58, 6.5, 70);
    termBase.castShadow = true;
    termBase.receiveShadow = true;
    group.add(termBase);

    // 4 Vertical Barrier Divider Walls (separating 5 poles)
    const wallGeom = new THREE.BoxGeometry(2.0, 14, 21);
    [28, 48, 68, 88].forEach(wx => {
      const wall = new THREE.Mesh(wallGeom, M.blackPlastic);
      wall.position.set(wx, 8.5, 70);
      wall.castShadow = true;
      group.add(wall);
    });

    // 5 Terminal M3 Screws & Square Clamping Washers
    const screwPositions = [
      { x: 18, y: 13.9, z: 70 },
      { x: 38, y: 13.9, z: 70 },
      { x: 58, y: 13.9, z: 70 },
      { x: 78, y: 13.9, z: 70 },
      { x: 98, y: 13.9, z: 70 }
    ];

    const washGeom = new THREE.BoxGeometry(9.5, 1.2, 9.5);
    const screwHeadGeom = new THREE.CylinderGeometry(3.3, 3.3, 2.0, 16);
    const slot1Geom = new THREE.BoxGeometry(4.4, 0.4, 0.8);
    const slot2Geom = new THREE.BoxGeometry(0.8, 0.4, 4.4);

    screwPositions.forEach(sp => {
      // Square Steel Washer Plate
      const washer = new THREE.Mesh(washGeom, M.silver);
      washer.position.set(sp.x, 11.8, sp.z);
      washer.castShadow = true;
      group.add(washer);

      // Pan-Head M3 Screw
      const screwHead = new THREE.Mesh(screwHeadGeom, M.silver);
      screwHead.position.set(sp.x, 12.9, sp.z);
      screwHead.castShadow = true;
      group.add(screwHead);

      // Phillips Cross Slot
      const s1 = new THREE.Mesh(slot1Geom, M.darkMetal);
      s1.position.set(sp.x, 13.95, sp.z);
      group.add(s1);
      const s2 = new THREE.Mesh(slot2Geom, M.darkMetal);
      s2.position.set(sp.x, 13.95, sp.z);
      group.add(s2);
    });

    // Terminal Silk Label Strip on Front Face
    const { tex: labelTex } = makeCanvasTexture(512, 64, (ctx, cw, ch) => {
      ctx.fillStyle = '#181a1e';
      ctx.fillRect(0, 0, cw, ch);
      ctx.font = 'bold 32px sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';

      const labels = [
        { text: 'L', col: '#f87171' },
        { text: 'N', col: '#60a5fa' },
        { text: '⏚', col: '#4ade80' },
        { text: '-V', col: '#cbd5e1' },
        { text: '+V', col: '#fb923c' }
      ];

      const step = cw / 5;
      labels.forEach((lbl, i) => {
        ctx.fillStyle = lbl.col;
        ctx.fillText(lbl.text, step * (i + 0.5), ch / 2);
      });
    });

    const labelPlateGeom = new THREE.PlaneGeometry(termBaseW, 6);
    const labelPlateMat = new THREE.MeshStandardMaterial({
      map: labelTex,
      roughness: 0.5,
      metalness: 0.1
    });
    const labelPlate = new THREE.Mesh(labelPlateGeom, labelPlateMat);
    labelPlate.position.set(58, 6.0, 80.1);
    group.add(labelPlate);

    // Transparent Blue Polycarbonate Hinged Protective Cover
    const coverGeom = new THREE.BoxGeometry(termBaseW + 2, 12, 22);
    const coverMat = new THREE.MeshStandardMaterial({
      color: 0x38bdf8,
      roughness: 0.18,
      metalness: 0.1,
      transparent: true,
      opacity: 0.42
    });
    const cover = new THREE.Mesh(coverGeom, coverMat);
    cover.position.set(58, 8.5, 70);
    group.add(cover);

    // 6. Right Controls: Blue Bourns Multiturn Trimmer (V ADJ) & Green DC OK LED
    // Trimpot (Bourns 3296W)
    const trimpot = createTrimmerPot(10, 11, 6);
    trimpot.position.set(126, 6, 70);
    group.add(trimpot);

    // Green DC OK Indicator LED
    const ledDomeGeom = new THREE.SphereGeometry(1.6, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2);
    const ledBodyGeom = new THREE.CylinderGeometry(1.6, 1.6, 3.2, 16);
    const ledMat = new THREE.MeshStandardMaterial({
      color: 0x22c55e,
      emissive: 0x22c55e,
      emissiveIntensity: 0.95,
      roughness: 0.25
    });
    const ledMesh = new THREE.Mesh(ledBodyGeom, ledMat);
    ledMesh.position.set(114, 8, 70);
    const ledDome = new THREE.Mesh(ledDomeGeom, ledMat);
    ledDome.position.set(0, 1.6, 0);
    ledMesh.add(ledDome);
    group.add(ledMesh);

    // 7. Interactive Pins with 0mm Error Directly on Screws
    setupPins(group, P, 13.9, screwPositions);

    group.getPinLocalPos = function (i) {
      if (group.pins && group.pins[i]) return group.pins[i].position.clone();
      const sp = screwPositions[i] || { x: 18 + i * 20, y: 13.9, z: 70 };
      return new THREE.Vector3(sp.x, sp.y, sp.z);
    };

    group.getPinWorldPos = function (i) {
      const target = (this && typeof this.localToWorld === 'function') ? this : group;
      return target.localToWorld(group.getPinLocalPos(i).clone());
    };

    group.userData.getPinLocalPos = group.getPinLocalPos;
    group.userData.getPinWorldPos = group.getPinWorldPos;

    // 8. Live Update Method for Dynamic Simulation
    function update(part) {
      const isOk = part.st && part.st.on && !part.st.ocp;
      if (ledMat) {
        if (part.st && part.st.ocp) {
          ledMat.color.setHex(0xef4444);
          ledMat.emissive.setHex(0xef4444);
          ledMat.emissiveIntensity = 0.9;
        } else if (isOk) {
          ledMat.color.setHex(0x22c55e);
          ledMat.emissive.setHex(0x22c55e);
          ledMat.emissiveIntensity = 0.95;
        } else {
          ledMat.color.setHex(0x14532d);
          ledMat.emissive.setHex(0x000000);
          ledMat.emissiveIntensity = 0.0;
        }
      }
    }

    return { group, update, getPinLocalPos: i => group.getPinLocalPos(i), getPinWorldPos: i => group.getPinWorldPos(i) };
  }

  /**
   * Desktop Function / Signal Generator (`sinyal`)
   */
  function buildSignalGenerator(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 110;
    const h = 70;
    const chassisH = 46;

    // Enclosure Box
    const bodyGeom = new THREE.BoxGeometry(w, chassisH, h - 8);
    const bodyMat = new THREE.MeshStandardMaterial({
      color: 0x282c34,
      roughness: 0.7,
      metalness: 0.3
    });
    const body = new THREE.Mesh(bodyGeom, bodyMat);
    body.position.set(w / 2, chassisH / 2, (h - 8) / 2);
    body.castShadow = true;
    body.receiveShadow = true;
    body.userData = { isPart: true, partId: P.id, part: P };
    group.add(body);

    // Graphical LCD Screen with Waveform Grid
    const screenW = 256;
    const screenH = 128;
    const { tex: scrTex, canvas: scrCanvas, ctx: scrCtx } = makeCanvasTexture(screenW, screenH, (ctx, cw, ch) => {
      ctx.fillStyle = '#0a1622';
      ctx.fillRect(0, 0, cw, ch);

      // Oscilloscope grid lines
      ctx.strokeStyle = '#1a3348';
      ctx.lineWidth = 1;
      for (let x = 0; x < cw; x += 32) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, ch);
        ctx.stroke();
      }
      for (let y = 0; y < ch; y += 24) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(cw, y);
        ctx.stroke();
      }

      // Default Sine Waveform
      ctx.strokeStyle = '#4ec9ff';
      ctx.lineWidth = 3;
      ctx.beginPath();
      for (let x = 0; x < cw; x++) {
        const y = ch / 2 + Math.sin((x / cw) * Math.PI * 4) * 35;
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();

      // Readouts
      ctx.fillStyle = '#f0f6fc';
      ctx.font = 'bold 20px monospace';
      ctx.fillText('1.00 kHz', 12, 22);
      ctx.fillText('5.00 Vpp', cw - 100, 22);
    });

    const scrMat = new THREE.MeshStandardMaterial({ map: scrTex, roughness: 0.2, metalness: 0.1 });
    const screenMesh = new THREE.Mesh(new THREE.BoxGeometry(w - 24, 20, 1), scrMat);
    screenMesh.position.set(w / 2, chassisH - 14, h - 5.5);
    group.add(screenMesh);

    // Rotary Adjustment Knobs
    const knobGeom = new THREE.CylinderGeometry(5.0, 5.5, 5.0, 20);
    knobGeom.rotateX(Math.PI / 2);
    const k1 = new THREE.Mesh(knobGeom, M.blackPlastic);
    k1.position.set(22, 14, h - 5);
    group.add(k1);

    // BNC Output Jacks at bottom edge
    const bncGeom = new THREE.CylinderGeometry(4.8, 5.2, 8.0, 20);
    bncGeom.rotateX(Math.PI / 2);

    const bnc1 = new THREE.Mesh(bncGeom, M.silver);
    bnc1.position.set(40, 14, h - 4);
    group.add(bnc1);

    const bnc2 = new THREE.Mesh(bncGeom, M.silver);
    bnc2.position.set(80, 14, h - 4);
    group.add(bnc2);

    setupPins(group, P, 14.0);

    // Live update function: redraws waveform on the LCD
    group.update = function (part, arg2, arg3) {
      const p = part.p || {};
      const wave = p.w || 'sin';
      const freq = p.f || 1000;
      const amp = (p.A != null) ? p.A * 2 : 5.0;

      scrCtx.fillStyle = '#0a1622';
      scrCtx.fillRect(0, 0, screenW, screenH);

      // Grid
      scrCtx.strokeStyle = '#18344c';
      scrCtx.lineWidth = 1;
      for (let x = 0; x < screenW; x += 32) {
        scrCtx.beginPath();
        scrCtx.moveTo(x, 0);
        scrCtx.lineTo(x, screenH);
        scrCtx.stroke();
      }
      for (let y = 0; y < screenH; y += 24) {
        scrCtx.beginPath();
        scrCtx.moveTo(0, y);
        scrCtx.lineTo(screenW, y);
        scrCtx.stroke();
      }

      // Draw Selected Waveform
      scrCtx.strokeStyle = '#4ec9ff';
      scrCtx.lineWidth = 3;
      scrCtx.beginPath();
      const periods = 3;
      for (let x = 0; x < screenW; x++) {
        const ph = (x / screenW) * periods;
        let normY = 0;
        if (wave === 'sin') {
          normY = Math.sin(ph * Math.PI * 2);
        } else if (wave === 'kare') {
          normY = (ph % 1.0 < 0.5) ? 1 : -1;
        } else if (wave === 'ucgen') {
          const mod = ph % 1.0;
          normY = mod < 0.5 ? 4 * mod - 1 : 3 - 4 * mod;
        } else {
          normY = 0;
        }
        const y = screenH / 2 - normY * 36;
        if (x === 0) scrCtx.moveTo(x, y);
        else scrCtx.lineTo(x, y);
      }
      scrCtx.stroke();

      // Readout Text
      scrCtx.fillStyle = '#f0f6fc';
      scrCtx.font = 'bold 18px monospace';
      scrCtx.textAlign = 'left';
      const fStr = freq >= 1000 ? (freq / 1000).toFixed(2) + ' kHz' : freq.toFixed(1) + ' Hz';
      scrCtx.fillText(fStr, 10, 20);
      scrCtx.textAlign = 'right';
      scrCtx.fillText(amp.toFixed(1) + ' Vpp', screenW - 10, 20);

      scrTex.needsUpdate = true;
    };
    group.userData.update = group.update;

    return group;
  }

  /**
   * Monocrystalline Solar Panel (`gunes`)
   */
  function buildSolarPanel(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 90;
    const h = 70;
    const frameH = 5.0;

    // Solar wafer grid texture
    const { tex } = makeCanvasTexture(512, 384, (ctx, cw, ch) => {
      // Midnight blue wafer background
      ctx.fillStyle = '#0f1c32';
      ctx.fillRect(0, 0, cw, ch);

      const cols = 4;
      const rows = 3;
      const cellW = (cw - 24) / cols;
      const cellH = (ch - 24) / rows;

      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const x = 12 + c * cellW;
          const y = 12 + r * cellH;

          // Solar cell wafer (cut pseudo-square corners)
          ctx.fillStyle = '#1b2c4e';
          ctx.beginPath();
          const corner = 12;
          ctx.moveTo(x + corner, y);
          ctx.lineTo(x + cellW - corner - 4, y);
          ctx.lineTo(x + cellW - 4, y + corner);
          ctx.lineTo(x + cellW - 4, y + cellH - corner - 4);
          ctx.lineTo(x + cellW - corner - 4, y + cellH - 4);
          ctx.lineTo(x + corner, y + cellH - 4);
          ctx.lineTo(x, y + cellH - corner - 4);
          ctx.lineTo(x, y + corner);
          ctx.closePath();
          ctx.fill();

          // Silver busbar collector wires
          ctx.strokeStyle = '#c0d4ec';
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.moveTo(x + cellW * 0.33, y);
          ctx.lineTo(x + cellW * 0.33, y + cellH - 4);
          ctx.moveTo(x + cellW * 0.66, y);
          ctx.lineTo(x + cellW * 0.66, y + cellH - 4);
          ctx.stroke();

          // Fine grid fingers
          ctx.strokeStyle = 'rgba(192, 212, 236, 0.25)';
          ctx.lineWidth = 0.8;
          ctx.beginPath();
          for (let gy = y + 8; gy < y + cellH - 8; gy += 10) {
            ctx.moveTo(x + 2, gy);
            ctx.lineTo(x + cellW - 6, gy);
          }
          ctx.stroke();
        }
      }
    });

    // Glass & Cell Plate
    const cellGeom = new THREE.BoxGeometry(w - 4, 1.5, h - 4);
    const cellMat = new THREE.MeshStandardMaterial({
      map: tex,
      roughness: 0.15,
      metalness: 0.6
    });
    const cellMesh = new THREE.Mesh(cellGeom, cellMat);
    cellMesh.position.set(w / 2, frameH / 2 + 1.2, h / 2);
    cellMesh.castShadow = true;
    cellMesh.userData = { isPart: true, partId: P.id, part: P };
    group.add(cellMesh);

    // Anodized Aluminum Perimeter Frame
    const frameGeom = new THREE.BoxGeometry(w, frameH, h);
    const frame = new THREE.Mesh(frameGeom, M.aluminum);
    frame.position.set(w / 2, frameH / 2, h / 2);
    frame.castShadow = true;
    frame.receiveShadow = true;
    group.add(frame);

    setupPins(group, P, 3.5);
    return group;
  }

  /**
   * EI Laminated Steel Core Transformer (`trafo-12`, `trafo-9`, `trafo-24`, `trafo-6`)
   */
  function buildTransformer(P, vs, va) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 100;
    const h = 80;
    const coreH = 45;

    // Laminated EI Silicon Steel Core
    const coreGeom = new THREE.BoxGeometry(w - 20, coreH, h - 16);
    const core = new THREE.Mesh(coreGeom, M.darkMetal);
    core.position.set(w / 2, coreH / 2, h / 2);
    core.castShadow = true;
    core.receiveShadow = true;
    core.userData = { isPart: true, partId: P.id, part: P };
    group.add(core);

    // Copper Windings Wrapped in Yellow Nomex Tape
    const bobbinGeom = new THREE.BoxGeometry(w - 38, coreH - 6, h - 6);
    const bobbin = new THREE.Mesh(bobbinGeom, M.nomexYellow);
    bobbin.position.set(w / 2, coreH / 2, h / 2);
    bobbin.castShadow = true;
    group.add(bobbin);

    // Stamped Steel Mounting Bracket with Screw Flanges
    const bracketGeom = new THREE.BoxGeometry(w - 12, 3.0, h - 8);
    const bracket = new THREE.Mesh(bracketGeom, M.silver);
    bracket.position.set(w / 2, 1.5, h / 2);
    group.add(bracket);

    // Solder Terminal Lug Blocks (Primary & Secondary)
    setupPins(group, P, 8.0);
    return group;
  }

  /**
   * Compact Black Potted AC-DC Power Module (`hlk-pm01`, `hlk-pm03`, `hlk-pm12`, `hlk-5m05`)
   */
  function buildHiLinkModule(P, code, vo, io) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 90;
    const h = 60;
    const moduleH = 22;

    // Laser Etched Markings Texture
    const { tex } = makeCanvasTexture(256, 256, (ctx, cw, ch) => {
      ctx.fillStyle = '#1c1e22';
      ctx.fillRect(0, 0, cw, ch);

      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 28px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('Hi-Link', cw / 2, ch * 0.28);

      ctx.font = 'bold 32px monospace';
      ctx.fillText(code, cw / 2, ch * 0.46);

      ctx.font = '20px sans-serif';
      ctx.fillStyle = '#c5ccd6';
      ctx.fillText(`Output: ${vo}V ${io}A`, cw / 2, ch * 0.64);
      ctx.fillText('Input: 100-240V~', cw / 2, ch * 0.78);
    });

    const bodyGeom = new THREE.BoxGeometry(w - 12, moduleH, h - 8);
    const bodyMat = new THREE.MeshStandardMaterial({
      map: tex,
      roughness: 0.65,
      metalness: 0.15
    });
    const body = new THREE.Mesh(bodyGeom, bodyMat);
    body.position.set(w / 2, moduleH / 2, h / 2);
    body.castShadow = true;
    body.receiveShadow = true;
    body.userData = { isPart: true, partId: P.id, part: P };
    group.add(body);

    setupPins(group, P, 5.0);
    return group;
  }

  /**
   * Brass Earth Grounding Lug (`toprak`)
   */
  function buildGroundTerminal(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 30;
    const h = 30;

    // Brass Grounding Lug Stud
    const studGeom = new THREE.CylinderGeometry(3.5, 3.5, 12, 16);
    const stud = new THREE.Mesh(studGeom, M.brass);
    stud.position.set(w / 2, 6, h / 2);
    stud.castShadow = true;
    stud.userData = { isPart: true, partId: P.id, part: P };
    group.add(stud);

    // Knurled Nut / Ground Washer
    const nutGeom = new THREE.CylinderGeometry(6.0, 6.0, 3.5, 6);
    const nut = new THREE.Mesh(nutGeom, M.brass);
    nut.position.set(w / 2, 8, h / 2);
    group.add(nut);

    setupPins(group, P, 10.0);
    return group;
  }

  /* =========================================================================
     3. LINEAR REGULATORS (TO-220, SOT-223, TO-92)
     ========================================================================= */

  /**
   * TO-220 Package (L7805, L7809, L7812, L7905, LM317, LM2940)
   * Ultra-realistic model featuring:
   * - Chamfered metal mounting tab with 3.6mm through-hole & brushed finish
   * - Molded epoxy body with stepped upper shoulder & pin 1 indicator
   * - ST / TI laser-etched part markings & datecode
   * - Bright tinned solder pins with realistic stepped lead shoulders
   */
  function buildTO220(P, code) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 60;
    const h = 60;
    const bodyW = 28;
    const bodyH = 25;
    const bodyD = 8.8;

    // Laser etched markings texture on epoxy front face
    const { tex } = makeCanvasTexture(512, 256, (ctx, cw, ch) => {
      ctx.fillStyle = '#181a1d'; // Molded black epoxy
      ctx.fillRect(0, 0, cw, ch);

      // Pin 1 dot indentation
      ctx.fillStyle = '#101214';
      ctx.beginPath();
      ctx.arc(36, 42, 14, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = '#2d3238';
      ctx.lineWidth = 3;
      ctx.stroke();

      // Brand Logo (STMicroelectronics or Texas Instruments)
      const isTI = code.startsWith('LM') || code.startsWith('uA');
      ctx.fillStyle = '#cfd6e0';
      ctx.textAlign = 'left';
      if (isTI) {
        ctx.font = 'bold 36px sans-serif';
        ctx.fillText('Ti', cw * 0.22, 58);
        ctx.font = '22px sans-serif';
        ctx.fillStyle = '#8f98a6';
        ctx.fillText('TEXAS INSTRUMENTS', cw * 0.35, 54);
      } else {
        ctx.font = 'bold 38px sans-serif';
        ctx.fillText('ST', cw * 0.22, 58);
        ctx.font = '22px sans-serif';
        ctx.fillStyle = '#8f98a6';
        ctx.fillText('STMicroelectronics', cw * 0.35, 54);
      }

      // Exact Part Code
      ctx.fillStyle = '#f0f4fa';
      ctx.font = 'bold 54px monospace';
      ctx.textAlign = 'center';
      ctx.fillText(code, cw / 2, ch * 0.58);

      // Lot / Date Code & RoHS Stamp
      ctx.font = '24px monospace';
      ctx.fillStyle = '#9aa4b2';
      ctx.fillText('GK24B V6 · CHN · e3', cw / 2, ch * 0.82);
    });

    const frontMat = new THREE.MeshStandardMaterial({
      map: tex,
      roughness: 0.62,
      metalness: 0.12
    });

    // Molded Black Epoxy Body (stepped TO-220 profile)
    const bodyGeom = new THREE.BoxGeometry(bodyW, bodyH, bodyD);
    const bodyMats = [M.darkEpoxy, M.darkEpoxy, M.darkEpoxy, M.darkEpoxy, frontMat, M.darkEpoxy];
    const body = new THREE.Mesh(bodyGeom, bodyMats);
    body.position.set(w / 2, bodyH / 2 + 10, h / 2);
    body.castShadow = true;
    body.receiveShadow = true;
    body.userData = { isPart: true, partId: P.id, part: P };
    group.add(body);

    // Molded Stepped Upper Header (Characteristic JEDEC TO-220 step)
    const stepGeom = new THREE.BoxGeometry(bodyW - 0.2, 3.8, bodyD - 1.6);
    const stepMesh = new THREE.Mesh(stepGeom, M.darkEpoxy);
    stepMesh.position.set(w / 2, bodyH + 10 - 1.2, h / 2 - 0.8);
    group.add(stepMesh);

    // Full Copper / Nickel Metal Backing Contact Plate
    const backPlateGeom = new THREE.BoxGeometry(bodyW - 0.4, bodyH - 0.4, 0.9);
    const backPlate = new THREE.Mesh(backPlateGeom, M.heatsinkTab || M.silver);
    backPlate.position.set(w / 2, bodyH / 2 + 10, h / 2 - bodyD / 2 - 0.35);
    group.add(backPlate);

    // Chamfered Metal Heat Tab with 3.6mm Mounting Hole (Pahlı ve Delikli Soğutucu Kulağı)
    let tabMesh;
    const tabW = bodyW;
    const tabH = 16.5;
    const tabThick = 1.4;
    const chamfer = 3.6;

    if (THREE.Shape && THREE.ExtrudeGeometry) {
      const tabShape = new THREE.Shape();
      tabShape.moveTo(-tabW / 2, 0);
      tabShape.lineTo(-tabW / 2, tabH - chamfer);
      tabShape.lineTo(-tabW / 2 + chamfer, tabH);
      tabShape.lineTo(tabW / 2 - chamfer, tabH);
      tabShape.lineTo(tabW / 2, tabH - chamfer);
      tabShape.lineTo(tabW / 2, 0);
      tabShape.closePath();

      // Centered 3.6mm mounting hole
      const holePath = new THREE.Path();
      holePath.absarc(0, tabH * 0.58, 3.6 / 2, 0, Math.PI * 2, true);
      tabShape.holes.push(holePath);

      const tabExtrudeGeo = new THREE.ExtrudeGeometry(tabShape, {
        depth: tabThick,
        bevelEnabled: true,
        bevelSegments: 2,
        steps: 1,
        bevelSize: 0.25,
        bevelThickness: 0.25
      });
      tabExtrudeGeo.center();
      tabMesh = new THREE.Mesh(tabExtrudeGeo, M.heatsinkTab || M.silver);
    } else {
      const tabBoxGeo = new THREE.BoxGeometry(tabW, tabH, tabThick);
      tabMesh = new THREE.Mesh(tabBoxGeo, M.heatsinkTab || M.silver);
    }

    tabMesh.position.set(w / 2, bodyH + 10 + tabH / 2 - 1.2, h / 2 - bodyD / 2 + tabThick / 2);
    tabMesh.castShadow = true;
    group.add(tabMesh);

    // 3 Stepped Bright Solder Leads (Parlak Lehim Bacakları)
    const pinMat = M.solderPin || M.silver;
    const d = (window.Devre && window.Devre.LIB && window.Devre.LIB[P.type]) || {};
    const pins = d.pins || [{ x: 15, y: 60 }, { x: 30, y: 60 }, { x: 45, y: 60 }];

    pins.forEach((p, idx) => {
      // Upper wide lead shoulder (emerging from package base)
      const shoulderGeom = new THREE.BoxGeometry(1.5, 4.5, 0.65);
      const shoulder = new THREE.Mesh(shoulderGeom, pinMat);
      shoulder.position.set(p.x, 8.0, h / 2);
      shoulder.castShadow = true;
      group.add(shoulder);

      // Lower lead wire entering PCB
      const lowerPinGeom = new THREE.BoxGeometry(0.8, 8.5, 0.55);
      const lowerPin = new THREE.Mesh(lowerPinGeom, pinMat);
      lowerPin.position.set(p.x, 3.5, h / 2);
      lowerPin.castShadow = true;
      group.add(lowerPin);
    });

    setupPins(group, P, 4.0);
    return group;
  }

  /**
   * SOT-223 SMD Package on Carrier Module (`ams1117-33` & `ams1117-5`)
   * Features:
   * - Breakout carrier PCB with pin headers, power LED & filter caps
   * - SOT-223 package with laser etched part markings
   * - Large thermal copper heatsink tab soldered to thermal plane
   * - 3 gull-wing leads soldered to PCB pads
   */
  function buildSOT223(P, code) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 60;
    const h = 60;
    const pcbThick = 1.6;

    // Breakout PCB Carrier with Silkscreen
    const { tex: pcbTex } = makeCanvasTexture(256, 256, (ctx, cw, ch) => {
      ctx.fillStyle = '#10386b'; // Deep solder mask blue
      ctx.fillRect(0, 0, cw, ch);

      // Silkscreen
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 24px monospace';
      ctx.textAlign = 'center';
      ctx.fillText(code, cw / 2, ch * 0.28);

      ctx.font = 'bold 18px monospace';
      ctx.fillText('VIN', cw * 0.25, ch * 0.88);
      ctx.fillText('GND', cw * 0.50, ch * 0.88);
      ctx.fillText('OUT', cw * 0.75, ch * 0.88);

      // Thermal Copper Pour Outline with Thermal Vias
      ctx.strokeStyle = '#cda235';
      ctx.lineWidth = 2;
      ctx.strokeRect(cw * 0.3, ch * 0.38, cw * 0.4, ch * 0.3);
    });

    const pcbGeom = new THREE.BoxGeometry(w - 10, pcbThick, h - 14);
    const pcbMat = new THREE.MeshStandardMaterial({
      map: pcbTex,
      roughness: 0.48,
      metalness: 0.15
    });
    const pcb = new THREE.Mesh(pcbGeom, pcbMat);
    pcb.position.set(w / 2, pcbThick / 2, h / 2 - 4);
    pcb.castShadow = true;
    pcb.receiveShadow = true;
    pcb.userData = { isPart: true, partId: P.id, part: P };
    group.add(pcb);

    // Large Thermal Copper Pour with Thermal Vias (under SOT-223 tab)
    const thermalPlaneGeom = new THREE.BoxGeometry(16, 0.1, 10);
    const thermalPlane = new THREE.Mesh(thermalPlaneGeom, M.pcbGoldPad || M.gold);
    thermalPlane.position.set(w / 2, pcbThick + 0.05, h / 2 - 9);
    group.add(thermalPlane);

    // Thermal Vias (tiny plated through holes)
    for (let vx = -5; vx <= 5; vx += 5) {
      const viaGeom = new THREE.CylinderGeometry(0.5, 0.5, 0.15, 8);
      const via = new THREE.Mesh(viaGeom, M.darkMetal);
      via.position.set(w / 2 + vx, pcbThick + 0.08, h / 2 - 9);
      group.add(via);
    }

    // SOT-223 Laser-Etched Body
    const { tex: sotTex } = makeCanvasTexture(256, 128, (ctx, cw, ch) => {
      ctx.fillStyle = '#1c1e22';
      ctx.fillRect(0, 0, cw, ch);

      // Pin 1 dot
      ctx.fillStyle = '#0a0a0a';
      ctx.beginPath();
      ctx.arc(22, 22, 8, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = '#d5dbe4';
      ctx.font = 'bold 32px monospace';
      ctx.textAlign = 'center';
      ctx.fillText(code, cw / 2, ch * 0.52);

      ctx.font = '18px monospace';
      ctx.fillStyle = '#8e96a2';
      ctx.fillText('AMS · 2140', cw / 2, ch * 0.82);
    });

    const sotMat = new THREE.MeshStandardMaterial({
      map: sotTex,
      roughness: 0.55,
      metalness: 0.14
    });
    const sotGeom = new THREE.BoxGeometry(18, 3.4, 11);
    const sot = new THREE.Mesh(sotGeom, sotMat);
    sot.position.set(w / 2, pcbThick + 1.7, h / 2 - 4);
    sot.castShadow = true;
    group.add(sot);

    // Wide Thermal Copper / Nickel Tab Fin Soldered to PCB Thermal Plane
    const tabGeom = new THREE.BoxGeometry(13, 0.8, 5.5);
    const tab = new THREE.Mesh(tabGeom, M.solderPin || M.silver);
    tab.position.set(w / 2, pcbThick + 1.2, h / 2 - 10.5);
    tab.castShadow = true;
    group.add(tab);

    // 3 Gull-Wing Solder Leads on Front Edge
    [-5, 0, 5].forEach(px => {
      const leadGeom = new THREE.BoxGeometry(1.4, 0.7, 3.5);
      const lead = new THREE.Mesh(leadGeom, M.solderPin || M.silver);
      lead.position.set(w / 2 + px, pcbThick + 0.6, h / 2 + 2.5);
      lead.castShadow = true;
      group.add(lead);
    });

    // On-board Power Indicator SMD LED (Red 0805)
    const ledGeom = new THREE.BoxGeometry(2.0, 1.0, 1.25);
    const ledMat = new THREE.MeshStandardMaterial({
      color: 0xff1744,
      emissive: 0xff1744,
      emissiveIntensity: 0.85
    });
    const led = new THREE.Mesh(ledGeom, ledMat);
    led.position.set(w / 2 - 16, pcbThick + 0.5, h / 2 - 12);
    group.add(led);

    // Current limiting SMD resistor (0805 "102" = 1k)
    const resGeom = new THREE.BoxGeometry(2.0, 0.8, 1.25);
    const res = new THREE.Mesh(resGeom, M.blackPlastic);
    res.position.set(w / 2 - 16, pcbThick + 0.4, h / 2 - 7);
    group.add(res);

    // Input & Output 10µF SMD 1206 Ceramic Capacitors
    [-15, 15].forEach(cx => {
      const capGeom = new THREE.BoxGeometry(3.2, 1.4, 1.6);
      const capMat = new THREE.MeshStandardMaterial({ color: 0x9e825a, roughness: 0.4 }); // Ceramic brown
      const cap = new THREE.Mesh(capGeom, capMat);
      cap.position.set(w / 2 + cx, pcbThick + 0.7, h / 2 - 1);
      group.add(cap);
    });

    // 3-Pin Male Header Strip at Bottom
    const headerBaseGeom = new THREE.BoxGeometry(22, 2.5, 2.5);
    const headerBase = new THREE.Mesh(headerBaseGeom, M.blackPlastic);
    headerBase.position.set(w / 2, pcbThick + 1.25, h / 2 + 15);
    group.add(headerBase);

    [-7.5, 0, 7.5].forEach(px => {
      const pinGeom = new THREE.BoxGeometry(0.64, 7.0, 0.64);
      const pin = new THREE.Mesh(pinGeom, M.gold || M.silver);
      pin.position.set(w / 2 + px, pcbThick + 3.5, h / 2 + 15);
      group.add(pin);
    });

    setupPins(group, P, 5.0);
    return group;
  }

  /**
   * TO-92 Half-Cylinder Package (`l78l05`, `ht7333`, `mcp1700`)
   */
  function buildTO92(P, code) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 40;
    const h = 40;
    const bodyH = 14;
    const bodyR = 7;

    // Half-cylinder geometry
    const to92Geom = new THREE.CylinderGeometry(bodyR, bodyR, bodyH, 16, 1, false, 0, Math.PI);
    to92Geom.rotateY(-Math.PI / 2);

    const to92Mesh = new THREE.Mesh(to92Geom, M.darkEpoxy);
    to92Mesh.position.set(w / 2, bodyH / 2 + 8, h / 2);
    to92Mesh.castShadow = true;
    to92Mesh.userData = { isPart: true, partId: P.id, part: P };
    group.add(to92Mesh);

    // Flat face cover
    const faceGeom = new THREE.BoxGeometry(bodyR * 2, bodyH, 1.2);
    const face = new THREE.Mesh(faceGeom, M.darkEpoxy);
    face.position.set(w / 2, bodyH / 2 + 8, h / 2);
    group.add(face);

    // 3 wire legs
    const legGeom = new THREE.CylinderGeometry(0.5, 0.5, 10, 8);
    [10, 20, 30].forEach(x => {
      const leg = new THREE.Mesh(legGeom, M.silver);
      leg.position.set(x, 5.0, h / 2);
      leg.castShadow = true;
      group.add(leg);
    });

    setupPins(group, P, 4.0);
    return group;
  }

  /* =========================================================================
     4. SWITCH-MODE DC-DC BUCK / BOOST CONVERTERS
     ========================================================================= */

  /**
   * LM2596 3A Step-Down Buck Converter Module with Digital Voltmeter LED Display
   */
  function buildLM2596(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;
    group.dispMode = 0; // 0: OUT voltage, 1: IN voltage, 2: OFF

    const w = 110;
    const h = 60;
    const pcbThick = 1.6;

    // Dark Blue Double-Sided FR4 PCB with Silkscreen
    const { tex: pcbTex } = makeCanvasTexture(512, 256, (ctx, cw, ch) => {
      ctx.fillStyle = '#113c72';
      ctx.fillRect(0, 0, cw, ch);

      // Silkscreen
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 22px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('LM2596 DC-DC BUCK + VOLTMETER', cw / 2, 32);

      ctx.font = 'bold 20px monospace';
      ctx.fillText('IN+', 36, ch * 0.28);
      ctx.fillText('IN−', 36, ch * 0.76);
      ctx.fillText('OUT+', cw - 44, ch * 0.28);
      ctx.fillText('OUT−', cw - 44, ch * 0.76);

      ctx.font = 'bold 15px sans-serif';
      ctx.fillText('IN', cw * 0.38, ch * 0.70);
      ctx.fillText('OUT', cw * 0.62, ch * 0.70);
      ctx.fillText('KEY', cw * 0.50, ch * 0.88);
    });

    const pcbGeom = new THREE.BoxGeometry(w, pcbThick, h);
    const pcbMat = new THREE.MeshStandardMaterial({
      map: pcbTex,
      roughness: 0.52,
      metalness: 0.15
    });
    const pcb = new THREE.Mesh(pcbGeom, pcbMat);
    pcb.position.set(w / 2, pcbThick / 2, h / 2);
    pcb.castShadow = true;
    pcb.receiveShadow = true;
    pcb.userData = { isPart: true, partId: P.id, part: P };
    group.add(pcb);

    // 1. Digital 3-Digit 0.36" Red 7-Segment Voltmeter Display Module
    const dispW = 34;
    const dispD = 16;
    const dispH = 7.5;
    const dispBoxGeom = new THREE.BoxGeometry(dispW, dispH, dispD);
    const dispBox = new THREE.Mesh(dispBoxGeom, M.blackPlastic);
    dispBox.position.set(w / 2, pcbThick + dispH / 2, 24);
    dispBox.castShadow = true;
    group.add(dispBox);

    // Dynamic 7-Segment Canvas
    const dispCanvas = document.createElement('canvas');
    dispCanvas.width = 256;
    dispCanvas.height = 128;
    const dispCtx = dispCanvas.getContext('2d');
    const dispTex = new THREE.CanvasTexture(dispCanvas);
    dispTex.anisotropy = 4;

    const dispFaceGeom = new THREE.PlaneGeometry(dispW - 2, dispD - 2);
    dispFaceGeom.rotateX(-Math.PI / 2);
    const dispFaceMat = new THREE.MeshStandardMaterial({
      map: dispTex,
      roughness: 0.2,
      metalness: 0.1,
      emissive: 0xaa1111,
      emissiveMap: dispTex,
      emissiveIntensity: 0.85
    });
    const dispFace = new THREE.Mesh(dispFaceGeom, dispFaceMat);
    dispFace.position.set(w / 2, pcbThick + dispH + 0.05, 24);
    group.add(dispFace);

    // Soft red ambient light glowing from the voltmeter
    const dispLight = new THREE.PointLight(0xff1122, 0.6, 40);
    dispLight.position.set(w / 2, pcbThick + dispH + 8, 24);
    group.add(dispLight);

    // Smoked Acrylic Filter Lens Cover
    const lensGeom = new THREE.BoxGeometry(dispW - 0.5, 0.8, dispD - 0.5);
    const lensMat = new THREE.MeshPhysicalMaterial ? new THREE.MeshPhysicalMaterial({
      color: 0x220000,
      roughness: 0.1,
      metalness: 0.1,
      transparent: true,
      opacity: 0.75,
      transmission: 0.3
    }) : new THREE.MeshStandardMaterial({
      color: 0x220000,
      roughness: 0.1,
      transparent: true,
      opacity: 0.75
    });
    const lens = new THREE.Mesh(lensGeom, lensMat);
    lens.position.set(w / 2, pcbThick + dispH + 0.4, 24);
    group.add(lens);

    // 2. Tactile Mode Push Button ("KEY" / Switch Display IN/OUT/OFF)
    const btnBaseGeom = new THREE.BoxGeometry(6.2, 3.2, 6.2);
    const btnBase = new THREE.Mesh(btnBaseGeom, M.silver);
    btnBase.position.set(w / 2, pcbThick + 1.6, 46);
    group.add(btnBase);

    const btnActGeom = new THREE.CylinderGeometry(1.8, 1.8, 2.0, 16);
    const btnActMat = new THREE.MeshStandardMaterial({ color: 0x222222, roughness: 0.4 });
    const btnAct = new THREE.Mesh(btnActGeom, btnActMat);
    btnAct.position.set(w / 2, pcbThick + 3.8, 46);
    btnAct.userData = {
      isButton: true,
      partId: P.id,
      onClick: function() {
        group.dispMode = (group.dispMode + 1) % 3;
        if (group.update) group.update(P);
      }
    };
    group.add(btnAct);

    // 3. IN (Green) & OUT (Red) SMD Status LEDs
    const inLedGeom = new THREE.BoxGeometry(2.0, 1.2, 1.6);
    const inLedMat = new THREE.MeshStandardMaterial({ color: 0x00cc44, emissive: 0x00cc44, emissiveIntensity: 0.0 });
    const inLed = new THREE.Mesh(inLedGeom, inLedMat);
    inLed.position.set(w * 0.38, pcbThick + 0.6, 36);
    group.add(inLed);

    const outLedGeom = new THREE.BoxGeometry(2.0, 1.2, 1.6);
    const outLedMat = new THREE.MeshStandardMaterial({ color: 0xff1744, emissive: 0xff1744, emissiveIntensity: 0.85 });
    const outLed = new THREE.Mesh(outLedGeom, outLedMat);
    outLed.position.set(w * 0.62, pcbThick + 0.6, 36);
    group.add(outLed);

    // 4 Corner M3 Mounting Holes with Tinned Annular Solder Rings
    [[6, 6], [w - 6, 6], [6, h - 6], [w - 6, h - 6]].forEach(([hx, hz]) => {
      const ringGeom = new THREE.CylinderGeometry(3.2, 3.2, 0.15, 16);
      const ring = new THREE.Mesh(ringGeom, M.solderPin || M.silver);
      ring.position.set(hx, pcbThick + 0.08, hz);
      group.add(ring);

      const holeGeom = new THREE.CylinderGeometry(1.6, 1.6, pcbThick + 0.5, 16);
      const hole = new THREE.Mesh(holeGeom, M.blackPlastic);
      hole.position.set(hx, pcbThick / 2, hz);
      group.add(hole);
    });

    // 4. LM2596 TO-263 (D2PAK) 3A Step-Down IC with Laser Markings & 5 Gull-Wing Leads
    const { tex: icTex } = makeCanvasTexture(256, 128, (ctx, cw, ch) => {
      ctx.fillStyle = '#1c1e22';
      ctx.fillRect(0, 0, cw, ch);

      ctx.fillStyle = '#cfd7e2';
      ctx.font = 'bold 32px monospace';
      ctx.textAlign = 'center';
      ctx.fillText('LM2596S', cw / 2, ch * 0.40);

      ctx.font = 'bold 22px monospace';
      ctx.fillText('-ADJ  P+', cw / 2, ch * 0.65);

      ctx.font = '16px monospace';
      ctx.fillStyle = '#8b94a0';
      ctx.fillText('JM18AB · SIMPLE SWITCHER', cw / 2, ch * 0.86);
    });

    const icMat = new THREE.MeshStandardMaterial({
      map: icTex,
      roughness: 0.58,
      metalness: 0.12
    });
    const icGeom = new THREE.BoxGeometry(15, 4.2, 11);
    const ic = new THREE.Mesh(icGeom, icMat);
    ic.position.set(24, pcbThick + 2.1, 24);
    ic.castShadow = true;
    group.add(ic);

    // LM2596 Soldered Copper/Tin Thermal Heatsink Tab
    const icTabGeom = new THREE.BoxGeometry(11, 0.8, 4.5);
    const icTab = new THREE.Mesh(icTabGeom, M.solderPin || M.silver);
    icTab.position.set(24, pcbThick + 1.2, 16);
    icTab.castShadow = true;
    group.add(icTab);

    // 5 Gull-Wing Solder Leads on Front Edge
    [-4, -2, 0, 2, 4].forEach(lx => {
      const pinGeom = new THREE.BoxGeometry(0.9, 0.65, 3.2);
      const pin = new THREE.Mesh(pinGeom, M.solderPin || M.silver);
      pin.position.set(24 + lx, pcbThick + 0.5, 31);
      pin.castShadow = true;
      group.add(pin);
    });

    // 4b. SS34 3A 40V Surface-Mount Schottky Power Diode (DO-214AC / SMC)
    const { tex: diodeTex } = makeCanvasTexture(128, 64, (ctx, cw, ch) => {
      ctx.fillStyle = '#1c1e22'; // Black molded epoxy
      ctx.fillRect(0, 0, cw, ch);

      // Silver Cathode Polarity Band
      ctx.fillStyle = '#ced4de';
      ctx.fillRect(8, 0, 16, ch);

      // Laser Etched SS34 Code
      ctx.fillStyle = '#e2e8f0';
      ctx.font = 'bold 22px monospace';
      ctx.textAlign = 'center';
      ctx.fillText('SS34', cw * 0.62, ch * 0.62);
    });

    const diodeMat = new THREE.MeshStandardMaterial({
      map: diodeTex,
      roughness: 0.5,
      metalness: 0.15
    });
    const diodeGeom = new THREE.BoxGeometry(7.5, 2.8, 4.8);
    const diode = new THREE.Mesh(diodeGeom, diodeMat);
    diode.position.set(48, pcbThick + 1.4, 24);
    diode.castShadow = true;
    group.add(diode);

    // Diode Solder Pads
    [-4.5, 4.5].forEach(dx => {
      const padGeom = new THREE.BoxGeometry(2.0, 0.2, 4.2);
      const pad = new THREE.Mesh(padGeom, M.solderPin || M.silver);
      pad.position.set(48 + dx, pcbThick + 0.1, 24);
      group.add(pad);
    });

    // 5. Large Toroidal Inductor (Thick Enameled Copper Wire wound on Ferrite Torus)
    const toroid = createToroidInductor(11, 4.2, 18);
    toroid.position.set(86, pcbThick, 24);
    group.add(toroid);

    // 6. Input & Output 220µF High-Frequency SMD/Radial Electrolytic Filter Capacitors (Cross Vent)
    const inCap = createElectrolyticCap(5.8, 14, true, '220µF 50V');
    inCap.position.set(15, pcbThick, 32);
    group.add(inCap);

    const outCap = createElectrolyticCap(5.8, 14, true, '220µF 35V');
    outCap.position.set(w - 15, pcbThick, 32);
    group.add(outCap);

    // 7. Blue Multi-turn Trimming Potentiometer (Bourns 3296 Precision Trimpot)
    const trimpot = createTrimmerPot(10, 9.5, 4.8);
    trimpot.position.set(28, pcbThick, 46);
    group.add(trimpot);

    // 8. Screw Terminal Blocks at Input and Output sides
    const inTerm = createScrewTerminal(12, 11, 9, 2);
    inTerm.position.set(6, pcbThick, 30);
    group.add(inTerm);

    const outTerm = createScrewTerminal(12, 11, 9, 2);
    outTerm.position.set(w - 6, pcbThick, 30);
    group.add(outTerm);

    setupPins(group, P, 11.0);

    // Function to render the 3-digit 7-segment voltmeter display
    function updateDisplay(val, mode, isPowered) {
      dispCtx.fillStyle = '#060000';
      dispCtx.fillRect(0, 0, dispCanvas.width, dispCanvas.height);

      if (!isPowered || mode === 2) {
        // Unpowered / OFF: render all segments faint dark red
        draw7SegmentDigit(dispCtx, 28, 22, 54, 84, ' ', false, '#ff1122', '#220404', false);
        draw7SegmentDigit(dispCtx, 100, 22, 54, 84, ' ', false, '#ff1122', '#220404', false);
        draw7SegmentDigit(dispCtx, 172, 22, 54, 84, ' ', false, '#ff1122', '#220404', false);
        dispTex.needsUpdate = true;
        dispLight.intensity = 0.0;
        inLedMat.emissiveIntensity = 0.0;
        outLedMat.emissiveIntensity = 0.0;
        return;
      }

      // Format voltage value (e.g. 12.0 or 5.00)
      const clamped = Math.max(0, Math.min(99.9, val));
      const str = clamped >= 10 ? clamped.toFixed(1) : clamped.toFixed(2);
      // str might be "12.0" (len 4) or "5.00" (len 4)
      const dotIdx = str.indexOf('.');
      let d1 = ' ', d2 = ' ', d3 = ' ';
      let dp1 = false, dp2 = false;

      if (dotIdx === 2) { // "12.0" -> d1='1', d2='2' (with DP), d3='0'
        d1 = str[0];
        d2 = str[1];
        dp2 = true;
        d3 = str[3];
      } else if (dotIdx === 1) { // "5.00" -> d1='5' (with DP), d2='0', d3='0'
        d1 = str[0];
        dp1 = true;
        d2 = str[2];
        d3 = str[3];
      } else {
        d1 = str[0] || '0';
        d2 = str[1] || '0';
        d3 = str[2] || '0';
      }

      draw7SegmentDigit(dispCtx, 28, 22, 54, 84, d1, dp1, '#ff1a26', '#250406', true);
      draw7SegmentDigit(dispCtx, 100, 22, 54, 84, d2, dp2, '#ff1a26', '#250406', true);
      draw7SegmentDigit(dispCtx, 172, 22, 54, 84, d3, false, '#ff1a26', '#250406', true);
      dispTex.needsUpdate = true;

      dispLight.intensity = 0.6;
      inLedMat.emissiveIntensity = mode === 1 ? 0.95 : 0.05;
      outLedMat.emissiveIntensity = mode === 0 ? 0.95 : 0.05;
    }

    // Initial draw
    updateDisplay(5.0, 0, false);

    // Live update function: reads circuit voltages and updates 7-segment display
    group.update = function (part, arg2, arg3) {
      const vin = (part._vs && part._vs[0] != null && part._vs[1] != null) ?
                  Math.abs(part._vs[0] - part._vs[1]) : (part.st ? (part.st.vin || 0) : 12);
      const vout = (part._vs && part._vs[2] != null && part._vs[3] != null) ?
                   Math.abs(part._vs[2] - part._vs[3]) : (part.p ? (part.p.vout || 5) : 5);
      const isPowered = vin > 3.0;

      const activeVal = group.dispMode === 1 ? vin : vout;
      updateDisplay(activeVal, group.dispMode, isPowered);
    };
    group.userData.update = group.update;

    return group;
  }

  /**
   * MP1584 Ultra-Compact Mini Buck Converter
   */
  function buildMP1584(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 90;
    const h = 60;
    const pcbThick = 1.6;

    // Matte Black Mini PCB
    const pcbGeom = new THREE.BoxGeometry(w - 12, pcbThick, h - 8);
    const pcb = new THREE.Mesh(pcbGeom, M.pcbBlack);
    pcb.position.set(w / 2, pcbThick / 2, h / 2);
    pcb.castShadow = true;
    pcb.receiveShadow = true;
    pcb.userData = { isPart: true, partId: P.id, part: P };
    group.add(pcb);

    // Shielded SMD Power Inductor (marked "4R7")
    const indGeom = new THREE.BoxGeometry(14, 6.0, 14);
    const ind = new THREE.Mesh(indGeom, M.matteCharcoal);
    ind.position.set(w / 2 - 10, pcbThick + 3.0, h / 2);
    ind.castShadow = true;
    group.add(ind);

    // Tiny SMD Cermet Trimmer Potentiometer
    const trimGeom = new THREE.BoxGeometry(8, 4.0, 8);
    const trim = new THREE.Mesh(trimGeom, M.silver);
    trim.position.set(w / 2 + 14, pcbThick + 2.0, h / 2);
    group.add(trim);

    setupPins(group, P, 5.0);
    return group;
  }

  /**
   * XL4015 5A High Current Buck Converter with Dual Digital Display (Voltmeter + Ammeter)
   */
  function buildXL4015(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 120;
    const h = 60;
    const pcbThick = 1.6;

    // Blue PCB
    const { tex: pcbTex } = makeCanvasTexture(512, 256, (ctx, cw, ch) => {
      ctx.fillStyle = '#114488';
      ctx.fillRect(0, 0, cw, ch);

      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 22px sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('XL4015 5A CC/CV DUAL DISPLAY', cw / 2, 32);

      ctx.font = 'bold 20px monospace';
      ctx.fillText('IN+', 36, ch * 0.28);
      ctx.fillText('IN−', 36, ch * 0.76);
      ctx.fillText('OUT+', cw - 44, ch * 0.28);
      ctx.fillText('OUT−', cw - 44, ch * 0.76);
      ctx.fillText('CV', cw * 0.35, ch * 0.22);
      ctx.fillText('CC', cw * 0.35, ch * 0.88);
    });

    const pcbGeom = new THREE.BoxGeometry(w, pcbThick, h);
    const pcb = new THREE.Mesh(pcbGeom, new THREE.MeshStandardMaterial({ map: pcbTex, roughness: 0.52 }));
    pcb.position.set(w / 2, pcbThick / 2, h / 2);
    pcb.castShadow = true;
    pcb.receiveShadow = true;
    pcb.userData = { isPart: true, partId: P.id, part: P };
    group.add(pcb);

    // 1. Dual Digital LED Display Module (Top: Voltage Red, Bottom: Current Blue)
    const dispW = 34;
    const dispD = 24;
    const dispH = 8.0;
    const dispBoxGeom = new THREE.BoxGeometry(dispW, dispH, dispD);
    const dispBox = new THREE.Mesh(dispBoxGeom, M.blackPlastic);
    dispBox.position.set(w / 2 + 10, pcbThick + dispH / 2, h / 2);
    dispBox.castShadow = true;
    group.add(dispBox);

    // Dynamic Dual 7-Segment Canvas
    const dispCanvas = document.createElement('canvas');
    dispCanvas.width = 256;
    dispCanvas.height = 256;
    const dispCtx = dispCanvas.getContext('2d');
    const dispTex = new THREE.CanvasTexture(dispCanvas);
    dispTex.anisotropy = 4;

    const dispFaceGeom = new THREE.PlaneGeometry(dispW - 2, dispD - 2);
    dispFaceGeom.rotateX(-Math.PI / 2);
    const dispFaceMat = new THREE.MeshStandardMaterial({
      map: dispTex,
      roughness: 0.2,
      emissive: 0x884488,
      emissiveMap: dispTex,
      emissiveIntensity: 0.85
    });
    const dispFace = new THREE.Mesh(dispFaceGeom, dispFaceMat);
    dispFace.position.set(w / 2 + 10, pcbThick + dispH + 0.05, h / 2);
    group.add(dispFace);

    // Dual display glow lights
    const redLight = new THREE.PointLight(0xff1122, 0.4, 30);
    redLight.position.set(w / 2 + 10, pcbThick + dispH + 6, h / 2 - 6);
    group.add(redLight);

    const blueLight = new THREE.PointLight(0x0088ff, 0.4, 30);
    blueLight.position.set(w / 2 + 10, pcbThick + dispH + 6, h / 2 + 6);
    group.add(blueLight);

    // 2. Extruded Aluminum Finned Heatsink
    const heatsinkH = 18;
    const heatsinkGeom = new THREE.BoxGeometry(28, heatsinkH, 20);
    const heatsink = new THREE.Mesh(heatsinkGeom, M.aluminum);
    heatsink.position.set(24, pcbThick + heatsinkH / 2, h / 2);
    heatsink.castShadow = true;
    group.add(heatsink);

    // 3. Toroidal Power Inductor
    const toroid = createToroidInductor(11, 4.2, 16);
    toroid.position.set(w - 22, pcbThick, h / 2);
    group.add(toroid);

    // 4. Dual Bourns 3296 Trimming Potentiometers (CV and CC)
    const potCV = createTrimmerPot(9.5, 9.5, 4.8);
    potCV.position.set(44, pcbThick, 16);
    group.add(potCV);

    const potCC = createTrimmerPot(9.5, 9.5, 4.8);
    potCC.position.set(44, pcbThick, 44);
    group.add(potCC);

    // 5. Dual Status LEDs (CV Blue & CC Red)
    const ledGeom = new THREE.BoxGeometry(2.0, 1.2, 1.6);
    const cvLedMat = new THREE.MeshStandardMaterial({ color: 0x3b82f6, emissive: 0x3b82f6, emissiveIntensity: 0.8 });
    const cvLed = new THREE.Mesh(ledGeom, cvLedMat);
    cvLed.position.set(w - 12, pcbThick + 0.6, 16);
    group.add(cvLed);

    const ccLedMat = new THREE.MeshStandardMaterial({ color: 0x330000, emissive: 0x000000, emissiveIntensity: 0.0 });
    const ccLed = new THREE.Mesh(ledGeom, ccLedMat);
    ccLed.position.set(w - 12, pcbThick + 0.6, 44);
    group.add(ccLed);

    // Screw Terminals
    const inTerm = createScrewTerminal(12, 11, 9, 2);
    inTerm.position.set(6, pcbThick, 30);
    group.add(inTerm);

    const outTerm = createScrewTerminal(12, 11, 9, 2);
    outTerm.position.set(w - 6, pcbThick, 30);
    group.add(outTerm);

    setupPins(group, P, 11.0);

    function updateDualDisplay(vVal, iVal, isPowered) {
      dispCtx.fillStyle = '#050508';
      dispCtx.fillRect(0, 0, dispCanvas.width, dispCanvas.height);

      if (!isPowered) {
        // Unpowered
        draw7SegmentDigit(dispCtx, 24, 18, 56, 86, ' ', false, '#ff1122', '#220404', false);
        draw7SegmentDigit(dispCtx, 96, 18, 56, 86, ' ', false, '#ff1122', '#220404', false);
        draw7SegmentDigit(dispCtx, 168, 18, 56, 86, ' ', false, '#ff1122', '#220404', false);
        draw7SegmentDigit(dispCtx, 24, 142, 56, 86, ' ', false, '#0099ff', '#041225', false);
        draw7SegmentDigit(dispCtx, 96, 142, 56, 86, ' ', false, '#0099ff', '#041225', false);
        draw7SegmentDigit(dispCtx, 168, 142, 56, 86, ' ', false, '#0099ff', '#041225', false);
        dispTex.needsUpdate = true;
        redLight.intensity = 0.0;
        blueLight.intensity = 0.0;
        return;
      }

      // Top row: Voltage (Red)
      const vClamped = Math.max(0, Math.min(99.9, vVal));
      const vStr = vClamped >= 10 ? vClamped.toFixed(1) : vClamped.toFixed(2);
      const vDot = vStr.indexOf('.');
      let vd1 = ' ', vd2 = ' ', vd3 = ' ', vdp1 = false, vdp2 = false;
      if (vDot === 2) { vd1 = vStr[0]; vd2 = vStr[1]; vdp2 = true; vd3 = vStr[3]; }
      else if (vDot === 1) { vd1 = vStr[0]; vdp1 = true; vd2 = vStr[2]; vd3 = vStr[3]; }
      else { vd1 = vStr[0]||'0'; vd2 = vStr[1]||'0'; vd3 = vStr[2]||'0'; }

      draw7SegmentDigit(dispCtx, 24, 18, 56, 86, vd1, vdp1, '#ff1a26', '#250406', true);
      draw7SegmentDigit(dispCtx, 96, 18, 56, 86, vd2, vdp2, '#ff1a26', '#250406', true);
      draw7SegmentDigit(dispCtx, 168, 18, 56, 86, vd3, false, '#ff1a26', '#250406', true);

      // Bottom row: Current (Blue)
      const iClamped = Math.max(0, Math.min(9.99, iVal));
      const iStr = iClamped.toFixed(2);
      draw7SegmentDigit(dispCtx, 24, 142, 56, 86, iStr[0], true, '#00b4ff', '#041c30', true);
      draw7SegmentDigit(dispCtx, 96, 142, 56, 86, iStr[2], false, '#00b4ff', '#041c30', true);
      draw7SegmentDigit(dispCtx, 168, 142, 56, 86, iStr[3], false, '#00b4ff', '#041c30', true);

      dispTex.needsUpdate = true;
      redLight.intensity = 0.4;
      blueLight.intensity = 0.4;
    }

    updateDualDisplay(12.0, 0.0, false);

    // Live update function: updates Voltage & Current displays + CV/CC LEDs
    group.update = function (part, arg2, arg3) {
      const vin = (part._vs && part._vs[0] != null && part._vs[1] != null) ?
                  Math.abs(part._vs[0] - part._vs[1]) : (part.st ? (part.st.vin || 0) : 12);
      const vout = (part._vs && part._vs[2] != null && part._vs[3] != null) ?
                   Math.abs(part._vs[2] - part._vs[3]) : (part.p ? (part.p.vout || 5) : 5);
      const io = part.st ? (part.st.io || 0) : 0;
      const isPowered = vin > 3.0;

      updateDualDisplay(vout, io, isPowered);

      const cc = io > 4.8;
      ccLedMat.emissiveIntensity = (isPowered && cc) ? 0.95 : 0.0;
      cvLedMat.emissiveIntensity = (isPowered && !cc) ? 0.85 : 0.1;
    };
    group.userData.update = group.update;

    return group;
  }

  /**
   * MT3608 Micro Boost Step-Up Converter
   */
  function buildMT3608(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 110;
    const h = 60;
    const pcbThick = 1.6;

    // Green / Blue PCB
    const pcbGeom = new THREE.BoxGeometry(w - 10, pcbThick, h - 8);
    const pcb = new THREE.Mesh(pcbGeom, M.pcbGreen);
    pcb.position.set(w / 2, pcbThick / 2, h / 2);
    pcb.castShadow = true;
    pcb.receiveShadow = true;
    pcb.userData = { isPart: true, partId: P.id, part: P };
    group.add(pcb);

    // Shielded Inductor (marked "220")
    const indGeom = new THREE.BoxGeometry(16, 7.5, 16);
    const ind = new THREE.Mesh(indGeom, M.matteCharcoal);
    ind.position.set(w / 2 - 12, pcbThick + 3.75, h / 2);
    ind.castShadow = true;
    group.add(ind);

    // Trimmer Potentiometer
    const trim = createTrimmerPot(11, 10, 5.0);
    trim.position.set(w / 2 + 16, pcbThick, h / 2);
    group.add(trim);

    setupPins(group, P, 5.0);
    return group;
  }

  /**
   * XL6009 High-Efficiency Boost Converter
   */
  function buildXL6009(P) {
    initSharedMaterials();
    const group = new THREE.Group();
    group.name = 'part_' + P.id;

    const w = 110;
    const h = 60;
    const pcbThick = 1.6;

    const pcbGeom = new THREE.BoxGeometry(w, pcbThick, h);
    const pcb = new THREE.Mesh(pcbGeom, M.pcbBlue);
    pcb.position.set(w / 2, pcbThick / 2, h / 2);
    pcb.castShadow = true;
    pcb.receiveShadow = true;
    pcb.userData = { isPart: true, partId: P.id, part: P };
    group.add(pcb);

    // Large Toroidal Inductor
    const toroid = createToroidInductor(11, 4.2, 16);
    toroid.position.set(w / 2 - 12, pcbThick, h / 2);
    group.add(toroid);

    // Trimmer pot
    const trim = createTrimmerPot(11, 10, 5.0);
    trim.position.set(w / 2 + 18, pcbThick, 20);
    group.add(trim);

    // Electrolytic capacitors
    const c1 = createElectrolyticCap(5.5, 14);
    c1.position.set(16, pcbThick, 30);
    group.add(c1);

    const c2 = createElectrolyticCap(6.2, 16);
    c2.position.set(w - 18, pcbThick, 30);
    group.add(c2);

    setupPins(group, P, 8.0);
    return group;
  }

  /* =========================================================================
     5. REGISTER ALL MODELS IN Devre3D
     ========================================================================= */

  // Batteries & Holders (Ultra-Realistic 3D Models)
  Devre3D.registerModel('pil-aa', P => buildCylindricalBattery(P, { w: 100, h: 40, radius: 11, length: 78, bodyCol: '#1e2126', capCol: '#c89d28', title: 'ALKALINE', sub: 'AA 1.5V' }));
  Devre3D.registerModel('pil-aa-yuva', buildAASingleHolder);
  Devre3D.registerModel('pil-aaa', P => buildCylindricalBattery(P, { w: 80, h: 40, radius: 8.5, length: 62, bodyCol: '#282b30', capCol: '#b0b8c2', title: 'AAA 1.5V', sub: 'LR03 MICRO' }));
  Devre3D.registerModel('pil-2aa', P => buildAABatteryCage(P, 2));
  Devre3D.registerModel('pil-2aa-yuva', P => buildAABatteryCage(P, 2));
  Devre3D.registerModel('pil-4aa', P => buildAABatteryCage(P, 4));
  Devre3D.registerModel('pil-4aa-yuva', P => buildAABatteryCage(P, 4));
  Devre3D.registerModel('pil-9v', build9VBattery);
  Devre3D.registerModel('pil-9v-yuva', build9VHolder);
  Devre3D.registerModel('pil-cr2032', buildCR2032);
  Devre3D.registerModel('pil-cr2032-yuva', buildCR2032);
  Devre3D.registerModel('pil-18650', P => buildCylindricalBattery(P, { w: 100, h: 40, radius: 12, length: 80, bodyCol: '#1f7a4a', capCol: '#283038', title: 'INR18650', sub: 'Li-ion 3.7V' }));
  Devre3D.registerModel('pil-18650-yuva', build18650Holder);
  Devre3D.registerModel('lipo', buildLiPoBattery);
  Devre3D.registerModel('aku-12v', buildLeadAcidBattery);

  // Power Sources & Generators
  Devre3D.registerModel('lab-guc', buildLabPowerSupply);
  Devre3D.registerModel('usb-guc', buildUSBCBreakout);
  Devre3D.registerModel('sebeke', buildMainsOutlet);
  Devre3D.registerModel('adaptor-12v', P => buildWallAdapter(P, true));
  Devre3D.registerModel('adaptor-5v', P => buildWallAdapter(P, false));
  Devre3D.registerModel('meanwell-24', buildMeanWellSMPS);
  Devre3D.registerModel('smps-12v-3a', buildWeko12V3A);
  Devre3D.registerModel('sinyal', buildSignalGenerator);
  Devre3D.registerModel('gunes', buildSolarPanel);

  // Transformers
  Devre3D.registerModel('trafo-12', P => buildTransformer(P, 12, 12));
  Devre3D.registerModel('trafo-9', P => buildTransformer(P, 9, 6));
  Devre3D.registerModel('trafo-24', P => buildTransformer(P, 24, 24));
  Devre3D.registerModel('trafo-6', P => buildTransformer(P, 6, 3));

  // Potted Hi-Link Modules
  Devre3D.registerModel('hlk-pm01', P => buildHiLinkModule(P, 'HLK-PM01', 5, 0.6));
  Devre3D.registerModel('hlk-pm03', P => buildHiLinkModule(P, 'HLK-PM03', 3.3, 0.9));
  Devre3D.registerModel('hlk-pm12', P => buildHiLinkModule(P, 'HLK-PM12', 12, 0.25));
  Devre3D.registerModel('hlk-5m05', P => buildHiLinkModule(P, 'HLK-5M05', 5, 1.0));

  // Ground Terminal
  Devre3D.registerModel('toprak', buildGroundTerminal);

  // Linear Regulators (TO-220, SOT-223, TO-92)
  Devre3D.registerModel('l7805', P => buildTO220(P, 'L7805CV'));
  Devre3D.registerModel('l7809', P => buildTO220(P, 'L7809CV'));
  Devre3D.registerModel('l7812', P => buildTO220(P, 'L7812CV'));
  Devre3D.registerModel('l7905', P => buildTO220(P, 'L7905CV'));
  Devre3D.registerModel('lm317', P => buildTO220(P, 'LM317T'));
  Devre3D.registerModel('lm2940', P => buildTO220(P, 'LM2940CT-5'));

  Devre3D.registerModel('ams1117-33', P => buildSOT223(P, 'AMS1117-3.3'));
  Devre3D.registerModel('ams1117-5', P => buildSOT223(P, 'AMS1117-5.0'));

  Devre3D.registerModel('l78l05', P => buildTO92(P, '78L05'));
  Devre3D.registerModel('ht7333', P => buildTO92(P, 'HT7333'));
  Devre3D.registerModel('mcp1700', P => buildTO92(P, 'MCP1700'));

  // Switch-mode DC-DC Converters
  Devre3D.registerModel('lm2596', buildLM2596);
  Devre3D.registerModel('mp1584', buildMP1584);
  Devre3D.registerModel('xl4015', buildXL4015);
  Devre3D.registerModel('mt3608', buildMT3608);
  Devre3D.registerModel('xl6009', buildXL6009);

  console.log('[Devre3D] Güç kaynakları ve regülatörler 3D modelleri başarıyla yüklendi (48 model).');
})();
