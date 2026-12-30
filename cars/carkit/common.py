"""parts every car needs, fitted to its own body"""
import numpy as np, shapely, shapely.geometry as sg
from . import shapes as sh, bl
from .core import *
from .kit import Z

def outline(k, step=0.02):
    b = k.b; i = np.unique(np.linspace(0, len(b.C) - 1, int(b.L / step)).astype(int)); C = b.C[i]
    T = np.gradient(b.C, axis=0)[i]; T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1); N *= np.sign((N * (C - [(b.x0 + b.x1) / 2, 0])).sum(1))[:, None]
    N[0] = [-1, 0]; N[-1] = [1, 0]
    return i / (len(b.C) - 1), C, N

def heights(k, stations):
    """height along the outline from [(station, side px)]"""
    s = np.array([k.b.s_at(a) for a, _ in stations]); z = np.array([k.u.Z(v) for _, v in stations]); o = np.argsort(s)
    return PchipInterpolator(s[o], z[o])

def body_region(k, loop, bottom):
    """everything the wrap chart covers: from the top loop down to the lower edge"""
    P = k.pts("top", loop); P = P[P[:, 1] >= -1e-6]
    for _ in range(40):  # keep the seam on top of the shoulder: a vertical ray just past it would land far down the side
        n = k.b.normal(P, .004); bad = n[:, 2] < .62
        if not bad.any(): break
        h = n[bad, :2] / (np.linalg.norm(n[bad, :2], axis=1)[:, None] + 1e-9); P[bad, :2] -= h * .004; P[:, 1] = np.maximum(P[:, 1], 0); P[[0, -1], 1] = 0
        P[bad] = k.b.from_top(P[bad, :2])
    q = gaussian_filter1d(P, 3, axis=0, mode="nearest"); q[[0, -1]] = P[[0, -1]]; sharp = np.linalg.norm(q - P, axis=1) > .004; P = np.where(sharp[:, None], P, q); P = k.b.from_top(P[:, :2])
    up = k.W.inv(P); up[0, 0], up[-1, 0] = k.W.qa, k.W.qb
    s, C, N = outline(k, .01); f = heights(k, bottom); z = f(s); ins = k.b.inset(s, z); Q = np.column_stack([C - N * ins[:, None], z]); lo = k.W.inv(Q); lo[0, 0], lo[-1, 0] = k.W.qa, k.W.qb
    W = sg.Polygon(np.vstack([up, lo[::-1]])); T = sg.Polygon(np.vstack([P[:, :2], [[P[-1, 0], 0], [P[0, 0], 0]]]))
    return (W if W.is_valid else W.buffer(0)), (T if T.is_valid else T.buffer(0)), P

def apron(k, name, a, b, section, mat, where="Trim", step=0.02, caps=True):
    """lip, skirt or diffuser edge that follows the plan outline. section(s) = [(outward, z)] in metres, measured from the outline"""
    s, C, N = outline(k, step); q = (s >= a - 1e-9) & (s <= b + 1e-9); s, C, N = s[q], C[q], N[q]
    S = np.array([section(t) for t in s]); m, n = S.shape[:2]
    V = np.concatenate([C[:, None] + N[:, None] * S[..., :1], S[..., 1:]], -1); V[np.abs(C[:, 1]) < 1e-6, :, 1] = 0
    f = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(m - 1) for j in range(n)]
    if caps:
        if s[0] > 1e-6: f.append(tuple(range(n)))
        if s[-1] < 1 - 1e-6: f.append(tuple(range((m - 1) * n, m * n))[::-1])
    return k.add(name, Z(dict(v=V.reshape(-1, 3), f=f)), mat, where=where)

def arch(k, name, view_text, depth=0.36):
    """dark wheel housing swept in from the arch edge"""
    P = k.pts("side", view_text); P = resample(P, .02, keep=60); N = k.b.normal(P); P = P - N * .012
    rows = [P]; c = P[:, [0, 2]].mean(0)
    for t in (.04, .5, 1.0): R = P.copy(); R[:, 1] = P[:, 1] - depth * t; R[:, [0, 2]] += (P[:, [0, 2]] - c) * .05 * (t > .03); rows.append(R)
    m = len(P); V = np.vstack(rows); f = [(r * m + i, r * m + i + 1, (r + 1) * m + i + 1, (r + 1) * m + i) for r in range(len(rows) - 1) for i in range(m - 1)]
    f.append(tuple(range((len(rows) - 1) * m, len(rows) * m)))
    k.add(name, dict(v=V, f=f, n=None), "liner", where="Chassis")

