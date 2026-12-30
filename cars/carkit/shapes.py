"""loose parts that are not cut out of the body: lathes, rounded blocks, reliefs, wheels, seats, chassis"""
import numpy as np, shapely, shapely.geometry as sg
from .core import panel, sweep, circle, rrect, join, polys, resample, crv, sstep

def lathe(prof, n=96, closed=False, axis="y", phase=0):
    """prof = [(along axis, radius)]"""
    p = np.asarray(prof, float); a = phase + np.arange(n) * 2 * np.pi / n; k = len(p)
    V = np.stack([np.outer(np.cos(a), p[:, 1]), np.tile(p[:, 0], (n, 1)), np.outer(np.sin(a), p[:, 1])], -1).reshape(-1, 3)
    f = [(i * k + j, i * k + (j + 1) % k, ((i + 1) % n) * k + (j + 1) % k, ((i + 1) % n) * k + j) for i in range(n) for j in range(k if closed else k - 1)]
    if axis == "x": V = V[:, [1, 0, 2]] * [1, -1, 1]
    if axis == "z": V = V[:, [0, 2, 1]] * [1, -1, 1]
    return dict(v=V, f=f, n=None)

def move(m, d=(0, 0, 0), rot=None, s=1.0):
    v = m["v"] * s; n = m.get("n")
    if rot is not None:
        v = v @ np.asarray(rot).T; n = None if n is None else n @ np.asarray(rot).T
    return dict(v=v + np.asarray(d, float), f=m["f"], n=n)

