import numpy as np
from . import bl
from .core import Cam
def cameras(m, k):
    """the eight views of the reference sheet"""
    b, u = k.b, k.u; c = (b.x0 + b.x1) / 2; W = 557 * u.k; H = 346 * u.k
    # the side reference is close to flat: long lens, framed on the same pixels
    cx, cz = float(u.X(557 / 2)), float(u.Z(346 / 2)); C = {}
    C["side"] = bl.look("Cam_side", (cx, -30, 2.1), (cx, 0, cz), 36 * 29.6 / W); C["side"].data.clip_start = 18  # far away and flat; the near studio wall is clipped
    sy = -(173 - getattr(m, "TOPC", 154)) * u.k; C["top"] = bl.ortho("Cam_top", (float(u.TX(557 / 2)), sy, 8), (0, 0, 0), W)
    C["under"] = bl.ortho("Cam_under", (cx, 0, -6), (np.pi, 0, 0), W)
    for v, q in (("f34", k.cf), ("r34", k.cr)): C[v] = bl.cam_from("Cam_" + v, q, None)
    for v, spec in m.CLOSE.items():
        view, x, y, dist, lens, off = spec; P = k.pts(view, [(x, y), (x + .5, y)])[0] * [1, -1, 1] if view != "wheel" else np.array([u.X(m.WHEELS["x"][0]), -m.WHEELS["face"], m.WHEELS["r"]])
        o = np.array(off, float); o /= np.linalg.norm(o); C[v] = bl.look("Cam_" + v, P + o * dist, P, lens)
    return C
