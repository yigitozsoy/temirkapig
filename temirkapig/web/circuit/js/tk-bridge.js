/* temir kapıg köprüsü (site kopyası dışındaki tek betik):
   - kod editörüne "Gerçek kart" çubuğu: PlatformIO ile derle / karta yükle, seri monitör, VS Code (electro/flasher.py, vscode.py)
   - sağ panele "Kart" sekmesi: PlatformIO durumu / kurulumu, kütüphaneler (önerilen 50, arama, kurulu), VS Code, MCP
   - kodun kalıcılığı (site yalnızca devreyi saklar), kısayollar, sağ panel genişliği
   - window.tkApi: MCP araçlarının (electro/tools.py) runJavaScript ile çağırdığı devre / kod işlevleri */
(function () {
  'use strict';
  const $ = s => document.querySelector(s);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const LS_CODE = 'tk-code', LS_W = 'tk-ins-w';

  /* ================= tkApi (QWebChannel gerektirmez) ================= */
  const lib = () => (window.Devre && window.Devre.LIB) || {};
  const ed = () => window.DevreEditor;
  function textarea() { return $('#code-textarea'); }
  function getCode() { const t = textarea(); return t ? t.value : ''; }
  function setCode(code) {
    const E = ed();
    if (E && E.setEditorCode) E.setEditorCode(code); else if (textarea()) textarea().value = code;
    saveCode(true);
  }
  function pinName(P, i) { const d = lib()[P.type]; const p = d && d.pins && d.pins[i]; return p ? p.n : String(i); }
  function selectedBoardPart() {
    const sel = $('#code-board-sel'), E = ed();
    if (!E) return null;
    const boards = E.doc.parts.filter(P => lib()[P.type] && lib()[P.type].cat === 'kart');
    return (sel && boards.find(P => P.id === sel.value)) || boards[0] || null;
  }
  const WIRE_C = { gnd: '#3a3a3a', pwr: '#d64541', sig: ['#2f80ed', '#27ae60', '#f2994a', '#9b9b9b', '#f2c94c', '#56ccf2'] };
  function wireColor(a, b, k) {
    const s = (a + ' ' + b).toUpperCase();
    if (/GND|−|-V|VSS/.test(s)) return WIRE_C.gnd;
    if (/5V|3V3|3\.3V|VCC|VIN|\+V|VDD|OUT \(ÇIKIŞ\)/.test(s)) return WIRE_C.pwr;
    return WIRE_C.sig[k % WIRE_C.sig.length];
  }
  window.tkApi = {
    getCode,
    setCode(code) { setCode(code); const b = $('#rtab-code'); if (b) b.click(); return true; },
    board(want) {
      const E = ed(); if (!E) return null;
      let P = null;
      if (want) P = E.doc.parts.find(q => q.ref === want || q.id === want);
      P = P || selectedBoardPart();
      return P ? { type: P.type, mcu: (P.p && P.p.mcu) || '', ref: P.ref } : null;
    },
    boards() {
      const E = ed(); if (!E) return [];
      return E.doc.parts.filter(P => lib()[P.type] && lib()[P.type].cat === 'kart').map(P => ({ ref: P.ref, type: P.type, name: lib()[P.type].n }));
    },
    getCircuit() {
      const E = ed(); if (!E) throw new Error('editor not ready');
      const byId = {}; E.doc.parts.forEach(P => byId[P.id] = P);
      const end = e => e.p != null && byId[e.p] ? byId[e.p].ref + '.' + pinName(byId[e.p], e.i) : null;
      const b = selectedBoardPart();
      return {
        parts: E.doc.parts.map(P => [P.ref, P.type, Math.round(P.x), Math.round(P.y), P.p || {}, P.r || 0]),
        wires: E.doc.wires.map(w => [end(w.a), end(w.b)]).filter(w => w[0] && w[1]),
        board: b ? b.ref : null, code: getCode()
      };
    },
    setCircuit(o) {
      const E = ed(), L = lib(); if (!E) throw new Error('editor not ready');
      const parts = [], ids = {}, warn = [];
      let n = Date.now() % 100000;
      (o.parts || []).forEach(a => {
        const [ref, type, x, y, p, r] = a;
        const d = L[type]; if (!d) { warn.push('unknown part type: ' + type); return; }
        const id = 'm' + (n++).toString(36); ids[ref] = id;
        parts.push({ id, type, x: +x || 0, y: +y || 0, r: r || 0, ref: ref || d.ref, p: Object.assign(JSON.parse(JSON.stringify(d.p || {})), p || {}) });
      });
      const find = (pins, pn) => {
        let i = pins.findIndex(p => p.n === pn || (p.n + '|' + p.l) === pn);
        if (i < 0) i = pins.findIndex(p => p.l === pn);
        if (i < 0) i = pins.findIndex(p => p.n.startsWith(pn + ' ') || p.n.startsWith(pn + '('));
        if (i < 0) i = pins.findIndex(p => p.n.toLowerCase() === pn.toLowerCase());
        if (i < 0) i = pins.findIndex(p => p.n.includes(pn));
        return i;
      };
      const end = s => {
        const j = String(s).indexOf('.'); if (j < 0) return null;
        const k = s.slice(0, j), pn = s.slice(j + 1).trim(), P = parts.find(q => q.id === ids[k]); if (!P) return null;
        const pins = L[P.type].pins;
        let i = find(pins, pn);
        // GPIO2 / IO2 / D2 / 2: aynı pin için yaygın yazımlar
        const m = /^(?:GPIO|IO|D|P)?(\d+)$/i.exec(pn);
        if (i < 0 && m) for (const alt of ['IO' + m[1], 'GPIO' + m[1], 'D' + m[1]]) { i = find(pins, alt); if (i >= 0) break; }
        return i < 0 ? null : { p: P.id, i };
      };
      const wires = [];
      (o.wires || []).forEach((w, k) => {
        const A = end(w[0]), B = end(w[1]);
        if (A && B) wires.push({ id: 'n' + (n++).toString(36), a: A, b: B, via: [], c: wireColor(w[0], w[1], k) });
        else warn.push('wire not connected: ' + w[0] + ' → ' + w[1]);
      });
      E.load({ parts, wires });
      if (E.compile) E.compile();
      if (E.fit) E.fit();
      if (o.code) setCode(o.code);
      try { localStorage.setItem('yo-devre-v1', E.serial()); } catch (e) { }
      return { parts: parts.length, wires: wires.length, warnings: warn };
    },
    partTypes(q, cat) {
      const L = lib(); q = String(q || '').toLowerCase();
      const out = [];
      Object.values(L).forEach(d => {
        if (cat && d.cat !== cat) return;
        const hay = (d.id + ' ' + d.n + ' ' + (d.ref || '') + ' ' + d.cat).toLowerCase();
        if (q && !q.split(/\s+/).every(w => hay.includes(w))) return;
        out.push({ type: d.id, name: d.n, category: d.cat, ref: d.ref, pins: (d.pins || []).map(p => p.n), props: d.p || {} });
      });
      return { count: out.length, categories: (window.Devre.CATS || []).map(c => c[0] + ': ' + c[1]), parts: out.slice(0, q || cat ? 60 : 400).map(x => q || cat ? x : { type: x.type, name: x.name, category: x.category }) };
    },
    simulate(run) {
      const b = $(run ? '#btn-code-run' : '#btn-code-stop');
      if (b && !b.disabled) b.click();
      return { running: !!(ed() && ed().running) };
    }
  };

  /* ================= kodun kalıcılığı ================= */
  let lastSaved = null, codeLink = null;
  function saveCode(force) {
    const c = getCode();
    if (!force && c === lastSaved) return;
    lastSaved = c;
    try { localStorage.setItem(LS_CODE, c); } catch (e) { }
    if (codeLink) codeLink(c);
  }
  function restoreCode() {
    let c = null; try { c = localStorage.getItem(LS_CODE); } catch (e) { }
    if (c != null && textarea() && c !== getCode()) { const E = ed(); if (E && E.setEditorCode) E.setEditorCode(c); else textarea().value = c; }
    lastSaved = getCode();
  }

  /* ================= sağ panel genişliği (sürükle) ================= */
  function resizer() {
    const ins = $('#dv-ins'), dv = $('#dv'); if (!ins || !dv || $('#tk-grip')) return;
    const g = document.createElement('div'); g.id = 'tk-grip'; g.title = 'Paneli genişlet / daralt';
    ins.appendChild(g);
    const apply = w => { if (w) { dv.style.setProperty('--tk-ins-w', Math.max(300, Math.min(w, window.innerWidth * 0.6)) + 'px'); dv.classList.add('tk-w'); } };
    try { apply(+localStorage.getItem(LS_W) || 0); } catch (e) { }
    g.addEventListener('pointerdown', e => {
      e.preventDefault(); g.setPointerCapture(e.pointerId); dv.classList.add('tk-resizing');
      const mv = ev => apply(window.innerWidth - ev.clientX);
      const up = () => {
        g.removeEventListener('pointermove', mv); g.removeEventListener('pointerup', up); dv.classList.remove('tk-resizing');
        try { localStorage.setItem(LS_W, parseInt(getComputedStyle(dv).getPropertyValue('--tk-ins-w')) || ''); } catch (e) { }
        if (ed() && ed().fit) ed().fit();
      };
      g.addEventListener('pointermove', mv); g.addEventListener('pointerup', up);
    });
    g.addEventListener('dblclick', () => { dv.style.removeProperty('--tk-ins-w'); dv.classList.remove('tk-w'); try { localStorage.removeItem(LS_W); } catch (e) { } });
  }

  if (typeof QWebChannel === 'undefined' || !window.qt) {
    // tarayıcıda (köprüsüz) yalnızca kalıcılık ve genişlik
    window.addEventListener('load', () => { restoreCode(); resizer(); setInterval(saveCode, 1500); });
    return;
  }

  /* ================= metinler ================= */
  const TR = {
    hwTitle: 'Gerçek kart', hwSub: 'PlatformIO · USB', port: 'Port', refresh: 'Portları yenile', noport: 'Kart bulunamadı (USB kablosunu takın)',
    build: 'Derle', upload: 'Karta yükle', stop: 'Durdur', mon: 'Seri monitör', monStop: 'Monitörü kapat', send: 'Gönder', vs: 'VS Code',
    keys: 'Ctrl+U yükle · Ctrl+B derle · Ctrl+M monitör',
    nopio: 'PlatformIO kurulu değil. Kart sekmesinden kurabilirsiniz.', noboard: 'Bu kart türü için PlatformIO tanımı yok.',
    pickboard: 'Önce bir kart seçin (devrede bir mikrodenetleyici olmalı).', busyMsg: 'Başka bir derleme sürüyor.',
    building: 'Derleniyor… (ilk derlemede araç zinciri iner, birkaç dakika sürebilir)', uploading: 'Derlenip karta yükleniyor…',
    okBuild: 'Derleme başarılı.', okUpload: 'Karta yüklendi.', fail: 'Başarısız: ayrıntı günlükte.',
    monOpen: 'Seri monitör açık', monFail: 'Port açılamadı', simRun: '▶ Simülasyon', simTitle: 'Kodu devre simülasyonunda çalıştır (gerçek karta yüklemez)',
    codeTab: 'Kod', tab: 'Kart', tabTitle: 'PlatformIO, kütüphaneler, VS Code ve Claude (MCP)',
    pio: 'PlatformIO', pioOk: v => `PlatformIO Core ${v} hazır`, pioNo: 'PlatformIO Core bulunamadı', pioSetup: 'PlatformIO\'yu kur',
    pioSetupRun: 'Kuruluyor… (birkaç dakika)', pioSetupNote: 'Python yoksa önce o kurulur (winget). VS Code\'daki PlatformIO eklentisi kuruluysa ayrıca gerekmez.',
    pioSetupOk: 'PlatformIO kuruldu.', pioSetupFail: 'Kurulum başarısız: ayrıntı günlükte.', noPython: 'Python bulunamadı ve winget yok.',
    libs: 'Kütüphaneler', libSum: (n, mb) => n ? `${n} kurulu · ${mb} MB` : 'Henüz kütüphane yok', folder: 'Klasörü aç',
    libNote: 'Kurulan kütüphaneler bütün kartlarda kullanılır; derlemeye yalnızca #include edilenler girer.',
    segTop: 'Önerilen 50', segSearch: 'Ara', segInst: 'Kurulu',
    allTop: mb => `Hepsini indir (≈${mb} MB)`, allDone: 'Önerilenlerin hepsi kurulu', add: 'Ekle', remove: 'Kaldır', cancel: 'İptal',
    searchPh: 'Kütüphane ara: dht, mqtt, oled…', searching: 'Aranıyor…', noResult: 'Sonuç yok.', searchFail: 'Arama başarısız (internet?)',
    addPh: 'sahip/ad ya da GitHub adresi', addBtn: 'Ad ya da adresle ekle',
    prog: (d, t, c, a) => `${a === 'uninstall' ? 'Kaldırılıyor' : 'İndiriliyor'} ${Math.min(d + 1, t)}/${t} · ${c}`, progDone: f => f.length ? `Bitti, başarısız: ${f.join(', ')}` : 'Bitti.',
    noInst: 'Kurulu kütüphane yok.', installed: 'kurulu', queued: 'sırada',
    vsTitle: 'VS Code', vsNo: 'VS Code bulunamadı', vsOk: 'VS Code bulundu', vsExtOk: 'PlatformIO eklentisi kurulu', vsExtNo: 'PlatformIO eklentisi yok',
    vsInstall: 'Eklentiyi kur', vsOpen: 'Kodu VS Code\'da aç', vsNote: 'Proje Belgeler\\PlatformIO\\Projects altında açılır. VS Code\'da kaydettiğinizde kod buraya, burada yazdığınız VS Code\'a gelir.',
    vsLinked: p => `Bağlı: ${p}`, vsSynced: 'VS Code\'dan güncellendi',
    mcp: 'Claude (MCP sunucusu)', mcpOn: 'Açık', mcpNote: 'Claude bu sunucuyla devreyi okuyup kurabilir, kod yazıp derleyebilir, karta yükleyebilir ve seri porttan okuyabilir. Yalnızca bu bilgisayardan, anahtarla bağlanılır.',
    mcpAdd: 'Claude Code\'a ekle', mcpCopy: 'Komutu kopyala', mcpDesk: 'Claude masaüstü ayarını kopyala', copied: 'Kopyalandı',
    mcpFail: 'Sunucu açılamadı', mcpCalls: (n, l) => n ? `${n} çağrı · son: ${l}` : 'Henüz çağrı yok', mcpBusy: 'Claude: '
  };
  const EN = {
    hwTitle: 'Real board', hwSub: 'PlatformIO · USB', port: 'Port', refresh: 'Refresh ports', noport: 'No board found (plug in the USB cable)',
    build: 'Build', upload: 'Upload', stop: 'Stop', mon: 'Serial monitor', monStop: 'Close monitor', send: 'Send', vs: 'VS Code',
    keys: 'Ctrl+U upload · Ctrl+B build · Ctrl+M monitor',
    nopio: 'PlatformIO is not installed. You can install it from the Board tab.', noboard: 'No PlatformIO definition for this board type.',
    pickboard: 'Pick a board first (the circuit needs a microcontroller).', busyMsg: 'Another build is running.',
    building: 'Building… (the first build downloads the toolchain, this can take a few minutes)', uploading: 'Building and uploading…',
    okBuild: 'Build succeeded.', okUpload: 'Uploaded to the board.', fail: 'Failed: see the log.',
    monOpen: 'Serial monitor open', monFail: 'Could not open port', simRun: '▶ Simulate', simTitle: 'Run the code in the circuit simulation (does not upload to a real board)',
    codeTab: 'Code', tab: 'Board', tabTitle: 'PlatformIO, libraries, VS Code and Claude (MCP)',
    pio: 'PlatformIO', pioOk: v => `PlatformIO Core ${v} ready`, pioNo: 'PlatformIO Core not found', pioSetup: 'Install PlatformIO',
    pioSetupRun: 'Installing… (a few minutes)', pioSetupNote: 'Python is installed first if missing (winget). Not needed if the PlatformIO extension is installed in VS Code.',
    pioSetupOk: 'PlatformIO installed.', pioSetupFail: 'Install failed: see the log.', noPython: 'Python not found and winget is missing.',
    libs: 'Libraries', libSum: (n, mb) => n ? `${n} installed · ${mb} MB` : 'No libraries yet', folder: 'Open folder',
    libNote: 'Installed libraries are available to every board; only the #included ones are compiled.',
    segTop: 'Recommended 50', segSearch: 'Search', segInst: 'Installed',
    allTop: mb => `Download all (≈${mb} MB)`, allDone: 'All recommended are installed', add: 'Add', remove: 'Remove', cancel: 'Cancel',
    searchPh: 'Search libraries: dht, mqtt, oled…', searching: 'Searching…', noResult: 'No results.', searchFail: 'Search failed (internet?)',
    addPh: 'owner/name or GitHub URL', addBtn: 'Add by name or URL',
    prog: (d, t, c, a) => `${a === 'uninstall' ? 'Removing' : 'Downloading'} ${Math.min(d + 1, t)}/${t} · ${c}`, progDone: f => f.length ? `Done, failed: ${f.join(', ')}` : 'Done.',
    noInst: 'No libraries installed.', installed: 'installed', queued: 'queued',
    vsTitle: 'VS Code', vsNo: 'VS Code not found', vsOk: 'VS Code found', vsExtOk: 'PlatformIO extension installed', vsExtNo: 'PlatformIO extension missing',
    vsInstall: 'Install extension', vsOpen: 'Open code in VS Code', vsNote: 'Opens under Documents\\PlatformIO\\Projects. Saving in VS Code brings the code here, and what you type here goes to VS Code.',
    vsLinked: p => `Linked: ${p}`, vsSynced: 'Updated from VS Code',
    mcp: 'Claude (MCP server)', mcpOn: 'On', mcpNote: 'With this server Claude can read and build the circuit, write and compile code, upload to the board and read the serial port. Only this computer can connect, with a key.',
    mcpAdd: 'Add to Claude Code', mcpCopy: 'Copy command', mcpDesk: 'Copy Claude desktop config', copied: 'Copied',
    mcpFail: 'Could not start the server', mcpCalls: (n, l) => n ? `${n} calls · last: ${l}` : 'No calls yet', mcpBusy: 'Claude: '
  };
  let L = TR, tk = null, info = { pio: false }, busy = false, monOn = false, lastPorts = '', libSeg = 'top', lastLib = null, mcpLast = '';
  const queued = new Set();

  /* ================= gerçek kart çubuğu (kod sekmesi) ================= */
  function msg(t, cls) { const m = $('#tk-hw-msg'); if (m) { m.textContent = t || ''; m.className = 'tk-hw-msg' + (cls ? ' ' + cls : ''); } }
  function log(t) {
    const el = $('#tk-hw-log'); if (!el) return;
    el.classList.add('on');
    el.textContent += t + '\n';
    if (el.textContent.length > 60000) el.textContent = el.textContent.slice(-40000);
    el.scrollTop = el.scrollHeight;
    const bl = $('#tk-b-log'); if (bl && bl.classList.contains('on')) { bl.textContent = el.textContent.slice(-6000); bl.scrollTop = bl.scrollHeight; }
  }
  function setBusy(b) {
    busy = b;
    ['#tk-hw-build', '#tk-hw-up'].forEach(s => { const e = $(s); if (e) e.disabled = b; });
    const st = $('#tk-hw-stop'); if (st) st.disabled = !b;
    const hw = $('#tk-hw'); if (hw) hw.classList.toggle('busy', b);
  }
  function board() { const b = window.tkApi.board(''); return b; }

  function fillPorts(force) {
    tk.ports(js => {
      if (js === lastPorts && !force) return;
      lastPorts = js;
      const ps = JSON.parse(js), sel = $('#tk-hw-port'); if (!sel) return;
      const cur = sel.value;
      sel.innerHTML = ps.length ? ps.map(p => `<option value="${esc(p.port)}">${esc(p.port)}${p.desc ? ' · ' + esc(p.desc) : ''}</option>`).join('')
        : `<option value="">${esc(L.noport)}</option>`;
      if (ps.some(p => p.port === cur)) sel.value = cur;
    });
  }

  function run(upload) {
    if (busy) return;
    if (!info.pio) { msg(L.nopio, 'bad'); return; }
    const b = board();
    if (!b) { msg(L.pickboard, 'bad'); return; }
    const port = $('#tk-hw-port').value;
    $('#tk-hw-log').textContent = '';
    tk.run(getCode(), b.type, b.mcu, port, upload, js => {
      const r = JSON.parse(js);
      if (!r.ok) msg({ no_board: L.noboard, no_pio: L.nopio, busy: L.busyMsg }[r.msg] || r.msg, 'bad');
    });
  }

  function monitor(on) {
    const btn = $('#tk-hw-mon'), port = $('#tk-hw-port').value;
    if (!on) { tk.monitorStop(); monOn = false; btn.classList.remove('on'); btn.textContent = L.mon; $('#tk-hw-send').classList.remove('on'); return; }
    if (!port) { msg(L.noport, 'bad'); return; }
    tk.monitor(port, getCode(), js => {
      const r = JSON.parse(js);
      if (!r.ok) { msg(L.monFail + ': ' + r.msg, 'bad'); return; }
      monOn = true; btn.classList.add('on'); btn.textContent = L.monStop;
      $('#tk-hw-send').classList.add('on');
      msg(`${L.monOpen} · ${port} · ${r.baud} baud`, 'ok');
      $('#tk-hw-log').classList.add('on');
    });
  }

  function vsOpen() {
    const b = board();
    if (!b) { msg(L.pickboard, 'bad'); return; }
    tk.vsOpen(getCode(), b.type, b.mcu, ($('#tk-hw-port') || {}).value || '', js => {
      const r = JSON.parse(js);
      if (!r.ok) { msg(r.msg === 'no_code' ? L.vsNo : r.msg === 'no_board' ? L.noboard : r.msg, 'bad'); return; }
      codeLink = c => tk.codeEdited(c);
      msg(L.vsLinked(r.msg), 'ok');
      refreshEnv();
    });
  }

  function mountHw() {
    const acts = $('#dv-code-panel .dv-code-acts');
    if (!acts) return false;
    if ($('#tk-hw')) return true;
    // sitenin "Yükle & Çalıştır"ı simülasyondur: gerçek karta yüklemeyle karışmasın
    const sr = $('#btn-code-run'); if (sr) { sr.textContent = L.simRun; sr.title = L.simTitle; sr.classList.remove('primary'); }
    const ct = $('#rtab-code span'); if (ct) ct.textContent = L.codeTab;
    const box = document.createElement('div');
    box.className = 'tk-hw'; box.id = 'tk-hw';
    box.innerHTML = `
      <div class="tk-hw-h"><span>${esc(L.hwTitle)}</span><small>${esc(L.hwSub)}</small></div>
      <div class="tk-hw-row">
        <select id="tk-hw-port" title="${esc(L.port)}"></select>
        <button type="button" class="btn-code tk-ico" id="tk-hw-ref" title="${esc(L.refresh)}">↻</button>
      </div>
      <div class="tk-hw-row">
        <button type="button" class="btn-code primary" id="tk-hw-up" title="Ctrl+U">${esc(L.upload)}</button>
        <button type="button" class="btn-code" id="tk-hw-build" title="Ctrl+B">${esc(L.build)}</button>
        <button type="button" class="btn-code" id="tk-hw-stop" disabled>${esc(L.stop)}</button>
        <button type="button" class="btn-code" id="tk-hw-mon" title="Ctrl+M">${esc(L.mon)}</button>
        <button type="button" class="btn-code" id="tk-hw-vs" title="${esc(L.vsOpen)}">${esc(L.vs)}</button>
      </div>
      <div class="tk-hw-msg" id="tk-hw-msg"></div>
      <pre class="tk-hw-log" id="tk-hw-log"></pre>
      <div class="tk-hw-send" id="tk-hw-send"><input type="text" id="tk-hw-in" placeholder="Serial…"><button type="button" class="btn-code" id="tk-hw-sendb">${esc(L.send)}</button></div>
      <div class="tk-hw-keys">${esc(L.keys)}</div>`;
    acts.insertAdjacentElement('afterend', box);
    $('#tk-hw-ref').onclick = () => fillPorts(true);
    $('#tk-hw-up').onclick = () => run(true);
    $('#tk-hw-build').onclick = () => run(false);
    $('#tk-hw-stop').onclick = () => tk.stop();
    $('#tk-hw-mon').onclick = () => monitor(!monOn);
    $('#tk-hw-vs').onclick = vsOpen;
    const send = () => { const i = $('#tk-hw-in'); if (i.value) { tk.send(i.value); log('» ' + i.value); i.value = ''; } };
    $('#tk-hw-sendb').onclick = send;
    $('#tk-hw-in').addEventListener('keydown', e => { if (e.key === 'Enter') send(); });
    box.addEventListener('keydown', e => e.stopPropagation());   // R / Del kısayolları yazarken tetiklenmesin
    fillPorts(true);
    if (!info.pio) msg(L.nopio, 'bad');
    return true;
  }

  /* ================= Kart sekmesi ================= */
  function showBoardTab(on) {
    const pane = $('#tk-pane-board'), tab = $('#rtab-board'); if (!pane) return;
    pane.style.display = on ? 'flex' : 'none';
    pane.classList.toggle('on', on);
    tab.classList.toggle('on', on);
    if (on) {
      ['#dv-pane-ins', '#dv-pane-code'].forEach(s => { const e = $(s); if (e) { e.style.display = 'none'; e.classList.remove('on'); } });
      ['#rtab-ins', '#rtab-code'].forEach(s => { const e = $(s); if (e) e.classList.remove('on'); });
      $('#dv').classList.add('ins-open');
      refreshEnv(); refreshLibs();
    }
  }

  function mountBoardTab() {
    const tabs = $('#dv-rtabs'), ins = $('#dv-ins'); if (!tabs || !ins) return false;
    if ($('#rtab-board')) return true;
    const t = document.createElement('button');
    t.type = 'button'; t.className = 'dv-rtab'; t.id = 'rtab-board'; t.title = L.tabTitle;
    t.innerHTML = `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="5" width="14" height="14" rx="2"/><path d="M9 1v4M15 1v4M9 19v4M15 19v4M1 9h4M1 15h4M19 9h4M19 15h4"/></svg><span>${esc(L.tab)}</span>`;
    $('#rtab-code').insertAdjacentElement('afterend', t);
    const pane = document.createElement('div');
    pane.className = 'dv-tab-pane tk-board'; pane.id = 'tk-pane-board'; pane.style.display = 'none';
    pane.innerHTML = `
      <section class="tk-sec" id="tk-s-pio">
        <h4>${esc(L.pio)}</h4>
        <div class="tk-stat" id="tk-pio-stat"></div>
        <div class="tk-row" id="tk-pio-act"></div>
      </section>
      <section class="tk-sec" id="tk-s-lib">
        <h4>${esc(L.libs)}<span class="tk-sp"></span><button type="button" class="tk-link" id="tk-lib-folder">${esc(L.folder)}</button></h4>
        <div class="tk-stat" id="tk-lib-sum"></div>
        <div class="tk-prog" id="tk-lib-prog"><div class="tk-prog-t"><span id="tk-lib-prog-t"></span><button type="button" class="tk-link" id="tk-lib-cancel">${esc(L.cancel)}</button></div><div class="tk-bar"><i id="tk-lib-bar"></i></div></div>
        <div class="tk-seg" id="tk-lib-seg">
          <button type="button" data-seg="top" class="on">${esc(L.segTop)}</button>
          <button type="button" data-seg="search">${esc(L.segSearch)}</button>
          <button type="button" data-seg="inst">${esc(L.segInst)}</button>
        </div>
        <div class="tk-seg-p" data-seg="top">
          <button type="button" class="btn-code primary tk-wide" id="tk-lib-all"></button>
          <div class="tk-list" id="tk-lib-top"></div>
        </div>
        <div class="tk-seg-p" data-seg="search" style="display:none">
          <input type="search" id="tk-lib-q" placeholder="${esc(L.searchPh)}">
          <div class="tk-list" id="tk-lib-res"></div>
          <div class="tk-row"><input type="text" id="tk-lib-spec" placeholder="${esc(L.addPh)}"><button type="button" class="btn-code" id="tk-lib-add">${esc(L.add)}</button></div>
        </div>
        <div class="tk-seg-p" data-seg="inst" style="display:none">
          <div class="tk-list" id="tk-lib-inst"></div>
        </div>
        <div class="tk-note">${esc(L.libNote)}</div>
      </section>
      <section class="tk-sec" id="tk-s-vs">
        <h4>${esc(L.vsTitle)}</h4>
        <div class="tk-stat" id="tk-vs-stat"></div>
        <div class="tk-row"><button type="button" class="btn-code" id="tk-vs-open">${esc(L.vsOpen)}</button><button type="button" class="btn-code" id="tk-vs-ext" style="display:none">${esc(L.vsInstall)}</button></div>
        <div class="tk-note">${esc(L.vsNote)}</div>
      </section>
      <section class="tk-sec" id="tk-s-mcp">
        <h4>${esc(L.mcp)}<span class="tk-sp"></span><label class="tk-switch"><input type="checkbox" id="tk-mcp-on"><i></i></label></h4>
        <div class="tk-note">${esc(L.mcpNote)}</div>
        <div id="tk-mcp-body" style="display:none">
          <code class="tk-code" id="tk-mcp-url"></code>
          <div class="tk-row">
            <button type="button" class="btn-code primary" id="tk-mcp-add">${esc(L.mcpAdd)}</button>
            <button type="button" class="btn-code" id="tk-mcp-copy">${esc(L.mcpCopy)}</button>
            <button type="button" class="btn-code" id="tk-mcp-desk">${esc(L.mcpDesk)}</button>
          </div>
          <div class="tk-stat" id="tk-mcp-stat"></div>
        </div>
      </section>
      <pre class="tk-hw-log tk-b-log" id="tk-b-log"></pre>`;
    ins.insertBefore(pane, $('#dv-pane-code').nextSibling);
    pane.addEventListener('keydown', e => e.stopPropagation());

    t.addEventListener('click', () => showBoardTab(true));
    ['#rtab-ins', '#rtab-code', '#dv-btn-code'].forEach(s => { const e = $(s); if (e) e.addEventListener('click', () => showBoardTab(false), true); });

    $('#tk-lib-folder').onclick = () => tk.libFolder();
    $('#tk-lib-cancel').onclick = () => tk.libCancel();
    $('#tk-lib-seg').addEventListener('click', e => {
      const b = e.target.closest('button[data-seg]'); if (!b) return;
      libSeg = b.dataset.seg;
      pane.querySelectorAll('#tk-lib-seg button').forEach(x => x.classList.toggle('on', x === b));
      pane.querySelectorAll('.tk-seg-p').forEach(p => p.style.display = p.dataset.seg === libSeg ? '' : 'none');
      if (libSeg === 'search') $('#tk-lib-q').focus();
    });
    $('#tk-lib-all').onclick = () => { if (lastLib) install(lastLib.top.filter(x => !x.installed).map(x => x.spec)); };
    let qt = 0, rid = 0;
    $('#tk-lib-q').addEventListener('input', e => {
      clearTimeout(qt);
      const q = e.target.value.trim();
      if (q.length < 2) { $('#tk-lib-res').innerHTML = ''; return; }
      qt = setTimeout(() => { $('#tk-lib-res').innerHTML = `<div class="tk-empty">${esc(L.searching)}</div>`; tk.libSearch(q, String(++rid)); }, 350);
    });
    tk.searchResult.connect((r, js) => {
      if (r !== String(rid)) return;
      const d = JSON.parse(js), box = $('#tk-lib-res');
      if (!d.ok) { box.innerHTML = `<div class="tk-empty">${esc(L.searchFail)}</div>`; return; }
      box.innerHTML = d.items.length ? d.items.map(x => libRow(x.spec, x.name, x.desc + (x.version ? ' · ' + x.version : ''), x.installed, x.owner)).join('') : `<div class="tk-empty">${esc(L.noResult)}</div>`;
    });
    const addSpec = () => { const i = $('#tk-lib-spec'); if (i.value.trim()) { install([i.value.trim()]); i.value = ''; } };
    $('#tk-lib-add').onclick = addSpec;
    $('#tk-lib-spec').addEventListener('keydown', e => { if (e.key === 'Enter') addSpec(); });
    pane.addEventListener('click', e => {
      const b = e.target.closest('button[data-lib]'); if (!b) return;
      if (b.dataset.do === 'add') install([b.dataset.lib]); else uninstall(b.dataset.lib);
    });
    $('#tk-vs-open').onclick = () => { vsOpen(); };
    $('#tk-vs-ext').onclick = () => { tk.vsInstallExt(() => { $('#tk-b-log').classList.add('on'); }); };
    $('#tk-mcp-on').addEventListener('change', e => tk.mcpSet(e.target.checked, js => {
      const r = JSON.parse(js); if (!r.ok) { e.target.checked = false; $('#tk-mcp-stat').textContent = L.mcpFail + ': ' + r.msg; }
      refreshEnv();
    }));
    const flash = (b, t) => { const o = b.textContent; b.textContent = t; setTimeout(() => b.textContent = o, 1300); };
    $('#tk-mcp-copy').onclick = e => { tk.copy('claude'); flash(e.target, L.copied); };
    $('#tk-mcp-desk').onclick = e => { tk.copy('desktop'); flash(e.target, L.copied); };
    $('#tk-mcp-add').onclick = () => { $('#tk-b-log').classList.add('on'); tk.mcpAddClaude(() => { }); };
    return true;
  }

  function libRow(spec, name, desc, inst, owner) {
    const q = queued.has(spec);
    const act = inst ? `<button type="button" class="tk-link" data-lib="${esc(spec)}" data-do="rm">${esc(L.remove)}</button>`
      : q ? `<span class="tk-tag">${esc(L.queued)}</span>`
        : `<button type="button" class="btn-code" data-lib="${esc(spec)}" data-do="add">${esc(L.add)}</button>`;
    return `<div class="tk-li${inst ? ' inst' : ''}"><div class="tk-li-t"><b>${esc(name)}</b>${owner ? `<small>${esc(owner)}</small>` : ''}<span>${esc(desc)}</span></div>${inst ? `<span class="tk-tag ok">${esc(L.installed)}</span>` : ''}${act}</div>`;
  }

  function install(specs) {
    if (!specs.length) return;
    if (!info.pio) { $('#tk-lib-sum').textContent = L.nopio; return; }
    specs.forEach(s => queued.add(s));
    tk.libInstall(JSON.stringify(specs), () => { refreshLibs(); });
  }
  function uninstall(spec) { tk.libUninstall(spec, () => refreshLibs()); }

  function refreshLibs() {
    if (!$('#tk-pane-board')) return;
    tk.libList(js => {
      const d = lastLib = JSON.parse(js);
      d.installed.forEach(x => queued.delete(x.spec));
      const miss = d.top.filter(x => !x.installed).length;
      const all = $('#tk-lib-all');
      all.textContent = miss ? L.allTop(Math.round(d.topMB * miss / d.top.length)) + (miss < d.top.length ? ` · ${miss}` : '') : L.allDone;
      all.disabled = !miss;
      $('#tk-lib-top').innerHTML = d.top.map(x => libRow(x.spec, x.spec.split('/')[1], L === EN ? x.en : x.tr, x.installed, x.spec.split('/')[0])).join('');
      $('#tk-lib-inst').innerHTML = d.installed.length ? d.installed.map(x => libRow(x.spec, x.name, x.version, true, x.owner)).join('') : `<div class="tk-empty">${esc(L.noInst)}</div>`;
    });
  }

  function refreshEnv() {
    if (!tk) return;
    tk.env(js => {
      const e = JSON.parse(js);
      info.pio = e.pio;
      const ps = $('#tk-pio-stat'); if (!ps) return;
      ps.innerHTML = `<i class="dot ${e.pio ? 'ok' : 'bad'}"></i>${esc(e.pio ? L.pioOk(e.pioVersion) : L.pioNo)}`;
      $('#tk-pio-act').innerHTML = e.pio ? '' : `<button type="button" class="btn-code primary" id="tk-pio-setup" ${e.setup ? 'disabled' : ''}>${esc(e.setup ? L.pioSetupRun : L.pioSetup)}</button><div class="tk-note">${esc(L.pioSetupNote)}</div>`;
      const sb = $('#tk-pio-setup');
      if (sb) sb.onclick = () => tk.setupPio(js2 => {
        const r = JSON.parse(js2);
        $('#tk-b-log').classList.add('on');
        if (!r.ok) $('#tk-pio-stat').textContent = r.msg === 'no_python' ? L.noPython : r.msg;
        refreshEnv();
      });
      $('#tk-lib-sum').textContent = L.libSum(e.libCount, e.libMB);
      const v = e.vs;
      $('#tk-vs-stat').innerHTML = `<i class="dot ${v.code ? 'ok' : 'bad'}"></i>${esc(v.code ? L.vsOk : L.vsNo)}` +
        (v.code ? ` · <i class="dot ${v.ext ? 'ok' : 'bad'}"></i>${esc(v.ext ? L.vsExtOk : L.vsExtNo)}` : '') +
        (v.proj ? `<br><small>${esc(L.vsLinked(v.proj))}</small>` : '');
      $('#tk-vs-ext').style.display = v.code && !v.ext ? '' : 'none';
      $('#tk-vs-open').disabled = !v.code;
      const m = e.mcp;
      $('#tk-mcp-on').checked = m.on;
      $('#tk-mcp-body').style.display = m.on ? '' : 'none';
      $('#tk-mcp-url').textContent = m.url;
      $('#tk-mcp-add').style.display = m.claude ? '' : 'none';
      $('#tk-mcp-stat').innerHTML = `<i class="dot ${m.running ? 'ok' : 'bad'}"></i>${esc(m.running ? L.mcpCalls(m.calls, mcpLast) : L.mcpFail)}`;
    });
  }

  /* ================= kısayollar ================= */
  document.addEventListener('keydown', e => {
    if (!e.ctrlKey || e.altKey || e.shiftKey || !$('#tk-hw')) return;
    const k = e.key.toLowerCase();
    if (k === 'u') { e.preventDefault(); run(true); }
    else if (k === 'b') { e.preventDefault(); run(false); }
    else if (k === 'm') { e.preventDefault(); monitor(!monOn); }
  }, true);

  /* ================= bağlantı ================= */
  new QWebChannel(qt.webChannelTransport, ch => {
    tk = ch.objects.tk;
    tk.lang(l => {
      L = l === 'en' ? EN : TR;
      tk.info(js => {
        info = JSON.parse(js);
        const up = () => mountHw() && mountBoardTab();
        if (!up()) { const t = setInterval(() => { if (up()) clearInterval(t); }, 300); }
        restoreCode(); resizer();
      });
    });
    setInterval(() => saveCode(false), 1200);
    tk.log.connect(log);
    tk.serial.connect(t => {
      const el = $('#tk-hw-log'); if (!el) return;
      el.classList.add('on'); el.textContent += t;
      if (el.textContent.length > 60000) el.textContent = el.textContent.slice(-40000);
      el.scrollTop = el.scrollHeight;
    });
    tk.done.connect((ok, kind) => {
      setBusy(false);
      msg(ok ? (kind === 'upload' ? L.okUpload : L.okBuild) : L.fail, ok ? 'ok' : 'bad');
    });
    tk.state.connect(s => {
      if (s.startsWith('busy:')) { setBusy(true); msg(s === 'busy:upload' ? L.uploading : L.building); }
      if (s.startsWith('reopen:')) { monOn = false; setTimeout(() => monitor(true), 1200); }
    });
    tk.libProgress.connect(js => {
      const p = JSON.parse(js), box = $('#tk-lib-prog'); if (!box) return;
      box.classList.toggle('on', p.busy || p.failed.length > 0);
      $('#tk-lib-prog-t').textContent = p.busy ? L.prog(p.done, p.total, p.current, p.action) : L.progDone(p.failed);
      $('#tk-lib-cancel').style.display = p.busy ? '' : 'none';
      $('#tk-lib-bar').style.width = (p.total ? Math.round(100 * p.done / p.total) : 0) + '%';
      if (!p.busy && !p.failed.length) setTimeout(() => box.classList.remove('on'), 2500);
    });
    let lt = 0;
    tk.libChanged.connect(() => { clearTimeout(lt); lt = setTimeout(() => { refreshLibs(); refreshEnv(); }, 200); });
    tk.setupDone.connect((ok, m) => {
      info.pio = ok;
      const ps = $('#tk-pio-stat'); if (ps) ps.textContent = ok ? L.pioSetupOk : (m === 'no_python' ? L.noPython : L.pioSetupFail);
      if (ok) msg(''); refreshEnv();
    });
    tk.vsCode.connect(c => {
      const norm = s => s.replace(/\r\n/g, '\n');
      if (norm(c) === norm(getCode())) return;
      const E = ed(); if (E && E.setEditorCode) E.setEditorCode(norm(c)); else textarea().value = norm(c);
      lastSaved = getCode(); try { localStorage.setItem(LS_CODE, lastSaved); } catch (e) { }
      const st = $('#code-status-txt'); if (st) { st.textContent = L.vsSynced; st.className = ''; }
    });
    tk.mcpActivity.connect(n => { mcpLast = n; const s = $('#tk-mcp-stat'); if (s && $('#tk-pane-board').classList.contains('on')) refreshEnv(); });
    // USB takılınca / çıkınca port listesi
    setInterval(() => { if (!busy && !monOn && $('#tk-hw-port') && document.visibilityState === 'visible') fillPorts(false); }, 4000);
  });
})();
