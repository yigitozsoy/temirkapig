"""MCP araçları: devre aracı (web görünümü, tk-bridge.js'teki window.tkApi), PlatformIO, seri port, kütüphaneler."""
import json

from PyQt6.QtCore import QTimer

from . import flasher, libs
from .mcp import _err, _text

S = {"type": "string"}
N = {"type": "number"}


def _schema(props=None, req=None):
    return {"type": "object", "properties": props or {}, "required": req or []}


BOARD_ARG = {"type": "string", "description": "Board: a part ref in the circuit (e.g. 'ESP'), or a board part type "
                                              "(e.g. 'esp32-devkitc', 'arduino-uno'). Default: the board selected in the code editor."}

TOOLS = [
    ("get_circuit", "Read the circuit in the editor: parts as [ref, type, x, y, props, rotation], wires as "
                    "['REF.pin', 'REF.pin'], the selected board and the code.", _schema()),
    ("set_circuit", "Replace the circuit. parts: [[ref, type, x, y, props?, rotation?], ...] (x/y in px, ~100-200 px "
                    "apart), wires: [['REF.pin', 'REF.pin'], ...] using pin names from list_part_types. Optionally code.",
     _schema({"parts": {"type": "array", "items": {"type": "array"}},
              "wires": {"type": "array", "items": {"type": "array", "items": S}},
              "code": S}, ["parts"])),
    ("list_part_types", "Search the part library (boards, sensors, passives, power, displays...). Returns type ids, "
                        "names, categories, pin names and default props.",
     _schema({"query": {"type": "string", "description": "e.g. 'esp32', 'hx711', 'led', 'direnç'"},
              "category": S})),
    ("get_code", "Read the Arduino / C++ sketch in the code editor.", _schema()),
    ("set_code", "Put an Arduino sketch into the code editor (shown to the user).", _schema({"code": S}, ["code"])),
    ("run_simulation", "Start or stop the in-app simulation of the sketch on the circuit.",
     _schema({"run": {"type": "boolean"}}, ["run"])),
    ("list_boards", "Board part types that can be built / uploaded with PlatformIO, and the boards in the circuit.", _schema()),
    ("list_ports", "Serial / USB ports with connected boards.", _schema()),
    ("build", "Compile the sketch with PlatformIO for the board. Returns success and the build log tail. "
              "The first build of a platform downloads its toolchain (minutes).",
     _schema({"code": {"type": "string", "description": "Sketch; default: the editor's code"}, "board": BOARD_ARG})),
    ("upload", "Compile and upload the sketch to the real board on a serial port. Only when the user asked for it.",
     _schema({"port": {"type": "string", "description": "e.g. COM5 (list_ports)"},
              "code": {"type": "string", "description": "Sketch; default: the editor's code"}, "board": BOARD_ARG},
             ["port"])),
    ("serial_read", "Read a serial port for some seconds (baud from Serial.begin in the editor's code by default).",
     _schema({"port": S, "seconds": N, "baud": N}, ["port"])),
    ("serial_write", "Send a line to a serial port, then read the answer for some seconds.",
     _schema({"port": S, "text": S, "seconds": N, "baud": N}, ["port", "text"])),
    ("list_libraries", "Installed Arduino libraries (shared folder used by every build) and the recommended set.", _schema()),
    ("search_libraries", "Search the PlatformIO library registry (by popularity).", _schema({"query": S}, ["query"])),
    ("install_libraries", "Install libraries by registry name ('owner/name'), name, or git URL. recommended=true "
                          "installs the 50 recommended libraries (~190 MB).",
     _schema({"specs": {"type": "array", "items": S}, "recommended": {"type": "boolean"}})),
    ("open_in_vscode", "Open the sketch as a PlatformIO project in VS Code; edits sync back to the editor.",
     _schema({"board": BOARD_ARG})),
]


