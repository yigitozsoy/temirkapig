/* temir kapıg köprüsü: kod editörüne "Gerçek kart" bölümü ekler. Kod, seçili kart türüyle PlatformIO'da derlenip
   USB'deki karta yüklenir (electro/flasher.py); seri monitör QSerialPort ile (electro/page.py Bridge). */
(function () {
  'use strict';
  if (typeof QWebChannel === 'undefined' || !window.qt) return;

  const $ = s => document.querySelector(s);
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  let lastPorts = '', tk = null, info = { pio: false, boards: [] }, busy = false, monOn = false, L = {};

  const TR = {
    title: 'Gerçek kart', sub: 'PlatformIO ile USB', port: 'Port', refresh: 'Portları yenile', noport: 'Kart bulunamadı (USB kablosunu takın)',
    build: '✓ Derle', upload: '⭳ Karta yükle', stop: '⏹ Durdur', mon: 'Seri monitör', monStop: 'Monitörü kapat', send: 'Gönder',
    nopio: 'PlatformIO bulunamadı. VS Code\'daki PlatformIO eklentisi kuruluysa bir kez VS Code\'u açıp kurulumunu bitirmesini bekleyin.',
    noboard: 'Bu kart türü için PlatformIO tanımı yok.', pickboard: 'Önce üstten bir kart seçin (devrede bir mikrodenetleyici olmalı).',
    building: 'Derleniyor… (ilk derlemede araç zinciri indirilir, birkaç dakika sürebilir)', uploading: 'Derlenip karta yükleniyor…',
    okBuild: 'Derleme başarılı.', okUpload: 'Karta yüklendi.', fail: 'Başarısız: ayrıntı günlükte.',
    monOpen: 'Seri monitör açık', monFail: 'Port açılamadı', log: 'Günlük', board: 'Kart'
  };
  const EN = {
    title: 'Real board', sub: 'USB via PlatformIO', port: 'Port', refresh: 'Refresh ports', noport: 'No board found (plug in the USB cable)',
    build: '✓ Build', upload: '⭳ Upload to board', stop: '⏹ Stop', mon: 'Serial monitor', monStop: 'Close monitor', send: 'Send',
    nopio: 'PlatformIO not found. If the PlatformIO extension is installed in VS Code, open VS Code once and let it finish setting up.',
    noboard: 'No PlatformIO definition for this board type.', pickboard: 'Pick a board above first (the circuit needs a microcontroller).',
    building: 'Building… (the first build downloads the toolchain, this can take a few minutes)', uploading: 'Building and uploading…',
    okBuild: 'Build succeeded.', okUpload: 'Uploaded to the board.', fail: 'Failed: see the log.',
    monOpen: 'Serial monitor open', monFail: 'Could not open port', log: 'Log', board: 'Board'
  };

  function board() {
    const sel = $('#code-board-sel'), E = window.DevreEditor;
    if (!sel || !E) return null;
    const P = E.doc.parts.find(p => p.id === sel.value);
    return P ? { type: P.type, mcu: (P.p && P.p.mcu) || '' } : null;
  }
  function code() { const ta = $('#code-textarea'); return ta ? ta.value : ''; }
  function msg(t, cls) { const m = $('#tk-hw-msg'); if (m) { m.textContent = t || ''; m.className = 'tk-hw-msg' + (cls ? ' ' + cls : ''); } }
  function log(t) {
    const el = $('#tk-hw-log'); if (!el) return;
    el.classList.add('on');
    el.textContent += t + '\n';
    if (el.textContent.length > 60000) el.textContent = el.textContent.slice(-40000);
    el.scrollTop = el.scrollHeight;
  }
  function setBusy(b) {
    busy = b;
    $('#tk-hw-build').disabled = b; $('#tk-hw-up').disabled = b; $('#tk-hw-stop').disabled = !b;
  }

  function fillPorts() {
    tk.ports(js => {
      if (js === lastPorts) return;
      lastPorts = js;
      const ps = JSON.parse(js), sel = $('#tk-hw-port'), cur = sel.value;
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
    tk.run(code(), b.type, b.mcu, port, upload, js => {
      const r = JSON.parse(js);
      if (!r.ok) { msg(r.msg === 'no_board' ? L.noboard : r.msg === 'no_pio' ? L.nopio : r.msg, 'bad'); return; }
      setBusy(true);
      msg(upload ? L.uploading : L.building);
    });
  }

  function monitor(on) {
    const btn = $('#tk-hw-mon'), port = $('#tk-hw-port').value;
    if (!on) { tk.monitorStop(); monOn = false; btn.textContent = L.mon; $('#tk-hw-send').classList.remove('on'); return; }
    if (!port) { msg(L.noport, 'bad'); return; }
    tk.monitor(port, code(), js => {
      const r = JSON.parse(js);
      if (!r.ok) { msg(L.monFail + ': ' + r.msg, 'bad'); return; }
      monOn = true; btn.textContent = L.monStop;
      $('#tk-hw-send').classList.add('on');
      msg(`${L.monOpen} · ${port} · ${r.baud} baud`, 'ok');
      $('#tk-hw-log').classList.add('on');
    });
  }

  function mount() {
    const acts = $('#dv-code-panel .dv-code-acts');
    if (!acts || $('#tk-hw')) return !!acts;
    const box = document.createElement('div');
    box.className = 'tk-hw'; box.id = 'tk-hw';
    box.innerHTML = `
      <div class="tk-hw-h">${esc(L.title)}<small>${esc(L.sub)}</small></div>
      <div class="tk-hw-row">
        <select id="tk-hw-port" title="${esc(L.port)}"></select>
        <button type="button" class="btn-code" id="tk-hw-ref" title="${esc(L.refresh)}">↻</button>
      </div>
      <div class="tk-hw-row">
        <button type="button" class="btn-code primary" id="tk-hw-up">${esc(L.upload)}</button>
        <button type="button" class="btn-code" id="tk-hw-build">${esc(L.build)}</button>
        <button type="button" class="btn-code" id="tk-hw-stop" disabled>${esc(L.stop)}</button>
        <button type="button" class="btn-code" id="tk-hw-mon">${esc(L.mon)}</button>
      </div>
      <div class="tk-hw-msg" id="tk-hw-msg"></div>
      <pre class="tk-hw-log" id="tk-hw-log"></pre>
      <div class="tk-hw-send" id="tk-hw-send"><input type="text" id="tk-hw-in" placeholder="Serial…"><button type="button" class="btn-code" id="tk-hw-sendb">${esc(L.send)}</button></div>`;
    acts.insertAdjacentElement('afterend', box);
    $('#tk-hw-ref').onclick = fillPorts;
    $('#tk-hw-up').onclick = () => run(true);
    $('#tk-hw-build').onclick = () => run(false);
    $('#tk-hw-stop').onclick = () => tk.stop();
    $('#tk-hw-mon').onclick = () => monitor(!monOn);
    const send = () => { const i = $('#tk-hw-in'); if (i.value) { tk.send(i.value); log('» ' + i.value); i.value = ''; } };
    $('#tk-hw-sendb').onclick = send;
    $('#tk-hw-in').addEventListener('keydown', e => { if (e.key === 'Enter') send(); });
    // klavye kısayolları (R, Del…) editörde metin yazarken tetiklenmesin
    box.addEventListener('keydown', e => e.stopPropagation());
    fillPorts();
    if (!info.pio) msg(L.nopio, 'bad');
    return true;
  }

  new QWebChannel(qt.webChannelTransport, ch => {
    tk = ch.objects.tk;
    tk.lang(l => {
      L = l === 'en' ? EN : TR;
      tk.info(js => {
        info = JSON.parse(js);
        if (!mount()) { const t = setInterval(() => { if (mount()) clearInterval(t); }, 300); }
      });
    });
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
      if (s.startsWith('reopen:')) { monOn = false; setTimeout(() => monitor(true), 1200); }
    });
    // USB takılınca / çıkınca port listesi
    setInterval(() => { if (!busy && !monOn && $('#tk-hw-port') && document.visibilityState === 'visible') fillPorts(); }, 4000);
  });
})();
