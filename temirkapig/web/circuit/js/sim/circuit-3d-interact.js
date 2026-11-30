/* ======================================================================
   Devre 3D Simülatörü · Etkileşim ve Canlı Simülasyon Senkronizasyonu
   - Raycasting: Pin, parça, buton, anahtar, potansiyometre ve kablo algılama
   - Vurgulama: Emissive parıltı ve seçim kutusu
   - 3B Yüzen HTML İpucu (Tooltip): Gerilim, akım, mod, RPM ve canlı durum
   - Fiziksel Etkileşim:
     * Tact buton: 1.2 mm aşağı basılma animasyonu + simülasyon tetikleme
     * Anahtar (SPST/SPDT/Limit): Kol / sürgü geçiş animasyonu + toggle
     * Pot / Trimpot / Enkoder: Mil çevirme sürüklemesi (drag) + P.p.pos senkronu
     * Parça Seçimi: Devre Editörü #dv-ins paneliyle tam çift yönlü senkron
   - Canlı Simülasyon Senkronizasyon Döngüsü:
     * Özel update(P, THREE, dt) çağrısı
     * Motorlar: DC, BLDC, Step, Servo açı (ang) ve RPM dönüşü
     * LED'ler: Akıma göre fotogerçekçi emissive ışık ve PointLight parlama
     * Ekranlar: 7-Segment LED segmentleri, LCD 16x2 ve OLED SSD1306 tuval dokusu
     * Röleler: Bobin enerjilendiğinde kontak kolu tıklama hareketi
   ====================================================================== */

