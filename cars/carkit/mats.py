from . import bl
def library(p):
    """p: paint, plus per-car colours. returns {key: material}. linear RGB"""
    P = bl.pbr; g = lambda v: (v, v, v)
    M = dict(paint=bl.paint("CarPaint", p["paint"], p["paint_edge"], **p.get("paint_kw", {})),
        black=P("GlossBlack", g(.006), rough=.18, coat=.6), satin=P("SatinBlack", g(.006), rough=.13, spec=.3), plastic=P("GrainPlastic", g(.018), rough=.62, spec=.35), rubber=P("Rubber", g(.012), rough=.7, spec=.3),
        tyre=P("TyreRubber", g(.0135), rough=.68, spec=.3), liner=P("Liner", g(.008), rough=.9, spec=.2), dark=P("Dark", g(.015), rough=.5), housing=P("LampHousing", g(.010), rough=.28),
        chrome=P("Chrome", g(.86), 1, .06), satinchrome=P("SatinChrome", g(.72), 1, .22), steel=P("Steel", g(.58), 1, .24), steel_dark=P("SteelDark", g(.16), 1, .42), alloy=P("CastAlloy", g(.52), 1, .45), castiron=P("CastIron", g(.045), .7, .55),
        exhaust=P("ExhaustSteel", (.52, .47, .42), 1, .30), heat=P("HeatShield", g(.62), 1, .38), roofglass=bl.glass("GlassRoofTint", (.17, .18, .185)), amber_dark=P("HeaterWire", (.10, .055, .03), rough=.6), cowl=P("Cowl", g(.006), rough=.55, spec=.25), tray=P("Undertray", g(.017), rough=.6, spec=.35),
        glass=bl.glass("GlassWindscreen", p.get("glass", (.78, .83, .81))), glass_side=bl.glass("GlassSide", p.get("glass_side", (.66, .70, .69))), glass_dark=bl.glass("GlassPrivacy", p.get("glass_dark", (.10, .11, .115))), lens=bl.glass("LensClear", (.94, .95, .96)), lens_smoke=bl.glass("LensSmoke", (.55, .55, .56)), lens_red=bl.glass("LensRed", p.get("lens_red", (.62, .030, .024))), lens_amber=bl.glass("LensAmber", (.75, .22, .02)),
        mirror=P("MirrorGlass", g(.75), 1, .02), eye=P("LampEye", (.25, .28, .33), .85, .06, coat=1), reflector=P("Reflector", g(.7), 1, .18), reflector_red=P("ReflectorRed", (.25, .004, .006), .4, .3, coat=1), amber=P("AmberReflector", (.70, .20, .01), .2, .3, coat=1),
        glow=P("GlowWhite", (1, .98, .95), emit=p.get("glow", 9)), glow_edge=P("GlowEdge", (.86, .88, .92), emit=.72), glow_core=P("GlowRedCore", p.get("core", (1, .42, .20)), emit=p.get("core_power", 14)), glow_soft=P("GlowSoft", (1, .98, .95), emit=1.15), glow_red=P("GlowRed", p.get("glow_red", (1, .035, .02)), emit=p.get("red_power", 2.2)), glow_red_soft=P("GlowRedSoft", (.8, .012, .01), emit=1.0),
        rim=P("Rim", *p["rim"]), rim_in=P("RimInner", g(.010), .3, .30), face=bl.turned("RimFace", g(.62), .30, 260, .30, True), disc=bl.turned("BrakeDisc", g(.23), .32, 700, .45), bell=P("BrakeBell", g(.10), .8, .5), caliper=P("Caliper", *p["caliper"], coat=1),
        seat=P("SeatTrim", p.get("seat", g(.05)), rough=.55, spec=.4), cabin=P("CabinTrim", p.get("cabin", g(.016)), rough=.6, spec=.35), headliner=P("Headliner", p.get("headliner", g(.30)), rough=.9), screen=P("Screen", g(.004), rough=.08, coat=1), wood=P("Wood", (.05, .022, .010), rough=.25, coat=1))
    return M
