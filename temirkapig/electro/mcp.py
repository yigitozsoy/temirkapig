"""MCP sunucusu: Claude (Claude Code, Claude masaüstü) devre aracını ve gerçek kartı buradan kullanır.

Taşıma: MCP "Streamable HTTP", yalnızca JSON yanıt (SSE yok), http://127.0.0.1:<port>/mcp. Yalnızca bu bilgisayardan
bağlanılır, her istek "Authorization: Bearer <anahtar>" ister, tarayıcıdan gelen yabancı Origin reddedilir
(DNS yeniden bağlama). Sunucu Qt olay döngüsünde çalışır (QTcpServer): araçlar arayüzle aynı nesneleri kullanır,
uzun süren derleme / yükleme yanıtı bitince yollanır, arayüz donmaz.

Kayıt (Claude Code):  claude mcp add --transport http temirkapig http://127.0.0.1:<port>/mcp
                       --header "Authorization: Bearer <anahtar>"
"""
import json
import secrets

from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtNetwork import QAbstractSocket, QHostAddress, QTcpServer

from .. import __version__
from ..config import prefs

DEFAULT_PORT = 39517
VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
MAX_BODY = 4 * 1024 * 1024


def token():
    t = prefs.get("mcp_token")
    if not t:
        t = secrets.token_urlsafe(24)
        prefs.set("mcp_token", t)
    return t


def port():
    try:
        return int(prefs.get("mcp_port") or DEFAULT_PORT)
    except (TypeError, ValueError):
        return DEFAULT_PORT


def url():
    return f"http://127.0.0.1:{port()}/mcp"


def claude_cmd():
    return f'claude mcp add --transport http --scope user temirkapig {url()} --header "Authorization: Bearer {token()}"'


def desktop_json():
    """Claude masaüstü (claude_desktop_config.json) için: mcp-remote köprüsü (Node.js)."""
    return json.dumps({"temirkapig": {"command": "npx", "args": [
        "-y", "mcp-remote", url(), "--header", f"Authorization: Bearer {token()}"]}}, indent=2)


def _text(obj):
    return {"content": [{"type": "text", "text": obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, indent=1)}]}


def _err(msg):
    return {"content": [{"type": "text", "text": msg}], "isError": True}