def mirror(k, at, size=(.115, .20, .125), sweep_=.45, foot=(0, 0), cap="paint", base="black", split=.35, e=(.55, .6), foot_h=.05, taper=.25):
    """at = centre (x, y, z) in metres. top painted, bottom black, glass on the back, stalk to the door"""
    s = np.array(size)
    def warp(V):
        V = V.copy(); t = V[:, 1] / s[1] + .5; V[:, 2] *= 1 - taper * t ** 2; V[:, 0] = V[:, 0] * (1 - .25 * t ** 2) + (V[:, 1] + s[1] / 2) * sweep_
        V[:, 2] += .012 * np.sin(np.pi * t); return V
    m = sh.blob(s, e, (56, 40), warp); m["v"] = m["v"] + np.array(at); F = m["f"]; c = np.array([m["v"][list(q)][:, 2].mean() for q in F]); cut = at[2] - s[2] / 2 + s[2] * split
    x = np.array([m["v"][list(q)][:, 0].mean() for q in F]); 
    k.add("Mirror_cap", Z(dict(v=m["v"], f=[q for q, z in zip(F, c) if z > cut])), cap); k.add("Mirror_base", Z(dict(v=m["v"], f=[q for q, z in zip(F, c) if z <= cut])), base)
    g = np.array([[0, -.40, -.30], [0, .36, -.26], [0, .42, .0], [0, .34, .24], [0, -.38, .36], [0, -.45, 0]]) * [0, s[1], s[2]]
    r = crv(g[:, 1:], True)[:-1]; back = s[0] / 2 - .001; gx = lambda y: back * (1 - .25 * (y / s[1] + .5) ** 2) + (y + s[1] / 2) * sweep_ + .004
    V = np.column_stack([gx(r[:, 0]) + at[0], r[:, 0] + at[1], r[:, 1] + at[2] + .006]); k.add("Mirror_glass", dict(v=V, f=[tuple(range(len(V)))], n=None), "mirror")
    P0 = np.array([at[0] - .01 + sweep_ * .05, at[1] - s[1] * .30, at[2] - s[2] * .35]); P1 = np.array([foot[0], foot[1] - .02, foot[2]]) if len(foot) == 3 else P0 + [0, -.1, -foot_h]
    M = (P0 + P1) / 2 + [0, 0, -.012]; t = np.linspace(0, 1, 12)[:, None]; P = P0 * (1 - t) ** 2 + 2 * M * t * (1 - t) + P1 * t ** 2
    k.add("Mirror_stalk", Z(sweep(P, np.tile([1., 0, 0], (12, 1)), circle(.022, 14, .036), scale=np.linspace(1.0, 1.25, 12))), base)

def fin(k, px_x, base="paint", L=.17, H=.055, W=.05):
    """shark fin aerial on the roof"""
    x = float(k.u.X(px_x)); P = k.b.from_top([[x, 0.0]])[0]
    n = 24; t = np.linspace(0, 1, n); V = []
    for a in np.linspace(0, np.pi, 13):
        y = np.cos(a); h = np.sin(a) ** .8; hh = H * np.where(t < .8, (t / .8) ** 1.25, 1 - ((t - .8) / .2) ** 2 * .75); ww = W / 2 * np.sin(np.pi * np.clip(t * .82 + .06, 0, 1)) ** .6
        V.append(np.stack([x + (t - .5) * L, y * ww * (1 - .75 * h), P[2] - .006 + h * hh - (t - .5) * L * -k.b.Zc.slope(x)], 1))
    V = np.array(V); m = len(V); f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(m - 1) for j in range(n - 1)]
    k.add("Aerial", dict(v=V.reshape(-1, 3), f=f, n=None), base, both=False)

