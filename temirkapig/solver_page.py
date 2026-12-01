"""Denklem çözücü sayfası (bölüm "solver"): solda denklem düzenleyici, sağda Sonuç / Değişkenler / Parametrik /
İşlevler sekmeleri. Yazarken kendiliğinden çözer (calc.eqsys); hatalı satır işaretlenir.

Birim: işlev çağrısından (h = h_PT(P, T) → kJ/kg), satır açıklamasındaki [birim]'den (D = 0.05 // [m]) ya da
Değişkenler sekmesinden. Durum prefs "solver" içinde ve proje dosyasında ("solver" alanı) saklanır."""
import math
import re
import time

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (QColor, QFont, QFontMetricsF, QGuiApplication, QKeySequence, QPainter, QPainterPath, QPen,
                         QShortcut, QTextCharFormat, QTextCursor, QTextFormat)
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMenu,
                             QPlainTextEdit, QPushButton, QSplitter, QStackedWidget, QTabBar, QTableWidget,
                             QTableWidgetItem, QTextEdit, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from . import theme
from .calc import eqlib, eqsys
from .calc.base import CalcError, fmt
from .config import prefs
from .i18n import is_tr
from .inputs import cell_num

_UNIT = re.compile(r"//.*?\[([^\]]+)\]")
_LHS = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*(?:\[\d+\])?)\s*=")
_LINE = re.compile(r"^(\d+)\.")


def T(a, b):
    return a if is_tr() else b


