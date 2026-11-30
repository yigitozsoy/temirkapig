/* =====================================================================
   Devre 3D: Motorlar, Eyleyiciler ve Motor Sürücüleri
   3D Motor, Actuator, and Driver Models for Devre Simulator
   Three.js procedural models with high-fidelity visuals & animation:
   - dc-motor, motor-130, motor-775 (Brushed DC motors with rotating shaft & pulley)
   - tt-motor, motor-tt (Iconic yellow gearbox, D-shaft & robot wheel with treaded tire)
   - step-nema17 (NEMA 17 industrial bipolar stepper with JST socket & D-cut shaft)
   - step-28byj (28BYJ-48 stamped metal unipolar stepper with 5-wire ribbon & flats)
   - bldc-motor (Drone outrunner brushless motor with copper coils & 3-blade prop)
   - bldc-esc (Heatshrink wrapped speed controller with filter caps & leads)
   - servo (SG90 translucent blue / MG996R metal-gear servos with rotating horn)
   - servo-360 (Continuous rotation 360° servo with round wheel horn)
   - solenoid (12V linear electromagnet with sliding plunger & return spring)
   - fan-12v (80mm square PC cooling fan with 7 aerodynamic curved blades)
   - l298n (Red dual H-bridge module with 7-fin heatsink, terminal blocks & headers)
   - a4988 (StepStick carrier board with miniature aluminum heatsink & trimpot)
   ===================================================================== */

