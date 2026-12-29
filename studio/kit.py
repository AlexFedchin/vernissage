"""Room-building kit for the Vernissage interiors (Blender 5.3, Cycles).

World convention: the hero wall is the plane y = 0 and faces -y. x runs to the right along it,
z is up, the room extends towards -y. Units are metres.
"""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
PH = os.path.join(HERE, "assets", "ph")
SF = os.path.join(HERE, "assets", "sf")
GROUPS = ["sun_am", "sun_noon", "sun_pm", "sky", "lamps", "art"]
_cache, _mats = {}, {}
WINDOWS = []      # exported to metadata: planes of glass, for rain
ROOM = {}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _cache.clear(); _mats.clear(); WINDOWS.clear(); ROOM.clear()
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    vl = s.view_layers[0]
    for g in GROUPS:
        vl.lightgroups.add(name=g)
    a = vl.aovs.add(); a.name = "wall"; a.type = "VALUE"
    w = bpy.data.worlds.new("Sky"); s.world = w; w.lightgroup = "sky"
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -1
    cr = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
    e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = (.22, .22, .22, 1)
    e[1].position = 1.0; e[1].color = (.85, .85, .85, 1)
    for p, c in ((.485, .30), (.505, 1.15), (.62, 1.0)):
        x = e.new(p); x.color = (c, c, c, 1)
    bg.inputs[1].default_value = 1.0
    return s


# ------------------------------------------------------------------ materials
def _nodes(name):
    m = bpy.data.materials.new(name); nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    return m, nt, p


def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


def plain(name, color, rough=.5, metal=0., bump=0., bump_scale=300., sheen=0., coat=0., var=0.):
    if name in _mats: return _mats[name]
    m, nt, p = _nodes(name)
    col = srgb(color) if isinstance(color, str) else tuple(color) + ((1,) if len(color) == 3 else ())
    p.inputs["Base Color"].default_value = col
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Sheen Weight"].default_value = sheen
    p.inputs["Coat Weight"].default_value = coat
    if bump or var:
        tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = bump_scale; n.inputs["Detail"].default_value = 5
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        if bump:
            b = nt.nodes.new("ShaderNodeBump"); b.inputs["Strength"].default_value = bump; b.inputs["Distance"].default_value = .002
            nt.links.new(n.outputs[0], b.inputs["Height"]); nt.links.new(b.outputs[0], p.inputs["Normal"])
        if var:
            n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 1.7; n2.inputs["Detail"].default_value = 6
            nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
            r = nt.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = max(0, rough - var); r.inputs["To Max"].default_value = min(1, rough + var)
            nt.links.new(n2.outputs[0], r.inputs["Value"]); nt.links.new(r.outputs[0], p.inputs["Roughness"])
    _mats[name] = m
    return m


def _img(path, data=False):
    im = bpy.data.images.load(path, check_existing=True)
    if data: im.colorspace_settings.name = "Non-Color"
    return im


def _texfile(tex, short):
    d = os.path.join(PH, "tex", tex)
    for e in ("jpg", "png"):
        p = os.path.join(d, f"{short}.{e}")
        if os.path.exists(p): return p


