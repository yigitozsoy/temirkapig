"""3B görünüm (OpenGL 2.1). kamug'un model görüntüleyicisinden (kamug/model_viewer.py) uyarlandı:
aynı yerel OpenGL penceresi + kap düzeni, aynı gölgelendirici ve fare kullanımı. Eklenenler: parça vurgusu,
patlatma, numaralı balonlar ve ölçüler (QPainter ile üstte), renk kimliğiyle parça seçme.

Sol sürükle: döndür · sağ / orta sürükle ya da Shift + sol: kaydır · tekerlek: yakınlaştır · çift tık: sığdır ·
sağ tık (sürüklemeden): görünüm menüsü (menu_req).
"""
import math

import numpy as np
import time

from PyQt6.QtCore import QEvent, QPoint, QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QImage, QMatrix4x4, QOffscreenSurface, QPainter, QPen, QSurfaceFormat, QVector3D
from PyQt6.QtOpenGL import (QOpenGLBuffer, QOpenGLFramebufferObject, QOpenGLFramebufferObjectFormat, QOpenGLShader,
                            QOpenGLShaderProgram, QOpenGLVersionFunctionsFactory, QOpenGLVersionProfile, QOpenGLWindow)
from PyQt6.QtWidgets import QApplication, QVBoxLayout, QWidget

from . import overlay, theme
from .i18n import t, tr

GL_FLOAT = 0x1406
GL_TRIANGLES, GL_LINES = 0x0004, 0x0001
GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT = 0x4000, 0x0100
GL_DEPTH_TEST, GL_BLEND, GL_MULTISAMPLE, GL_POLYGON_OFFSET_FILL = 0x0B71, 0x0BE2, 0x809D, 0x8037
GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA = 0x0302, 0x0303
GL_LEQUAL = 0x0203

VERT = """
#version 120
attribute vec3 a_pos;
attribute vec3 a_nrm;
uniform mat4 u_mvp;
uniform mat4 u_mv;
uniform mat4 u_model;
uniform vec3 u_off;
varying vec3 v_n;
varying vec3 v_p;
varying vec3 v_w;
void main() {
    vec3 p = (u_model * vec4(a_pos, 1.0)).xyz + u_off;
    v_w = p;
    v_n = (u_mv * vec4((u_model * vec4(a_nrm, 0.0)).xyz, 0.0)).xyz;
    v_p = (u_mv * vec4(p, 1.0)).xyz;
    gl_Position = u_mvp * vec4(p, 1.0);
}
"""

FRAG = """
#version 120
uniform vec4 u_color;
uniform int u_flat;
uniform int u_clipon;
uniform vec4 u_clip;
varying vec3 v_n;
varying vec3 v_p;
varying vec3 v_w;
void main() {
    if (u_clipon == 1 && dot(v_w, u_clip.xyz) > u_clip.w) discard;
    if (u_flat == 1) { gl_FragColor = u_color; return; }
    vec4 base = u_color;
    if (u_clipon == 1 && !gl_FrontFacing) { gl_FragColor = vec4(base.rgb * 0.55, 1.0); return; }
    vec3 n = normalize(v_n);
    vec3 V = normalize(-v_p);
    if (dot(n, V) < 0.0) n = -n;
    vec3 L1 = normalize(vec3(0.45, 0.65, 0.75));
    vec3 L2 = normalize(vec3(-0.7, 0.15, 0.35));
    float hemi = mix(0.26, 0.40, n.y * 0.5 + 0.5);
    float diff = 0.45 * max(dot(n, L1), 0.0) + 0.15 * max(dot(n, L2), 0.0) + 0.32 * max(dot(n, V), 0.0);
    float spec = pow(max(dot(n, normalize(L1 + V)), 0.0), 48.0) * 0.15;
    gl_FragColor = vec4(base.rgb * (hemi + diff) + vec3(spec), base.a);
}
"""

LINE_STYLES = {"solid": (Qt.PenStyle.SolidLine, 1.6), "center": (Qt.PenStyle.DashDotLine, 0.9),
               "hidden": (Qt.PenStyle.DashLine, 1.0), "dash": (Qt.PenStyle.DashLine, 1.2),
               "thin": (Qt.PenStyle.SolidLine, 0.9), "thick": (Qt.PenStyle.SolidLine, 2.2),
               "curve": (Qt.PenStyle.SolidLine, 1.6), "needle": (Qt.PenStyle.SolidLine, 2.0),
               "ext": (Qt.PenStyle.SolidLine, 0.7), "force": (Qt.PenStyle.SolidLine, 2.2)}