(function () {
  'use strict';

  // Ensure window.Devre3D namespace
  window.Devre3D = window.Devre3D || {};
  const Devre3D = window.Devre3D;
  Devre3D.models = Devre3D.models || {};
  Devre3D.registerModel = Devre3D.registerModel || function (type, builderFn) {
    Devre3D.models[type] = builderFn;
  };

  /* =====================================================================
     SHARED MATERIALS FACTORY & CACHE
     High-performance PBR materials with realistic roughness and metalness
     ===================================================================== */
  let _matsCache = null;

  function getSharedMaterials(THREE) {
    if (_matsCache && _matsCache._three === THREE) return _matsCache;

    const M = {
      _three: THREE,

      // Metals
      sheetMetal: new THREE.MeshStandardMaterial({
        color: 0xd2d7df,
        metalness: 0.85,
        roughness: 0.25,
        name: 'motor-sheet-metal'
      }),
      darkSteel: new THREE.MeshStandardMaterial({
        color: 0x1f2327,
        metalness: 0.75,
        roughness: 0.45,
        name: 'motor-dark-steel'
      }),
      polishedSteel: new THREE.MeshStandardMaterial({
        color: 0xe8ecf2,
        metalness: 0.95,
        roughness: 0.12,
        name: 'motor-polished-steel'
      }),
      aluminumNat: new THREE.MeshStandardMaterial({
        color: 0xc8ced6,
        metalness: 0.85,
        roughness: 0.32,
        name: 'aluminum-natural'
      }),
      anodizedBlack: new THREE.MeshStandardMaterial({
        color: 0x181a1d,
        metalness: 0.65,
        roughness: 0.35,
        name: 'anodized-black'
      }),
      anodizedBlue: new THREE.MeshStandardMaterial({
        color: 0x1e60b8,
        metalness: 0.7,
        roughness: 0.3,
        name: 'anodized-blue'
      }),
      anodizedRed: new THREE.MeshStandardMaterial({
        color: 0xc52222,
        metalness: 0.75,
        roughness: 0.28,
        name: 'anodized-red'
      }),
      brass: new THREE.MeshStandardMaterial({
        color: 0xd4af37,
        metalness: 0.82,
        roughness: 0.28,
        name: 'brass-golden'
      }),
      copperCoil: new THREE.MeshStandardMaterial({
        color: 0xb85d18,
        metalness: 0.85,
        roughness: 0.35,
        name: 'copper-enamel'
      }),
      solderSilver: new THREE.MeshStandardMaterial({
        color: 0xccd1d9,
        metalness: 0.9,
        roughness: 0.2,
        name: 'solder-silver'
      }),
      screwSilver: new THREE.MeshStandardMaterial({
        color: 0xd8dde4,
        metalness: 0.88,
        roughness: 0.22,
        name: 'screw-silver'
      }),
      goldPin: new THREE.MeshStandardMaterial({
        color: 0xe5b83b,
        metalness: 0.9,
        roughness: 0.25,
        name: 'header-gold'
      }),

      // Plastics & Resins
      yellowABS: new THREE.MeshStandardMaterial({
        color: 0xf5b000,
        metalness: 0.05,
        roughness: 0.4,
        name: 'yellow-abs'
      }),
      gearWhite: new THREE.MeshStandardMaterial({
        color: 0xedf0f5,
        metalness: 0.05,
        roughness: 0.35,
        name: 'nylon-white'
      }),
      rubberTire: new THREE.MeshStandardMaterial({
        color: 0x16181b,
        metalness: 0.02,
        roughness: 0.92,
        name: 'rubber-tire'
      }),
      rimWhite: new THREE.MeshStandardMaterial({
        color: 0xf8f9fb,
        metalness: 0.08,
        roughness: 0.28,
        name: 'wheel-rim-white'
      }),
      darkPlastic: new THREE.MeshStandardMaterial({
        color: 0x1a1c1e,
        metalness: 0.1,
        roughness: 0.55,
        name: 'dark-plastic'
      }),
      fanFramePlastic: new THREE.MeshStandardMaterial({
        color: 0x141517,
        metalness: 0.08,
        roughness: 0.65,
        name: 'fan-black-plastic'
      }),
      blueStampedMetal: new THREE.MeshStandardMaterial({
        color: 0x2762a4,
        metalness: 0.72,
        roughness: 0.35,
        name: '28byj-blue-metal'
      }),
      translucentBlueSG90: new THREE.MeshPhysicalMaterial({
        color: 0x1870d5,
        metalness: 0.1,
        roughness: 0.2,
        transmission: 0.65,
        opacity: 0.88,
        transparent: true,
        ior: 1.46,
        name: 'sg90-translucent-blue'
      }),
      acrylicClear: new THREE.MeshPhysicalMaterial({
        color: 0xffffff,
        metalness: 0.05,
        roughness: 0.1,
        transmission: 0.9,
        opacity: 0.6,
        transparent: true,
        ior: 1.49,
        name: 'acrylic-inspection-window'
      }),
      heatshrinkBlue: new THREE.MeshStandardMaterial({
        color: 0x154c8a,
        metalness: 0.12,
        roughness: 0.5,
        name: 'esc-heatshrink-blue'
      }),
      heatshrinkBlack: new THREE.MeshStandardMaterial({
        color: 0x1b1c1e,
        metalness: 0.08,
        roughness: 0.58,
        name: 'esc-heatshrink-black'
      }),

      // PCBs & Modules
      redPCB: new THREE.MeshStandardMaterial({
        color: 0x9b1c1c,
        metalness: 0.15,
        roughness: 0.38,
        name: 'pcb-red'
      }),
      greenPCB: new THREE.MeshStandardMaterial({
        color: 0x1e6b37,
        metalness: 0.15,
        roughness: 0.38,
        name: 'pcb-green'
      }),
      blueTerminalBlock: new THREE.MeshStandardMaterial({
        color: 0x1a58a6,
        metalness: 0.1,
        roughness: 0.45,
        name: 'terminal-blue'
      }),
      jumperYellow: new THREE.MeshStandardMaterial({
        color: 0xebad00,
        metalness: 0.05,
        roughness: 0.42,
        name: 'jumper-yellow'
      }),
      icEpoxy: new THREE.MeshStandardMaterial({
        color: 0x1e2022,
        metalness: 0.2,
        roughness: 0.6,
        name: 'ic-black-epoxy'
      }),

      // Wires (Silicone insulation)
      wireRed: new THREE.MeshStandardMaterial({ color: 0xd92d20, roughness: 0.45 }),
      wireBlack: new THREE.MeshStandardMaterial({ color: 0x1a1a1a, roughness: 0.45 }),
      wireWhite: new THREE.MeshStandardMaterial({ color: 0xedf0f2, roughness: 0.45 }),
      wireBlue: new THREE.MeshStandardMaterial({ color: 0x1570ef, roughness: 0.45 }),
      wireYellow: new THREE.MeshStandardMaterial({ color: 0xeaaa08, roughness: 0.45 }),
      wirePink: new THREE.MeshStandardMaterial({ color: 0xee46bc, roughness: 0.45 }),
      wireOrange: new THREE.MeshStandardMaterial({ color: 0xf79009, roughness: 0.45 }),
      wireBrown: new THREE.MeshStandardMaterial({ color: 0x7839ee, roughness: 0.45 }),

      // Propeller (Glass-filled nylon)
      propBlue: new THREE.MeshStandardMaterial({
        color: 0x2563eb,
        metalness: 0.1,
        roughness: 0.35,
        name: 'propeller-blue'
      }),
      propCarbon: new THREE.MeshStandardMaterial({
        color: 0x202428,
        metalness: 0.3,
        roughness: 0.4,
        name: 'propeller-carbon'
      })
    };

    _matsCache = M;
    return M;
  }

  /* =====================================================================
     HELPER PROCEDURAL GEOMETRY BUILDERS
     ===================================================================== */
  function trackGeom(geoms, g) {
    if (g) geoms.push(g);
    return g;
  }

  // Create a screw with a realistic slotted or phillips head
  function makeScrewMesh(THREE, mats, geoms, radius, height) {
    const r = radius || 1.8;
    const h = height || 1.2;
    const headGeom = trackGeom(geoms, new THREE.CylinderGeometry(r, r * 0.95, h, 16));
    const head = new THREE.Mesh(headGeom, mats.screwSilver);

    // Cross or slot recess
    const slotGeom = trackGeom(geoms, new THREE.BoxGeometry(r * 1.6, h * 0.4, r * 0.3));
    const slot = new THREE.Mesh(slotGeom, mats.darkSteel);
    slot.position.y = h * 0.35;
    head.add(slot);

    const slot2Geom = trackGeom(geoms, new THREE.BoxGeometry(r * 0.3, h * 0.4, r * 1.6));
    const slot2 = new THREE.Mesh(slot2Geom, mats.darkSteel);
    slot2.position.y = h * 0.35;
    head.add(slot2);

    return head;
  }

  // Create a multi-finned extruded aluminum heatsink
  function makeHeatsink(THREE, mats, geoms, w, h, d, finCount, mat) {
    const group = new THREE.Group();
    const m = mat || mats.anodizedBlack;
    const baseThick = 2.0;

    // Base plate
    const baseG = trackGeom(geoms, new THREE.BoxGeometry(w, baseThick, d));
    const baseMesh = new THREE.Mesh(baseG, m);
    baseMesh.position.y = baseThick / 2;
    group.add(baseMesh);

    // Vertical cooling fins
    const count = finCount || 7;
    const finThick = 1.2;
    const finHeight = h - baseThick;
    const step = (w - finThick) / (count - 1);
    const startX = -w / 2 + finThick / 2;

    const finG = trackGeom(geoms, new THREE.BoxGeometry(finThick, finHeight, d));
    for (let i = 0; i < count; i++) {
      const fin = new THREE.Mesh(finG, m);
      fin.position.set(startX + i * step, baseThick + finHeight / 2, 0);
      group.add(fin);
    }
    return group;
  }

  // Create a 2-way or 3-way blue screw terminal block
  function makeTerminalBlock(THREE, mats, geoms, positions, pitch) {
    const group = new THREE.Group();
    const p = pitch || 10.0;
    const totalW = positions * p;
    const bodyH = 10.0;
    const bodyD = 8.0;

    // Blue block housing
    const bodyG = trackGeom(geoms, new THREE.BoxGeometry(totalW, bodyH, bodyD));
    const body = new THREE.Mesh(bodyG, mats.blueTerminalBlock);
    body.position.y = bodyH / 2;
    group.add(body);

    // Screws and wire holes on top and side
    const startX = -totalW / 2 + p / 2;
    for (let i = 0; i < positions; i++) {
      const x = startX + i * p;

      // Recessed screw on top
      const screw = makeScrewMesh(THREE, mats, geoms, 1.8, 1.0);
      screw.position.set(x, bodyH - 0.2, 0);
      group.add(screw);

      // Wire entry hole on front/side
      const holeG = trackGeom(geoms, new THREE.BoxGeometry(2.4, 2.8, 1.0));
      const hole = new THREE.Mesh(holeG, mats.darkSteel);
      hole.position.set(x, bodyH * 0.45, bodyD / 2);
      group.add(hole);
    }
    return group;
  }

  // Create standard 2.54mm pitch male header strip
  function makeHeaderStrip(THREE, mats, geoms, pinCount, pitch, pinHeight) {
    const group = new THREE.Group();
    const p = pitch || 2.54;
    const ph = pinHeight || 8.0;
    const totalLen = pinCount * p;

    // Black plastic base insulator
    const baseG = trackGeom(geoms, new THREE.BoxGeometry(2.5, 2.5, totalLen));
    const base = new THREE.Mesh(baseG, mats.darkPlastic);
    base.position.y = 1.25;
    group.add(base);

    // Square gold/silver pin posts
    const pinG = trackGeom(geoms, new THREE.BoxGeometry(0.64, ph, 0.64));
    const startZ = -totalLen / 2 + p / 2;
    for (let i = 0; i < pinCount; i++) {
      const pin = new THREE.Mesh(pinG, mats.goldPin);
      pin.position.set(0, ph / 2, startZ + i * p);
      group.add(pin);
    }
    return group;
  }

  // Create electrolytic filter capacitor can
  function makeCapacitor(THREE, mats, geoms, radius, height) {
    const group = new THREE.Group();
    const r = radius || 3.0;
    const h = height || 8.0;

    // Dark sleeve body
    const bodyG = trackGeom(geoms, new THREE.CylinderGeometry(r, r, h * 0.9, 16));
    const body = new THREE.Mesh(bodyG, mats.darkSteel);
    body.position.y = h * 0.45;
    group.add(body);

    // Aluminum top cap with stamped cross score
    const topG = trackGeom(geoms, new THREE.CylinderGeometry(r * 0.96, r * 0.96, h * 0.1, 16));
    const top = new THREE.Mesh(topG, mats.aluminumNat);
    top.position.y = h * 0.95;
    group.add(top);

    // White negative polarity stripe
    const stripeG = trackGeom(geoms, new THREE.BoxGeometry(r * 0.5, h * 0.85, 0.2));
    const stripe = new THREE.Mesh(stripeG, mats.gearWhite);
    stripe.position.set(0, h * 0.45, r * 0.95);
    group.add(stripe);

    return group;
  }

  // Create curved connecting wire tube or segmented curve
  function makeWireLead(THREE, mat, geoms, p1, p2, sag) {
    const group = new THREE.Group();
    const v1 = new THREE.Vector3(p1.x, p1.y, p1.z);
    const v2 = new THREE.Vector3(p2.x, p2.y, p2.z);
    const mid = new THREE.Vector3().addVectors(v1, v2).multiplyScalar(0.5);
    mid.y += (sag || 2.0);

    const curve = new THREE.QuadraticBezierCurve3(v1, mid, v2);
    const tubeG = trackGeom(geoms, new THREE.TubeGeometry(curve, 10, 0.7, 6, false));
    const tube = new THREE.Mesh(tubeG, mat);
    group.add(tube);
    return group;
  }

  /* =====================================================================
     1. DC MOTOR & 130 MOTOR & 775 MOTOR (dc-motor, motor-130, motor-775)
     ===================================================================== */
  function buildDCMotor(P, THREE, opts) {
    const T = THREE || window.THREE;
    const mats = getSharedMaterials(T);
    const geoms = [];
    const root = new THREE.Group();

    opts = opts || {};
    const is130 = P.type === 'motor-130' || opts.is130;
    const is775 = P.type === 'motor-775' || opts.is775;

    // Component footprint: dc-motor w=80 h=70; motor-130 w=80 h=60; motor-775 w=80 h=60
    const w = P.w || (is130 || is775 ? 80 : 80);
    const h = P.h || (is130 || is775 ? 60 : 70);
    const halfW = w / 2;
    const halfH = h / 2;

    const canRadius = is775 ? 17.0 : is130 ? 10.0 : 13.0;
    const canLength = is775 ? 42.0 : is130 ? 25.0 : 32.0;
    const canCenterOffset = -6.0;

    // Main Cylindrical Metal Can (Silver brushed sheet metal)
    const canG = trackGeom(geoms, new THREE.CylinderGeometry(canRadius, canRadius, canLength, 24));
    const canMesh = new THREE.Mesh(canG, mats.sheetMetal);
    canMesh.rotation.z = Math.PI / 2;
    canMesh.position.set(canCenterOffset, canRadius, 0);
    root.add(canMesh);

    // For 130 motor: Stamped flats on top and bottom
    if (is130) {
      const flatG = trackGeom(geoms, new THREE.BoxGeometry(canLength * 0.95, canRadius * 1.8, canRadius * 1.8));
      const flatMesh = new THREE.Mesh(flatG, mats.sheetMetal);
      flatMesh.position.set(canCenterOffset, canRadius, 0);
      flatMesh.scale.set(1.0, 0.88, 1.0);
      root.add(flatMesh);
    }

    // Rear Plastic Endcap (Red / Black insulator)
    const endcapLen = 5.0;
    const endcapG = trackGeom(geoms, new THREE.CylinderGeometry(canRadius * 0.92, canRadius * 0.92, endcapLen, 24));
    const endcapMat = is775 ? mats.darkPlastic : mats.anodizedRed;
    const endcap = new THREE.Mesh(endcapG, endcapMat);
    endcap.rotation.z = Math.PI / 2;
    endcap.position.set(canCenterOffset - canLength / 2 - endcapLen / 2, canRadius, 0);
    root.add(endcap);

    // Front Bronze/Brass Bushing Boss
    const bushLen = 3.5;
    const bushG = trackGeom(geoms, new THREE.CylinderGeometry(canRadius * 0.35, canRadius * 0.35, bushLen, 16));
    const bush = new THREE.Mesh(bushG, mats.brass);
    bush.rotation.z = Math.PI / 2;
    bush.position.set(canCenterOffset + canLength / 2 + bushLen / 2, canRadius, 0);
    root.add(bush);

    // Dual Solder Lug Terminals on Rear Plastic Endcap
    // Pins are on left edge: x = -halfW (-40)
    const zOffset = is130 ? 10.0 : 10.0;
    const lugY = canRadius;
    const lugStartX = canCenterOffset - canLength / 2 - endcapLen;

    [-zOffset, zOffset].forEach((z, idx) => {
      // Solder lug tab extending towards x = -halfW
      const lugLen = Math.abs(-halfW - lugStartX);
      const tabG = trackGeom(geoms, new THREE.BoxGeometry(lugLen, 0.8, 3.2));
      const tabMat = idx === 0 ? mats.brass : mats.solderSilver;
      const tab = new THREE.Mesh(tabG, tabMat);
      tab.position.set(lugStartX - lugLen / 2, lugY, z);
      root.add(tab);

      // Terminal eyelet ring at pin end
      const ringG = trackGeom(geoms, new THREE.CylinderGeometry(2.0, 2.0, 0.8, 12));
      const ring = new THREE.Mesh(ringG, tabMat);
      ring.position.set(-halfW + 1.5, lugY, z);
      root.add(ring);

      // Hole inside eyelet
      const holeG = trackGeom(geoms, new THREE.CylinderGeometry(0.9, 0.9, 0.9, 12));
      const hole = new THREE.Mesh(holeG, mats.darkPlastic);
      hole.position.set(-halfW + 1.5, lugY, z);
      root.add(hole);

      // Polarity indicator dot on endcap
      const dotG = trackGeom(geoms, new THREE.CylinderGeometry(1.2, 1.2, 0.4, 12));
      const dotMat = idx === 0 ? mats.anodizedRed : mats.darkSteel;
      const dot = new THREE.Mesh(dotG, dotMat);
      dot.rotation.z = Math.PI / 2;
      dot.position.set(lugStartX + 0.2, lugY, z);
      root.add(dot);
    });

    // 775 Motor Cooling Vents and Internal Copper Windings
    if (is775) {
      const ventG = trackGeom(geoms, new THREE.BoxGeometry(8.0, canRadius * 2.02, 3.5));
      const ventMesh = new THREE.Mesh(ventG, mats.darkSteel);
      ventMesh.position.set(canCenterOffset, canRadius, 0);
      root.add(ventMesh);

      const coilG = trackGeom(geoms, new THREE.CylinderGeometry(canRadius * 0.75, canRadius * 0.75, 12.0, 16));
      const coilMesh = new THREE.Mesh(coilG, mats.copperCoil);
      coilMesh.rotation.z = Math.PI / 2;
      coilMesh.position.set(canCenterOffset, canRadius, 0);
      root.add(coilMesh);
    }

    // ROTATING GROUP: High-carbon polished steel shaft & visible cross-pin or pulley
    const rotatingGroup = new THREE.Group();
    rotatingGroup.position.set(canCenterOffset + canLength / 2 + bushLen, canRadius, 0);
    root.add(rotatingGroup);

    const shaftRad = is775 ? 2.5 : is130 ? 1.0 : 1.5;
    const shaftLen = 22.0;

    // Polished steel shaft along +X
    const shaftG = trackGeom(geoms, new THREE.CylinderGeometry(shaftRad, shaftRad, shaftLen, 16));
    const shaft = new THREE.Mesh(shaftG, mats.polishedSteel);
    shaft.rotation.z = -Math.PI / 2;
    shaft.position.x = shaftLen / 2;
    rotatingGroup.add(shaft);

    // Visible timing pulley or grooved cross-pin
    const pulleyR = shaftRad * 3.5;
    const pulleyW = 6.0;
    const pulleyG = trackGeom(geoms, new THREE.CylinderGeometry(pulleyR, pulleyR, pulleyW, 18));
    const pulley = new THREE.Mesh(pulleyG, mats.aluminumNat);
    pulley.rotation.z = -Math.PI / 2;
    pulley.position.x = shaftLen * 0.65;
    rotatingGroup.add(pulley);

    // 3-Blade Aerodynamic Propeller (Vibrant Orange, matching Arduino Starter Kit & Learn Arduino)
    const propHubG = trackGeom(geoms, new THREE.CylinderGeometry(4.2, 3.2, 5.0, 16));
    const propMat = new THREE.MeshStandardMaterial({
      color: 0xf56500, // Vibrant Orange
      roughness: 0.35,
      metalness: 0.05
    });
    const propHub = new THREE.Mesh(propHubG, propMat);
    propHub.rotation.z = -Math.PI / 2;
    propHub.position.x = shaftLen * 0.72;
    rotatingGroup.add(propHub);

    // 3 Aerodynamic curved blades
    for (let b = 0; b < 3; b++) {
      const bladeAngle = (b * Math.PI * 2) / 3;
      const bladeGroup = new THREE.Group();
      bladeGroup.position.x = shaftLen * 0.72;
      bladeGroup.rotation.x = bladeAngle;

      const bladeG = trackGeom(geoms, new THREE.BoxGeometry(0.9, 20.0, 5.5));
      const blade = new THREE.Mesh(bladeG, propMat);
      blade.position.set(0, 11.0, 0);
      blade.rotation.y = 0.32; // Pitch angle
      bladeGroup.add(blade);
      rotatingGroup.add(bladeGroup);
    }

    // Motor Mounting Bracket / Cradle (Light natural birch wood / acrylic stand)
    const standMat = new THREE.MeshStandardMaterial({ color: 0xd4a373, roughness: 0.7 });
    const standBaseG = trackGeom(geoms, new THREE.BoxGeometry(canLength * 0.85, 3.5, canRadius * 2.2));
    const standBase = new THREE.Mesh(standBaseG, standMat);
    standBase.position.set(canCenterOffset, 1.75, 0);
    standBase.castShadow = true;
    root.add(standBase);

    // Two side supports holding the round can
    const standSideG = trackGeom(geoms, new THREE.BoxGeometry(canLength * 0.75, canRadius * 0.9, 2.5));
    [-canRadius * 0.95, canRadius * 0.95].forEach(z => {
      const side = new THREE.Mesh(standSideG, standMat);
      side.position.set(canCenterOffset, canRadius * 0.45, z);
      root.add(side);
    });

    // Pulley flange rims
    [-pulleyW / 2, pulleyW / 2].forEach(offset => {
      const rimG = trackGeom(geoms, new THREE.CylinderGeometry(pulleyR * 1.25, pulleyR * 1.25, 0.8, 18));
      const rim = new THREE.Mesh(rimG, mats.aluminumNat);
      rim.rotation.z = -Math.PI / 2;
      rim.position.x = shaftLen * 0.65 + offset;
      rotatingGroup.add(rim);
    });

    // Cross-pin rotation indicator (so rotation is crisp even at high devir)
    const pinIndG = trackGeom(geoms, new THREE.CylinderGeometry(shaftRad * 0.65, shaftRad * 0.65, pulleyR * 2.6, 12));
    const pinInd = new THREE.Mesh(pinIndG, mats.anodizedRed);
    pinInd.position.x = shaftLen * 0.65;
    rotatingGroup.add(pinInd);

    // Center contrast dot on shaft face
    const capDotG = trackGeom(geoms, new THREE.CylinderGeometry(shaftRad * 0.7, shaftRad * 0.7, 0.4, 12));
    const capDot = new THREE.Mesh(capDotG, mats.anodizedRed);
    capDot.rotation.z = -Math.PI / 2;
    capDot.position.x = shaftLen + 0.1;
    rotatingGroup.add(capDot);

    // Pin Local Positions:
    // Pin 0: +, Pin 1: −
    const pinLocalPos = [
      new T.Vector3(-halfW, lugY, -zOffset),
      new T.Vector3(-halfW, lugY, zOffset)
    ];

    const getPinLocalPos = function (i) {
      if (pinLocalPos[i]) return pinLocalPos[i].clone();
      return new T.Vector3(0, 0, 0);
    };

    const getPinWorldPos = function (i) {
      return this.localToWorld(this.getPinLocalPos(i).clone());
    };

    const update = function (P_cur, dt) {
      const st = P_cur.st || {};
      let rotRad = 0;
      if (st.ang != null) {
        // dc-motor stores degrees, motor-130 and motor-775 store radians
        rotRad = is130 || is775 ? st.ang : (st.ang * Math.PI / 180);
      } else if (st.rpm != null) {
        root.userData.accumAngle = (root.userData.accumAngle || 0) + (st.rpm * 2 * Math.PI / 60) * (dt || 0.016);
        rotRad = root.userData.accumAngle;
      } else if (st.w != null) {
        root.userData.accumAngle = (root.userData.accumAngle || 0) + st.w * (dt || 0.016);
        rotRad = root.userData.accumAngle;
      } else if (P_cur._i || (st.i != null && Math.abs(st.i) > 0.005)) {
        const curI = P_cur._i || st.i || 0;
        root.userData.accumAngle = (root.userData.accumAngle || 0) + (curI * 80) * (dt || 0.016);
        rotRad = root.userData.accumAngle;
      }
      rotatingGroup.rotation.x = rotRad;
    };

    const dispose = function () {
      geoms.forEach(g => g.dispose && g.dispose());
    };

    root.userData = { update, getPinLocalPos, getPinWorldPos, dispose, type: P.type };
    root.update = update;
    root.getPinLocalPos = getPinLocalPos;
    root.getPinWorldPos = getPinWorldPos;
    root.dispose = dispose;

    return { group: root, update, getPinLocalPos, getPinWorldPos, dispose };
  }

  /* =====================================================================
     2. TT REDÜKTÖRLÜ ROBOT DC MOTORU & TEKERLEK (tt-motor, motor-tt)
     Yellow ABS gearbox chassis, inspection window, motor can, dual D-shaft,
     attached robot wheel with black rubber tire & white rim!
     ===================================================================== */
  function buildTTMotor(P, THREE) {
    const T = THREE || window.THREE;
    const mats = getSharedMaterials(T);
    const geoms = [];
    const root = new THREE.Group();

    // Footprint: tt-motor w=100 h=70; motor-tt w=80 h=60
    const w = P.w || 100;
    const h = P.h || 70;
    const halfW = w / 2;
    const halfH = h / 2;

    // Gearbox body dimensions
    const gbLen = 42.0;
    const gbH = 22.0;
    const gbD = 18.0;
    const gbCenterX = -10.0;
    const gbCenterY = gbH / 2;

    // Main Yellow ABS Gearbox Chassis
    const gbG = trackGeom(geoms, new THREE.BoxGeometry(gbLen, gbH, gbD));
    const gbMesh = new THREE.Mesh(gbG, mats.yellowABS);
    gbMesh.position.set(gbCenterX, gbCenterY, 0);
    root.add(gbMesh);

    // Beveled corner reinforcement blocks
    const ribG = trackGeom(geoms, new THREE.BoxGeometry(gbLen * 0.9, 2.5, gbD * 1.05));
    const ribMesh = new THREE.Mesh(ribG, mats.yellowABS);
    ribMesh.position.set(gbCenterX, gbCenterY, 0);
    root.add(ribMesh);

    // Transparent Gear Inspection Circle / Acrylic Window
    const winR = 7.0;
    const winThick = 0.8;
    const winG = trackGeom(geoms, new THREE.CylinderGeometry(winR, winR, winThick, 20));
    const win = new THREE.Mesh(winG, mats.acrylicClear);
    win.rotation.x = Math.PI / 2;
    win.position.set(gbCenterX - 6.0, gbCenterY, gbD / 2 + winThick / 2);
    root.add(win);

    // Visible Internal Reduction Gears inside the window
    const gearRotGroup = new THREE.Group();
    gearRotGroup.position.set(gbCenterX - 6.0, gbCenterY, gbD / 2 - 1.2);
    root.add(gearRotGroup);

    const intGearG = trackGeom(geoms, new THREE.CylinderGeometry(winR * 0.85, winR * 0.85, 1.2, 16));
    const intGear = new THREE.Mesh(intGearG, mats.gearWhite);
    intGear.rotation.x = Math.PI / 2;
    gearRotGroup.add(intGear);

    // Brass pinion center
    const pinionG = trackGeom(geoms, new THREE.CylinderGeometry(2.2, 2.2, 1.4, 12));
    const pinion = new THREE.Mesh(pinionG, mats.brass);
    pinion.rotation.x = Math.PI / 2;
    gearRotGroup.add(pinion);

    // Motor Can Clipped to Rear of Gearbox
    const canRadius = 9.5;
    const canLen = 24.0;
    const canX = gbCenterX - gbLen / 2 - canLen / 2;
    const canG = trackGeom(geoms, new THREE.CylinderGeometry(canRadius, canRadius, canLen, 20));
    const canMesh = new THREE.Mesh(canG, mats.sheetMetal);
    canMesh.rotation.z = Math.PI / 2;
    canMesh.position.set(canX, gbCenterY, 0);
    root.add(canMesh);

    // Stamped steel retaining strap/clip
    const clipG = trackGeom(geoms, new THREE.CylinderGeometry(canRadius * 1.05, canRadius * 1.05, 5.0, 20, 1, true));
    const clip = new THREE.Mesh(clipG, mats.darkSteel);
    clip.rotation.z = Math.PI / 2;
    clip.position.set(canX + 4.0, gbCenterY, 0);
    root.add(clip);

    // Rear motor endcap with solder terminals & lead wires
    const capLen = 3.5;
    const capG = trackGeom(geoms, new THREE.CylinderGeometry(canRadius * 0.9, canRadius * 0.9, capLen, 20));
    const capMesh = new THREE.Mesh(capG, mats.darkPlastic);
    capMesh.rotation.z = Math.PI / 2;
    capMesh.position.set(canX - canLen / 2 - capLen / 2, gbCenterY, 0);
    root.add(capMesh);

    // Motor lead wires (Red + and Black −) routed to Pin 0 and Pin 1 at x = -halfW (-50)
    const pinZ = 10.0;
    const wireStartY = gbCenterY;
    const wireStartX = canX - canLen / 2 - capLen;

    const wire0 = makeWireLead(T, mats.wireRed, geoms,
      { x: wireStartX, y: wireStartY + 3.0, z: -5.0 },
      { x: -halfW, y: gbCenterY, z: -pinZ }, 3.5);
    root.add(wire0);

    const wire1 = makeWireLead(T, mats.wireBlack, geoms,
      { x: wireStartX, y: wireStartY - 3.0, z: 5.0 },
      { x: -halfW, y: gbCenterY, z: pinZ }, 3.5);
    root.add(wire1);

    // Solder terminals at pin locations
    [-pinZ, pinZ].forEach((z, i) => {
      const termG = trackGeom(geoms, new THREE.BoxGeometry(2.5, 1.0, 3.0));
      const term = new THREE.Mesh(termG, i === 0 ? mats.brass : mats.solderSilver);
      term.position.set(-halfW + 1.25, gbCenterY, z);
      root.add(term);
    });

    // OUTPUT ROTATING D-SHAFT & ROBOT WHEEL
    // Output shaft sits around x = +22
    const shaftX = gbCenterX + gbLen / 2 + 5.0;
    const wheelRotGroup = new THREE.Group();
    wheelRotGroup.position.set(shaftX, gbCenterY, 0);
    root.add(wheelRotGroup);

    // White Nylon Dual D-Shaft
    const dShaftG = trackGeom(geoms, new THREE.CylinderGeometry(2.7, 2.7, 18.0, 16));
    const dShaft = new THREE.Mesh(dShaftG, mats.gearWhite);
    dShaft.rotation.x = Math.PI / 2;
    wheelRotGroup.add(dShaft);

    // ATTACHED ROBOT WHEEL (Black rubber tire with deep treads, white rim, 4 cutout holes)
    const wheelGroup = new THREE.Group();
    wheelGroup.position.set(6.0, 0, 0); // Positioned slightly out on shaft
    wheelRotGroup.add(wheelGroup);

    const tireR = 27.0;
    const rimR = 19.0;
    const wheelW = 16.0;

    // Black Rubber Outer Tire Body
    const tireG = trackGeom(geoms, new THREE.CylinderGeometry(tireR, tireR, wheelW, 28));
    const tire = new THREE.Mesh(tireG, mats.rubberTire);
    tire.rotation.z = Math.PI / 2;
    wheelGroup.add(tire);

    // Tire Deep Treads: Circumferential ribbed tread pattern
    const treadCount = 14;
    const treadW = 1.2;
    for (let i = 0; i < treadCount; i++) {
      const angle = (i / treadCount) * Math.PI * 2;
      const blockG = trackGeom(geoms, new THREE.BoxGeometry(wheelW * 0.95, 1.8, 2.5));
      const block = new THREE.Mesh(blockG, mats.rubberTire);
      block.position.set(0, Math.cos(angle) * (tireR + 0.6), Math.sin(angle) * (tireR + 0.6));
      block.rotation.x = angle;
      wheelGroup.add(block);
    }

    // Molded White Plastic Inner Wheel Rim
    const rimG = trackGeom(geoms, new THREE.CylinderGeometry(rimR, rimR, wheelW * 0.92, 24));
    const rim = new THREE.Mesh(rimG, mats.rimWhite);
    rim.rotation.z = Math.PI / 2;
    wheelGroup.add(rim);

    // 4 Large Cutout Lightening Holes on the rim face
    const holeRadius = 4.0;
    const spokeOffset = 11.5;
    for (let i = 0; i < 4; i++) {
      const a = (i * Math.PI) / 2;
      const hx = Math.cos(a) * spokeOffset;
      const hz = Math.sin(a) * spokeOffset;

      const cutoutG = trackGeom(geoms, new THREE.CylinderGeometry(holeRadius, holeRadius, wheelW * 0.96, 14));
      const cutout = new THREE.Mesh(cutoutG, mats.darkSteel);
      cutout.rotation.z = Math.PI / 2;
      cutout.position.set(0, hx, hz);
      wheelGroup.add(cutout);
    }

    // Center Hex Nut Boss with Red Center Cap
    const hubBossG = trackGeom(geoms, new THREE.CylinderGeometry(5.0, 5.0, wheelW * 1.05, 6));
    const hubBoss = new THREE.Mesh(hubBossG, mats.rimWhite);
    hubBoss.rotation.z = Math.PI / 2;
    wheelGroup.add(hubBoss);

    const centerCapG = trackGeom(geoms, new THREE.CylinderGeometry(2.8, 2.8, wheelW * 1.08, 16));
    const centerCap = new THREE.Mesh(centerCapG, mats.anodizedRed);
    centerCap.rotation.z = Math.PI / 2;
    wheelGroup.add(centerCap);

    // Pin positions
    const pinLocalPos = [
      new T.Vector3(-halfW, gbCenterY, -pinZ), // Pin 0 (+)
      new T.Vector3(-halfW, gbCenterY, pinZ)   // Pin 1 (−)
    ];

    const getPinLocalPos = function (i) {
      if (pinLocalPos[i]) return pinLocalPos[i].clone();
      return new T.Vector3(0, 0, 0);
    };

    const getPinWorldPos = function (i) {
      return this.localToWorld(this.getPinLocalPos(i).clone());
    };

    const update = function (P_cur, dt) {
      const st = P_cur.st || {};
      let angRad = 0;
      if (st.ang != null) {
        angRad = (P_cur.type === 'motor-tt' && Math.abs(st.ang) <= 2 * Math.PI) ? st.ang : (st.ang * Math.PI / 180);
      } else if (st.rpm != null) {
        root.userData.accumAngle = (root.userData.accumAngle || 0) + (st.rpm * 2 * Math.PI / 60) * (dt || 0.016);
        angRad = root.userData.accumAngle;
      } else if (st.w != null) {
        root.userData.accumAngle = (root.userData.accumAngle || 0) + st.w * (dt || 0.016);
        angRad = root.userData.accumAngle;
      } else if (P_cur._i || (st.i != null && Math.abs(st.i) > 0.005)) {
        const curI = P_cur._i || st.i || 0;
        root.userData.accumAngle = (root.userData.accumAngle || 0) + (curI * 40) * (dt || 0.016);
        angRad = root.userData.accumAngle;
      }
      wheelRotGroup.rotation.x = angRad;
      gearRotGroup.rotation.z = -angRad * 4.5;
    };

    const dispose = function () {
      geoms.forEach(g => g.dispose && g.dispose());
    };

    root.userData = { update, getPinLocalPos, getPinWorldPos, dispose, type: P.type };
    root.update = update;
    root.getPinLocalPos = getPinLocalPos;
    root.getPinWorldPos = getPinWorldPos;
    root.dispose = dispose;

    return { group: root, update, getPinLocalPos, getPinWorldPos, dispose };
  }

  /* =====================================================================
     3. NEMA 17 STEP MOTOR (step-nema17)
     Square aluminum body (42.3mm), black anodized center lamination stack,
     chamfered corner mounting holes, 4-pin JST-XH connector socket, 5mm D-cut shaft
     ===================================================================== */
  function buildNEMA17(P, THREE) {
    const T = THREE || window.THREE;
    const mats = getSharedMaterials(T);
    const geoms = [];
    const root = new THREE.Group();

    // Footprint: w=90, h=90. Center: (45, 45) -> halfW=45, halfH=45
    const halfW = 45.0;
    const halfH = 45.0;

    const motorSize = 42.0; // 42.3 mm standard
    const stackLen = 38.0;  // Length along X axis
    const motorY = motorSize / 2;

    // Middle Black Anodized Lamination Stack (Rotor-Stator Core)
    const stackG = trackGeom(geoms, new THREE.BoxGeometry(stackLen * 0.75, motorSize * 0.98, motorSize * 0.98));
    const stack = new THREE.Mesh(stackG, mats.anodizedBlack);
    stack.position.set(0, motorY, 0);
    root.add(stack);

    // Fine lamination groove lines
    for (let i = -3; i <= 3; i++) {
      const lineG = trackGeom(geoms, new THREE.BoxGeometry(0.8, motorSize * 1.01, motorSize * 1.01));
      const lineMesh = new THREE.Mesh(lineG, mats.darkSteel);
      lineMesh.position.set(i * 3.5, motorY, 0);
      root.add(lineMesh);
    }

    // Front Die-Cast Aluminum Endcap
    const endcapThick = 6.0;
    const frontCapG = trackGeom(geoms, new THREE.BoxGeometry(endcapThick, motorSize, motorSize));
    const frontCap = new THREE.Mesh(frontCapG, mats.aluminumNat);
    frontCap.position.set(stackLen * 0.375 + endcapThick / 2, motorY, 0);
    root.add(frontCap);

    // Front 22mm circular locator boss
    const bossG = trackGeom(geoms, new THREE.CylinderGeometry(11.0, 11.0, 2.5, 24));
    const boss = new THREE.Mesh(bossG, mats.aluminumNat);
    boss.rotation.z = Math.PI / 2;
    boss.position.set(stackLen * 0.375 + endcapThick + 1.25, motorY, 0);
    root.add(boss);

    // Rear Die-Cast Aluminum Endcap
    const rearCapG = trackGeom(geoms, new THREE.BoxGeometry(endcapThick, motorSize, motorSize));
    const rearCap = new THREE.Mesh(rearCapG, mats.aluminumNat);
    rearCap.position.set(-stackLen * 0.375 - endcapThick / 2, motorY, 0);
    root.add(rearCap);

    // 4 Corner M3 Mounting Holes with Chamfers
    const holeOffset = 15.5; // (31mm center-to-center standard)
    [[-holeOffset, -holeOffset], [holeOffset, -holeOffset], [-holeOffset, holeOffset], [holeOffset, holeOffset]].forEach(([yOff, zOff]) => {
      // Front mounting thread hole
      const holeG = trackGeom(geoms, new THREE.CylinderGeometry(1.5, 1.5, endcapThick * 1.05, 12));
      const hole = new THREE.Mesh(holeG, mats.darkSteel);
      hole.rotation.z = Math.PI / 2;
      hole.position.set(stackLen * 0.375 + endcapThick / 2, motorY + yOff, zOff);
      root.add(hole);

      // Rear assembly tie-rod bolt heads
      const boltG = trackGeom(geoms, new THREE.CylinderGeometry(2.2, 2.2, 1.8, 12));
      const bolt = new THREE.Mesh(boltG, mats.screwSilver);
      bolt.rotation.z = Math.PI / 2;
      bolt.position.set(-stackLen * 0.375 - endcapThick - 0.5, motorY + yOff, zOff);
      root.add(bolt);
    });

    // 4-Pin JST-XH Connector Socket on Left Side (Towards x = -halfW)
    const jstW = 12.0;
    const jstH = 7.0;
    const jstD = 18.0;
    const jstX = -halfW + jstW / 2;
    const jstG = trackGeom(geoms, new THREE.BoxGeometry(jstW, jstH, jstD));
    const jstSocket = new THREE.Mesh(jstG, mats.gearWhite);
    jstSocket.position.set(jstX, motorY * 0.5, 0);
    root.add(jstSocket);

    // 4 Pins in JST Socket: Matching schematic pin Z positions
    // Pin 0 (A+): z = -25, Pin 1 (A−): z = -5, Pin 2 (B+): z = +15, Pin 3 (B−): z = +35
    // Lead wires or header pins run from JST socket to left edge
    const pinZList = [-25.0, -5.0, 15.0, 35.0];
    const wireColors = [mats.wireBlack, mats.wireGreen, mats.wireRed, mats.wireBlue];

    pinZList.forEach((pz, idx) => {
      // Silver terminal pin inside JST connector
      const pinG = trackGeom(geoms, new THREE.BoxGeometry(1.0, 4.0, 1.0));
      const pinMesh = new THREE.Mesh(pinG, mats.solderSilver);
      pinMesh.position.set(jstX, motorY * 0.5 + 2.0, (idx - 1.5) * 3.5);
      root.add(pinMesh);

      // Colored lead wire running from socket out to pin position x = -halfW
      const wire = makeWireLead(T, wireColors[idx], geoms,
        { x: jstX, y: motorY * 0.5, z: (idx - 1.5) * 3.5 },
        { x: -halfW, y: motorY * 0.5, z: pz }, 2.0);
      root.add(wire);

      // Silver solder/crimp eyelet pin at connection point
      const eyeG = trackGeom(geoms, new THREE.CylinderGeometry(1.4, 1.4, 1.0, 12));
      const eye = new THREE.Mesh(eyeG, mats.solderSilver);
      eye.position.set(-halfW + 1.0, motorY * 0.5, pz);
      root.add(eye);
    });

    // ROTATING FRONT SHAFT (5mm D-Cut Steel Shaft + GT2 Timing Pulley)
    const shaftRotGroup = new THREE.Group();
    shaftRotGroup.position.set(stackLen * 0.375 + endcapThick + 2.5, motorY, 0);
    root.add(shaftRotGroup);

    const shaftLen = 22.0;
    const shaftR = 2.5; // 5mm diameter

    // D-cut shaft: Cylinder + cut flat face
    const sG = trackGeom(geoms, new THREE.CylinderGeometry(shaftR, shaftR, shaftLen, 20));
    const shaftMesh = new THREE.Mesh(sG, mats.polishedSteel);
    shaftMesh.rotation.z = -Math.PI / 2;
    shaftMesh.position.x = shaftLen / 2;
    shaftRotGroup.add(shaftMesh);

    // Milled D-cut flat indicator
    const flatG = trackGeom(geoms, new THREE.BoxGeometry(shaftLen * 0.8, 0.8, shaftR * 1.8));
    const flat = new THREE.Mesh(flatG, mats.aluminumNat);
    flat.position.set(shaftLen * 0.55, shaftR * 0.75, 0);
    shaftRotGroup.add(flat);

    // Blue Anodized GT2 Timing Pulley (20T) attached to shaft
    const pulleyR = 6.5;
    const pulleyW = 7.0;
    const pulleyG = trackGeom(geoms, new THREE.CylinderGeometry(pulleyR, pulleyR, pulleyW, 20));
    const pulley = new THREE.Mesh(pulleyG, mats.anodizedBlue);
    pulley.rotation.z = -Math.PI / 2;
    pulley.position.x = shaftLen * 0.65;
    shaftRotGroup.add(pulley);

    // Dual set screws in pulley
    const ssG = trackGeom(geoms, new THREE.CylinderGeometry(1.2, 1.2, 1.0, 10));
    const ss1 = new THREE.Mesh(ssG, mats.darkSteel);
    ss1.position.set(shaftLen * 0.65, pulleyR + 0.2, 0);
    shaftRotGroup.add(ss1);

    // Red radial indicator line on pulley face for precise stepping visualization
    const indLineG = trackGeom(geoms, new THREE.BoxGeometry(0.5, pulleyR * 1.8, 1.2));
    const indLine = new THREE.Mesh(indLineG, mats.anodizedRed);
    indLine.position.set(shaftLen * 0.65 + pulleyW / 2 + 0.1, 0, 0);
    shaftRotGroup.add(indLine);

    // Dual Coil Phase Status LEDs on Top Casing of NEMA17 (Green for +, Red for -)
    const coilLeds = [];
    [-8.0, 8.0].forEach((zOff, coilIdx) => {
      const ledG = trackGeom(geoms, new THREE.CylinderGeometry(1.6, 1.6, 1.0, 14));
      const ledMat = new THREE.MeshStandardMaterial({
        color: 0x222222,
        emissive: 0x000000,
        emissiveIntensity: 0,
        roughness: 0.3
      });
      const ledMesh = new THREE.Mesh(ledG, ledMat);
      ledMesh.position.set(0, motorY + motorSize / 2 + 0.5, zOff);
      root.add(ledMesh);
      coilLeds.push({ mesh: ledMesh, mat: ledMat });
    });

    // Pin Local Positions:
    const pinLocalPos = pinZList.map(pz => new T.Vector3(-halfW, motorY * 0.5, pz));

    const getPinLocalPos = function (i) {
      if (pinLocalPos[i]) return pinLocalPos[i].clone();
      return new T.Vector3(0, 0, 0);
    };

    const getPinWorldPos = function (i) {
      return this.localToWorld(this.getPinLocalPos(i).clone());
    };

    const update = function (P_cur) {
      const st = P_cur.st || {};
      const angDeg = st.ang || 0;
      shaftRotGroup.rotation.x = angDeg * Math.PI / 180;

      // Update Coil Status LEDs (Phase A and Phase B microstepping visualization)
      const iA = st.iA || 0;
      const iB = st.iB || 0;
      if (coilLeds[0]) {
        const actA = Math.abs(iA) > 0.02;
        coilLeds[0].mat.color.setHex(actA ? (iA > 0 ? 0x22c55e : 0xef4444) : 0x222222);
        coilLeds[0].mat.emissive.setHex(actA ? (iA > 0 ? 0x22c55e : 0xef4444) : 0x000000);
        coilLeds[0].mat.emissiveIntensity = actA ? 3.0 : 0;
      }
      if (coilLeds[1]) {
        const actB = Math.abs(iB) > 0.02;
        coilLeds[1].mat.color.setHex(actB ? (iB > 0 ? 0x22c55e : 0xef4444) : 0x222222);
        coilLeds[1].mat.emissive.setHex(actB ? (iB > 0 ? 0x22c55e : 0xef4444) : 0x000000);
        coilLeds[1].mat.emissiveIntensity = actB ? 3.0 : 0;
      }
    };

    const dispose = function () {
      geoms.forEach(g => g.dispose && g.dispose());
      coilLeds.forEach(l => l.mat.dispose && l.mat.dispose());
    };

    root.userData = { update, getPinLocalPos, getPinWorldPos, dispose, type: P.type };
    root.update = update;
    root.getPinLocalPos = getPinLocalPos;
    root.getPinWorldPos = getPinWorldPos;
    root.dispose = dispose;

    return { group: root, update, getPinLocalPos, getPinWorldPos, dispose };
  }

  /* =====================================================================
     4. 28BYJ-48 5-TELLİ UNIPOLAR STEP MOTOR (step-28byj)
     Blue stamped metal cylinder body, mounting tabs with screw eyelets,
     blue plastic wire exit, 5 rainbow ribbon wires, 5mm brass flatted shaft
     ===================================================================== */
  function buildStep28BYJ(P, THREE) {
    const T = THREE || window.THREE;
    const mats = getSharedMaterials(T);
    const geoms = [];
    const root = new THREE.Group();

    // Footprint: w=90, h=85. Center: (45, 42.5) -> halfW=45, halfH=42.5
    const halfW = 45.0;
    const halfH = 42.5;

    const canR = 15.0; // 28mm diameter
    const canH = 19.0;
    const motorX = 10.0;
    const motorY = canH / 2;

    // Stamped Blue Metal Can Cylinder
    const canG = trackGeom(geoms, new THREE.CylinderGeometry(canR, canR, canH, 24));
    const canMesh = new THREE.Mesh(canG, mats.blueStampedMetal);
    canMesh.position.set(motorX, motorY, 0);
    root.add(canMesh);

    // Top and Bottom Stamped Mounting Tabs with Screw Eyelets
    const tabLen = 38.0;
    const tabThick = 1.2;
    const tabW = 8.0;
    const tabG = trackGeom(geoms, new THREE.BoxGeometry(tabW, tabThick, tabLen));
    const tabMesh = new THREE.Mesh(tabG, mats.blueStampedMetal);
    tabMesh.position.set(motorX, motorY, 0);
    root.add(tabMesh);

    // Screw eyelets at ends of tabs
    [-tabLen / 2 + 3.0, tabLen / 2 - 3.0].forEach(z => {
      const eyeHoleG = trackGeom(geoms, new THREE.CylinderGeometry(2.0, 2.0, tabThick * 1.2, 14));
      const eyeHole = new THREE.Mesh(eyeHoleG, mats.darkSteel);
      eyeHole.position.set(motorX, motorY, z);
      root.add(eyeHole);
    });

    // Front Offset Gearbox Dome (Output shaft is offset from motor center)
    const domeR = 7.5;
    const domeH = 5.0;
    const shaftOffsetX = motorX - 4.5;
    const domeG = trackGeom(geoms, new THREE.CylinderGeometry(domeR, domeR, domeH, 18));
    const dome = new THREE.Mesh(domeG, mats.blueStampedMetal);
    dome.position.set(shaftOffsetX, motorY + canH / 2 + domeH / 2, 0);
    root.add(dome);

    // Blue Plastic Wire Strain Relief Exit on Left Side
    const exitW = 10.0;
    const exitH = 8.0;
    const exitD = 12.0;
    const exitG = trackGeom(geoms, new THREE.BoxGeometry(exitW, exitH, exitD));
    const wireExit = new THREE.Mesh(exitG, mats.anodizedBlue);
    wireExit.position.set(motorX - canR - exitW / 2 + 2.0, motorY, 0);
    root.add(wireExit);

    // 5 Rainbow Ribbon Wires:
    // Pin 0 (Red VCC): z = -27.5
    // Pin 1 (Blue IN1): z = -12.5
    // Pin 2 (Pink IN2): z = +2.5
    // Pin 3 (Yellow IN3): z = +17.5
    // Pin 4 (Orange IN4): z = +32.5
    const pinZList = [-27.5, -12.5, 2.5, 17.5, 32.5];
    const wireColors = [mats.wireRed, mats.wireBlue, mats.wirePink, mats.wireYellow, mats.wireOrange];

    pinZList.forEach((pz, i) => {
      const startPos = {
        x: motorX - canR - exitW + 2.0,
        y: motorY,
        z: (i - 2.0) * 2.2
      };
      const endPos = {
        x: -halfW,
        y: motorY,
        z: pz
      };
      const wire = makeWireLead(T, wireColors[i], geoms, startPos, endPos, 3.0);
      root.add(wire);

      // Terminal pad at pin
      const padG = trackGeom(geoms, new THREE.BoxGeometry(2.5, 0.8, 2.5));
      const pad = new THREE.Mesh(padG, mats.solderSilver);
      pad.position.set(-halfW + 1.25, motorY, pz);
      root.add(pad);
    });

    // 4 Phase LED Indicators (Active coils illuminate green!)
    const leds = [];
    for (let i = 0; i < 4; i++) {
      const ledG = trackGeom(geoms, new THREE.SphereGeometry(1.2, 10, 8));
      const ledMat = new THREE.MeshStandardMaterial({
        color: 0x22c55e,
        emissive: 0x000000,
        roughness: 0.3
      });
      const ledMesh = new THREE.Mesh(ledG, ledMat);
      ledMesh.position.set(motorX - 5.0, motorY + canH / 2 + 1.0, -9.0 + i * 6.0);
      root.add(ledMesh);
      leds.push(ledMesh);
    }

    // ROTATING BRASS OUTPUT SHAFT (5mm Double-Flatted D-Shaft)
    const shaftRotGroup = new THREE.Group();
    shaftRotGroup.position.set(shaftOffsetX, motorY + canH / 2 + domeH, 0);
    root.add(shaftRotGroup);

    const shaftR = 2.5; // 5mm
    const shaftLen = 14.0;

    // Brass shaft
    const sG = trackGeom(geoms, new THREE.CylinderGeometry(shaftR, shaftR, shaftLen, 16));
    const shaft = new THREE.Mesh(sG, mats.brass);
    shaft.position.y = shaftLen / 2;
    shaftRotGroup.add(shaft);

    // Double-D flats
    [-1, 1].forEach(sign => {
      const flatG = trackGeom(geoms, new THREE.BoxGeometry(shaftR * 1.8, shaftLen * 0.7, 0.6));
      const flat = new THREE.Mesh(flatG, mats.brass);
      flat.position.set(0, shaftLen * 0.65, sign * shaftR * 0.85);
      shaftRotGroup.add(flat);
    });

    // Red pointer indicator disc to make tiny 1:64 steps clearly visible
    const ptrG = trackGeom(geoms, new THREE.BoxGeometry(2.0, 1.2, 14.0));
    const ptr = new THREE.Mesh(ptrG, mats.anodizedRed);
    ptr.position.set(0, shaftLen + 0.6, 4.0);
    shaftRotGroup.add(ptr);

    const pinLocalPos = pinZList.map(pz => new T.Vector3(-halfW, motorY, pz));

    const getPinLocalPos = function (i) {
      if (pinLocalPos[i]) return pinLocalPos[i].clone();
      return new T.Vector3(0, 0, 0);
    };

    const getPinWorldPos = function (i) {
      return this.localToWorld(this.getPinLocalPos(i).clone());
    };

    const update = function (P_cur) {
      const st = P_cur.st || {};
      const angDeg = st.ang || 0;
      shaftRotGroup.rotation.y = -angDeg * Math.PI / 180;

      // Phase LEDs activation
      const act = st.act || [0, 0, 0, 0];
      for (let i = 0; i < 4; i++) {
        if (leds[i]) {
          leds[i].material.emissive.setHex(act[i] ? 0x22c55e : 0x000000);
          leds[i].material.emissiveIntensity = act[i] ? 3.0 : 0.0;
        }
      }
    };

    const dispose = function () {
      geoms.forEach(g => g.dispose && g.dispose());
      leds.forEach(l => l.material.dispose && l.material.dispose());
    };

    root.userData = { update, getPinLocalPos, getPinWorldPos, dispose, type: P.type };
    root.update = update;
    root.getPinLocalPos = getPinLocalPos;
    root.getPinWorldPos = getPinWorldPos;
    root.dispose = dispose;

    return { group: root, update, getPinLocalPos, getPinWorldPos, dispose };
  }

  /* =====================================================================
     5. BLDC MOTOR & DRONE PERVANE (bldc-motor)
     Outrunner brushless drone motor: black/blue anodized aluminum rotor bell,
     cooling intake vents, internal copper stator windings, prop adapter hub,
     anodized spinner nut, and aerodynamic 3-blade drone propeller!
     ===================================================================== */
  function buildBLDCMotor(P, THREE) {
    const T = THREE || window.THREE;
    const mats = getSharedMaterials(T);
    const geoms = [];
    const root = new THREE.Group();

    // Footprint: w=90, h=85. Center: (45, 42.5) -> halfW=45, halfH=42.5
    const halfW = 45.0;
    const halfH = 42.5;

    const motorX = 10.0;
    const motorY = 0;

    // CNC Aluminum Stator Mounting Base (16/19mm screw pattern)
    const baseR = 15.0;
    const baseH = 4.0;
    const baseG = trackGeom(geoms, new THREE.CylinderGeometry(baseR, baseR * 1.1, baseH, 24));
    const baseMesh = new THREE.Mesh(baseG, mats.anodizedBlack);
    baseMesh.position.set(motorX, baseH / 2, 0);
    root.add(baseMesh);

    // 4 Base countersunk mounting holes
    for (let i = 0; i < 4; i++) {
      const a = (i * Math.PI) / 2;
      const holeG = trackGeom(geoms, new THREE.CylinderGeometry(1.6, 1.6, baseH * 1.1, 12));
      const hole = new THREE.Mesh(holeG, mats.darkSteel);
      hole.position.set(motorX + Math.cos(a) * 9.5, baseH / 2, Math.sin(a) * 9.5);
      root.add(hole);
    }

    // Three Silicone Phase Lead Wires: Yellow U, Red V, Black W
    // Pin 0 (U): z = -17.5, Pin 1 (V): z = +2.5, Pin 2 (W): z = +22.5
    const pinZList = [-17.5, 2.5, 22.5];
    const wireColors = [mats.wireYellow, mats.wireRed, mats.wireBlack];

    pinZList.forEach((pz, idx) => {
      const startPos = {
        x: motorX - baseR * 0.7,
        y: baseH * 0.6,
        z: (idx - 1) * 3.5
      };
      const endPos = {
        x: -halfW,
        y: baseH * 0.6,
        z: pz
      };
      const wire = makeWireLead(T, wireColors[idx], geoms, startPos, endPos, 2.5);
      root.add(wire);

      // Gold-plated bullet connector / terminal lug
      const bulletG = trackGeom(geoms, new THREE.CylinderGeometry(1.8, 1.8, 4.0, 14));
      const bullet = new THREE.Mesh(bulletG, mats.brass);
      bullet.rotation.z = Math.PI / 2;
      bullet.position.set(-halfW + 2.0, baseH * 0.6, pz);
      root.add(bullet);
    });

    // 12-Pole Internal Stator Wire Coils (Gleaming Enameled Copper)
    const statorR = 10.5;
    const statorH = 10.0;
    const statorY = baseH + statorH / 2;
    for (let i = 0; i < 12; i++) {
      const angle = (i / 12) * Math.PI * 2;
      const coilG = trackGeom(geoms, new THREE.BoxGeometry(3.0, statorH * 0.85, 3.5));
      const coil = new THREE.Mesh(coilG, mats.copperCoil);
      coil.position.set(motorX + Math.cos(angle) * (statorR * 0.75), statorY, Math.sin(angle) * (statorR * 0.75));
      coil.rotation.y = -angle;
      root.add(coil);
    }

    // ROTATING ROTOR BELL & 3-BLADE DRONE PROPELLER
    const rotorPropGroup = new THREE.Group();
    rotorPropGroup.position.set(motorX, baseH, 0);
    root.add(rotorPropGroup);

    // Anodized Aluminum Outer Rotor Bell (Outrunner Bell)
    const bellR = 14.0;
    const bellH = 13.0;
    const bellG = trackGeom(geoms, new THREE.CylinderGeometry(bellR, bellR, bellH, 28, 1, true));
    const bell = new THREE.Mesh(bellG, mats.anodizedBlue);
    bell.position.y = bellH / 2;
    rotorPropGroup.add(bell);

    // Top face of rotor bell with 6 cooling air scoop vents
    const topCapG = trackGeom(geoms, new THREE.CylinderGeometry(bellR, bellR, 2.5, 28));
    const topCap = new THREE.Mesh(topCapG, mats.anodizedBlack);
    topCap.position.y = bellH + 1.25;
    rotorPropGroup.add(topCap);

    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      const ventG = trackGeom(geoms, new THREE.BoxGeometry(2.5, 3.0, 5.0));
      const vent = new THREE.Mesh(ventG, mats.darkSteel);
      vent.position.set(Math.cos(a) * (bellR * 0.6), bellH + 1.25, Math.sin(a) * (bellR * 0.6));
      vent.rotation.y = -a;
      rotorPropGroup.add(vent);
    }

    // M5 Threaded Propeller Shaft Adapter
    const propShaftH = 14.0;
    const propShaftR = 2.5; // M5
    const psG = trackGeom(geoms, new THREE.CylinderGeometry(propShaftR, propShaftR, propShaftH, 16));
    const propShaft = new THREE.Mesh(psG, mats.aluminumNat);
    propShaft.position.y = bellH + 2.5 + propShaftH / 2;
    rotorPropGroup.add(propShaft);

    // 3-BLADE AERODYNAMIC DRONE PROPELLER
    const propHubY = bellH + 2.5 + 4.0;
    const propHubR = 6.0;
    const propHubH = 4.5;
    const propHubG = trackGeom(geoms, new THREE.CylinderGeometry(propHubR, propHubR, propHubH, 20));
    const propHub = new THREE.Mesh(propHubG, mats.propBlue);
    propHub.position.y = propHubY;
    rotorPropGroup.add(propHub);

    // 3 Aerodynamic Twisted Airfoil Blades (120° apart)
    const bladeLen = 32.0;
    for (let b = 0; b < 3; b++) {
      const bAngle = (b / 3) * Math.PI * 2;
      const bladeGroup = new THREE.Group();
      bladeGroup.position.set(0, propHubY, 0);
      bladeGroup.rotation.y = bAngle;

      // Swept, tapered, twisted blade
      const bG = trackGeom(geoms, new THREE.BoxGeometry(bladeLen, 1.2, 5.5));
      const blade = new THREE.Mesh(bG, mats.propBlue);
      blade.position.x = bladeLen / 2 + propHubR * 0.8;
      // Aerodynamic pitch angle
      blade.rotation.x = 0.28;
      blade.rotation.z = -0.05;
      bladeGroup.add(blade);

      // Curved winglet tip
      const tipG = trackGeom(geoms, new THREE.BoxGeometry(4.0, 3.2, 3.5));
      const tip = new THREE.Mesh(tipG, mats.propBlue);
      tip.position.set(bladeLen + propHubR * 0.8, 1.0, 0);
      tip.rotation.z = 0.4;
      bladeGroup.add(tip);

      rotorPropGroup.add(bladeGroup);
    }

    // Anodized Red Aluminum Bullet Spinner Nut
    const nutH = 7.0;
    const nutG = trackGeom(geoms, new THREE.ConeGeometry(propHubR * 0.85, nutH, 18));
    const nut = new THREE.Mesh(nutG, mats.anodizedRed);
    nut.position.y = propHubY + propHubH / 2 + nutH / 2;
    rotorPropGroup.add(nut);

    const pinLocalPos = pinZList.map(pz => new T.Vector3(-halfW, baseH * 0.6, pz));

    const getPinLocalPos = function (i) {
      if (pinLocalPos[i]) return pinLocalPos[i].clone();
      return new T.Vector3(0, 0, 0);
    };

    const getPinWorldPos = function (i) {
      return this.localToWorld(this.getPinLocalPos(i).clone());
    };

    const update = function (P_cur, dt) {
      const st = P_cur.st || {};
      let angRad = 0;
      if (st.ang != null) {
        angRad = st.ang * Math.PI / 180;
      } else if (st.rpm != null) {
        root.userData.accumAngle = (root.userData.accumAngle || 0) + (st.rpm * 2 * Math.PI / 60) * (dt || 0.016);
        angRad = root.userData.accumAngle;
      } else if (st.throttle != null && st.throttle > 0) {
        const rpm = (st.throttle / 100) * 12500;
        root.userData.accumAngle = (root.userData.accumAngle || 0) + (rpm * 2 * Math.PI / 60) * (dt || 0.016);
        angRad = root.userData.accumAngle;
      } else if (st.w != null) {
        root.userData.accumAngle = (root.userData.accumAngle || 0) + st.w * (dt || 0.016);
        angRad = root.userData.accumAngle;
      }
      rotorPropGroup.rotation.y = angRad;
    };

    const dispose = function () {
      geoms.forEach(g => g.dispose && g.dispose());
    };

    root.userData = { update, getPinLocalPos, getPinWorldPos, dispose, type: P.type };
    root.update = update;
    root.getPinLocalPos = getPinLocalPos;
    root.getPinWorldPos = getPinWorldPos;
    root.dispose = dispose;

    return { group: root, update, getPinLocalPos, getPinWorldPos, dispose };
  }

  /* =====================================================================
     6. ESC ELECTRONIC SPEED CONTROLLER (bldc-esc)
     Heatshrink-wrapped blue module, aluminum cooling plate, capacitor filter cans,
     power input wires, twisted servo signal lead, and 3-phase motor wires
     ===================================================================== */
  function buildBLDCESC(P, THREE) {
    const T = THREE || window.THREE;
    const mats = getSharedMaterials(T);
    const geoms = [];
    const root = new THREE.Group();

    // Footprint: w=100, h=90. Center: (50, 45) -> halfW=50, halfH=45
    const halfW = 50.0;
    const halfH = 45.0;

    const escW = 46.0;
    const escH = 8.0;
    const escD = 26.0;
    const escX = -4.0;
    const escY = escH / 2;

    // Main Heatshrink-Wrapped Body (Blue textured sleeve)
    const bodyG = trackGeom(geoms, new THREE.BoxGeometry(escW, escH, escD));
    const body = new THREE.Mesh(bodyG, mats.heatshrinkBlue);
    body.position.set(escX, escY, 0);
    root.add(body);

    // Aluminum Flat Plate Heatsink visible under heatshrink
    const hsG = trackGeom(geoms, new THREE.BoxGeometry(escW * 0.8, 1.2, escD * 0.85));
    const hs = new THREE.Mesh(hsG, mats.aluminumNat);
    hs.position.set(escX, escH + 0.6, 0);
    root.add(hs);

    // Product Silkscreen Label
    const labelG = trackGeom(geoms, new THREE.BoxGeometry(escW * 0.65, 0.2, escD * 0.5));
    const label = new THREE.Mesh(labelG, mats.darkSteel);
    label.position.set(escX, escH + 1.3, 0);
    root.add(label);

    // Dual Low-ESR Electrolytic Filter Capacitor Cans
    [-6.0, 6.0].forEach(z => {
      const cap = makeCapacitor(T, mats, geoms, 4.0, 11.0);
      cap.rotation.z = Math.PI / 2;
      cap.position.set(escX - escW / 2 - 5.5, escY, z);
      root.add(cap);
    });

    // Input Wiring: Pin 0 (GND Siyah): z = -20, Pin 1 (+V Kırmızı): z = 0, Pin 2 (S Beyaz): z = +20
    const inWireY = escY;
    const inWireStartX = escX - escW / 2 - 10.0;

    // 14AWG Thick Battery Power Wires
    const wireGnd = makeWireLead(T, mats.wireBlack, geoms,
      { x: inWireStartX, y: inWireY, z: -8.0 },
      { x: -halfW, y: inWireY, z: -20.0 }, 2.5);
    root.add(wireGnd);

    const wireVcc = makeWireLead(T, mats.wireRed, geoms,
      { x: inWireStartX, y: inWireY, z: 0 },
      { x: -halfW, y: inWireY, z: 0 }, 2.0);
    root.add(wireVcc);

    // 3-Wire Twisted Servo Signal Cable (White Signal, Red 5V, Black GND)
    const wireSig = makeWireLead(T, mats.wireWhite, geoms,
      { x: inWireStartX, y: inWireY, z: 8.0 },
      { x: -halfW, y: inWireY, z: 20.0 }, 3.0);
    root.add(wireSig);

    // Input Connection Terminal Gold Pins
    [-20.0, 0, 20.0].forEach((z, i) => {
      const pinG = trackGeom(geoms, new THREE.CylinderGeometry(1.6, 1.6, 3.5, 12));
      const pinMat = i === 1 ? mats.brass : mats.solderSilver;
      const pinMesh = new THREE.Mesh(pinG, pinMat);
      pinMesh.rotation.z = Math.PI / 2;
      pinMesh.position.set(-halfW + 1.75, inWireY, z);
      root.add(pinMesh);
    });

    // 3 Output Phase Wires to Motor (Right edge)
    [-8.0, 0, 8.0].forEach((z, i) => {
      const outColors = [mats.wireBlue, mats.wireYellow, mats.wireBlack];
      const wireOut = makeWireLead(T, outColors[i], geoms,
        { x: escX + escW / 2, y: escY, z: z * 0.7 },
        { x: escX + escW / 2 + 18.0, y: escY, z: z }, 2.0);
      root.add(wireOut);
    });

    // Activity Status LED
    const ledG = trackGeom(geoms, new THREE.SphereGeometry(1.2, 10, 8));
    const ledMat = new THREE.MeshStandardMaterial({
      color: 0x22c55e,
      emissive: 0x000000,
      roughness: 0.3
    });
    const statusLed = new THREE.Mesh(ledG, ledMat);
    statusLed.position.set(escX + escW * 0.3, escH + 1.2, escD * 0.3);
    root.add(statusLed);

    const pinLocalPos = [
      new T.Vector3(-halfW, inWireY, -20.0), // Pin 0: GND
      new T.Vector3(-halfW, inWireY, 0),     // Pin 1: +V
      new T.Vector3(-halfW, inWireY, 20.0)   // Pin 2: S (PWM)
    ];

    const getPinLocalPos = function (i) {
      if (pinLocalPos[i]) return pinLocalPos[i].clone();
      return new T.Vector3(0, 0, 0);
    };

    const update = function (P_cur) {
      const st = P_cur.st || {};
      const thr = st.throttle || 0;
      if (statusLed) {
        statusLed.material.emissive.setHex(thr > 0 ? 0x22c55e : 0xef4444);
      }
    };

    const dispose = function () {
      geoms.forEach(g => g.dispose && g.dispose());
      if (statusLed) statusLed.material.dispose();
    };

    root.userData = { update, getPinLocalPos, dispose, type: P.type };
    root.update = update;
    root.getPinLocalPos = getPinLocalPos;
    root.dispose = dispose;

    return { group: root, update, getPinLocalPos, dispose };
  }

  /* =====================================================================
     7. SERVO MOTOR (servo - SG90 & MG995 / MG996R)
     SG90: Iconic translucent blue polycarbonate casing (MeshPhysicalMaterial transmission),
           visible core motor cylinder, internal multi-stage white nylon gear train,
           potentiometer, 3-wire ribbon cable (Brown=GND, Red=+5V, Orange=Signal),
           white nylon horn arm with linkage holes and center Phillips screw.
     MG995 / MG996R: Heavy-duty 3-piece matte black casing with CNC aluminum
           cooling heatsink band, brass/steel metal output spline, 4 corner casing
           assembly screws, and 4 black rubber vibration dampeners with brass eyelets.
     Dynamic rotation: Horn smoothly tracks simulation angle (P.st.ang).
     ===================================================================== */
  function buildServo(P, THREE) {
    const T = THREE || window.THREE;
    const mats = getSharedMaterials(T);
    const geoms = [];
    const root = new THREE.Group();

    const isMG = (P.p && (P.p.t === 'mg996' || P.p.t === 'mg995')) ||
                 P.type === 'mg995' || P.type === 'mg996' || P.type === 'mg996r';

    // Footprint: w=80, h=60. Center: (40, 30) -> halfW=40, halfH=30
    const halfW = 40.0;
    const halfH = 30.0;

    const caseW = isMG ? 40.0 : 23.0;
    const caseH = isMG ? 36.5 : 22.5;
    const caseD = isMG ? 20.0 : 12.2;
    const caseX = 4.0;
    const caseY = caseH / 2;

    const caseMat = isMG ? mats.darkPlastic : mats.translucentBlueSG90;

    // Main Servo Box Body
    const bodyG = trackGeom(geoms, new THREE.BoxGeometry(caseW, caseH, caseD));
    const body = new THREE.Mesh(bodyG, caseMat);
    body.position.set(caseX, caseY, 0);
    body.castShadow = true;
    body.receiveShadow = true;
    root.add(body);

    if (isMG) {
      // MG995 / MG996R: Modular 3-Piece Casing with CNC Aluminum Ribbed Heatsink Band
      const aluBandH = caseH * 0.32;
      const aluMidG = trackGeom(geoms, new THREE.BoxGeometry(caseW * 1.015, aluBandH, caseD * 1.015));
      const aluMid = new THREE.Mesh(aluMidG, mats.aluminumNat);
      aluMid.position.set(caseX, caseY, 0);
      aluMid.castShadow = true;
      root.add(aluMid);

      // Horizontal CNC cooling heatsink fins/ribs in aluminum band
      [-aluBandH * 0.28, 0, aluBandH * 0.28].forEach(fy => {
        const finG = trackGeom(geoms, new THREE.BoxGeometry(caseW * 1.035, 1.0, caseD * 1.035));
        const fin = new THREE.Mesh(finG, mats.aluminumNat);
        fin.position.set(caseX, caseY + fy, 0);
        root.add(fin);
      });

      // 4 Long Corner Casing Assembly Screws (holding top & bottom covers)
      [[-caseW / 2 + 2.5, -caseD / 2 + 2.5],
       [caseW / 2 - 2.5, -caseD / 2 + 2.5],
       [-caseW / 2 + 2.5, caseD / 2 - 2.5],
       [caseW / 2 - 2.5, caseD / 2 - 2.5]].forEach(([cx, cz]) => {
        const cScrew = makeScrewMesh(T, mats, geoms, 1.2, 0.6);
        cScrew.position.set(caseX + cx, caseH + 0.3, cz);
        root.add(cScrew);
      });

      // Side Mounting Flanges with 4 Rubber Dampeners & Brass Eyelets (Kauçuk Montaj Takozları)
      const tabExtW = 54.0;
      const tabThick = 2.8;
      const tabG = trackGeom(geoms, new THREE.BoxGeometry(tabExtW, tabThick, caseD * 0.95));
      const tabMesh = new THREE.Mesh(tabG, mats.darkPlastic);
      tabMesh.position.set(caseX, caseH * 0.68, 0);
      tabMesh.castShadow = true;
      root.add(tabMesh);

      // 4 Rubber Vibration Dampeners (Takozlar) with Brass Eyelets
      [[-tabExtW / 2 + 4.0, -caseD * 0.28],
       [-tabExtW / 2 + 4.0,  caseD * 0.28],
       [ tabExtW / 2 - 4.0, -caseD * 0.28],
       [ tabExtW / 2 - 4.0,  caseD * 0.28]].forEach(([rx, rz]) => {
        // Rubber grommet
        const grommetG = trackGeom(geoms, new THREE.CylinderGeometry(2.4, 2.4, tabThick * 1.35, 12));
        const grommet = new THREE.Mesh(grommetG, mats.darkRubber);
        grommet.position.set(caseX + rx, caseH * 0.68, rz);
        root.add(grommet);

        // Center brass eyelet bushing
        const eyeletG = trackGeom(geoms, new THREE.CylinderGeometry(1.4, 1.4, tabThick * 1.5, 12));
        const eyelet = new THREE.Mesh(eyeletG, mats.brass);
        eyelet.position.set(caseX + rx, caseH * 0.68, rz);
        root.add(eyelet);
      });

      // Foil Label Sticker on Side Face
      if (typeof document !== 'undefined') {
        const c = document.createElement('canvas');
        c.width = 256; c.height = 64;
        const ctx = c.getContext('2d');
        if (ctx) {
          ctx.fillStyle = '#0f1114';
          ctx.fillRect(0, 0, 256, 64);
          ctx.fillStyle = '#e6af2e';
          ctx.font = 'bold 24px sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('MG996R DIGI HI-TORQUE', 128, 28);
          ctx.fillStyle = '#c0c8d4';
          ctx.font = 'bold 18px monospace';
          ctx.fillText('METAL GEAR SERVO', 128, 52);
          const tex = new T.CanvasTexture(c);
          const lblMat = new T.MeshStandardMaterial({ map: tex, roughness: 0.35, metalness: 0.6 });
          const lblG = trackGeom(geoms, new THREE.PlaneGeometry(caseW * 0.75, caseH * 0.25));
          const lblMesh = new THREE.Mesh(lblG, lblMat);
          lblMesh.position.set(caseX, caseH * 0.32, caseD / 2 + 0.08);
          root.add(lblMesh);
        }
      }

    } else {
      // SG90: Translucent Blue Polycarbonate with Visible Internal Mechanics!
      // 1. Internal Mini Core DC Motor (Shiny Metallic Cylinder)
      const motorDia = 8.5;
      const motorH = 12.0;
      const motorG = trackGeom(geoms, new THREE.CylinderGeometry(motorDia / 2, motorDia / 2, motorH, 16));
      const motorMesh = new THREE.Mesh(motorG, mats.metalCyl || mats.aluminumNat);
      motorMesh.position.set(caseX - 4.5, motorH / 2 + 2.5, 0);
      root.add(motorMesh);

      // Motor top bearing collar & steel motor shaft
      const shaftG = trackGeom(geoms, new THREE.CylinderGeometry(0.8, 0.8, 4.0, 10));
      const shaftMesh = new THREE.Mesh(shaftG, mats.darkSteel);
      shaftMesh.position.set(caseX - 4.5, motorH + 4.0, 0);
      root.add(shaftMesh);

      // Brass Motor Pinion Gear
      const pinionG = trackGeom(geoms, new THREE.CylinderGeometry(1.6, 1.6, 2.5, 12));
      const pinion = new THREE.Mesh(pinionG, mats.brass);
      pinion.position.set(caseX - 4.5, motorH + 4.5, 0);
      root.add(pinion);

      // 2. Visible Internal Reduction Gear Train (White Nylon Gears)
      // Intermediate gear 1 (stepped compound spur gear on steel axle)
      const gear1G = trackGeom(geoms, new THREE.CylinderGeometry(3.8, 3.8, 2.2, 16));
      const gear1 = new THREE.Mesh(gear1G, mats.gearWhite);
      gear1.position.set(caseX - 1.0, caseH * 0.72, 0);
      root.add(gear1);

      const pin1G = trackGeom(geoms, new THREE.CylinderGeometry(0.5, 0.5, 6.0, 8));
      const pin1 = new THREE.Mesh(pin1G, mats.darkSteel);
      pin1.position.set(caseX - 1.0, caseH * 0.72, 0);
      root.add(pin1);

      // Intermediate gear 2 (meshing with output gear)
      const gear2G = trackGeom(geoms, new THREE.CylinderGeometry(4.4, 4.4, 2.0, 16));
      const gear2 = new THREE.Mesh(gear2G, mats.gearWhite);
      gear2.position.set(caseX + 2.5, caseH * 0.76, 0);
      root.add(gear2);

      // 3. Internal Feedback Potentiometer Cylinder below output gear
      const potG = trackGeom(geoms, new THREE.CylinderGeometry(3.6, 3.6, 5.0, 14));
      const pot = new THREE.Mesh(potG, mats.brass);
      pot.position.set(caseX + 4.8, 4.5, 0);
      root.add(pot);

      // 4. Internal Micro Control PCB at Bottom
      const pcbG = trackGeom(geoms, new THREE.BoxGeometry(caseW * 0.85, 1.2, caseD * 0.85));
      const pcb = new THREE.Mesh(pcbG, mats.pcbGreen || mats.darkPlastic);
      pcb.position.set(caseX, 1.2, 0);
      root.add(pcb);

      // SG90 Side Mounting Tabs with Open Screw Slots
      const tabExtW = 33.0;
      const tabThick = 2.2;
      const tabG = trackGeom(geoms, new THREE.BoxGeometry(tabExtW, tabThick, caseD * 0.9));
      const tabMesh = new THREE.Mesh(tabG, mats.translucentBlueSG90);
      tabMesh.position.set(caseX, caseH * 0.65, 0);
      tabMesh.castShadow = true;
      root.add(tabMesh);

      // Open mounting slots in tabs
      [-tabExtW / 2 + 2.5, tabExtW / 2 - 2.5].forEach(x => {
        const slotG = trackGeom(geoms, new THREE.CylinderGeometry(1.5, 1.5, tabThick * 1.3, 10));
        const slot = new THREE.Mesh(slotG, mats.darkSteel);
        slot.position.set(caseX + x, caseH * 0.65, 0);
        root.add(slot);
      });

      // Side Branding Label ("Tower Pro SG90")
      if (typeof document !== 'undefined') {
        const c = document.createElement('canvas');
        c.width = 256; c.height = 64;
        const ctx = c.getContext('2d');
        if (ctx) {
          ctx.fillStyle = '#1052a0'; // Deep blue label backing
          ctx.fillRect(0, 0, 256, 64);
          ctx.fillStyle = '#ffffff';
          ctx.font = 'bold 22px sans-serif';
          ctx.textAlign = 'center';
          ctx.fillText('Tower Pro SG90', 128, 28);
          ctx.fillStyle = '#ffd13b';
          ctx.font = 'bold 18px monospace';
          ctx.fillText('Micro Servo 9g', 128, 50);
          const tex = new T.CanvasTexture(c);
          const lblMat = new T.MeshStandardMaterial({ map: tex, roughness: 0.4 });
          const lblG = trackGeom(geoms, new THREE.PlaneGeometry(caseW * 0.78, caseH * 0.28));
          const lblMesh = new THREE.Mesh(lblG, lblMat);
          lblMesh.position.set(caseX, caseH * 0.35, caseD / 2 + 0.08);
          root.add(lblMesh);
        }
      }
    }

    // Top Gear Turret Housing
    const turretR = isMG ? 8.8 : 5.8;
    const turretH = isMG ? 6.5 : 4.5;
    const turretX = caseX + (isMG ? 6.5 : 4.8);
    const turretG = trackGeom(geoms, new THREE.CylinderGeometry(turretR, turretR * 1.05, turretH, 24));
    const turret = new THREE.Mesh(turretG, caseMat);
    turret.position.set(turretX, caseH + turretH / 2, 0);
    turret.castShadow = true;
    root.add(turret);

    // Cable Exit Strain Relief Boot on Side
    const bootG = trackGeom(geoms, new THREE.BoxGeometry(2.5, 3.5, 4.5));
    const boot = new THREE.Mesh(bootG, mats.darkPlastic);
    boot.position.set(caseX - caseW / 2 - 1.0, caseH * 0.25, 0);
    root.add(boot);

    // 3-Wire Ribbon Cable (Brown GND, Red +5V, Orange Signal)
    const wireStartY = caseH * 0.25;
    const wireStartX = caseX - caseW / 2;
    const pinZList = [-10.0, 0, 10.0];
    const wireMats = [mats.wireBrown, mats.wireRed, mats.wireOrange];

    pinZList.forEach((pz, i) => {
      const wire = makeWireLead(T, wireMats[i], geoms,
        { x: wireStartX, y: wireStartY, z: (i - 1) * 2.2 },
        { x: -halfW, y: wireStartY, z: pz }, 2.5);
      root.add(wire);

      // Terminal pin
      const pMeshG = trackGeom(geoms, new THREE.BoxGeometry(2.0, 0.8, 2.0));
      const pMesh = new THREE.Mesh(pMeshG, mats.solderSilver);
      pMesh.position.set(-halfW + 1.0, wireStartY, pz);
      root.add(pMesh);
    });

    // ROTATING SERVO HORN ASSEMBLY (Dönüş Açısına Göre Dinamik Dönen Kol)
    const hornRotGroup = new THREE.Group();
    hornRotGroup.position.set(turretX, caseH + turretH, 0);
    root.add(hornRotGroup);

    // Output Spline Gear (Brass on MG996R, White Nylon on SG90)
    const splineR = isMG ? 3.2 : 2.2;
    const splineH = 2.8;
    const splineG = trackGeom(geoms, new THREE.CylinderGeometry(splineR, splineR, splineH, 20));
    const spline = new THREE.Mesh(splineG, isMG ? mats.brass : mats.gearWhite);
    spline.position.y = splineH / 2;
    spline.castShadow = true;
    hornRotGroup.add(spline);

    // Molded White Nylon Servo Horn Arm (Servo Boynuzu)
    const hornArmLen = isMG ? 26.0 : 18.0;
    const hornHubR = isMG ? 5.2 : 3.8;
    const hornThick = 2.2;

    // Hub
    const hHubG = trackGeom(geoms, new THREE.CylinderGeometry(hornHubR, hornHubR, hornThick, 20));
    const hHub = new THREE.Mesh(hHubG, mats.gearWhite);
    hHub.position.y = splineH + hornThick / 2;
    hHub.castShadow = true;
    hornRotGroup.add(hHub);

    // Tapered single arm with reinforced ribs
    const armG = trackGeom(geoms, new THREE.BoxGeometry(hornArmLen, hornThick, 3.8));
    const arm = new THREE.Mesh(armG, mats.gearWhite);
    arm.position.set(hornArmLen / 2 - 1.0, splineH + hornThick / 2, 0);
    arm.castShadow = true;
    hornRotGroup.add(arm);

    // Multiple linkage holes along horn arm for pushrods
    for (let hx = 6.0; hx < hornArmLen; hx += 3.5) {
      const hG = trackGeom(geoms, new THREE.CylinderGeometry(0.75, 0.75, hornThick * 1.15, 10));
      const hMesh = new THREE.Mesh(hG, mats.darkSteel);
      hMesh.position.set(hx, splineH + hornThick / 2, 0);
      hornRotGroup.add(hMesh);
    }

    // Center Phillips Screw securing horn to spline
    const screw = makeScrewMesh(T, mats, geoms, 1.6, 0.9);
    screw.position.set(0, splineH + hornThick + 0.35, 0);
    hornRotGroup.add(screw);

    const pinLocalPos = pinZList.map(pz => new T.Vector3(-halfW, wireStartY, pz));

    const getPinLocalPos = function (i) {
      if (pinLocalPos[i]) return pinLocalPos[i].clone();
      return new T.Vector3(0, 0, 0);
    };

    const getPinWorldPos = function (i) {
      return this.localToWorld(this.getPinLocalPos(i).clone());
    };

    // Dinamik Dönüş Açısı Güncellemesi (0..180° arası simülasyon açısı)
    const update = function (P_cur) {
      const st = P_cur.st || {};
      const angDeg = (st.ang != null) ? st.ang : 90;
      // 0..180 degrees with 90° neutral
      hornRotGroup.rotation.y = -(angDeg - 90) * Math.PI / 180;
    };

    const dispose = function () {
      geoms.forEach(g => g.dispose && g.dispose());
    };

    root.userData = { update, getPinLocalPos, getPinWorldPos, dispose, type: P.type };
    root.update = update;
    root.getPinLocalPos = getPinLocalPos;
    root.getPinWorldPos = getPinWorldPos;
    root.dispose = dispose;

    return { group: root, update, getPinLocalPos, getPinWorldPos, dispose };
  }

  /* =====================================================================
     8. 360° SÜREKLİ DÖNEN SERVO (servo-360)
     Continuous rotation servo with circular drive wheel / round horn
     ===================================================================== */
  function buildServo360(P, THREE) {
    const T = THREE || window.THREE;
    const mats = getSharedMaterials(T);
    const geoms = [];
    const root = new THREE.Group();

    const halfW = 40.0;
    const halfH = 30.0;

    const caseW = 24.0;
    const caseH = 23.0;
    const caseD = 12.5;
    const caseX = 5.0;
    const caseY = caseH / 2;

    // Dark grey/black servo case
    const bodyG = trackGeom(geoms, new THREE.BoxGeometry(caseW, caseH, caseD));
    const body = new THREE.Mesh(bodyG, mats.darkPlastic);
    body.position.set(caseX, caseY, 0);
    root.add(body);

    // 360° branding label
    const labelG = trackGeom(geoms, new THREE.BoxGeometry(caseW * 0.8, caseH * 0.4, 0.2));
    const label = new THREE.Mesh(labelG, mats.gearWhite);
    label.position.set(caseX, caseY, caseD / 2 + 0.1);
    root.add(label);

    // Side mounting tabs
    const tabG = trackGeom(geoms, new THREE.BoxGeometry(34.0, 2.5, caseD * 0.9));
    const tabMesh = new THREE.Mesh(tabG, mats.darkPlastic);
    tabMesh.position.set(caseX, caseH * 0.65, 0);
    root.add(tabMesh);

    // Gear Turret
    const turretR = 6.0;
    const turretH = 4.5;
    const turretX = caseX + 5.0;
    const turretG = trackGeom(geoms, new THREE.CylinderGeometry(turretR, turretR, turretH, 20));
    const turret = new THREE.Mesh(turretG, mats.darkPlastic);
    turret.position.set(turretX, caseH + turretH / 2, 0);
    root.add(turret);

    // 3-Wire Ribbon Cable
    const wireStartY = caseH * 0.25;
    const wireStartX = caseX - caseW / 2;
    const pinZList = [-10.0, 0, 10.0];
    const wireMats = [mats.wireBrown, mats.wireRed, mats.wireOrange];

    pinZList.forEach((pz, i) => {
      const wire = makeWireLead(T, wireMats[i], geoms,
        { x: wireStartX, y: wireStartY, z: (i - 1) * 2.2 },
        { x: -halfW, y: wireStartY, z: pz }, 2.5);
      root.add(wire);

      const pMeshG = trackGeom(geoms, new THREE.BoxGeometry(2.0, 0.8, 2.0));
      const pMesh = new THREE.Mesh(pMeshG, mats.solderSilver);
      pMesh.position.set(-halfW + 1.0, wireStartY, pz);
      root.add(pMesh);
    });

    // CONTINUOUS ROTATION ROUND WHEEL HORN
    const wheelRotGroup = new THREE.Group();
    wheelRotGroup.position.set(turretX, caseH + turretH, 0);
    root.add(wheelRotGroup);

    const wheelR = 14.0;
    const wheelThick = 2.2;
    const wheelG = trackGeom(geoms, new THREE.CylinderGeometry(wheelR, wheelR, wheelThick, 24));
    const wheelMesh = new THREE.Mesh(wheelG, mats.gearWhite);
    wheelMesh.position.y = wheelThick / 2;
    wheelRotGroup.add(wheelMesh);

    // Outer O-ring / Rubber traction band
    const ringG = trackGeom(geoms, new THREE.TorusGeometry(wheelR, 1.2, 8, 24));
    const ring = new THREE.Mesh(ringG, mats.rubberTire);
    ring.rotation.x = Math.PI / 2;
    ring.position.y = wheelThick / 2;
    wheelRotGroup.add(ring);

    // Cross pattern rotation indicators
    const crossG = trackGeom(geoms, new THREE.BoxGeometry(wheelR * 1.7, 0.6, 2.2));
    const cross1 = new THREE.Mesh(crossG, mats.anodizedRed);
    cross1.position.y = wheelThick + 0.3;
    wheelRotGroup.add(cross1);

    const cross2 = new THREE.Mesh(crossG, mats.anodizedRed);
    cross2.rotation.y = Math.PI / 2;
    cross2.position.y = wheelThick + 0.3;
    wheelRotGroup.add(cross2);

    // Center screw
    const screw = makeScrewMesh(T, mats, geoms, 1.6, 0.8);
    screw.position.set(0, wheelThick + 0.6, 0);
    wheelRotGroup.add(screw);

    const pinLocalPos = pinZList.map(pz => new T.Vector3(-halfW, wireStartY, pz));

    const getPinLocalPos = function (i) {
      if (pinLocalPos[i]) return pinLocalPos[i].clone();
      return new T.Vector3(0, 0, 0);
    };

    const update = function (P_cur, dt) {
      const st = P_cur.st || {};
      let angRad = 0;
      if (st.ang != null) {
        angRad = st.ang * Math.PI / 180;
      } else if (st.rpm != null) {
        root.userData.accumAngle = (root.userData.accumAngle || 0) + (st.rpm * 2 * Math.PI / 60) * (dt || 0.016);
        angRad = root.userData.accumAngle;
      }
      wheelRotGroup.rotation.y = -angRad;
    };

    const dispose = function () {
      geoms.forEach(g => g.dispose && g.dispose());
    };

    root.userData = { update, getPinLocalPos, dispose, type: P.type };
    root.update = update;
    root.getPinLocalPos = getPinLocalPos;
    root.dispose = dispose;

    return { group: root, update, getPinLocalPos, dispose };
  }

  /* =====================================================================
     9. SOLENOID / ELEKTROMIKNATIS (solenoid)
     U-frame stamped steel yoke, gleaming copper wire coil winding,
     sliding steel plunger rod, and helical return spring!
     ===================================================================== */
  function buildSolenoid(P, THREE) {
    const T = THREE || window.THREE;
    const mats = getSharedMaterials(T);
    const geoms = [];
    const root = new THREE.Group();

    // Footprint: w=80, h=40. Center: (40, 20) -> halfW=40, halfH=20
    const halfW = 40.0;
    const halfH = 20.0;

    const frameW = 34.0;
    const frameH = 18.0;
    const frameD = 18.0;
    const frameX = 4.0;
    const frameY = frameH / 2;

    // Stamped U-shaped Steel Frame
    const baseG = trackGeom(geoms, new THREE.BoxGeometry(frameW, 2.0, frameD));
    const baseMesh = new THREE.Mesh(baseG, mats.sheetMetal);
    baseMesh.position.set(frameX, 1.0, 0);
    root.add(baseMesh);

    const topG = trackGeom(geoms, new THREE.BoxGeometry(frameW, 2.0, frameD));
    const topMesh = new THREE.Mesh(topG, mats.sheetMetal);
    topMesh.position.set(frameX, frameH - 1.0, 0);
    root.add(topMesh);

    const endWallG = trackGeom(geoms, new THREE.BoxGeometry(2.0, frameH, frameD));
    const endWall = new THREE.Mesh(endWallG, mats.sheetMetal);
    endWall.position.set(frameX - frameW / 2 + 1.0, frameY, 0);
    root.add(endWall);

    const frontWallG = trackGeom(geoms, new THREE.BoxGeometry(2.0, frameH, frameD));
    const frontWall = new THREE.Mesh(frontWallG, mats.sheetMetal);
    frontWall.position.set(frameX + frameW / 2 - 1.0, frameY, 0);
    root.add(frontWall);

    // Frame center pass-through hole for plunger
    const holeG = trackGeom(geoms, new THREE.CylinderGeometry(4.0, 4.0, 2.4, 16));
    const hole = new THREE.Mesh(holeG, mats.darkSteel);
    hole.rotation.z = Math.PI / 2;
    hole.position.set(frameX + frameW / 2 - 1.0, frameY, 0);
    root.add(hole);

    // Central Coil Bobbin & Copper Wire Windings
    const coilLen = frameW - 6.0;
    const coilR = 7.5;
    const coilG = trackGeom(geoms, new THREE.CylinderGeometry(coilR, coilR, coilLen, 20));
    const coil = new THREE.Mesh(coilG, mats.copperCoil);
    coil.rotation.z = Math.PI / 2;
    coil.position.set(frameX, frameY, 0);
    root.add(coil);

    // Amber Kapton Tape Wrap Layer in center
    const tapeG = trackGeom(geoms, new THREE.CylinderGeometry(coilR * 1.02, coilR * 1.02, coilLen * 0.7, 20));
    const tape = new THREE.Mesh(tapeG, mats.jumperYellow);
    tape.rotation.z = Math.PI / 2;
    tape.position.set(frameX, frameY, 0);
    root.add(tape);

    // Dual Solder Tabs & Lead Wires on Left Edge
    // Pin 0 (+): z = -10, Pin 1 (−): z = +10
    const wireY = frameY;
    const pinZList = [-10.0, 10.0];
    const wireColors = [mats.wireRed, mats.wireBlack];

    pinZList.forEach((pz, i) => {
      const wire = makeWireLead(T, wireColors[i], geoms,
        { x: frameX - frameW / 2, y: wireY, z: pz * 0.4 },
        { x: -halfW, y: wireY, z: pz }, 2.5);
      root.add(wire);

      const tabG = trackGeom(geoms, new THREE.BoxGeometry(2.5, 0.8, 2.5));
      const tab = new THREE.Mesh(tabG, mats.brass);
      tab.position.set(-halfW + 1.25, wireY, pz);
      root.add(tab);
    });

    // SLIDING STEEL PLUNGER ASSEMBLY
    const plungerGroup = new THREE.Group();
    plungerGroup.position.set(frameX + frameW / 2, frameY, 0);
    root.add(plungerGroup);

    const plungerR = 3.2;
    const plungerLen = 36.0;

    // High-carbon ground steel plunger rod
    const pG = trackGeom(geoms, new THREE.CylinderGeometry(plungerR, plungerR, plungerLen, 16));
    const plunger = new THREE.Mesh(pG, mats.polishedSteel);
    plunger.rotation.z = Math.PI / 2;
    plunger.position.x = plungerLen / 2 - 12.0;
    plungerGroup.add(plunger);

    // Outer tip clevis pin hole
    const clevisHoleG = trackGeom(geoms, new THREE.CylinderGeometry(1.2, 1.2, plungerR * 2.2, 12));
    const clevisHole = new THREE.Mesh(clevisHoleG, mats.darkSteel);
    clevisHole.position.x = plungerLen - 15.0;
    plungerGroup.add(clevisHole);

    // Plunger collar / stop washer
    const stopG = trackGeom(geoms, new THREE.CylinderGeometry(5.2, 5.2, 1.5, 16));
    const stopWasher = new THREE.Mesh(stopG, mats.polishedSteel);
    stopWasher.rotation.z = Math.PI / 2;
    stopWasher.position.x = 10.0;
    plungerGroup.add(stopWasher);

    // Helical Return Compression Spring (between frame and stop washer)
    const springGroup = new THREE.Group();
    springGroup.position.set(frameX + frameW / 2, frameY, 0);
    root.add(springGroup);

    const coilCount = 7;
    const springLen = 10.0;
    for (let c = 0; c < coilCount; c++) {
      const ringG = trackGeom(geoms, new THREE.TorusGeometry(4.2, 0.6, 6, 16));
      const ring = new THREE.Mesh(ringG, mats.screwSilver);
      ring.rotation.y = Math.PI / 2;
      ring.position.x = 1.0 + (c / coilCount) * springLen;
      springGroup.add(ring);
    }

    const pinLocalPos = pinZList.map(pz => new T.Vector3(-halfW, wireY, pz));

    const getPinLocalPos = function (i) {
      if (pinLocalPos[i]) return pinLocalPos[i].clone();
      return new T.Vector3(0, 0, 0);
    };

    const update = function (P_cur, dt) {
      const st = P_cur.st || {};
      const isActive = (st.act != null && st.act) || (Math.abs(st.il || 0) > 0.2);
      // Stroke is 7.5 units linear displacement
      const targetX = isActive ? -7.5 : 0.0;
      plungerGroup.position.x += (frameX + frameW / 2 + targetX - plungerGroup.position.x) * Math.min(1.0, (dt || 0.016) * 35.0);

      // Spring compression scale
      const currentDisp = (plungerGroup.position.x - (frameX + frameW / 2));
      const compScale = 1.0 + currentDisp / 10.0;
      springGroup.scale.x = Math.max(0.3, Math.min(1.0, compScale));
    };

    const dispose = function () {
      geoms.forEach(g => g.dispose && g.dispose());
    };

    root.userData = { update, getPinLocalPos, dispose, type: P.type };
    root.update = update;
    root.getPinLocalPos = getPinLocalPos;
    root.dispose = dispose;

    return { group: root, update, getPinLocalPos, dispose };
  }

  /* =====================================================================
     10. 12V SOĞUTMA FANI (fan-12v)
     80mm square PC cooling fan frame, mounting holes, central stator hub,
     7 curved aerofoil fan blades rotating rapidly around axis!
     ===================================================================== */
  function buildFan12V(P, THREE) {
    const T = THREE || window.THREE;
    const mats = getSharedMaterials(T);
    const geoms = [];
    const root = new THREE.Group();

    // Footprint: w=80, h=60. Center: (40, 30) -> halfW=40, halfH=30
    const halfW = 40.0;
    const halfH = 30.0;

    const fanSize = 48.0; // 80mm scale
    const fanThick = 14.0;
    const fanX = 6.0;
    const fanY = fanSize / 2;

    // Square Outer Fan Shroud / Housing (Black matte ABS plastic)
    const frameG = trackGeom(geoms, new THREE.BoxGeometry(fanThick, fanSize, fanSize));
    const frameMesh = new THREE.Mesh(frameG, mats.fanFramePlastic);
    frameMesh.position.set(fanX, fanY, 0);
    root.add(frameMesh);

    // Inner Circular Duct Tunnel Cutout
    const ductR = fanSize * 0.44;
    const ductG = trackGeom(geoms, new THREE.CylinderGeometry(ductR, ductR, fanThick * 1.02, 28));
    const ductMesh = new THREE.Mesh(ductG, mats.darkPlastic);
    ductMesh.rotation.z = Math.PI / 2;
    ductMesh.position.set(fanX, fanY, 0);
    root.add(ductMesh);

    // 4 Corner Screw Mounting Holes
    const holeOffset = fanSize * 0.4;
    [[-holeOffset, -holeOffset], [holeOffset, -holeOffset], [-holeOffset, holeOffset], [holeOffset, holeOffset]].forEach(([yOff, zOff]) => {
      const hG = trackGeom(geoms, new THREE.CylinderGeometry(2.2, 2.2, fanThick * 1.05, 12));
      const hMesh = new THREE.Mesh(hG, mats.darkSteel);
      hMesh.rotation.z = Math.PI / 2;
      hMesh.position.set(fanX, fanY + yOff, zOff);
      root.add(hMesh);
    });

    // 4 Rear Stator Support Struts holding the motor cup
    for (let i = 0; i < 4; i++) {
      const a = (i * Math.PI) / 2 + Math.PI / 4;
      const strutG = trackGeom(geoms, new THREE.BoxGeometry(1.6, ductR, 2.2));
      const strut = new THREE.Mesh(strutG, mats.fanFramePlastic);
      strut.position.set(fanX - fanThick / 2 + 1.0, fanY + Math.cos(a) * (ductR * 0.5), Math.sin(a) * (ductR * 0.5));
      strut.rotation.x = a;
      root.add(strut);
    }

    // Rear Stator Hub Cup
    const hubR = 11.0;
    const hubCupG = trackGeom(geoms, new THREE.CylinderGeometry(hubR, hubR, 4.0, 24));
    const hubCup = new THREE.Mesh(hubCupG, mats.fanFramePlastic);
    hubCup.rotation.z = Math.PI / 2;
    hubCup.position.set(fanX - fanThick / 2 + 2.0, fanY, 0);
    root.add(hubCup);

    // 2-Wire Lead (Red +12V, Black GND) to left edge
    // Pin 0 (+): z = -10, Pin 1 (−): z = +10
    const pinZList = [-10.0, 10.0];
    const wireColors = [mats.wireRed, mats.wireBlack];

    pinZList.forEach((pz, i) => {
      const wire = makeWireLead(T, wireColors[i], geoms,
        { x: fanX - fanThick / 2, y: fanY * 0.4, z: pz * 0.3 },
        { x: -halfW, y: fanY * 0.4, z: pz }, 2.5);
      root.add(wire);

      const tabG = trackGeom(geoms, new THREE.BoxGeometry(2.5, 0.8, 2.5));
      const tab = new THREE.Mesh(tabG, mats.solderSilver);
      tab.position.set(-halfW + 1.25, fanY * 0.4, pz);
      root.add(tab);
    });

    // ROTATING IMPELLER (7 Curved Aerofoil Fan Blades & Central Motor Rotor)
    const bladeRotGroup = new THREE.Group();
    bladeRotGroup.position.set(fanX, fanY, 0);
    root.add(bladeRotGroup);

    // Central Motor Hub Rotor
    const rotorG = trackGeom(geoms, new THREE.CylinderGeometry(hubR * 0.95, hubR * 0.95, fanThick * 0.75, 24));
    const rotor = new THREE.Mesh(rotorG, mats.fanFramePlastic);
    rotor.rotation.z = Math.PI / 2;
    bladeRotGroup.add(rotor);

    // Front specification sticker ("12V DC Brushless Fan")
    const stickerG = trackGeom(geoms, new THREE.CylinderGeometry(hubR * 0.75, hubR * 0.75, 0.4, 20));
    const sticker = new THREE.Mesh(stickerG, mats.aluminumNat);
    sticker.rotation.z = Math.PI / 2;
    sticker.position.x = fanThick * 0.38;
    bladeRotGroup.add(sticker);

    // 7 Aerodynamically Curved Sickle Blades
    const bladeCount = 7;
    const bladeLen = ductR - hubR * 0.92;
    for (let b = 0; b < bladeCount; b++) {
      const bAngle = (b / bladeCount) * Math.PI * 2;
      const bGroup = new THREE.Group();
      bGroup.rotation.x = bAngle;

      // Curved thin aerofoil blade shape
      const bG = trackGeom(geoms, new THREE.BoxGeometry(fanThick * 0.65, bladeLen, 1.2));
      const bladeMesh = new THREE.Mesh(bG, mats.fanFramePlastic);
      bladeMesh.position.set(0, hubR * 0.92 + bladeLen / 2, 0);
      // Aerodynamic curvature & pitch twist
      bladeMesh.rotation.y = 0.48;
      bladeMesh.rotation.z = 0.08;
      bGroup.add(bladeMesh);

      bladeRotGroup.add(bGroup);
    }

    const pinLocalPos = pinZList.map(pz => new T.Vector3(-halfW, fanY * 0.4, pz));

    const getPinLocalPos = function (i) {
      if (pinLocalPos[i]) return pinLocalPos[i].clone();
      return new T.Vector3(0, 0, 0);
    };

    const update = function (P_cur, dt) {
      const st = P_cur.st || {};
      let angRad = 0;
      if (st.ang != null) {
        angRad = st.ang;
      } else if (st.w != null) {
        root.userData.accumAngle = (root.userData.accumAngle || 0) + st.w * (dt || 0.016);
        angRad = root.userData.accumAngle;
      } else if (st.rpm != null) {
        root.userData.accumAngle = (root.userData.accumAngle || 0) + (st.rpm * 2 * Math.PI / 60) * (dt || 0.016);
        angRad = root.userData.accumAngle;
      }
      bladeRotGroup.rotation.x = angRad;
    };

    const dispose = function () {
      geoms.forEach(g => g.dispose && g.dispose());
    };

    root.userData = { update, getPinLocalPos, dispose, type: P.type };
    root.update = update;
    root.getPinLocalPos = getPinLocalPos;
    root.dispose = dispose;

    return { group: root, update, getPinLocalPos, dispose };
  }

  /* =====================================================================
     11. L298N ÇİFT MOTOR SÜRÜCÜ MODÜLÜ (l298n)
     Red PCB, 7-fin black extruded aluminum heatsink, L298 multiwatt package,
     3 blue screw terminal blocks, 6-pin male headers, 5V regulator, jumpers
     ===================================================================== */
  function buildL298N(P, THREE) {
    const T = THREE || window.THREE;
    const mats = getSharedMaterials(T);
    const geoms = [];
    const root = new THREE.Group();

    // Footprint: w=160, h=150. Center: (80, 75) -> halfW=80, halfH=75
    const halfW = 80.0;
    const halfH = 75.0;

    // PCB dimensions: 90 x 86 x 2.0 mm
    const pcbW = 90.0;
    const pcbD = 86.0;
    const pcbThick = 2.0;

    // Red Double-Sided PCB
    const pcbG = trackGeom(geoms, new THREE.BoxGeometry(pcbW, pcbThick, pcbD));
    const pcb = new THREE.Mesh(pcbG, mats.redPCB);
    pcb.position.set(0, pcbThick / 2, 0);
    root.add(pcb);

    // 4 Corner Mounting Holes with Standoffs
    const cornerX = pcbW / 2 - 4.5;
    const cornerZ = pcbD / 2 - 4.5;
    [[-cornerX, -cornerZ], [cornerX, -cornerZ], [-cornerX, cornerZ], [cornerX, cornerZ]].forEach(([cx, cz]) => {
      const holeG = trackGeom(geoms, new THREE.CylinderGeometry(1.8, 1.8, pcbThick * 1.1, 14));
      const hole = new THREE.Mesh(holeG, mats.solderSilver);
      hole.position.set(cx, pcbThick / 2, cz);
      root.add(hole);
    });

    // Large Black Extruded Aluminum Finned Heatsink (7 cooling fins)
    const hsW = 46.0;
    const hsH = 28.0;
    const hsD = 18.0;
    const hs = makeHeatsink(T, mats, geoms, hsW, hsH, hsD, 7, mats.anodizedBlack);
    hs.position.set(0, pcbThick, -14.0);
    root.add(hs);

    // L298 Multiwatt-15 Package clamped to front of heatsink
    const icW = 20.0;
    const icH = 16.0;
    const icD = 4.5;
    const icG = trackGeom(geoms, new THREE.BoxGeometry(icW, icH, icD));
    const icMesh = new THREE.Mesh(icG, mats.icEpoxy);
    icMesh.position.set(0, pcbThick + icH / 2, -14.0 + hsD / 2 + icD / 2);
    root.add(icMesh);

    // Clamping Screw on L298 Tab
    const icScrew = makeScrewMesh(T, mats, geoms, 1.8, 1.2);
    icScrew.rotation.x = Math.PI / 2;
    icScrew.position.set(0, pcbThick + icH * 0.75, -14.0 + hsD / 2 + icD);
    root.add(icScrew);

    // 15 Staggered Metal IC Pins soldered to PCB
    const pinG = trackGeom(geoms, new THREE.CylinderGeometry(0.4, 0.4, 3.5, 8));
    for (let p = 0; p < 15; p++) {
      const pin = new THREE.Mesh(pinG, mats.solderSilver);
      pin.position.set(-8.5 + p * 1.2, pcbThick + 1.2, -14.0 + hsD / 2 + icD / 2 + (p % 2) * 1.2);
      root.add(pin);
    }

    // 3 Blue Screw Terminal Blocks:
    // Left: OUT1 & OUT2 (pins 0 & 1 at x = -80, z = -45, -25)
    // Right: OUT3 & OUT4 (pins 2 & 3 at x = +80, z = -45, -25)
    // Bottom: 12V, GND, 5V (pins 4, 5, 6 at z = +75, x = -60, -40, -20)
    const termLeft = makeTerminalBlock(T, mats, geoms, 2, 10.0);
    termLeft.rotation.y = Math.PI / 2;
    termLeft.position.set(-pcbW / 2 + 5.0, pcbThick, -12.0);
    root.add(termLeft);

    const termRight = makeTerminalBlock(T, mats, geoms, 2, 10.0);
    termRight.rotation.y = -Math.PI / 2;
    termRight.position.set(pcbW / 2 - 5.0, pcbThick, -12.0);
    root.add(termRight);

    const termPower = makeTerminalBlock(T, mats, geoms, 3, 10.0);
    termPower.position.set(-20.0, pcbThick, pcbD / 2 - 5.0);
    root.add(termPower);

    // 6-Pin Male Header Row at Bottom-Right (ENA, IN1, IN2, IN3, IN4, ENB)
    // Header pins at z = +75, x = 0, 15, 30, 45, 60, 75
    const ctrlHeader = makeHeaderStrip(T, mats, geoms, 6, 4.0, 7.0);
    ctrlHeader.rotation.y = Math.PI / 2;
    ctrlHeader.position.set(22.0, pcbThick, pcbD / 2 - 5.0);
    root.add(ctrlHeader);

    // Yellow Jumper Shunts on ENA, ENB, and 5V-EN
    [
      { x: 12.0, z: pcbD / 2 - 5.0 }, // ENA
      { x: 32.0, z: pcbD / 2 - 5.0 }  // ENB
    ].forEach(pos => {
      const jmpG = trackGeom(geoms, new THREE.BoxGeometry(3.0, 5.0, 3.0));
      const jmp = new THREE.Mesh(jmpG, mats.jumperYellow);
      jmp.position.set(pos.x, pcbThick + 4.0, pos.z);
      root.add(jmp);
    });

    // 78M05 5V Regulator IC with Metal Tab
    const regG = trackGeom(geoms, new THREE.BoxGeometry(7.0, 2.5, 8.0));
    const regMesh = new THREE.Mesh(regG, mats.icEpoxy);
    regMesh.position.set(-pcbW / 2 + 18.0, pcbThick + 1.25, 12.0);
    root.add(regMesh);

    const regTabG = trackGeom(geoms, new THREE.BoxGeometry(6.5, 0.8, 3.5));
    const regTab = new THREE.Mesh(regTabG, mats.aluminumNat);
    regTab.position.set(-pcbW / 2 + 18.0, pcbThick + 0.4, 7.0);
    root.add(regTab);

    // 8 Flyback Diodes (DO-201 style packages with white cathode stripe)
    for (let d = 0; d < 8; d++) {
      const diodeG = trackGeom(geoms, new THREE.CylinderGeometry(1.4, 1.4, 6.0, 12));
      const diode = new THREE.Mesh(diodeG, mats.darkSteel);
      diode.rotation.x = Math.PI / 2;
      const dx = (d < 4 ? -pcbW / 2 + 18.0 : pcbW / 2 - 18.0);
      const dz = -30.0 + (d % 4) * 8.0;
      diode.position.set(dx, pcbThick + 1.4, dz);
      root.add(diode);
    }

    // Filter Capacitors
    const cap1 = makeCapacitor(T, mats, geoms, 4.5, 12.0);
    cap1.position.set(-18.0, pcbThick, 14.0);
    root.add(cap1);

    const cap2 = makeCapacitor(T, mats, geoms, 3.5, 9.0);
    cap2.position.set(22.0, pcbThick, 14.0);
    root.add(cap2);

    // Red Power Indicator LED
    const ledG = trackGeom(geoms, new THREE.SphereGeometry(1.5, 12, 10));
    const ledMat = new THREE.MeshStandardMaterial({
      color: 0xff2200,
      emissive: 0x000000,
      roughness: 0.3
    });
    const powerLed = new THREE.Mesh(ledG, ledMat);
    powerLed.position.set(pcbW / 2 - 14.0, pcbThick + 1.8, 22.0);
    root.add(powerLed);

    // Exact Pin Local Coordinates matching Devre schematic:
    // Pin 0: OUT1 (x=0, y=30 -> local x=-80, z=-45)
    // Pin 1: OUT2 (x=0, y=50 -> local x=-80, z=-25)
    // Pin 2: OUT3 (x=160, y=30 -> local x=+80, z=-45)
    // Pin 3: OUT4 (x=160, y=50 -> local x=+80, z=-25)
    // Pin 4: 12V  (x=20, y=150 -> local x=-60, z=+75)
    // Pin 5: GND  (x=40, y=150 -> local x=-40, z=+75)
    // Pin 6: 5V   (x=60, y=150 -> local x=-20, z=+75)
    // Pin 7: ENA  (x=80, y=150 -> local x=0, z=+75)
    // Pin 8: IN1  (x=95, y=150 -> local x=+15, z=+75)
    // Pin 9: IN2  (x=110, y=150 -> local x=+30, z=+75)
    // Pin 10: IN3 (x=125, y=150 -> local x=+45, z=+75)
    // Pin 11: IN4 (x=140, y=150 -> local x=+60, z=+75)
    // Pin 12: ENB (x=155, y=150 -> local x=+75, z=+75)
    const pinLocalPos = [
      new T.Vector3(-halfW, pcbThick + 5.0, -45.0),
      new T.Vector3(-halfW, pcbThick + 5.0, -25.0),
      new T.Vector3(halfW, pcbThick + 5.0, -45.0),
      new T.Vector3(halfW, pcbThick + 5.0, -25.0),
      new T.Vector3(-60.0, pcbThick + 5.0, halfH),
      new T.Vector3(-40.0, pcbThick + 5.0, halfH),
      new T.Vector3(-20.0, pcbThick + 5.0, halfH),
      new T.Vector3(0.0, pcbThick + 4.0, halfH),
      new T.Vector3(15.0, pcbThick + 4.0, halfH),
      new T.Vector3(30.0, pcbThick + 4.0, halfH),
      new T.Vector3(45.0, pcbThick + 4.0, halfH),
      new T.Vector3(60.0, pcbThick + 4.0, halfH),
      new T.Vector3(75.0, pcbThick + 4.0, halfH)
    ];

    const getPinLocalPos = function (i) {
      if (pinLocalPos[i]) return pinLocalPos[i].clone();
      return new T.Vector3(0, 0, 0);
    };

    const update = function (P_cur) {
      const st = P_cur.st || {};
      const isPowerOn = st.pw || false;
      if (powerLed) {
        powerLed.material.emissive.setHex(isPowerOn ? 0xff2200 : 0x000000);
      }
    };

    const dispose = function () {
      geoms.forEach(g => g.dispose && g.dispose());
      if (powerLed) powerLed.material.dispose();
    };

    root.userData = { update, getPinLocalPos, dispose, type: P.type };
    root.update = update;
    root.getPinLocalPos = getPinLocalPos;
    root.dispose = dispose;

    return { group: root, update, getPinLocalPos, dispose };
  }

  /* =====================================================================
     12. A4988 STEP MOTOR SÜRÜCÜ MODÜLÜ (a4988)
     Small red StepStick carrier board, dual 8-pin male headers,
     central A4988 QFN IC, miniature aluminum heatsink, current limit trimpot
     ===================================================================== */
  function buildA4988(P, THREE) {
    const T = THREE || window.THREE;
    const mats = getSharedMaterials(T);
    const geoms = [];
    const root = new THREE.Group();

    // Footprint: w=100, h=90. Center: (50, 45) -> halfW=50, halfH=45
    const halfW = 50.0;
    const halfH = 45.0;

    // Carrier board dimensions: 20 x 15 mm scale
    const pcbW = 34.0;
    const pcbD = 48.0;
    const pcbThick = 1.6;

    // Pololu Red PCB Carrier
    const pcbG = trackGeom(geoms, new THREE.BoxGeometry(pcbW, pcbThick, pcbD));
    const pcb = new THREE.Mesh(pcbG, mats.redPCB);
    pcb.position.set(0, pcbThick / 2, 0);
    root.add(pcb);

    // Silkscreen Label
    const labelG = trackGeom(geoms, new THREE.BoxGeometry(pcbW * 0.7, 0.2, 5.0));
    const label = new THREE.Mesh(labelG, mats.gearWhite);
    label.position.set(0, pcbThick + 0.1, -pcbD * 0.4);
    root.add(label);

    // Dual 8-Pin Male Header Strips along Left and Right edges
    // Left edge (x = -pcbW/2) and Right edge (x = +pcbW/2)
    const headerLeft = makeHeaderStrip(T, mats, geoms, 8, 5.0, 8.5);
    headerLeft.position.set(-pcbW / 2 + 1.25, pcbThick, 0);
    root.add(headerLeft);

    const headerRight = makeHeaderStrip(T, mats, geoms, 8, 5.0, 8.5);
    headerRight.position.set(pcbW / 2 - 1.25, pcbThick, 0);
    root.add(headerRight);

    // Central A4988 QFN IC Package
    const qfnSize = 8.0;
    const qfnH = 1.2;
    const qfnG = trackGeom(geoms, new THREE.BoxGeometry(qfnSize, qfnH, qfnSize));
    const qfn = new THREE.Mesh(qfnG, mats.icEpoxy);
    qfn.position.set(0, pcbThick + qfnH / 2, 0);
    root.add(qfn);

    // Miniature Anodized Aluminum Heatsink Glued on QFN Chip (4 fins)
    const hs = makeHeatsink(T, mats, geoms, 14.0, 10.0, 14.0, 4, mats.anodizedBlue);
    hs.position.set(0, pcbThick + qfnH, 0);
    root.add(hs);

    // Miniature Metal Current-Limit Trimpot with Cross Slot
    const trimpotG = trackGeom(geoms, new THREE.CylinderGeometry(2.5, 2.5, 1.8, 16));
    const trimpot = new THREE.Mesh(trimpotG, mats.screwSilver);
    trimpot.position.set(0, pcbThick + 0.9, 14.0);
    root.add(trimpot);

    const slotG = trackGeom(geoms, new THREE.BoxGeometry(3.6, 0.4, 0.6));
    const slot1 = new THREE.Mesh(slotG, mats.darkSteel);
    slot1.position.set(0, pcbThick + 1.9, 14.0);
    root.add(slot1);

    const slot2 = new THREE.Mesh(slotG, mats.darkSteel);
    slot2.rotation.y = Math.PI / 2;
    slot2.position.set(0, pcbThick + 1.9, 14.0);
    root.add(slot2);

    // SMD Ceramic Capacitors and Resistors around chip
    [[-8.0, 8.0], [8.0, 8.0], [-8.0, -8.0], [8.0, -8.0]].forEach(([sx, sz]) => {
      const smdG = trackGeom(geoms, new THREE.BoxGeometry(2.0, 0.8, 1.2));
      const smd = new THREE.Mesh(smdG, mats.brass);
      smd.position.set(sx, pcbThick + 0.4, sz);
      root.add(smd);
    });

    // Exact Pin Local Coordinates matching Devre schematic:
    // Pins 0..7 on left (x=-50, z = -30, -20, -10, 0, 10, 20, 30, 40)
    // Pins 8..15 on right (x=+50, z = -30, -20, -10, 0, 10, 20, 30, 40)
    const pinZVals = [-30.0, -20.0, -10.0, 0.0, 10.0, 20.0, 30.0, 40.0];
    const pinLocalPos = [];

    // Left pins 0..7
    pinZVals.forEach(pz => pinLocalPos.push(new T.Vector3(-halfW, pcbThick + 2.0, pz)));
    // Right pins 8..15
    pinZVals.forEach(pz => pinLocalPos.push(new T.Vector3(halfW, pcbThick + 2.0, pz)));

    const getPinLocalPos = function (i) {
      if (pinLocalPos[i]) return pinLocalPos[i].clone();
      return new T.Vector3(0, 0, 0);
    };

    const update = function () {
      // Step pulses and VREF trimpot
    };

    const dispose = function () {
      geoms.forEach(g => g.dispose && g.dispose());
    };

    root.userData = { update, getPinLocalPos, dispose, type: P.type };
    root.update = update;
    root.getPinLocalPos = getPinLocalPos;
    root.dispose = dispose;

    return { group: root, update, getPinLocalPos, dispose };
  }

  /* =====================================================================
     REGISTRATION DISPATCHER FOR ALL MOTORS & ACTUATORS
     ===================================================================== */
  // Register all models into window.Devre3D
  Devre3D.registerModel('dc-motor', (P, THREE) => buildDCMotor(P, THREE, {}));
  Devre3D.registerModel('motor-130', (P, THREE) => buildDCMotor(P, THREE, { is130: true }));
  Devre3D.registerModel('motor-775', (P, THREE) => buildDCMotor(P, THREE, { is775: true }));

  Devre3D.registerModel('tt-motor', (P, THREE) => buildTTMotor(P, THREE));
  Devre3D.registerModel('motor-tt', (P, THREE) => buildTTMotor(P, THREE));

  Devre3D.registerModel('step-nema17', (P, THREE) => buildNEMA17(P, THREE));
  Devre3D.registerModel('step-28byj', (P, THREE) => buildStep28BYJ(P, THREE));

  Devre3D.registerModel('bldc-motor', (P, THREE) => buildBLDCMotor(P, THREE));
  Devre3D.registerModel('bldc-esc', (P, THREE) => buildBLDCESC(P, THREE));

  Devre3D.registerModel('servo', (P, THREE) => buildServo(P, THREE));
  Devre3D.registerModel('sg90', (P, THREE) => buildServo(P, THREE));
  Devre3D.registerModel('mg995', (P, THREE) => buildServo(P, THREE));
  Devre3D.registerModel('mg996', (P, THREE) => buildServo(P, THREE));
  Devre3D.registerModel('mg996r', (P, THREE) => buildServo(P, THREE));
  Devre3D.registerModel('servo-360', (P, THREE) => buildServo360(P, THREE));

  Devre3D.registerModel('solenoid', (P, THREE) => buildSolenoid(P, THREE));
  Devre3D.registerModel('fan-12v', (P, THREE) => buildFan12V(P, THREE));

  Devre3D.registerModel('l298n', (P, THREE) => buildL298N(P, THREE));
  Devre3D.registerModel('a4988', (P, THREE) => buildA4988(P, THREE));

  // Export module metadata
  Devre3D.motorlarLoaded = true;

})();