class McpTools:
    def __init__(self, page):
        self.page = page       # ElectroPage

    def schemas(self):
        return [{"name": n, "description": d, "inputSchema": s} for n, d, s in TOOLS]

    def call(self, name, a, reply):
        fn = getattr(self, "t_" + name, None)
        if fn is None:
            reply(_err(f"unknown tool: {name}"))
            return
        fn(a, reply)

    # ---- yardımcılar ----
    def _js(self, expr, cb):
        """window.tkApi üzerinde çağrı; sayfa hazır değilse yüklenince."""
        def go():
            self.page.view.page().runJavaScript(
                f"(function(){{try{{return JSON.stringify({{ok:true,v:{expr}}})}}catch(e){{return JSON.stringify({{ok:false,e:String(e)}})}}}})()",
                0, lambda r: cb(json.loads(r) if r else {"ok": False, "e": "no result"}))
        self.page.when_ready(go)

    def _board(self, a, cb):
        """-> (part_type, mcu) ya da hata metni."""
        b = (a.get("board") or "").strip()
        if b and flasher.board_for(b):
            cb((b, ""), None)
            return

        def got(r):
            if not r.get("ok") or not r.get("v"):
                cb(None, "No board: add a microcontroller board to the circuit or pass board=<type>.")
                return
            v = r["v"]
            cb((v["type"], v.get("mcu", "")), None)
        self._js(f"tkApi.board({json.dumps(b)})", got)

    def _code(self, a, cb):
        if a.get("code"):
            cb(a["code"])
        else:
            self._js("tkApi.getCode()", lambda r: cb(r.get("v") or ""))

    # ---- devre ----
    def t_get_circuit(self, a, reply):
        self._js("tkApi.getCircuit()", lambda r: reply(_text(r["v"]) if r.get("ok") else _err(r.get("e", ""))))

    def t_set_circuit(self, a, reply):
        arg = json.dumps({"parts": a.get("parts") or [], "wires": a.get("wires") or [], "code": a.get("code")})
        self._js(f"tkApi.setCircuit({arg})", lambda r: reply(_text(r["v"]) if r.get("ok") else _err(r.get("e", ""))))

    def t_list_part_types(self, a, reply):
        self._js(f"tkApi.partTypes({json.dumps(a.get('query') or '')},{json.dumps(a.get('category') or '')})",
                 lambda r: reply(_text(r["v"]) if r.get("ok") else _err(r.get("e", ""))))

    def t_get_code(self, a, reply):
        self._js("tkApi.getCode()", lambda r: reply(_text(r.get("v") or "") if r.get("ok") else _err(r.get("e", ""))))

    def t_set_code(self, a, reply):
        self._js(f"tkApi.setCode({json.dumps(a.get('code') or '')})", lambda r: reply(_text("ok") if r.get("ok") else _err(r.get("e", ""))))

    def t_run_simulation(self, a, reply):
        self._js(f"tkApi.simulate({json.dumps(bool(a.get('run')))})", lambda r: reply(_text(r.get("v")) if r.get("ok") else _err(r.get("e", ""))))

    def t_list_boards(self, a, reply):
        def got(r):
            reply(_text({"supported": {k: f"{p}/{b}" for k, (p, b) in flasher.BOARDS.items()},
                         "also": "raspberry-pi-pico* (raspberrypi/pico)",
                         "in_circuit": (r.get("v") if r.get("ok") else [])}))
        self._js("tkApi.boards()", got)

    def t_list_ports(self, a, reply):
        self.page.ensure()
        reply(_text(json.loads(self.page.bridge.ports())))

    # ---- derleme / yükleme ----
    def _flash(self, a, reply, upload):
        self.page.ensure()
        fl = self.page.bridge.fl
        if fl.busy():
            reply(_err("A build / upload is already running."))
            return

        def with_board(bd, e):
            if e:
                reply(_err(e))
                return

            def with_code(code):
                if not code.strip():
                    reply(_err("No code."))
                    return
                log = []
                fl.line.connect(log.append)

                def fin(ok, _kind):
                    fl.line.disconnect(log.append)
                    fl.finished.disconnect(fin)
                    tail = "\n".join(log[-60:])
                    res = {"ok": ok, "board": f"{bd[0]}", "log_tail": tail}
                    reply(_text(res) if ok else {**_text(res), "isError": True})
                fl.finished.connect(fin)
                ok, msg = self.page.bridge.start(code, bd[0], bd[1], a.get("port") or "", upload)
                if not ok:
                    fl.line.disconnect(log.append)
                    fl.finished.disconnect(fin)
                    reply(_err({"no_pio": "PlatformIO is not installed (install it from the Board tab).",
                                "no_board": f"No PlatformIO board for {bd[0]}."}.get(msg, msg)))
            self._code(a, with_code)
        self._board(a, with_board)

    def t_build(self, a, reply):
        self._flash(a, reply, False)

    def t_upload(self, a, reply):
        self._flash(a, reply, True)

    # ---- seri ----
    def _serial(self, a, reply, text=None):
        from PyQt6.QtSerialPort import QSerialPort
        self.page.ensure()
        br = self.page.bridge
        port = a.get("port") or ""
        secs = max(0.2, min(float(a.get("seconds") or (1 if text else 3)), 30))
        out = []

        def collect(t):
            out.append(t)

        def with_baud(baud):
            if br.port is not None and br.port.portName() == port:
                br.serial.connect(collect)
                if text is not None:
                    br.send(text)
                QTimer.singleShot(int(secs * 1000), lambda: (br.serial.disconnect(collect),
                                                            reply(_text("".join(out) or "(no data)"))))
                return
            if self.page.bridge.fl.busy():
                reply(_err("Port busy: an upload is running."))
                return
            sp = QSerialPort()
            sp.setPortName(port)
            sp.setBaudRate(baud)
            if not sp.open(QSerialPort.OpenModeFlag.ReadWrite):
                reply(_err(f"Could not open {port}: {sp.errorString()}"))
                return
            sp.readyRead.connect(lambda: out.append(bytes(sp.readAll()).decode("utf-8", "replace")))
            if text is not None:
                sp.write((text + "\n").encode("utf-8"))

            def done():
                sp.close()
                sp.deleteLater()
                reply(_text({"port": port, "baud": baud, "data": "".join(out) or "(no data)"}))
            QTimer.singleShot(int(secs * 1000), done)

        if a.get("baud"):
            with_baud(int(a["baud"]))
        else:
            self._code({}, lambda c: with_baud(flasher.baud_of(c)))

    def t_serial_read(self, a, reply):
        self._serial(a, reply)

    def t_serial_write(self, a, reply):
        self._serial(a, reply, a.get("text") or "")

    # ---- kütüphaneler ----
    def t_list_libraries(self, a, reply):
        have = libs.installed_keys()
        reply(_text({"folder": libs.LIB_DIR, "installed": libs.installed(),
                     "recommended": [{"spec": s, "about": en, "installed": libs._key(s) in have}
                                     for s, _tr, en, _c in libs.TOP]}))

    def t_search_libraries(self, a, reply):
        self.page.ensure()
        lm = self.page.bridge.libs
        rid = "mcp-" + str(id(reply))

        def got(r, js):
            if r != rid:
                return
            lm.searched.disconnect(got)
            d = json.loads(js)
            reply(_text(d["items"]) if d.get("ok") else _err(d.get("msg", "search failed")))
        lm.searched.connect(got)
        lm.search(a.get("query") or "", rid)

    def t_install_libraries(self, a, reply):
        self.page.ensure()
        specs = list(a.get("specs") or [])
        if a.get("recommended"):
            specs += libs.TOP_SPECS
        if not specs:
            reply(_err("Give specs or recommended=true."))
            return

        def done(ok, failed):
            reply(_text({"ok": ok, "failed": failed, "installed": [x["spec"] for x in libs.installed()]}))
        ok, msg = self.page.bridge.libs.enqueue("install", specs, done)
        if not ok:
            reply(_err("PlatformIO is not installed." if msg == "no_pio" else msg))

    def t_open_in_vscode(self, a, reply):
        self.page.ensure()

        def with_board(bd, e):
            if e:
                reply(_err(e))
                return
            self._code({}, lambda code: reply(
                (lambda r: _text({"project": r[1]}) if r[0] else _err(r[1]))(self.page.bridge.vs.open(code, bd[0], bd[1]))))
        self._board(a, with_board)
