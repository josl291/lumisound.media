"""Car body as one smooth implicit surface, cut into panels by curves traced from reference pictures.

Axes: x runs nose (-) to tail (+), y is sideways, z is up. Everything is worked out on the y >= 0 half and mirrored.
The visible side in the reference views (nose on the left) is y < 0, so cameras are mirrored before tracing.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates, spline_filter, gaussian_filter1d
from scipy.spatial import cKDTree
import shapely, shapely.geometry as sg
import triangle as tri

# ------------------------------------------------------------------ curves
def parse(text):
    pts, cor = [], []
    for tok in text.replace("\n", " ").split():
        c = tok.endswith("!")
        x, y = tok.rstrip("!").split(",")
        pts.append((float(x), float(y))); cor.append(c)
    return np.array(pts), np.array(cor)

def _cr(P, closed, n):
    """centripetal Catmull-Rom through P"""
    m = len(P)
    if m == 2 and not closed:
        t = np.linspace(0, 1, n * 2)[:, None]
        return P[0] * (1 - t) + P[1] * t
    if closed:
        Q = np.vstack([P[-1], P, P[0], P[1]]); segs = m
    else:
        Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); segs = m - 1
    out = []
    for i in range(segs):
        p0, p1, p2, p3 = Q[i:i + 4]
        d = lambda a, b: max(np.linalg.norm(b - a) ** 0.5, 1e-6)
        t0 = 0; t1 = t0 + d(p0, p1); t2 = t1 + d(p1, p2); t3 = t2 + d(p2, p3)
        t = np.linspace(t1, t2, n, endpoint=False)[:, None]
        A1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        A2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        A3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2
        B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
        out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    if not closed:
        out.append(P[-1:])
    return np.vstack(out)

def crv(text, closed=False, n=14):
    """'x,y x,y! ...' -> dense polyline; '!' marks a sharp corner, everything else is smooth"""
    P, c = parse(text) if isinstance(text, str) else (np.asarray(text, float), np.zeros(len(text), bool))
    if closed:
        if not c.any():
            Q = _cr(P, True, n); return np.vstack([Q, Q[:1]])
        k = int(np.argmax(c)); P = np.roll(P, -k, 0); c = np.roll(c, -k)
        P = np.vstack([P, P[:1]]); c = np.append(c, True)
    ids = [0] + [i for i in range(1, len(P) - 1) if c[i]] + [len(P) - 1]
    out = [_cr(P[a:b + 1], False, n)[:-1] for a, b in zip(ids[:-1], ids[1:])]
    return np.vstack(out + [P[-1:]])

def resample(P, step, closed=False, keep=35):
    """even spacing, but corners sharper than `keep` degrees stay where they are"""
    P = np.asarray(P, float)
    P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-7]]
    if closed and np.linalg.norm(P[0] - P[-1]) < 1e-7:
        P = P[:-1]
    if closed:
        d0 = P - np.roll(P, 1, 0); d1 = np.roll(P, -1, 0) - P
    else:
        d0 = np.vstack([P[1] - P[0], np.diff(P, axis=0)]); d1 = np.vstack([np.diff(P, axis=0), P[-1] - P[-2]])
    cs = (d0 * d1).sum(1) / (np.linalg.norm(d0, axis=1) * np.linalg.norm(d1, axis=1) + 1e-12)
    corner = np.where(cs < np.cos(np.radians(keep)))[0]
    if closed:
        k = corner[0] if len(corner) else 0
        P = np.vstack([np.roll(P, -k, 0), P[k][None]]); ids = sorted(set([0, len(P) - 1] + [int((c - k) % (len(P) - 1)) for c in corner]))
    else:
        ids = sorted(set([0, len(P) - 1] + corner.tolist()))
    out = []
    for a, b in zip(ids[:-1], ids[1:]):
        S = P[a:b + 1]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]
        m = max(1, int(round(L[-1] / step))); t = np.linspace(0, L[-1], m + 1)[:-1]
        out.append(np.stack([np.interp(t, L, S[:, i]) for i in range(P.shape[1])], 1))
    if not closed:
        out.append(P[-1:])
    return np.vstack(out)

class F1:
    """smooth 1D function from 'x,y' pairs, evaluated from a fine table"""
    def __init__(s, x, y, lo=-4, hi=6, smooth=0.0, d=0.004):
        o = np.argsort(x); x = np.asarray(x, float)[o]; y = np.asarray(y, float)[o]
        s.lo, s.d = lo, d
        t = np.arange(lo, hi, d)
        v = PchipInterpolator(x, y)(np.clip(t, x[0], x[-1])) if len(x) > 1 else np.full_like(t, y[0])
        if smooth: v = gaussian_filter1d(v, smooth / d, mode="nearest")
        s.v = v; s.g = np.gradient(v, d)
    def __call__(s, x): return np.interp(x, s.lo + s.d * np.arange(len(s.v)), s.v)
    def slope(s, x): return np.interp(x, s.lo + s.d * np.arange(len(s.v)), s.g)

def smax(a, b, r):
    return np.minimum(np.maximum(a, b), -r) + np.hypot(np.maximum(a + r, 0), np.maximum(b + r, 0))
def smin(a, b, r): return -smax(-a, -b, r)
def sstep(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

class Grid2:
    """cubic lookup on a regular grid"""
    def __init__(s, x0, y0, d, V):
        s.x0, s.y0, s.d, s.c = x0, y0, d, spline_filter(V, order=3, mode="nearest")
    def __call__(s, x, y):
        return map_coordinates(s.c, [(x - s.x0) / s.d, (y - s.y0) / s.d], order=3, mode="nearest", prefilter=False)

# ------------------------------------------------------------------ body
class Px:
    """picture pixels -> metres, set from the side view (nose on the left) and the top view"""
    def __init__(s, k, ox, ground, top_x=(1, 0), top_yc=0, wy=1.0):
        s.k, s.ox, s.gr, s.tx, s.yc, s.wy = k, ox, ground, top_x, top_yc, wy
    def X(s, px): return (np.asarray(px, float) - s.ox) * s.k
    def Z(s, py): return (s.gr - np.asarray(py, float)) * s.k
    def TX(s, px): return s.X(np.asarray(px, float) * s.tx[0] + s.tx[1])
    def TY(s, half): return np.asarray(half, float) * s.k * s.wy
    def side(s, text, closed=False):
        c = crv(text, closed); return np.stack([s.X(c[:, 0]), s.Z(c[:, 1])], 1)
    def top(s, text, closed=False):
        """x, half-width px"""
        c = crv(text, closed); return np.stack([s.TX(c[:, 0]), s.TY(c[:, 1])], 1)

class Body:
    def __init__(b, u, plan, stations, deck, deck_crown, cabin, cab_crown, cab_sweep, belt, cab_belt_w, cab_roof_w, roof_edge,
                 r_deck=0.05, r_cab=0.06, r_union=0.03, cab_bulge=0.02, wall_bumps=(), deck_bumps=(), nose_wrap=0.9, tail_wrap=0.5, cab_bumps=()):
        b.u = u
        # plan outline (half, nose centre to tail centre), mirrored and softened so curvature is continuous
        C = u.top(plan); C[0, 1] = 0; C[-1, 1] = 0
        C = resample(C, 0.004, keep=179)
        F = np.vstack([C[::-1] * [1, -1], C[1:]])
        F = np.stack([gaussian_filter1d(np.r_[F[-400:-1, i], F[:, i], F[1:400, i]], 9)[399:-399] for i in (0, 1)], 1)
        n = len(C); half = F[n - 1:]; half[0, 1] = 0; half[-1, 1] = 0
        b.C = half; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(half, axis=0), axis=1))]; b.L = L[-1]
        full = np.vstack([half[:0:-1] * [1, -1], half[:-1]]); ss = np.r_[-L[:0:-1], L[:-1]] / b.L
        T = np.gradient(full, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([T[:, 1], -T[:, 0]], 1) * -1
        b.x0, b.x1 = half[0, 0], half[-1, 0]
        d = 0.01; gx = np.arange(b.x0 - 0.35, b.x1 + 0.35, d); gy = np.arange(-0.08, half[:, 1].max() + 0.35, d)
        G = np.stack(np.meshgrid(gx, gy, indexing="ij"), -1)
        dist, idx = cKDTree(full).query(G.reshape(-1, 2))
        q = G.reshape(-1, 2) - full[idx]
        along = (q * T[idx]).sum(1); perp = (q * N[idx]).sum(1)
        dist = np.sqrt(np.maximum(dist ** 2 - np.clip(along, -0.002, 0.002) ** 2, 0))
        inside = shapely.contains_xy(sg.Polygon(full), G[..., 0].ravel(), G[..., 1].ravel())
        sd = np.where(np.abs(perp) > 0.02, np.where(inside, -dist, dist), np.where(inside, -np.abs(perp), np.abs(perp)))
        s = ss[idx] + along / b.L
        s = np.where((s < 0) & (G[..., 0].ravel() > (b.x0 + b.x1) / 2), s + 2, s)  # keep the station continuous across the tail centre
        b.g = Grid2(gx[0], gy[0], d, sd.reshape(G.shape[:2])); b.s = Grid2(gx[0], gy[0], d, s.reshape(G.shape[:2]))
        # wall inset by perimeter station and height
        b.ds = 0.004; b.dz = 0.01
        zz = np.arange(0, 1.7, b.dz); keys, prof = [], []
        for st, txt in stations:
            P, _ = parse(txt); z = u.Z(P[:, 0]); ins = P[:, 1] * u.k; o = np.argsort(z)
            f = PchipInterpolator(z[o], ins[o]); v = f(np.clip(zz, z[o][0], z[o][-1]))
            up = zz > z[o][-1]; v[up] += (zz[up] - z[o][-1]) * np.clip(f.derivative()(z[o][-1]), 0, 1.5)
            v = gaussian_filter1d(v, 1.0, mode="nearest")
            keys.append(b.s_at(st)); prof.append(v)
        o = np.argsort(keys); keys = np.array(keys)[o]; prof = np.array(prof)[o]
        sg_ = np.arange(-0.1, 1.1 + 1e-9, b.ds)
        ks = np.r_[-keys[1], keys, 2 - keys[-2]]; pp = np.vstack([prof[1], prof, prof[-2]])
        I = PchipInterpolator(ks, pp, axis=0)(np.clip(sg_, ks[0], ks[-1])); I = gaussian_filter1d(I, 7, axis=0, mode="nearest")
        b.I = I; b.Ic = spline_filter(I, order=3, mode="nearest"); b.sg0 = sg_[0]
        f = lambda txt, sm=0.045: F1(*(lambda P: (u.X(P[:, 0]), u.Z(P[:, 1])))(crv(txt)), smooth=sm)
        p = lambda txt, m=1.0: F1(*(lambda P: (u.X(P[:, 0]), P[:, 1] * m))(parse(txt)[0]), smooth=0.10) if isinstance(txt, str) else F1([0], [txt * m])
        b.H, b.Zc, b.zb, b.zr = f(deck, 0.02), f(cabin, .075), f(belt, .08), f(roof_edge, .10)
        b.hc, b.cc = p(deck_crown), p(cab_crown); b.sw = p(cab_sweep, u.k)
        w = lambda txt: F1(*(lambda P: (u.TX(P[:, 0]), u.TY(P[:, 1])))(parse(txt)[0]), smooth=0.12)
        b.yb, b.yr = w(cab_belt_w), w(cab_roof_w)
        b.rd, b.rc, b.ru = p(r_deck), p(r_cab), p(r_union); b.bul = cab_bulge
        b.wb, b.db, b.cb = list(wall_bumps), list(deck_bumps), list(cab_bumps)
        ym = half[:, 1].max(); im = np.argmax(half[:, 1]); fr = half[:im]; rr = half[im:][::-1]
        cut = lambda A: A[(A[:, 1] < ym * 0.985)]
        yy = np.arange(0, 1.4, 0.004)
        b.xf = np.interp(yy, cut(fr)[:, 1], cut(fr)[:, 0]) - b.x0; b.xr = np.interp(yy, cut(rr)[:, 1], cut(rr)[:, 0]) - b.x1; b.yy = yy
        b.nw, b.tw = nose_wrap, tail_wrap
        b.z0 = 0.52; b.xa, b.xb = b.x0 + 0.82, b.x1 - 0.82; b.R = 0.9
    def s_at(b, st):
        if st in ("nose", 0): return 0.0
        if st in ("tail", 1): return 1.0
        if isinstance(st, tuple):  # ("f", half_px) front corner by width, ("r", half_px) rear corner
            y = b.u.TY(st[1]); im = np.argmax(b.C[:, 1])
            i = np.argmin(np.abs(b.C[:im, 1] - y)) if st[0] == "f" else im + np.argmin(np.abs(b.C[im:, 1] - y))
        else:
            i = np.argmin(np.abs(b.C[:, 0] - b.u.X(st)) + (b.C[:, 1] < 0.45) * 9)
        return i / (len(b.C) - 1)
    def inset(b, s, z):
        return map_coordinates(b.Ic, [(s - b.sg0) / b.ds, z / b.dz], order=3, mode="nearest", prefilter=False)
    def deck(b, x, y):
        ay = np.abs(y)
        xe = x - np.interp(ay, b.yy, b.xf) * (1 - sstep((x - b.x0) / b.nw)) - np.interp(ay, b.yy, b.xr) * (1 - sstep((b.x1 - x) / b.tw))
        z = b.H(xe) - b.hc(x) * ay ** 2.4
        for fn in b.db: z = z + fn(x, y)
        return z, b.H.slope(xe)
    def low(b, x, y, z):
        ay = np.abs(y); g = b.g(x, ay); s = b.s(x, ay)
        w = g + b.inset(s, z)
        for fn in b.wb: w = w - fn(x, ay, z)
        zt, sl = b.deck(x, y)
        return smax(w, (z - zt) / np.sqrt(1 + sl * sl), b.rd(x))
    def cab(b, x, y, z):
        ay = np.abs(y)
        xe = x - b.sw(x) * (ay / 0.75) ** 2
        zt = b.Zc(xe) - b.cc(x) * ay ** 2.4; sl = b.Zc.slope(xe)
        zb, zr = b.zb(x), b.zr(x); t = (z - zb) / np.maximum(zr - zb, 0.12)
        t = np.where(t < 0, -.12 * (1 - np.exp(np.minimum(t, 0) / .12)), t)  # below the belt the cabin wall stops widening, or it would push through the doors
        yb, yr = b.yb(x), b.yr(x)
        Y = yb + (yr - yb) * t + b.bul * 4 * t * (1 - t)
        lean = (yb - yr) / np.maximum(zr - zb, 0.12)
        w = (ay - Y) / np.sqrt(1 + lean * lean)
        for fn in b.cb: w = w - fn(x, ay, z)
        return smax(w, (z - zt) / np.sqrt(1 + sl * sl), b.rc(x))
    def f(b, P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        return smin(b.low(x, y, z), b.cab(x, y, z), b.ru(x))
    def normal(b, P, e=0.002):
        k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], float); n = np.zeros_like(P)
        for v in k: n += v * b.f(P + v * e)[:, None]
        return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
    # --- ray casting: first place f crosses zero in the wanted direction; closest approach if it never does
    def cast(b, O, D, t0, t1, enter=True, steps=90):
        O = np.broadcast_to(np.asarray(O, float), D.shape) if np.ndim(O) == 1 else O
        n = len(D); T = np.linspace(t0, t1, steps); lo = np.full(n, np.nan); hi = lo.copy(); best = np.full(n, 9.0); bt = np.full(n, t0)
        prev = b.f(O + D * T[0]); todo = np.ones(n, bool)
        for a, c in zip(T[:-1], T[1:]):
            i = np.where(todo)[0]
            if not len(i): break
            v = b.f(O[i] + D[i] * c); hit = (prev[i] > 0) & (v <= 0) if enter else (prev[i] <= 0) & (v > 0)
            lo[i[hit]] = a; hi[i[hit]] = c; todo[i[hit]] = False
            m = np.abs(v) < best[i]; best[i[m]] = np.abs(v[m]); bt[i[m]] = c
            prev[i] = v
        ok = ~np.isnan(lo)
        for _ in range(16):
            mid = (lo + hi) / 2; v = np.where(ok, b.f(O + D * np.where(ok, mid, t0)[:, None]), 0)
            up = (v > 0) if enter else (v <= 0)
            lo = np.where(up, mid, lo); hi = np.where(up, hi, mid)
        t = np.where(ok, (lo + hi) / 2, bt)
        return O + D * t[:, None], ok
    def from_side(b, C):
        C = np.asarray(C); O = np.stack([C[:, 0], np.full(len(C), 1.6), C[:, 1]], 1)
        return b.cast(O, np.tile([0, -1.0, 0], (len(C), 1)), 0, 1.6)[0]
    def from_top(b, C):
        C = np.asarray(C); O = np.stack([C[:, 0], C[:, 1], np.full(len(C), 2.0)], 1)
        return b.cast(O, np.tile([0, 0, -1.0], (len(C), 1)), 0, 1.9)[0]
    def from_front(b, C, rear=False):
        """C = (y, z)"""
        C = np.asarray(C); O = np.stack([np.full(len(C), b.x1 + 0.6 if rear else b.x0 - 0.6), C[:, 0], C[:, 1]], 1)
        return b.cast(O, np.tile([-1.0 if rear else 1.0, 0, 0], (len(C), 1)), 0, 2.4, steps=160)[0]
    def from_cam(b, cam, C):
        C = np.asarray(C, float)
        if getattr(cam, "warp", None) is not None: C = C + cam.warp(C)
        O, D = cam.rays(C); O = O * [1, -1, 1]; D = D * [1, -1, 1]
        r = np.linalg.norm(O - np.array([(b.x0 + b.x1) / 2, 0, 0.6])); return b.cast(np.tile(O, (len(D), 1)), D, max(r - 3.2, 0.5), r + 2.5, steps=220)[0]

# ------------------------------------------------------------------ charts
class Chart:
    def __init__(c, b, lo, hi, d=0.014):
        c.b, c.lo, c.d = b, np.array(lo, float), d
        n = np.ceil((np.array(hi) - lo) / d).astype(int) + 1
        A = np.stack(np.meshgrid(lo[0] + d * np.arange(n[0]), lo[1] + d * np.arange(n[1]), indexing="ij"), -1).reshape(-1, 2)
        O, D = c.ray(A); P, ok = b.cast(O, D, *c.span, enter=c.enter, steps=110)
        c.t = ((P - O) * D).sum(1).reshape(n)
    def __call__(c, Q, normals=True, lift=0.0):
        Q = np.asarray(Q, float); O, D = c.ray(Q)
        t = map_coordinates(c.t, [(Q[:, 0] - c.lo[0]) / c.d, (Q[:, 1] - c.lo[1]) / c.d], order=1, mode="nearest")
        t0 = t.copy()
        for _ in range(5):
            v = c.b.f(O + D * t[:, None]); g = (c.b.f(O + D * (t + 1e-3)[:, None]) - v) / 1e-3
            g = np.where(np.abs(g) < 0.12, np.sign(g + 1e-9) * 0.12, g)
            t = np.clip(t - np.clip(v / g, -0.012, 0.012), t0 - 0.05, t0 + 0.05)
        P = O + D * t[:, None]
        if not normals: return P
        N = c.b.normal(P)
        if lift < -0.022: return P + c.b.normal(P, 1.3 * abs(lift)) * lift, N  # deep offsets follow a smoothed surface or they fold over at tight edges
        return P + N * lift, N

class Wrap(Chart):
    """nose, sides and tail: rays fan out of a line along the middle of the car, so one flat map covers all of it"""
    enter = False; span = (0.15, 2.2)
    def __init__(c, b, d=0.014):
        q = b.R * np.pi / 2; c.qa, c.qb = b.xa - q, b.xb + q
        c.b = b; super().__init__(b, (c.qa - 0.12, -b.R * 0.62), (c.qb + 0.12, b.R * 1.22), d)
    def ray(c, Q):
        b = c.b; a, v = Q[:, 0], Q[:, 1]; ph = np.where(a < b.xa, (b.xa - a) / b.R, np.where(a > b.xb, (a - b.xb) / b.R, 0)); sg_ = np.where(a < b.xa, -1, 1)
        e = v / b.R; ce = np.cos(e)
        O = np.stack([np.clip(a, b.xa, b.xb), np.zeros_like(a), np.full_like(a, b.z0)], 1)
        return O, np.stack([sg_ * np.sin(ph) * ce, np.cos(ph) * ce, np.sin(e)], 1)
    def inv(c, P):
        b = c.b; x, y, z = P[:, 0], P[:, 1], P[:, 2]
        dx = np.where(x < b.xa, b.xa - x, np.where(x > b.xb, x - b.xb, 0)); ph = np.arctan2(dx, y)
        a = np.where(x < b.xa, b.xa - b.R * ph, np.where(x > b.xb, b.xb + b.R * ph, x))
        return np.stack([a, b.R * np.arctan2(z - b.z0, np.hypot(dx, y))], 1)

class Top(Chart):
    """hood, glass, roof, boot: seen from straight above"""
    enter = True; span = (0.0, 1.95)
    def __init__(c, b, d=0.014):
        c.b = b; super().__init__(b, (b.x0 - 0.02, -0.12), (b.x1 + 0.02, 1.05), d)
    def ray(c, Q):
        return np.stack([Q[:, 0], Q[:, 1], np.full(len(Q), 2.0)], 1), np.tile([0, 0, -1.0], (len(Q), 1))
    def inv(c, P): return P[:, :2].copy()

# ------------------------------------------------------------------ meshes (numpy) : dict(v, f, n)
def join(ms):
    ms = [m for m in ms if m is not None and len(m["v"])]; v, n, f, k = [], [], [], 0
    for m in ms:
        v.append(m["v"]); n.append(m["n"] if m.get("n") is not None else np.zeros_like(m["v"])); f += [tuple(i + k for i in q) for q in m["f"]]; k += len(m["v"])
    return dict(v=np.vstack(v), f=f, n=np.vstack(n)) if ms else None

def polys(g):
    if g.is_empty: return []
    if isinstance(g, sg.Polygon): return [g]
    return [p for q in g.geoms for p in polys(q)] if hasattr(g, "geoms") else []

def fill(poly, h, inner=()):
    """grid quads inside, constrained triangles along the edge. returns points, faces, boundary loops.
    inner: distances from the edge where extra clean rings are laid, so a bevel has its own edge loops"""
    rings = []
    for r in [poly.exterior] + list(poly.interiors):
        P = resample(np.array(r.coords), h, closed=True, keep=25)
        if len(P) >= 3: rings.append(P)
    x0, y0, x1, y1 = poly.bounds; nx, ny = int((x1 - x0) / h) + 2, int((y1 - y0) / h) + 2
    gx = x0 - h * 0.37 + h * np.arange(nx + 1); gy = y0 - h * 0.41 + h * np.arange(ny + 1)
    GX, GY = np.meshgrid(gx, gy, indexing="ij")
    rp = sg.Polygon(rings[0], rings[1:])
    if not rp.is_valid: rp = poly
    core = rp.buffer(-h * 0.45 - (max(inner) if len(inner) else 0))
    ins = shapely.contains_xy(core, GX.ravel(), GY.ravel()).reshape(GX.shape) if not core.is_empty else np.zeros(GX.shape, bool)
    cell = ins[:-1, :-1] & ins[1:, :-1] & ins[1:, 1:] & ins[:-1, 1:]
    use = np.zeros(GX.shape, bool)
    for a in (0, 1):
        for b in (0, 1): use[a:a + cell.shape[0], b:b + cell.shape[1]] |= cell
    gid = -np.ones(GX.shape, int); nb = sum(len(r) for r in rings)
    pts = [np.vstack(rings)]; loops = []; seg = []; k = 0
    for r in rings:
        i = np.arange(k, k + len(r)); loops.append(i); seg.append(np.stack([i, np.roll(i, -1)], 1)); k += len(r)
    extra = ins & ~use  # loose grid points still help the edge band
    gid[use] = nb + np.arange(use.sum()); pts.append(np.stack([GX[use], GY[use]], 1)); m = nb + use.sum()
    if extra.any(): pts.append(np.stack([GX[extra], GY[extra]], 1))
    V = np.vstack(pts); faces = []
    ci, cj = np.where(cell)
    quads = np.stack([gid[ci, cj], gid[ci + 1, cj], gid[ci + 1, cj + 1], gid[ci, cj + 1]], 1)
    pad = np.pad(cell, 1); I, J = ci + 1, cj + 1
    for (di, dj), (a, b) in {(0, -1): (0, 1), (1, 0): (1, 2), (0, 1): (2, 3), (-1, 0): (3, 0)}.items():
        e = ~pad[I + di, J + dj]; seg.append(quads[e][:, [a, b]])
    from scipy.ndimage import label
    lab, nl = label(cell); holes = []
    for l in range(1, nl + 1):
        w = np.argwhere(lab == l)[0]; holes.append([gx[w[0]] + h / 2, gy[w[1]] + h / 2])
    for r in poly.interiors:
        p = sg.Polygon(r).representative_point(); holes.append([p.x, p.y])
    if len(inner):
        ev, es, k = [], [], len(V)
        for d in inner:
            for q in polys(rp.buffer(-d)):
                for r in [q.exterior] + list(q.interiors):
                    R = resample(np.array(r.coords), h, closed=True, keep=25)
                    if len(R) < 3: continue
                    i = np.arange(k, k + len(R)); es.append(np.stack([i, np.roll(i, -1)], 1)); ev.append(R); k += len(R)
        if ev: V = np.vstack([V] + ev); seg += es
    data = dict(vertices=V, segments=np.vstack(seg))
    if holes: data["holes"] = np.array(holes)
    t = tri.triangulate(data, "pQ")
    if len(t["vertices"]) != len(V):  # crossings added points: accept them
        V = t["vertices"]
    return V, [tuple(q) for q in quads] + [tuple(q) for q in t["triangles"]], loops

def smooth_normals(P, N):
    """normals of a low-order surface fitted through the points: window glass is bent in one sweep, so its reflections must be too"""
    ax = 1 if abs(N[:, 1]).mean() > abs(N[:, 2]).mean() else 2; o = 3 - ax; c = P.mean(0); s = np.ptp(P[:, 0]) + 1e-9; a = (P[:, 0] - c[0]) / s; q = P[:, o] / s if o == 1 else (P[:, o] - c[o]) / s
    pw = [(i, j) for i in range(4 if o == 1 else 3) for j in (range(0, 3, 2) if o == 1 else range(3)) if i + j <= (4 if o == 1 else 2)]; A = np.stack([a ** i * q ** j for i, j in pw], 1); w = np.linalg.lstsq(A, P[:, ax], rcond=None)[0]
    da = sum(v * i * a ** max(i - 1, 0) * q ** j for v, (i, j) in zip(w, pw) if i) / s; dq = sum(v * j * a ** i * q ** max(j - 1, 0) for v, (i, j) in zip(w, pw) if j) / s
    M = np.zeros_like(P); M[:, ax] = 1; M[:, 0] = -da; M[:, o] = -dq; M /= np.linalg.norm(M, axis=1)[:, None]; return M * np.sign((M * N).sum(1).mean())

def panel(chart, poly, h=0.012, lift=0.0, edge=0.014, rnd=0.0012, axis_tol=2e-4, inner=(), ne=None, fit=False):
    """a sheet of the body surface with a rolled edge folded inwards, so shut lines are real gaps"""
    out = []
    for p in polys(poly):
        if p.area < h * h * 0.5: continue
        Q, F, loops = fill(p, h, inner)
        P, N = chart(Q, lift=lift)
        if fit: N = smooth_normals(P, N)
        elif ne: N = chart.b.normal(P, ne)  # wider sampling: calmer reflections on glass and big panels
        c = np.cross(P[[f[1] for f in F]] - P[[f[0] for f in F]], P[[f[2] for f in F]] - P[[f[0] for f in F]])
        if (c * N[[f[0] for f in F]]).sum() < 0: F = [f[::-1] for f in F]
        v, n, f = [P], [N], list(F); k = len(P)
        if edge:
            d = set()
            for q in F:
                for a, b in zip(q, q[1:] + q[:1]): d.add((a, b))
            for L in loops:
                if (L[0], L[1]) not in d and (L[1], L[0]) in d: L = L[::-1]
                p0 = P[L]; t = np.roll(p0, -1, 0) - np.roll(p0, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
                o = np.cross(t, N[L]); o /= np.linalg.norm(o, axis=1)[:, None] + 1e-12
                mid = np.abs(p0[:, 1]) < axis_tol
                o[mid, 1] = 0
                r1 = p0 + o * rnd - N[L] * rnd; r2 = r1 - N[L] * edge; m = len(L)
                r1[mid, 1] = 0; r2[mid, 1] = 0
                v += [r1, r2]; e1 = N[L] + o; n += [e1 / np.linalg.norm(e1, axis=1)[:, None], o]
                for i in range(m):
                    j = (i + 1) % m
                    if mid[i] and mid[j]: continue
                    f.append((L[i], k + i, k + j, L[j])); f.append((k + i, k + m + i, k + m + j, k + j))
                k += 2 * m
        out.append(dict(v=np.vstack(v), f=[tuple(int(i) for i in q) for q in f], n=np.vstack(n)))
    return join(out)

def curve_normals(b, P): return b.normal(P)

def smooth_curve(P, step, closed=False, sig=0.0):
    Q = resample(P, step, closed)
    if sig:
        Q = gaussian_filter1d(Q, sig, axis=0, mode="wrap" if closed else "nearest")
    return Q

def frames(P, N, closed):
    T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    N = N - (N * T).sum(1)[:, None] * T; N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    return T, N, np.cross(T, N)

def sweep(P, N, prof, closed=False, caps=True, scale=None, pclosed=True):
    """profile [(side, up)] carried along P with up = N. scale: per-point (side, up) multipliers"""
    T, N, S = frames(np.asarray(P, float), np.asarray(N, float), closed); prof = np.asarray(prof, float); m, k = len(P), len(prof)
    sc = np.ones((m, 2)) if scale is None else (np.asarray(scale, float) if np.ndim(scale) == 2 else np.repeat(np.asarray(scale, float)[:, None], 2, 1))
    V = P[:, None] + S[:, None] * (prof[None, :, 0] * sc[:, None, 0])[..., None] + N[:, None] * (prof[None, :, 1] * sc[:, None, 1])[..., None]
    f = []
    for i in range(m if closed else m - 1):
        a, b = i * k, ((i + 1) % m) * k
        for j in range(k if pclosed else k - 1):
            q = (j + 1) % k; f.append((a + j, a + q, b + q, b + j))
    if caps and not closed and pclosed: f += [tuple(range(k))[::-1], tuple(range((m - 1) * k, m * k))]
    return dict(v=V.reshape(-1, 3), f=f, n=None)

def circle(r, n=12, ry=None): 
    a = np.arange(n) * 2 * np.pi / n; return np.stack([np.cos(a) * r, np.sin(a) * (r if ry is None else ry)], 1)
def rrect(w, h, r, n=4):
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for a in np.radians(np.linspace(a0, a0 + 90, n)): out.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    return np.array(out)

def ribbon(chart, P3, w):
    """a line on the body turned into a strip of constant real width, in chart coordinates"""
    N = chart.b.normal(P3); T, N, S = frames(P3, N, False)
    L, R = chart.inv(P3 + S * w / 2), chart.inv(P3 - S * w / 2); C = chart.inv(P3)
    q = [sg.Polygon([L[i], L[i + 1], R[i + 1], R[i]]) for i in range(len(P3) - 1)]
    q = [a if a.is_valid else a.buffer(0) for a in q]
    r = np.minimum(np.linalg.norm(L - C, axis=1), np.linalg.norm(R - C, axis=1))
    return shapely.union_all(q + [sg.Point(c).buffer(max(x, 1e-4), 6) for c, x in zip(C, r)])

# ------------------------------------------------------------------ cameras
class Cam:
    """pinhole camera in picture pixels: p = (px, py, pz, yaw, pitch, roll, focal px)"""
    def __init__(c, p, size): c.p = np.asarray(p, float); c.size = size; c.R = c.rot(c.p)
    @staticmethod
    def rot(p):
        y, t, r = p[3:6]; f = np.array([np.cos(t) * np.cos(y), np.cos(t) * np.sin(y), np.sin(t)])
        rt = np.cross(f, [0, 0, 1.0]); rt /= np.linalg.norm(rt); up = np.cross(rt, f)
        return np.stack([rt * np.cos(r) + up * np.sin(r), up * np.cos(r) - rt * np.sin(r), f])
    def project(c, P):
        q = (np.atleast_2d(P) - c.p[:3]) @ c.R.T; return np.stack([c.size[0] / 2 + c.p[6] * q[:, 0] / q[:, 2], c.size[1] / 2 - c.p[6] * q[:, 1] / q[:, 2]], 1)
    def rays(c, C):
        C = np.atleast_2d(C); d = np.stack([(C[:, 0] - c.size[0] / 2) / c.p[6], -(C[:, 1] - c.size[1] / 2) / c.p[6], np.ones(len(C))], 1) @ c.R
        return c.p[:3], d / np.linalg.norm(d, axis=1)[:, None]
    @staticmethod
    def solve(P3, uv, guess, size, fprior=None):
        from scipy.optimize import least_squares
        P3, uv = np.asarray(P3, float), np.asarray(uv, float)
        def e(p):
            r = (Cam(p, size).project(P3) - uv).ravel(); r = np.r_[r, p[5] * 200]
            return np.r_[r, (p[6] - fprior) * 0.02] if fprior else r
        best = min((least_squares(e, np.asarray(g, float), x_scale=[1, 1, 1, .1, .1, .1, 300], loss="soft_l1", f_scale=4) for g in guess), key=lambda s: s.cost)
        return Cam(best.x, size), e(best.x)[:len(P3) * 2].reshape(-1, 2)