def pbr(tex, size=2.0, tint=None, tint_mode="MULTIPLY", tint_fac=1., rough=None, rough_add=0., normal=1., rot=0., sat=1., val=1., gamma=1.,
        coat=0., sheen=0., displace=0., spec=.5, name=None, paint=None):
    """Tiling Poly Haven surface. `size` is the real width in metres covered by one tile.
    `paint` replaces the colour by a flat paint colour, keeping a trace of the texture's variation."""
    key = name or f"{tex}_{size}_{tint}_{tint_mode}_{tint_fac}_{rough}_{rough_add}_{normal}_{rot}_{sat}_{val}_{gamma}_{coat}_{sheen}_{paint}"
    if key in _mats: return _mats[key]
    m, nt, p = _nodes(key[:60]); N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / size,) * 3; mp.inputs["Rotation"].default_value = (0, 0, rot)
    L.new(tc.outputs["UV"], mp.inputs["Vector"])
    def im(short, data):
        f = _texfile(tex, short)
        if not f: return None
        n = N.new("ShaderNodeTexImage"); n.image = _img(f, data); L.new(mp.outputs[0], n.inputs[0]); return n
    if not os.path.isdir(os.path.join(PH, "tex", tex)): raise RuntimeError("no texture " + tex)
    d = im("diff", False); col = d.outputs[0]
    if paint is not None:
        bw = N.new("ShaderNodeRGBToBW"); L.new(col, bw.inputs[0])
        r = N.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = .86; r.inputs["To Max"].default_value = 1.12
        L.new(bw.outputs[0], r.inputs["Value"])
        mu = N.new("ShaderNodeVectorMath"); mu.operation = "SCALE"
        mu.inputs[0].default_value = srgb(paint)[:3] if isinstance(paint, str) else paint[:3]
        L.new(r.outputs[0], mu.inputs["Scale"]); col = mu.outputs[0]
    else:
        if gamma != 1:
            g = N.new("ShaderNodeGamma"); g.inputs[1].default_value = gamma; L.new(col, g.inputs[0]); col = g.outputs[0]
        if sat != 1 or val != 1:
            h = N.new("ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = sat; h.inputs["Value"].default_value = val
            L.new(col, h.inputs["Color"]); col = h.outputs[0]
        if tint is not None:
            mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = tint_mode; mx.inputs[0].default_value = tint_fac
            a = [i for i in mx.inputs if i.enabled and i.name == "A"][0]; b = [i for i in mx.inputs if i.enabled and i.name == "B"][0]
            L.new(col, a); b.default_value = srgb(tint) if isinstance(tint, str) else tuple(tint) + (1,)
            col = [o for o in mx.outputs if o.enabled][0]
    L.new(col, p.inputs["Base Color"])
    if rough is None:
        rn = im("rough", True)
        if rn:
            r = N.new("ShaderNodeMath"); r.operation = "ADD"; r.use_clamp = True; r.inputs[1].default_value = rough_add
            L.new(rn.outputs[0], r.inputs[0]); L.new(r.outputs[0], p.inputs["Roughness"])
    else: p.inputs["Roughness"].default_value = rough
    nn = im("nor", True)
    if nn and normal:
        nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = normal
        L.new(nn.outputs[0], nm.inputs["Color"]); L.new(nm.outputs[0], p.inputs["Normal"])
    p.inputs["Coat Weight"].default_value = coat; p.inputs["Coat Roughness"].default_value = .15
    p.inputs["Sheen Weight"].default_value = sheen; p.inputs["Specular IOR Level"].default_value = spec
    if displace:
        dn = im("disp", True)
        if dn:
            ds = N.new("ShaderNodeDisplacement"); ds.inputs["Scale"].default_value = displace; ds.inputs["Midlevel"].default_value = .5
            L.new(dn.outputs[0], ds.inputs["Height"])
            o = next(n for n in N if n.type == "OUTPUT_MATERIAL"); L.new(ds.outputs[0], o.inputs["Displacement"])
            m.displacement_method = "BOTH"
    _mats[key] = m
    return m


def glass_pane():
    if "pane" in _mats: return _mats["pane"]
    m, nt, p = _nodes("pane"); N, L = nt.nodes, nt.links; N.remove(p)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    t = N.new("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (.93, .95, .94, 1)
    g = N.new("ShaderNodeBsdfAnisotropic"); g.inputs["Roughness"].default_value = 0.0
    f = N.new("ShaderNodeFresnel"); f.inputs[0].default_value = 1.5; x = N.new("ShaderNodeMixShader")
    L.new(f.outputs[0], x.inputs[0]); L.new(t.outputs[0], x.inputs[1]); L.new(g.outputs[0], x.inputs[2]); L.new(x.outputs[0], out.inputs[0])
    _mats["pane"] = m; return m


def sheer(color="#f4f1ea", opacity=.55, name="sheer"):
    if name in _mats: return _mats[name]
    m, nt, p = _nodes(name); N, L = nt.nodes, nt.links; N.remove(p)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); c = srgb(color)
    d = N.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = c
    tl = N.new("ShaderNodeBsdfTranslucent"); tl.inputs[0].default_value = c
    a = N.new("ShaderNodeMixShader"); a.inputs[0].default_value = .55; L.new(d.outputs[0], a.inputs[1]); L.new(tl.outputs[0], a.inputs[2])
    t = N.new("ShaderNodeBsdfTransparent"); b = N.new("ShaderNodeMixShader"); b.inputs[0].default_value = opacity
    tc = N.new("ShaderNodeTexCoord"); w = N.new("ShaderNodeTexNoise"); w.inputs["Scale"].default_value = 900
    L.new(tc.outputs["UV"], w.inputs[0]); r = N.new("ShaderNodeMapRange")
    r.inputs["To Min"].default_value = opacity - .15; r.inputs["To Max"].default_value = min(1, opacity + .15); L.new(w.outputs[0], r.inputs["Value"]); L.new(r.outputs[0], b.inputs[0])
    L.new(t.outputs[0], b.inputs[1]); L.new(a.outputs[0], b.inputs[2]); L.new(b.outputs[0], out.inputs[0])
    _mats[name] = m; return m


def shade(color="#fff1dc", translucency=.6, name="lampshade"):
    """Lampshade cloth/paper/opal: lets the light inside glow through."""
    return sheer(color, 1.0, name) if False else _shade(color, translucency, name)


def _shade(color, tr, name):
    if name in _mats: return _mats[name]
    m, nt, p = _nodes(name); N, L = nt.nodes, nt.links; N.remove(p)
    out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); c = srgb(color)
    d = N.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = c
    t = N.new("ShaderNodeBsdfTranslucent"); t.inputs[0].default_value = c
    x = N.new("ShaderNodeMixShader"); x.inputs[0].default_value = tr
    L.new(d.outputs[0], x.inputs[1]); L.new(t.outputs[0], x.inputs[2]); L.new(x.outputs[0], out.inputs[0])
    _mats[name] = m; return m


def glow(color=(1, .78, .55), strength=8., name="glow"):
    if name in _mats: return _mats[name]
    m, nt, p = _nodes(name)
    p.inputs["Base Color"].default_value = (.8, .8, .8, 1)
    p.inputs["Emission Color"].default_value = tuple(color) + (1,); p.inputs["Emission Strength"].default_value = strength
    _mats[name] = m; return m


BRASS = lambda: plain("brass", (.78, .56, .27), .24, 1., var=.08)
BLACK_METAL = lambda: plain("blackmetal", (.018, .018, .02), .42, .0, bump=.05, bump_scale=500, var=.08)
STEEL = lambda: plain("steel", (.62, .62, .62), .28, 1., var=.06)
WHITE_PAINT = lambda: plain("whitepaint", "#efece6", .38, var=.06, bump=.03, bump_scale=60)


# ------------------------------------------------------------------ geometry
def _link(o):
    bpy.context.scene.collection.objects.link(o); return o


