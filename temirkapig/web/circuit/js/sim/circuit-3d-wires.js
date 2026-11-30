/* =========================================================================================
   circuit-3d-wires.js · 3D Jumper Wires, Pin Mechanics & Live Current Simulation
   Part of the Devre3D circuit simulation engine for yigitozsoy.net.

   Features:
   1. Pin Alignment & Precision:
      - Priority 1: Check if part3D.getPinWorldPos(pinIndex) exists (or on part3D.userData).
      - Priority 2: If part3D is in scene, apply pinLocalPos from part3D.getPinLocalPos(pinIndex).
      - Priority 3: Fallback calculation from Devre.pinPos(P, pinIndex) with rotation P.r,
        elevating by pinHeight = 8.5mm.
      - Connector sleeve aligns vertically with pin axis with zero displacement.
   2. Dynamic AWG Thickness Scaling:
      - AWG 14: radius 2.6 | AWG 16: 2.2 | AWG 18: 1.9 | AWG 20: 1.6
      - AWG 22: 1.3 | AWG 24: 1.0 | AWG 26: 0.85 | AWG 28: 0.70 | AWG 30: 0.55
      - setWireAWG(wireId, newAwg) for instant dynamic geometry updates.
      - Hooked into #dv-awg change event & inspector AWG selector.
   3. Live Visual Current Flow:
      - 3-5 traveling glowing energy beads / laser particles along curve parameter t.
      - Motion direction strictly follows current sign (A -> B if positive, B -> A if negative).
      - Speed scales dynamically with current magnitude (logarithmic scaling, capped smoothly).
      - Rhythmic pulsing emissive glow along the wire insulation.
      - Butter-smooth fade-in and fade-out when current drops to zero.
   4. Terminal Plugs (Dupont, Pin Header, Terminal Clamp):
      - Dupont female header plug, Dupont male header pin, bare stripped copper wire for screw terminals.
   ========================================================================================= */

