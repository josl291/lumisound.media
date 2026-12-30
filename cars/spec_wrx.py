from carkit.core import *

u = Px(0.0083, 134.5, 254.5, top_x=(0.9963, 4.04), wy=1.0)
REF = "wrx"
plan = "11.5,0 11.8,20 13,37 18,54 27,73 38,88 50,99 64,106.5 80,111.5 100,114.5 125,115.5 150,114.5 180,113 220,112.3 260,112.2 300,112.5 340,113.5 380,115.5 415,117 440,117 460,115.5 480,112 500,107 516,99.5 528,88 536.5,71 541.5,50 545,25 546,0"
# height in side-view px, how far in from the outline in px
stations = [
    ("nose", "232,9 222,8 212,6 200,4 190,3 180,3 172,4.5 166,8 160,14 154,22 146,36"),
    (("f", 60), "232,9 222,8 210,6 198,4 186,3.5 176,5 168,9 160,15 152,23 144,34"),
    (70, "234,6 220,4 205,2.5 190,1.5 178,1.5 166,3 156,6.5 148,12 140,20"),
    (134, "234,5 218,3 200,1.5 185,0.5 172,0.3 160,1.2 150,3.5 142,8 134,15"),
    (200, "234,3 226,2.5 218,6 206,6.5 192,5 176,3 160,1.4 148,0.4 141,0.8 134,3.5 128,8 120,15"),
    (300, "234,3 226,2.5 218,6 206,6.5 192,5 176,3 160,1.4 146,0.4 139,0.8 132,3.5 126,8 118,15"),
    (390, "234,3 224,2.5 214,4.5 200,4.5 186,3 170,1.6 156,0.8 143,0.4 136,1.2 129,4 122,9 114,17"),
    (455, "230,6 218,4 204,2 190,0.7 176,0.3 162,0.8 150,2.4 140,5 130,10 122,17 114,27"),
    (510, "226,8 214,4 200,1.5 188,0.5 176,0.5 164,1.6 152,4 142,6.5 132,10 122,16 114,25"),
    (("r", 70), "224,10 214,5 202,2 190,0.6 178,0.4 166,2 154,5.5 142,8.5 132,11 122,14 114,19"),
    ("tail", "224,12 216,6 206,2 192,0.4 178,0.4 168,1.6 158,4.6 148,7.5 136,9.5 126,12 118,15"),
]
deck = "10,190 17,176 19.5,168 22,165 26,161.5 32,157.5 40,153.6 50,149.4 60,145.4 70,142.6 80,139.8 100,135.6 120,132.6 140,130.2 160,127.8 172,128.6 185,131.4 200,133 240,132 300,128.4 400,121 440,118.6 470,117.8 500,117.6 520,117.4 536,117.4 560,118"
cabin = "60,300 100,240 125,170 150,140 168,126.5 180,121.5 190,117 200,112 210,106.5 220,101.3 230,96 240,91.4 250,87 260,82.6 270,79 280,76 290,73.8 300,72.2 320,71 340,70.4 360,70.8 380,72 400,74.8 420,79.4 430,82.4 440,86 450,90.2 460,94.8 480,104.2 500,114.2 510,121 520,135 530,170 540,250"
belt = "100,139 150,137.5 181,136.5 240,133 300,129 340,126 400,122.6 440,120 480,117 540,114"
roof_edge = "100,110 165,118 181,110 200,100 220,91.5 240,85.5 260,81.5 280,79 300,77.5 340,76.5 380,78.5 420,85 440,90 460,97 480,103 540,116"
body = Body(u, plan, stations, deck, deck_crown="14,0.03 60,0.06 130,0.07 200,0.05 480,0.03 546,0.03",
    cabin=cabin, cab_crown="100,0.10 170,0.08 240,0.09 330,0.10 430,0.09 500,0.06",
    cab_sweep="120,18 165,18 200,15 240,8 300,0 400,0 430,-8 500,-13 540,-13",
    belt=belt, cab_belt_w="100,97 165,97 220,101 320,102 400,100 440,96 480,90 500,87 546,78",
    cab_roof_w="100,84 165,86 200,85 247,80 320,76.5 400,76 430,76 480,78 500,78 546,70", roof_edge=roof_edge,
    r_deck="10,0.07 40,0.09 120,0.09 200,0.05 400,0.05 460,0.08 505,0.04 540,0.022", r_cab="100,0.03 200,0.04 300,0.06 430,0.06 500,0.06",
    r_union="100,0.02 200,0.025 380,0.03 430,0.10 470,0.16 500,0.12 540,0.08", cab_bulge=0.012)