def wipers(k, pts):
    """each = (pivot top px, tip top px) as (x, y px signed: + is the far side)"""
    for i, (a, c) in enumerate(pts):
        t = np.linspace(0, 1, 24)[:, None]; A = np.array([k.u.TX(a[0]), k.u.TY(a[1])]); C = np.array([k.u.TX(c[0]), k.u.TY(c[1])]); Q = A * (1 - t) + C * t
        P = k.b.from_top(Q); N = k.b.normal(P); k.add(f"Wiper_blade{i}", Z(sweep(P + N * .004, N, rrect(.010, .014, .003, 2))), "black", both=False, where="Trim")
        B = np.array([A[0] - .02, A[1]]); m = Q[12]; Q2 = B * (1 - t) + m * t; P2 = k.b.from_top(Q2); N2 = k.b.normal(P2); k.add(f"Wiper_arm{i}", Z(sweep(P2 + N2 * (.015 - .002 * t), N2, rrect(.016, .010, .003, 2), scale=np.linspace(1.3, .7, 24))), "black", both=False, where="Trim")

def interior(k, dash, front, rear, floor=.30, hip=.56, wheel_px=None, wheel_z=.86, half=.36, trim="cabin", seat="seat", dash_z=.93, rear_w=1.0, wood=None, shelf=None):
    """dash, front, rear: side px of the dash rear face, front hip, rear hip"""
    X = k.u.X; hold = "Interior"; b = k.b
    for s in (1, -1): k.add(f"Seat_front_{'LR'[s > 0]}", sh.move(sh.seat(), (X(front), s * half, hip)), seat, both=False, where=hold)
    k.add("Seat_rear", sh.move(sh.seat(bench=True), (X(rear), 0, hip + .02), s=1.0), seat, both=False, where=hold)
    xd = float(X(dash)); w = float(b.yb(xd)) - .06; prof = np.array([(-.62, dash_z - .02), (-.30, dash_z + .015), (-.08, dash_z + .02), (-.01, dash_z - .01), (.015, dash_z - .06), (-.02, dash_z - .16), (-.02, dash_z - .26), (-.10, dash_z - .40), (-.45, dash_z - .45), (-.62, dash_z - .3)])
    ys = np.linspace(-w, w, 25); V = np.array([[(xd + p[0] + .10 * (abs(y) / w) ** 3 * (1 if p[0] > -.3 else .3) * -1, y, p[1] - .02 * (abs(y) / w) ** 4) for p in prof] for y in ys]); n = len(prof)
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(24) for j in range(n)]; k.add("Dash", dict(v=V.reshape(-1, 3), f=f, n=None), trim, both=False, where=hold)
    k.add("Screen", sh.move(sh.blob((.02, .30, .17), (.15, .15), (24, 10)), (xd + .015, 0, dash_z - .02), sh.rot("y", 12)), "screen", both=False, where=hold)
    k.add("Cluster", sh.move(sh.blob((.05, .30, .10), (.3, .3), (24, 10)), (xd - .02, -half, dash_z + .02)), "screen", both=False, where=hold)
    wx = float(X(wheel_px)) if wheel_px else xd + .13; k.add("SteeringWheel", sh.move(sh.steering(), (wx, -half, wheel_z), sh.rot("y", -24)), "black", both=False, where=hold)
    k.add("Column", sh.pipe(f"{wx},{-half},{wheel_z} {wx - .25},{-half},{wheel_z - .11}", .03, .05), "black", both=False, where=hold)
    x1 = float(X(front)) + .15; k.add("Console", sh.move(sh.blob((x1 - xd + .3, .24, .30), (.2, .2), (30, 16)), ((x1 + xd) / 2, 0, floor + .20)), trim, both=False, where=hold)
    k.add("Armrest", sh.move(sh.blob((.32, .20, .09), (.3, .4), (24, 12)), (x1 - .16, 0, floor + .38)), seat, both=False, where=hold)
    if wood: k.add("ConsoleTop", sh.move(sh.blob((.42, .19, .012), (.15, .4), (24, 8)), (xd + .20, 0, floor + .352)), wood, both=False, where=hold)
    k.add("CabinFloor", dict(v=np.array([[xd - .5, -.72, floor], [X(rear) + .5, -.72, floor], [X(rear) + .5, .72, floor], [xd - .5, .72, floor]], float), f=[(0, 1, 2, 3)], n=None), "liner", both=False, where=hold)
    xr = float(X(rear)) + .34; zt = float(b.zb(xr)) + .02; xe = float(b.x1) - .45
    k.add("ParcelShelf", dict(v=np.array([[xr, -.62, zt], [xe, -.55, zt - .02], [xe, .55, zt - .02], [xr, .62, zt]], float), f=[(0, 1, 2, 3)], n=None), shelf or trim, both=False, where=hold)
    # firewall under the cowl and a panel behind the rear seat keep the see-through cabin closed
    for nm, x, z1 in (("Firewall", xd - .55, dash_z - .03), ("RearBulkhead", xr + .02, zt)):
        k.add(nm, dict(v=np.array([[x, -.75, floor], [x, .75, floor], [x, .72, z1], [x, -.72, z1]], float), f=[(0, 1, 2, 3)], n=None), "liner", both=False, where=hold)