def rot(axis, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return np.array({"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis])

def face_to(d, up=(0, 0, 1)):
    """rotation that turns +y into direction d"""
    y = np.asarray(d, float); y = y / np.linalg.norm(y); x = np.cross(y, up); x /= np.linalg.norm(x); z = np.cross(x, y); return np.stack([x, y, z], 1)

def flip(m, ax=1):
    s = np.ones(3); s[ax] = -1; n = m.get("n")
    return dict(v=m["v"] * s, f=[q[::-1] for q in m["f"]], n=None if n is None else n * s)

def blob(size, e=(0.35, 0.35), n=(28, 18), warp=None):
    """superellipsoid block: e -> 0 is a box, 1 is an ellipsoid. warp(P) may bend it"""
    a = np.linspace(-np.pi, np.pi, n[0], endpoint=False); b = np.linspace(-np.pi / 2, np.pi / 2, n[1] + 1)[1:-1]
    p = lambda w, m: np.sign(w) * np.abs(w) ** m
    A, B = np.meshgrid(a, b); s = np.asarray(size, float) / 2
    V = np.stack([s[0] * p(np.cos(B), e[1]) * p(np.cos(A), e[0]), s[1] * p(np.cos(B), e[1]) * p(np.sin(A), e[0]), s[2] * p(np.sin(B), e[1])], -1).reshape(-1, 3)
    V = np.vstack([V, [0, 0, -s[2]], [0, 0, s[2]]]); k = n[0]; r = len(b); f = []
    for j in range(r - 1): f += [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for i in range(k)]
    f += [(len(V) - 2, (i + 1) % k, i) for i in range(k)] + [(len(V) - 1, (r - 1) * k + i, (r - 1) * k + (i + 1) % k) for i in range(k)]
    if warp is not None: V = warp(V)
    return dict(v=V, f=f, n=None)

def tube(P, r, n=14, closed=False, ry=None):
    P = np.asarray(P, float); T = np.gradient(P, axis=0); up = np.zeros_like(P); up[:, 2] = 1
    vert = np.abs(T[:, 2]) / (np.linalg.norm(T, axis=1) + 1e-9) > 0.9; up[vert] = [0, 1, 0]
    return sweep(P, up, circle(r, n, ry), closed=closed)

def pipe(text3, r, step=0.03, **k):
    """smooth pipe through 'x,y,z' points in metres"""
    from .core import _cr
    Q = np.array([[float(c) for c in t.split(",")] for t in text3.split()]); return tube(resample(_cr(Q, False, 12), step, keep=179), r, **k)

# ------------------------------------------------------------------ relief: a flat outline given a rounded, sculpted face
class Relief:
    """chart for panel(): outline in (x, z), face height along +y from height(x, z) minus a bevel that rounds every edge"""
    def __init__(c, poly, height, bevel=0.008, soft=1.0, rim=None):
        c.edge = shapely.union_all([q.boundary for q in polys(poly)]); c.h, c.bv, c.soft = height, bevel, soft
        c.b = c; shapely.prepare(c.edge)
    def y(c, Q):
        d = shapely.distance(c.edge, shapely.points(Q)); t = 1 - np.clip(d / c.bv, 0, 1)
        return c.h(Q[:, 0], Q[:, 1]) - c.bv * c.soft * (1 - np.sqrt(np.maximum(1 - t * t * 0.94, 0)))
    def __call__(c, Q, normals=True, lift=0.0):
        Q = np.asarray(Q, float); e = 8e-4; y = c.y(Q); gx = (c.y(Q + [e, 0]) - c.y(Q - [e, 0])) / (2 * e); gz = (c.y(Q + [0, e]) - c.y(Q - [0, e])) / (2 * e)
        N = np.stack([-gx, np.ones(len(Q)), -gz], 1); N /= np.linalg.norm(N, axis=1)[:, None]
        return np.stack([Q[:, 0], y + lift, Q[:, 1]], 1), N
def relief(poly, height, bevel=0.008, thick=0.03, h=0.006, soft=1.0):
    """walls go straight back along -y, so spokes have real depth"""
    m = panel(Relief(poly, height, bevel, soft), poly, h=h, edge=0.0005, rnd=0.0, axis_tol=-1, inner=[bevel * q for q in (.12, .35, .65, 1.0)])
    v = m["v"]; k = np.where(np.abs(m["n"][:, 1]) < 0.75)[0]
    # last ring of every loop is the wall foot: push it back
    foot = _feet(m); v[foot, 1] -= thick; m["n"][foot, 1] = 0; m["n"][foot] /= np.linalg.norm(m["n"][foot], axis=1)[:, None] + 1e-9
    return m
def _feet(m):
    e = {}
    for q in m["f"]:
        for a, b in zip(q, q[1:] + q[:1]): e[(a, b)] = 1
    return np.array(sorted({a for (a, b) in e if (b, a) not in e} | {b for (a, b) in e if (b, a) not in e}))

# ------------------------------------------------------------------ wheels: axis y, +y is the outside
def rotp(P, a): c, s = np.cos(a), np.sin(a); P = np.asarray(P); return np.stack([P[:, 0] * c - P[:, 1] * s, P[:, 0] * s + P[:, 1] * c], 1)
def polar(pts): return np.array([(r * np.cos(np.radians(a)), r * np.sin(np.radians(a))) for r, a in pts])

def tyre(R, Rr, w, pitches=64):
    p = [(-w * .41, Rr + .002), (-w * .455, Rr + .010), (-w * .495, Rr + (R - Rr) * .35), (-w * .5, Rr + (R - Rr) * .55), (-w * .485, R - .022), (-w * .455, R - .009), (-w * .42, R - .0035)]
    g = []; edges = (-.29, -.10, .10, .29)
    for e in edges: g += [(w * e - .0055, R - .0004), (w * e - .0045, R - .008), (w * e + .0045, R - .008), (w * e + .0055, R - .0004)]
    prof = np.array(p + g + [(-a, r) for a, r in p[::-1]])
    side = np.abs(prof[:, 0]) / w; angs, dep = [], []
    for i in range(pitches):
        a = 2 * np.pi * i / pitches; s = 2 * np.pi / pitches; angs += [a, a + s * .02, a + s * .13, a + s * .15, a + s * .55]; dep += [0, 1, 1, 0, 0]
    n, k = len(angs), len(prof); V = np.zeros((n, k, 3)); lat = ((side > .30) & (side < .47) & (prof[:, 1] > R - .03)).astype(float)  # shoulder only, never the bead
    for i, (a, d) in enumerate(zip(angs, dep)):
        skew = prof[:, 0] * 0.9 * np.sign(prof[:, 0]); r = prof[:, 1] - d * lat * .006; b = a + skew * .35
        V[i] = np.stack([np.cos(b) * r, prof[:, 0], np.sin(b) * r], 1)
    f = [(i * k + j, i * k + j + 1, ((i + 1) % n) * k + j + 1, ((i + 1) % n) * k + j) for i in range(n) for j in range(k - 1)]
    ribs = [lathe([(s * (w * .487 + o), Rr + (R - Rr) * q - .002), (s * (w * .487 + o + .0016), Rr + (R - Rr) * q), (s * (w * .487 + o), Rr + (R - Rr) * q + .002)], 120) for s in (1, -1) for q, o in ((.30, .0035), (.72, .005))]
    return dict(v=V.reshape(-1, 3), f=f, n=None), join([dict(v=r["v"], f=r["f"], n=np.zeros_like(r["v"])) for r in ribs])

def rim_barrel(Rr, w, lip=0.012, face=0.0):
    o = w / 2 * .86
    return lathe([(-o, Rr + .012), (-o - .004, Rr + .004), (-o + .012, Rr - .010), (-o + .05, Rr - .03), (o - .05, Rr - .022), (o - .018, Rr - lip - .004), (o - .003, Rr - lip), (o + .003, Rr - lip + .003), (o + .005, Rr + .004), (o + .003, Rr + .011), (o - .004, Rr + .012), (o - .012, Rr + .004), (o - .04, Rr - .012), (-o + .05, Rr - .02), (-o + .01, Rr + .002)], 144, closed=True)

def spokes(style, Ro):
    """outline(s) of the wheel face in metres. returns face polygon, extra dark layer polygon or None"""
    ring = sg.Point(0, 0).buffer(Ro, 64).difference(sg.Point(0, 0).buffer(Ro - .016, 64)); U = shapely.union_all; ex = None
    P = lambda pts, a: sg.Polygon(rotp(crv(pts), a))
    if style == "six":  # one clean blade every 60 degrees, waisted in the middle
        s = lambda a: P(np.array([(.03, .040), (.07, .030), (.12, .0225), (.18, .0205), (Ro - .035, .0245), (Ro - .012, .040), (Ro - .004, .060), (Ro - .004, -.060), (Ro - .012, -.040), (Ro - .035, -.0245), (.18, -.0205), (.12, -.0225), (.07, -.030), (.03, -.040)]), a)
        f = U([s(np.pi / 3 * i) for i in range(6)] + [ring, sg.Point(0, 0).buffer(.082, 48)]); f = f.buffer(-.008).buffer(.008).buffer(.010).buffer(-.010)
    elif style == "double":  # five parallel pairs, a slot between each pair that runs down to the nut
        pr = lambda a, s_: sg.Polygon(rotp([(.045, s_ * .0095), (Ro - .030, s_ * .0125), (Ro - .004, s_ * .012), (Ro - .004, s_ * .050), (Ro - .022, s_ * .040), (Ro - .05, s_ * .0365), (.045, s_ * .0325)], a))
        f = U([pr(np.pi / 2 + 2 * np.pi / 5 * i, s_) for i in range(5) for s_ in (1, -1)] + [ring, sg.Point(0, 0).buffer(.076, 48)]); f = f.buffer(.006).buffer(-.006).buffer(-.003).buffer(.003)
    elif style == "multi":  # twenty slim spokes
        s = lambda a: sg.Polygon(rotp([(.05, .0080), (.10, .0078), (Ro - .03, .0115), (Ro - .006, .019), (Ro - .006, -.019), (Ro - .03, -.0115), (.10, -.0078), (.05, -.0080)], a))
        f = U([s(np.pi * 2 / 20 * i) for i in range(20)] + [ring, sg.Point(0, 0).buffer(.070, 48)]); f = f.buffer(.004).buffer(-.004)
    elif style == "turbine":  # five wide blades with one radial edge, dark sloped pockets, windows near the hub
        R = Ro - .003; b = polar([(R * .19, 26), (R * .30, 14), (R * .52, 5), (R * .80, 1), (R, -1), (R, 6), (R, 13), (R, 19), (R * .93, 24), (R * .63, 27), (R * .30, 33), (R * .19, 42)])
        thin = sg.Point(0, 0).buffer(Ro, 64).difference(sg.Point(0, 0).buffer(Ro - .008, 64))
        f = U([sg.Polygon(rotp(b, np.radians(90 + 72 * i))) for i in range(5)] + [thin]); f = f.buffer(.002).buffer(-.002)
        win = polar([(R * .25, 62), (R * .30, 48), (R * .55, 44), (R * .61, 41), (R * .60, 52), (R * .55, 64), (R * .30, 76)])
        ex = sg.Point(0, 0).buffer(Ro - .003, 96).difference(U([sg.Polygon(rotp(win, np.radians(90 + 72 * i))) for i in range(5)]).buffer(-.004).buffer(.004))
    return f, ex

def wheel(style, R, Rr, w, caliper=1, vents=48, spoke_h=0.0055):
    """list of (name, mesh, material key)"""
    o = w / 2 * .86; Ro = Rr - .007; out = []
    t, ribs = tyre(R, Rr, w); out += [("Tyre", t, "tyre"), ("TyreRibs", ribs, "tyre"), ("Barrel", rim_barrel(Rr, w), "rim_in" if style == "turbine" else "rim")]
    face, dark = spokes(style, Ro); r_ = lambda x, z: np.hypot(x, z)
    dish = {"six": lambda x, z: o - .004 - .020 * (1 - np.clip(r_(x, z) / Ro, 0, 1) ** 2.0) - .012 * np.exp(-(r_(x, z) / .05) ** 4),
            "double": lambda x, z: o - .004 - .030 * (1 - np.clip(r_(x, z) / Ro, 0, 1) ** 1.6),
            "multi": lambda x, z: o - .004 - .034 * (1 - np.clip(r_(x, z) / Ro, 0, 1) ** 1.8),
            "turbine": lambda x, z: o - .003 - .018 * (1 - np.clip(r_(x, z) / Ro, 0, 1) ** 1.6)}[style]
    bev = dict(six=.011, double=.0055, multi=.0062, turbine=.0022)[style]; soft = dict(six=.75, double=.8, multi=1.0, turbine=.8)[style]
    out.append(("Spokes", relief(face, dish, bev, dict(six=.045, double=.04, multi=.034, turbine=.016)[style], spoke_h, soft), "face" if dark is not None else "rim"))
    if dark is not None:
        def low(x, z):  # pockets fall away in a slope, like a fan
            a = (np.degrees(np.arctan2(z, x)) - 90 + 52) % 72; return dish(x, z) - .008 - .024 * np.clip(1 - a / 40, 0, 1)
        out.append(("Pockets", relief(dark, low, .004, .03, spoke_h), "rim_in"))
    hub = dish(np.array([.06]), np.array([0.]))[0]
    cap = {"six": .034, "double": .032, "multi": .030, "turbine": .036}[style]
    out.append(("Cap", lathe([(hub - .012, cap + .003), (hub + .002, cap + .002), (hub + .005, cap - .003), (hub + .0065, cap * .6), (hub + .007, 1e-4)], 48), "rim_in" if style == "turbine" else "rim"))
    nut, well = [], []
    for i in range(5):
        a = np.radians(90 + 72 * i + 0); c = (.0565 * np.cos(a), 0, .0565 * np.sin(a))
        nut.append(move(lathe([(hub - .012, .0098), (hub + .008, .0098), (hub + .012, .0075), (hub + .0125, .004), (hub + .010, .0035), (hub + .010, 1e-4)], 6, phase=a), c))
        well.append(move(lathe([(hub + .0012, .0165), (hub + .0016, .0150), (hub - .006, .0128), (hub - .012, .0125)], 28), c))
    out += [("Nuts", join([dict(v=m["v"], f=m["f"], n=np.zeros_like(m["v"])) for m in nut]), "steel"), ("NutWells", join([dict(v=m["v"], f=m["f"], n=np.zeros_like(m["v"])) for m in well]), "rim_in" if style == "turbine" else "rim")]
    out.append(("Valve", move(tube([(0, 0, 0), (0, .02, .003)], .004, 8), (Ro * .995 * np.cos(-1.45), o - .03, Ro * .98 * np.sin(-1.45))), "dark"))
    # brake: vented disc, bell, caliper toward the tail
    yd = -.018; Rd = min(Rr - .045, .182); d1 = lathe([(yd, .085), (yd, Rd), (yd - .009, Rd)], 120); d2 = lathe([(yd - .020, Rd), (yd - .029, Rd), (yd - .029, .085)], 120)
    va = [sweep(np.array([[.09 * np.cos(a), yd - .0145, .09 * np.sin(a)], [(Rd - .002) * np.cos(a + .25), yd - .0145, (Rd - .002) * np.sin(a + .25)]]), np.tile([0, 1., 0], (2, 1)), [(-.002, -.006), (.002, -.006), (.002, .006), (-.002, .006)]) for a in np.arange(vents) * 2 * np.pi / vents]
    z0 = lambda m: dict(v=m["v"], f=m["f"], n=np.zeros_like(m["v"]))
    out.append(("Disc", join([z0(d1), z0(d2)] + [z0(v) for v in va]), "disc"))
    out.append(("Bell", lathe([(yd - .02, .088), (yd + .012, .085), (yd + .020, .078), (yd + .021, .03)], 72), "bell"))
    arc = [(Rd - .062, a) for a in np.linspace(-34, 34, 12)] + [(Rd + .017, a) for a in np.linspace(38, -38, 14)]
    cp = sg.Polygon(polar(arc)).buffer(.008).buffer(-.005); rc = Rd - .02
    ch = lambda x, z: yd + .030 + .007 * np.cos(np.clip(np.arctan2(z, x) / np.radians(38), -1, 1) * np.pi * 1.0) ** 2 - .10 * (np.hypot(x, z) - rc) ** 2 * 60
    out.append(("Caliper", relief(cp, ch, .010, .085, .006), "caliper"))
    for i, ad in enumerate((-22, 22)):  # piston housings, bridge bolts and a bleed nipple
        c0 = (rc - .012) * np.array([np.cos(np.radians(ad)), np.sin(np.radians(ad))]); pk = sg.Point(*c0).buffer(.0185, 24); out.append((f"CaliperPiston{i}", relief(pk, lambda x, z, c0=c0: ch(x, z) + .0045 - 3.0 * ((x - c0[0]) ** 2 + (z - c0[1]) ** 2), .004, .012, .004), "caliper"))
        c1 = (rc + .020) * np.array([np.cos(np.radians(ad * .55)), np.sin(np.radians(ad * .55))]); y1 = float(ch(*c1)); out.append((f"BrakeBolt{i}", move(lathe([(-.004, .0062), (.004, .0062), (.0055, .0045), (.0055, .0026), (.003, .0024), (.003, 1e-4)], 12), (c1[0], y1, c1[1])), "steel_dark"))
    rb = sg.Polygon(polar([(rc - .034, a) for a in np.linspace(-11, 11, 5)] + [(rc - .020, a) for a in np.linspace(11, -11, 5)])).buffer(.002); out.append(("CaliperRib", relief(rb, lambda x, z: ch(x, z) + .003, .002, .01, .004), "caliper"))
    br = sg.Polygon(polar([(rc + .012, -9), (rc + .012, 9), (rc - .026, 9), (rc - .026, -9)])).buffer(.003); out.append(("CaliperBridge", relief(br, lambda x, z: ch(x, z) + .004, .003, .02, .006), "caliper"))
    out.append(("Backplate", lathe([(yd - .045, .02), (yd - .045, .15), (yd - .05, .152)], 60), "dark"))
    return out

# ------------------------------------------------------------------ interior
def seat(w=0.50, h=0.62, bench=False):
    """x = 0 at the hip, facing -x. returns mesh"""
    P = []; lean = rot("y", 20)
    def cushion(size, at, r=None, e=(.35, .45)): P.append(move(blob(size, e, (30, 18)), at, r))
    if bench:
        for y in (-.40, .40): cushion((.52, .52, .17), (-.20, y, .02)); cushion((.15, .52, .60), (.13, y, .33), lean); cushion((.09, .27, .17), (.27, y, .70), lean, (.5, .6))
        cushion((.48, .30, .15), (-.18, 0, .02)); cushion((.13, .30, .56), (.13, 0, .32), lean)
    else:
        cushion((.52, w * .66, .15), (-.20, 0, .02)); cushion((.12, w * .66, h), (.12, 0, .36), lean)
        for s in (1, -1): cushion((.50, w * .20, .19), (-.20, s * w * .40, .035)); cushion((.17, w * .20, h * .86), (.09, s * w * .41, .32), lean)
        cushion((.10, .27, .19), (.265, 0, .755), lean, (.5, .6))
        for s in (1, -1): P.append(tube([(.215, s * .055, .62), (.25, s * .055, .72)], .007, 8))
        cushion((.55, w * .85, .14), (-.16, 0, -.12), None, (.2, .3))
    return join([dict(v=m["v"], f=m["f"], n=np.zeros_like(m["v"])) for m in P])

def steering(R=0.18):
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False); ring = sweep(np.stack([np.zeros(48), np.cos(a) * R, np.sin(a) * R], 1), np.tile([1., 0, 0], (48, 1)), circle(.015, 12), closed=True)
    m = [ring, blob((.05, .17, .13), (.5, .6), (24, 12))] + [move(blob((.022, .13, .035), (.3, .3), (16, 8)), (0, y, z), rot("x", r)) for y, z, r in ((.115, 0, 0), (-.115, 0, 0))] + [move(blob((.022, .035, .12), (.3, .3), (16, 8)), (0, 0, -.11))]
    return join([dict(v=q["v"], f=q["f"], n=np.zeros_like(q["v"])) for q in m])