EXAMPLES = [
    (("Boru akışı ve basınç kaybı", "Pipe flow and pressure drop"), """// Su, çelik boru: Reynolds, Moody (Colebrook), Darcy–Weisbach
T = 20            // [°C]
D = 0.05          // [m]
V_dot = 0.004     // [m³/s]
L = 120           // [m]
eps = 0.045e-3    // [m]  ticari çelik

A = pi*D^2/4
V = V_dot/A                       // [m/s]
rho = rho_l(T)
Re = rho*V*D/mu_l(T)
f = f_moody(Re, eps/D)
dP = f*L/D*rho*V^2/2/1000         // [kPa]
h_L = dP*1000/(rho*g#)            // [m]
"""),
    (("Boru çapı seçimi (örtük)", "Pipe sizing (implicit)"), """// İzin verilen basınç kaybından boru çapı: D bilinmiyor, çözücü bulur
T = 20; V_dot = 0.01; L = 50; eps = 0.045e-3
dP = 20                           // [kPa]  izin verilen kayıp

A = pi*D^2/4; V = V_dot/A
Re = rho_l(T)*V*D/mu_l(T)
f = f_moody(Re, eps/D)
dP = f*L/D*rho_l(T)*V^2/2/1000
D_mm = D*1000                     // [mm]
"""),
    (("Rankine çevrimi (IF97)", "Rankine cycle (IF97)"), """// Basit ideal Rankine: 1 pompa girişi, 2 kazan girişi, 3 türbin girişi, 4 yoğuşturucu girişi
P[1] = 10;  P[2] = 10000          // [kPa]
T[3] = 500                        // [°C]
m_dot = 20                        // [kg/s]

h[1] = h_f(P[1]); v[1] = v_f(P[1])
w_p = v[1]*(P[2] - P[1])          // [kJ/kg]
h[2] = h[1] + w_p
P[3] = P[2]; h[3] = h_PT(P[3], T[3]); s[3] = s_PT(P[3], T[3])
P[4] = P[1]; h[4] = h_Ps(P[4], s[3]); x[4] = x_Ph(P[4], h[4])
q_in = h[3] - h[2]; w_t = h[3] - h[4]
eta = (w_t - w_p)/q_in
W_net = m_dot*(w_t - w_p)/1000    // [MW]
"""),
    (("Silindirde zorlanmış taşınım", "Forced convection on a cylinder"), """// Havada ısıtılan çubuk: yüzey sıcaklığı T_s bilinmiyor, özellikler film sıcaklığında
T_inf = 20        // [°C]
V = 10            // [m/s]
D = 0.025         // [m]
q = 500           // [W/m]  birim boy başına ısı

T_f = (T_s + T_inf)/2
Re = V*D/nu_air(T_f, 101.325)
Pr = Pr_air(T_f)
Nu = Nu_cyl(Re, Pr)
h = Nu*k_air(T_f)/D               // [W/(m²·K)]
q = h*pi*D*(T_s - T_inf)
"""),
    (("Isı değiştirici (ε-NTU)", "Heat exchanger (ε-NTU)"), """// Ters akışlı ısı değiştirici: çıkış sıcaklıkları
m_h = 1.2; cp_h = 4.19            // sıcak su
m_c = 1.5; cp_c = 4.18            // soğuk su
T_h_in = 90; T_c_in = 15          // [°C]
U = 1200                          // [W/(m²·K)]
A = 6                             // [m²]

C_h = m_h*cp_h; C_c = m_c*cp_c
C_min = min(C_h, C_c); C_max = max(C_h, C_c)
NTU = U*A/(C_min*1000)
eps = eps_hx(2, NTU, C_min/C_max)
Q = eps*C_min*(T_h_in - T_c_in)   // [kW]
T_h_out = T_h_in - Q/C_h
T_c_out = T_c_in + Q/C_c
"""),
    (("Nemli hava karışımı", "Moist air mixing"), """// İki hava akımının adyabatik karışımı (P = 101,325 kPa)
P = 101.325
m1 = 1.0; T1 = 32; RH1 = 60       // dış hava
m2 = 3.0; T2 = 24; RH2 = 50       // dönüş havası

w1 = w_air(T1, RH1, P); w2 = w_air(T2, RH2, P)
h1 = h_moist(T1, w1); h2 = h_moist(T2, w2)
w3 = (m1*w1 + m2*w2)/(m1 + m2)
h3 = (m1*h1 + m2*h2)/(m1 + m2)
h3 = h_moist(T3, w3)
RH3 = RH_air(T3, w3, P)           // [%]
T_dp3 = T_dew(T3, RH3)            // [°C]
"""),
    (("Yanma: alev sıcaklığı ve hava fazlası", "Combustion: flame temperature and excess air"),
     """// Propan + hava (λ hava fazlalık katsayısı), ayrışmasız tam yanma; h_ig oluşum entalpisini içerir
// C3H8 + 5λ(O2 + 3,76 N2) → 3 CO2 + 4 H2O + 5(λ−1) O2 + 18,8λ N2
lam = 1.3
T_r = 25                                   // [°C] yakıt ve hava sıcaklığı
H_r = h_ig(C3H8, T_r) + 5*lam*(h_ig(O2, T_r) + 3.76*h_ig(N2, T_r))
H_p = 3*h_ig(CO2, T_p) + 4*h_ig(H2O, T_p) + 5*(lam - 1)*h_ig(O2, T_p) + 18.8*lam*h_ig(N2, T_p)
H_r = H_p                                  // adyabatik: T_p bilinmeyen
AF = 5*lam*4.76*28.851/MW(C3H8)            // [kg/kg]
T_dengede = T_ad(C3H8, lam, T_r)            // [°C] ayrışmalı (denge) karşılaştırma
H_u = LHV(C3H8)                            // [MJ/kg]
"""),
    (("Doğrusal olmayan takım", "Nonlinear system"), """// Eşzamanlı çözüm: çember ile doğrunun kesişimi (tahmin Değişkenler sekmesinden)
x^2 + y^2 = 25
y = 2*x - 2
"""),
]


# ------------------------------------------------------------------ yardımcılar
def _mono(pt=10.5):
    f = QFont("Cascadia Mono")
    f.setStyleHint(QFont.StyleHint.Monospace)
    f.setPointSizeF(pt)
    return f


def _num(x, digits=6):
    if not isinstance(x, (int, float)) or not math.isfinite(x):
        return "—"
    return fmt(float(x), is_tr(), digits)


def _btn(text, tip="", obj="Flat"):
    b = QPushButton(text)
    b.setObjectName(obj)
    b.setToolTip(tip)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


def _table(cols):
    t = QTableWidget(0, len(cols))
    t.setObjectName("Grid")
    t.setHorizontalHeaderLabels(cols)
    t.verticalHeader().setVisible(False)
    t.verticalHeader().setDefaultSectionSize(26)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    t.setFrameShape(QFrame.Shape.NoFrame)
    return t


def _item(text, align=Qt.AlignmentFlag.AlignLeft, edit=False, mono=False):
    it = QTableWidgetItem(text)
    it.setTextAlignment(align | Qt.AlignmentFlag.AlignVCenter)
    if not edit:
        it.setFlags(it.flags() & ~Qt.ItemFlag.ItemIsEditable)
    if mono:
        it.setFont(_mono(10))
    return it