def plate(k, name, pts, z, mat, th=.012, rnd=.006, where="Chassis", both=True, h=.03):
    """flat undertray piece seen from below; pts in metres (x, y)"""
    q = sg.Polygon(pts) if not isinstance(pts, sg.base.BaseGeometry) else pts
    class Flat:
        b = None
        def __call__(s, Q, normals=True, lift=0): Q = np.asarray(Q); return np.column_stack([Q, np.full(len(Q), z)]), np.tile([0, 0, -1.0], (len(Q), 1))
    k.add(name, panel(Flat(), q, h=h, edge=th, rnd=.0015), mat, where=where, both=both)

def ribs(k, name, x0, x1, ys, z, mat, w=.02, h=.008, both=True):
    m = [Z(sweep(np.array([[x0, y, z], [x1, y, z]], float), np.tile([0, 0, -1.0], (2, 1)), [(-w / 2, 0), (-w / 2 + h, h), (w / 2 - h, h), (w / 2, 0)])) for y in ys]; k.add(name, join(m), mat, where="Chassis", both=both)

def bolts(k, name, pts, z, mat="steel", r=.011, both=True):
    k.add(name, join([Z(sh.move(sh.lathe([(-z - .001, r * 1.4), (-z + .002, r * 1.3), (-z + .003, r), (-z + .008, r * .9), (-z + .008, 1e-4)], 10, axis="z"), (x, y, 0), sh.rot("x", 180))) for x, y in pts]), mat, where="Chassis", both=both)

def suspension(k, xw, z=.20, track=.70, mat="alloy", rear=False, spring=True):
    """wishbones, hub carrier, damper, drive shaft and tie rod for one axle"""
    d = 1 if rear else -1; o = lambda x, y, zz: np.array([x, y, zz])
    def arm(a, c, w0, w1, h): t = np.linspace(0, 1, 14)[:, None]; P = a * (1 - t) + c * t + [0, 0, .015] * np.sin(np.pi * t); return Z(sweep(P, np.tile([0, 0, 1.0], (14, 1)), rrect(1, 1, .3, 3), scale=np.stack([np.linspace(w0, w1, 14), np.full(14, h)], 1)))
    hub = o(xw, track, z + .02); L = [arm(o(xw - .20, .30, z), hub, .055, .045, .035), arm(o(xw + .20, .32, z), hub, .055, .045, .035), arm(o(xw + d * .13, .30, z + .03), o(xw + d * .11, track, z + .05), .028, .024, .024)]
    L += [Z(sh.move(sh.lathe([(-.022, .034), (.022, .034), (.022, .012), (-.022, .012)], 20, True, "z"), p)) for p in (o(xw - .20, .30, z), o(xw + .20, .32, z), hub)]
    k.add(f"Arms_{'FR'[rear]}", join(L), mat, where="Chassis"); k.add(f"Hub_{'FR'[rear]}", Z(sh.move(sh.blob((.13, .07, .20), (.6, .6)), (xw, track + .02, .33))), "castiron", where="Chassis")
    k.add(f"Halfshaft_{'FR'[rear]}", Z(sh.tube(np.array([[xw, .10, .33], [xw, .18, .33], [xw, .62, .33], [xw, .72, .33]]), .015)), "steel_dark", where="Chassis")
    for y in (.17, .60): k.add(f"CV_{'FR'[rear]}_{int(y * 100)}", Z(sh.move(sh.lathe([(-.05, .018), (-.045, .040), (-.03, .034), (-.02, .042), (-.005, .036), (.005, .044), (.02, .040), (.04, .048), (.05, .02)], 24), (xw, y, .33))), "rubber", where="Chassis")
    if spring:
        a = np.linspace(0, 2 * np.pi * 6, 140); c = np.stack([xw + d * .05 + .055 * np.cos(a), .60 + .055 * np.sin(a), .36 + a / a[-1] * .26], 1); k.add(f"Spring_{'FR'[rear]}", Z(sh.tube(c, .0065, 8)), "steel_dark", where="Chassis"); k.add(f"Damper_{'FR'[rear]}", Z(sh.move(sh.lathe([(.22, .028), (.45, .028), (.46, .011), (.68, .011)], 20, axis="z"), (xw + d * .05, .60, 0))), "steel_dark", where="Chassis")

