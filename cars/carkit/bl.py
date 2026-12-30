"""Blender side: numpy meshes -> objects, materials, grey studio, reference-matched cameras"""
import bpy, numpy as np, math
from mathutils import Matrix, Vector

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.unit_settings.system = "METRIC"
    return s

def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c

def mirror(m):
    """add the y < 0 half; points on the centre line are shared so the surface is continuous"""
    v, n = m["v"], m.get("n"); mid = np.abs(v[:, 1]) < 2e-4; idx = np.arange(len(v)); idx[~mid] = len(v) + np.arange((~mid).sum())
    v = v.copy(); v[mid, 1] = 0; V = np.vstack([v, v[~mid] * [1, -1, 1]])
    if n is not None:
        n = n.copy(); n[mid, 1] = 0; n = np.vstack([n, n[~mid] * [1, -1, 1]])
    return dict(v=V, f=list(m["f"]) + [tuple(int(idx[i]) for i in q)[::-1] for q in m["f"]], n=n)

def obj(name, m, mat, where=None, both=False, angle=35, smooth=True):
    if m is None: return None
    if both: m = mirror(m)
    me = bpy.data.meshes.new(name); F = m["f"]
    me.vertices.add(len(m["v"])); me.vertices.foreach_set("co", np.asarray(m["v"], np.float32).ravel())
    ln = np.fromiter((len(q) for q in F), int, len(F)); lv = np.concatenate([np.asarray(q, int) for q in F]) if len(set(ln)) > 1 else np.asarray(F, int).ravel()
    me.loops.add(int(ln.sum())); me.loops.foreach_set("vertex_index", lv.astype(np.int32))
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(ln)[:-1]].astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.full(len(F), smooth))
    me.update(calc_edges=True); me.validate(clean_customdata=False)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); (where or bpy.context.scene.collection).objects.link(o)
    n = m.get("n")
    if n is not None and np.abs(n).sum() > 0 and len(n) == len(me.vertices):
        n = n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12); me.normals_split_custom_set_from_vertices(n.tolist())
    elif smooth: me.set_sharp_from_angle(angle=math.radians(angle))
    return o