# (reference pixel, side view or top view point it belongs to)
F34 = dict(pts=[("wheel", 0, (348, 240)), ("wheel", 1, (520, 213)), ("nose", 200, (112, 218)), ("nose", 176, (112, 174)), ("tyreR", 0, (97, 288)), ("tyre", 0, (346, 304)), ("tyre", 1, (515, 258)), 
    ("top", (247, 79), (388, 55)), ("topR", (247, 79), (247, 61)), ("top", (165, 94), (353, 116)), ("topR", (165, 94), (164, 117)),
    ("side", (447, 105), (500, 101)), ("side", (184, 137), (367.7, 128)), ("side", (333, 127), (453, 119)), ("side", (87, 154.5), (304.5, 154)), ("side", (62, 174.5), (288, 186)), ("side", (34, 178), (210, 194.5))])
R34 = dict(pts=[("wheel", 1, (215, 237)), ("wheel", 0, (53, 217.5)), ("tail", 206, (433, 217)), ("tail", 134, (433, 126)), ("tyre", 1, (217, 298)), ("tyre", 0, (57, 262)), ("tyreR", 1, (467, 286)),
    ("side", (447, 105), (256, 80)), ("side", (184, 137), (105, 129)), ("top", (490, 86), (302, 91)), ("topR", (490, 86), (470, 87)),
    ("top", (428, 77), (260, 47)), ("topR", (428, 77), (398, 48)), ("side", (508, 129), (277, 114)), ("side", (531, 149), (303, 143.5)), ("side", (522, 144), (294, 138))])
WHEELS = dict(x=(134.5, 455), z=212.5, r=0.348, face=0.935, tyre_y=0.83)
TITLE = "WRX-style sedan"
COLORS = dict(paint=(.0004, .024, .215), paint_edge=(.0002, .008, .080), paint_kw=dict(metal=.60, rough=.25, flake=.10), rim=((.215, .150, .088), 1, .36), caliper=((.62, .008, .012), 0, .3))

def _bumps():
    fx, fz, rx, rz = u.X(134.5), u.Z(213), u.X(455), u.Z(213); k = u.k
    c1 = u.side("150,153 180,152.5 247,146.5 300,142 332,140 395,136.5 450,132.5 505,130.5 540,131"); cf = F1(c1[:, 0], c1[:, 1], smooth=.03)
    c2 = u.side("180,204 260,199 330,196 400,194"); lo = F1(c2[:, 0], c2[:, 1], smooth=.03)
    side = lambda x, a, b, s=.12: sstep((x - u.X(a)) / s) * sstep((u.X(b) - x) / s)
    def crease(x, y, z):  # shoulder line: crisp edge, light above, shade below
        d = z - cf(x); return .0065 * np.exp(-(np.sqrt(d * d + 9e-6) - .003) / np.where(d > 0, .030, .055)) * side(x, 165, 520, .25)
    def scallop(x, y, z):  # hollow along the lower door
        return -.010 * np.exp(-((z - lo(x)) / .055) ** 2) * side(x, 205, 398, .25)
    def flare(cx, cz, R, a):
        def f(x, y, z):
            r = np.hypot(x - cx, z - cz); return a * np.where(r < R, 1, np.exp(-((r - R) / .075) ** 2)) * sstep((z - .18) / .2 + 1)
        return f
    def lip(cx, cz, R): return lambda x, y, z: .006 * np.exp(-((np.hypot(x - cx, z - cz) - R) / .022) ** 2)
    cup = lambda px, py: (lambda x, y, z: -.020 * np.exp(-(((x - u.X(px)) / .068) ** 2 + ((z - u.Z(py)) / .038) ** 2) ** 1.6))
    plate = lambda x, y, z: -.012 * sstep((x - u.X(505)) / .15) * sstep((u.TY(37) - .006 - y) / .012 + .5) * sstep((z - u.Z(163.5)) / .012 + .5) * sstep((u.Z(140) - z) / .012 + .5)
    cz = F1([u.X(14), u.X(30), u.X(48), u.X(70), u.X(90)], [u.Z(204), u.Z(203), u.Z(191), u.Z(187), u.Z(191)], smooth=.04)
    def chin(x, y, z):  # ridge that carries the bumper round from under the grille to the arch
        d = z - cz(x); return .008 * np.exp(-(np.sqrt(d * d + 1e-5) - .003) / np.where(d > 0, .045, .030)) * sstep((u.X(92) - x) / .15)
    def shelf(x, y, z): return .014 * sstep((u.Z(165.5) - z) / .014 + .5) * sstep((x - u.X(520)) / .12)
    def corner(x, y, z):  # upright edge below the tail lamp
        d = y - .66 - .10 * np.clip((u.Z(150) - z) / .4, 0, 1); return .008 * np.exp(-(np.sqrt(d * d + 1e-5) - .003) / .035) * sstep((x - u.X(505)) / .1) * sstep((u.Z(150) - z) / .05)
    def skirt(x, y, z): return .010 * np.exp(-((z - u.Z(226)) / .022) ** 2) * side(x, 190, 402, .10)
    return [crease, scallop, flare(fx, fz, .47, .012), flare(rx, rz, .47, .012), lip(fx, fz, .405), lip(rx, rz, .405), cup(310, 149), cup(423, 141), skirt, plate, chin, shelf, corner]