def subframe(k, xw, z=.215, w=.33, L=.24, mat="castiron", name="F"):
    P = np.array([[xw - L, w, z], [xw - L * .6, w * .92, z + .01], [xw + L * .6, w * .92, z + .01], [xw + L, w, z]]); k.add(f"Subframe_rail_{name}", Z(sweep(P, np.tile([0, 0, 1.0], (4, 1)), rrect(.06, .05, .012))), mat, where="Chassis")
    for i, x in enumerate((xw - L * .75, xw + L * .75)): k.add(f"Subframe_cross_{name}{i}", Z(sweep(np.array([[x, -w, z], [x, -w * .4, z - .015], [x, w * .4, z - .015], [x, w, z]]), np.tile([0, 0, 1.0], (4, 1)), rrect(.07, .045, .012))), mat, both=False, where="Chassis")

def shell(k, m, holes, zones=(), gaps=(), tgaps=(), names=None, tnames=None, loop_gaps=(), ditch=None, trim=("black", .010, .0035), glass="glass_side", panemats=None, frame="satin", roof="paint", roofglass=None, frit=(.05, .045), tholes=(), rgmat="roofglass"):
    """body in white: painted panels, glass, frames, wheel housings. holes = openings, zones = [(name, polygon, material, lift)] in another material"""
    u, W, T = k.u, k.W, k.T; X = lambda p: float(u.TX(p)); dW, dT, loop = body_region(k, m.LOOP, m.BOTTOM)
    ar = shapely.union_all([k.poly("side", a) for a in m.ARCH]); dlo = k.poly("side", m.DLO); H = shapely.union_all([h.buffer(.003) for h in holes]); Zn = shapely.union_all([z[1] for z in zones]) if zones else sg.Polygon()
    for g in gaps: k.gap(g[0], g[1], g[2] if len(g) > 2 else .006, "both" if g[0] in ("r34", "rear") else None)
    for g in tgaps: k.gap(g[0], g[1], g[2] if len(g) > 2 else .006, chart=T)
    for a, b, w in loop_gaps:
        s = loop[(loop[:, 0] > X(a)) & (loop[:, 0] < X(b))]
        if len(s) > 3: s = resample(s, .01); k.gw.append(ribbon(W, s, w)); k.gt.append(ribbon(T, s, w))
    P = {n: k.at(*v) for n, v in names.items()}; k.split(dW.difference(shapely.union_all([ar, dlo.buffer(.004), H, Zn])), P, "paint")
    for z in zones: k.split(z[1].intersection(dW).difference(shapely.union_all([ar, H] + [y[1] for y in zones if y[0] in z[4:]])), {z[0]: (0, 0)}, z[2]) if z[3] == 0 else k.skin(z[0], z[1].intersection(dW).difference(shapely.union_all([ar, H])), z[2], lift=z[3], edge=.03)
    k.skin("InnerSkin", dW.difference(shapely.union_all([ar, dlo.buffer(-.01)] + [h for h in holes])).buffer(-.004), "liner", lift=-.020, edge=0, h=.045)
    q = lambda t: k.poly("top", t, T).intersection(dT); ws, rg, cowl = q(m.WS), q(m.RG), q(m.COWL); cowl = cowl.difference(ws.buffer(.004)); cut = [cowl, ws.buffer(.002), rg.buffer(.002)]
    rgl = q(roofglass) if roofglass else None
    if rgl is not None: cut.append(rgl.buffer(.002))
    k.split(dT.difference(shapely.union_all(cut + [h.buffer(.002) for h in tholes])), {n: (X(a), float(u.TY(b))) for n, (a, b) in tnames.items()}, lambda n: roof if n == "Roof" else "paint", T)
    k.skin("Cowl", cowl, "cowl", T, lift=-.012, edge=.01)
    for n, p, bi in (("Windscreen", ws, frit[0]), ("RearScreen", rg, frit[1])): k.skin(n, p.difference(sg.box(-9, -1, 9, 1e-9)), "glass", T, lift=-.003, edge=0, fit=True); heat(k, p) if n == "RearScreen" else None; k.skin(n + "_frit", p.difference(sg.Polygon(p.union(shapely.affinity.scale(p, 1, -1, origin=(0, 0))).buffer(1e-4).exterior).buffer(-bi)), "black", T, lift=-.0045, edge=0)
    if rgl is not None: k.skin("GlassRoof", rgl, rgmat, T, lift=-.002, edge=.008, fit=True)
    if ditch: k.bead("RoofDitch", loop[(loop[:, 0] > X(ditch[0])) & (loop[:, 0] < X(ditch[1]))], ditch[2], .0015, ditch[3], lift=-.004)
    x0, x1 = ws.bounds[2] - .02, rg.bounds[0] + .02
    if rgl is not None and rgmat != "roofglass": k.skin("Sunroof_frit", rgl.difference(sg.Polygon(rgl.union(shapely.affinity.scale(rgl, 1, -1, origin=(0, 0))).buffer(1e-4).exterior).buffer(-.045)), "black", T, lift=-.0045, edge=0)
    if rgl is None or rgmat != "roofglass": k.skin("Headliner", dT.intersection(sg.box(x0, 0, x1, 2)).buffer(-.02).difference(sg.Polygon() if rgl is None else rgl.union(shapely.affinity.scale(rgl, 1, -1, origin=(0, 0))).buffer(1e-4).buffer(-.03)), "headliner", T, lift=-.035, edge=0, h=.04)
    panes = {n: k.poly("side", t) for n, t in m.PANES.items()}; pu = shapely.union_all(list(panes.values())); k.skin("WindowFrames", dlo.difference(pu), frame, lift=-.004, edge=.012)
    for n, p in panes.items(): k.skin("Glass_" + n, p.buffer(.004), (panemats or {}).get(n, glass), lift=-.010, edge=0, fit=True)
    if trim: k.bead("WindowTrim", k.rings(dlo)[0], trim[1], trim[2], trim[0], True, lift=-.001)
    for a, nm in zip(m.ARCH, "FR"): arch(k, "Liner_" + nm, " ".join(a.split()[1:-1]))
    return dict(dW=dW, dT=dT, loop=loop, dlo=dlo, arch=ar, ws=ws, rg=rg)