SPEED = 1.6          # Oynat: giriş elemanının açısal hızı (rad/s, görsel)


class Viewer3D(QWidget):
    """Pencere içindeki yer: çizim kendi yerel OpenGL penceresinde (_GLView). kamug'daki ModelViewer gibi; böylece
    ana pencere OpenGL'li olarak yeniden oluşturulmaz. _GLView'in yöntem ve sinyalleri aynen açılır."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.gl = _GLView()
        c = QWidget.createWindowContainer(self.gl, self)
        c.setAttribute(Qt.WidgetAttribute.WA_DontCreateNativeAncestors)
        c.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        c.setMinimumSize(80, 60)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(c)
        self.container = c
        QApplication.instance().aboutToQuit.connect(self.gl.release_gl)

    def changeEvent(self, e):
        if e.type() in (QEvent.Type.StyleChange, QEvent.Type.PaletteChange):
            self.gl.update()
        super().changeEvent(e)

    def __getattr__(self, name):
        gl = self.__dict__.get("gl")
        if gl is None:
            raise AttributeError(name)
        return getattr(gl, name)


class _GLView(QOpenGLWindow):
    picked = pyqtSignal(object)
    zoomed = pyqtSignal(float)
    menu_req = pyqtSignal(QPoint)        # sağ tık (sürüklemeden): görünüm menüsü

    FOV = 32.0
    DEF_YAW, DEF_PITCH = -32.0, 20.0
    VIEWS = {"iso": (-32.0, 20.0), "front": (0.0, 0.0), "top": (0.0, 89.0), "side": (-90.0, 0.0)}

    def __init__(self):
        super().__init__()
        f = QSurfaceFormat()
        f.setDepthBufferSize(24)
        f.setSamples(4)
        self.setFormat(f)
        self.setFlag(Qt.WindowType.WindowDoesNotAcceptFocus, True)
        self.scene = None
        self._pending = None
        self._gpu = []
        self._grid = None
        self._gl = None
        self._off = None                    # gizliyken resim almak için ekran dışı yüzey
        self._prog = None
        self._offscreen = False
        self.sel, self.hover = None, None
        self.opts = {}
        self.explode = 0.0
        self.section = False
        self.center = np.zeros(3, np.float32)
        self.radius = 1.0
        self.yaw, self.pitch = self.DEF_YAW, self.DEF_PITCH
        self.pan = QVector3D(0, 0, 0)
        self.zoomf = 1.0
        self._drag = None
        self._press = None
        self._moved = False
        self._hits = []
        self.phase = 0.0
        self.playing = False
        self._t = None
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

    # ------------------------------------------------------------------ dış arayüz
    def set_scene(self, scene, calc_changed=False):
        self.scene = scene
        if scene is not None:
            lo, hi = scene.bounds()
            self.center = ((lo + hi) / 2).astype(np.float32)
            self.radius = self._r0 = float(np.linalg.norm(hi - lo) / 2) or 1.0
            ex = 0.0                                     # patlatma tam açıkken gereken yarıçap
            for p in scene.parts:
                plo, phi = p.mesh.pos.min(axis=0), p.mesh.pos.max(axis=0)
                for corner in (plo, phi, np.array([plo[0], phi[1], plo[2]]), np.array([phi[0], plo[1], phi[2]])):
                    ex = max(ex, float(np.linalg.norm(corner + p.explode - self.center)))
            self._r1 = max(self._r0, ex * 1.08)
            self.radius = self._r0 + (self._r1 - self._r0) * self.explode
        if calc_changed:
            self.yaw, self.pitch = scene.view if scene is not None else (self.DEF_YAW, self.DEF_PITCH)
            self.pan = QVector3D(0, 0, 0)
            self.zoomf = getattr(scene, "zoom", 1.0) if scene is not None else 1.0
            self.zoomed.emit(self.zoomf)
        self._pending = scene
        self._sync_timer()
        self.update()

    def set_playing(self, on):
        self.playing = bool(on)
        self._t = None
        self._sync_timer()

    def _sync_timer(self):
        moving = self.scene is not None and any(p.motion for p in self.scene.parts)
        if self.playing and moving:
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()

    def _tick(self):
        now = time.monotonic()
        dt = 0.0 if self._t is None else min(0.1, now - self._t)
        self._t = now
        if not self.isExposed():
            return
        self.phase += SPEED * dt
        self.update()

    def _model(self, part):
        """Parçanın o anki dönüşü (merkezlenmiş koordinatta): R, t."""
        if part.motion is None or not self.phase:
            return None
        R, t = part.motion(self.phase)
        c = self.center.astype(float)
        return R, R @ c + t - c

    @staticmethod
    def _qmat(m):
        q = QMatrix4x4()
        if m is not None:
            R, t = m
            q = QMatrix4x4(float(R[0, 0]), float(R[0, 1]), float(R[0, 2]), float(t[0]),
                           float(R[1, 0]), float(R[1, 1]), float(R[1, 2]), float(t[1]),
                           float(R[2, 0]), float(R[2, 1]), float(R[2, 2]), float(t[2]), 0.0, 0.0, 0.0, 1.0)
        return q

    def set_sel(self, key):
        self.sel = key
        self.update()

    def set_opts(self, opts):
        self.opts = dict(opts)
        self.update()

    def set_explode(self, f):
        self.explode = max(0.0, min(1.0, f))
        if self.scene is not None:
            self.radius = self._r0 + (self._r1 - self._r0) * self.explode
        self.update()

    def set_section(self, on):
        self.section = bool(on)
        self.update()

    def set_view(self, name):
        if name == "iso" and self.scene is not None:
            self.yaw, self.pitch = self.scene.view
        else:
            self.yaw, self.pitch = self.VIEWS.get(name, self.VIEWS["iso"])
        self.pan = QVector3D(0, 0, 0)
        self.update()

    def fit(self):
        self.pan = QVector3D(0, 0, 0)
        self.zoomf = getattr(self.scene, "zoom", 1.0) if self.scene is not None else 1.0
        self.zoomed.emit(self.zoomf)
        self.update()

    def zoom_by(self, k):
        self.zoomf = max(0.2, min(20.0, self.zoomf * k))
        self.zoomed.emit(self.zoomf)
        self.update()

    @property
    def dist(self):
        return self.radius / math.sin(math.radians(self.FOV / 2)) * 1.02 / self.zoomf

    def _make_current(self):
        """Görünürken pencerenin kendi yüzeyi; gizliyken (2B kip, başka bölüm, simge durumu) aynı bağlam ekran dışı bir
        yüzeyde: resim yine çerçeve tamponuna çizildiği için pencerenin görünmesi gerekmez."""
        if self.isExposed():
            self.makeCurrent()
            return True
        ctx = self.context()
        if ctx is None:
            return False
        if self._off is None:
            self._off = QOffscreenSurface(None, self)
            self._off.setFormat(ctx.format())
            self._off.create()
        return bool(self._off.isValid() and ctx.makeCurrent(self._off))

    def _done_current(self):
        if self.isExposed():
            self.doneCurrent()
        elif self.context() is not None:
            self.context().doneCurrent()

    def image(self, scale=1):
        """Karenin resmi (ekran görüntüsü / rapor / test), işaretler dahil. Ekran dışı tampona yeniden çizilir; bağlam bir kez
        kurulduysa (görünüm en az bir kez gösterildiyse) pencere gizliyken de çalışır."""
        if self._gl is None:
            return self.grabFramebuffer()
        dpr = self.devicePixelRatio() * scale
        w, h = max(1, int(self.width() * dpr)), max(1, int(self.height() * dpr))
        if not self._make_current():
            return self.grabFramebuffer()
        try:
            ff = QOpenGLFramebufferObjectFormat()
            ff.setAttachment(QOpenGLFramebufferObject.Attachment.CombinedDepthStencil)
            ff.setSamples(4)
            fbo = QOpenGLFramebufferObject(w, h, ff)
            fbo.bind()
            self._gl.glViewport(0, 0, w, h)
            self._offscreen = True
            try:
                self.paintGL()
            finally:
                self._offscreen = False
                fbo.release()
            img = fbo.toImage().convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
        finally:
            self._done_current()
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(w / max(1, self.width()), h / max(1, self.height()))
        self._paint_overlay(p, self.width(), self.height())
        p.end()
        return img.convertToFormat(QImage.Format.Format_RGB32)

    # ------------------------------------------------------------------ renkler
    def _colors(self):
        dark = theme.is_dark()
        base = {"metal": 0.60 if dark else 0.84, "dark": 0.40 if dark else 0.58, "light": 0.30 if dark else 0.93,
                "accent": 0.66 if dark else 0.80}
        h = QColor(theme.hl())
        hl = (h.redF(), h.greenF(), h.blueF())
        return base, hl

    def _part_color(self, part, base, hl):
        g = base.get(part.kind, 0.8)
        c = (g, g, g)
        if part.kind == "accent":                         # etkin güç yolu (şanzıman): vurguya çalan
            c = tuple(g * 0.62 + x * 0.38 for x in hl)
        if self.sel is not None and self.sel in part.keys:
            c = hl
        elif self.sel is not None and self.sel in part.rel:
            c = tuple(g * 0.7 + x * 0.3 for x in hl)
        return (*c, 1.0)

    def _offset(self, name):
        if not self.explode or name is None or self.scene is None:
            return np.zeros(3, np.float32)
        for p in self.scene.parts:
            if p.name == name:
                return p.explode * self.explode
        return np.zeros(3, np.float32)

    # ------------------------------------------------------------------ OpenGL
    def initializeGL(self):
        try:
            prof = QOpenGLVersionProfile()
            prof.setVersion(2, 1)
            self._gl = QOpenGLVersionFunctionsFactory.get(prof, self.context())
            if self._gl is None:
                raise RuntimeError("OpenGL 2.1")
            self._gl.initializeOpenGLFunctions()
            p = QOpenGLShaderProgram(self)
            ok = p.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Vertex, VERT)
            ok = ok and p.addShaderFromSourceCode(QOpenGLShader.ShaderTypeBit.Fragment, FRAG)
            p.bindAttributeLocation("a_pos", 0)
            p.bindAttributeLocation("a_nrm", 1)
            if not ok or not p.link():
                raise RuntimeError(p.log() or "shader")
            self._prog = p
        except Exception:
            self._gl = None
        self.context().aboutToBeDestroyed.connect(self._on_ctx_destroy)
        if self.scene is not None:
            self._pending = self.scene

    def _on_ctx_destroy(self):
        self.makeCurrent()
        self._free()
        self.doneCurrent()
        self._pending = self.scene

    def release_gl(self):
        """Kapanırken (ya da tema değişip pencere yeniden kurulurken) GL kaynaklarını bağlam yaşarken bırak."""
        if self._gl is None or self.context() is None:
            return
        try:
            self.context().aboutToBeDestroyed.disconnect(self._on_ctx_destroy)
        except (TypeError, RuntimeError):
            pass
        self.makeCurrent()
        try:
            self._free()
            if self._prog is not None:
                self._prog.removeAllShaders()
                self._prog.deleteLater()
                self._prog = None
        finally:
            self.doneCurrent()
        self._gl = None
        self._pending = self.scene

    def _free(self):
        for _part, bufs, _n in self._gpu:
            for b in bufs:
                b.destroy()
        self._gpu = []
        if self._grid is not None:
            self._grid[0].destroy()
            self._grid = None

    @staticmethod
    def _vbo(arr):
        b = QOpenGLBuffer(QOpenGLBuffer.Type.VertexBuffer)
        b.create()
        b.bind()
        data = np.ascontiguousarray(arr, dtype=np.float32).tobytes()
        b.allocate(data, len(data))
        b.release()
        return b

    def _upload(self, scene):
        self._free()
        for part in scene.parts:
            bufs = (self._vbo(part.mesh.pos - self.center), self._vbo(part.mesh.nrm))
            self._gpu.append((part, bufs, len(part.mesh.pos)))
        self._grid = self._make_grid(scene)

    def _make_grid(self, scene):
        lo, hi = scene.bounds(overlays=False)
        lo, hi = lo - self.center, hi - self.center
        span = max(hi[0] - lo[0], hi[2] - lo[2], 1e-6) * 1.5
        step = 10 ** math.floor(math.log10(span / 10.0))
        for m in (1, 2, 5, 10):
            if span / (step * m) <= 24:
                step *= m
                break
        n = int(math.ceil(span / step / 2))
        y = scene.floor() - self.center[1] - 0.02 * (hi[1] - lo[1]) - 1e-3
        e = n * step
        lines = []
        for i in range(-n, n + 1):
            lines += [(i * step, y, -e), (i * step, y, e), (-e, y, i * step), (e, y, i * step)]
        return (self._vbo(np.array(lines)), len(lines))

    def resizeGL(self, w, h):
        pass

    def _matrices(self):
        w, h = max(1, self.width()), max(1, self.height())
        proj = QMatrix4x4()
        d = self.dist
        proj.perspective(self.FOV, w / h, max(d * 0.01, 1e-4), d * 10 + self.radius * 4)
        view = QMatrix4x4()
        view.translate(self.pan)
        view.translate(0, 0, -d)
        view.rotate(self.pitch, 1, 0, 0)
        view.rotate(self.yaw, 0, 1, 0)
        return proj, view

    def _bind(self, p, bufs):
        for i, b in enumerate(bufs):
            b.bind()
            p.enableAttributeArray(i)
            p.setAttributeBuffer(i, GL_FLOAT, 0, 3, 0)
            b.release()

    def paintGL(self):
        gl = self._gl
        bg = theme.qcolor(theme.color("bg"))
        if gl is None:
            p = QPainter(self)
            p.fillRect(QRectF(0, 0, self.width(), self.height()), bg)
            p.setPen(theme.qcolor(theme.color("text2")))
            p.drawText(QRectF(0, 0, self.width(), self.height()), Qt.AlignmentFlag.AlignCenter, t("no_gl"))
            p.end()
            return
        if not self._offscreen:
            dpr = self.devicePixelRatio()
            gl.glViewport(0, 0, max(1, int(self.width() * dpr)), max(1, int(self.height() * dpr)))
        gl.glClearColor(bg.redF(), bg.greenF(), bg.blueF(), 1.0)
        gl.glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        if self._pending is not None:
            s, self._pending = self._pending, None
            try:
                self._upload(s)
            except Exception:
                self._free()
        if not self._gpu or self.scene is None:
            if not self._offscreen:
                self._overlay_now()
            return
        gl.glEnable(GL_DEPTH_TEST)
        gl.glDepthFunc(GL_LEQUAL)
        gl.glEnable(GL_MULTISAMPLE)
        gl.glEnable(GL_BLEND)
        gl.glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        proj, view = self._matrices()
        mvp = proj * view
        p = self._prog
        p.bind()
        p.setUniformValue("u_mvp", mvp)
        p.setUniformValue("u_mv", view)
        p.setUniformValue("u_clipon", 0)
        p.setUniformValue("u_off", QVector3D(0, 0, 0))
        p.setUniformValue("u_model", QMatrix4x4())
        dark = theme.is_dark()
        if self.opts.get("axes", True) and self._grid is not None:
            gbuf, gn = self._grid
            p.setUniformValue("u_flat", 1)
            p.setUniformValue("u_color", *((1.0, 1.0, 1.0, 0.09) if dark else (0.0, 0.0, 0.0, 0.10)))
            gbuf.bind()
            p.enableAttributeArray(0)
            p.setAttributeBuffer(0, GL_FLOAT, 0, 3, 0)
            gbuf.release()
            p.disableAttributeArray(1)
            gl.glDrawArrays(GL_LINES, 0, gn)
        if self.section:
            p.setUniformValue("u_clip", 0.0, 0.0, 1.0, 0.0)
            p.setUniformValue("u_clipon", 1)
        gl.glEnable(GL_POLYGON_OFFSET_FILL)
        gl.glPolygonOffset(1.0, 1.0)
        p.setUniformValue("u_flat", 0)
        base, hl = self._colors()
        for part, bufs, n in self._gpu:
            self._bind(p, bufs)
            off = part.explode * self.explode
            p.setUniformValue("u_off", QVector3D(float(off[0]), float(off[1]), float(off[2])))
            p.setUniformValue("u_model", self._qmat(self._model(part)))
            p.setUniformValue("u_color", *[float(c) for c in self._part_color(part, base, hl)])
            gl.glDrawArrays(GL_TRIANGLES, 0, n)
        gl.glDisable(GL_POLYGON_OFFSET_FILL)
        p.disableAttributeArray(0)
        p.disableAttributeArray(1)
        p.release()
        if not self._offscreen:
            gl.glDisable(GL_DEPTH_TEST)
            self._overlay_now()

    def _overlay_now(self):
        qp = QPainter(self)
        qp.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._paint_overlay(qp, self.width(), self.height())
        qp.end()

    # ------------------------------------------------------------------ işaretler
    def _project(self, W, H):
        proj, view = self._matrices()
        pv = proj * view
        c = self.center

        parts = {p.name: p for p in self.scene.parts} if self.scene is not None else {}

        def scr(pt, follow=None):
            q = np.asarray(pt, float) - c
            part = parts.get(follow)
            if part is not None:
                m = self._model(part)
                if m is not None:
                    q = m[0] @ q + m[1]
            q = q + self._offset(follow)
            v = pv.map(QVector3D(float(q[0]), float(q[1]), float(q[2])))
            return QPointF((v.x() + 1) / 2 * W, (1 - v.y()) / 2 * H)
        return scr

    def _paint_overlay(self, qp, W, H):
        self._hits = []
        S = self.scene
        if S is None:
            return
        cols = theme.canvas_colors()
        scr = self._project(W, H)
        on = lambda k: k is not None and k == self.sel
        dims = self.opts.get("dims", True)
        axes = self.opts.get("axes", True)
        for pts, key, style, follow, closed in S.lines:
            if style == "center" and not axes:
                continue
            if style in ("hidden", "ext") and not (on(key) or (dims and style == "ext")):
                continue
            ps, w = LINE_STYLES.get(style, LINE_STYLES["solid"])
            col = cols["hl"] if on(key) else (cols["faint"] if style in ("center", "ext", "hidden") else
                                              cols["dim"] if style == "force" else cols["ink"])
            pen = QPen(col, w + (0.8 if on(key) else 0))
            pen.setStyle(Qt.PenStyle.SolidLine if on(key) and style == "hidden" else ps)
            qp.setPen(pen)
            qp.setBrush(Qt.BrushStyle.NoBrush)
            sp = [scr(x, follow) for x in pts]
            for a, b in zip(sp, sp[1:]):
                qp.drawLine(a, b)
            if style == "force" and len(sp) > 1:
                overlay.head(qp, sp[-2], sp[-1], col, 11 if on(key) else 9)
        for p1, p2, text, key, follow in S.dims:
            if not (dims or on(key)):
                continue
            col = cols["hl"] if on(key) else cols["dim"]
            overlay.dim(qp, scr(p1, follow), scr(p2, follow), text, col, scr(self.center), 1.4 if on(key) else 1.0)
        for pt, s, key, follow, size in S.texts:
            overlay.text_at(qp, scr(pt, follow), s, cols["hl"] if on(key) else cols["dim"], size)

        from . import diagrams
        keys = diagrams.keys(S.calc.id)
        show = self.opts.get("numbers", True)
        anchors = [(k, scr(*S.anchors[k])) for k in keys if k in S.anchors and (show or k == self.sel)]
        bub = overlay.layout_bubbles(anchors, scr(self.center), W, H)
        for k, a in anchors:
            n = keys.index(k) + 1
            b = bub[k]
            self._hits.append((k, b, a))
            overlay.bubble(qp, n, a, b, on(k), k == self.hover, cols)
        if self.sel in bub:
            a = dict(anchors)[self.sel]
            d = next((x for x in S.calc.inputs + S.calc.outputs if x.key == self.sel), None)
            pn = S.calc.part_name(self.sel)
            overlay.callout(qp, W, H, a, bub[self.sel], S.info.get(self.sel) or S.lab(self.sel),
                            tr(pn) if pn else (tr(d.name) if d else ""), cols)
        if self.section:
            f = QFont("Segoe UI")
            f.setPointSizeF(8.5)
            qp.setFont(f)
            qp.setPen(cols["faint"])
            qp.drawText(QRectF(12, 8, W - 24, 20), Qt.AlignmentFlag.AlignLeft, t("section_on"))

    # ------------------------------------------------------------------ seçme
    def _pick_mesh(self, pos):
        """Renk kimliğiyle: her parça kendi numarasının rengiyle ekran dışına çizilir, tıklanan piksel okunur."""
        if self._gl is None or not self._gpu:
            return None
        w, h = max(1, self.width()), max(1, self.height())
        self.makeCurrent()
        try:
            ff = QOpenGLFramebufferObjectFormat()
            ff.setAttachment(QOpenGLFramebufferObject.Attachment.CombinedDepthStencil)
            fbo = QOpenGLFramebufferObject(w, h, ff)
            fbo.bind()
            gl = self._gl
            gl.glViewport(0, 0, w, h)
            gl.glClearColor(0, 0, 0, 1)
            gl.glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
            gl.glEnable(GL_DEPTH_TEST)
            gl.glDisable(GL_BLEND)
            gl.glDisable(GL_MULTISAMPLE)
            proj, view = self._matrices()
            p = self._prog
            p.bind()
            p.setUniformValue("u_mvp", proj * view)
            p.setUniformValue("u_mv", view)
            p.setUniformValue("u_flat", 1)
            p.setUniformValue("u_clipon", 1 if self.section else 0)
            p.setUniformValue("u_clip", 0.0, 0.0, 1.0, 0.0)
            for i, (part, bufs, n) in enumerate(self._gpu):
                self._bind(p, bufs)
                off = part.explode * self.explode
                p.setUniformValue("u_off", QVector3D(float(off[0]), float(off[1]), float(off[2])))
                p.setUniformValue("u_model", self._qmat(self._model(part)))
                k = i + 1
                p.setUniformValue("u_color", (k & 255) / 255.0, ((k >> 8) & 255) / 255.0, 0.0, 1.0)
                gl.glDrawArrays(GL_TRIANGLES, 0, n)
            p.disableAttributeArray(0)
            p.disableAttributeArray(1)
            p.release()
            fbo.release()
            img = fbo.toImage()
        finally:
            self.doneCurrent()
        x, y = int(pos.x()), int(pos.y())
        if not (0 <= x < img.width() and 0 <= y < img.height()):
            return None
        c = QColor(img.pixel(x, y))
        k = c.red() + (c.green() << 8)
        if 1 <= k <= len(self._gpu):
            part = self._gpu[k - 1][0]
            return next(iter(sorted(part.keys)), None) if part.keys else next(iter(sorted(part.rel)), None)
        return None

    def _hit(self, pos):
        for key, b, a in self._hits:
            if math.hypot(pos.x() - b.x(), pos.y() - b.y()) < 14 or math.hypot(pos.x() - a.x(), pos.y() - a.y()) < 9:
                return key
        return None

    # ------------------------------------------------------------------ fare
    def mousePressEvent(self, e):
        self._press = e.position()
        self._last = e.position()
        self._moved = False
        shift = bool(e.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        if e.button() == Qt.MouseButton.LeftButton:
            self._drag = "pan" if shift else "orbit"
        elif e.button() in (Qt.MouseButton.RightButton, Qt.MouseButton.MiddleButton):
            self._drag = "pan"
        e.accept()

    def mouseMoveEvent(self, e):
        pos = e.position()
        if self._drag is None:
            k = self._hit(pos)
            if k != self.hover:
                self.hover = k
                self.setCursor(Qt.CursorShape.PointingHandCursor if k else Qt.CursorShape.ArrowCursor)
                self.update()
            return
        dx, dy = pos.x() - self._last.x(), pos.y() - self._last.y()
        self._last = pos
        if (pos - self._press).manhattanLength() > 3:
            self._moved = True
        if self._drag == "orbit":
            self.yaw = (self.yaw + dx * 0.45) % 360.0
            self.pitch = max(-89.0, min(89.0, self.pitch + dy * 0.45))
        else:
            k = 2 * self.dist * math.tan(math.radians(self.FOV / 2)) / max(1, self.height())
            self.pan += QVector3D(dx * k, -dy * k, 0)
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and not self._moved and self._drag == "orbit":
            key = self._hit(e.position())
            if key is None:
                key = self._pick_mesh(e.position())
            self.picked.emit(key)
        elif e.button() == Qt.MouseButton.RightButton and not self._moved:
            self._drag = None
            self.menu_req.emit(e.globalPosition().toPoint())
        self._drag = None
        e.accept()

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and not self._hit(e.position()):
            self.fit()

    def wheelEvent(self, e):
        d = e.angleDelta().y() or e.angleDelta().x()
        if d:
            self.zoom_by(1.0 + 0.12 * (d / 120.0) if d > 0 else 1.0 / (1.0 + 0.12 * (-d / 120.0)))
        e.accept()

    def leaveEvent(self, _e):
        if self.hover:
            self.hover = None
            self.update()
