/* Devre simülatörü · çözücü
   Değiştirilmiş düğüm analizi (MNA) + Newton–Raphson + geri Euler geçici rejim.
   Eleman tipleri: R, SW, C, L, V, I, D, Q (BJT), M (MOSFET), BV / BI (davranışsal kaynak), XF (ideal trafo).
   Kullanım: const c = new Devre.Circuit(); düğümler c.node(); elemanlar c.add({...}); c.prepare(); c.step(dt). */
(function () {
  'use strict';
  const D = window.Devre = window.Devre || {};
  const VT = 0.025852;           // ısıl gerilim, 27 °C
  const GMIN = 1e-9;             // her düğümden toprağa

  function pnjlim(vnew, vold, vt, vcrit) {
    if (vnew > vcrit && Math.abs(vnew - vold) > 2 * vt) {
      if (vold > 0) { const arg = 1 + (vnew - vold) / vt; vnew = arg > 0 ? vold + vt * Math.log(arg) : vcrit; }
      else vnew = vt * Math.log(Math.max(vnew / vt, 1e-30));
    }
    return vnew;
  }
  const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
  const expL = x => x > 80 ? Math.exp(80) * (1 + x - 80) : Math.exp(x);   // taşmayı engelle
  const softplus = (x, s) => x / s > 30 ? x : s * Math.log1p(Math.exp(x / s));

  class Circuit {
    constructor() { this.n = 1; this.els = []; this.t = 0; this.x = null; this.isNL = false; }
    node() { return this.n++; }
    add(e) { this.els.push(e); return e; }
    prepare() {
      // dal değişkenleri (gerilim kaynakları, bobinler, trafolar)
      let k = this.n;
      for (const e of this.els) {
        if (e.t === 'V' || e.t === 'BV' || e.t === 'L' || e.t === 'XF') e.k = k++;
        if (e.t === 'D' || e.t === 'Q' || e.t === 'M' || (e.t === 'BV' && !e.lag) || (e.t === 'BI' && !e.lag)) this.isNL = true;
        if (e.t === 'D') { e.vl = 0; e.vcrit = e.nv * VT * Math.log(e.nv * VT / (Math.SQRT2 * e.is)); }
        if (e.t === 'Q') { e.vbe = 0; e.vbc = 0; e.vcrit = VT * Math.log(VT / (Math.SQRT2 * e.is)); }
        if (e.t === 'C' && e.v == null) e.v = 0;
        if (e.t === 'L' && e.i == null) e.i = 0;
      }
      this.N = k;
      this.A = new Float64Array(k * k); this.b = new Float64Array(k);
      this.x = new Float64Array(k); this.xa = new Float64Array(k);  // xa: son kabul edilen çözüm
      this.perm = new Int32Array(k);
      this.iters = 0; this.fails = 0;
    }

    /* ---- yoğun LU, kısmi pivot (n ≲ 200) ---- */
    solve(A, b, n) {
      for (let c = 1; c < n; c++) {
        let p = c, m = Math.abs(A[c * n + c]);
        for (let r = c + 1; r < n; r++) { const v = Math.abs(A[r * n + c]); if (v > m) { m = v; p = r; } }
        if (m < 1e-300) { A[c * n + c] = 1e-12; p = c; }
        if (p !== c) {
          for (let j = 1; j < n; j++) { const t = A[c * n + j]; A[c * n + j] = A[p * n + j]; A[p * n + j] = t; }
          const t = b[c]; b[c] = b[p]; b[p] = t;
        }
        const d = A[c * n + c];
        for (let r = c + 1; r < n; r++) {
          const f = A[r * n + c] / d; if (f === 0) continue;
          A[r * n + c] = 0;
          for (let j = c + 1; j < n; j++) A[r * n + j] -= f * A[c * n + j];
          b[r] -= f * b[c];
        }
      }
      const x = new Float64Array(n);
      for (let r = n - 1; r >= 1; r--) {
        let s = b[r];
        for (let j = r + 1; j < n; j++) s -= A[r * n + j] * x[j];
        x[r] = s / A[r * n + r];
      }
      return x;
    }

    /* ---- damgalama yardımcıları (0 = toprak, satır/sütun atlanır) ---- */
    g(a, b, G) { const A = this.A, N = this.N; if (a) A[a * N + a] += G; if (b) A[b * N + b] += G; if (a && b) { A[a * N + b] -= G; A[b * N + a] -= G; } }
    cur(a, b, I) { if (a) this.b[a] -= I; if (b) this.b[b] += I; }   // a'dan çıkıp b'ye giren akım kaynağı
    // N uçlu doğrusal olmayan eleman: I[k] = k ucundan elemana giren akım, J[k][m] = dI_k/dV_m
    nl(nodes, I, J, V) {
      const A = this.A, N = this.N;
      for (let k = 0; k < nodes.length; k++) {
        const r = nodes[k]; if (!r) continue;
        let s = I[k];
        for (let m = 0; m < nodes.length; m++) { s -= J[k][m] * V[m]; const c = nodes[m]; if (c) A[r * N + c] += J[k][m]; }
        this.b[r] -= s;
      }
    }
    branch(a, b, k) { const A = this.A, N = this.N; if (a) { A[a * N + k] += 1; A[k * N + a] += 1; } if (b) { A[b * N + k] -= 1; A[k * N + b] -= 1; } }

    /* ---- eleman fizikleri ---- */
    diodeI(e, vd) {
      const nvt = e.nv * VT, ex = expL(vd / nvt);
      let i = e.is * (ex - 1), g = e.is / nvt * ex;
      if (e.bv) { const nz = 1.5 * VT, er = expL(-(vd + e.bv) / nz); i -= 1e-3 * (er - expL(-e.bv / nz)); g += 1e-3 / nz * er; }  // zener kırılması
      return [i + 1e-12 * vd, g + 1e-12];
    }
    bjtI(e, vb, vc, ve) {
      const p = e.pol, vbe = p * (vb - ve), vbc = p * (vb - vc);
      const ef = expL(vbe / VT), er = expL(vbc / VT), is = e.is;
      const icc = is * (ef - er), ibf = is / e.bf * (ef - 1), ibr = is / e.br * (er - 1);
      const ic = icc - ibr, ib = ibf + ibr;
      const gf = is / VT * ef, gr = is / VT * er;
      // türevler: d/dvbe, d/dvbc
      const dic_be = gf, dic_bc = -gr - gr / e.br, dib_be = gf / e.bf, dib_bc = gr / e.br;
      return { ic: p * ic, ib: p * ib, dic_be, dic_bc, dib_be, dib_bc };
    }
    mosI(e, vd, vg, vs) {
      const p = e.pol;
      let d = p * vd, g = p * vg, s = p * vs, sw = 1;
      if (d < s) { const t = d; d = s; s = t; sw = -1; }
      const vgs = g - s, vds = d - s, vov = softplus(vgs - e.vth, 0.03);
      const id = vds < vov ? e.kp * (vov * vds - vds * vds / 2) * (1 + e.lam * vds) : e.kp / 2 * vov * vov * (1 + e.lam * vds);
      return p * sw * id + 1e-9 * (vd - vs);   // drenaja giren akım
    }

    stampAll(x, dt, t) {
      this.A.fill(0); this.b.fill(0);
      const N = this.N;
      for (let i = 1; i < this.n; i++) this.A[i * N + i] += GMIN;
      for (const e of this.els) {
        switch (e.t) {
          case 'R': this.g(e.a, e.b, e.G != null ? e.G : 1 / e.r()); break;
          case 'SW': this.g(e.a, e.b, e.on() ? 1 / e.ron : 1 / e.roff); break;
          case 'C': { if (e.short) { this.g(e.a, e.b, 1e3); break; } const G = e.c / dt; this.g(e.a, e.b, G); this.cur(e.a, e.b, -G * e.v); break; }
          case 'L': { const k = e.k; this.branch(e.a, e.b, k); this.A[k * N + k] -= (e.r + e.l / dt); this.b[k] -= e.l / dt * e.i; break; }
          case 'V': { const k = e.k; this.branch(e.a, e.b, k); this.A[k * N + k] -= e.r || 0; this.b[k] += e.val(t); break; }
          case 'I': this.cur(e.a, e.b, e.val(t)); break;
          case 'BI': {
            if (e.lag) { this.cur(e.a, e.b, e.lv); break; }
            const V = e.s.map(n => x[n]), I0 = e.f(V, t), Js = [];
            for (let j = 0; j < V.length; j++) { const h = 1e-6, Vh = V.slice(); Vh[j] += h; Js.push((e.f(Vh, t) - I0) / h); }
            // a'dan çıkan akım I(V): doğrusallaştır
            const r = e.a, q = e.b; let rhs = I0; V.forEach((v, j) => rhs -= Js[j] * v);
            e.s.forEach((n, j) => { if (!n) return; if (r) this.A[r * N + n] += Js[j]; if (q) this.A[q * N + n] -= Js[j]; });
            this.cur(r, q, rhs); break;
          }
          case 'BV': {
            const k = e.k; this.branch(e.a, e.b, k); this.A[k * N + k] -= e.r || 0;
            if (e.lag) { this.b[k] += e.lv; break; }
            const V = e.s.map(n => x[n]), f0 = e.f(V, t); let rhs = f0;
            for (let j = 0; j < V.length; j++) {
              const h = 1e-6, Vh = V.slice(); Vh[j] += h; const d = (e.f(Vh, t) - f0) / h;
              if (d !== 0) { const n = e.s[j]; if (n) this.A[k * N + n] -= d; rhs -= d * V[j]; }
            }
            this.b[k] += rhs; break;
          }
          case 'XF': {
            const k = e.k, n = e.n_;
            if (e.s1) { this.A[e.s1 * N + k] += 1; this.A[k * N + e.s1] += 1; }
            if (e.s2) { this.A[e.s2 * N + k] -= 1; this.A[k * N + e.s2] -= 1; }
            if (e.p1) { this.A[e.p1 * N + k] -= n; this.A[k * N + e.p1] -= n; }
            if (e.p2) { this.A[e.p2 * N + k] += n; this.A[k * N + e.p2] += n; }
            break;
          }
          case 'D': {
            if (e.off) break;   // yanmış (açık devre) diyot
            if (e._isv !== e.is) { e._isv = e.is; e.vcrit = e.nv * VT * Math.log(e.nv * VT / (Math.SQRT2 * e.is)); }
            const v0 = x[e.a] - x[e.b]; let vd = v0;
            vd = pnjlim(vd, e.vl, e.nv * VT, e.vcrit);
            if (e.bv && vd < -e.bv * 0.8) vd = -e.bv - pnjlim(-vd - e.bv, -e.vl - e.bv, 1.5 * VT, 1.5 * VT * Math.log(1.5 * VT / (Math.SQRT2 * 1e-3)));
            if (Math.abs(vd - v0) > 1e-6) this.lim = true;
            e.vl = vd;
            const [i, gd] = this.diodeI(e, vd);
            this.g(e.a, e.b, gd); this.cur(e.a, e.b, i - gd * vd); break;
          }
          case 'Q': {
            const p = e.pol;
            let vbe = p * (x[e.b] - x[e.e]), vbc = p * (x[e.b] - x[e.c]);
            const b0 = vbe, c0 = vbc;
            vbe = pnjlim(vbe, e.vbe, VT, e.vcrit); vbc = pnjlim(vbc, e.vbc, VT, e.vcrit);
            if (Math.abs(vbe - b0) > 1e-6 || Math.abs(vbc - c0) > 1e-6) this.lim = true;
            e.vbe = vbe; e.vbc = vbc;
            // sınırlanmış gerilimlerle eşdeğer düğüm gerilimleri (e referans)
            const ve = x[e.e], vb = ve + p * vbe, vc = vb - p * vbc;
            const r = this.bjtI(e, vb, vc, ve);
            const Ic = r.ic, Ib = r.ib, Ie = -(Ic + Ib);
            // dI/dV: vbe = p(Vb-Ve), vbc = p(Vb-Vc) → p² = 1
            const dIc_dVc = -r.dic_bc, dIc_dVb = r.dic_be + r.dic_bc, dIc_dVe = -r.dic_be;
            const dIb_dVc = -r.dib_bc, dIb_dVb = r.dib_be + r.dib_bc, dIb_dVe = -r.dib_be;
            const J = [[dIc_dVc, dIc_dVb, dIc_dVe], [dIb_dVc, dIb_dVb, dIb_dVe],
              [-(dIc_dVc + dIb_dVc), -(dIc_dVb + dIb_dVb), -(dIc_dVe + dIb_dVe)]];
            this.nl([e.c, e.b, e.e], [Ic, Ib, Ie], J, [vc, vb, ve]);
            // küçük kaçak iletkenlik
            this.g(e.c, e.e, 1e-9); this.g(e.b, e.e, 1e-12); break;
          }
          case 'M': {
            const vd = x[e.d], vg = x[e.g], vs = x[e.s];
            const i0 = this.mosI(e, vd, vg, vs), h = 1e-6;
            const gdd = (this.mosI(e, vd + h, vg, vs) - i0) / h, gdg = (this.mosI(e, vd, vg + h, vs) - i0) / h, gds = (this.mosI(e, vd, vg, vs + h) - i0) / h;
            this.nl([e.d, e.g, e.s], [i0, 0, -i0], [[gdd, gdg, gds], [0, 0, 0], [-gdd, -gdg, -gds]], [vd, vg, vs]);
            break;
          }
        }
      }
    }

    step(dt, depth) {
      depth = depth || 0;
      const t = this.t + dt, n = this.N;
      for (const e of this.els) if (e.lag) { const V = e.s ? e.s.map(k => this.xa[k]) : []; e.lv = e.f(V, t, this.xa); }
      let x = this.x.slice(), ok = false, it = 0;
      const maxIt = this.isNL ? 50 : 1;
      for (; it < maxIt; it++) {
        this.lim = false;
        this.stampAll(x, dt, t);
        const xn = this.solve(this.A, this.b, n);
        let dmax = 0;
        for (let i = 1; i < n; i++) {
          if (!isFinite(xn[i])) { xn[i] = x[i]; dmax = 1e9; }
          // düğüm gerilimi adımını sınırla: düz (doymuş) bölgelerden kaçışı önler
          if (i < this.n) { const m = 10 + 2 * Math.abs(x[i]); if (xn[i] - x[i] > m) { xn[i] = x[i] + m; this.lim = true; } else if (x[i] - xn[i] > m) { xn[i] = x[i] - m; this.lim = true; } }
          const d = Math.abs(xn[i] - x[i]), tol = 1e-6 + 1e-4 * Math.abs(xn[i]);
          if (d > tol && d / tol > dmax) dmax = d / tol;
        }
        if (it > 12) for (let i = 1; i < this.n; i++) xn[i] = x[i] + clamp(xn[i] - x[i], -1, 1);
        x = xn;
        if (!this.isNL || (dmax <= 1 && it > 0 && !this.lim)) { ok = true; break; }
      }
      this.iters = it + 1;
      if (!ok && depth < 2 && dt > 2e-7) {
        // yakınsamadı: adımı dörde bölerek yeniden dene
        let all = true;
        for (let k = 0; k < 4; k++) all = this.step(dt / 4, depth + 1) && all;
        return all;
      }
      if (!ok) { this.fails++; x = this.xa.slice(); }   // son geçerli çözümde kal
      this.x = x; this.xa = x.slice(); this.t = t;
      // durum güncelle
      for (const e of this.els) {
        if (e.t === 'C') { const vp = e.v; e.v = e.short ? 0 : x[e.a] - x[e.b]; e.ic = e.c * (e.v - vp) / dt; }
        else if (e.t === 'L') e.i = x[e.k];
      }
      return ok;
    }

    /* ---- uç akımları: her ucun düğümünden elemana giren akım ---- */
    currents(e, dt) {
      const x = this.x;
      switch (e.t) {
        case 'R': { const i = (x[e.a] - x[e.b]) * (e.G != null ? e.G : 1 / e.r()); return [i, -i]; }
        case 'SW': { const i = (x[e.a] - x[e.b]) / (e.on() ? e.ron : e.roff); return [i, -i]; }
        case 'C': { const i = e.short ? (x[e.a] - x[e.b]) * 1e3 : e.ic || 0; return [i, -i]; }
        case 'L': case 'V': case 'BV': { const i = x[e.k]; return [i, -i]; }
        case 'I': { const i = e.val(this.t); return [i, -i]; }
        case 'BI': { const i = e.lag ? e.lv : e.f(e.s.map(n => x[n]), this.t); return [i, -i]; }
        case 'XF': { const i = x[e.k]; return [-e.n_ * i, e.n_ * i, i, -i]; }
        case 'D': { const i = e.off ? 0 : this.diodeI(e, x[e.a] - x[e.b])[0]; return [i, -i]; }
        case 'Q': { const r = this.bjtI(e, x[e.b], x[e.c], x[e.e]); return [r.ic, r.ib, -(r.ic + r.ib)]; }
        case 'M': { const i = this.mosI(e, x[e.d], x[e.g], x[e.s]); return [i, 0, -i]; }
      }
      return [];
    }
    terms(e) {
      switch (e.t) {
        case 'Q': return [e.c, e.b, e.e];
        case 'M': return [e.d, e.g, e.s];
        case 'XF': return [e.p1, e.p2, e.s1, e.s2];
        default: return [e.a, e.b];
      }
    }
  }
  D.Circuit = Circuit; D.VT = VT; D.clamp = clamp;
})();