def units_from_text(text):
    """Satır açıklamalarındaki [birim]: {değişken: birim} (yalnız 'ad = …' satırları)."""
    out = {}
    for raw in str(text).split("\n"):
        m = _UNIT.search(raw)
        if not m:
            continue
        code = raw.split("//", 1)[0]
        parts = [p for p in code.split(";") if p.strip()]
        if parts:
            lm = _LHS.match(parts[-1])
            if lm:
                out[lm.group(1)] = m.group(1).strip()
    return out


class Plot(QWidget):
    """Parametrik tablonun grafiği: x'e karşı bir ya da birkaç y (QPainter, tema renkleri)."""

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(220)
        self.xs, self.series, self.xl = [], [], ""

    def set_data(self, xs, series, xl):
        self.xs, self.series, self.xl = xs, series, xl
        self.update()

    def paintEvent(self, _e):
        from .diagrams_elem import nice
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        col = theme.canvas_colors()
        p.fillRect(self.rect(), col["bg"])
        pts = [(x, y) for name, ys in self.series for x, y in zip(self.xs, ys)
               if isinstance(y, float) and math.isfinite(y)]
        if not pts:
            p.setPen(col["faint"])
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, T("Tabloyu hesapla", "Run the table"))
            return
        x0, x1 = min(self.xs), max(self.xs)
        y0, y1 = min(q for _, q in pts), max(q for _, q in pts)
        if y1 - y0 < 1e-12 * max(1, abs(y1)):
            y0, y1 = y0 - 1, y1 + 1
        if x1 == x0:
            x0, x1 = x0 - 1, x1 + 1
        L, R, Tp, B = 64, 18, 16, 40
        W, H = self.width() - L - R, self.height() - Tp - B
        X = lambda x: L + (x - x0) / (x1 - x0) * W  # noqa: E731
        Y = lambda y: Tp + (1 - (y - y0) / (y1 - y0)) * H  # noqa: E731
        f = QFont("Segoe UI")
        f.setPointSizeF(8.5)
        p.setFont(f)
        fm = QFontMetricsF(f)
        for tx in nice(x0, x1, 6):
            if x0 <= tx <= x1:
                p.setPen(QPen(col["faint"], 0.5))
                p.drawLine(QPointF(X(tx), Tp), QPointF(X(tx), Tp + H))
                s = _num(tx, 4)
                p.setPen(col["dim"])
                p.drawText(QPointF(X(tx) - fm.horizontalAdvance(s) / 2, Tp + H + 14), s)
        for ty in nice(y0, y1, 5):
            if y0 <= ty <= y1:
                p.setPen(QPen(col["faint"], 0.5))
                p.drawLine(QPointF(L, Y(ty)), QPointF(L + W, Y(ty)))
                s = _num(ty, 4)
                p.setPen(col["dim"])
                p.drawText(QPointF(L - 6 - fm.horizontalAdvance(s), Y(ty) + 4), s)
        p.setPen(QPen(col["faint"], 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(QRectF(L, Tp, W, H))
        p.setPen(col["dim"])
        p.drawText(QPointF(L + W / 2 - fm.horizontalAdvance(self.xl) / 2, Tp + H + 32), self.xl)
        styles = (Qt.PenStyle.SolidLine, Qt.PenStyle.DashLine, Qt.PenStyle.DotLine, Qt.PenStyle.DashDotLine)
        lx = L + 8
        for k, (name, ys) in enumerate(self.series):
            pen = QPen(col["ink"] if k == 0 else col["dim"], 2 if k == 0 else 1.6, styles[k % 4])
            path, started = QPainterPath(), False
            for x, y in zip(self.xs, ys):
                if not (isinstance(y, float) and math.isfinite(y)):
                    started = False
                    continue
                if started:
                    path.lineTo(X(x), Y(y))
                else:
                    path.moveTo(X(x), Y(y))
                    started = True
            p.setPen(pen)
            p.drawPath(path)
            p.setBrush(col["ink"] if k == 0 else col["dim"])
            for x, y in zip(self.xs, ys):
                if isinstance(y, float) and math.isfinite(y):
                    p.drawEllipse(QPointF(X(x), Y(y)), 2.4, 2.4)
            p.setBrush(Qt.BrushStyle.NoBrush)
            if len(self.series) > 1:
                p.drawLine(QPointF(lx, Tp + 12), QPointF(lx + 18, Tp + 12))
                p.drawText(QPointF(lx + 22, Tp + 16), name)
                lx += 30 + fm.horizontalAdvance(name)


# ------------------------------------------------------------------ sayfa
class SolverPage(QWidget):
    changed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setObjectName("Pane")
        st = prefs.get("solver") or {}
        self.vinfo = dict(st.get("vinfo") or {})            # değişken -> {"g", "lo", "hi", "u"}
        self.result, self.error = None, None
        self._loading = False
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        split = QSplitter(Qt.Orientation.Horizontal)
        split.setObjectName("Split")
        split.setHandleWidth(1)
        lay.addWidget(split)

        # -- sol: düzenleyici
        left = QWidget()
        left.setObjectName("Pane")
        ll = QVBoxLayout(left)
        ll.setContentsMargins(16, 12, 8, 12)
        ll.setSpacing(8)
        head = QHBoxLayout()
        title = QLabel(T("Denklem çözücü", "Equation solver"))
        title.setObjectName("InsTitle")
        head.addWidget(title)
        head.addStretch(1)
        self.btn_ex = _btn(T("Örnekler", "Examples"), T("Hazır örnek yükle", "Load an example"))
        menu = QMenu(self.btn_ex)
        menu.setObjectName("Menu")
        for name, text in EXAMPLES:
            menu.addAction(T(*name), lambda tx=text: self.load_example(tx))
        self.btn_ex.setMenu(menu)
        head.addWidget(self.btn_ex)
        self.btn_solve = _btn(T("Çöz", "Solve"), T("Çöz (F5 / Ctrl+Enter)", "Solve (F5 / Ctrl+Enter)"), "Primary")
        self.btn_solve.clicked.connect(lambda: self.solve(force=True))
        head.addWidget(self.btn_solve)
        ll.addLayout(head)
        hint = QLabel(T("Her satır bir denklem (sıra önemsiz). Açıklama //, birim // [m]. İşlevler sağdaki sekmede; "
                        "sabitler g#, R#, sigma#. Ondalık ayırıcı nokta.",
                        "One equation per line (any order). Comments //, units // [m]. Functions in the tab on the "
                        "right; constants g#, R#, sigma#. Decimal point."))
        hint.setObjectName("Small")
        hint.setWordWrap(True)
        ll.addWidget(hint)
        self.edit = QPlainTextEdit()
        self.edit.setObjectName("Code")
        self.edit.setFont(_mono())
        self.edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.edit.setTabStopDistance(QFontMetricsF(_mono()).horizontalAdvance(" ") * 4)
        self.edit.setPlainText(st.get("text") or EXAMPLES[0][1])
        self.edit.textChanged.connect(self._edited)
        ll.addWidget(self.edit, 1)
        self.status = QLabel("")
        self.status.setObjectName("Small")
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        ll.addWidget(self.status)
        split.addWidget(left)

        # -- sağ: sekmeler
        right = QWidget()
        right.setObjectName("Inspector")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        self.tabs = QTabBar()
        self.tabs.setObjectName("Tabs")
        self.tabs.setExpanding(True)
        self.tabs.setDrawBase(False)
        for name in (T("Sonuç", "Solution"), T("Değişkenler", "Variables"), T("Parametrik", "Parametric"),
                     T("İşlevler", "Functions")):
            self.tabs.addTab(name)
        rl.addWidget(self.tabs)
        self.stack = QStackedWidget()
        rl.addWidget(self.stack, 1)
        self.tabs.currentChanged.connect(self.stack.setCurrentIndex)
        self.stack.addWidget(self._build_solution())
        self.stack.addWidget(self._build_vars())
        self.stack.addWidget(self._build_param(st.get("param") or {}))
        self.stack.addWidget(self._build_funcs())
        split.addWidget(right)
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 2)
        split.setSizes([640, 460])

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(450)
        self._timer.timeout.connect(self.solve)
        for keys in ("F5", "Ctrl+Return", "Ctrl+Enter"):
            sc = QShortcut(QKeySequence(keys), self)
            sc.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            sc.activated.connect(lambda: self.solve(force=True))
        self.solve()

    # -- sekmeler
    def _pane(self):
        w = QWidget()
        w.setObjectName("Pane")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)
        return w, lay

    def _build_solution(self):
        w, lay = self._pane()
        top = QHBoxLayout()
        self.filter = QLineEdit()
        self.filter.setObjectName("Search")
        self.filter.setPlaceholderText(T("Değişken süz", "Filter variables"))
        self.filter.textChanged.connect(self._fill_solution)
        top.addWidget(self.filter, 1)
        cp = _btn(T("Kopyala", "Copy"), T("Tabloyu sekmeyle ayrılmış kopyala (Excel)", "Copy as tab-separated (Excel)"))
        cp.clicked.connect(self.copy_solution)
        top.addWidget(cp)
        lay.addLayout(top)
        self.sol = _table([T("Değişken", "Variable"), T("Değer", "Value"), T("Birim", "Unit")])
        self.sol.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.sol.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        lay.addWidget(self.sol, 1)
        self.blocks = QLabel("")
        self.blocks.setObjectName("Small")
        self.blocks.setWordWrap(True)
        lay.addWidget(self.blocks)
        return w

    def _build_vars(self):
        w, lay = self._pane()
        info = QLabel(T("Tahmin ve sınırlar örtük denklemlerin yakınsamasına yardım eder. Birim yalnız gösterim içindir "
                        "(hesap SI / kütüphane birimleriyle).",
                        "Guesses and bounds help implicit equations converge. Units are for display only (math uses "
                        "SI / library units)."))
        info.setObjectName("Small")
        info.setWordWrap(True)
        lay.addWidget(info)
        self.vt = _table([T("Değişken", "Variable"), T("Tahmin", "Guess"), T("Alt", "Lower"), T("Üst", "Upper"),
                          T("Birim", "Unit")])
        self.vt.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.vt.itemChanged.connect(self._var_edited)
        lay.addWidget(self.vt, 1)
        row = QHBoxLayout()
        b = _btn(T("Tahminleri güncelle", "Update guesses"), T("Son çözümü tahmin olarak yaz", "Use the last solution as guesses"))
        b.clicked.connect(self.update_guesses)
        row.addWidget(b)
        b2 = _btn(T("Temizle", "Clear"), T("Tahmin ve sınırları sil", "Clear guesses and bounds"))
        b2.clicked.connect(self.clear_vinfo)
        row.addWidget(b2)
        row.addStretch(1)
        lay.addLayout(row)
        return w

    def _build_param(self, st):
        w, lay = self._pane()
        info = QLabel(T("Bir değişkeni aralıkta tarar (her satır ayrı çözüm). Taranan değişkenin 'x = sayı' satırı "
                        "tarama sırasında yok sayılır.",
                        "Sweeps one variable over a range (one solution per row). The swept variable's 'x = number' "
                        "line is ignored during the sweep."))
        info.setObjectName("Small")
        info.setWordWrap(True)
        lay.addWidget(info)
        g = QHBoxLayout()
        self.p_var = QComboBox()
        self.p_var.setObjectName("ChoiceBox")
        self.p_var.setEditable(True)
        g.addWidget(QLabel(T("Değişken", "Variable")))
        g.addWidget(self.p_var, 1)
        lay.addLayout(g)
        g2 = QHBoxLayout()
        self.p_from, self.p_to, self.p_n = QLineEdit(str(st.get("a", ""))), QLineEdit(str(st.get("b", ""))), \
            QLineEdit(str(st.get("n", 11)))
        for lab, box in ((T("Başlangıç", "From"), self.p_from), (T("Bitiş", "To"), self.p_to), ("n", self.p_n)):
            g2.addWidget(QLabel(lab))
            box.setObjectName("TextBox")
            box.setFixedWidth(84)
            g2.addWidget(box)
        lay.addLayout(g2)
        g3 = QHBoxLayout()
        self.p_out = QLineEdit(st.get("y", ""))
        self.p_out.setObjectName("TextBox")
        self.p_out.setPlaceholderText(T("çıktılar: eta, W_net (boşsa hepsi)", "outputs: eta, W_net (all if empty)"))
        g3.addWidget(QLabel(T("Çıktılar", "Outputs")))
        g3.addWidget(self.p_out, 1)
        run = _btn(T("Hesapla", "Run"), "", "Primary")
        run.clicked.connect(self.run_param)
        g3.addWidget(run)
        lay.addLayout(g3)
        self.p_var.setCurrentText(st.get("x", ""))
        self.plot = Plot()
        lay.addWidget(self.plot, 2)
        self.ptab = _table([])
        self.ptab.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        lay.addWidget(self.ptab, 2)
        cp = _btn(T("Tabloyu kopyala", "Copy table"))
        cp.clicked.connect(lambda: self._copy_table(self.ptab))
        lay.addWidget(cp, 0, Qt.AlignmentFlag.AlignRight)
        return w

    def _build_funcs(self):
        w, lay = self._pane()
        self.fsearch = QLineEdit()
        self.fsearch.setObjectName("Search")
        self.fsearch.setPlaceholderText(T("İşlev ara (ör. Nu, steam, hava)", "Search functions (e.g. Nu, steam, air)"))
        lay.addWidget(self.fsearch)
        self.ftree = QTreeWidget()
        self.ftree.setObjectName("Tree")
        self.ftree.setHeaderHidden(True)
        self.ftree.setColumnCount(1)
        self.ftree.setWordWrap(True)
        for cat, rows in eqlib.help_rows(is_tr()):
            ci = QTreeWidgetItem([cat])
            f = ci.font(0)
            f.setBold(True)
            ci.setFont(0, f)
            self.ftree.addTopLevelItem(ci)
            for sig, doc, unit in rows:
                it = QTreeWidgetItem([f"{sig}{'  →  ' + unit if unit else ''}"])
                it.setToolTip(0, doc)
                it.setData(0, Qt.ItemDataRole.UserRole, sig)
                it.setFont(0, _mono(9.5))
                sub = QTreeWidgetItem([doc])
                sub.setFlags(Qt.ItemFlag.ItemIsEnabled)
                it.addChild(sub)
                ci.addChild(it)
            ci.setExpanded(cat in (T("Akış", "Fluid flow"), T("Isı transferi", "Heat transfer")))
        self.ftree.itemDoubleClicked.connect(self._insert_fn)
        self.fsearch.textChanged.connect(self._filter_funcs)
        lay.addWidget(self.ftree, 1)
        tip = QLabel(T("Çift tık: imleç konumuna ekler.", "Double-click: insert at the cursor."))
        tip.setObjectName("Small")
        lay.addWidget(tip)
        return w

    # -- durum
    def state(self):
        return {"text": self.edit.toPlainText(), "vinfo": self.vinfo,
                "param": {"x": self.p_var.currentText(), "a": self.p_from.text(), "b": self.p_to.text(),
                          "n": self.p_n.text(), "y": self.p_out.text()}}

    def set_state(self, st):
        st = st or {}
        self._loading = True
        try:
            self.vinfo = dict(st.get("vinfo") or {})
            self.edit.setPlainText(st.get("text") or "")
            p = st.get("param") or {}
            self.p_var.setCurrentText(str(p.get("x", "")))
            self.p_from.setText(str(p.get("a", "")))
            self.p_to.setText(str(p.get("b", "")))
            self.p_n.setText(str(p.get("n", 11)))
            self.p_out.setText(str(p.get("y", "")))
        finally:
            self._loading = False
        self._save()
        self.solve(force=True)

    def _save(self):
        prefs.set("solver", self.state())

    def load_example(self, text):
        self.vinfo = {}
        self.edit.setPlainText(text)
        self.solve(force=True)

    def _edited(self):
        if self._loading:
            return
        self._timer.start()
        self.changed.emit()

    # -- çözüm
    def _guess_bounds(self):
        g, b = {}, {}
        for v, d in self.vinfo.items():
            if isinstance(d.get("g"), (int, float)):
                g[v] = d["g"]
            lo = d.get("lo") if isinstance(d.get("lo"), (int, float)) else -math.inf
            hi = d.get("hi") if isinstance(d.get("hi"), (int, float)) else math.inf
            if lo > -math.inf or hi < math.inf:
                b[v] = (lo, hi)
        return g, b

    def units(self):
        u = dict(self.result.units) if self.result else {}
        u.update(units_from_text(self.edit.toPlainText()))
        u.update({v: d["u"] for v, d in self.vinfo.items() if d.get("u")})
        return eqsys.propagate_units(self.result.eqs, u) if self.result else u

    def solve(self, force=False):
        self._timer.stop()
        text = self.edit.toPlainText()
        g, b = self._guess_bounds()
        t0 = time.perf_counter()
        try:
            self.result, self.error = eqsys.solve(text, g, b), None
        except CalcError as e:
            self.result, self.error = None, e.pair
        except RecursionError:
            self.result, self.error = None, ("İfade çok derin", "Expression too deep")
        ms = (time.perf_counter() - t0) * 1000
        self._mark_error()
        if self.result:
            r = self.result
            nb = sum(1 for c, _ in r.blocks if len(c) > 1)
            self.status.setText(T(f"✓  {len(r.eqs)} denklem, {len(r.order)} değişken · {len(r.blocks)} adım, "
                                  f"{nb} eşzamanlı blok · {ms:.0f} ms",
                                  f"✓  {len(r.eqs)} equations, {len(r.order)} variables · {len(r.blocks)} steps, "
                                  f"{nb} simultaneous blocks · {ms:.0f} ms"))
            self.status.setProperty("err", False)
        else:
            self.status.setText("✗  " + (self.error[0] if is_tr() else self.error[1]))
            self.status.setProperty("err", True)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        self._fill_solution()
        self._fill_vars()
        self._fill_pvars()
        if not self._loading:
            self._save()

    def _mark_error(self):
        sels = []
        if self.error:
            m = _LINE.match(self.error[0])
            if m:
                blk = self.edit.document().findBlockByNumber(int(m.group(1)) - 1)
                if blk.isValid():
                    sel = QTextEdit.ExtraSelection()
                    fmt_ = QTextCharFormat()
                    c = QColor(theme.status()["bad"])
                    c.setAlpha(46)
                    fmt_.setBackground(c)
                    fmt_.setProperty(QTextFormat.Property.FullWidthSelection, True)
                    sel.format = fmt_
                    cur = QTextCursor(blk)
                    sel.cursor = cur
                    sels.append(sel)
        self.edit.setExtraSelections(sels)

    def _fill_solution(self):
        r = self.result
        flt = self.filter.text().strip().lower()
        self.sol.setRowCount(0)
        if not r:
            self.blocks.setText("")
            return
        units = self.units()
        rows = [v for v in r.order if not flt or flt in v.lower()]
        self.sol.setRowCount(len(rows))
        R = Qt.AlignmentFlag.AlignRight
        for k, v in enumerate(rows):
            self.sol.setItem(k, 0, _item(v, mono=True))
            it = _item(_num(r.values[v]), R, mono=True)
            it.setToolTip(repr(r.values[v]))
            self.sol.setItem(k, 1, it)
            self.sol.setItem(k, 2, _item(units.get(v, "")))
        sim = [vs for c, vs in r.blocks if len(c) > 1]
        self.blocks.setText(T("Eşzamanlı çözülenler: ", "Solved simultaneously: ") + "; ".join(", ".join(s) for s in sim)
                            if sim else T("Bütün değişkenler sırayla (eşzamanlı blok yok) çözüldü.",
                                          "All variables solved one by one (no simultaneous block)."))

    def _fill_vars(self):
        order = self.result.order if self.result else sorted(self.vinfo)
        units = self.units()
        self.vt.blockSignals(True)
        self.vt.setRowCount(len(order))
        R = Qt.AlignmentFlag.AlignRight
        for k, v in enumerate(order):
            d = self.vinfo.get(v, {})
            self.vt.setItem(k, 0, _item(v, mono=True))
            for j, key in enumerate(("g", "lo", "hi"), 1):
                x = d.get(key)
                self.vt.setItem(k, j, _item(_num(x) if isinstance(x, (int, float)) else "", R, True, True))
            self.vt.setItem(k, 4, _item(d.get("u") or units.get(v, ""), edit=True))
        self.vt.blockSignals(False)

    def _var_edited(self, it):
        v = self.vt.item(it.row(), 0).text()
        d = dict(self.vinfo.get(v, {}))
        key = {1: "g", 2: "lo", 3: "hi", 4: "u"}[it.column()]
        txt = it.text().strip()
        if key == "u":
            d["u"] = txt
        elif not txt:
            d.pop(key, None)
        else:
            x = cell_num(txt)
            if x is None:
                return
            d[key] = x
        self.vinfo[v] = {k: q for k, q in d.items() if q not in ("", None)}
        if not self.vinfo[v]:
            del self.vinfo[v]
        self.changed.emit()
        QTimer.singleShot(0, self.solve)

    def update_guesses(self):
        if not self.result:
            return
        for v, x in self.result.values.items():
            self.vinfo.setdefault(v, {})["g"] = x
        self._fill_vars()
        self._save()

    def clear_vinfo(self):
        self.vinfo = {v: {"u": d["u"]} for v, d in self.vinfo.items() if d.get("u")}
        self.solve(force=True)

    # -- parametrik
    def _fill_pvars(self):
        if not self.result:
            return
        cur = self.p_var.currentText()
        self.p_var.blockSignals(True)
        self.p_var.clear()
        self.p_var.addItems(self.result.order)
        self.p_var.setCurrentText(cur)
        self.p_var.blockSignals(False)

    def run_param(self):
        var = self.p_var.currentText().strip()
        a, b, n = cell_num(self.p_from.text()), cell_num(self.p_to.text()), cell_num(self.p_n.text())
        if not var or a is None or b is None or n is None or not 2 <= n <= 500:
            self.status.setText(T("✗  Parametrik: değişken, başlangıç, bitiş ve 2–500 arası n gerekli",
                                  "✗  Parametric: variable, from, to and n between 2 and 500 required"))
            return
        n = int(n)
        xs = [a + (b - a) * k / (n - 1) for k in range(n)]
        g, bd = self._guess_bounds()
        rows = eqsys.parametric(self.edit.toPlainText(), var, xs, g, bd)
        names = [s.strip() for s in self.p_out.text().split(",") if s.strip()]
        if not names:
            first = next((r for r in rows if isinstance(r, dict)), {})
            names = [v for v in first if v != var][:8]
        units = self.units()
        self.ptab.setColumnCount(1 + len(names))
        self.ptab.setHorizontalHeaderLabels([f"{var} [{units[var]}]" if units.get(var) else var] +
                                            [f"{v} [{units[v]}]" if units.get(v) else v for v in names])
        self.ptab.setRowCount(n)
        R = Qt.AlignmentFlag.AlignRight
        series = {v: [] for v in names}
        fails = 0
        for k, (x, r) in enumerate(zip(xs, rows)):
            self.ptab.setItem(k, 0, _item(_num(x), R, mono=True))
            for j, v in enumerate(names, 1):
                y = r.get(v) if isinstance(r, dict) else None
                series[v].append(float(y) if isinstance(y, (int, float)) else float("nan"))
                self.ptab.setItem(k, j, _item(_num(y) if y is not None else "—", R, mono=True))
            if not isinstance(r, dict):
                fails += 1
                self.ptab.item(k, 0).setToolTip(r.pair[0] if is_tr() else r.pair[1])
        self.plot.set_data(xs, [(v, series[v]) for v in names[:4]], var)
        self.status.setText(T(f"Parametrik: {n} satır, {fails} çözümsüz", f"Parametric: {n} rows, {fails} failed"))
        self._save()

    # -- işlevler
    def _filter_funcs(self, text):
        q = text.strip().lower()
        for i in range(self.ftree.topLevelItemCount()):
            cat = self.ftree.topLevelItem(i)
            any_ = False
            for j in range(cat.childCount()):
                it = cat.child(j)
                hit = not q or q in it.text(0).lower() or q in it.toolTip(0).lower() or q in cat.text(0).lower()
                it.setHidden(not hit)
                any_ |= hit
            cat.setHidden(not any_)
            if q:
                cat.setExpanded(any_)

    def _insert_fn(self, it, _col):
        sig = it.data(0, Qt.ItemDataRole.UserRole)
        if not sig:
            return
        self.edit.insertPlainText(sig.split("(")[0] + "()" if "…" in sig else sig)
        self.edit.setFocus()

    # -- pano
    def copy_solution(self):
        if not self.result:
            return
        units = self.units()
        lines = [f"{v}\t{_num(x, 10)}\t{units.get(v, '')}" for v, x in self.result.values.items()]
        QGuiApplication.clipboard().setText("\n".join(lines))

    def _copy_table(self, tab):
        rows = ["\t".join(tab.horizontalHeaderItem(j).text() for j in range(tab.columnCount()))]
        for i in range(tab.rowCount()):
            rows.append("\t".join((tab.item(i, j).text() if tab.item(i, j) else "") for j in range(tab.columnCount())))
        QGuiApplication.clipboard().setText("\n".join(rows))

    def restyle(self):
        self.plot.update()
        self._mark_error()