body.wb = _bumps()
def _hood(x, y):  # two soft creases that run from the grille corners to the pillars
    a = np.abs(y); c = .42 + .14 * np.clip((x - u.X(40)) / .9, 0, 1); d = a - c; return .008 * np.exp(-(np.sqrt(d * d + 4e-4) - .02) / np.where(d > 0, .13, .10)) * sstep((x - u.X(34)) / .15) * sstep((u.X(158) - x) / .2)
body.db = [_hood]

LOOP = "27,0 27.4,20 28.5,40 32,56 39,72 50,85 62,92.5 80,97 100,98.8 118,98.3 132,96.5 146,94 160,93.5! 175,91.5 200,87 225,82 247,79 280,76.5 320,75 360,74.5 400,75 428,76.5! 450,79 470,82.5 488,86! 502,86 516,82 526,74 531,55 533.5,28 534,0"
BOTTOM = [("nose", 226), (("f", 60), 228), (60, 231), (85, 233), (181, 233.5), (300, 231.5), (400, 231.5), (500, 226), (530, 220), (("r", 95), 222), (("r", 60), 224), ("tail", 224)]
ARCH = ["84.5,246! 84.5,232! 86,212 90,197 98,183 110,171.5 124,166 138,165.5 152,169 164,177 173,189 179,203 181.5,220 181,234! 181,246!",
        "409,246! 409,232! 409,215 413,200 420,186 431,175 444,168.5 457,167 470,169.5 482,177 492,189 498,203 500.5,215 500,227! 500,246!"]
DLO = "183,136.8! 195,126 206,118 220,109.5 237,100.5 255,91.5 275,84.5 295,80.5 320,78.8 340,78.3 365,79.3 385,81.3 405,85 425,91 440,96.5 450,101 457,108.5 454,115.5 449,121.5! 430,123 400,124.5 360,126.5 320,128.5 280,131 240,133.5 200,136.3"
PANES = dict(Vent="203.5,134! 209,120.5 222,111.5 234,105! 233,119 231,132.5!", FrontDoor="236,131.8! 238.5,103.5! 262,91.8 285,85 308,82.3 328,81.5! 325,105 322,127!", RearDoor="344,126! 346,81.3! 370,82.3 392,84.6 410.5,88! 409.5,122!", Quarter="413.5,121.6! 414.5,89.3! 430,94.8 443,100 448,104.5 447,110.5 441,119.6!")
HEAD = "193.3,178.8! 210,172.5 233,166 255,159.8 277,154.8 293,152.3 303,152.8 305,156 303.5,163 296,176 287,186.5! 262,190 240,193.3! 236,189.8! 222,190.5 200,195.7! 197,187"
TAIL_O = "276.5,114.5 288,110.6 308,108.6 337,109! 342,126 348,144.3! 320,144.3 302,143.2 294,138 283,121"
TAIL_I = "338.6,109.3! 354,110.8 368,113.6 379,119.5 384,129 381.5,132! 366,133.4 346.6,134.8! 343,122"
GRILLE = "-10.9,173.4 0.0,173.4 15.3,173.4 29.4,173.7 39.2,174.6 44.7,177 50.7,182.5 51.9,186 49.6,191 44.1,197 39.2,200 32.7,201 15.3,201 0.0,201 -10.9,201"
INTAKE = "-10,207.5 0,207.5 25,207.8 49,208.8! 54.5,217 61,226.8! 40,226.4 0,226 -10,226"
FOG = "202.5,232.2! 212,227.3 236,223.3 260,220 270.5,220.3 275.8,229 281,248 285,264.5 280.5,268.6 258,269.2 237,269.3 231.5,264.5 217,248"
DIFF = "-10,197 0,197 40,197.2 66,197.8 79,199! 86,205 91,212 95,220! 95,236! -10,236!"

