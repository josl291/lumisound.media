"""assembles one car: traced curves in, named Blender objects out"""
import numpy as np, shapely, shapely.geometry as sg, time
from . import bl, shapes as sh, match
from .core import *

Z = lambda m: dict(v=m["v"], f=m["f"], n=np.zeros_like(m["v"]))  # let Blender smooth it by angle

class Kit:
    def __init__(k, m, mats, h=0.012):
        k.m, k.b, k.u, k.M, k.h = m, m.body, m.u, mats, h
        k.W, k.T = Wrap(m.body), Top(m.body); k.cf, k.ef, _ = match.solve(m, "F34"); k.cr, k.er, _ = match.solve(m, "R34")
        k.gw, k.gt = [], []; k.t0 = time.time(); k.root = m.__name__; k.cuts = []; k.count = 0
    # ---- traced curve -> points on the body
    def pts(k, view, text, closed=False, step=0.007):
        u, b = k.u, k.b
        if view == "3d": return resample(np.asarray(text, float), step, closed)
        c = crv(text, closed)
        if view == "side": P = b.from_side(np.stack([u.X(c[:, 0]), u.Z(c[:, 1])], 1))
        elif view == "top": P = b.from_top(np.stack([u.TX(c[:, 0]), u.TY(c[:, 1])], 1))
        elif view in ("front", "rear"): P = b.from_front(np.stack([u.TY(c[:, 0]), u.Z(c[:, 1])], 1), rear=view == "rear")  # half px, height px
        else: P = b.from_cam(k.cf if view == "f34" else k.cr, c)
        P = resample(P, 0.004, closed); 
        return P
    def poly(k, view, text, chart=None):
        """closed outline -> polygon in a chart, clipped to this half of the car"""
        chart = chart or k.W; P = k.pts(view, text, True); q = sg.Polygon(chart.inv(P))
        if not q.is_valid: q = q.buffer(0)
        return q.intersection(k.dom(chart))
    def dom(k, chart): return sg.box(k.W.qa, -.55, k.W.qb, 1.09) if chart is k.W else sg.box(k.b.x0 - 1, 0, k.b.x1 + 1, 2)
    def half(k, view, text, step=0.007):
        """trace that ends exactly on the centre line, for trim that is mirrored"""
        P = k.pts(view, text) if isinstance(view, str) else view; q = P[:, 1] >= 0; i = np.where(q)[0]; P = P[i[0]:i[-1] + 1].copy()
        for e in (0, -1):
            if P[e, 1] < .03: P[e, 1] = 0
        return P
    def gap(k, view, text, w=0.006, chart=None):
        P = resample(k.pts(view, text), 0.008)
        if chart == "both":  # a line that crosses the shoulder is cut in both charts, each where it faces that chart
            nz = k.b.normal(P)[:, 2]
            for c, q, g in ((k.W, nz < .88, k.gw), (k.T, nz > .50, k.gt)):
                for r in np.split(np.arange(len(P)), np.where(np.diff(q.astype(int)))[0] + 1):
                    if q[r[0]] and len(r) > 3: g.append(ribbon(c, P[r], w + .0024))
            return P
        (k.gt if chart is k.T else k.gw).append(ribbon(chart or k.W, P, w + .0024)); return P
    # ---- objects
    def add(k, name, m, mat, both=True, where=None, **kw):
        if m is None: return None
        k.count += len(m["v"]) * (2 if both else 1)
        return bl.obj(f"{name}", m, k.M[mat], bl.coll(where or "Body", bl.coll(k.m.TITLE)), both=both, **kw)
    def skin(k, name, poly, mat, chart=None, lift=0.0, edge=0.014, h=None, where=None, **kw):
        return k.add(name, panel(chart or k.W, poly, h or k.h, lift, edge, **kw), mat, where=where)
    def split(k, poly, names, mat, chart=None, edge=0.014, minarea=4e-4, h=None):
        """cut a region along its shut lines; names = {part name: point inside it in chart coordinates}"""
        chart = chart or k.W; g = k.gw if chart is k.W else k.gt; h = h or getattr(k.m, "PAINT_H", .008)  # fine enough for the narrow arch lips
        parts = polys(poly.difference(shapely.union_all(g)) if g else poly); left = []
        got = {n: [] for n in names}
        for p in parts:
            if p.area < minarea: continue
            d = {n: p.distance(sg.Point(q)) for n, q in names.items()}; n = min(d, key=d.get); got[n].append(p)
        for n, q in got.items():
            if q: k.skin(n, shapely.union_all(q), mat(n) if callable(mat) else mat, chart, edge=edge, h=h)
        return got
    def over(k, view, text):
        """a traced outline as seen from above, to cut it out of the top panels where it climbs over the shoulder"""
        P = resample(k.pts(view, text), .006, closed=True, keep=60); return sg.Polygon(k.T.inv(P)).buffer(0)
    def at(k, view, x, y):
        P = k.pts(view, [(x, y), (x + .01, y)])[:1]; return k.W.inv(P)[0]
    # ---- trim and holes
    def bead(k, name, P, w, h, mat, closed=False, lift=0.0, where=None, prof=None, step=0.012, scale=None, both=True, shift=0.0):
        """strip carried along a line on the body: half-round section w wide, h proud"""
        P = resample(P, step, closed, keep=60); N = k.b.normal(P)
        if prof is None: a = np.linspace(0, np.pi, 7); prof = np.vstack([np.stack([np.cos(a) * w / 2 + shift, np.sin(a) * h + lift], 1), [[-w / 2 + shift, lift - .006], [w / 2 + shift, lift - .006]]])
        return k.add(name, Z(sweep(P, N, prof, closed, scale=scale)), mat, where=where or "Trim", both=both)
    def rings(k, poly, chart=None):
        c = chart or k.W; out = []
        for p in polys(poly):
            for r in [p.exterior] + list(p.interiors): out.append(c(resample(np.array(r.coords), 0.006, True, 25), normals=False))
        return out
    def well(k, name, poly, depth, mat, chart=None, floor=None, h=0.02, where="Body", top=0.004, taper=0.0):
        """walls straight down from an opening, and a floor"""
        c = chart or k.W; out = []
        for p in polys(poly):
            for r in [p.exterior] + list(p.interiors):
                Q = resample(np.array(r.coords), 0.01, True, 25); P, N = c(Q); m = len(P); on = np.abs(P[:, 1]) < 2e-4
                T = np.roll(P, -1, 0) - np.roll(P, 1, 0); O = np.cross(T, N); O /= np.linalg.norm(O, axis=1)[:, None] + 1e-9
                if sg.LinearRing(Q).is_ccw != (r is p.exterior): O = -O
                sgn = -1.0 if (p.contains(sg.Point(c.inv(P[:1] + O[:1] * .004)[0]))) else 1.0; O = O * sgn; O[on, 1] = 0
                f = [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m) if not (on[i] and on[(i + 1) % m])]
                out.append(dict(v=np.vstack([P - N * top, P - k.b.normal(P, 1.3 * depth) * depth - O * taper]), f=f, n=np.vstack([-O, -O])))
        if out: k.add(name + "_wall", join(out), mat, where=where)
        k.skin(name + "_floor", poly, floor or mat, c, lift=-depth, edge=0, h=h, where=where)
    def mesh(k, name, poly, cell, wire, mat, lift=-0.012, depth=0.012, chart=None, kind="hex", aspect=1.0, where="Trim"):
        """grille: the region with its cells cut out, so every wire is solid"""
        c = chart or k.W; x0, y0, x1, y1 = poly.bounds; H = []; R = cell / 2; rot_ = 0
        if kind == "hex":
            dx, dy = cell * 1.5 * aspect * .577 * 1, cell * .5; r = cell * .577
            for i in range(int((x1 - x0) / dx) + 3):
                for j in range(int((y1 - y0) / (2 * dy)) + 3):
                    cx, cy = c_x0(c, x0, dx) + i * dx, y0 - dy + j * 2 * dy + (dy if i % 2 else 0); a = np.radians(np.arange(0, 360, 60)); H.append(sg.Polygon(np.stack([cx + np.cos(a) * r * aspect, cy + np.sin(a) * r], 1)).buffer(-wire / 2, join_style=2).buffer(-.0015).buffer(.0015))
        elif kind == "bars":  # level slats
            for j in range(int((y1 - y0) / cell) + 2): H.append(sg.box(x0 - 1, y0 + j * cell + wire / 2, x1 + 1, y0 + (j + 1) * cell - wire / 2))
        elif kind == "square":
            for i in range(int((x1 - x0) / (cell * aspect)) + 2):
                for j in range(int((y1 - y0) / cell) + 2): H.append(sg.box(c_x0(c, x0, cell * aspect) + i * cell * aspect + wire / 2, y0 + j * cell + wire / 2, c_x0(c, x0, cell * aspect) + (i + 1) * cell * aspect - wire / 2, y0 + (j + 1) * cell - wire / 2).buffer(-.001).buffer(.001))
        g = poly.difference(shapely.union_all(H)); return k.skin(name, g, mat, c, lift=lift, edge=depth, h=max(wire * .9, .004), where=where, rnd=.0008)
    def lamp(k, name, P0, d, r, mats=("chrome", "glow_soft", "dark"), ring=None, square=0):
        """projector: bright bezel, dark bowl, glass eye. P0 centre on the lens, d the way it looks"""
        R = sh.face_to(d); rr = r
        def pr(prof, n=40):
            m = sh.lathe(prof, n)
            if square:
                a = np.arctan2(m["v"][:, 2], m["v"][:, 0]); q = (np.abs(np.cos(a)) ** square + np.abs(np.sin(a)) ** square) ** (-1 / square); m["v"][:, [0, 2]] *= q[:, None]
            return Z(sh.move(m, P0, R))
        k.add(name + "_bezel", pr([(-.05, rr * .95), (-.002, rr * .99), (.001, rr * 1.02), (.001, rr * 1.06), (-.003, rr * 1.10), (-.05, rr * 1.12)]), mats[0], where="Lamps")
        k.add(name + "_bowl", pr([(-.004, rr * .97), (-.020, rr * .90), (-.040, rr * .80), (-.045, 1e-4)]), mats[2], where="Lamps")
        square = 0; a = np.linspace(0, np.pi / 2, 14); k.add(name + "_eye", pr([(-.042 + rr * .85 * np.sin(t), max(rr * .80 * np.cos(t), 1e-4)) for t in a]), "eye", where="Lamps")
        k.add(name + "_eyering", pr([(-.04, rr * .90), (-.026, rr * .90), (-.024, rr * .87), (-.026, rr * .82), (-.04, rr * .82)]), "reflector", where="Lamps")
        if ring: k.add(name + "_ring", pr([(-.008, rr * .985), (-.004, rr * .98), (-.004, rr * .93), (-.008, rr * .92)]), ring, where="Lamps")
    def bar(k, name, P, w, h, mat, lift, where="Lamps", closed=False, taper=None, step=0.006):
        """light guide: flat rounded bar under the lens"""
        P = resample(P, step, closed, keep=60); N = k.b.normal(P)
        if mat in ("glow", "glow_red"): k.add(name + "_core", Z(sweep(P, N, rrect(w * .42, .002, .0008, 2) + [0, lift + h / 2 + .0012], closed, scale=taper)), "glow_core" if mat == "glow_red" else "glow", where=where); mat = "glow_edge" if mat == "glow" else mat
        return k.add(name, Z(sweep(P, N, rrect(w, h, min(w, h) * .35, 3) + [0, lift], closed, scale=taper)), mat, where=where)
    def cam_dir(k, P):
        return k.b.normal(P)
    def wheels(k, style, w=0.24, rim=0.77, caliper="caliper", w_rear=None):
        W = k.m.WHEELS; R = W["r"]
        for a, px in enumerate(W["x"]):
            ww = (w_rear or w) if a else w; parts = sh.wheel(style, R, R * rim, ww); hold = bl.coll("Wheels", bl.coll(k.m.TITLE))
            for s, side in ((-1, "L"), (1, "R")):
                y = W["face"] - ww / 2 * .86 - .012
                for nm, m, key in parts:
                    q = sh.flip(m) if s < 0 else m
                    if nm.startswith("Caliper"): key = caliper
                    o = bl.obj(f"{'FR'[a]}{side}_{nm}", q, k.M[key], hold, angle=30); o.location = (float(k.u.X(px)), s * y, R); k.count += len(q["v"])

def c_x0(c, x0, dx):
    """keep a pattern symmetric about the car's centre line"""
    if hasattr(c, "qa"):
        e = c.qa if x0 < 0 else c.qb; return e + np.floor((x0 - e) / dx) * dx if x0 >= e else e - np.ceil((e - x0) / dx) * dx
    return x0