def heat(k, p, n=11):
    """heater wires under the rear screen"""
    x0, _, x1, _ = p.buffer(-.05).bounds
    for i, x in enumerate(np.linspace(x0 + .02, x1 - .02, n)):
        L = p.buffer(-.055).intersection(sg.LineString([(x, 0), (x, 1)]))
        if L.is_empty: continue
        y = L.bounds[3]; k.bead(f"HeaterWire{i}", k.T(np.column_stack([np.full(20, x), np.linspace(y, 0, 20)]), normals=False), .0022, .0004, "amber_dark", lift=-.005, where="Trim")

def rows(k, name, P, sec, mat, where="Trim", caps=True, both=True):
    """skin a list of point rows (each the same length) into one closed-section part"""
    V = np.array(P); m, n = V.shape[:2]; f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
    if caps: f += [tuple(range(n)), tuple(range((m - 1) * n, m * n))[::-1]]
    return k.add(name, Z(dict(v=V.reshape(-1, 3), f=f)), mat, where=where, both=both)

def flush_handle(k, name, cx, cy, w, h, slope=0.0, view="side"):
    """pill-shaped flush handle: returns a polygon to leave out of the door and draws the pill"""
    a = np.linspace(-np.pi / 2, np.pi / 2, 9); r = h / 2; p = np.vstack([np.stack([cx + w / 2 - r + r * np.cos(a), cy + r * np.sin(a)], 1), np.stack([cx - w / 2 + r - r * np.cos(a), cy - r * np.sin(a)], 1)]); p[:, 1] += (p[:, 0] - cx) * slope
    q = k.poly(view, p); return q

def crease(u, curve, up, dn, amp, x0, x1, fade=.2, view="side", eps=.003):
    """long ridge on the body side: curve in side px, soft width above and below, fades out at both ends"""
    c = u.side(curve); cf = F1(c[:, 0], c[:, 1], smooth=.03); a, b = float(u.X(x0)), float(u.X(x1))
    def f(x, y, z):
        d = z - cf(x); return amp * np.exp(-(np.sqrt(d * d + eps * eps) - eps) / np.where(d > 0, up, dn)) * sstep((x - a) / fade) * sstep((b - x) / fade)
    return f