def build(k):
    from carkit import common as cm, shapes as sh, bl
    from carkit.kit import Z
    X, Zz = u.X, u.Z; W, T = k.W, k.T
    dW, dT, loop = cm.body_region(k, LOOP, BOTTOM)
    arch = shapely.union_all([k.poly("side", a) for a in ARCH]); dlo = k.poly("side", DLO)
    head, tail_o, tail_i = k.poly("f34", HEAD), k.poly("r34", TAIL_O), k.poly("r34", TAIL_I)
    grille, intake, fog = k.poly("front", GRILLE), k.poly("front", INTAKE), k.poly("f34", FOG); diff = k.poly("rear", DIFF).intersection(dW)
    holes = shapely.union_all([arch, dlo.buffer(.004), head.buffer(.003), tail_o.buffer(.003), tail_i.buffer(.003), grille.buffer(.004), intake.buffer(.004), fog.buffer(.004), diff.buffer(.002)])
    # shut lines
    G = lambda t, v="side", w=.0045: k.gap(v, t, w)
    G("199,134 197,137 193,147 191.5,157 191,170 191.5,185 193,197 196,212 200.5,220!"); G("199,219.8 230,219.3 260,218.5 328,217.2 391,216.6")
    G("333.5,125 331,137 329,150 327.5,165 327,185 327,205 329,218"); G("448,120 449.5,132 448,145 442,157 432,166 420,174 411,186 405,200 398,211 390,216.8")
    G("71,170 74,173.5 84,176 98,182.5"); G("480,174.5 498,169.5 512,166.5 520,164 527,156.5 531,148.5")
    k.gw.append(ribbon(W, resample(loop, .01)[lambda q: q[:, 0] < X(146)] if False else resample(loop[loop[:, 0] < X(147)], .01), .0055)); k.gt.append(ribbon(T, resample(loop[loop[:, 0] < X(147)], .01), .0055))
    # boot lid: down between the lamps, round the plate and across
    lid = "331,96! 337.2,108 342.8,125 348.6,144.3 352.5,153 358,164 366,172.5 376,175.6 400,176.8 433,177 450,177"
    k.gap("r34", lid, .005, "both")
    body_ = dW.difference(holes)
    P = lambda v, x, y: k.at(v, x, y)
    k.split(body_, dict(FrontBumper=P("side", 62, 195), Fender=P("side", 130, 150), FrontDoor=P("side", 260, 170), RearDoor=P("side", 370, 170), Quarter=P("side", 470, 135), RearBumper=P("side", 520, 185), BootFace=P("r34", 433, 150), Sill=P("side", 300, 225)), "paint")
    # inner skin keeps the shut lines dark
    k.skin("InnerSkin", dW.difference(shapely.union_all([arch, dlo.buffer(-.01), head, tail_o, tail_i, grille, intake, fog])).buffer(-.004), "liner", lift=-.020, edge=0, h=.045)
    # top: hood, cowl, glass, roof
    cowl = "141,-6! 128,-3 127.5,20 129,45 132,65 139,84! 146,96! 170,96! 163,92! 156,75 152,50 150.5,25 150,-6!"
    ws = "150.5,-6! 151,25 152.6,50 156.5,74 163.5,91.6! 175,89.5 200,84.7 225,79.7 246,76.7! 243.5,60 241,30 240,-6!"
    rg = "433,-6! 432.7,30 431,55 428.5,74.5! 450,77 470,80.5 487,84! 494,62 499,30 500.5,-6!"
    q = lambda t: k.poly("top", t, T); cowl, ws, rg = q(cowl), q(ws), q(rg)
    ditch = resample(loop[(loop[:, 0] > X(164)) & (loop[:, 0] < X(490))], .01)
    top = dT.difference(shapely.union_all([cowl, ws.buffer(.002), rg.buffer(.002)]))
    k.gt.append(ribbon(T, ditch, .008)); 
    k.split(top, dict(Hood=(X(80), .3), Roof=(X(340), .3), BootLid=(X(518), .3)), "paint", T)
    k.skin("Cowl", cowl.intersection(dT), "cowl", T, lift=-.012, edge=.01)
    for n, p, bi in (("Windscreen", ws, .05), ("RearScreen", rg, .045)):
        k.skin(n, p.difference(sg.box(-9, -1, 9, 1e-9)), "glass", T, lift=-.003, edge=0, fit=True); cm.heat(k, p) if n == "RearScreen" else None; inner = sg.Polygon(p.union(shapely.affinity.scale(p, 1, -1, origin=(0, 0))).buffer(1e-4).exterior).buffer(-bi); k.skin(n + "_frit", p.difference(inner), "black", T, lift=-.0045, edge=0)
    k.bead("RoofDitch", ditch, .010, .001, "rubber", lift=-.006)
    k.skin("Headliner", dT.intersection(sg.box(X(236), 0, X(434), 2)).buffer(-.02), "headliner", T, lift=-.035, edge=0, h=.04)
    # side glass
    panes = {n: k.poly("side", t) for n, t in PANES.items()}; pu = shapely.union_all(list(panes.values()))
    k.skin("WindowFrames", dlo.difference(pu), "satin", lift=-.004, edge=.012)
    for n, p in panes.items(): k.skin("Glass_" + n, p.buffer(.004), "glass_side", lift=-.010, edge=0, fit=True)
    k.bead("WindowTrim", k.rings(dlo)[0], .010, .0035, "black", True, lift=-.001)
    # lamps
    k.well("HeadlampHousing", head, .075, "housing", where="Lamps"); k.skin("HeadlampLens", head, "lens", edge=.004, where="Lamps")
    drl = k.pts("f34", "206,178.6 215,175.4 233,170 256,164.6 276,161! 278.6,162.6! 275.5,174 271.5,184.6! 256,186.6 240,189.2")
    n_ = len(resample(drl, .006, keep=60)); k.bar("Drl", drl, .021, .012, "glow", -.016, taper=np.stack([np.clip(np.linspace(.35, 2.6, n_), .35, 1.15), np.ones(n_)], 1))
    k.bead("HeadlampShelf", k.pts("f34", "203,188 220,186 238,186.5 262,183"), .012, .004, "housing", lift=-.03, where="Lamps")
    for i, (x, y, r) in enumerate(((232, 181.5, .034), (258.5, 176.2, .036))):
        c = k.pts("f34", [(x, y), (x + .5, y)])[0]; n = k.b.normal(c[None])[0]; d = np.array([-1, .28, 0.0]); d /= np.linalg.norm(d); k.lamp(f"Projector{i}", c - n * .034, d, r, ("satinchrome", "", "dark"), ring="reflector", square=4)
    am = k.poly("f34", "291.5,160 298.5,157.5 298.5,162 293.5,171.5! 288.5,174.5! 290.5,166").intersection(head.buffer(-.004)); k.skin("SideMarker", am, "amber", lift=-.02, edge=.01, where="Lamps")
    rf = k.poly("f34", "198,181.5! 211,177.5! 206,191! 201,192.5!").intersection(head.buffer(-.006)); k.mesh("LowReflector", rf, .009, .0022, "reflector", lift=-.02, kind="square", where="Lamps")
    # tail lamps: red shell, glowing hook, clear centre strip
    c1 = k.poly("r34", "318,123.5! 339,123.8! 341.5,132.6! 318,132.4!"); c2 = k.poly("r34", "347,124! 376,125.6! 379,129.6! 349.5,132.4!"); clear = shapely.union_all([c1, c2])
    for nm, p in (("O", tail_o), ("I", tail_i)): k.well("TailHousing" + nm, p, .05, "reflector_red", where="Lamps"); k.skin("TailLens" + nm, p.difference(clear), "lens_red", edge=.003, where="Lamps"); k.skin("TailClearLens" + nm, p.intersection(clear), "lens_smoke", edge=.003, where="Lamps")
    hook = k.pts("r34", "336.5,117.6 322,117.4 309,119 304.5,122.5 304.5,131 307,136 312,138.3 326,138.7 341,138.6"); k.bar("TailHookO", hook, .024, .012, "glow_red", -.012)
    k.bar("TailHookI", k.pts("r34", "343.5,117.4 356,118.4 372,120.8"), .020, .012, "glow_red", -.012)
    k.mesh("TailClear", clear, .009, .0022, "reflector", lift=-.010, kind="square", where="Lamps"); k.skin("TailClearBack", clear, "dark", lift=-.018, edge=0, where="Lamps")
    # nose
    for n, p, dep in (("Grille", grille, .07), ("Intake", intake, .10), ("Fog", fog, .07)): k.well(n + "Well", p, dep, "liner")
    k.mesh("GrilleMesh", grille.buffer(-.012), .052, .0085, "black", lift=-.022, depth=.016, aspect=1.35)
    k.bead("GrilleFrame", k.half("front", GRILLE), .030, .010, "black", lift=-.004)
    im = intake.intersection(k.poly("front", "-10,208.6 0,208.6 25,208.9 41.5,209.6! 45.5,225! 0,224.6 -10,224.6")); k.mesh("IntakeMesh", im, .045, .008, "black", lift=-.03, depth=.016, aspect=1.35)
    k.skin("IntakeCheek", intake.difference(im.buffer(.004)), "plastic", lift=-.016, edge=.03)
    fi = k.poly("f34", "219,238! 228,232.5 260,226.5 266,226.8! 276,262! 272,264.6 238,264.8 234.5,261!"); k.skin("FogFrame", fog.difference(fi), "satin", lift=-.003, edge=.05); k.mesh("FogMesh", fi, .034, .009, "black", lift=-.03, depth=.02, kind="square", aspect=2.6)
    lip = lambda s: [(-.10, u.Z(229.5)), (.004, u.Z(229)), (.012 * (1 - .4 * s / .24), u.Z(227.6)), (.013 * (1 - .4 * s / .24), u.Z(229.5)), (.004, u.Z(233)), (-.10, u.Z(233))]
    s1 = k.b.s_at(84); s0 = k.b.s_at(("f", 90)); drop = lambda s, p: [(a, z - .014 * sstep(s / s0)) for a, z in p]
    cm.apron(k, "Splitter", 0, s1, lambda s: drop(s, lip(s)), "black")
    # hood scoop
    sx0, sx1, hw = X(82), X(130), .315; ts = np.linspace(0, 1, 26); ys = np.linspace(-1, 1, 41); V = []
    hgt = lambda t, y: .056 * (1 - sstep(t)) * np.clip(1 - np.abs(y) ** 7, 0, 1) ** .6
    for t in ts:
        ww = hw * (1 - .10 * t); xs = sx0 + (sx1 - sx0) * t + .045 * (1 - t) * ys ** 4 * 1.0; b_ = k.b.from_top(np.column_stack([xs, ys * ww])); V.append(b_ + np.column_stack([np.zeros(41), np.zeros(41), hgt(t, ys) - .003 * (t > .9)]))
    V = np.array(V); f = [(i * 41 + j, i * 41 + j + 1, (i + 1) * 41 + j + 1, (i + 1) * 41 + j) for i in range(25) for j in range(40)]; k.add("HoodScoop", dict(v=V.reshape(-1, 3), f=f, n=None), "paint", both=False)
    fr = V[0]; lo = k.b.from_top(fr[:, :2]); mouth = np.vstack([fr[3:-3] - [0, 0, .010], lo[3:-3][::-1] + [0, 0, .006]]); mm = len(mouth); back = mouth + [.10, 0, -.004]
    k.add("ScoopMouth", dict(v=np.vstack([mouth, back]), f=[(i, (i + 1) % mm, mm + (i + 1) % mm, mm + i) for i in range(mm)] + [tuple(range(mm, 2 * mm))], n=None), "liner", both=False)
    ring_ = np.vstack([fr[1:-1] - [0, 0, .004], lo[1:-1][::-1] + [0, 0, .003]]); k.add("ScoopRim", Z(sh.tube(resample(ring_, .012, True, 60), .0065, 8, closed=True)), "paint", both=False)
    # tail: boot wing, plate recess, diffuser, pipes, centre lamp
    e = resample(k.pts("top", "514,82 524,74 530,56 533,30 534,-3"), .015); e = k.half(e, ""); e[:, 2] = float(k.b.H(X(518))) - .006 * (e[:, 1] / .6) ** 2; e[-1, 1] = 0; m = len(e); w_ = np.linspace(0, 1, m); N = np.tile([0, 0, 1.0], (m, 1)); rise = .010 + .030 * sstep(w_ * 2.2)
    sec = np.array([(-.075, -.004), (-.02, .30), (.025, .86), (.040, 1.0), (.043, .9), (.034, .35), (.020, -.1), (0, -.2)]); T_ = np.gradient(e, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; O = np.stack([-T_[:, 1], T_[:, 0], np.zeros(m)], 1); O *= np.sign(O[:, :1] + 1e-9)
    V = np.array([[e[i] + O[i] * a * (.45 + .55 * sstep(w_[i] * 2.5)) + [0, 0, h * rise[i] + .002] for a, h in sec] for i in range(m)]); V[-1, :, 1] = 0; n = len(sec); k.add("BootSpoiler", Z(dict(v=V.reshape(-1, 3), f=[(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)] + [tuple(range(n))])), "black", where="Trim")
    pl = k.pts("r34", "433,125.6! 392,125.6! 401,161.5 406,163.4! 433,163.6!"); k.bead("PlateRecess", k.half(pl, ""), .010, .004, "paint", where="Body")
    k.skin("Diffuser", diff.difference(arch), "plastic", lift=-.002, edge=.03); 
    k.bead("DiffuserLip", k.half("rear", "-6,199.6 0,199.6 40,199.8 66,200.3 78,201.6 84.5,207 89,213 93,221"), .022, .010, "plastic")
    for i, y in enumerate((26, 42)): k.bead(f"DiffuserFin{i}", k.pts("rear", f"{y},202 {y + 1},210 {y + 2},224"), .014, .030, "plastic")
    rc_ = k.pts("rear", [(74.5, 215.5), (60.5, 215.5)]); q_ = [sg.Point(p) for p in k.W.inv(rc_)]; k.skin("PipeRecess", shapely.union_all([p.buffer(.070, 24) for p in q_]).convex_hull.intersection(diff.buffer(-.012)), "liner", lift=.003, edge=0); k.bead("PipeSurround", k.pts("rear", "88,214 84,206.5 75,204.5 60,204.5 51.5,206.5 49.5,214 50,223"), .014, .012, "plastic")
    for i, y in enumerate((74.5, 60.5)):
        P0 = k.pts("rear", [(y, 213), (y + .1, 213)])[0]; R = .056; y_, z_ = P0[1], u.Z(216.5)
        k.add(f"TailPipe{i}", Z(sh.move(sh.lathe([(-.22, R - .004), (.0, R), (.003, R - .003), (.0, R - .007), (-.16, R - .009)], 48, axis="x"), (P0[0] + .070, y_, z_))), "chrome", where="Trim"); k.add(f"TailPipeInside{i}", Z(sh.move(sh.lathe([(-.09, 1e-4), (-.09, R - .008)], 32, axis="x"), (P0[0] + .070, y_, z_))), "liner", where="Trim")
    lm = k.poly("rear", "-9,203! 7.5,203! 6,212! -9,212!"); k.skin("RearFogLamp", lm, "lens_red", lift=.012, edge=.02, where="Lamps"); k.skin("RearFogGlow", lm.buffer(-.006), "glow_red_soft", lift=.004, edge=0, where="Lamps")
    # handles
    for nm, px, py in (("Front", 311, 147.3), ("Rear", 425, 139.6)):
        P0 = k.pts("side", f"{px - 13},{py + 1.2} {px - 5},{py + .2} {px + 5},{py - .6} {px + 13},{py - 1}", step=.004); w = np.linspace(-1, 1, len(resample(P0, .006, keep=60))); lift = .020 + .010 * (1 - w ** 2)
        P1 = resample(P0, .006, keep=60); O_ = np.array([0, 1.0, 0]); base = P1.copy(); ends = (P1[0] + P1[-1]) / 2; base[:, 1] = np.interp(w, [-1, 1], [P1[0, 1], P1[-1, 1]]); k.add("Handle" + nm, Z(sweep(base + O_ * lift[:, None], np.tile(O_, (len(w), 1)), rrect(.026, .016, .007, 4), scale=np.clip(1.25 - np.abs(w) ** 6 * .45, .4, 1.2))), "paint", where="Trim")
        for q in (0, -1): k.add(f"Handle{nm}_foot{q}", Z(sh.move(sh.blob((.034, .030, .024), (.6, .6), (16, 10)), base[q] + [0, .010, 0])), "paint", where="Trim")
    cm.mirror(k, (float(X(236)), 1.025, Zz(121)), (.125, .225, .155), .42, (float(X(224)), .875, Zz(136)))
    cm.fin(k, 407); cm.wipers(k, [((145, -62), (166, 18)), ((146, 8), (163, 76))])
    for a in ARCH: cm.arch(k, "Liner_" + ("F" if a is ARCH[0] else "R"), " ".join(a.split()[1:-1]))
    cm.interior(k, 214, 292, 386, hip=.50, floor=.27, wheel_px=238, wheel_z=.845, dash_z=.90)
    k.wheels("six", .245, .775)
    under(k, cm, sh)

def under(k, cm, sh):
    X = u.X; f, r = float(X(134.5)), float(X(455)); q = "Chassis"
    cm.plate(k, "NoseTray", [(k.b.x0 + .10, 0), (k.b.x0 + .16, .55), (f - .42, .80), (f - .38, .60), (f - .30, .42), (f - .28, 0)], .175, "tray"); cm.plate(k, "FloorPan", [(f + .36, .13), (f + .36, .50), (f + .44, .82), (r - .44, .82), (r - .40, .50), (r - .36, .13)], .205, "tray")
    cm.plate(k, "TunnelRoof", [(f + .3, 0), (f + .3, .14), (r - .3, .14), (r - .3, 0)], .29, "liner", th=.03); cm.plate(k, "TailTray", [(r + .36, 0), (r + .36, .46), (r + .62, .46), (k.b.x1 - .20, .40), (k.b.x1 - .16, 0)], .255, "tray"); cm.belly(k, f, r)
    cm.ribs(k, "FloorRibs", f + .5, r - .55, (.26, .36, .46, .56, .66), .204, "tray"); cm.bolts(k, "TrayBolts", [(f + .62 + .22 * i, y) for i in range(6) for y in (.22, .76)], .204)
    for y in (.30, .54): cm.plate(k, f"HeatShield{y}", [(f + .55, y - .06), (f + .55, y + .06), (f + 1.05, y + .06), (f + 1.05, y - .06)], .190, "heat", h=.02) if y == .30 else None
    k.add("Gearbox", Z_(sh.move(sh.blob((.52, .34, .28), (.45, .5), (40, 24)), (f + .10, 0, .30))), "alloy", both=False, where=q); k.add("Sump", Z_(sh.move(sh.blob((.30, .30, .12), (.2, .3), (30, 16)), (f - .20, 0, .22))), "alloy", both=False, where=q); cm.ribs(k, "SumpRibs", f - .32, f - .08, (-.10, -.05, 0, .05, .10), .162, "alloy", .014, .008, both=False)
    k.add("Propshaft", Z_(sh.tube(np.array([[f + .36, 0, .27], [f + 1.2, 0, .262], [r - .22, 0, .27]]), .032, 20)), "steel_dark", both=False, where=q); k.add("PropJoints", join([Z_(sh.move(sh.lathe([(-.05, .034), (-.04, .05), (.04, .05), (.05, .034)], 24, axis="x"), (x, 0, z))) for x, z in ((f + .40, .27), (f + 1.2, .262), (r - .26, .27))]), "steel", both=False, where=q)
    k.add("RearDiff", Z_(sh.move(sh.blob((.30, .30, .22), (.5, .6), (32, 20)), (r - .02, 0, .30))), "alloy", both=False, where=q)
    k.add("ExhaustHeaders", Z_(sh.pipe(f"{f - .12},.24,.26 {f + .15},.27,.215 {f + .42},.20,.205 {f + .62},.09,.205", .028)), "exhaust", where=q); k.add("ExhaustMid", Z_(sh.pipe(f"{f + .60},0.075,.205 {f + 1.0},.075,.20 {r - .55},.075,.20 {r - .30},.16,.20 {r + .10},.20,.20 {r + .32},.38,.215 {r + .42},.52,.28", .027)), "exhaust", where=q)
    k.add("Resonator", Z_(sh.move(sh.blob((.42, .13, .10), (.3, .7), (32, 20)), (f + 1.05, .075, .20))), "exhaust", where=q); k.add("Muffler", Z_(sh.move(sh.blob((.22, .34, .13), (.35, .5), (40, 24)), (r + .46, .56, .30))), "exhaust", where=q); k.add("TailPipesIn", join([Z_(sh.pipe(f"{r + .56},{y},.30 {float(k.b.x1) - .15},{y},{u.Z(210.5)}", .030)) for y in (.535, .655)]), "exhaust", where=q)
    cm.plate(k, "FuelTank", [(r - .62, .16), (r - .62, .48), (r - .34, .48), (r - .30, .16)], .185, "heat"); cm.subframe(k, f, name="F"); cm.subframe(k, r, name="R"); cm.suspension(k, f, track=.70); cm.suspension(k, r, track=.70, rear=True)
def Z_(m): return dict(v=m["v"], f=m["f"], n=np.zeros_like(m["v"]))
# close-ups: view, pixel aimed at, distance, lens, direction toward the camera
CLOSE = dict(head=("f34", 250, 175, 1.12, 62, (-1.0, -.60, .20)), tail=("r34", 330, 126, 1.35, 62, (1.0, -.62, .22)), wheel=("wheel", 0, 0, 2.2, 78, (-.02, -1, .0)))