# ------------------------------------------------------------------ materials
def pbr(name, color, metal=0.0, rough=0.5, coat=0.0, coat_rough=0.02, emit=0.0, spec=0.5, trans=0.0, ior=1.45, sheen=0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    c = tuple(color) + (1,); i = p.inputs
    i["Base Color"].default_value = c; i["Metallic"].default_value = metal; i["Roughness"].default_value = rough
    i["Coat Weight"].default_value = coat; i["Coat Roughness"].default_value = coat_rough; i["Specular IOR Level"].default_value = spec
    i["Transmission Weight"].default_value = trans; i["IOR"].default_value = ior
    if emit: i["Emission Color"].default_value = c; i["Emission Strength"].default_value = emit
    m.diffuse_color = c; m.metallic = metal; m.roughness = rough
    return m

def turned(name, color, rough=.3, rings=900, amount=.35, radial=False):
    """metal with lathe rings (or radial brushing) round the object's own y axis"""
    m = pbr(name, color, 1.0, rough); nt = m.node_tree; N, L = nt.nodes, nt.links; p = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    if N.get("turned"): return m
    tc = N.new("ShaderNodeTexCoord"); tc.name = "turned"; sx = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sx.inputs[0]); q = N.new("ShaderNodeMath"); q.operation = "ARCTAN2" if radial else "POWER"
    if radial: L.new(sx.outputs[0], q.inputs[0]); L.new(sx.outputs[2], q.inputs[1])
    else:
        vm = N.new("ShaderNodeVectorMath"); vm.operation = "MULTIPLY"; vm.inputs[1].default_value = (1, 0, 1); L.new(tc.outputs["Object"], vm.inputs[0]); ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L.new(vm.outputs[0], ln.inputs[0]); L.new(ln.outputs["Value"], q.inputs[0]); q.inputs[1].default_value = 1
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "1D"; nz.inputs["Scale"].default_value = rings; nz.inputs["Detail"].default_value = 3; L.new(q.outputs[0], nz.inputs["W"])
    mx = N.new("ShaderNodeMapRange"); mx.inputs[1].default_value = .3; mx.inputs[2].default_value = .7; mx.inputs[3].default_value = 1 - amount; mx.inputs[4].default_value = 1 + amount * .4; L.new(nz.outputs[0], mx.inputs[0])
    hs = N.new("ShaderNodeHueSaturation"); hs.inputs["Color"].default_value = tuple(color) + (1,); L.new(mx.outputs[0], hs.inputs["Value"]); L.new(hs.outputs[0], p.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .25; bp.inputs["Distance"].default_value = .0004; L.new(nz.outputs[0], bp.inputs["Height"]); L.new(bp.outputs[0], p.inputs["Normal"]); return m
def paint(name, color, edge, metal=0.85, rough=0.26, flake=0.09, scale=1100):
    """metallic car paint: base, flakes that tilt the base only, clear coat on top"""
    m = pbr(name, color, metal, rough, coat=1.0, coat_rough=0.015, spec=0.0); t = m.node_tree; N = t.nodes; p = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    if p.inputs["Base Color"].is_linked: return m
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = tuple(color) + (1,); mx.inputs[7].default_value = tuple(edge) + (1,)
    t.links.new(lw.outputs["Facing"], mx.inputs[0]); t.links.new(mx.outputs[2], p.inputs["Base Color"])
    co = N.new("ShaderNodeTexCoord"); vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = scale
    ge = N.new("ShaderNodeNewGeometry"); sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = (0.5,) * 3
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs[3].default_value = flake
    ad = N.new("ShaderNodeVectorMath"); nm = N.new("ShaderNodeVectorMath"); nm.operation = "NORMALIZE"
    t.links.new(co.outputs["Object"], vo.inputs["Vector"]); t.links.new(vo.outputs["Color"], sub.inputs[0]); t.links.new(sub.outputs[0], sc.inputs[0])
    t.links.new(sc.outputs[0], ad.inputs[0]); t.links.new(ge.outputs["Normal"], ad.inputs[1]); t.links.new(ad.outputs[0], nm.inputs[0]); t.links.new(nm.outputs[0], p.inputs["Normal"])
    t.links.new(ge.outputs["Normal"], p.inputs["Coat Normal"])
    return m

def glass(name, tint=(0.35, 0.38, 0.38), ior=1.38, rough=0.0):
    """thin pane: tinted see-through plus a mirror layer that grows at grazing angles. no refraction, so no noise"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes
    for n in list(N): N.remove(n)
    out = N.new("ShaderNodeOutputMaterial"); mix = N.new("ShaderNodeMixShader"); tr = N.new("ShaderNodeBsdfTransparent"); gl = N.new("ShaderNodeBsdfGlossy"); fr = N.new("ShaderNodeFresnel")
    tr.inputs[0].default_value = tuple(tint) + (1,); gl.inputs["Roughness"].default_value = rough; fr.inputs[0].default_value = ior
    ge = N.new("ShaderNodeNewGeometry"); mi = N.new("ShaderNodeMapRange"); mi.inputs[3].default_value = ior; mi.inputs[4].default_value = 1 / ior; t.links.new(ge.outputs["Backfacing"], mi.inputs[0]); t.links.new(mi.outputs[0], fr.inputs[0])  # seen from inside the pane must not turn into a mirror
    t.links.new(fr.outputs[0], mix.inputs[0]); t.links.new(tr.outputs[0], mix.inputs[1]); t.links.new(gl.outputs[0], mix.inputs[2]); t.links.new(mix.outputs[0], out.inputs[0])
    m.diffuse_color = tuple(tint) + (0.4,)
    return m

# ------------------------------------------------------------------ studio
def studio(cx=1.3, wall=(0.42, 0.42, 0.43), under=False, power=1.0):
    c = coll("Studio"); s = bpy.context.scene
    w = bpy.data.worlds.new("World"); s.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.62, 0.63, 0.65, 1); bg.inputs[1].default_value = 0.30 * power
    lp = w.node_tree.nodes.new("ShaderNodeLightPath"); mw = w.node_tree.nodes.new("ShaderNodeMapRange"); mw.inputs[3].default_value = 0.30 * power; mw.inputs[4].default_value = 0.035
    w.node_tree.links.new(lp.outputs["Is Glossy Ray"], mw.inputs[0]); w.node_tree.links.new(mw.outputs[0], bg.inputs[1])  # reflections see a dark ceiling, shading sees soft light
    # floor that curves up into the wall all the way round
    prof = [(0, 0), (6, 0)] + [(12 + 3.5 * math.sin(a), 3.5 - 3.5 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 16)] + [(15.5, 9)]
    if not under:
        n = 72; v = [(cx, 0, 0)]; f = []
        for r, z in prof[1:]: v += [(cx + r * math.cos(t), r * math.sin(t), z) for t in np.arange(n) * 2 * math.pi / n]
        f += [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
        for k in range(len(prof) - 2):
            a = 1 + k * n; f += [(a + i, a + n + i, a + n + (i + 1) % n, a + (i + 1) % n) for i in range(n)]
        fl = pbr("StudioFloor", wall, rough=0.38, spec=0.35)
        if not fl.node_tree.nodes.get("n"):  # darker floor, lighter wall, like the reference backdrop
            t = fl.node_tree; g_ = t.nodes.new("ShaderNodeNewGeometry"); sx = t.nodes.new("ShaderNodeSeparateXYZ"); m2 = t.nodes.new("ShaderNodeMapRange"); m2.inputs[1].default_value = 0; m2.inputs[2].default_value = 1.0; m2.interpolation_type = "SMOOTHSTEP"
            cr = t.nodes.new("ShaderNodeMix"); cr.data_type = "RGBA"; cr.inputs[6].default_value = (.27, .27, .275, 1); cr.inputs[7].default_value = (.60, .60, .61, 1)
            ln = t.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; t.links.new(g_.outputs["Position"], ln.inputs[0]); m2.inputs[1].default_value = 3.0; m2.inputs[2].default_value = 13.0; t.links.new(ln.outputs["Value"], m2.inputs[0]); t.links.new(m2.outputs[0], cr.inputs[0]); lp_ = t.nodes.new("ShaderNodeLightPath"); cr.name = "floor"
            dk = t.nodes.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"; dk.inputs[7].default_value = (.16, .16, .165, 1); t.links.new(lp_.outputs["Is Glossy Ray"], dk.inputs[0]); t.links.new(cr.outputs[2], dk.inputs[6]); t.links.new(dk.outputs[2], next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])  # the room looks darker in the paint than to the camera dk = t.nodes.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"; dk.inputs[7].default_value = (.36, .36, .37, 1); t.links.new(lp_.outputs["Is Glossy Ray"], dk.inputs[0]); t.links.new(cr.outputs[2], dk.inputs[6]); t.links.new(dk.outputs[2], next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
        if not fl.node_tree.nodes.get("n"):
            t = fl.node_tree; no = t.nodes.new("ShaderNodeTexNoise"); no.name = "n"; no.inputs["Scale"].default_value = 1.6; no.inputs["Detail"].default_value = 8
            mr = t.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = 0.30; mr.inputs[4].default_value = 0.52
            t.links.new(no.outputs[0], mr.inputs[0]); t.links.new(mr.outputs[0], next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED").inputs["Roughness"])
        obj("Cyclorama", dict(v=np.array(v, float), f=f, n=None), fl, c)
    def area(name, loc, size, e, target=None):
        l = bpy.data.lights.new(name, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = e * power; l.color = (1, 0.985, 0.96)
        o = bpy.data.objects.new(name, l); o.location = loc; c.objects.link(o); o.visible_camera = False
        if name.startswith("Fill"): o.visible_glossy = False
        else: o.visible_diffuse = not name.startswith("Strip")
        d = (Vector(target) - Vector(loc)) if target else Vector((0, 0, -1)); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler() if target else (0, 0, 0)
        return o
    if under:  # seen from below: an even grey backdrop to the camera, soft light from every side on the parts
        nt = w.node_tree; mc = nt.nodes.new("ShaderNodeMapRange"); mc.inputs[4].default_value = 1.0; nt.links.new(lp.outputs["Is Camera Ray"], mc.inputs[0]); nt.links.new(mw.outputs[0], mc.inputs[3]); nt.links.new(mc.outputs[0], bg.inputs[1])
        area("Key_under", (cx - 2.5, -3.5, -5), (3.5, 2.5), 170, (cx, 0, .2)); area("Key_under2", (cx + 3, 3.5, -5), (3.5, 2.5), 120, (cx, 0, .2))
    sg = -1 if under else 1; h = 4.6
    for j, y in enumerate((-3.6, -1.2, 1.2, 3.6)):
        for i, x in enumerate((-2.6, 1.3, 5.2)):
            o = area(f"Strip_{j}{i}", (cx - 1.3 + x, y, h * sg), (3.0, 0.13), 92)
            if under: o.rotation_euler = (math.pi, 0, 0)
    if not under:
        area("Fill_top", (cx, -1.5, 5.2), (7, 5), 210 ); area("Fill_front", (cx - 7, -7, 4.0), (5, 3), 260, (cx, 0, .5)); area("Fill_rear", (cx + 7, -7, 4.0), (5, 3), 260, (cx, 0, .5))
        for i, a in enumerate(np.arange(0, 6) * math.pi / 3): area(f"FillWall{i}", (cx + 8 * math.cos(a), 8 * math.sin(a), 5.5), (6, 3), 330, (cx + 15 * math.cos(a), 15 * math.sin(a), 2.5))
    for nm, loc, L in (("Strip_side", (cx, -7.5, 3.6), 7.5), ("Strip_side2", (cx, -8.2, 1.9), 5.5), ("Strip_back", (cx, 8.0, 3.6), 7.5), ("Strip_nose", (cx - 8.5, -1, 3.4), 5), ("Strip_tail", (cx + 8.5, -1, 3.4), 5)):
        area(nm, loc, (L, 0.16), 34 * L * (.45 if nm.endswith("2") else 1), (cx, 0, 0.6))
    return c

def cam_from(name, c, res):
    """carkit Cam -> Blender camera with the same picture"""
    d = bpy.data.cameras.new(name); o = bpy.data.objects.new(name, d); coll("Cameras").objects.link(o)
    R = Matrix([[*c.R[0]], [*c.R[1]], [*(-c.R[2])]]).transposed().to_4x4(); R.translation = Vector(c.p[:3]); o.matrix_world = R
    d.sensor_fit = "HORIZONTAL"; d.sensor_width = 36; d.lens = 36 * c.p[6] / c.size[0]; d.clip_start = 0.02; d.clip_end = 200
    return o

def ortho(name, loc, rot, scale, shift=(0, 0)):
    d = bpy.data.cameras.new(name); d.type = "ORTHO"; d.ortho_scale = scale; d.shift_x, d.shift_y = shift; d.clip_end = 200
    o = bpy.data.objects.new(name, d); o.location = loc; o.rotation_euler = rot; coll("Cameras").objects.link(o); return o

def look(name, loc, target, lens=50, roll=0):
    d = bpy.data.cameras.new(name); d.lens = lens; d.clip_start = 0.02; d.clip_end = 200; o = bpy.data.objects.new(name, d); o.location = loc
    q = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y"); o.rotation_euler = (q @ Matrix.Rotation(roll, 3, "Z").to_quaternion()).to_euler(); coll("Cameras").objects.link(o); return o

def render(cam, path, res, samples=48, exposure=0.0, look_="None"):
    s = bpy.context.scene; s.camera = cam; r = s.render; r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100; r.filepath = path
    r.image_settings.file_format = "PNG"; c = s.cycles; c.samples = samples; c.use_denoising = True; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03
    c.max_bounces = 10; c.transparent_max_bounces = 24; c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 4
    s.view_settings.view_transform = "Standard"; s.view_settings.look = look_; s.view_settings.exposure = exposure
    r.use_persistent_data = True
    bpy.ops.render.render(write_still=True)

def mood(overhead=False, under=False):
    """the overhead view looks at the floor alone: lighter floor, softer lamps"""
    m = bpy.data.materials.get("StudioFloor")
    if m and m.node_tree.nodes.get("floor"): m.node_tree.nodes["floor"].inputs[6].default_value = (.80, .80, .82, 1) if overhead else (.27, .27, .275, 1)
    for o in bpy.data.objects:
        if o.type == "LIGHT": o.data.energy = o.data.get("full", o.data.energy) * 1.0 if not overhead else o.data.energy; o.data["full"] = o.data.get("full", o.data.energy); o.data.energy = o.data["full"] * (.55 if overhead else .16 if under and o.name.startswith("Strip") else .8 if under else 1)
