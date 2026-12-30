"""find the camera of a 3/4 reference picture from points whose place on the car is already known"""
import numpy as np
from .core import Cam
def solve(m, which, size=(557, 346)):
    b, u, w = m.body, m.u, m.WHEELS; P, uv, lab = [], [], []
    for kind, a, px in getattr(m, which)["pts"]:
        if kind == "wheel": p = [u.X(w["x"][a]), -w["face"], w["r"]]
        elif kind.startswith("tyre"): p = [u.X(w["x"][a]), -w["tyre_y"], 0]
        elif kind in ("nose", "tail"): p = b.from_front([[0.0, u.Z(a)]], rear=kind == "tail")[0]
        elif kind in ("front", "rear"): p = b.from_front([[u.TY(a[0]), u.Z(a[1])]], rear=kind == "rear")[0] * [1, -1, 1]
        elif kind.startswith("side"): p = b.from_side([[u.X(a[0]), u.Z(a[1])]])[0] * [1, -1, 1]
        else: p = b.from_top([[u.TX(a[0]), u.TY(a[1])]])[0] * [1, -1, 1]
        if kind.endswith("R"): p = np.array(p) * [1, -1, 1]
        P.append(p); uv.append(px); lab.append((kind, a))
    c = (b.x0 + b.x1) / 2; g = []
    for d in (5, 7, 9):
        for an in (25, 35, 45):
            s = -1 if which == "F34" else 1; a = np.radians(an)
            pos = [c + s * d * np.cos(a), -d * np.sin(a), 1.4]; yaw = np.arctan2(-pos[1], c - pos[0]); g.append(pos + [yaw, -0.1, 0, 150 * d])
    cam, e = Cam.solve(P, uv, g, size)
    from scipy.interpolate import RBFInterpolator
    cam.warp = RBFInterpolator(np.array(uv, float), e, kernel="thin_plate_spline", smoothing=30)  # picture px -> model px, so views agree
    return cam, e, lab
if __name__ == "__main__":
    import sys, importlib; m = importlib.import_module("spec_" + sys.argv[1])
    for w in ("F34", "R34"):
        c, e, lab = solve(m, w); print(w, np.round(c.p, 3).tolist(), "rms px", round(float(np.sqrt((e ** 2).sum(1).mean())), 2))
        for l, q in zip(lab, e): print("   ", l, np.round(q, 1))