class McpServer(QObject):
    activity = pyqtSignal(str)     # arayüzde son çağrı

    def __init__(self, tools, parent=None):
        super().__init__(parent)
        self.tools = tools          # McpTools
        self.srv = None
        self.calls = 0
        self.conns = {}

    def running(self):
        return self.srv is not None and self.srv.isListening()

    def start(self):
        if self.running():
            return True, ""
        self.srv = QTcpServer(self)
        if not self.srv.listen(QHostAddress(QHostAddress.SpecialAddress.LocalHost), port()):
            err = self.srv.errorString()
            self.srv = None
            return False, err
        self.srv.newConnection.connect(self._accept)
        return True, ""

    def stop(self):
        for key in list(self.conns):
            self._close(key, abort=True)
        if self.srv is not None:
            self.srv.close()
            self.srv.deleteLater()
            self.srv = None

    # ---- HTTP ----
    # Bağlantılar Python tarafında tutulur (self.conns): soket yalnızca _close'ta silinir; yanıt geldiğinde istemci
    # gitmişse (uzun derleme) silinmiş sokete dokunulmaz.
    def _accept(self):
        while self.srv is not None and self.srv.hasPendingConnections():
            s = self.srv.nextPendingConnection()
            key = id(s)
            t = QTimer(self)
            t.setSingleShot(True)
            t.timeout.connect(lambda key=key: self._close(key, abort=True))
            t.start(15 * 60 * 1000)          # asılı bağlantı kalmasın (en uzun derleme payı)
            self.conns[key] = {"s": s, "buf": b"", "t": t, "busy": False}
            s.readyRead.connect(lambda key=key: self._read(key))
            s.disconnected.connect(lambda key=key: self._close(key))

    def _close(self, key, abort=False):
        c = self.conns.pop(key, None)
        if c is None:
            return
        c["t"].stop()
        c["t"].deleteLater()
        if abort:
            c["s"].abort()
        c["s"].deleteLater()

    def _read(self, key):
        c = self.conns.get(key)
        if c is None or c["busy"]:
            return
        s = c["s"]
        buf = c["buf"] = c["buf"] + bytes(s.readAll())
        if b"\r\n\r\n" not in buf:
            if len(buf) > 65536:
                self._send(key, 431, "")
            return
        head, body = buf.split(b"\r\n\r\n", 1)
        lines = head.decode("latin-1").split("\r\n")
        try:
            method, path, _v = lines[0].split(" ", 2)
        except ValueError:
            self._send(key, 400, "")
            return
        hdr = {}
        for ln in lines[1:]:
            k, _, v = ln.partition(":")
            hdr[k.strip().lower()] = v.strip()
        n = int(hdr.get("content-length") or 0)
        if n > MAX_BODY:
            self._send(key, 413, "")
            return
        if len(body) < n:
            return
        c["buf"], c["busy"] = b"", True     # tek istek / bağlantı (Connection: close)
        origin = hdr.get("origin", "")
        if origin and not origin.startswith(("http://127.0.0.1", "http://localhost", "https://127.0.0.1", "https://localhost")):
            self._send(key, 403, json.dumps({"error": "origin"}))
            return
        if path.split("?")[0].rstrip("/") != "/mcp":
            self._send(key, 404, "")
            return
        if hdr.get("authorization", "") != "Bearer " + token():
            self._send(key, 401, json.dumps({"error": "unauthorized"}), {"WWW-Authenticate": "Bearer"})
            return
        if method == "DELETE":
            self._send(key, 200, "")
            return
        if method != "POST":
            self._send(key, 405, "", {"Allow": "POST, DELETE"})
            return
        try:
            msg = json.loads(body[:n].decode("utf-8"))
        except ValueError:
            self._send(key, 400, json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}))
            return
        if isinstance(msg, list):
            # toplu istek (eski sürümler): sırayla, hepsi bitince
            reqs = [m for m in msg if isinstance(m, dict) and "id" in m and "method" in m]
            if not reqs:
                self._send(key, 202, "")
                return
            out = []

            def one(i=0):
                if i >= len(reqs):
                    self._send(key, 200, json.dumps(out))
                    return
                self._dispatch(reqs[i], lambda r: (out.append(r), one(i + 1)))
            one()
            return
        if not isinstance(msg, dict) or "method" not in msg or "id" not in msg:
            self._send(key, 202, "")      # bildirim ya da yanıt
            return
        self._dispatch(msg, lambda r: self._send(key, 200, json.dumps(r, ensure_ascii=False),
                                                 {"Mcp-Session-Id": "temirkapig"}))

    def _send(self, key, code, body, extra=None):
        c = self.conns.get(key)
        if c is None:
            return                          # istemci gitti
        s = c["s"]
        if s.state() != QAbstractSocket.SocketState.ConnectedState:
            self._close(key)
            return
        reason = {200: "OK", 202: "Accepted", 400: "Bad Request", 401: "Unauthorized", 403: "Forbidden",
                  404: "Not Found", 405: "Method Not Allowed", 413: "Payload Too Large",
                  431: "Request Header Fields Too Large"}.get(code, "OK")
        data = body.encode("utf-8") if isinstance(body, str) else body
        h = [f"HTTP/1.1 {code} {reason}", "Connection: close", f"Content-Length: {len(data)}"]
        if data:
            h.append("Content-Type: application/json; charset=utf-8")
        for k, v in (extra or {}).items():
            h.append(f"{k}: {v}")
        s.write(("\r\n".join(h) + "\r\n\r\n").encode("latin-1") + data)
        s.flush()
        s.disconnectFromHost()

    # ---- JSON-RPC ----
    def _dispatch(self, msg, reply):
        mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}

        def ok(result):
            reply({"jsonrpc": "2.0", "id": mid, "result": result})

        def fail(code, text):
            reply({"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": text}})

        if method == "initialize":
            v = params.get("protocolVersion")
            ok({"protocolVersion": v if v in VERSIONS else VERSIONS[0],
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "temirkapig", "title": "temir kapıg", "version": __version__},
                "instructions": INSTRUCTIONS})
        elif method == "ping":
            ok({})
        elif method == "tools/list":
            ok({"tools": self.tools.schemas()})
        elif method == "tools/call":
            name, args = params.get("name", ""), params.get("arguments") or {}
            self.calls += 1
            self.activity.emit(name)
            try:
                self.tools.call(name, args, ok)
            except Exception as e:      # araç hatası istemciye gitsin, sunucu düşmesin
                ok(_err(f"{type(e).__name__}: {e}"))
        elif method in ("resources/list", "prompts/list"):
            ok({method.split("/")[0]: []})
        else:
            fail(-32601, f"method not found: {method}")


INSTRUCTIONS = """temir kapıg: makine mühendisliği hesapları ve devre tasarım / simülasyon aracı (Elektrik Elektronik sekmesi).
Devre: get_circuit ile mevcut devreyi oku, list_part_types ile parça türlerini ve pin adlarını bul, set_circuit ile
devreyi kur (kablolar "REF.pin" biçiminde). Kod: get_code / set_code. Gerçek kart: list_ports, build, upload (PlatformIO),
serial_read / serial_write. Kütüphaneler: search_libraries, install_libraries, list_libraries.
Karta yüklemek fiziksel donanımı değiştirir: kullanıcı istemeden upload çağırma."""