def flare(cx, cz, R, a, w=.075):
    def f(x, y, z):
        r = np.hypot(x - cx, z - cz); return a * np.where(r < R, 1, np.exp(-((r - R) / w) ** 2))
    return f
def lip(cx, cz, R, a=.006, w=.024): return lambda x, y, z: a * np.exp(-((np.hypot(x - cx, z - cz) - R) / w) ** 2)
def cup(u, px, py, a=.020, rx=.068, rz=.038): return lambda x, y, z: -a * np.exp(-(((x - u.X(px)) / rx) ** 2 + ((z - u.Z(py)) / rz) ** 2) ** 1.6)

def pull_handle(k, name, px, py, w=13, slope=-.08, mat="paint", strip=None, d=.026):
    """grab handle standing off the door over its cup"""
    P0 = k.pts("side", " ".join(f"{px + a * w},{py + a * w * slope + .5 * a * a}" for a in (-1, -.4, .4, 1)), step=.004); P = resample(P0, .006, keep=60); t = np.linspace(-1, 1, len(P)); O = np.array([0, 1.0, 0])
    P[:, 1] = np.interp(t, [-1, 1], [P[0, 1], P[-1, 1]]); lift = .020 + .010 * (1 - t ** 2); N = np.tile(O, (len(t), 1)); sc = np.clip(1.25 - np.abs(t) ** 6 * .45, .4, 1.2)
    k.add("Handle" + name, Z(sweep(P + O * lift[:, None], N, rrect(d, .016, .007, 4), scale=sc)), mat, where="Trim")
    if strip: k.add("HandleStrip" + name, Z(sweep(P + O * (lift[:, None] + .0085) + [0, 0, d * .28], N, rrect(d * .28, .004, .0015, 3), scale=sc)), strip, where="Trim")
    for q in (0, -1): k.add(f"Handle{name}_foot{q}", Z(sh.move(sh.blob((.034, .030, d * .92), (.6, .6), (16, 10)), P[q] + [0, .010, 0])), mat, where="Trim")

def sensor(k, name, view, x, y, mat="paint", r=.0125):
    P = k.pts(view, [(x, y), (x + .3, y)])[0]; q = r / .0125
    k.add(name, Z(sh.move(sh.lathe([(-.004, .0125 * q), (.0008, .0122 * q), (.0014, .0105 * q), (.0004, .0100 * q), (.0010, .0088 * q), (.0014, 1e-4)], 28), P, sh.face_to(k.b.normal(P[None])[0]))), mat, where="Trim")

def lip_spoiler(k, name, line, sec, rise, mat, grow=2.2, sink=.002):
    """blade standing on the boot edge. line = top-view px from the side to past the centre; sec = [(back in metres, share of the rise)]"""
    e = resample(k.pts("top", line), .015)
    for _ in range(40):  # stay on top of the shoulder
        n = k.b.normal(e, .004); bad = n[:, 2] < .80
        if not bad.any(): break
        h = n[bad, :2] / (np.linalg.norm(n[bad, :2], axis=1)[:, None] + 1e-9); e[bad, :2] -= h * .004; e[bad] = k.b.from_top(e[bad, :2])
    e = resample(gaussian_filter1d(e, 3, axis=0, mode="nearest"), .015); e = k.half(e, ""); e[-1, 1] = 0; m = len(e); w = np.linspace(0, 1, m); T = np.gradient(e, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    O = np.stack([-T[:, 1], T[:, 0], np.zeros(m)], 1); O *= np.sign(O[:, :1] + 1e-9); O[-1] = [1, 0, 0]; g = sstep(w * grow); up = rise * (.18 + .82 * g); V = np.array([[e[i] + O[i] * a * (.35 + .65 * g[i]) + [0, 0, h * up[i] - sink] for a, h in sec] for i in range(m)]); V[-1, :, 1] = 0
    n = len(sec); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)] + [tuple(range(n))]; k.add(name, Z(dict(v=V.reshape(-1, 3), f=f)), mat, where="Trim")

def muffler(k, name, at, size, mat="exhaust"):
    """silencer box with end caps, seam and straps"""
    k.add(name, Z(sh.move(sh.blob(size, (.35, .5), (40, 24)), at)), mat, where="Chassis"); s = np.array(size)
    for i, q in enumerate((-.30, .30)): k.add(f"{name}_strap{i}", Z(sh.move(sh.blob((.018, s[1] * 1.03, s[2] * 1.04), (.2, .5), (12, 24)), np.array(at) + [s[0] * q, 0, 0])), "steel_dark", where="Chassis")