def mesh_obj(name, verts, faces, mat=None, smooth=False, uvs=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    if uvs is not None:
        lay = me.uv_layers.new(name="UVMap"); idx = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", idx)
        lay.data.foreach_set("uv", np.asarray(uvs, np.float32)[idx].ravel())
    if smooth: me.shade_smooth()
    o = _link(bpy.data.objects.new(name, me))
    if mat: me.materials.append(mat)
    return o


def metre_uv(o, rot=0., offset=(0, 0)):
    """Box-project UVs in metres in world space, so tiling textures keep their real size."""
    me = o.data; mw = o.matrix_world; r3 = mw.to_3x3()
    lay = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    c, s = math.cos(rot), math.sin(rot)
    co = [mw @ v.co for v in me.vertices]
    for f in me.polygons:
        n = r3 @ f.normal; a = max(range(3), key=lambda i: abs(n[i]))
        for li in f.loop_indices:
            p = co[me.loops[li].vertex_index]
            u, v = ((p.y, p.z), (p.x, p.z), (p.x, p.y))[a]
            lay.data[li].uv = (u * c - v * s + offset[0], u * s + v * c + offset[1])
    return o


def bevel(o, w=.004, seg=2, angle=40):
    if w <= 0: return o
    m = o.modifiers.new("Bevel", "BEVEL"); m.width = w; m.segments = seg; m.limit_method = "ANGLE"; m.angle_limit = math.radians(angle); m.harden_normals = True
    o.data.shade_smooth()
    return o


def box(name, size, loc, mat, rot=(0, 0, 0), bev=.004, uvrot=0., uvoff=None):
    """Axis box; `loc` is the centre."""
    x, y, z = [s / 2 for s in size]
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = mesh_obj(name, v, f, mat)
    o.location = loc
    if uvoff is None: uvoff = (random.random() * 3, random.random() * 3)
    metre_uv(o, uvrot, uvoff)
    o.rotation_euler = rot
    return bevel(o, min(bev, min(size) * .3))


def b2(name, x0, x1, y0, y1, z0, z1, mat, **k):
    return box(name, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), mat, **k)


def cyl(name, r, h, loc, mat, r2=None, rot=(0, 0, 0), seg=48, bev=.003, caps=True):
    """Cylinder or cone standing on `loc`."""
    r2 = r if r2 is None else r2
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=caps, segments=seg, radius1=r, radius2=r2, depth=h)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, h / 2))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = _link(bpy.data.objects.new(name, me)); o.location = loc
    bpy.context.view_layer.update(); metre_uv(o); o.rotation_euler = rot; bevel(o, bev); return o


def lathe(name, profile, loc, mat, seg=64, smooth=True, subsurf=0, flat=False):
    """Revolve [(r, z), ...] around z."""
    vs, fs, uv = [], [], []; n = len(profile)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        for r, z in profile: vs.append((r * math.cos(a), r * math.sin(a), z)); uv.append((r * math.cos(a), r * math.sin(a) + z) if flat else (a * .1, z))
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n - 1): fs.append((i * n + k, j * n + k, j * n + k + 1, i * n + k + 1))
    o = mesh_obj(name, vs, fs, mat, smooth, uv); o.location = loc
    if subsurf: m = o.modifiers.new("S", "SUBSURF"); m.levels = m.render_levels = subsurf
    return o