(function () {
  'use strict';

  // Ensure window.Devre3D namespace exists
  window.Devre3D = window.Devre3D || {};

  // Internal registry for active wire meshes
  const wiresMap = new Map();
  let globalAnimTime = 0;

  // Shared procedural materials and geometries cache
  let sharedMaterials = null;
  let sharedGeometries = null;

  /* -------------------------------------------------------------------------
     Math & Hashing Utilities
     ------------------------------------------------------------------------- */

  /**
   * Deterministic 32-bit integer string hash for consistent wire curl & seed.
   */
  function hashString(str) {
    let h = 0x811c9dc5;
    const s = String(str || '');
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 0x01000193);
    }
    return h >>> 0;
  }

  /**
   * Clamp helper
   */
  function clamp(v, min, max) {
    return Math.max(min, Math.min(max, v));
  }

  /* -------------------------------------------------------------------------
     AWG Wire Sizing & Dynamic Thickness Scaling
     ------------------------------------------------------------------------- */

  /**
   * Real-time thickness scaling based on wire AWG:
   * AWG 14: radius 2.6
   * AWG 16: radius 2.2
   * AWG 18: radius 1.9
   * AWG 20: radius 1.6
   * AWG 22: radius 1.3
   * AWG 24: radius 1.0
   * AWG 26: radius 0.85
   * AWG 28: radius 0.70
   * AWG 30: radius 0.55
   */
  const AWG_RADII = {
    14: 2.6,
    16: 2.2,
    18: 1.9,
    20: 1.6,
    22: 1.3,
    24: 1.0,
    26: 0.85,
    28: 0.70,
    30: 0.55
  };

  /**
   * Calculate 3D tube radius based on American Wire Gauge (AWG).
   */
  function getWireRadius(awg) {
    const numAwg = Math.round(Number(awg)) || 22;
    if (AWG_RADII[numAwg] !== undefined) {
      return AWG_RADII[numAwg];
    }

    // Fallback lookup from Devre.AWG_TABLE if defined
    const table = (window.Devre && window.Devre.AWG_TABLE) || {};
    const entry = table[numAwg];
    if (entry) {
      if (typeof entry.radius === 'number') return entry.radius;
      if (typeof entry.diam === 'number') return entry.diam * 0.8;
      if (typeof entry.stroke === 'number') return entry.stroke * 0.55;
    }

    // Fallback: interpolate if out of bounds
    if (numAwg < 14) return 2.8;
    if (numAwg > 30) return 0.45;
    return 1.3; // Standard AWG 22 default
  }

  /* -------------------------------------------------------------------------
     Shared Geometries & Materials
     ------------------------------------------------------------------------- */

  function initSharedResources() {
    if (sharedGeometries && sharedMaterials) return;
    if (typeof THREE === 'undefined') return;

    sharedGeometries = {
      // 1. Dupont female & male plastic housing (2.54mm pitch standard, 13mm tall)
      housing: new THREE.BoxGeometry(2.54, 13.0, 2.54),
      notch: new THREE.BoxGeometry(1.2, 2.5, 0.25),
      strainRelief: new THREE.CylinderGeometry(1.35, 1.65, 2.0, 12),

      // 2. Dupont female crimp socket collar (bottom entry)
      femaleCrimp: new THREE.BoxGeometry(1.8, 2.2, 1.8),

      // 3. Dupont male square pin (0.64mm x 0.64mm x 4.5mm)
      malePin: new THREE.BoxGeometry(0.64, 4.5, 0.64),

      // 4. Bare stripped copper core for screw terminals (klemens)
      copperCore: new THREE.CylinderGeometry(0.85, 0.85, 5.5, 12),
      ferruleCollar: new THREE.CylinderGeometry(1.15, 0.95, 1.6, 10),

      // 4b. Solder lug eyelet & heatshrink boot for motors and switches
      solderEyelet: new THREE.CylinderGeometry(2.0, 2.0, 0.8, 12),
      heatshrink: new THREE.CylinderGeometry(1.5, 1.65, 4.5, 12),

      // 5. High-visibility energy bead geometry
      bead: new THREE.SphereGeometry(1.0, 12, 10)
    };

    sharedMaterials = {
      // Dupont black molded plastic housing
      defaultHousing: new THREE.MeshStandardMaterial({
        color: 0x1d1e20,
        roughness: 0.52,
        metalness: 0.12
      }),
      // Metallic crimp & pin contacts
      silverCrimp: new THREE.MeshStandardMaterial({
        color: 0xd8dce0,
        roughness: 0.22,
        metalness: 0.88
      }),
      goldPin: new THREE.MeshStandardMaterial({
        color: 0xe5b838,
        roughness: 0.25,
        metalness: 0.85
      }),
      // Bare shiny copper conductor core
      bareCopper: new THREE.MeshStandardMaterial({
        color: 0xcd7838,
        roughness: 0.32,
        metalness: 0.85
      }),
      // Ferrule metallic sleeve
      ferruleSleeve: new THREE.MeshStandardMaterial({
        color: 0xccd1d6,
        roughness: 0.28,
        metalness: 0.82
      }),
      // Plastic relief and latch details
      notch: new THREE.MeshStandardMaterial({
        color: 0x111214,
        roughness: 0.8,
        metalness: 0.05
      }),
      strainRelief: new THREE.MeshStandardMaterial({
        color: 0x161719,
        roughness: 0.65,
        metalness: 0.08
      })
    };
  }

  /* -------------------------------------------------------------------------
     Pin World Position Resolver
     ------------------------------------------------------------------------- */

  /**
   * Find the 3D part object/mesh in the scene or registry.
   */
  function findPart3D(partId, scene) {
    if (!partId) return null;
    const D3 = window.Devre3D;

    // 1. Devre3D.partMeshes Map or Object
    if (D3 && D3.partMeshes) {
      if (D3.partMeshes instanceof Map && D3.partMeshes.has(partId)) {
        const m = D3.partMeshes.get(partId);
        return (m && m.group) ? m.group : m;
      }
      if (D3.partMeshes[partId]) {
        const m = D3.partMeshes[partId];
        return (m && m.group) ? m.group : m;
      }
    }

    // 2. Devre3D.getPartMesh helper
    if (D3 && typeof D3.getPartMesh === 'function') {
      const m = D3.getPartMesh(partId);
      if (m) return (m.group || m);
    }

    // 3. Devre3D.getPart helper
    if (D3 && typeof D3.getPart === 'function') {
      const m = D3.getPart(partId);
      if (m) return (m.group || m);
    }

    // 4. Devre3D.parts Map or Object
    if (D3 && D3.parts) {
      if (D3.parts instanceof Map && D3.parts.has(partId)) {
        const m = D3.parts.get(partId);
        return (m && m.group) ? m.group : m;
      }
      if (D3.parts[partId]) {
        const m = D3.parts[partId];
        return (m && m.group) ? m.group : m;
      }
    }

    // 5. Query scene or partsGroup
    const activeScene = scene || (D3 && D3.partsGroup) || (D3 && D3.scene);
    if (activeScene && typeof activeScene.getObjectByName === 'function') {
      const byName = activeScene.getObjectByName('part_' + partId) ||
                     activeScene.getObjectByName('part-' + partId) ||
                     activeScene.getObjectByName(String(partId));
      if (byName) return byName;
    }

    // 6. Traverse partsGroup children looking for userData.part / userData.id
    if (D3 && D3.partsGroup && D3.partsGroup.children) {
      for (let i = 0; i < D3.partsGroup.children.length; i++) {
        const child = D3.partsGroup.children[i];
        if (child.userData && (child.userData.id === partId || (child.userData.part && child.userData.part.id === partId))) {
          return child;
        }
      }
    }

    return null;
  }

  /**
   * Pin Alignment & Precision:
   * Priority 1: Check if part3D.getPinWorldPos(pinIndex) exists (or on part3D.userData).
   * Priority 2: If part3D is in the scene, get its world position and rotation, then apply pinLocalPos from part3D.getPinLocalPos(pinIndex).
   * Priority 3: Fallback calculation from Devre.pinPos(P, pinIndex) which takes (P.x, P.y), pinDef.x, pinDef.y, and rotation P.r into account, elevating by pinHeight = 8.5mm.
   *
   * @param {Object|THREE.Vector3} endpoint - Wire endpoint ({ p: partId, i: pinIndex } or Vector3)
   * @param {THREE.Scene} [scene] - Three.js scene
   * @returns {THREE.Vector3} - Exact 3D world position
   */
  function getPinWorldPos(endpoint, scene) {
    if (!endpoint) return new THREE.Vector3(0, 8.5, 0);

    // Direct Vector3 or coordinate object
    if (endpoint.isVector3) return endpoint.clone();
    if (endpoint.p == null && typeof endpoint.x === 'number') {
      const y = endpoint.z !== undefined ? endpoint.y : 8.5;
      const z = endpoint.z !== undefined ? endpoint.z : (endpoint.y || 0);
      return new THREE.Vector3(endpoint.x, y, z);
    }

    const partId = endpoint.p;
    const pinIndex = Number(endpoint.i) || 0;
    const part3D = findPart3D(partId, scene);

    // Get metadata entry if available from Devre3D.partMeshes
    let entry = null;
    const D3 = window.Devre3D;
    if (D3 && D3.partMeshes) {
      if (D3.partMeshes instanceof Map && D3.partMeshes.has(partId)) {
        entry = D3.partMeshes.get(partId);
      } else if (D3.partMeshes[partId]) {
        entry = D3.partMeshes[partId];
      }
    }

    // Ensure part3D world matrix is freshly calculated
    if (part3D && typeof part3D.updateWorldMatrix === 'function') {
      part3D.updateWorldMatrix(true, false);
    }

    // -----------------------------------------------------------------------
    // Priority 1: Check if part3D.getPinWorldPos(pinIndex) exists
    // -----------------------------------------------------------------------
    const fnWorld = (part3D && typeof part3D.getPinWorldPos === 'function' ? part3D.getPinWorldPos : null) ||
                    (part3D && part3D.userData && typeof part3D.userData.getPinWorldPos === 'function' ? part3D.userData.getPinWorldPos : null) ||
                    (entry && typeof entry.getPinWorldPos === 'function' ? entry.getPinWorldPos : null);

    if (fnWorld) {
      try {
        const pos = fnWorld.call(part3D || entry, pinIndex);
        if (pos && typeof pos.x === 'number' && typeof pos.y === 'number' && typeof pos.z === 'number') {
          return pos.isVector3 ? pos.clone() : new THREE.Vector3(pos.x, pos.y, pos.z);
        }
      } catch (err) {
        console.warn(`[Devre3D.Wires] getPinWorldPos failed for ${partId}[${pinIndex}]:`, err);
      }
    }

    // -----------------------------------------------------------------------
    // Priority 2: If part3D is in the scene, apply pinLocalPos from getPinLocalPos(pinIndex)
    // -----------------------------------------------------------------------
    const fnLocal = (part3D && typeof part3D.getPinLocalPos === 'function' ? part3D.getPinLocalPos : null) ||
                    (part3D && part3D.userData && typeof part3D.userData.getPinLocalPos === 'function' ? part3D.userData.getPinLocalPos : null) ||
                    (entry && typeof entry.getPinLocalPos === 'function' ? entry.getPinLocalPos : null);

    if (part3D && fnLocal) {
      try {
        const localPos = fnLocal.call(part3D || entry, pinIndex);
        if (localPos && typeof localPos.x === 'number') {
          const v = localPos.isVector3 ? localPos.clone() : new THREE.Vector3(localPos.x, localPos.y, localPos.z || 0);
          // Transform local pin coordinate to world space using part's world matrix
          return part3D.localToWorld(v);
        }
      } catch (err) {
        console.warn(`[Devre3D.Wires] getPinLocalPos failed for ${partId}[${pinIndex}]:`, err);
      }
    }

    // Also check if part3D has a child pin mesh
    if (part3D) {
      let pinMesh = null;
      if (part3D.pins && part3D.pins[pinIndex]) {
        pinMesh = part3D.pins[pinIndex];
      } else if (typeof part3D.getObjectByName === 'function') {
        pinMesh = part3D.getObjectByName('pin_' + pinIndex) ||
                  part3D.getObjectByName('pin-' + pinIndex) ||
                  part3D.getObjectByName('pin' + pinIndex);
      }

      if (!pinMesh && typeof part3D.traverse === 'function') {
        part3D.traverse(child => {
          if (!pinMesh && child.userData && (child.userData.pinIndex === pinIndex || child.userData.i === pinIndex || child.userData.pin === pinIndex)) {
            pinMesh = child;
          }
        });
      }

      if (pinMesh && typeof pinMesh.getWorldPosition === 'function') {
        const pinPos = new THREE.Vector3();
        pinMesh.getWorldPosition(pinPos);
        return pinPos;
      }
    }

    // -----------------------------------------------------------------------
    // Priority 3: Fallback calculation from Devre.pinPos(P, pinIndex)
    // -----------------------------------------------------------------------
    const D = window.Devre;
    const editor = window.DevreEditor;
    const doc = (editor && editor.doc) || (D && D.doc) || {};
    const P = (doc.byId && typeof doc.byId === 'function' ? doc.byId(partId) : null) ||
              (doc.byId && doc.byId[partId]) ||
              (doc.parts && doc.parts.find && doc.parts.find(p => p.id === partId)) ||
              (entry && entry.part);

    // Standard header sockets elevation: 8.5mm above board surface
    let pinHeight = 8.5;
    if (part3D && part3D.userData && typeof part3D.userData.pinHeight === 'number') {
      pinHeight = part3D.userData.pinHeight;
    } else if (entry && entry.pinHeights && entry.pinHeights[pinIndex] != null) {
      pinHeight = entry.pinHeights[pinIndex];
    }

    if (P) {
      // 3A. Use Devre.pinPos(P, pinIndex) if available
      if (D && typeof D.pinPos === 'function') {
        try {
          const pt = D.pinPos(P, pinIndex);
          if (Array.isArray(pt) && pt.length >= 2) {
            // 2D X -> 3D X, 2D Y -> 3D Z, 3D Y -> pinHeight
            return new THREE.Vector3(pt[0], pinHeight, pt[1]);
          }
        } catch (e) { /* continue to 3B */ }
      }

      // 3B. Explicit calculation taking (P.x, P.y), pinDef.x, pinDef.y and rotation P.r into account
      const LIB = D && D.LIB;
      const d = (LIB && LIB[P.type]) || null;
      if (d && d.pins && d.pins[pinIndex]) {
        const pinDef = d.pins[pinIndex];
        let rx = pinDef.x, ry = pinDef.y;
        if (D && typeof D.rotPt === 'function') {
          const r = D.rotPt(P, pinDef.x, pinDef.y);
          rx = r[0];
          ry = r[1];
        } else {
          const rot = (P.r || 0) & 3;
          const w = d.w || 40, h = d.h || 40;
          switch (rot) {
            case 0: rx = pinDef.x; ry = pinDef.y; break;
            case 1: rx = h - pinDef.y; ry = pinDef.x; break;
            case 2: rx = w - pinDef.x; ry = h - pinDef.y; break;
            case 3: rx = pinDef.y; ry = w - pinDef.x; break;
          }
        }
        return new THREE.Vector3(P.x + rx, pinHeight, P.y + ry);
      }
    }

    // Final fallback
    const originX = part3D ? part3D.position.x : (P ? (P.x || 0) : 0);
    const originY = part3D ? part3D.position.y : 0;
    const originZ = part3D ? part3D.position.z : (P ? (P.y || 0) : 0);
    return new THREE.Vector3(originX, originY + pinHeight, originZ);
  }

  /* -------------------------------------------------------------------------
     Terminal Plugs (Dupont Female, Male Header Pin, Screw Terminal Clamp)
     ------------------------------------------------------------------------- */

  /**
   * Intelligent plug style detection based on wire end properties, part type & pin definition.
   *
   * @param {Object} endpoint - Wire endpoint ({ p: partId, i: pinIndex } or coordinates)
   * @param {Object} wire - Master wire definition
   * @param {string} endKey - 'a' or 'b'
   * @returns {string} - 'dupont-female' | 'dupont-male' | 'bare-copper'
   */
  function detectPlugStyle(endpoint, wire, endKey) {
    if (!endpoint) return 'dupont-female';

    // 1. Explicit style on wire or endpoint
    const explicit = (wire && (wire[endKey + 'Style'] || wire[endKey + 'Plug'] || wire[endKey + 'Type'])) ||
                     (endpoint && (endpoint.style || endpoint.plug || endpoint.type));
    if (explicit) {
      const s = String(explicit).toLowerCase();
      if (s.includes('spade') || s.includes('fork') || s.includes('catal')) {
        return 'spade-lug';
      }
      if (s.includes('ferrule') || s.includes('yuksek') || s.includes('bootlace')) {
        return 'bootlace-ferrule';
      }
      if (s.includes('screw') || s.includes('clamp') || s.includes('klemens')) {
        return 'bootlace-ferrule';
      }
      if (s.includes('bare') || s.includes('copper')) {
        return 'bare-copper';
      }
      if (s.includes('male') || s.includes('pin') || s.includes('header')) {
        return 'dupont-male';
      }
      if (s.includes('female') || s.includes('dupont') || s.includes('socket')) {
        return 'dupont-female';
      }
    }

    // 2. Auto-detect from part type and pin definition
    if (endpoint.p != null) {
      const D = window.Devre;
      const editor = window.DevreEditor;
      const doc = (editor && editor.doc) || (D && D.doc) || {};
      const P = (doc.byId && typeof doc.byId === 'function' ? doc.byId(endpoint.p) : null) ||
                (doc.byId && doc.byId[endpoint.p]) ||
                (doc.parts && doc.parts.find && doc.parts.find(p => p.id === endpoint.p));

      if (P) {
        const type = (P.type || '').toLowerCase();
        const pinIndex = Number(endpoint.i) || 0;
        const LIB = D && D.LIB;
        const d = LIB && LIB[P.type];
        const pinDef = d && d.pins && d.pins[pinIndex];
        const pinName = ((pinDef && (pinDef.n || pinDef.l)) || '').toLowerCase();

        // Motors, actuators and coils with solder lugs
        if (type.includes('motor') || type.includes('solenoid') || type.includes('actuator')) {
          return 'solder-lug';
        }

        // Breadboard & prototyping boards take Dupont male pins
        if (type.startsWith('breadboard') || type.startsWith('bb-') || type === 'breadboard' || type === 'pertinaks') {
          return 'dupont-male';
        }

        // Development boards with female header sockets (Arduino Uno, Nano, ESP32, Pico, Mega)
        if (type.startsWith('arduino-') || type.startsWith('esp32') || type.startsWith('stm32') ||
            type.startsWith('pico') || type.startsWith('uno') || type.startsWith('mega') ||
            type.startsWith('nano') || type.startsWith('nodemcu')) {
          return 'dupont-male';
        }

        // Screw terminal blocks (klemensler) on power supplies, relays, motor drivers, amps
        const screwParts = [
          'role-modul', 'relay', 'irf520-modul', 'l298n', 'a4988',
          'adaptor-12v', 'sebeke', 'lab-guc', 'acs712', 'max6675',
          'klemens', 'klemens-2', 'klemens-3', 'terminal-block', 'meanwell-24',
          'lm2596', 'lm386', 'pam8403'
        ];
        if (screwParts.includes(type)) {
          // Specific screw clamp terminals on relay / power / motor driver
          if (/no|nc|com|out|vin|vmot|\+12v|\+v|mot|pwr|ip\+|ip\-|spk|faz|n[oö]tr|klemens|screw|clamp/i.test(pinName)) {
            return 'bootlace-ferrule';
          }
          if (type === 'adaptor-12v' || type === 'sebeke' || type === 'lab-guc' || type.startsWith('klemens')) {
            return 'bootlace-ferrule';
          }
        }
        if (/klemens|screw|clamp|terminal|spk/i.test(pinName)) {
          return 'bootlace-ferrule';
        }
      }
    }

    // Default: Dupont male jumper wire pin
    return 'dupont-male';
  }

  /**
   * Create realistic terminal plug:
   * - Dupont Male & Female: Single-pin housing with locking latch recess (kilitleme mandalı girintisi),
   *   metal crimp inspection window (metal krimp kontrol penceresi) and flexible ribbed strain relief boot.
   * - Bootlace Ferrule (İzoleli Kablo Yüksüğü): Polypropylene colored collar & crimped tinned copper pin.
   * - Spade / Fork Terminal (Çatal Uç): Stamped tin-plated U-shaped fork for screw terminals.
   * - Bare Stripped Copper: Multi-strand stripped core for direct screw clamping.
   * - Solder Lug: Stamped ring eyelet with heatshrink boot.
   */
  function createTerminalPlug(style, options) {
    initSharedResources();
    const opts = options || {};
    const plugGroup = new THREE.Group();
    plugGroup.name = 'terminal_plug_' + style;

    const wireColor = opts.wireColor || '#222222';
    const wireRadius = typeof opts.radius === 'number' ? opts.radius : 1.3;

    if (style === 'bootlace-ferrule') {
      // Vidalı Klemensler İçin Yalıtımlı Kablo Yüksüğü (Bootlace Ferrule Pin)
      // 1. Polipropilen Yalıtımlı Huni Boğaz (Insulated Funnel Collar)
      const ferruleCol = new THREE.Color(wireColor);
      const sleeveMat = new THREE.MeshStandardMaterial({
        color: ferruleCol,
        roughness: 0.45,
        metalness: 0.08
      });
      const sleeveGeo = new THREE.CylinderGeometry(1.45, 1.15, 3.2, 16);
      const sleeveMesh = new THREE.Mesh(sleeveGeo, sleeveMat);
      sleeveMesh.name = 'ferrule_collar';
      sleeveMesh.position.set(0, 3.8, 0);
      sleeveMesh.castShadow = true;
      plugGroup.add(sleeveMesh);

      // Üst genişletilmiş giriş hunisi (flared entry mouth)
      const mouthGeo = new THREE.CylinderGeometry(1.85, 1.45, 1.2, 16);
      const mouthMesh = new THREE.Mesh(mouthGeo, sleeveMat);
      mouthMesh.position.set(0, 5.4, 0);
      mouthMesh.castShadow = true;
      plugGroup.add(mouthMesh);

      // 2. Kalay Kaplı Bakır Silindirik Krimp Pini (Tin-Plated Copper Ferrule Tube)
      const pinGeo = new THREE.CylinderGeometry(0.72, 0.72, 6.2, 16);
      const pinMesh = new THREE.Mesh(pinGeo, sharedMaterials.silverCrimp);
      pinMesh.name = 'ferrule_pin';
      pinMesh.position.set(0, 0.6, 0);
      pinMesh.castShadow = true;
      plugGroup.add(pinMesh);

      // Krimp basma izi (Trapezoid / Square crimp indentation groove)
      const crimpGeo = new THREE.BoxGeometry(1.3, 3.2, 1.3);
      const crimpMesh = new THREE.Mesh(crimpGeo, sharedMaterials.silverCrimp);
      crimpMesh.position.set(0, 0.6, 0);
      plugGroup.add(crimpMesh);

      plugGroup.userData = {
        style: 'bootlace-ferrule',
        liftHeight: 5.5
      };

    } else if (style === 'spade-lug') {
      // Vidalı Klemensler İçin Çatal Uç (Spade / Fork Terminal)
      // 1. Yalıtımlı Krimp Namlusu (Insulated Crimp Barrel)
      const lugCol = new THREE.Color(wireColor);
      const barrelMat = new THREE.MeshStandardMaterial({ color: lugCol, roughness: 0.48, metalness: 0.08 });
      const barrelGeo = new THREE.CylinderGeometry(1.5, 1.5, 3.8, 14);
      const barrelMesh = new THREE.Mesh(barrelGeo, barrelMat);
      barrelMesh.name = 'spade_barrel';
      barrelMesh.position.set(0, 2.5, 0);
      barrelMesh.castShadow = true;
      plugGroup.add(barrelMesh);

      // 2. Damgalı Kalay Kaplı Çatal Bıçak (Stamped U-shaped Fork Blade)
      const prong1 = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.6, 4.2), sharedMaterials.silverCrimp);
      prong1.position.set(-1.8, 0.3, -1.8);
      plugGroup.add(prong1);

      const prong2 = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.6, 4.2), sharedMaterials.silverCrimp);
      prong2.position.set(1.8, 0.3, -1.8);
      plugGroup.add(prong2);

      const forkBase = new THREE.Mesh(new THREE.BoxGeometry(4.8, 0.6, 1.8), sharedMaterials.silverCrimp);
      forkBase.position.set(0, 0.3, 0.3);
      plugGroup.add(forkBase);

      plugGroup.userData = {
        style: 'spade-lug',
        liftHeight: 4.0
      };

    } else if (style === 'bare-copper') {
      // Çıplak soyulmuş çok telli bakır kablo ucu
      const coreRadius = Math.max(0.4, wireRadius * 0.6);
      const copperGeo = new THREE.CylinderGeometry(coreRadius, coreRadius, 5.0, 12);
      const copperMesh = new THREE.Mesh(copperGeo, sharedMaterials.bareCopper);
      copperMesh.name = 'bare_copper_core';
      copperMesh.position.set(0, 2.5, 0);
      copperMesh.castShadow = true;
      plugGroup.add(copperMesh);

      const collarGeo = new THREE.CylinderGeometry(wireRadius * 1.05, wireRadius * 0.9, 1.4, 10);
      const collarMat = new THREE.MeshStandardMaterial({
        color: new THREE.Color(wireColor),
        roughness: 0.5,
        metalness: 0.1
      });
      const collarMesh = new THREE.Mesh(collarGeo, collarMat);
      collarMesh.name = 'insulation_cut';
      collarMesh.position.set(0, 5.2, 0);
      collarMesh.castShadow = true;
      plugGroup.add(collarMesh);

      plugGroup.userData = {
        style: 'bare-copper',
        liftHeight: 4.5
      };

    } else if (style === 'solder-lug') {
      // Lehim pabucu ve makaron (Solder tab eyelet & heatshrink boot)
      const eyeletMesh = new THREE.Mesh(sharedGeometries.solderEyelet, sharedMaterials.silverCrimp);
      eyeletMesh.name = 'solder_eyelet';
      eyeletMesh.position.set(0, 0.4, 0);
      plugGroup.add(eyeletMesh);

      const hsMat = new THREE.MeshStandardMaterial({
        color: new THREE.Color(wireColor).multiplyScalar(0.7),
        roughness: 0.65,
        metalness: 0.08
      });
      const hsMesh = new THREE.Mesh(sharedGeometries.heatshrink, hsMat);
      hsMesh.name = 'heatshrink_boot';
      hsMesh.position.set(0, 2.8, 0);
      hsMesh.castShadow = true;
      plugGroup.add(hsMesh);

      plugGroup.userData = {
        style: 'solder-lug',
        liftHeight: 3.5
      };

    } else if (style === 'dupont-female') {
      // Dupont Dişi Soket Kafası (Dupont Female Header Plug)
      // 1. Ana Plastik Gövde (2.54mm standart)
      const housingMesh = new THREE.Mesh(sharedGeometries.housing, sharedMaterials.defaultHousing);
      housingMesh.name = 'dupont_female_housing';
      housingMesh.position.set(0, 6.5, 0);
      housingMesh.castShadow = true;
      housingMesh.receiveShadow = true;
      plugGroup.add(housingMesh);

      // 2. Kilitleme Mandalı Girintisi (Locking Latch Window & Tongue on Front Face)
      const notchOuter = new THREE.Mesh(new THREE.BoxGeometry(1.35, 3.4, 0.45), sharedMaterials.notch);
      notchOuter.position.set(0, 6.8, 1.25);
      plugGroup.add(notchOuter);

      const latchTongue = new THREE.Mesh(new THREE.BoxGeometry(1.05, 2.8, 0.25), sharedMaterials.defaultHousing);
      latchTongue.position.set(0, 6.7, 1.2);
      plugGroup.add(latchTongue);

      // 3. Metal Krimp Kontrol Penceresi (Crimp Inspection Window on Rear Face)
      const crimpWindow = new THREE.Mesh(new THREE.BoxGeometry(1.25, 2.6, 0.45), sharedMaterials.notch);
      crimpWindow.position.set(0, 6.5, -1.25);
      plugGroup.add(crimpWindow);

      const crimpBox = new THREE.Mesh(new THREE.BoxGeometry(1.05, 2.2, 0.3), sharedMaterials.silverCrimp);
      crimpBox.position.set(0, 6.5, -1.1);
      plugGroup.add(crimpBox);

      // 4. Gerilme Önleyici Esnek Boğaz (Strain Relief Boot with Ribbed Neck)
      const strainMesh = new THREE.Mesh(sharedGeometries.strainRelief, sharedMaterials.strainRelief);
      strainMesh.name = 'strain_relief';
      strainMesh.position.set(0, 13.8, 0);
      strainMesh.castShadow = true;
      plugGroup.add(strainMesh);

      const ring1 = new THREE.Mesh(new THREE.CylinderGeometry(1.68, 1.68, 0.35, 14), sharedMaterials.strainRelief);
      ring1.position.set(0, 13.3, 0);
      plugGroup.add(ring1);

      const ring2 = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.5, 0.3, 14), sharedMaterials.strainRelief);
      ring2.position.set(0, 14.2, 0);
      plugGroup.add(ring2);

      // 5. Alt dişi kontak girişi ve metal kontak yarığı
      const sleeveMesh = new THREE.Mesh(sharedGeometries.femaleCrimp, sharedMaterials.silverCrimp);
      sleeveMesh.name = 'female_crimp_sleeve';
      sleeveMesh.position.set(0, 0.9, 0);
      sleeveMesh.castShadow = true;
      plugGroup.add(sleeveMesh);

      plugGroup.userData = {
        style: 'dupont-female',
        liftHeight: 14.0
      };

    } else {
      // Dupont Erkek Pin Kafası (Dupont Male Header Pin Plug - Default Jumper Wire)
      // 1. Ana Plastik Gövde (2.54mm standart)
      const housingMesh = new THREE.Mesh(sharedGeometries.housing, sharedMaterials.defaultHousing);
      housingMesh.name = 'dupont_male_housing';
      housingMesh.position.set(0, 6.5, 0);
      housingMesh.castShadow = true;
      housingMesh.receiveShadow = true;
      plugGroup.add(housingMesh);

      // 2. Kilitleme Mandalı Girintisi (Locking Latch Window & Tongue on Front Face)
      const notchOuter = new THREE.Mesh(new THREE.BoxGeometry(1.35, 3.4, 0.45), sharedMaterials.notch);
      notchOuter.position.set(0, 6.8, 1.25);
      plugGroup.add(notchOuter);

      const latchTongue = new THREE.Mesh(new THREE.BoxGeometry(1.05, 2.8, 0.25), sharedMaterials.defaultHousing);
      latchTongue.position.set(0, 6.7, 1.2);
      plugGroup.add(latchTongue);

      // 3. Metal Krimp Kontrol Penceresi (Crimp Inspection Window on Rear Face)
      const crimpWindow = new THREE.Mesh(new THREE.BoxGeometry(1.25, 2.6, 0.45), sharedMaterials.notch);
      crimpWindow.position.set(0, 6.5, -1.25);
      plugGroup.add(crimpWindow);

      const crimpBox = new THREE.Mesh(new THREE.BoxGeometry(1.05, 2.2, 0.3), sharedMaterials.silverCrimp);
      crimpBox.position.set(0, 6.5, -1.1);
      plugGroup.add(crimpBox);

      // 4. Gerilme Önleyici Esnek Boğaz (Strain Relief Boot with Ribbed Neck)
      const strainMesh = new THREE.Mesh(sharedGeometries.strainRelief, sharedMaterials.strainRelief);
      strainMesh.name = 'strain_relief';
      strainMesh.position.set(0, 13.8, 0);
      strainMesh.castShadow = true;
      plugGroup.add(strainMesh);

      const ring1 = new THREE.Mesh(new THREE.CylinderGeometry(1.68, 1.68, 0.35, 14), sharedMaterials.strainRelief);
      ring1.position.set(0, 13.3, 0);
      plugGroup.add(ring1);

      const ring2 = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.5, 0.3, 14), sharedMaterials.strainRelief);
      ring2.position.set(0, 14.2, 0);
      plugGroup.add(ring2);

      // 5. 0.64mm Kare Erkek Başlık Pini (Square Header Pin with Beveled Tip)
      const pinMesh = new THREE.Mesh(sharedGeometries.malePin, sharedMaterials.silverCrimp);
      pinMesh.name = 'male_pin_contact';
      pinMesh.position.set(0, -2.25, 0);
      pinMesh.castShadow = true;
      plugGroup.add(pinMesh);

      plugGroup.userData = {
        style: 'dupont-male',
        liftHeight: 14.0
      };
    }

    // Set world position with zero displacement
    if (opts.position) {
      plugGroup.position.copy(opts.position);
    }

    // Orient plug around vertical Y-axis facing destination pin
    if (opts.lookAtPos && opts.position) {
      const dx = opts.lookAtPos.x - opts.position.x;
      const dz = opts.lookAtPos.z - opts.position.z;
      if (Math.hypot(dx, dz) > 1e-4) {
        plugGroup.rotation.y = Math.atan2(dx, dz);
      }
    }

    return plugGroup;
  }

  /**
   * Backward-compatible alias for createDupontPlug.
   */
  function createDupontPlug(options) {
    const opts = options || {};
    const style = opts.style || 'dupont-female';
    return createTerminalPlug(style, opts);
  }

  /* -------------------------------------------------------------------------
     Majestic Upward-Arching Jumper Wire Curve Generator (Learn Arduino Style)
     ------------------------------------------------------------------------- */

  /**
   * Generate natural upward-arching 3D jumper wire curve.
   *
   * Features:
   * - Tall, graceful parabolic arch high in the air above all components and boards.
   * - 100% vertical tangent emerging from plug collar and descending into destination plug.
   * - Smooth, continuous curvature with zero angular kinks.
   * - Organic lateral sweep (X-Z bow) to prevent parallel wire clipping.
   * - Adaptive arch height based on distance, so short jumpers stay neat and long jumpers clear components.
   */
  /**
   * Paralel koridordaki kablolar için demet bilgilerini çözer.
   */
  function getParallelBundleInfo(wire, startPos, endPos) {
    if (!wire) return { wireIdx: 0, bundleCount: 1 };
    const all = (window.DevreEditor && window.DevreEditor.doc && Array.isArray(window.DevreEditor.doc.wires))
      ? window.DevreEditor.doc.wires
      : Array.from(wiresMap.values()).map(w => w.userData.wire).filter(Boolean);

    if (!all || all.length <= 1) return { wireIdx: 0, bundleCount: 1 };

    const pStart = startPos;
    const pEnd = endPos;
    const bundle = [];

    all.forEach(other => {
      if (!other) return;
      if (wire.id && other.id === wire.id) {
        bundle.push(other);
        return;
      }
      const sameParts = (wire.a && wire.b && other.a && other.b && wire.a.p != null && wire.b.p != null && other.a.p != null && other.b.p != null) &&
        ((wire.a.p === other.a.p && wire.b.p === other.b.p) || (wire.a.p === other.b.p && wire.b.p === other.a.p));

      let closeEndpoints = false;
      if (!sameParts && pStart && pEnd) {
        try {
          const oStart = getPinWorldPos(other.a);
          const oEnd = getPinWorldPos(other.b);
          if (oStart && oEnd) {
            const dSS = pStart.distanceTo(oStart), dEE = pEnd.distanceTo(oEnd);
            const dSE = pStart.distanceTo(oEnd), dES = pEnd.distanceTo(oStart);
            if ((dSS < 42 && dEE < 42) || (dSE < 42 && dES < 42)) {
              closeEndpoints = true;
            }
          }
        } catch (e) {}
      }

      if (sameParts || closeEndpoints) {
        bundle.push(other);
      }
    });

    if (bundle.length <= 1) return { wireIdx: 0, bundleCount: 1 };

    bundle.sort((a, b) => {
      const pa = (a.a && a.a.p != null) ? a.a.p + ':' + a.a.i : (a.id || '');
      const pb = (b.a && b.a.p != null) ? b.a.p + ':' + b.a.i : (b.id || '');
      return String(pa).localeCompare(String(pb));
    });

    const idx = bundle.findIndex(item => (wire.id ? item.id === wire.id : item === wire));
    return {
      wireIdx: idx >= 0 ? idx : 0,
      bundleCount: bundle.length
    };
  }

  /**
   * Generate natural 3D catenary jumper wire curve.
   *
   * Features:
   * - Tall, graceful parabolic arch high in the air above all components and boards.
   * - 100% vertical tangent emerging from plug collar and descending into destination plug.
   * - Smooth, continuous curvature with zero angular kinks.
   * - Dinamik yay yüksekliği ofseti (archH + wireIdx * 7.0mm) ile üst üste binmeyi önleme.
   * - Yanal saçılma (lateral fanning) ile paralel jumperların havada ferahça yayılması.
   * - Adaptive arch height based on distance, so short jumpers stay neat and long jumpers clear components.
   */
  function generateWireCurve(startPos, endPos, wire, options) {
    const opts = options || {};
    const pStart = startPos.clone();
    const pEnd = endPos.clone();

    // Plug collar lift heights (DuPont connector sits at +14.0mm)
    const liftA = typeof opts.liftA === 'number'
      ? opts.liftA
      : (opts.styleA === 'bare-copper' ? 4.5 : opts.styleA === 'bootlace-ferrule' ? 5.5 : opts.styleA === 'spade-lug' ? 4.0 : opts.styleA === 'solder-lug' ? 3.5 : 14.0);

    const liftB = typeof opts.liftB === 'number'
      ? opts.liftB
      : (opts.styleB === 'bare-copper' ? 4.5 : opts.styleB === 'bootlace-ferrule' ? 5.5 : opts.styleB === 'spade-lug' ? 4.0 : opts.styleB === 'solder-lug' ? 3.5 : 14.0);

    // Collar exit points (top of plugs where the wire emerges)
    const topA = new THREE.Vector3(pStart.x, pStart.y + liftA, pStart.z);
    const topB = new THREE.Vector3(pEnd.x, pEnd.y + liftB, pEnd.z);

    const dx = topB.x - topA.x;
    const dz = topB.z - topA.z;
    const distXZ = Math.hypot(dx, dz);

    // Normal perpendicular vector in horizontal X-Z plane for lateral bow
    let nx = 0, nz = 0;
    if (distXZ > 1e-4) {
      nx = -dz / distXZ;
      nz = dx / distXZ;
    } else {
      nx = 1;
      nz = 0;
    }

    // Demet ve sıra indeksi belirleme (Anti-overlap & Lateral Fanning)
    let wireIdx = typeof opts.wireIdx === 'number' ? opts.wireIdx : -1;
    let bundleCount = typeof opts.bundleCount === 'number' ? opts.bundleCount : 1;

    if (wireIdx < 0) {
      const bInfo = getParallelBundleInfo(wire, pStart, pEnd);
      wireIdx = bInfo.wireIdx;
      bundleCount = bInfo.bundleCount;
    }

    // Upward Arch Peak Height:
    // Wires ALWAYS loop proudly into the air, clearing all components!
    const maxTopY = Math.max(topA.y, topB.y);
    let archH = 0;
    if (distXZ < 30) {
      archH = 10.0 + distXZ * 0.35;
    } else if (distXZ < 90) {
      archH = 15.0 + distXZ * 0.28;
    } else {
      archH = 20.0 + Math.min(42.0, distXZ * 0.20);
    }

    // Dinamik yay yüksekliği ofseti: archH + wireIdx * 7.0mm
    const heightOffset = wireIdx * 7.0;
    const peakY = maxTopY + archH + heightOffset;

    // Yanal saçılma (Lateral fanning):
    // Yan yana giden kablolar birbirine temas etmeden zarif, doğal katenar yaylarıyla dizilsin
    const center = (bundleCount - 1) / 2;
    const fanIdx = wireIdx - center;
    const fanSpacing = Math.min(8.5, Math.max(5.5, distXZ * 0.05 + 4.5));
    const lateralFan = fanIdx * fanSpacing;

    const baseBowMag = Math.min(18.0, distXZ * 0.12 + 3.0);
    const totalBow = baseBowMag + lateralFan;
    const bowX = nx * totalBow;
    const bowZ = nz * totalBow;

    // Control Point 0: Inside strain relief collar of plug A
    const p0 = new THREE.Vector3(topA.x, topA.y - 1.2, topA.z);

    // Control Point 1: Riser emerging from plug A with natural elastic tension & flex curvature (hafif bükülme gerilimi)
    const flexTensionA = 5.6 + Math.min(6.5, distXZ * 0.06) + wireIdx * 0.4;
    const p1 = new THREE.Vector3(topA.x + bowX * 0.08, topA.y + flexTensionA, topA.z + bowZ * 0.08);

    // Control Point 5: Drop directly into plug B with matching bending rigidity
    const flexTensionB = 5.6 + Math.min(6.5, distXZ * 0.06) + wireIdx * 0.4;
    const p5 = new THREE.Vector3(topB.x + bowX * 0.08, topB.y + flexTensionB, topB.z + bowZ * 0.08);

    // Control Point 6: Inside strain relief collar of plug B
    const p6 = new THREE.Vector3(topB.x, topB.y - 1.2, topB.z);

    // Check if wire has user-drawn explicit waypoints (via)
    if (wire && Array.isArray(wire.via) && wire.via.length > 0) {
      const pts = [p0, p1];
      const nVias = wire.via.length;
      wire.via.forEach((v, idx) => {
        const t = (idx + 1) / (nVias + 1);
        const vy = maxTopY + Math.sin(t * Math.PI) * (archH + heightOffset);
        pts.push(new THREE.Vector3(v[0] + bowX * 0.3, vy, v[1] + bowZ * 0.3));
      });
      pts.push(p5, p6);
      const curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal', 0.5);
      curve.controlPoints = pts;
      return curve;
    }

    // Standard Direct 3D Arch:
    // Control Point 3: Center peak of the 3D arch
    const p3 = new THREE.Vector3(
      topA.x + dx * 0.5 + bowX,
      peakY,
      topA.z + dz * 0.5 + bowZ
    );

    // Control Point 2: Ascending transition curve
    const p2 = new THREE.Vector3(
      topA.x + dx * 0.22 + bowX * 0.45,
      Math.max(topA.y + 11.0, topA.y + (peakY - topA.y) * 0.72),
      topA.z + dz * 0.22 + bowZ * 0.45
    );

    // Control Point 4: Descending transition curve
    const p4 = new THREE.Vector3(
      topA.x + dx * 0.78 + bowX * 0.45,
      Math.max(topB.y + 11.0, topB.y + (peakY - topB.y) * 0.72),
      topA.z + dz * 0.78 + bowZ * 0.45
    );

    const points = [p0, p1, p2, p3, p4, p5, p6];
    const curve = new THREE.CatmullRomCurve3(points, false, 'centripetal', 0.5);
    curve.controlPoints = points;
    return curve;
  }

  /* -------------------------------------------------------------------------
     Wire Material & Live Current Glowing Energy Beads
     ------------------------------------------------------------------------- */

  /**
   * Create realistic satin PVC/silicone wire insulation material (gerçekçi PVC kılıf dokusu).
   */
  function createWireMaterial(wire) {
    const colStr = (wire && wire.c) || '#2f6fb5';
    const baseColor = new THREE.Color(colStr);
    if (THREE.MeshPhysicalMaterial) {
      return new THREE.MeshPhysicalMaterial({
        color: baseColor,
        roughness: 0.38,
        metalness: 0.04,
        clearcoat: 0.24,
        clearcoatRoughness: 0.35,
        sheen: 0.22,
        sheenRoughness: 0.45,
        sheenColor: new THREE.Color(0xffffff)
      });
    }
    return new THREE.MeshStandardMaterial({
      color: baseColor,
      roughness: 0.40,
      metalness: 0.05
    });
  }

  /**
   * Create vibrant, high-visibility live animated current flow beads.
   * - 3 to 5 traveling glowing energy beads / laser particles.
   * - Unlit MeshBasicMaterial for 100% luminous brilliance from any angle.
   * - Beads ride slightly inflated over the outer surface of the wire.
   */
  function createEnergyBeads(curve, radius, wire) {
    initSharedResources();
    const group = new THREE.Group();
    group.name = 'energy_beads';

    const pStart = curve.getPoint(0);
    const pEnd = curve.getPoint(1);
    const dist = pStart.distanceTo(pEnd);

    // 3 to 5 glowing beads based on wire length
    const count = clamp(Math.round(dist / 40), 3, 5);
    // Outer ride radius slightly larger than wire tube radius so bead never clips inside
    const beadRadius = radius * 1.25;

    // Luminous bright electric color: brightened wire color blended with brilliant white
    const baseColor = new THREE.Color((wire && wire.c) || '#ffea60').clone();
    baseColor.lerp(new THREE.Color(0xffffff), 0.72);

    const beadMaterial = new THREE.MeshBasicMaterial({
      color: baseColor,
      transparent: true,
      opacity: 0.95,
      depthWrite: false
    });

    const beadMeshes = [];
    for (let k = 0; k < count; k++) {
      const mesh = new THREE.Mesh(sharedGeometries.bead, beadMaterial);
      mesh.scale.set(beadRadius, beadRadius * 1.8, beadRadius);
      mesh.visible = false;
      group.add(mesh);
      beadMeshes.push(mesh);
    }

    group.visible = false;

    return {
      group,
      beadMeshes,
      material: beadMaterial,
      count,
      radius: beadRadius,
      curve
    };
  }

  /* -------------------------------------------------------------------------
     Core Lifecycle Methods
     ------------------------------------------------------------------------- */

  /**
   * Build complete 3D wire entity (terminal plugs, tube geometry, materials, beads).
   *
   * @param {Object} wire - Circuit wire definition ({ id, a, b, c, awg, _i, _I })
   * @param {THREE.Scene} [scene] - Three.js scene (defaults to window.Devre3D.wiresGroup or scene)
   * @returns {THREE.Group} - 3D wire group
   */
  function buildWire(wire, scene) {
    if (!wire) return null;
    if (typeof THREE === 'undefined') {
      console.warn('[Devre3D.Wires] THREE is not loaded.');
      return null;
    }
    initSharedResources();

    const D3 = window.Devre3D;
    const targetParent = (D3 && D3.wiresGroup) || scene || (D3 && D3.scene);
    const wireId = wire.id || ('w_' + Math.random().toString(36).substr(2, 9));

    // Remove existing wire if already registered
    if (wiresMap.has(wireId)) {
      removeWire(wireId);
    }

    // 1. Resolve exact 3D pin world positions with zero displacement
    const startPos = getPinWorldPos(wire.a, targetParent);
    const endPos = getPinWorldPos(wire.b, targetParent);

    // 2. Intelligent terminal plug style detection (Dupont female, male pin, bare copper)
    const styleA = detectPlugStyle(wire.a, wire, 'a');
    const styleB = detectPlugStyle(wire.b, wire, 'b');

    // 3. Generate natural 3D catenary jumper wire curve
    const curve = generateWireCurve(startPos, endPos, wire, { styleA, styleB });

    // 4. Wire radius from dynamic AWG table
    const radius = getWireRadius(wire.awg);

    // 5. Create terminal plugs at both ends
    const plugA = createTerminalPlug(styleA, {
      position: startPos,
      wireColor: wire.c,
      lookAtPos: endPos,
      radius: radius
    });
    plugA.name = 'plug_start';

    const plugB = createTerminalPlug(styleB, {
      position: endPos,
      wireColor: wire.c,
      lookAtPos: startPos,
      radius: radius
    });
    plugB.name = 'plug_end';

    // 6. Tube geometry & satin insulation material
    // TubularSegments: 56 for smooth curves, radialSegments: 10 for round cross-section
    const tubeGeo = new THREE.TubeGeometry(curve, 56, radius, 10, false);
    const tubeMat = createWireMaterial(wire);
    const tubeMesh = new THREE.Mesh(tubeGeo, tubeMat);
    tubeMesh.name = 'tube_' + wireId;
    tubeMesh.castShadow = true;
    tubeMesh.receiveShadow = true;

    // Interaction tags
    tubeMesh.userData.isWire = true;
    tubeMesh.userData.wire = wire;
    tubeMesh.userData.wireId = wireId;

    // 7. Moving glowing energy beads for live current flow
    const beads = createEnergyBeads(curve, radius, wire);

    // Bundle into master wire group
    const wireGroup = new THREE.Group();
    wireGroup.name = 'wire_group_' + wireId;
    wireGroup.add(plugA);
    wireGroup.add(plugB);
    wireGroup.add(tubeMesh);
    wireGroup.add(beads.group);

    // Interaction tags on group
    wireGroup.userData = {
      isWire: true,
      wireId,
      wire,
      curve,
      radius,
      styleA,
      styleB,
      startPos: startPos.clone(),
      endPos: endPos.clone(),
      tubeMesh,
      tubeMat,
      plugA,
      plugB,
      beads,
      phase: (hashString(wireId) % 1000) / 1000,
      flowAlpha: 0.0,
      scene: targetParent
    };

    if (targetParent && typeof targetParent.add === 'function') {
      targetParent.add(wireGroup);
    }

    wiresMap.set(wireId, wireGroup);
    return wireGroup;
  }

  /**
   * Dynamic AWG Thickness Scaling:
   * Update wire AWG and rebuild tube geometry dynamically WITHOUT recreating the whole wire!
   *
   * @param {string} wireId - Wire ID
   * @param {number|string} newAwg - New American Wire Gauge (14, 16, 18, 20, 22, 24, 26, 28, 30)
   * @returns {boolean} - Success status
   */
  function setWireAWG(wireId, newAwg) {
    const group = wiresMap.get(wireId);
    if (!group || !group.userData) return false;

    const ud = group.userData;
    const numAwg = Number(newAwg) || 22;
    const newRadius = getWireRadius(numAwg);

    // Update wire data
    if (ud.wire) {
      ud.wire.awg = numAwg;
    }

    // Keep 2D document in sync
    const editor = window.DevreEditor;
    if (editor && editor.doc && Array.isArray(editor.doc.wires)) {
      const docWire = editor.doc.wires.find(w => w.id === wireId);
      if (docWire) {
        docWire.awg = numAwg;
      }
    }

    // Update geometry dynamically without rebuilding plugs or whole group
    ud.radius = newRadius;
    if (ud.tubeMesh) {
      if (ud.tubeMesh.geometry) {
        ud.tubeMesh.geometry.dispose();
      }
      ud.tubeMesh.geometry = new THREE.TubeGeometry(ud.curve, 56, newRadius, 10, false);
    }

    // Update beads scaling
    if (ud.beads) {
      ud.beads.radius = newRadius * 1.25;
      const br = ud.beads.radius;
      if (Array.isArray(ud.beads.beadMeshes)) {
        ud.beads.beadMeshes.forEach(mesh => {
          mesh.scale.set(br, br * 1.8, br);
        });
      }
    }

    return true;
  }

  /**
   * Update an existing 3D wire entity (geometry, color, AWG, positions, current).
   *
   * @param {THREE.Group|string} wireMesh - 3D wire group or wire id
   * @param {Object} wire - Updated wire data
   * @returns {THREE.Group} - Updated wire group
   */
  function updateWire(wireMesh, wire) {
    let group = wireMesh;
    if (typeof wireMesh === 'string') {
      group = wiresMap.get(wireMesh);
    }
    if (!group && wire && wire.id) {
      group = wiresMap.get(wire.id);
    }
    if (!group || !group.userData) {
      if (wire) return buildWire(wire);
      return null;
    }

    const ud = group.userData;
    const w = wire || ud.wire;
    ud.wire = w;

    const activeScene = ud.scene || (window.Devre3D && window.Devre3D.wiresGroup) || (window.Devre3D && window.Devre3D.scene);

    // Check if pin positions moved
    const newStart = getPinWorldPos(w.a, activeScene);
    const newEnd = getPinWorldPos(w.b, activeScene);
    const posChanged = ud.startPos.distanceToSquared(newStart) > 0.01 ||
                       ud.endPos.distanceToSquared(newEnd) > 0.01;

    // Check if AWG changed
    const newRadius = getWireRadius(w.awg);
    const radiusChanged = Math.abs(newRadius - ud.radius) > 0.01;

    // Check if terminal styles changed
    const newStyleA = detectPlugStyle(w.a, w, 'a');
    const newStyleB = detectPlugStyle(w.b, w, 'b');
    const styleChanged = (newStyleA !== ud.styleA) || (newStyleB !== ud.styleB);

    if (posChanged || radiusChanged || styleChanged) {
      ud.startPos.copy(newStart);
      ud.endPos.copy(newEnd);
      ud.radius = newRadius;
      ud.styleA = newStyleA;
      ud.styleB = newStyleB;

      // Update terminal plugs if style changed or position moved
      if (styleChanged) {
        group.remove(ud.plugA);
        group.remove(ud.plugB);

        ud.plugA = createTerminalPlug(newStyleA, {
          position: newStart,
          wireColor: w.c,
          lookAtPos: newEnd,
          radius: newRadius
        });
        ud.plugB = createTerminalPlug(newStyleB, {
          position: newEnd,
          wireColor: w.c,
          lookAtPos: newStart,
          radius: newRadius
        });

        group.add(ud.plugA);
        group.add(ud.plugB);
      } else {
        ud.plugA.position.copy(newStart);
        ud.plugB.position.copy(newEnd);

        // Update plug yaw orientation
        const dx = newEnd.x - newStart.x;
        const dz = newEnd.z - newStart.z;
        if (Math.hypot(dx, dz) > 1e-4) {
          ud.plugA.rotation.y = Math.atan2(dx, dz);
          ud.plugB.rotation.y = Math.atan2(-dx, -dz);
        }
      }

      // Recompute catenary curve
      const newCurve = generateWireCurve(newStart, newEnd, w, { styleA: newStyleA, styleB: newStyleB });
      ud.curve = newCurve;

      // Rebuild tube geometry
      ud.tubeMesh.geometry.dispose();
      ud.tubeMesh.geometry = new THREE.TubeGeometry(newCurve, 56, newRadius, 10, false);

      // Update beads curve & radius
      ud.beads.curve = newCurve;
      ud.beads.radius = newRadius * 1.25;
      for (let i = 0; i < ud.beads.beadMeshes.length; i++) {
        const br = ud.beads.radius;
        ud.beads.beadMeshes[i].scale.set(br, br * 1.8, br);
      }
    }

    // Check color change
    if (w.c) {
      const col = new THREE.Color(w.c);
      ud.tubeMat.color.copy(col);

      const beadCol = col.clone().lerp(new THREE.Color(0xffffff), 0.72);
      ud.beads.material.color.copy(beadCol);
    }

    return group;
  }

  /**
   * Live Visual Current Flow Animation:
   * Advances traveling glowing energy beads and pulsing wire emissive glow.
   *
   * @param {number} [dt=0.016] - Time step in seconds
   */
  function updateAllWires(dt) {
    const delta = typeof dt === 'number' && dt > 0 ? dt : 0.016;
    globalAnimTime += delta;

    wiresMap.forEach(wireGroup => {
      const ud = wireGroup.userData;
      if (!ud || !ud.wire) return;

      const w = ud.wire;
      // Current in Amperes from 2D circuit simulation engine
      const I = typeof w._i === 'number'
        ? w._i
        : (typeof w._I === 'number' ? w._I : 0);
      const absI = Math.abs(I);
      const isFlowing = absI > 0.0001;

      const beads = ud.beads;
      const tubeMat = ud.tubeMat;

      // Smooth fade transition for current flow
      const targetAlpha = isFlowing ? 1.0 : 0.0;
      ud.flowAlpha = (ud.flowAlpha === undefined)
        ? targetAlpha
        : THREE.MathUtils.lerp(ud.flowAlpha, targetAlpha, clamp(delta * 8.0, 0, 1));
      if (ud.flowAlpha < 0.005) {
        ud.flowAlpha = 0.0;
      }

      if (ud.flowAlpha > 0 && beads) {
        // Flow direction matches current sign: positive flows A -> B, negative flows B -> A
        const dir = I >= 0 ? 1 : -1;
        // Speed scales dynamically with current magnitude (capped smoothly)
        const speed = clamp(0.4 + Math.log10(1 + absI * 25) * 0.85, 0.35, 3.8);

        // Advance phase
        ud.phase = (ud.phase + dir * speed * delta) % 1.0;
        if (ud.phase < 0) ud.phase += 1.0;

        beads.group.visible = true;
        beads.material.opacity = 0.95 * ud.flowAlpha;

        const count = beads.count;
        const curve = ud.curve;

        // Position glowing energy beads along the curve
        for (let k = 0; k < count; k++) {
          const mesh = beads.beadMeshes[k];
          if (!mesh) continue;

          // Clamped parameter [0.06, 0.94] so beads stay between plug collar exits
          const rawT = (ud.phase + k / count) % 1.0;
          const t = 0.06 + rawT * 0.88;
          const pt = curve.getPointAt(t);
          const tangent = curve.getTangentAt(t);

          mesh.position.copy(pt);
          mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), tangent);
          mesh.visible = true;

          // Luminous pulsing laser bead scale
          const pulse = 1.0 + 0.18 * Math.sin(globalAnimTime * 10 + k * 2.0);
          const br = beads.radius * pulse * ud.flowAlpha;
          mesh.scale.set(br, br * 1.8, br);
        }

        // Wire insulation glowing emissive pulse
        if (tubeMat) {
          tubeMat.emissive.copy(tubeMat.color);
          const pulse = 0.5 + 0.5 * Math.sin(globalAnimTime * 8);
          const intensity = clamp(0.25 + Math.min(absI * 0.4, 0.5), 0.2, 0.7) * pulse;
          tubeMat.emissiveIntensity = intensity * ud.flowAlpha;
        }
      } else {
        // Zero current: completely hidden & clean fade-out
        if (beads) {
          beads.group.visible = false;
          for (let k = 0; k < beads.beadMeshes.length; k++) {
            beads.beadMeshes[k].visible = false;
          }
        }
        if (tubeMat) {
          tubeMat.emissiveIntensity = 0.0;
        }
      }
    });
  }

  /**
   * Remove and dispose a single wire entity.
   */
  function removeWire(wireId) {
    const group = wiresMap.get(wireId);
    if (!group) return;

    wiresMap.delete(wireId);

    if (group.parent) {
      group.parent.remove(group);
    }

    // Dispose unique geometries and materials
    group.traverse(child => {
      if (child.geometry &&
          child.geometry !== sharedGeometries.housing &&
          child.geometry !== sharedGeometries.notch &&
          child.geometry !== sharedGeometries.strainRelief &&
          child.geometry !== sharedGeometries.femaleCrimp &&
          child.geometry !== sharedGeometries.malePin &&
          child.geometry !== sharedGeometries.copperCore &&
          child.geometry !== sharedGeometries.ferruleCollar &&
          child.geometry !== sharedGeometries.bead) {
        child.geometry.dispose();
      }
      if (child.material) {
        if (Array.isArray(child.material)) {
          child.material.forEach(m => m.dispose && m.dispose());
        } else if (child.material !== sharedMaterials.defaultHousing &&
                   child.material !== sharedMaterials.silverCrimp &&
                   child.material !== sharedMaterials.goldPin &&
                   child.material !== sharedMaterials.bareCopper &&
                   child.material !== sharedMaterials.ferruleSleeve &&
                   child.material !== sharedMaterials.notch &&
                   child.material !== sharedMaterials.strainRelief) {
          child.material.dispose();
        }
      }
    });
  }

  /**
   * Remove and dispose all active wires.
   */
  function clearWires() {
    const ids = Array.from(wiresMap.keys());
    ids.forEach(id => removeWire(id));
    wiresMap.clear();
  }

  /**
   * Get wire group by ID.
   */
  function getWire(wireId) {
    return wiresMap.get(wireId) || null;
  }

  /**
   * Get all active wire groups.
   */
  function getAllWires() {
    return Array.from(wiresMap.values());
  }

  /**
   * Batch build multiple wires.
   */
  function buildAllWires(wires, scene) {
    if (!Array.isArray(wires)) return [];
    return wires.map(w => buildWire(w, scene)).filter(Boolean);
  }

  /**
   * Synchronize 3D wires with 2D Devre document (doc.wires).
   */
  function syncWithDoc(doc, scene) {
    if (!doc || !Array.isArray(doc.wires)) return;
    const currentIds = new Set(doc.wires.map(w => w.id));

    // Remove obsolete wires
    for (const [id] of wiresMap) {
      if (!currentIds.has(id)) {
        removeWire(id);
      }
    }

    // Build or update wires
    doc.wires.forEach(w => {
      if (wiresMap.has(w.id)) {
        updateWire(wiresMap.get(w.id), w);
      } else {
        buildWire(w, scene);
      }
    });
  }

  /* -------------------------------------------------------------------------
     UI Hooks: #dv-awg and Inspector AWG Selectors
     ------------------------------------------------------------------------- */

  function initUIHooks() {
    // 1. Hook into toolbar AWG selector (#dv-awg)
    const awgSelect = document.getElementById('dv-awg');
    if (awgSelect && !awgSelect._hookedDevre3DWires) {
      awgSelect.addEventListener('change', (e) => {
        const awgVal = Number(e.target.value);
        const editor = window.DevreEditor;
        const selWireId = editor ? (editor.selWire || (editor.selectedWire && editor.selectedWire.id)) : null;
        if (selWireId && awgVal) {
          setWireAWG(selWireId, awgVal);
        }
      });
      awgSelect._hookedDevre3DWires = true;
    }

    // 2. Hook into inspector AWG buttons ([data-awg])
    document.addEventListener('click', (e) => {
      const btn = e.target.closest('[data-awg]');
      if (btn) {
        const awgVal = Number(btn.dataset.awg);
        const editor = window.DevreEditor;
        const selWireId = editor ? (editor.selWire || (editor.selectedWire && editor.selectedWire.id)) : null;
        if (selWireId && awgVal) {
          setWireAWG(selWireId, awgVal);
        }
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initUIHooks);
  } else {
    initUIHooks();
  }

  /* -------------------------------------------------------------------------
     Public API
     ------------------------------------------------------------------------- */

  const WiresAPI = {
    // Core Lifecycle
    buildWire,
    updateWire,
    setWireAWG,
    clearWires,
    updateAllWires,
    update: updateAllWires,

    // Query & Batch
    getWire,
    getAllWires,
    buildAllWires,
    removeWire,
    syncWithDoc,
    sync: function(wiresOrDoc, scene) {
      if (Array.isArray(wiresOrDoc)) {
        return syncWithDoc({ wires: wiresOrDoc }, scene);
      }
      return syncWithDoc(wiresOrDoc || window.DevreEditor?.doc, scene);
    },
    organizeWires,

    // Mechanics & Generators
    getPinWorldPos,
    generateWireCurve,
    detectPlugStyle,
    createTerminalPlug,
    createDupontPlug,
    createWireMaterial,
    getWireRadius,
    AWG_RADII,

    // Configuration
    config: {
      archMode: false,
      liftHeight: 12.0,
      floorY: 3.0
    }
  };

  /**
   * 3D kablo yaylarını optimize eder, üst üste binmeleri engeller ve ferah dizilim sağlar.
   */
  function organizeWires() {
    if (typeof THREE === 'undefined') return;
    const all = Array.from(wiresMap.values());
    if (!all.length) return;

    // 1. Demetleri grupla
    const bundles = new Map();
    all.forEach(wireEntry => {
      const wireData = wireEntry.userData.wire;
      if (!wireData) return;
      const s = getPinWorldPos(wireData.a);
      const e = getPinWorldPos(wireData.b);
      wireEntry._startPos = s;
      wireEntry._endPos = e;

      const partKey = (wireData.a && wireData.b && wireData.a.p != null && wireData.b.p != null)
        ? [wireData.a.p, wireData.b.p].sort().join('::')
        : null;
      const k1 = `${Math.round(s.x / 35) * 35},${Math.round(s.z / 35) * 35}__${Math.round(e.x / 35) * 35},${Math.round(e.z / 35) * 35}`;
      const k2 = `${Math.round(e.x / 35) * 35},${Math.round(e.z / 35) * 35}__${Math.round(s.x / 35) * 35},${Math.round(s.z / 35) * 35}`;
      const locKey = k1 < k2 ? k1 : k2;
      const bKey = partKey || locKey;

      let b = bundles.get(bKey);
      if (!b) bundles.set(bKey, b = []);
      b.push(wireEntry);
    });

    // 2. Her demette yay yüksekliklerini ve yanal yayılımı güncelle
    bundles.forEach(bundle => {
      bundle.sort((w1, w2) => {
        const p1 = w1._startPos || { x: 0, z: 0 };
        const p2 = w2._startPos || { x: 0, z: 0 };
        return (p1.x + p1.z) - (p2.x + p2.z);
      });

      const count = bundle.length;
      bundle.forEach((wireEntry, wireIdx) => {
        const wireData = wireEntry.userData.wire;
        const startPos = wireEntry._startPos;
        const endPos = wireEntry._endPos;
        const styleA = detectPlugStyle(wireData.a, wireData, 'a');
        const styleB = detectPlugStyle(wireData.b, wireData, 'b');

        const newCurve = generateWireCurve(startPos, endPos, wireData, {
          styleA,
          styleB,
          wireIdx,
          bundleCount: count
        });

        const radius = getWireRadius(wireData.awg);
        const newGeom = new THREE.TubeGeometry(newCurve, 64, radius, 12, false);
        const tubeMesh = wireEntry.getObjectByName('wire_tube');
        if (tubeMesh) {
          tubeMesh.geometry.dispose();
          tubeMesh.geometry = newGeom;
        }
        wireEntry.userData.curve = newCurve;
      });
    });

    if (window.Devre3D && typeof window.Devre3D.showPinTip === 'function') {
      window.Devre3D.showPinTip('⚡ 3D Kablolar düzenlendi: Ferah ve temassız katenar yayları uygulandı.');
      setTimeout(() => { if (window.Devre3D.hidePinTip) window.Devre3D.hidePinTip(); }, 2500);
    }
  }

  window.Devre3D.Wires = WiresAPI;
  window.Devre3D.Wires.organizeWires = organizeWires;
  window.Devre3D.organizeWires = organizeWires;
  window.Devre3D.setWireAWG = setWireAWG;

})();