def belly(k, f, r, engine=True):
    """what sits between the big parts underneath: closed bays, pressed floor, crossmembers, lines, slots"""
    b = k.b; w = .60; q = "Chassis"
    plate(k, "FloorOuter", [(f + .42, .58), (f + .42, .915), (r - .42, .915), (r - .42, .58)], .262, "liner", h=.08)  # shuts the slot beside the sill
    plate(k, "BayFront", [(b.x0 + .22, 0), (b.x0 + .30, .52), (f - .44, .74), (f - .42, w), (f + .56, w), (f + .56, 0)], .46, "liner", both=True, h=.06); plate(k, "BayRear", [(r - .56, 0), (r - .56, w), (r + .42, w), (r + .44, .72), (b.x1 - .30, .60), (b.x1 - .22, 0)], .46, "liner", both=True, h=.06)
    def press(nm, x0, x1, y0, y1, z, rr=.03): k.add(nm, Z(sh.move(sh.blob((x1 - x0, y1 - y0, .012), (.12, .3), (36, 8)), ((x0 + x1) / 2, (y0 + y1) / 2, z))), "tray", where=q)
    for i, y in enumerate((.10, .24, .38, .52)): press(f"NosePress{i}", b.x0 + .24 + .10 * y, b.x0 + .38 + .22 * y, y - .05, y + .05, .176)  # slots in the front tray
    if engine:
        L = r - f
        for i, (x0, x1, y0, y1) in enumerate(((.62, 1.05, .30, .50), (.62, 1.05, .56, .78), (1.12, L - 1.02, .30, .42), (1.12, L - 1.02, .64, .78))):
            if x1 > x0 + .1: press(f"FloorPress{i}", f + x0, f + x1, y0, y1, .202)
        for i, x in enumerate((f + .52, r - .52)): k.add(f"Crossmember{i}", Z(sweep(np.array([[x, y, .235 + .02 * np.cos(y * 4)] for y in np.linspace(0, .84, 24)]), np.tile([0, 0, -1.0], (24, 1)), rrect(.09, .045, .012, 3))), "castiron", where=q); [bolts(k, f"CrossBolts{i}{j}", [(x, y)], .2115 + .02 * np.cos(y * 4)) for j, y in enumerate((.42, .60, .78))]
        k.add("Radiator", Z(sh.move(sh.blob((.10, .92, .10), (.1, .15), (20, 30)), (f - .62, 0, .33))), "alloy", both=False, where=q); k.add("SwayBar", Z(sh.pipe(f"{f - .30},0,.27 {f - .30},.44,.27 {f - .10},.60,.28", .014)), "steel_dark", where=q)
        for i, (y, m) in enumerate(((.845, "steel_dark"), (.862, "black"), (.878, "steel_dark"))): k.add(f"BrakeLine{i}", Z(sh.pipe(f"{f + .10},.50,.30 {f + .40},{y},.225 {f + .8},{y},.200 {r - .8},{y},.200 {r - .40},{y - .06},.225 {r - .12},.52,.30", .005)), m, where=q)
        k.add("Harness", Z(sh.pipe(f"{f - .40},.18,.33 {f - .12},.34,.33 {f + .20},.30,.34 {f + .5},.40,.30", .013)), "black", where=q); k.add("Hose", Z(sh.pipe(f"{f - .56},.36,.34 {f - .34},.30,.31 {f - .10},.20,.30", .022)), "rubber", where=q)
    k.add("RearSway", Z(sh.pipe(f"{r + .28},0,.32 {r + .28},.42,.32 {r + .10},.58,.30", .012)), "steel_dark", where=q)
    for i, x in enumerate((f, r)): k.add(f"DriveShaft{i}", Z(sh.pipe(f"{x},.16,.33 {x},.40,.335 {x},.66,.34", .018)), "steel_dark", where=q); k.add(f"DriveBoot{i}", join([Z(sh.move(sh.lathe([(-.06, .022), (-.045, .040), (-.03, .034), (-.015, .046), (0, .040), (.015, .052), (.04, .052), (.05, .03)], 24), (x, y, .335))) for y in (.24, .60)]), "rubber", where=q)