(function () {
  'use strict';

  window.Devre3D = window.Devre3D || {};

  const D = window.Devre || {};
  const si = D.si || ((v, u) => (v != null && isFinite(v) ? (v >= 1 ? v.toFixed(2) + ' ' + (u || '') : (v * 1000).toFixed(1) + ' m' + (u || '')) : '—'));
  const fx = D.fx || ((v, d = 2) => (v != null && isFinite(v) ? Number(v).toFixed(d) : '—'));
  const esc = D.esc || (s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])));

  /* ---------------- Renk & Sabitler ---------------- */
  const LED_COLORS = {
    kirmizi: 0xff3b30,
    yesil: 0x34c759,
    sari: 0xffcc00,
    mavi: 0x007aff,
    beyaz: 0xf5f5f7,
    turuncu: 0xff9500,
    mor: 0xaf52de,
    ir: 0x552233
  };

  /* ======================================================================
     INTERACT CONTROLLER
     ====================================================================== */
  class InteractController {
    constructor() {
      this.domElement = null;
      this.camera = null;
      this.scene = null;
      this.renderer = null;

      this.raycaster = null;
      this.mouse = null;
      this.rawMouse = { x: 0, y: 0 };
      this.isInitialized = false;

      // Etkileşim durumu
      this.hovered = null; // { type, part, pinIndex, pinData, wire, mesh, rootObject, point }
      this.selectedPartId = null;
      this.activePressedButton = null; // { part, capMesh, restY, amount }
      this.activeDragKnob = null; // { part, knobMesh, startY, startVal, sensitivity }
      this.activeToggleSwitch = null;

      // Vurgulama saklama alanı
      this.highlightedMaterials = new Map();
      this.selectionBox = null;

      // HTML İpucu (Tooltip)
      this.tipEl = null;

      // WebAudio ses üreteci
      this.audioCtx = null;

      // Event listener referansları (temizleme için)
      this.boundHandlers = {};
    }

    /* ---------------- Yaşam Döngüsü (Lifecycle) ---------------- */
    init(arg1, arg2, arg3, arg4) {
      if (this.isInitialized) {
        this.dispose();
      }

      const THREE = window.THREE;
      if (!THREE) {
        console.warn('[Devre3D.Interact] THREE nesnesi bulunamadı!');
        return this;
      }

      // Esnek argüman desteği: init(scene, camera, renderer, container) veya init(domElement, camera, scene, renderer)
      if (arg1 && arg1.isScene) {
        this.scene = arg1;
        this.camera = arg2;
        this.renderer = arg3;
        this.domElement = arg4 || (arg3 && arg3.domElement) || (window.Devre3D && window.Devre3D.container);
      } else {
        this.domElement = arg1 || (window.Devre3D && (window.Devre3D.container || window.Devre3D.domElement)) || document.getElementById('dv-stage');
        this.camera = arg2 || (window.Devre3D && window.Devre3D.camera);
        this.scene = arg3 || (window.Devre3D && window.Devre3D.scene);
        this.renderer = (arg4 && arg4.renderer) || (window.Devre3D && window.Devre3D.renderer);
      }

      // Eğer domElement hala atanmadıysa renderer.domElement'e bağlan
      if (!this.domElement && this.renderer && this.renderer.domElement) {
        this.domElement = this.renderer.domElement;
      }

      // circuit-3d-scene.js içindeki basit ipucu varsa gizle, zengin ipucu devreye girsin
      const oldPinTip = document.getElementById('dv-3d-pin-tip');
      if (oldPinTip) {
        oldPinTip.style.display = 'none';
      }

      this.raycaster = new THREE.Raycaster();
      this.mouse = new THREE.Vector2(-9999, -9999);

      // Raycaster hassasiyeti
      this.raycaster.params.Line = { threshold: 0.6 };
      this.raycaster.params.Points = { threshold: 0.6 };

      // HTML İpucu Elemanını Kur
      this.initTooltip();

      // Seçim Çerçevesini Kur
      this.initSelectionBox();

      // Olay Dinleyicilerini Bağla
      if (this.domElement) {
        this.bindEvents();
      }

      this.isInitialized = true;
      window.Devre3D.Interact = this;
      return this;
    }

    dispose() {
      this.unbindEvents();
      this.clearHighlight();

      if (this.tipEl && this.tipEl.parentNode) {
        this.tipEl.parentNode.removeChild(this.tipEl);
      }
      this.tipEl = null;

      if (this.selectionBox && this.selectionBox.parent) {
        this.selectionBox.parent.remove(this.selectionBox);
        if (this.selectionBox.geometry) this.selectionBox.geometry.dispose();
        if (this.selectionBox.material) this.selectionBox.material.dispose();
      }
      this.selectionBox = null;

      this.activePressedButton = null;
      this.activeDragKnob = null;
      this.hovered = null;
      this.isInitialized = false;
    }

    /* ---------------- CSS & HTML İpucu (Tooltip) ---------------- */
    initTooltip() {
      // Özel Tooltip Stili
      if (!document.getElementById('dv-3d-tooltip-style')) {
        const style = document.createElement('style');
        style.id = 'dv-3d-tooltip-style';
        style.textContent = `
          .dv-3d-tip {
            position: absolute;
            z-index: 10000;
            pointer-events: none;
            display: none;
            min-width: 140px;
            max-width: 280px;
            padding: 8px 12px;
            background: rgba(15, 23, 42, 0.94);
            backdrop-filter: blur(8px);
            -webkit-backdrop-filter: blur(8px);
            border: 1px solid rgba(56, 189, 248, 0.25);
            border-radius: 8px;
            box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.5), 0 0 15px rgba(56, 189, 248, 0.15);
            color: #f1f5f9;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            font-size: 11.5px;
            line-height: 1.4;
            transition: opacity 0.12s ease;
            box-sizing: border-box;
          }
          .dv-3d-tip .tip-hdr {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
            padding-bottom: 4px;
            margin-bottom: 5px;
          }
          .dv-3d-tip .tip-ref {
            font-weight: 700;
            color: #38bdf8;
            font-size: 12.5px;
            letter-spacing: 0.3px;
          }
          .dv-3d-tip .tip-name {
            color: #94a3b8;
            font-size: 11px;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
          }
          .dv-3d-tip .tip-pin-tag {
            background: #0284c7;
            color: #fff;
            padding: 1px 6px;
            border-radius: 4px;
            font-size: 10.5px;
            font-weight: 600;
          }
          .dv-3d-tip .tip-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin: 2px 0;
            gap: 12px;
          }
          .dv-3d-tip .tip-k {
            color: #94a3b8;
          }
          .dv-3d-tip .tip-v {
            color: #f8fafc;
            font-weight: 500;
          }
          .dv-3d-tip .tip-num {
            font-variant-numeric: tabular-nums;
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
          }
          .dv-3d-tip .tip-volt {
            color: #38bdf8;
            font-weight: 600;
          }
          .dv-3d-tip .tip-curr {
            color: #facc15;
            font-weight: 600;
          }
          .dv-3d-tip .tip-ok {
            color: #4ade80;
          }
          .dv-3d-tip .tip-warn {
            color: #fb923c;
          }
          .dv-3d-tip .tip-bad {
            color: #f87171;
            font-weight: 600;
            background: rgba(239, 68, 68, 0.15);
            padding: 3px 6px;
            border-radius: 4px;
            margin-top: 4px;
          }
          .dv-3d-tip .tip-hint {
            font-size: 10px;
            color: #64748b;
            margin-top: 5px;
            border-top: 1px dashed rgba(255, 255, 255, 0.08);
            padding-top: 3px;
          }
        `;
        document.head.appendChild(style);
      }

      // Tooltip kapsayıcısı
      this.tipEl = document.getElementById('dv-3d-tooltip');
      if (!this.tipEl) {
        this.tipEl = document.createElement('div');
        this.tipEl.id = 'dv-3d-tooltip';
        this.tipEl.className = 'dv-3d-tip';
        const parent = (this.domElement && this.domElement.parentElement) || document.body;
        parent.appendChild(this.tipEl);
      }
    }

    /* ---------------- Seçim Çerçevesi (Selection Highlight) ---------------- */
    initSelectionBox() {
      const THREE = window.THREE;
      if (!THREE || !this.scene) return;

      const geom = new THREE.BoxGeometry(1, 1, 1);
      const mat = new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        wireframe: true,
        transparent: true,
        opacity: 0.65,
        depthTest: true
      });
      this.selectionBox = new THREE.Mesh(geom, mat);
      this.selectionBox.visible = false;
      this.selectionBox.userData.ignoreRaycast = true;
      this.scene.add(this.selectionBox);
    }

    /* ---------------- Olay Dinleyicileri (Event Listeners) ---------------- */
    bindEvents() {
      const el = this.domElement;
      if (!el) return;

      this.boundHandlers = {
        pointermove: this.onPointerMove.bind(this),
        pointerdown: this.onPointerDown.bind(this),
        pointerup: this.onPointerUp.bind(this),
        pointercancel: this.onPointerCancel.bind(this),
        pointerleave: this.onPointerLeave.bind(this),
        click: this.onClick.bind(this)
      };

      el.addEventListener('pointermove', this.boundHandlers.pointermove, { passive: false });
      el.addEventListener('pointerdown', this.boundHandlers.pointerdown, { passive: false });
      window.addEventListener('pointerup', this.boundHandlers.pointerup, { passive: false });
      window.addEventListener('pointercancel', this.boundHandlers.pointercancel, { passive: false });
      el.addEventListener('pointerleave', this.boundHandlers.pointerleave, { passive: false });
      el.addEventListener('click', this.boundHandlers.click, { passive: false });
    }

    unbindEvents() {
      const el = this.domElement;
      if (el && this.boundHandlers.pointermove) {
        el.removeEventListener('pointermove', this.boundHandlers.pointermove);
        el.removeEventListener('pointerdown', this.boundHandlers.pointerdown);
        el.removeEventListener('pointerleave', this.boundHandlers.pointerleave);
        el.removeEventListener('click', this.boundHandlers.click);
      }
      if (this.boundHandlers.pointerup) {
        window.removeEventListener('pointerup', this.boundHandlers.pointerup);
        window.removeEventListener('pointercancel', this.boundHandlers.pointercancel);
      }
      this.boundHandlers = {};
    }

    /* ---------------- Koordinat Dönüşümü ---------------- */
    updateMouseCoordinates(e) {
      if (!this.domElement) return;
      const rect = this.domElement.getBoundingClientRect();
      this.rawMouse.x = e.clientX - rect.left;
      this.rawMouse.y = e.clientY - rect.top;
      this.mouse.x = (this.rawMouse.x / rect.width) * 2 - 1;
      this.mouse.y = -(this.rawMouse.y / rect.height) * 2 + 1;
    }

    /* ---------------- Raycasting & Nesne Tespiti ---------------- */
    getRaycastCandidates() {
      const candidates = [];

      // 1. Devre parçaları (Devre3D.partObjects)
      const partObjs = this.getPartObjects();
      for (let i = 0; i < partObjs.length; i++) {
        const obj = partObjs[i];
        if (obj && obj.visible !== false) {
          candidates.push(obj);
        }
      }

      // 2. Devre kabloları (Devre3D.wireObjects)
      const wireObjs = this.getWireObjects();
      for (let i = 0; i < wireObjs.length; i++) {
        const obj = wireObjs[i];
        if (obj && obj.visible !== false) {
          candidates.push(obj);
        }
      }

      // 3. Sahne genelinde breadboard veya etkileşimli nesneler
      if (!candidates.length && this.scene) {
        const partsGroup = this.scene.getObjectByName('parts') || this.scene.getObjectByName('components');
        if (partsGroup) candidates.push(partsGroup);
      }

      return candidates;
    }

    getPartObjects() {
      const list = [];
      const set = new Set();

      const addObj = obj => {
        if (obj && !set.has(obj)) {
          set.add(obj);
          list.push(obj);
        }
      };

      // 1. circuit-3d-scene.js: partMeshes Map
      if (window.Devre3D && window.Devre3D.partMeshes instanceof Map) {
        window.Devre3D.partMeshes.forEach(item => {
          if (item && item.group) addObj(item.group);
          else if (item && item.isObject3D) addObj(item);
        });
      }

      // 2. partsGroup çocukları
      if (window.Devre3D && window.Devre3D.partsGroup && window.Devre3D.partsGroup.children) {
        window.Devre3D.partsGroup.children.forEach(addObj);
      }

      // 3. Devre3D.partObjects
      const p = window.Devre3D && window.Devre3D.partObjects;
      if (p) {
        if (Array.isArray(p)) p.forEach(addObj);
        else if (p instanceof Map) p.forEach(addObj);
        else if (typeof p === 'object') Object.values(p).forEach(addObj);
      }

      return list;
    }

    getWireObjects() {
      const list = [];
      const set = new Set();

      const addObj = obj => {
        if (obj && !set.has(obj)) {
          set.add(obj);
          list.push(obj);
        }
      };

      // 1. circuit-3d-wires.js: Devre3D.Wires.getAllWires()
      if (window.Devre3D && window.Devre3D.Wires && typeof window.Devre3D.Wires.getAllWires === 'function') {
        const wires = window.Devre3D.Wires.getAllWires();
        if (Array.isArray(wires)) wires.forEach(addObj);
      }

      // 2. wiresGroup çocukları
      if (window.Devre3D && window.Devre3D.wiresGroup && window.Devre3D.wiresGroup.children) {
        window.Devre3D.wiresGroup.children.forEach(addObj);
      }

      // 3. Devre3D.wireObjects
      const w = window.Devre3D && window.Devre3D.wireObjects;
      if (w) {
        if (Array.isArray(w)) w.forEach(addObj);
        else if (w instanceof Map) w.forEach(addObj);
        else if (typeof w === 'object') Object.values(w).forEach(addObj);
      }

      return list;
    }

    raycast(e) {
      const THREE = window.THREE;
      if (!THREE || !this.camera || !this.scene) return null;

      this.updateMouseCoordinates(e);
      this.raycaster.setFromCamera(this.mouse, this.camera);

      const candidates = this.getRaycastCandidates();
      if (!candidates.length) return null;

      const intersects = this.raycaster.intersectObjects(candidates, true);
      for (let i = 0; i < intersects.length; i++) {
        const hit = intersects[i];
        if (!hit.object || hit.object.userData.ignoreRaycast) continue;
        if (hit.object === this.selectionBox) continue;

        const resolved = this.resolveHitTarget(hit);
        if (resolved) {
          resolved.hit = hit;
          resolved.point = hit.point;
          return resolved;
        }
      }

      return null;
    }

    /**
     * Hit olan mesh'i hiyerarşi boyunca inceleyerek ne olduğunu çözer:
     * Pin, buton başlığı, anahtar kolu, potansiyometre mili, kablo veya parça gövdesi.
     */
    resolveHitTarget(hit) {
      const mesh = hit.object;
      let curr = mesh;

      let isPin = false;
      let pinIndex = null;
      let pinData = null;
      let isButton = false;
      let isSwitch = false;
      let isKnob = false;
      let isWire = false;
      let wire = null;
      let part = null;
      let rootObject = null;

      // Yukarı doğru hiyerarşik tarama
      while (curr && curr !== this.scene) {
        const ud = curr.userData || {};

        // Pin Tespiti
        if (ud.isPin || ud.pinIndex !== undefined || (curr.name && curr.name.startsWith('pin_'))) {
          isPin = true;
          pinIndex = ud.pinIndex != null ? ud.pinIndex : (ud.i != null ? ud.i : parseInt(curr.name.replace('pin_', ''), 10));
          pinData = ud.pin;
        }

        // Buton Başlığı Tespiti
        if (ud.isButtonCap || ud.interactive === 'button' || curr.name === 'button_cap' || (curr.name && (curr.name.includes('cap') || curr.name.includes('plunger')))) {
          isButton = true;
        }

        // Anahtar Kolu / Sürgü Tespiti
        if (ud.isSwitchLever || ud.interactive === 'switch' || curr.name === 'switch_lever' || (curr.name && (curr.name.includes('lever') || curr.name.includes('slider') || curr.name.includes('rocker')))) {
          isSwitch = true;
        }

        // Potansiyometre / Enkoder Mili Tespiti
        if (ud.isKnob || ud.interactive === 'knob' || curr.name === 'knob' || curr.name === 'shaft' || (curr.name && curr.name.includes('knob'))) {
          isKnob = true;
        }

        // Kablo Tespiti
        if (ud.isWire || ud.wire || ud.w || (curr.name && curr.name.startsWith('wire_'))) {
          isWire = true;
          wire = ud.wire || ud.w;
        }

        // Parça Kökü Tespiti
        if (ud.part || ud.P || ud.id) {
          part = ud.part || ud.P;
          if (!part && ud.id && window.DevreEditor?.doc?.byId) {
            part = window.DevreEditor.doc.byId[ud.id];
          }
          rootObject = curr;
          break;
        }

        curr = curr.parent;
      }

      // Parça bulunduysa ve pinData eksikse kütüphaneden eşle
      if (part && isPin && pinIndex != null && !pinData) {
        const lib = D.LIB && D.LIB[part.type];
        if (lib && lib.pins && lib.pins[pinIndex]) {
          pinData = lib.pins[pinIndex];
        }
      }

      // Parça tipine göre etkileşimli kontrol fallback tespiti
      if (part && !isButton && !isSwitch && !isKnob && !isPin) {
        const type = part.type;
        if (type === 'buton' || type === 'buton4' || type === 'buton-latch') {
          isButton = true;
        } else if (type === 'anahtar' || type === 'anahtar-spdt' || type === 'rocker-switch' || type === 'limit' || type === 'reed') {
          isSwitch = true;
        } else if (type === 'pot' || type === 'trimpot') {
          isKnob = true;
        }
      }

      if (isPin) {
        return { type: 'pin', part, pinIndex, pinData, mesh, rootObject };
      }
      if (isButton) {
        return { type: 'button', part, mesh, rootObject };
      }
      if (isSwitch) {
        return { type: 'switch', part, mesh, rootObject };
      }
      if (isKnob) {
        return { type: 'knob', part, mesh, rootObject };
      }
      if (isWire) {
        return { type: 'wire', wire, mesh, rootObject: curr || mesh };
      }
      if (part) {
        return { type: 'part', part, mesh, rootObject };
      }

      return null;
    }

    /* ---------------- Vurgulama (Hover Highlight) ---------------- */
    highlight(target) {
      if (!target) {
        this.clearHighlight();
        return;
      }

      // Aynı nesne zaten vurgulanmışsa tekrar uygulama
      if (this.hovered && this.hovered.mesh === target.mesh) return;

      this.clearHighlight();

      let highlightMesh = target.mesh;
      let color = 0x38bdf8;
      let intensity = 0.5;

      if (target.type === 'pin') {
        color = 0x00f0ff;
        intensity = 0.85;
      } else if (target.type === 'button' || target.type === 'switch') {
        color = 0xf59e0b;
        intensity = 0.65;
      } else if (target.type === 'knob') {
        color = 0x10b981;
        intensity = 0.65;
      } else if (target.type === 'wire') {
        color = 0x60a5fa;
        intensity = 0.6;
      } else if (target.type === 'part') {
        color = 0x38bdf8;
        intensity = 0.35;
      }

      this.applyEmissiveGlow(highlightMesh, color, intensity);
    }

    applyEmissiveGlow(mesh, colorHex, intensity) {
      if (!mesh) return;

      mesh.traverse(child => {
        if (child.isMesh && child.material) {
          const mats = Array.isArray(child.material) ? child.material : [child.material];
          mats.forEach(mat => {
            if (!this.highlightedMaterials.has(mat)) {
              this.highlightedMaterials.set(mat, {
                emissive: mat.emissive ? mat.emissive.clone() : null,
                emissiveIntensity: mat.emissiveIntensity != null ? mat.emissiveIntensity : 0,
                color: mat.color ? mat.color.clone() : null
              });
            }

            if (mat.emissive) {
              mat.emissive.setHex(colorHex);
              mat.emissiveIntensity = intensity;
            } else if (mat.color) {
              mat.color.offsetHSL(0, 0, 0.18);
            }
          });
        }
      });
    }

    clearHighlight() {
      this.highlightedMaterials.forEach((orig, mat) => {
        if (orig.emissive && mat.emissive) {
          mat.emissive.copy(orig.emissive);
          mat.emissiveIntensity = orig.emissiveIntensity;
        } else if (orig.color && mat.color) {
          mat.color.copy(orig.color);
        }
      });
      this.highlightedMaterials.clear();
    }

    /* ---------------- İpucu Gösterimi (Tooltip Display) ---------------- */
    showTooltip(target) {
      if (!this.tipEl || !target) {
        this.hideTooltip();
        return;
      }

      let html = '';

      if (target.type === 'pin') {
        html = this.formatPinTooltip(target.part, target.pinIndex, target.pinData);
      } else if (target.type === 'button') {
        html = this.formatButtonTooltip(target.part);
      } else if (target.type === 'switch') {
        html = this.formatSwitchTooltip(target.part);
      } else if (target.type === 'knob') {
        html = this.formatKnobTooltip(target.part);
      } else if (target.type === 'wire') {
        html = this.formatWireTooltip(target.wire);
      } else if (target.type === 'part') {
        html = this.formatPartTooltip(target.part);
      }

      if (!html) {
        this.hideTooltip();
        return;
      }

      this.tipEl.innerHTML = html;
      this.tipEl.style.display = 'block';
      this.positionTooltip(target.point);
    }

    hideTooltip() {
      if (this.tipEl) {
        this.tipEl.style.display = 'none';
      }
    }

    positionTooltip(worldPoint) {
      if (!this.tipEl || !this.domElement) return;

      const rect = this.domElement.getBoundingClientRect();
      let left = this.rawMouse.x + 16;
      let top = this.rawMouse.y + 16;

      // 3B dünya noktası verilmişse ekran projeksiyonu ile konumlandır
      if (worldPoint && this.camera) {
        const THREE = window.THREE;
        const proj = worldPoint.clone().project(this.camera);
        left = ((proj.x * 0.5) + 0.5) * rect.width + 12;
        top = ((-proj.y * 0.5) + 0.5) * rect.height - 24;
      }

      // Ekran kenarlarından taşmayı engelle
      const tipW = this.tipEl.offsetWidth || 180;
      const tipH = this.tipEl.offsetHeight || 90;

      if (left + tipW > rect.width - 10) {
        left = left - tipW - 24;
      }
      if (top + tipH > rect.height - 10) {
        top = rect.height - tipH - 12;
      }
      if (left < 10) left = 10;
      if (top < 10) top = 10;

      this.tipEl.style.left = Math.round(left) + 'px';
      this.tipEl.style.top = Math.round(top) + 'px';
    }

    /* ---------------- Tooltip İçerik Biçimlendiricileri ---------------- */
    formatPinTooltip(P, pinIndex, pData) {
      const lib = (P && D.LIB && D.LIB[P.type]) || {};
      const p = pData || (lib.pins && lib.pins[pinIndex]) || { n: String(pinIndex) };
      const v = (P && P._vs) ? P._vs[pinIndex] : 0;
      const i = (P && P._is) ? P._is[pinIndex] : 0;

      const net = (P && P._net) ? P._net[pinIndex] : null;
      const conn = net && net.conn;

      let mcuInfo = '';
      if (lib.mcu) {
        const canon = lib.mcu.canon(p.n);
        const cfg = lib.mcu.cfgOf(P, canon);
        if (cfg && cfg.m) {
          mcuInfo = `<div class="tip-row"><span class="tip-k">MCU Modu:</span> <span class="tip-v tip-ok">${esc(D.MCU_MODES ? D.MCU_MODES[cfg.m] : cfg.m)}</span></div>`;
        }
      }

      return `
        <div class="tip-hdr">
          <span class="tip-ref">${esc(P ? P.ref : 'PIN')}</span>
          <span class="tip-pin-tag">${esc(p.n || pinIndex)}</span>
        </div>
        <div class="tip-row">
          <span class="tip-k">Gerilim:</span>
          <span class="tip-v tip-num tip-volt">${fx(v, 3)} V</span>
        </div>
        <div class="tip-row">
          <span class="tip-k">Akım:</span>
          <span class="tip-v tip-num tip-curr">${si(i, 'A')}</span>
        </div>
        ${mcuInfo}
        <div class="tip-row">
          <span class="tip-k">Bağlantı:</span>
          <span class="tip-v ${conn ? 'tip-ok' : 'tip-k'}">${conn ? '● Bağlı (Net #' + net.id + ')' : '○ Boşta'}</span>
        </div>
        <div class="tip-hint">Tıklayarak kablo çekin veya seçin</div>
      `;
    }

    formatPartTooltip(P) {
      const lib = (P && D.LIB && D.LIB[P.type]) || {};
      const name = lib.n || P.type;
      const isDamaged = P && P.st && P.st.dmg;

      let stateRows = '';

      // Parça tiplerine göre dinamik anahtar durumlar
      if (P.type.includes('motor') || P.type === 'servo') {
        const rpm = Math.round(P.st?.rpm || 0);
        const ang = Math.round(P.st?.ang || 0) % 360;
        const dir = P.st?.dir || (rpm > 0 ? 1 : rpm < 0 ? -1 : 0);
        stateRows += `
          <div class="tip-row"><span class="tip-k">Devir:</span> <span class="tip-v tip-num ${Math.abs(rpm) > 10 ? 'tip-ok' : ''}">${rpm} RPM</span></div>
          <div class="tip-row"><span class="tip-k">Açı:</span> <span class="tip-v tip-num">${ang}°</span></div>
          <div class="tip-row"><span class="tip-k">Yön:</span> <span class="tip-v">${dir > 0 ? '↻ İleri' : dir < 0 ? '↺ Geri' : 'Durgun'}</span></div>
        `;
      } else if (P.type.startsWith('led')) {
        const i = P._is ? Math.abs(P._is[0]) : 0;
        const v = P._vs ? Math.abs(P._vs[0] - (P._vs[1] || 0)) : 0;
        const on = i > 0.001;
        stateRows += `
          <div class="tip-row"><span class="tip-k">Durum:</span> <span class="tip-v ${on ? 'tip-ok' : ''}">${on ? 'Işık Açık' : 'Kapalı'}</span></div>
          <div class="tip-row"><span class="tip-k">Akım:</span> <span class="tip-v tip-num tip-curr">${si(i, 'A')}</span></div>
          <div class="tip-row"><span class="tip-k">Gerilim:</span> <span class="tip-v tip-num tip-volt">${fx(v, 2)} V</span></div>
        `;
      } else if (P.type === 'pot' || P.type === 'trimpot') {
        const pos = P.p?.pos ?? 50;
        const R = P.p?.R || 10000;
        stateRows += `
          <div class="tip-row"><span class="tip-k">Mil Konumu:</span> <span class="tip-v tip-num tip-ok">%${pos}</span></div>
          <div class="tip-row"><span class="tip-k">Toplam Direnç:</span> <span class="tip-v tip-num">${si(R, 'Ω')}</span></div>
        `;
      } else if (lib.mcu) {
        const vcc = P._vs ? P._vs[0] : 5.0;
        stateRows += `
          <div class="tip-row"><span class="tip-k">Mikrodenetleyici:</span> <span class="tip-v tip-ok">Aktif</span></div>
          <div class="tip-row"><span class="tip-k">VCC:</span> <span class="tip-v tip-num tip-volt">${fx(vcc, 2)} V</span></div>
        `;
      } else if (lib.label) {
        try {
          const l = lib.label(P);
          if (l) stateRows += `<div class="tip-row"><span class="tip-k">Değer:</span> <span class="tip-v tip-num tip-ok">${esc(l)}</span></div>`;
        } catch (e) {}
      }

      return `
        <div class="tip-hdr">
          <span class="tip-ref">${esc(P.ref)}</span>
          <span class="tip-name">${esc(name)}</span>
        </div>
        ${isDamaged ? `<div class="tip-bad">⚠ YANMIŞ / AŞIRI YÜK: ${esc(P.st.why || 'Aşırı Güç')}</div>` : ''}
        ${stateRows}
        <div class="tip-hint">Tıklayarak Özellikler panelinde açın</div>
      `;
    }

    formatButtonTooltip(P) {
      const isDown = P && P.st && (P.st.on || P.st.down);
      return `
        <div class="tip-hdr">
          <span class="tip-ref">${esc(P.ref)}</span>
          <span class="tip-pin-tag">BUTON</span>
        </div>
        <div class="tip-row">
          <span class="tip-k">Kontak Durumu:</span>
          <span class="tip-v ${isDown ? 'tip-ok' : ''}">${isDown ? '● Basılı (İletimde)' : '○ Bırakıldı'}</span>
        </div>
        <div class="tip-hint">Basılı tutarak devreyi tetikleyin</div>
      `;
    }

    formatSwitchTooltip(P) {
      const on = P && ((P.p && P.p.on) || (P.st && P.st.on) || (P.p && P.p.pos === 'A'));
      const pos = P && P.p && P.p.pos;
      return `
        <div class="tip-hdr">
          <span class="tip-ref">${esc(P.ref)}</span>
          <span class="tip-pin-tag">ANAHTAR</span>
        </div>
        <div class="tip-row">
          <span class="tip-k">Konum:</span>
          <span class="tip-v tip-ok">${pos ? 'Konum: ' + pos : (on ? 'AÇIK (ON)' : 'KAPALI (OFF)')}</span>
        </div>
        <div class="tip-hint">Tıklayarak konumu değiştirin</div>
      `;
    }

    formatKnobTooltip(P) {
      const pos = (P && P.p && P.p.pos != null) ? P.p.pos : 50;
      const R = (P && P.p && P.p.R) || 10000;
      return `
        <div class="tip-hdr">
          <span class="tip-ref">${esc(P.ref)}</span>
          <span class="tip-pin-tag">POT</span>
        </div>
        <div class="tip-row">
          <span class="tip-k">Ayar:</span>
          <span class="tip-v tip-num tip-ok">%${pos}</span>
        </div>
        <div class="tip-row">
          <span class="tip-k">Toplam:</span>
          <span class="tip-v tip-num">${si(R, 'Ω')}</span>
        </div>
        <div class="tip-hint">Yukarı/aşağı sürükleyerek mili çevirin</div>
      `;
    }

    formatWireTooltip(w) {
      if (!w) return '';
      const awg = w.awg || 22;
      const v = (w._net && w._net.v != null) ? w._net.v : 0;
      const i = isFinite(w._I) ? Math.abs(w._I) : 0;
      const maxAmp = (D.AWG_TABLE && D.AWG_TABLE[awg]) ? D.AWG_TABLE[awg].amp : 3.0;
      const isHot = i > maxAmp;

      return `
        <div class="tip-hdr">
          <span class="tip-ref">KABLO</span>
          <span class="tip-pin-tag">AWG ${awg}</span>
        </div>
        <div class="tip-row">
          <span class="tip-k">Ağ Gerilimi:</span>
          <span class="tip-v tip-num tip-volt">${fx(v, 3)} V</span>
        </div>
        <div class="tip-row">
          <span class="tip-k">Akım:</span>
          <span class="tip-v tip-num tip-curr">${si(i, 'A')}</span>
        </div>
        <div class="tip-row">
          <span class="tip-k">Kapasite Sınırı:</span>
          <span class="tip-v tip-num">${maxAmp} A</span>
        </div>
        ${isHot ? `<div class="tip-bad">⚠ AŞIRI AKIM: Kablo ısınıyor!</div>` : ''}
        <div class="tip-hint">Tıklayarak AWG kalınlığı ve rengi seçin</div>
      `;
    }

    /* ---------------- Mouse / Pointer Olayları ---------------- */
    onPointerMove(e) {
      // 1. Knob Sürükleme Aktif mi?
      if (this.activeDragKnob) {
        this.handleKnobDrag(e);
        return;
      }

      // 2. Normal Hover Tespiti
      const target = this.raycast(e);

      if (target) {
        this.hovered = target;
        this.highlight(target);
        this.showTooltip(target);

        // İmleç şeklini ayarla
        if (target.type === 'pin') {
          this.domElement.style.cursor = 'crosshair';
        } else if (target.type === 'button' || target.type === 'switch') {
          this.domElement.style.cursor = 'pointer';
        } else if (target.type === 'knob') {
          this.domElement.style.cursor = 'ns-resize';
        } else {
          this.domElement.style.cursor = 'pointer';
        }
      } else {
        if (this.hovered) {
          this.clearHighlight();
          this.hideTooltip();
          this.hovered = null;
          this.domElement.style.cursor = 'default';
        }
      }
    }

    onPointerDown(e) {
      if (e.button !== 0) return; // Yalnızca sol tık

      const target = this.raycast(e);
      if (!target) return;

      // 1. Tactile Buton Basımı
      if (target.type === 'button') {
        if (target.part && target.part.type === 'buton-latch') {
          this.toggleSwitch(target.part, target.mesh);
        } else {
          this.pressButton(target.part, target.mesh);
        }
        e.stopPropagation();
        return;
      }

      // 2. Potansiyometre / Knob Sürükleme Başlangıcı
      if (target.type === 'knob') {
        this.startKnobDrag(target.part, target.mesh, e);
        e.stopPropagation();
        return;
      }

      // 3. Anahtar Geçişi (Toggle Switch)
      if (target.type === 'switch') {
        this.toggleSwitch(target.part, target.mesh);
        e.stopPropagation();
        return;
      }

      // 4. Parça Seçimi
      if (target.type === 'part' && target.part) {
        this.selectPart(target.part.id);
      }
    }

    onPointerUp(e) {
      // 1. Basılı Butonu Serbest Bırak
      if (this.activePressedButton) {
        this.releaseButton();
      }

      // 2. Knob Sürüklemesini Bitir
      if (this.activeDragKnob) {
        this.endKnobDrag();
      }
    }

    onPointerCancel(e) {
      this.onPointerUp(e);
    }

    onPointerLeave(e) {
      this.clearHighlight();
      this.hideTooltip();
      this.hovered = null;
      if (this.domElement) this.domElement.style.cursor = 'default';
      if (this.activePressedButton) this.releaseButton();
      if (this.activeDragKnob) this.endKnobDrag();
    }

    onClick(e) {
      // Sürükleme veya basma sonrası click çakışmasını engelle
    }

    /* ---------------- Buton Etkileşimi (Cap Depression) ---------------- */
    pressButton(P, mesh) {
      if (!P) return;

      const cap = this.findButtonCapMesh(P, mesh);
      const restY = (cap && cap.userData.restY != null) ? cap.userData.restY : (cap ? cap.position.y : 0);
      const depressAmount = 1.5; // 1.5 mm fiziksel gömülme

      if (cap) {
        cap.userData.restY = restY;
        cap.position.y = restY - depressAmount;
      }

      // Simülasyon durumu
      P.st = P.st || {};
      P.st.on = true;
      P.st.down = true;

      const lib = D.LIB && D.LIB[P.type];
      if (lib && typeof lib.click === 'function') {
        lib.click(P, true);
      }
      if (mesh && mesh.userData && typeof mesh.userData.onClick === 'function') {
        mesh.userData.onClick(true);
      }

      this.activePressedButton = {
        part: P,
        capMesh: cap,
        restY: restY
      };

      this.playTactileSound('click');

      // Editör / Simülasyon senkronu
      this.notifySimulationChange();
    }

    releaseButton() {
      if (!this.activePressedButton) return;

      const { part, capMesh, restY } = this.activePressedButton;

      if (capMesh) {
        capMesh.position.y = restY;
      }

      if (part) {
        part.st = part.st || {};
        part.st.on = false;
        part.st.down = false;

        const lib = D.LIB && D.LIB[part.type];
        if (lib && typeof lib.click === 'function') {
          lib.click(part, false);
        }
        if (capMesh && capMesh.userData && typeof capMesh.userData.onClick === 'function') {
          capMesh.userData.onClick(false);
        }
      }

      this.playTactileSound('release');
      this.activePressedButton = null;
      this.notifySimulationChange();
    }

    findButtonCapMesh(P, mesh) {
      if (!mesh) return null;
      if (mesh.userData && (mesh.userData.isButtonCap || mesh.name === 'button_cap')) return mesh;

      // Parça objesi içinde button_cap ara
      const partObj = this.findPartObject(P.id);
      if (partObj) {
        const found = partObj.getObjectByName('button_cap') ||
                      partObj.getObjectByName('cap') ||
                      partObj.getObjectByName('tact_button');
        if (found) return found;
      }

      return mesh;
    }

    /* ---------------- Anahtar Etkileşimi (Toggle Switch) ---------------- */
    toggleSwitch(P, mesh) {
      if (!P) return;

      P.p = P.p || {};
      P.st = P.st || {};

      const lib = D.LIB && D.LIB[P.type];

      if (lib && typeof lib.click === 'function') {
        lib.click(P);
      } else if (P.type === 'anahtar-spdt') {
        P.p.pos = P.p.pos === 'A' ? 'B' : 'A';
      } else if (P.type === 'limit') {
        P.st.on = !P.st.on;
      } else if (P.type === 'reed') {
        P.p.mag = !P.p.mag;
      } else {
        const next = !(P.st.on ?? P.p.on);
        P.st.on = next;
        P.p.on = next;
      }

      // Anahtarlar için P.st.on ve P.p.on durumunu tam senkronize et
      if (P.type !== 'anahtar-spdt' && P.type !== 'reed') {
        const active = !!(P.p.on ?? P.st.on);
        P.p.on = active;
        P.st.on = active;
      }

      // 3B Kol veya Sürgü Animasyonu
      this.animateSwitchLever(P, mesh);
      this.playTactileSound('toggle');

      this.notifySimulationChange();
      this.syncInspector();
    }

    animateSwitchLever(P, mesh) {
      const partObj = this.findPartObject(P.id);
      if (!partObj) return;

      const lever = partObj.getObjectByName('switch_lever') ||
                    partObj.getObjectByName('lever') ||
                    partObj.getObjectByName('slider') ||
                    partObj.getObjectByName('button_cap') ||
                    mesh;
      if (!lever) return;

      if (P.type === 'anahtar-spdt') {
        // Sürgülü anahtar: X ekseninde öteleme (-6mm / +6mm)
        const isPosA = !(P.p && P.p.pos === 'B');
        const cx = (lever.userData && lever.userData.restX != null) ? lever.userData.restX : 30;
        lever.position.x = isPosA ? cx - 6.0 : cx + 6.0;
      } else if (P.type === 'rocker-switch') {
        // Rocker beşik anahtar: Açısal devrilme (±18° = ±0.314 rad)
        const isOn = !!(P.st && P.st.on) || !!(P.p && P.p.on);
        const targetRot = isOn ? -0.314 : 0.314;
        lever.rotation.z = targetRot;
      } else if (P.type === 'buton-latch') {
        // Kilitlemeli bas-bırak buton: kilitli kalma (1.8mm gömülme)
        const isOn = !!(P.st && P.st.on) || !!(P.p && P.p.on);
        const restY = (lever.userData && lever.userData.restY != null) ? lever.userData.restY : lever.position.y;
        lever.position.y = isOn ? restY - 1.8 : restY;
      } else {
        // Mafsallı Bat Toggle anahtar: Açısal devrilme (±25° = ±0.436 rad)
        const isOn = !!(P.p && P.p.on) || !!(P.st && P.st.on);
        const targetRot = isOn ? 0.436 : -0.436;
        lever.rotation.z = targetRot;
      }
    }

    /* ---------------- Pot / Knob Sürükleme (Drag Interaction) ---------------- */
    startKnobDrag(P, knobMesh, e) {
      if (!P) return;

      const mesh = this.findKnobMesh(P, knobMesh);

      this.activeDragKnob = {
        part: P,
        knobMesh: mesh,
        startY: e.clientY,
        startX: e.clientX,
        startVal: P.p?.pos ?? 50,
        sensitivity: 0.55
      };

      // OrbitControls kamerasının dönmesini engelle
      if (window.Devre3D && window.Devre3D.controls) {
        window.Devre3D.controls.enabled = false;
      }

      document.body.style.userSelect = 'none';
      if (this.domElement) this.domElement.style.cursor = 'ns-resize';
    }

    handleKnobDrag(e) {
      if (!this.activeDragKnob) return;

      const { part, knobMesh, startY, startVal, sensitivity } = this.activeDragKnob;
      const dy = startY - e.clientY;

      let newPos = Math.round(startVal + dy * sensitivity);
      newPos = Math.max(0, Math.min(100, newPos));

      part.p = part.p || {};
      part.p.pos = newPos;

      // 3B Mil Döndürme (-135° ile +135° arası 270° süpürme)
      if (knobMesh) {
        const rad = ((-135 + newPos * 2.7) * Math.PI) / 180;
        knobMesh.rotation.y = rad;
      }

      // 2D Editör Özellikler panelindeki slider'ı senkronize et
      const slider = document.querySelector('#ins-ui input[data-k="pos"]');
      if (slider) {
        slider.value = newPos;
        if (slider.nextElementSibling) {
          slider.nextElementSibling.textContent = newPos + ' %';
        }
      }

      // Canlı ipucu güncellemesi
      if (this.tipEl && this.tipEl.style.display !== 'none') {
        this.showTooltip({ type: 'knob', part });
      }

      this.notifySimulationChange(false);
    }

    endKnobDrag() {
      if (!this.activeDragKnob) return;

      if (window.Devre3D && window.Devre3D.controls) {
        window.Devre3D.controls.enabled = true;
      }

      document.body.style.userSelect = '';
      if (this.domElement) this.domElement.style.cursor = 'default';

      this.activeDragKnob = null;
      this.notifySimulationChange(true);
      this.syncInspector();
    }

    findKnobMesh(P, mesh) {
      if (!mesh) return null;
      if (mesh.userData.isKnob || mesh.name === 'knob' || mesh.name === 'shaft') return mesh;

      const partObj = this.findPartObject(P.id);
      if (partObj) {
        const found = partObj.getObjectByName('knob') ||
                      partObj.getObjectByName('shaft') ||
                      partObj.getObjectByName('dial');
        if (found) return found;
      }

      return mesh;
    }

    /* ---------------- Parça Seçimi & #dv-ins Senkronu ---------------- */
    selectPart(partId) {
      this.selectedPartId = partId;

      const partObj = this.findPartObject(partId);
      if (partObj && this.selectionBox) {
        const THREE = window.THREE;
        const box = new THREE.Box3().setFromObject(partObj);
        const size = new THREE.Vector3();
        const center = new THREE.Vector3();
        box.getSize(size);
        box.getCenter(center);

        // Seçim kutusunu hafif genişlet
        size.addScalar(2.0);

        this.selectionBox.scale.copy(size);
        this.selectionBox.position.copy(center);
        this.selectionBox.visible = true;
      } else if (this.selectionBox) {
        this.selectionBox.visible = false;
      }

      // 2D Editör Seçimini Tetikle
      if (window.DevreEditor) {
        // 2D SVG üzerinde part seçimi dispatch et
        const ptEl = document.querySelector(`#L-parts .pt[data-id="${partId}"]`);
        if (ptEl) {
          ptEl.dispatchEvent(new MouseEvent('pointerdown', { bubbles: true, clientX: 0, clientY: 0 }));
          ptEl.dispatchEvent(new MouseEvent('pointerup', { bubbles: true, clientX: 0, clientY: 0 }));
        }

        // Özellikler panelini aç
        const dv = document.getElementById('dv');
        if (dv) dv.classList.add('ins-open');
      }
    }

    deselect() {
      this.selectedPartId = null;
      if (this.selectionBox) {
        this.selectionBox.visible = false;
      }
    }

    findPartObject(partId) {
      const parts = this.getPartObjects();
      for (let i = 0; i < parts.length; i++) {
        const p = parts[i];
        if (p.userData && (p.userData.id === partId || (p.userData.part && p.userData.part.id === partId))) {
          return p;
        }
      }
      return null;
    }

    notifySimulationChange(recompile = false) {
      if (window.DevreEditor) {
        if (recompile && typeof window.DevreEditor.compile === 'function') {
          window.DevreEditor.compile();
        }
      }
    }

    syncInspector() {
      // Eğer inspector açık ise değerleri tazele
      const insBody = document.getElementById('dv-ins-body');
      if (insBody && window.DevreEditor) {
        // Canlı değerleri güncelle
      }
    }

    /* ---------------- Ses Efektleri (WebAudio) ---------------- */
    playTactileSound(type) {
      try {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) return;
        if (!this.audioCtx) this.audioCtx = new AudioCtx();
        const ctx = this.audioCtx;
        if (ctx.state === 'suspended') ctx.resume();

        const t = ctx.currentTime;
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();

        if (type === 'click') {
          // Keskin mekanik tact buton tıkı
          osc.type = 'triangle';
          osc.frequency.setValueAtTime(1200, t);
          osc.frequency.exponentialRampToValueAtTime(140, t + 0.022);
          gain.gain.setValueAtTime(0.12, t);
          gain.gain.exponentialRampToValueAtTime(0.001, t + 0.022);
          osc.connect(gain);
          gain.connect(ctx.destination);
          osc.start(t);
          osc.stop(t + 0.025);
        } else if (type === 'release') {
          // Bırakma yay geri dönüş tıkı
          osc.type = 'sine';
          osc.frequency.setValueAtTime(750, t);
          osc.frequency.exponentialRampToValueAtTime(260, t + 0.016);
          gain.gain.setValueAtTime(0.05, t);
          gain.gain.exponentialRampToValueAtTime(0.001, t + 0.016);
          osc.connect(gain);
          gain.connect(ctx.destination);
          osc.start(t);
          osc.stop(t + 0.018);
        } else if (type === 'toggle') {
          // Sağlam anahtar şakırtısı
          osc.type = 'sawtooth';
          osc.frequency.setValueAtTime(500, t);
          osc.frequency.exponentialRampToValueAtTime(80, t + 0.035);
          gain.gain.setValueAtTime(0.14, t);
          gain.gain.exponentialRampToValueAtTime(0.001, t + 0.035);
          osc.connect(gain);
          gain.connect(ctx.destination);
          osc.start(t);
          osc.stop(t + 0.038);
        }
      } catch (e) {
        // Otomatik oynatma engellerini yoksay
      }
    }

    /* ======================================================================
       CANLI SİMÜLASYON SENKRONİZASYON DÖNGÜSÜ (SYNC LOOP)
       ====================================================================== */
    update(dt = 0.016) {
      if (!this.isInitialized) return;

      const THREE = window.THREE;
      if (!THREE) return;

      const parts = this.getPartObjects();
      for (let i = 0; i < parts.length; i++) {
        const partObj = parts[i];
        if (!partObj || !partObj.userData) continue;

        const P = partObj.userData.part || partObj.userData.P ||
                  (window.DevreEditor?.doc?.byId && window.DevreEditor.doc.byId[partObj.userData.id]);
        if (!P) continue;

        // 1. Parçanın kendi özel update3D fonksiyonu varsa çağır
        if (typeof partObj.update === 'function') {
          try { partObj.update(P, THREE, dt); } catch (e) { console.error(e); }
        } else if (typeof partObj.userData.update === 'function') {
          try { partObj.userData.update(P, THREE, dt); } catch (e) { console.error(e); }
        } else if (D.LIB && D.LIB[P.type] && typeof D.LIB[P.type].update3D === 'function') {
          try { D.LIB[P.type].update3D(partObj, P, THREE, dt); } catch (e) { console.error(e); }
        }

        // 2. Genel Tip Bazlı Durum Güncellemeleri
        this.syncMotor(partObj, P, dt);
        this.syncLed(partObj, P, dt);
        this.syncDisplay(partObj, P, dt);
        this.syncRelay(partObj, P, dt);
        this.syncKnobsAndSwitches(partObj, P, dt);
      }

      // Canlı Tooltip değerlerini güncelle
      if (this.hovered && this.tipEl && this.tipEl.style.display !== 'none') {
        this.showTooltip(this.hovered);
      }
    }

    /* ---- Motor Senkronizasyonu (DC, BLDC, Step, Servo) ---- */
    syncMotor(partObj, P, dt) {
      const type = P.type || '';
      if (!type.includes('motor') && type !== 'servo' && type !== 'bldc-esc') return;

      const shaft = partObj.getObjectByName('shaft') ||
                    partObj.getObjectByName('rotor') ||
                    partObj.getObjectByName('propeller') ||
                    partObj.getObjectByName('wheel') ||
                    partObj.userData.shaftMesh;
      if (!shaft) return;

      // Standart 180° Servo
      if (type === 'servo') {
        const angDeg = (P.st && P.st.ang != null) ? P.st.ang : 90;
        const targetRad = ((angDeg - 90) * Math.PI) / 180;
        // Yumuşak dönüş
        shaft.rotation.y += (targetRad - shaft.rotation.y) * Math.min(1.0, dt * 18);
        return;
      }

      // Sürekli Dönen Motorlar (DC, BLDC, Step, 360 Servo)
      if (P.st && P.st.ang != null) {
        shaft.rotation.y = (P.st.ang * Math.PI) / 180;
      } else if (P.st && P.st.rpm) {
        const rps = P.st.rpm / 60;
        shaft.rotation.y += rps * Math.PI * 2 * dt;
      }

      // BLDC Pervane Hareketi
      const prop = partObj.getObjectByName('propeller');
      if (prop && prop !== shaft) {
        const rpm = P.st ? (P.st.rpm || 0) : 0;
        prop.rotation.y += (rpm / 60) * Math.PI * 2 * dt;
      }

      // 28BYJ-48 Step Motor Stator Faz LED'leri
      if (type === 'step-28byj') {
        for (let k = 1; k <= 4; k++) {
          const ledMesh = partObj.getObjectByName('led_in' + k) || partObj.getObjectByName('phase_' + k);
          if (ledMesh && ledMesh.material && P._vs) {
            const isHigh = P._vs[k] > 2.5;
            if (ledMesh.material.emissive) {
              ledMesh.material.emissive.setHex(isHigh ? 0xef4444 : 0x221111);
              ledMesh.material.emissiveIntensity = isHigh ? 1.5 : 0.1;
            }
          }
        }
      }
    }

    /* ---- LED Senkronizasyonu (Işık, Emissive ve PointLight) ---- */
    syncLed(partObj, P, dt) {
      const type = P.type || '';
      if (!type.startsWith('led') && !type.includes('uno') && !type.includes('nano') && !type.includes('esp32')) return;

      // Standart Tek Renk LED
      if (type === 'led') {
        const lens = partObj.getObjectByName('led_lens') ||
                     partObj.getObjectByName('lens') ||
                     partObj.userData.lensMesh;
        if (!lens || !lens.material) return;

        const I = P._is ? Math.abs(P._is[0]) : 0;
        const Imax = P.p?.imax || 0.02;
        const b = (P.st && P.st.dmg) ? 0 : Math.max(0, Math.min(1.0, I / Imax));

        const colorKey = P.p?.c || 'kirmizi';
        const hexColor = LED_COLORS[colorKey] || 0xff3b30;

        if (lens.material.emissive) {
          lens.material.emissive.setHex(hexColor);
          lens.material.emissiveIntensity = b * 2.8;
        }

        // Noktasal Işık (PointLight)
        const light = partObj.userData.pointLight || partObj.getObjectByName('point_light');
        if (light && light.isPointLight) {
          light.intensity = b * 2.0;
          light.color.setHex(hexColor);
        }
        return;
      }

      // RGB LED
      if (type === 'led-rgb') {
        const lens = partObj.getObjectByName('led_lens') || partObj.userData.lensMesh;
        if (!lens || !lens.material) return;

        const r = P._is ? Math.min(1.0, Math.abs(P._is[0]) / 0.02) : 0;
        const g = P._is ? Math.min(1.0, Math.abs(P._is[2]) / 0.02) : 0;
        const b = P._is ? Math.min(1.0, Math.abs(P._is[3]) / 0.02) : 0;

        if (lens.material.emissive) {
          lens.material.emissive.setRGB(r, g, b);
          lens.material.emissiveIntensity = Math.max(r, g, b) * 2.8;
        }

        const light = partObj.userData.pointLight;
        if (light && light.isPointLight) {
          light.color.setRGB(r, g, b);
          light.intensity = Math.max(r, g, b) * 2.0;
        }
        return;
      }

      // Geliştirme Kartları Entegre LED'leri (D13, Güç LED)
      const ledD13 = partObj.getObjectByName('led_d13') || partObj.getObjectByName('led_l');
      if (ledD13 && ledD13.material && P._vs) {
        // D13 pin gerilimi > 2.5V ise yak
        const d13PinIdx = (D.LIB && D.LIB[P.type]?.pins) ? D.LIB[P.type].pins.findIndex(p => p.n === 'D13' || p.n.includes('D13')) : -1;
        const isHigh = d13PinIdx >= 0 && P._vs[d13PinIdx] > 2.2;
        if (ledD13.material.emissive) {
          ledD13.material.emissive.setHex(0xfacc15); // Sarı
          ledD13.material.emissiveIntensity = isHigh ? 1.8 : 0.05;
        }
      }

      const ledPwr = partObj.getObjectByName('led_pwr') || partObj.getObjectByName('led_on');
      if (ledPwr && ledPwr.material && P._vs) {
        // Kartta besleme varsa (5V veya 3V3 > 2V) yeşil güç LED'i yanar
        const isPowered = P._vs.some(v => v > 2.0);
        if (ledPwr.material.emissive) {
          ledPwr.material.emissive.setHex(0x22c55e); // Yeşil
          ledPwr.material.emissiveIntensity = isPowered ? 1.6 : 0.05;
        }
      }
    }

    /* ---- Gösterge Senkronizasyonu (7-Segment, LCD, OLED) ---- */
    syncDisplay(partObj, P, dt) {
      const type = P.type || '';

      // 7 Segment Gösterge
      if (type === 'seg7') {
        const segs = { a: 3, b: 4, c: 8, d: 6, e: 5, f: 1, g: 0, dp: 9 };
        const colorKey = P.p?.c || 'kirmizi';
        const hexColor = LED_COLORS[colorKey] || 0xef4444;

        for (const k in segs) {
          const segMesh = partObj.getObjectByName('seg_' + k);
          if (segMesh && segMesh.material && P._is) {
            const cur = Math.abs(P._is[segs[k]] || 0);
            const isOn = cur > 0.0015;
            if (segMesh.material.emissive) {
              segMesh.material.emissive.setHex(hexColor);
              segMesh.material.emissiveIntensity = isOn ? 2.5 : 0.06;
            }
          }
        }
        return;
      }

      // LCD 16x2 Tuval Dokusu
      if (type === 'lcd1602') {
        const screen = partObj.getObjectByName('screen') || partObj.userData.screenMesh;
        if (!screen || !screen.material) return;

        const l1 = (P.st && (P.st.l1 || P.st.line1)) || (P.ref + ' LCD 16x2');
        const l2 = (P.st && (P.st.l2 || P.st.line2)) || 'Devre Sim 2026';

        if (screen.userData.lastL1 !== l1 || screen.userData.lastL2 !== l2) {
          screen.userData.lastL1 = l1;
          screen.userData.lastL2 = l2;
          this.renderLcdCanvas(screen, l1, l2);
        }
      }
    }

    renderLcdCanvas(screenMesh, l1, l2) {
      let canvas = screenMesh.userData.canvas;
      if (!canvas) {
        canvas = document.createElement('canvas');
        canvas.width = 256;
        canvas.height = 64;
        screenMesh.userData.canvas = canvas;

        const THREE = window.THREE;
        const texture = new THREE.CanvasTexture(canvas);
        texture.anisotropy = 4;
        screenMesh.material.map = texture;
        screenMesh.material.needsUpdate = true;
      }

      const ctx = canvas.getContext('2d');
      // LCD Mavi / Yeşil Arka Işık
      ctx.fillStyle = '#0f3854';
      ctx.fillRect(0, 0, 256, 64);

      // Piksel Dot-Matrix Karakterler
      ctx.fillStyle = '#6ee7b7';
      ctx.font = 'bold 20px ui-monospace, Menlo, Monaco, Consolas, monospace';
      ctx.fillText(l1.slice(0, 16), 10, 26);
      ctx.fillText(l2.slice(0, 16), 10, 52);

      if (screenMesh.material.map) {
        screenMesh.material.map.needsUpdate = true;
      }
    }

    /* ---- Röle Senkronizasyonu (Armature Click & LED) ---- */
    syncRelay(partObj, P, dt) {
      if (P.type !== 'role-modul' && P.type !== 'role') return;

      const isOn = !!(P.st && P.st.on);
      const armature = partObj.getObjectByName('relay_armature') ||
                       partObj.getObjectByName('armature') ||
                       partObj.userData.armatureMesh;
      if (armature) {
        // Röle kontak kolu tık açısı
        const targetRot = isOn ? 0.16 : 0.0;
        armature.rotation.z += (targetRot - armature.rotation.z) * Math.min(1.0, dt * 25);
      }

      // Röle modülü üzerindeki yeşil aktivasyon LED'i
      const actLed = partObj.getObjectByName('led_act') || partObj.getObjectByName('led_relay');
      if (actLed && actLed.material) {
        if (actLed.material.emissive) {
          actLed.material.emissive.setHex(0x22c55e);
          actLed.material.emissiveIntensity = isOn ? 2.0 : 0.05;
        }
      }
    }

    /* ---- Potansiyometre ve Anahtar Fiziksel Durumu Senkronu ---- */
    syncKnobsAndSwitches(partObj, P, dt) {
      // Potansiyometre (kullanıcı elle sürüklemediği anlarda dışarıdan gelen değeri uygula)
      if ((P.type === 'pot' || P.type === 'trimpot') && (!this.activeDragKnob || this.activeDragKnob.part !== P)) {
        const knob = partObj.getObjectByName('knob') || partObj.getObjectByName('shaft') || partObj.userData.knobMesh;
        if (knob) {
          const pos = P.p?.pos ?? 50;
          const targetRad = ((-135 + pos * 2.7) * Math.PI) / 180;
          knob.rotation.y = targetRad;
        }
      }
    }
  }

  // Global Başlatıcı ve Singleton Örneği
  const instance = new InteractController();
  window.Devre3D.Interact = instance;

})();