def tube(name, pts, r, mat, cyclic=False, smooth=True):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 6; cu.use_fill_caps = True
    sp = cu.splines.new("NURBS" if smooth else "POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    if smooth: sp.order_u = 3; sp.use_endpoint_u = True; sp.resolution_u = 12
    sp.use_cyclic_u = cyclic; cu.materials.append(mat)
    return _link(bpy.data.objects.new(name, cu))


def slab_with_holes(name, w, h, holes, thick):
    """2D sheet in local XY (0..w, 0..h) with holes; returns a mesh extruded in +Z by `thick`."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = thick / 2
    def poly(pts):
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1); sp.use_cyclic_u = True
        for p, q in zip(sp.points, pts): p.co = (q[0], q[1], 0, 1)
    poly([(0, 0), (w, 0), (w, h), (0, h)])
    for a, b, z0, z1, arch in holes:
        if arch:
            r = (b - a) / 2; c = (a + b) / 2; zc = z1 - r * arch
            pts = [(a, z0), (b, z0)] + [(c + r * math.cos(t), zc + r * arch * math.sin(t)) for t in np.linspace(0, math.pi, 49)]
        else: pts = [(a, z0), (b, z0), (b, z1), (a, z1)]
        poly(pts)
    o = bpy.data.objects.new(name, cu); _link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    for v in me.vertices: v.co.z += thick / 2
    return me


def shell(W, D, H, floor, wall, ceiling, hero=None, openings=(), left=None, right=None, front=None, thick=.32, skylights=()):
    """Room box. openings: dicts wall=left|right|front|back, a, b (metres along the wall: y for the sides, x for front/back), z0, z1, arch=0..1."""
    ROOM.update(W=W, D=D, H=H, openings=list(openings))
    b2("floor", -W / 2 - thick, W / 2 + thick, -D - thick, thick, -.2, 0, floor, bev=0, uvoff=(0, 0))
    if skylights:
        me = slab_with_holes("ceiling", W, D, [(x0 + W / 2, x1 + W / 2, y0 + D, y1 + D, 0) for x0, x1, y0, y1 in skylights], .5)
        o = _link(bpy.data.objects.new("ceiling", me)); me.materials.append(ceiling); o.location = (-W / 2, -D, H); bpy.context.view_layer.update(); metre_uv(o)
    else: b2("ceiling", -W / 2 - thick, W / 2 + thick, -D - thick, thick, H, H + .3, ceiling, bev=0, uvoff=(0, 0))
    specs = {"back": (W, Matrix(((1, 0, 0, -W / 2), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), lambda t: t + W / 2, hero or wall),
             "front": (W, Matrix(((1, 0, 0, -W / 2), (0, 0, -1, -D), (0, 1, 0, 0), (0, 0, 0, 1))), lambda t: t + W / 2, front or wall),
             "left": (D, Matrix(((0, 0, -1, -W / 2), (1, 0, 0, -D), (0, 1, 0, 0), (0, 0, 0, 1))), lambda t: t + D, left or wall),
             "right": (D, Matrix(((0, 0, 1, W / 2), (1, 0, 0, -D), (0, 1, 0, 0), (0, 0, 0, 1))), lambda t: t + D, right or wall)}
    for k, (w, M, f, mat) in specs.items():
        hs = [(f(o["a"]), f(o["b"]), max(o["z0"], -.0), o["z1"], o.get("arch", 0)) for o in openings if o["wall"] == k]
        hs = [(a, b, z0 if z0 > 0 else -.05, z1, ar) for a, b, z0, z1, ar in hs]
        me = slab_with_holes("wall_" + k, w, H, hs, thick)
        me.transform(M)
        if M.determinant() < 0: me.flip_normals()
        o = _link(bpy.data.objects.new("wall_" + k, me)); me.materials.append(mat); metre_uv(o)
        if k == "back": o.name = "HERO"
    # hero wall sides overlap at corners with thickness only, no light leaks
    for x in (-1, 1):
        for y in (thick / 2, -D - thick / 2):
            b2("corner", x * (W / 2 + thick / 2) - thick / 2, x * (W / 2 + thick / 2) + thick / 2, y - thick / 2, y + thick / 2, 0, H, wall, bev=0)
    hero_aov(bpy.data.objects["HERO"])


def hero_aov(o):
    m = o.data.materials[0].copy(); o.data.materials[0] = m; nt = m.node_tree
    a = nt.nodes.new("ShaderNodeOutputAOV"); a.aov_name = "wall"; a.inputs["Value"].default_value = 1


def _run(kind, a, b, z, y, sx, sz, mat, wall):
    W, D = ROOM["W"], ROOM["D"]
    if wall == "back": return b2(kind, a, b, -y - sx, -y, z, z + sz, mat)
    if wall == "front": return b2(kind, a, b, -D + y, -D + y + sx, z, z + sz, mat)
    if wall == "left": return b2(kind, -W / 2 + y, -W / 2 + y + sx, a, b, z, z + sz, mat)
    return b2(kind, W / 2 - y - sx, W / 2 - y, a, b, z, z + sz, mat)


def extrude_profile(name, prof, wall, a, b, z, mat):
    """Moulding: prof = [(out, up), ...] swept along a wall from a to b."""
    W, D = ROOM["W"], ROOM["D"]
    def P(t, o, u):
        if wall == "back": return (t, -o, z + u)
        if wall == "front": return (t, -D + o, z + u)
        if wall == "left": return (-W / 2 + o, t, z + u)
        return (W / 2 - o, t, z + u)
    n = len(prof); vs = [P(a, *p) for p in prof] + [P(b, *p) for p in prof]
    fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    o = mesh_obj(name, vs, fs, mat); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    metre_uv(o); return bevel(o, .0025, 2, 25)


def skirting(mat, h=.1, t=.016, walls=("back", "left", "right", "front"), fancy=False):
    W, D = ROOM["W"], ROOM["D"]
    prof = [(0, 0), (t, 0), (t, h * .8), (t * .55, h * .87), (t * .45, h), (0, h)] if fancy else [(0, 0), (t, 0), (t, h - .003), (t - .003, h), (0, h)]
    for w in walls:
        lo, hi = (-W / 2, W / 2) if w in ("back", "front") else (-D, 0)
        cuts = sorted((o["a"], o["b"]) for o in ROOM["openings"] if o["wall"] == w and o["z0"] <= .02)
        x = lo
        for a, b in cuts + [(hi, hi)]:
            if a - x > .02: extrude_profile("skirting", prof, w, x, a, 0, mat)
            x = b


def crown(mat, s=.14, walls=("back", "left", "right", "front")):
    W, D, H = ROOM["W"], ROOM["D"], ROOM["H"]
    prof = [(0, 0), (s * .12, 0), (s * .16, -s * -.1), (s * .3, s * .2), (s * .42, s * .42), (s * .7, s * .7), (s * .82, s * .74), (s * .86, s * .86), (s, s * .9), (s, s), (0, s)]
    for w in walls:
        lo, hi = (-W / 2, W / 2) if w in ("back", "front") else (-D, 0)
        extrude_profile("crown", prof, w, lo, hi, H - s, mat)


def panel(wall, a, b, z0, z1, mat, w=.045, d=.022):
    """Applied rectangular wall moulding with mitred corners."""
    W, D = ROOM["W"], ROOM["D"]
    prof = [(0, 0), (d * .45, 0), (d * .55, w * .12), (d, w * .3), (d * .95, w * .5), (d * .5, w * .62), (d * .5, w * .8), (d * .25, w), (0, w)]
    def P(u, v, o):
        return {"back": (u, -o, v), "front": (u, -D + o, v), "left": (-W / 2 + o, u, v), "right": (W / 2 - o, u, v)}[wall]
    vs = []
    for (cx, cz, sx, sz) in ((a, z0, 1, 1), (b, z0, -1, 1), (b, z1, -1, -1), (a, z1, 1, -1)):
        vs += [P(cx + sx * q, cz + sz * q, o) for o, q in prof]
    n = len(prof); fs = [(c * n + i, c * n + i + 1, ((c + 1) % 4) * n + i + 1, ((c + 1) % 4) * n + i) for c in range(4) for i in range(n - 1)]
    o = mesh_obj("panel", vs, fs, mat); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    metre_uv(o); return bevel(o, .0015, 2, 20)


def window(o, mat, nx=2, nz=1, frame=.06, bar=.03, depth=.07, inset=.12, sill=None, casing=None, portal=True):
    """Fill an opening with frame, bars, glass and a light portal."""
    W, D = ROOM["W"], ROOM["D"]; w, a, b, z0, z1 = o["wall"], o["a"], o["b"], max(0, o["z0"]), o["z1"]
    arch = o.get("arch", 0)
    def bx(n, u0, u1, v0, v1, d0, d1, m, **k):
        if w == "left": return b2(n, -W / 2 - d1, -W / 2 - d0, u0, u1, v0, v1, m, **k)
        if w == "right": return b2(n, W / 2 + d0, W / 2 + d1, u0, u1, v0, v1, m, **k)
        if w == "back": return b2(n, u0, u1, d0, d1, v0, v1, m, **k)
        return b2(n, u0, u1, -D - d1, -D - d0, v0, v1, m, **k)
    d0, d1 = inset, inset + depth
    if frame:
        bx("frame", a, a + frame, z0, z1, d0, d1, mat); bx("frame", b - frame, b, z0, z1, d0, d1, mat)
        bx("frame", a, b, z0, z0 + frame, d0 - .002, d1 + .002, mat); bx("frame", a, b, z1 - frame, z1, d0 - .002, d1 + .002, mat)
    for i in range(1, nx):
        u = a + (b - a) * i / nx; bx("bar", u - bar / 2, u + bar / 2, z0, z1, d0 + .008, d1 - .008, mat, bev=.003)
    rows = nz if isinstance(nz, (list, tuple)) else [i / nz for i in range(1, nz)]
    for t in rows:
        v = z0 + (z1 - z0) * t; bx("bar", a, b, v - bar / 2, v + bar / 2, d0 + .01, d1 - .01, mat, bev=.003)
    g = (d0 + d1) / 2
    def P(u, v, d): return {"left": (-W / 2 - d, u, v), "right": (W / 2 + d, u, v), "front": (u, -D - d, v), "back": (u, d, v)}[w]
    q = [P(a, z0, g), P(b, z0, g), P(b, z1, g), P(a, z1, g)]
    pane = mesh_obj("pane", q, [(0, 1, 2, 3)], glass_pane()); pane.visible_shadow = True
    WINDOWS.append(dict(p=q[0], u=[q[1][i] - q[0][i] for i in range(3)], v=[q[3][i] - q[0][i] for i in range(3)]))
    if sill: bx("sill", a - .04, b + .04, z0 - .03, z0, -sill, d0 + .01, mat)
    if casing:
        c = casing
        bx("casing", a - c, a, z0 if z0 > 0 else 0, z1 + c, -.018, .0, mat); bx("casing", b, b + c, z0 if z0 > 0 else 0, z1 + c, -.018, .0, mat); bx("casing", a - .001, b + .001, z1, z1 + c, -.0175, .0, mat)
    if portal: portal_at(P((a + b) / 2, (z0 + z1) / 2, d1 + .05), {"left": (1, 0, 0), "right": (-1, 0, 0), "front": (0, 1, 0), "back": (0, -1, 0)}[w], b - a, z1 - z0)


def portal_at(loc, direction, sx, sy):
    l = bpy.data.lights.new("portal", "AREA"); l.shape = "RECTANGLE"; l.size = sx; l.size_y = sy; l.cycles.is_portal = True
    o = _link(bpy.data.objects.new("portal", l)); o.location = loc
    o.rotation_euler = Vector(direction).to_track_quat("-Z", "Y" if abs(direction[2]) < .5 else "Y").to_euler()
    # horizontal axis of the lamp must match the opening's width
    return o


def curtain(wall, a, b, z0, z1, mat, folds=9, amp=.045, off=.09, gather=1., seed=0, rod=None):
    """Hanging cloth with irregular folds along a wall."""
    rnd = random.Random(seed); W, D = ROOM["W"], ROOM["D"]
    nu, nv = folds * 26, 46; ph = [rnd.uniform(-.8, .8) for _ in range(folds + 2)]; am = [rnd.uniform(.65, 1.25) for _ in range(folds + 2)]
    vs, uv = [], []
    for j in range(nv + 1):
        t = j / nv; z = z0 + (z1 - z0) * t
        for i in range(nu + 1):
            s = i / nu; k = s * folds; ki = int(k); f = k - ki; f = f * f * (3 - 2 * f)
            p = ph[ki] * (1 - f) + ph[ki + 1] * f; m = am[ki] * (1 - f) + am[ki + 1] * f
            loose = 1 - t
            y = amp * m * math.sin(2 * math.pi * k + p * loose) * (.75 + .35 * loose) + .012 * math.sin(6.1 * k + 3 * loose + seed) * loose
            x = a + (b - a) * s + .25 * amp * math.sin(4 * math.pi * k + p) + .012 * loose * math.sin(k * 1.7 + 5 * t + seed)
            d = off + y
            vs.append({"left": (-W / 2 + d, x, z), "right": (W / 2 - d, x, z), "front": (x, -D + d, z), "back": (x, -d, z)}[wall]); uv.append((s * (b - a) * 2.2, z))
    n = nu + 1; fs = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(nv) for i in range(nu)]
    o = mesh_obj("curtain", vs, fs, mat, True, uv)
    return o


def curtain_rod(wall, a, b, z, mat, off=.09, r=.012):
    W, D = ROOM["W"], ROOM["D"]
    P = lambda t: {"left": (-W / 2 + off, t, z), "right": (W / 2 - off, t, z), "front": (t, -D + off, z)}[wall]
    tube("rod", [P(a), P(b)], r, mat, smooth=False)
    for t in (a, b):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 1.9, location=P(t)); o = bpy.context.object; o.data.materials.append(mat); o.data.shade_smooth()


def rug(size, loc, mat, rot=0., pile=.012, seed=1, round_=False, step=.011, rough=.5):
    """Dense displaced pile, so edges and lighting read as real fibre."""
    sx, sy = size; nx, ny = int(sx / step), int(sy / step); rs = np.random.default_rng(seed)
    X, Y = np.meshgrid(np.linspace(-sx / 2, sx / 2, nx + 1), np.linspace(-sy / 2, sy / 2, ny + 1))
    n1 = rs.random(X.shape); n2 = np.kron(rs.random(((ny + 1) // 6 + 2, (nx + 1) // 6 + 2)), np.ones((6, 6)))[:ny + 1, :nx + 1]
    Z = pile * (.55 + rough * n1 * .6 + .25 * n2); Z += .003 * np.sin(X * 1.7 + 1) * np.cos(Y * 2.1)
    X = X + (rs.random(X.shape) - .5) * step * .8; Y = Y + (rs.random(Y.shape) - .5) * step * .8
    e = np.minimum(np.minimum(np.arange(nx + 1), nx - np.arange(nx + 1))[None, :], np.minimum(np.arange(ny + 1), ny - np.arange(ny + 1))[:, None])
    Z = np.where(e == 0, 0, Z)
    v = np.stack([X, Y, Z], -1).reshape(-1, 3); uv = np.stack([X, Y], -1).reshape(-1, 2)
    i = np.arange(ny)[:, None] * (nx + 1) + np.arange(nx)[None, :]
    f = np.stack([i, i + 1, i + nx + 2, i + nx + 1], -1).reshape(-1, 4)
    if round_:
        c = v[f].mean(1); f = f[(c[:, 0] / (sx / 2)) ** 2 + (c[:, 1] / (sy / 2)) ** 2 < 1]
    me = bpy.data.meshes.new("rug"); me.from_pydata(v.tolist(), [], f.tolist()); me.shade_smooth()
    lay = me.uv_layers.new(name="UVMap"); idx = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", idx)
    lay.data.foreach_set("uv", uv[idx].astype(np.float32).ravel()); me.materials.append(mat)
    o = _link(bpy.data.objects.new("rug", me)); o.location = (loc[0], loc[1], .002); o.rotation_euler = (0, 0, rot); return o


def pillow(size, loc, rot, mat, puff=.075, seed=0):
    """Soft square cushion with pinched corners and wrinkles."""
    n = 44; sx, sy = size; vs, uv = [], []
    for side in (1, -1):
        for j in range(n + 1):
            for i in range(n + 1):
                u, v = i / n * 2 - 1, j / n * 2 - 1
                e = max(0, (1 - abs(u) ** 2.6)) ** .5 * max(0, (1 - abs(v) ** 2.6)) ** .5
                pin = 1 - .07 * (1 - abs(v) ** 2) * abs(u) ** 6; pin2 = 1 - .07 * (1 - abs(u) ** 2) * abs(v) ** 6
                wr = noise.noise(Vector((u * 2.6 + seed, v * 2.6, side * 2))) * .10 + noise.noise(Vector((u * 7 + seed, v * 7, side))) * .025 * (abs(u) + abs(v))
                vs.append((u * sx / 2 * pin, v * sy / 2 * pin2, side * puff * e * (1 + wr * 1.6))); uv.append((u * sx / 2, v * sy / 2))
    m = (n + 1) ** 2; fs = []
    for s in range(2):
        for j in range(n):
            for i in range(n):
                q = [s * m + j * (n + 1) + i, s * m + j * (n + 1) + i + 1, s * m + (j + 1) * (n + 1) + i + 1, s * m + (j + 1) * (n + 1) + i]; fs.append(q if s == 0 else q[::-1])
    o = mesh_obj("pillow", vs, fs, mat, False, uv)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0008); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth()
    o.location = loc; o.rotation_euler = rot; return o


def books(loc, n=3, seed=0, rot=0., w=.27, d=.21, palette=("#d9d2c5", "#2f3437", "#8a4b34", "#e8e4da", "#6d7a70", "#b59a6a")):
    """Stack of coffee-table books. Returns the top height."""
    r = random.Random(seed); z = loc[2]; paper = plain("paper", "#e9e2d2", .8, bump=.4, bump_scale=900)
    for i in range(n):
        h = r.uniform(.018, .036); ww, dd = w * r.uniform(.82, 1), d * r.uniform(.85, 1); a = rot + r.uniform(-.14, .14); c = r.choice(palette)
        cov = plain("cover" + c, c, .45, bump=.1, bump_scale=500)
        for zz in (z + .0015, z + h - .0015): box("cover", (ww, dd, .003), (loc[0], loc[1], zz), cov, (0, 0, a), .0008)
        sp = Matrix.Rotation(a, 3, "Z") @ Vector((-ww / 2 + .0015, 0, 0)); box("spine", (.003, dd, h), (loc[0] + sp.x, loc[1] + sp.y, z + h / 2), cov, (0, 0, a), .0008)
        box("pages", (ww - .009, dd - .008, h - .006), (loc[0], loc[1], z + h / 2), paper, (0, 0, a), 0); z += h
    return z


def shelf_books(x0, x1, y, z, hmax=.28, seed=0, axis="x", palette=None, fill=1., face=-1):
    """Row of upright books between x0 and x1 with spines facing `face` along the other axis."""
    r = random.Random(seed); pal = palette or ("#5b2f28", "#2d3a45", "#c9b793", "#3e4a3b", "#7b6a52", "#e3ddcf", "#8c3b2e", "#1f2326", "#a98a55", "#4f5d68")
    x = x0; paper = plain("paper", "#e9e2d2", .8, bump=.4, bump_scale=900)
    while x < x0 + (x1 - x0) * fill - .05:
        t = r.uniform(.016, .048); h = hmax * r.uniform(.68, .97); d = r.uniform(.15, .21); c = r.choice(pal); lean = r.uniform(-.015, .015)
        cov = plain("cover" + c, c, .5, bump=.1, bump_scale=500)
        def bb(n, t0, t1, d0, d1, z0, z1, m):
            if axis == "x": o = b2(n, x + t0, x + t1, *sorted((y - face * d0, y - face * d1)), z0, z1, m, bev=.0015)
            else: o = b2(n, *sorted((y - face * d0, y - face * d1)), x + t0, x + t1, z0, z1, m, bev=.0015)
            return o
        bb("bk", 0, t, 0, .004, z, z + h, cov); bb("bk", 0, .0025, 0, d, z, z + h, cov); bb("bk", t - .0025, t, 0, d, z, z + h, cov)
        bb("bkp", .0025, t - .0025, .004, d - .004, z + .003, z + h - .004, paper)
        if r.random() < .5:
            g = plain("gilt", (.7, .52, .25), .35, 1.); zz = z + h * r.uniform(.7, .85); bb("bkg", .001, t - .001, -.0006, .002, zz, zz + .006, g)
        x += t + r.uniform(.0005, .002)


# ------------------------------------------------------------------ assets
def _bounds(objs):
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3); dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type not in {"MESH", "CURVE"}: continue
        for c in o.bound_box:
            p = o.matrix_world @ Vector(c)
            for i in range(3): lo[i] = min(lo[i], p[i]); hi[i] = max(hi[i], p[i])
    return lo, hi


def _load(kind, name, pick=None):
    key = (kind, name, pick)
    if key in _cache: return _cache[key]
    before = set(bpy.data.objects)
    if kind == "ph":
        path = os.path.join(PH, "models", name, name + ".blend")
        with bpy.data.libraries.load(path, link=False) as (src, dst): dst.objects = list(src.objects)
        objs = [o for o in dst.objects if o]
    else:
        d = os.path.join(SF, name); f = next(os.path.join(r, x) for r, _, fs in os.walk(d) for x in fs if x.lower().endswith((".glb", ".gltf")))
        bpy.ops.import_scene.gltf(filepath=f); objs = [o for o in bpy.data.objects if o not in before]
        for o in objs:
            for c in list(o.users_collection): c.objects.unlink(o)
    col = bpy.data.collections.new(f"{name}_{pick or ''}")
    sc = bpy.context.scene.collection
    for o in objs: sc.objects.link(o)
    bpy.context.view_layer.update()
    use = [o for o in objs if o.type in {"MESH", "CURVE"} and not o.hide_render and not any(b in o.name for b in ("wdg_", "stash", "LOD1", "LOD2", "geometry_nodes", "LOD3")) and (pick is None or any(p in o.name for p in pick.split("|")))]
    if pick in ("left", "right"):
        lo, hi = _bounds([o for o in objs if o.type == "MESH"]); mid = (lo.x + hi.x) / 2
        use = [o for o in objs if o.type == "MESH" and ((sum(_bounds([o]), Vector()).x / 2 < mid) == (pick == "left"))]
    if not use: raise RuntimeError(f"{name}: nothing matches {pick}: {[o.name for o in objs]}")
    lo, hi = _bounds(use)
    for o in objs: sc.objects.unlink(o)
    for o in use:
        mw = o.matrix_world.copy(); o.constraints.clear(); o.animation_data_clear(); o.parent = None; o.matrix_world = mw; col.objects.link(o)
        o.lightgroup = "lamps"
    col.instance_offset = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)
    _cache[key] = (col, hi - lo)
    print(f"ASSET {name} pick={pick} dims={tuple(round(v, 3) for v in hi - lo)} objs={[o.name for o in objs][:14]}")
    return _cache[key]


def put(name, loc, rot=0., scale=1., height=None, width=None, pick=None, kind=None, tilt=(0, 0)):
    """Place an asset so that the middle of its footprint stands on `loc`. rot in degrees around z."""
    if not os.path.isdir(os.path.join(SF, name)) and not os.path.isdir(os.path.join(PH, "models", name)): print("MISSING ASSET", name); return None
    kind = kind or ("sf" if os.path.isdir(os.path.join(SF, name)) else "ph")
    col, dim = _load(kind, name, pick)
    s = scale if height is None else height / dim.z
    if width is not None: s = width / max(dim.x, dim.y)
    e = _link(bpy.data.objects.new(name, None)); e.instance_type = "COLLECTION"; e.instance_collection = col
    e.location = loc; e.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(rot)); e.scale = (s,) * 3
    e.lightgroup = "lamps"
    return e


def tweak(name, fn, pick=None, kind=None):
    """Edit the materials of a loaded asset: fn(material, principled_node)."""
    kind = kind or ("sf" if os.path.isdir(os.path.join(SF, name)) else "ph")
    col, _ = _load(kind, name, pick)
    for m in {s.material for o in col.objects for s in o.material_slots if s.material}:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED": fn(m, n)


def swap(name, match, mat, pick=None, by="material"):
    """Replace materials of an asset whose material (or object) name contains `match`."""
    col, _ = _load("sf" if os.path.isdir(os.path.join(SF, name)) else "ph", name, pick)
    for o in col.objects:
        for sl in o.material_slots:
            if sl.material and match in (sl.material.name if by == "material" else o.name): sl.link = "OBJECT"; sl.material = mat


def grade(sat=1., val=1., hue=.5, tint=None, rough=None, only=None):
    """Material edit for tweak(): regrade the base colour of a textured asset."""
    def fn(m, p):
        if only and only.lower() not in m.name.lower(): return
        nt = m.node_tree; i = p.inputs["Base Color"]
        h = nt.nodes.new("ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = sat; h.inputs["Value"].default_value = val; h.inputs["Hue"].default_value = hue
        if i.is_linked: nt.links.new(i.links[0].from_socket, h.inputs["Color"])
        else: h.inputs["Color"].default_value = i.default_value
        out = h.outputs[0]
        if tint:
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
            a = [x for x in mx.inputs if x.enabled and x.name == "A"][0]; b = [x for x in mx.inputs if x.enabled and x.name == "B"][0]
            nt.links.new(out, a); b.default_value = srgb(tint); out = [x for x in mx.outputs if x.enabled][0]
        nt.links.new(out, i)
        if rough is not None:
            for l in list(p.inputs["Roughness"].links): nt.links.remove(l)
            p.inputs["Roughness"].default_value = rough
    return fn


# ------------------------------------------------------------------ lights
def kelvin(k):
    """Lamp colour, slightly less saturated than a true black body, as cameras see it."""
    d = (k - 2500) / 500
    return (1., .47 + .09 * d, .19 + .11 * d)


def point(loc, watts, k=2700, radius=.04, group="lamps"):
    l = bpy.data.lights.new("lamp", "POINT"); l.energy = watts; l.color = kelvin(k); l.shadow_soft_size = radius
    o = _link(bpy.data.objects.new("lamp", l)); o.location = loc; o.lightgroup = group; o.visible_camera = False; return o


def spot(loc, target, watts, k=3000, angle=50, blend=1., radius=.03, group="lamps"):
    l = bpy.data.lights.new("spot", "SPOT"); l.energy = watts; l.color = kelvin(k); l.spot_size = math.radians(angle); l.spot_blend = blend; l.shadow_soft_size = radius
    o = _link(bpy.data.objects.new("spot", l)); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.lightgroup = group; o.visible_camera = False; return o


def area(loc, target, sx, sy, watts, k=2900, group="lamps"):
    l = bpy.data.lights.new("area", "AREA"); l.shape = "RECTANGLE"; l.size = sx; l.size_y = sy; l.energy = watts; l.color = kelvin(k)
    o = _link(bpy.data.objects.new("area", l)); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.lightgroup = group; o.visible_camera = False; return o


def suns(am, noon, pm, strength=(6, 6, 6)):
    """Each argument is (azimuth, elevation) in degrees; azimuth is where the sun stands: 0 = +x (right), 90 = behind the hero wall, 180 = left, 270 = behind the viewer."""
    ROOM["suns"] = {}
    for g, ae, s in zip(("sun_am", "sun_noon", "sun_pm"), (am, noon, pm), strength):
        az, el = map(math.radians, ae); d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        l = bpy.data.lights.new(g, "SUN"); l.energy = s; l.angle = math.radians(1.1); o = _link(bpy.data.objects.new(g, l))
        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); o.lightgroup = g; ROOM["suns"][g] = list(d)


def track_light(x, y, z, target, watts, k=3000, angle=38, mat=None, group="art", drop=.12):
    """Ceiling spotlight fixture aimed at `target`."""
    mat = mat or BLACK_METAL(); d = (Vector(target) - Vector((x, y, z - drop))).normalized(); q = d.to_track_quat("-Z", "Y").to_euler()
    cyl("stem", .007, drop, (x, y, z - drop), mat, bev=0)
    c = Vector((x, y, z - drop))
    o = cyl("can", .034, .13, c, mat, bev=.004); o.rotation_euler = q
    for v in o.data.vertices: v.co.z -= .085
    lens = cyl("lens", .028, .002, c, glow((1, .9, .78), 14, "lens"), bev=0); lens.rotation_euler = q; lens.lightgroup = group
    for v in lens.data.vertices: v.co.z -= .0875
    spot(c + d * .1, target, watts, k, angle, .75, .025, group)


# ------------------------------------------------------------------ cameras
def camera(name, loc, target, lens=28, shift_y=0., shift_x=0.):
    """Architectural camera: always level, so verticals stay vertical; reframe with shift."""
    c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_width = 36; c.sensor_fit = "HORIZONTAL"; c.shift_y = shift_y; c.shift_x = shift_x; c.clip_start = .05
    o = _link(bpy.data.objects.new("CAM_" + name, c)); o.location = loc
    d = Vector((target[0] - loc[0], target[1] - loc[1], 0)); o.rotation_euler = (math.pi / 2, 0, math.atan2(-d.x, d.y))
    return o
