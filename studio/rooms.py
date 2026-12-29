"""The interiors. Every builder returns metadata: wall = usable art area [x0, x1, z0, z1], art = default centre (x, z)."""
import math, random
from kit import *

BUILD = {}
def room(f):
    def g(): furnish(); green(); return f()
    BUILD[f.__name__] = g; return f


def green():
    tweak("monstera", grade(sat=.72, val=.62)); tweak("palm", grade(sat=.85, val=.9))
    tweak("chair_velvet", grade(sat=.8, val=.42))


@room
def nordic():
    random.seed(3)
    W, D, H = 5.4, 5.2, 2.75
    wall = pbr("plastered_wall_04", 2.6, paint="#e9e4da", normal=.5, rough=.88)
    floor = pbr("laminate_floor_02", 2.2, rot=0, val=1.18, sat=.8, rough_add=.08)
    ceil = plain("ceil", "#f1eee8", .9)
    win = [dict(wall="left", a=-2.35, b=-.75, z0=.0, z1=2.3), dict(wall="left", a=-4.6, b=-3.0, z0=.0, z1=2.3)]
    shell(W, D, H, floor, wall, ceil, openings=win)
    wp = WHITE_PAINT()
    skirting(wp, .09); oak = pbr("oak_veneer_01", 1.2, val=1.05, sat=.85)
    for w in win: window(w, wp, 2, [.72], frame=.065, bar=.04, casing=.0)
    lin = sheer("#f3efe6", .5)
    for i, (a, b) in enumerate(((-.78, -.32), (-2.85, -2.3), (-3.05, -2.72), (-5.05, -4.5))): curtain("left", b, a, .015, 2.52, lin, 5, .04, .1, seed=i)
    curtain_rod("left", -5.1, -.25, 2.54, BLACK_METAL(), .1, .01)
    # seating
    put("sofa_main", (.15, -.66, 0), 0, width=2.75)
    fab = pbr("rough_linen", .35, paint="#8b8f7c", rough=.95, sheen=.3); fab2 = pbr("waffle_pique_cotton", .4, paint="#cfc2ab", rough=.95, sheen=.3)
    rug((3.0, 2.1), (.15, -1.75), pbr("curly_teddy_natural", .8, val=1.05, sat=.5, rough=1, sheen=.3), pile=.02)
    put("modern_arm_chair_01", (1.95, -2.05, .0), -62)
    # round oak table
    lathe("top", [(0, .36), (.41, .36), (.425, .368), (.425, .384), (.415, .392), (0, .392)], (.1, -1.7, 0), oak, flat=True)
    for i in range(3):
        a = i * 2.094 + .5; cyl("leg", .016, .37, (.1 + .29 * math.cos(a), -1.7 + .29 * math.sin(a), 0), oak, r2=.022)
    z = books((.0, -1.62, .393), 2, 5, .3); put("ceramic_vase_04", (.27, -1.78, .393), 30, .62); put("wooden_bowl_02", (-.02, -1.6, z), 0, .8)
    put("floor_lamp", (-1.72, -.5, 0), 0, height=1.62); point((-1.72, -.5, 1.42), 28, 2700, .07)
    put("plant_a", (2.22, -.62, 0), 40, height=1.6)
    spot((.1, -1.5, H - .03), (.1, 0, 1.55), 30, 3000, 95, group="art")
    area((.8, -2.6, H - .02), (.8, -2.6, 0), .5, .5, 26)
    suns((198, 24), (215, 46), (203, 13))
    camera("front", (.1, -4.7, 1.25), (.1, 0), 26, .03); camera("left", (-1.9, -4.3, 1.3), (.55, 0), 26, .02)
    camera("right", (2.25, -3.9, 1.3), (-.45, 0), 24, .02); camera("close", (1.05, -2.7, 1.45), (.1, 0), 25, -.05)
    return dict(name="Nordic Living", blurb="Pale oak, linen and soft northern light", wall=[-2.2, 2.1, .95, 2.6], art=[.15, 1.62], wall_albedo=.78,
                exterior=dict(day=dict(hdri="suburban_garden", yaw=0), night=dict(hdri="satara_night", yaw=0)))


# ------------------------------------------------------------------ shared pieces
def furnish():
    """Shared material fixes for downloaded assets: glowing lampshades, calmer colours."""
    linen = shade("#efe6d6", .5, "shadecloth")
    if os.path.isdir(os.path.join(SF, "table_lamp")): swap("table_lamp", "fabric_white", linen, "left"); swap("table_lamp", "white_int", linen, "left")
    swap("floor_lamp", "Fabric_Curtain", linen); swap("floor_lamp_brass", "defaultMaterial.004", linen, by="object")


def lamp(loc, rot=0, height=.5):
    e = put("table_lamp", loc, rot, height=height, pick="left"); return e


def beams(n, axis, mat, size=(.16, .2), z=None, lo=None, hi=None):
    W, D, H = ROOM["W"], ROOM["D"], ROOM["H"]; z = z or H
    for i in range(n):
        if axis == "x": y = -D * (i + .5) / n; b2("beam", -W / 2, W / 2, y - size[0] / 2, y + size[0] / 2, z - size[1], z, mat, bev=.008)
        else: x = -W / 2 + W * (i + .5) / n; b2("beam", x - size[0] / 2, x + size[0] / 2, -D, 0, z - size[1], z, mat, bev=.008)


def slats(x0, x1, z0, z1, mat, back, y=0, w=.028, gap=.016, d=.03):
    b2("slatback", x0, x1, y - .012, y, z0, z1, back, bev=0); x = x0
    while x + w <= x1 + .001: b2("slat", x, x + w, y - .012 - d, y - .012, z0, z1, mat, bev=.002, uvrot=math.pi / 2); x += w + gap


def shelving(x0, x1, z1, mat, seed, cols=1, depth=.32, base=.62, rows=5, fill=.86, props=()):
    """Built-in bookcase standing against the hero wall."""
    t = .028; b2("side", x0, x0 + t, -depth, 0, 0, z1, mat, uvrot=math.pi / 2); b2("side", x1 - t, x1, -depth, 0, 0, z1, mat, uvrot=math.pi / 2)
    b2("backp", x0, x1, -.012, 0, 0, z1, mat, bev=0); b2("cab", x0, x1, -depth - .05, 0, .07, base, mat); b2("plinth", x0 + .02, x1 - .02, -depth, 0, 0, .07, mat); b2("topb", x0 - .02, x1 + .02, -depth - .03, 0, z1, z1 + .05, mat)
    b2("ctop", x0 - .015, x1 + .015, -depth - .07, 0, base, base + .03, mat)
    n = max(1, round((x1 - x0) / .55)); br = BRASS()
    for i in range(n):
        a = x0 + (x1 - x0) * i / n; b = x0 + (x1 - x0) * (i + 1) / n; b2("door", a + .006, b - .006, -depth - .07, -depth - .05, .09, base - .02, mat, uvrot=math.pi / 2)
        cyl("knob", .011, .02, ((a + b) / 2 + (.16 if i % 2 == 0 else -.16), -depth - .07, base - .1), br, rot=(math.pi / 2, 0, 0))
    r = random.Random(seed); h = (z1 - base - .03) / rows
    for k in range(rows):
        z = base + .03 + h * k
        if k: b2("shelf", x0 + t, x1 - t, -depth, -.012, z - t, z, mat)
        a = x0 + t + .01; b = x1 - t - .01
        if r.random() < .35: m = a + (b - a) * r.uniform(.5, .7); shelf_books(a, m, -depth + .04, z, h * .82, seed * 31 + k); props and put(r.choice(props), ((m + b) / 2, -depth / 2 - .02, z), r.uniform(-40, 40), height=min(h * .68, .26))
        else: shelf_books(a, b, -depth + .04, z, h * .82, seed * 31 + k, fill=r.uniform(fill, 1))


PENDANTS = []   # objects of lamps that hang between the front camera and the wall; render.py hides them in that view, their light stays


def hanging(build):
    def f(*a, **k):
        old = set(bpy.data.objects); build(*a, **k); PENDANTS.extend(o for o in bpy.data.objects if o not in old and o.type != "LIGHT")
    return f


@hanging
def pendant_dome(x, y, z, r, mat, inner, watts, k=2700, H=None):
    H = H or ROOM["H"]; p = [(.02, .16), (r * .35, .15), (r * .72, .10), (r * .95, .03), (r, 0)]
    lathe("dome", p + [(r - .004, 0), (r * .94, .028), (r * .70, .094), (r * .34, .143), (.02, .15)], (x, y, z), mat, 72)
    tube("cord", [(x, y, z + .15), (x, y, H)], .003, plain("cord", "#151515", .6), smooth=False); cyl("rose", .05, .025, (x, y, H - .025), mat)
    s = glow(kelvin(k), 6, "bulb"); bpy.ops.mesh.primitive_uv_sphere_add(radius=.035, location=(x, y, z + .065)); o = bpy.context.object; o.data.materials.append(s); o.data.shade_smooth(); o.lightgroup = "lamps"; o.visible_shadow = False
    point((x, y, z + .03), watts, k, .035)


@hanging
def paper_lantern(x, y, z, r, watts, k=2700):
    p = [(max(.02, r * math.sin(t)) * (1 + .012 * (i % 2)), r * -.86 * math.cos(t)) for i, t in enumerate([math.pi * j / 44 for j in range(45)])]
    lathe("lantern", p, (x, y, z), shade("#fbf3e2", .62, "washi"), 72); tube("cord", [(x, y, z + r * .8), (x, y, ROOM["H"])], .003, plain("cord", "#151515", .6), smooth=False)
    point((x, y, z), watts, k, r * .35)


def globe_sconce(x, z, watts, r=.075, k=2700, y=0):
    br = BRASS(); cyl("plate", .05, .015, (x, y, z), br, rot=(math.pi / 2, 0, 0)); tube("arm", [(x, y - .01, z), (x, y - .09, z), (x, y - .1, z + .03)], .008, br); cyl("cup", .028, .03, (x, y - .1, z + .03), br)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=(x, y - .1, z + .055 + r)); o = bpy.context.object; o.data.materials.append(shade("#fff6e8", .75, "opal")); o.data.shade_smooth()
    point((x, y - .1, z + .055 + r), watts, k, .03)


def picture_light(cx, z, w=.5, watts=12, group="art"): spot((cx, -.9, z), (cx, 0, z - .9), watts, 3000, 100, 1, .05, group)


def low_table(x0, x1, y0, y1, h, mat, t=.045, leg=.06):
    b2("lt", x0, x1, y0, y1, h - t, h, mat, bev=.006)
    for a in (x0 + .08, x1 - .08 - leg):
        for b in (y0 + .06, y1 - .06 - leg): b2("ltl", a, a + leg, b, b + leg, 0, h - t, mat, uvrot=math.pi / 2)


def pot(x, y, r, h, mat, soil=True):
    lathe("pot", [(0, 0), (r * .74, 0), (r * .8, .012), (r, h - .02), (r, h), (r - .02, h), (r - .025, h - .06), (0, h - .06)], (x, y, 0), mat, 64, flat=True)
    if soil: cyl("soil", r - .026, .01, (x, y, h - .065), plain("soil", "#2a1f17", .95, bump=1, bump_scale=60), bev=0)


# ------------------------------------------------------------------ rooms
@room
def gallery():
    random.seed(4); W, D, H = 9.0, 9.0, 4.0
    wall = pbr("plastered_wall_04", 3.0, paint="#efeeeb", normal=.35, rough=.92); ceil = plain("ceil", "#efeeec", .95)
    floor = pbr("concrete_floor_worn_001", 3.6, val=1.75, sat=.4, rough_add=-.1, normal=.5, coat=.15)
    win = [dict(wall="left", a=-7.6, b=-3.6, z0=0, z1=3.1)]; sky = [(-3.1, 3.1, -5.0, -3.7), (-3.1, 3.1, -7.9, -6.6)]
    shell(W, D, H, floor, wall, ceil, openings=win, skylights=sky)
    window(win[0], BLACK_METAL(), 3, 1, frame=.05, bar=.045)
    for x0, x1, y0, y1 in sky:
        b2("laylight", x0 - .05, x1 + .05, y0 - .05, y1 + .05, H + .46, H + .465, shade("#ffffff", .9, "laylight"), bev=0); portal_at(((x0 + x1) / 2, (y0 + y1) / 2, H + .55), (0, 0, -1), x1 - x0, y1 - y0)
        for i in range(1, 5): b2("lbar", x0 + (x1 - x0) * i / 5 - .02, x0 + (x1 - x0) * i / 5 + .02, y0, y1, H + .38, H + .455, plain("ceil", "#efeeec", .95), bev=0)
    skirting(plain("shadowgap", "#1b1b1b", .7), .018, .003)
    bl = BLACK_METAL(); b2("rail", -3.6, 3.6, -2.42, -2.385, H - .035, H, bl)
    for x in (-3.4, -2.1, -.9, .9, 2.1, 3.4): track_light(x, -2.4, H - .03, (x * 1.05, 0, 1.3), 60, 3000, 100, group="lamps")
    for x in (-.3, .3): track_light(x, -2.4, H - .03, (x * .5, 0, 1.5), 70, 3000, 72)
    b2("rail", -3.6, 3.6, -6.05, -6.015, H - .035, H, bl)
    for x in (-2, 0, 2): track_light(x, -6.03, H - .03, (x * 1.6, -8.9, 1.5), 60, 3000, 60, group="lamps")
    oak = pbr("oak_veneer_01", 1.4, val=1.05, sat=.85)
    for i in range(7): b2("benchslat", -.95, .95, -3.62 + i * .066, -3.62 + i * .066 + .056, .40, .44, oak, bev=.004)
    for x in (-.72, .72): b2("benchleg", x - .012, x + .012, -3.6, -3.18, 0, .40, bl); b2("benchrail", x - .03, x + .03, -3.6, -3.18, .39, .40, bl)
    pl = plain("plinth", "#eeedea", .8); b2("plinth", 3.05, 3.42, -1.55, -1.18, 0, 1.02, pl, bev=.002); put("bronze_whale_statue", (3.235, -1.365, 1.02), -35, height=.42)
    suns((195, 30), (215, 50), (200, 15), (5, 5, 5))
    camera("front", (0, -8.3, 1.5), (0, 0), 23, .12); camera("left", (-3.3, -6.6, 1.5), (.6, 0), 24, .08); camera("right", (3.4, -6.3, 1.5), (-.9, 0), 23, .09); camera("close", (-1.15, -3.0, 1.6), (.12, 0), 26, -.05)
    return dict(name="White Cube", blurb="Contemporary gallery with skylights and track lights", wall=[-4.0, 2.8, .35, 3.5], art=[0, 1.58], wall_albedo=.84,
                look=dict(lamps=2.2),
                exterior=dict(day=dict(hdri="killesberg_park", yaw=0), night=dict(hdri="courtyard_night", yaw=30)))


@room
def loft():
    random.seed(5); W, D, H = 7.4, 6.6, 3.7
    brick = pbr("red_brick", 2.0, val=.95, sat=.82, normal=1.1); floor = pbr("wood_floor_worn", 2.4, val=.62, sat=.7, rough_add=.08, rot=math.pi / 2)
    wall = pbr("plastered_wall_04", 2.6, paint="#d9d6cf", normal=1, rough=.9); ceil = pbr("dark_wooden_planks", 2.4, val=.9)
    win = [dict(wall="right", a=-3.0, b=-.7, z0=.75, z1=3.15), dict(wall="right", a=-5.9, b=-3.6, z0=.75, z1=3.15)]
    shell(W, D, H, floor, wall, ceil, hero=brick, openings=win)
    bm = BLACK_METAL()
    for w in win: window(w, bm, 5, 4, frame=.05, bar=.022, inset=.16, sill=.05)
    for y in (-1.3, -3.6, -5.8): b2("ib", -W / 2, W / 2, y - .008, y + .008, H - .3, H, bm); b2("ib", -W / 2, W / 2, y - .08, y + .08, H - .30, H - .285, bm); b2("ib", -W / 2, W / 2, y - .08, y + .08, H - .015, H, bm)
    st = plain("duct", (.55, .56, .57), .38, 1., var=.1, bump=.1, bump_scale=8)
    o = cyl("duct", .19, D, (-2.9, 0, H - .55), st, rot=(math.pi / 2, 0, 0), seg=64)
    for i in range(8): cyl("ring", .198, .03, (-2.9, -.3 - i * .85, H - .55), st, rot=(math.pi / 2, 0, 0), seg=64)
    skirting(plain("dskirt", "#2a2826", .6), .12, .018, walls=("left", "right", "front"))
    rug((3.3, 2.3), (-.1, -2.0), pbr("poly_wool_herringbone", .5, val=1.4, sat=.5, rough=1, sheen=.2), pile=.009)
    tweak("sofa_02", grade(sat=1.5, val=1.9, tint="#c98d5c")); put("sofa_02", (-.15, -.68, 0), 0, width=2.3)
    put("industrial_coffee_table", (-.15, -1.95, 0), 2, .98); z = books((-.27, -1.92, .627), 3, 9, .2); put("potted_plant_04", (.08, -2.02, .627), 0, .85)
    put("steel_frame_shelves_03", (-3.28, -2.6, 0), 90, .95); put("mid_century_lounge_chair", (2.05, -2.0, .0), -58, .92)
    put("palm", (2.75, -.7, 0), 0, height=2.0); put("wooden_stool_01", (1.55, -.62, 0), 20)
    shelf_books(-3.35, -2.65, 0, 0, .1) if False else None
    for x in (-1.0, .75): put("hanging_industrial_lamp", (x, -2.1, H - 1.36), 0, 1.0); point((x, -2.1, H - 1.36 - .02), 40, 2600, .05)
    put("floor_lamp", (-1.8, -.55, 0), 20, height=1.6); point((-1.8, -.55, 1.4), 24, 2600, .07)
    spot((-.15, -1.45, H - .32), (-.15, 0, 1.75), 60, 3000, 95, group="art")
    suns((338, 26), (318, 42), (345, 13), (6, 6, 7))
    camera("front", (-.1, -5.9, 1.3), (-.1, 0), 27, .06); camera("left", (-2.6, -4.7, 1.35), (.8, 0), 24, .05); camera("right", (2.35, -4.4, 1.35), (-.7, 0), 25, .05); camera("close", (.95, -3.1, 1.6), (-.1, 0), 26, -.05)
    return dict(name="Brick Loft", blurb="Old factory brick, steel windows and worn leather", wall=[-2.3, 2.2, .95, 3.2], art=[-.1, 1.78], wall_albedo=.28, look=dict(exposure=1.1),
                exterior=dict(day=dict(hdri="canary_wharf", yaw=0), night=dict(hdri="shanghai_bund", yaw=0)))


@room
def salon():
    random.seed(6); W, D, H = 6.2, 5.8, 3.4
    wall = pbr("plastered_wall_04", 3, paint="#e3dfd5", normal=.25, rough=.62); ceil = plain("ceil", "#f2efe9", .9); wp = plain("trim", "#eae6dc", .45, var=.06)
    floor = pbr("herringbone_parquet", 1.7, val=.95, sat=.9, rough_add=.02, coat=.1)
    win = [dict(wall="left", a=-2.45, b=-1.15, z0=0, z1=2.75), dict(wall="left", a=-4.75, b=-3.45, z0=0, z1=2.75)]
    shell(W, D, H, floor, wall, ceil, openings=win)
    for w in win: window(w, wp, 2, [.24, .5, .76], frame=.07, bar=.032, casing=.09)
    skirting(wp, .2, .022, fancy=True); crown(wp, .2)
    panel("back", -1.72, 1.72, 1.0, 2.98, wp); panel("back", -2.9, -1.92, 1.0, 2.98, wp); panel("back", 1.92, 2.9, 1.0, 2.98, wp)
    panel("back", -1.72, 1.72, .3, .84, wp); panel("back", -2.9, -1.92, .3, .84, wp); panel("back", 1.92, 2.9, .3, .84, wp)
    for a, b in ((-1.4, -.2), (-5.6, -4.45), ): panel("right", a, b, 1.0, 2.98, wp); panel("right", a, b, .3, .84, wp)
    chair = [(0, 0), (.012, 0), (.02, .012), (.028, .02), (.028, .04), (.014, .05), (0, .055)]
    for w_ in ("back", "right"): extrude_profile("rail", chair, w_, -W / 2 if w_ == "back" else -D, W / 2 if w_ == "back" else 0, .9, wp)
    lathe("rose", [(0, 0), (.34, 0), (.36, -.012), (.33, -.03), (.27, -.022), (.22, -.034), (.12, -.04), (.08, -.06), (0, -.06)], (0, -2.5, H), wp, 96)
    put("Chandelier_02", (0, -2.5, H - 1.1), 0, 1.25)
    for i in range(6): a = i * math.pi / 3; point((.3 * math.cos(a), -2.5 + .3 * math.sin(a), H - .72), 9, 2600, .03)
    velvet = pbr("velour_velvet", .5, paint="#5d6b62", rough=.8, sheen=.8)
    for i, (a, b) in enumerate(((-.98, -.62), (-2.98, -2.62), (-3.28, -2.98), (-5.28, -4.92))): curtain("left", a, b, .01, 3.0, velvet, 5, .045, .12, seed=i + 3)
    curtain_rod("left", -5.4, -.5, 3.02, BRASS(), .12, .014)
    rug((3.4, 2.4), (.05, -1.95), pbr("hessian_230", .5, paint="#c7bba4", rough=1), pile=.008, step=.014)
    tweak("Sofa_01", grade(1, 1.1)); put("Sofa_01", (0, -.6, 0), 0, 1.25); put("ArmChair_01", (1.85, -1.85, 0), -65); put("ArmChair_01", (-1.75, -2.05, 0), 58)
    marble = pbr("marble_01", 1.2, val=1.15, sat=.5, rough=.18)
    lathe("ttop", [(0, .41), (.44, .41), (.455, .418), (.455, .432), (.44, .44), (0, .44)], (.05, -1.9, 0), marble, 96, flat=True); br = BRASS()
    for i in range(4): a = i * math.pi / 2 + .5; tube("tl", [(.05 + .36 * math.cos(a), -1.9 + .36 * math.sin(a), 0), (.05 + .36 * math.cos(a), -1.9 + .36 * math.sin(a), .41)], .009, br, smooth=False)
    tube("tr", [(.05 + .36 * math.cos(t), -1.9 + .36 * math.sin(t), .06) for t in [i * math.pi / 8 for i in range(16)]], .007, br, True)
    z = books((-.05, -1.85, .44), 2, 14, .4); put("vase_dried", (.2, -1.98, .44), 0, height=.5); put("brass_goblets", (-.05, -2.12, .44), 0, .5, pick="goblet_01")
    put("fireplace", (W / 2 - .19, -2.85, 0), 180, width=1.6)
    put("side_table_tall_01", (-1.55, -.42, 0), 0, .8); put("marble_bust_01", (-1.55, -.42, .605), 15, .75)
    lamp((1.5, -.42, .56), 0, height=.55); put("side_table_tall_01", (1.5, -.42, 0), 0, .74); point((1.5, -.42, .98), 14, 2600, .05)
    spot((0, -1.5, H - .03), (0, 0, 1.85), 50, 3000, 95, group="art")
    suns((205, 26), (222, 44), (203, 13), (6, 6, 7))
    camera("front", (0, -5.4, 1.35), (0, 0), 25, .08); camera("left", (-1.95, -4.6, 1.4), (.75, 0), 25, .06); camera("right", (2.2, -4.5, 1.4), (-.6, 0), 24, .06); camera("close", (-.95, -2.9, 1.55), (.05, 0), 26, -.05)
    return dict(name="Paris Salon", blurb="Haussmann mouldings, herringbone and tall French windows", wall=[-1.66, 1.66, 1.06, 2.92], art=[0, 1.95], wall_albedo=.72,
                exterior=dict(day=dict(hdri="urban_street_01", yaw=95, pitch=9), night=dict(hdri="viale_giuseppe_garibaldi", yaw=0, pitch=7)))


@room
def bedroom():
    random.seed(7); W, D, H = 4.9, 4.7, 2.75
    wall = pbr("clay_plaster", 2.4, paint="#cdbda8", normal=.35, rough=.92); ceil = plain("ceil", "#f1ece4", .92); side = pbr("plastered_wall_04", 2.6, paint="#e6ddd0", normal=.5, rough=.9)
    floor = pbr("laminate_floor_03", 2.2, val=1.05, sat=.75, rough_add=.08); oak = pbr("oak_veneer_01", 1.2, sat=.85)
    win = [dict(wall="right", a=-3.5, b=-1.2, z0=.45, z1=2.35)]
    shell(W, D, H, floor, side, ceil, hero=wall, openings=win); wp = WHITE_PAINT(); skirting(wp, .08); window(win[0], oak, 3, 1, frame=.06, bar=.05, sill=.06)
    lin = sheer("#efe6d8", .6); hv = pbr("rough_linen", .5, paint="#b7a48c", rough=.95, sheen=.2)
    curtain("right", -1.3, -.75, .01, 2.56, hv, 6, .045, .13, seed=1); curtain("right", -4.35, -3.55, .01, 2.56, hv, 7, .045, .13, seed=2); curtain("right", -2.0, -1.2, .01, 2.55, lin, 8, .03, .06, seed=4)
    curtain_rod("right", -4.5, -.6, 2.58, BRASS(), .13, .011)
    rug((3.0, 2.0), (0, -2.1), pbr("curly_teddy_natural", .8, sat=.6, rough=1, sheen=.3), pile=.02)
    put("bed", (0, -1.16, 0), 0, width=2.3); tweak("bed", grade(sat=.55, val=1.35)); put("bench_soft", (0, -2.62, 0), 0)
    for x in (-1.42, 1.42):
        b2("ns", x - .24, x + .24, -.44, -.04, .16, .5, oak); b2("nsd", x - .22, x + .22, -.452, -.44, .18, .325, oak); b2("nsd", x - .22, x + .22, -.452, -.44, .335, .48, oak)
        for a in (-.2, .2):
            for b in (-.40, -.08): cyl("nl", .012, .16, (x + a, b, 0), oak)
        lamp((x, -.22, .5), 0, height=.46); point((x, -.22, .84), 11, 2600, .05)
    books((1.3, -.36, .5), 2, 2, .2, .2, .14); put("ceramic_vase_03", (-1.56, -.34, .5), 20, .5)
    put("palm", (-2.05, -1.5, 0), 0, height=1.6)
    spot((0, -1.5, H - .03), (0, 0, 1.6), 28, 3000, 95, group="art"); area((0, -2.8, H - .02), (0, -2.8, 0), .4, .4, 14)
    suns((338, 22), (318, 42), (336, 11), (6, 6, 7))
    camera("front", (0, -4.35, 1.3), (0, 0), 25, .03); camera("left", (-1.9, -4.0, 1.35), (.6, 0), 25, .02); camera("right", (1.95, -3.9, 1.35), (-.55, 0), 24, .02); camera("close", (-.85, -2.7, 1.5), (.05, 0), 26, -.05)
    return dict(name="Linen Bedroom", blurb="Clay walls, soft bedding and slow mornings", wall=[-1.95, 1.95, 1.12, 2.6], art=[0, 1.72], wall_albedo=.52,
                exterior=dict(day=dict(hdri="studio_garden", yaw=0), night=dict(hdri="courtyard_night", yaw=0)))


@room
def japandi():
    random.seed(8); W, D, H = 5.8, 5.2, 2.6
    wall = pbr("beige_wall_001", 1.8, paint="#d8cbb5", normal=1.2, rough=.95); hin = pbr("oak_veneer_01", 1.4, val=1.1, sat=.75); dark = pbr("smoked_walnut_veneer", 1.4, val=.7)
    floor = pbr("hinoki_planks", 2.0, val=.92, sat=.7, rough_add=.1); ceil = pbr("oak_veneer_03", 1.6, val=.95, sat=.9)
    win = [dict(wall="left", a=-4.3, b=-.55, z0=0, z1=2.12)]
    shell(W, D, H, floor, wall, ceil, openings=win)
    # shoji screens, one slid open towards the garden
    window(win[0], hin, 1, 1, frame=.05, inset=.24)
    paper = shade("#fbf6ea", .72, "shoji"); x = -W / 2 - .06
    for k, (a, b, off) in enumerate(((-1.5, -.55, 0), (-2.44, -1.49, .04), (-4.3, -3.35, 0))):
        X = x - off; b2("sp", X - .012, X - .010, a + .03, b - .03, .1, 2.05, paper, bev=0)
        for y in (a, b - .035): b2("sf", X - .025, X + .012, y, y + .035, 0, 2.12, hin, uvrot=math.pi / 2)
        for z, h in ((0, .1), (2.05, .07)): b2("sf", X - .024, X + .011, a + .035, b - .035, z, z + h, hin)
        for i in range(1, 4): y = a + (b - a) * i / 4; b2("sb", X - .012, X + .004, y - .006, y + .006, .1, 2.05, hin, bev=.001)
        for i in range(1, 7): z = .1 + 1.95 * i / 7; b2("sb", X - .012, X + .003, a + .03, b - .03, z - .006, z + .006, hin, bev=.001)
    for y in (-4.32, -.53): b2("post", -W / 2 - .02, -W / 2 + .07, y - .05, y + .05, 0, H, hin, uvrot=math.pi / 2)
    b2("lintel", -W / 2 - .02, -W / 2 + .05, -D, 0, 2.12, 2.2, hin)
    beams(9, "y", hin, (.05, .06)); skirting(hin, .05, .012)
    tat = pbr("hessian_230", .35, paint="#b9ab7c", rough=.95); edge = plain("tedge", "#2f3329", .9)
    for i in range(2):
        for j in range(2):
            x0 = -1.0 + i * 1.32 - .2; y0 = -3.1 + j * .93; b2("tatami", x0, x0 + 1.3, y0, y0 + .91, 0, .028, tat, bev=.003); b2("te", x0, x0 + 1.3, y0, y0 + .03, .0, .0292, edge, bev=.001); b2("te", x0, x0 + 1.3, y0 + .88, y0 + .91, .0, .0292, edge, bev=.001)
    low_table(-.75, .75, -2.45, -1.75, .36, dark, .05); put("tea_set_01", (.02, -2.08, .36), 25, .8)
    zab = pbr("rough_linen", .4, paint="#59605a", rough=.95, sheen=.2); zab2 = pbr("rough_linen", .4, paint="#a5835f", rough=.95, sheen=.2)
    for x, y, m, a in ((-.4, -2.86, zab, .05), (.45, -2.84, zab2, -.08), (.3, -1.42, zab, .1)): pillow((.58, .56), (x, y, .075), (0, 0, a), m, .055, x)
    b2("bench", -1.75, 1.75, -.46, -.06, .27, .33, hin, bev=.006)
    for x in (-1.6, 0, 1.6): b2("bl", x - .03, x + .03, -.42, -.10, 0, .27, hin)
    put("vase_dried", (1.35, -.26, .33), 0, height=.72); z = books((-1.25, -.26, .33), 3, 4, .0, .25, .19); put("carved_wooden_plate", (-1.25, -.26, z), 0, .7); put("ceramic_vase_02", (-.72, -.26, .33), 0, .72)
    put("plant_b", (2.35, -.75, 0), 60, height=1.7)
    paper_lantern(.0, -2.1, 1.98, .27, 45); put("wooden_lantern_01", (2.0, -1.9, 0), -30, .9); area((1.6, -3.8, H - .07), (1.6, -3.8, 0), .3, .3, 12)
    spot((0, -1.4, H - .08), (0, 0, 1.5), 26, 3000, 95, group="art")
    suns((200, 24), (218, 44), (203, 12), (6, 6, 7))
    camera("front", (0, -4.85, 1.2), (0, 0), 26, .02); camera("left", (-1.85, -4.4, 1.2), (.65, 0), 25, .02); camera("right", (2.3, -4.0, 1.2), (-.7, 0), 23, .02); camera("close", (.95, -2.8, 1.35), (0, 0), 26, -.05)
    return dict(name="Japandi Tea Room", blurb="Shoji screens, tatami and quiet timber", wall=[-2.4, 1.9, .75, 2.45], art=[0, 1.45], wall_albedo=.6,
                exterior=dict(day=dict(hdri="killesberg_park", yaw=90), night=dict(hdri="courtyard_night", yaw=0)))


@room
def library():
    random.seed(9); W, D, H = 5.8, 5.4, 3.0; g = "#2f4038"
    wall = pbr("plastered_wall_04", 3, paint=g, normal=.06, rough=.8); trim = plain("gtrim", g, .42, var=.06); ceil = plain("ceil", "#e9e4d8", .9)
    floor = pbr("herringbone_parquet", 1.6, val=.55, sat=.85, rough_add=-.02, coat=.15)
    win = [dict(wall="left", a=-3.3, b=-1.7, z0=.5, z1=2.55)]
    shell(W, D, H, floor, wall, ceil, openings=win); window(win[0], trim, 2, [.33, .66], frame=.06, bar=.03, casing=.09, sill=.05); skirting(trim, .16, .02, fancy=True); crown(trim, .14)
    props = ("ceramic_vase_02", "brass_vase_03", "mantel_clock_01", "horse_statue_01", "marble_bust_01", "ceramic_vase_04", "concrete_cat_statue")
    shelving(-2.9, -1.62, 2.72, trim, 3, props=props); shelving(1.62, 2.9, 2.72, trim, 4, props=props)
    vel = pbr("velour_velvet", .5, paint="#7b4a32", rough=.8, sheen=.7)
    curtain("left", -1.62, -1.2, .01, 2.76, vel, 5, .045, .12, seed=1); curtain("left", -3.85, -3.4, .01, 2.76, vel, 5, .045, .12, seed=2); curtain_rod("left", -4.0, -1.05, 2.78, BRASS(), .12, .013)
    rug((3.1, 2.3), (.1, -2.0), pbr("poly_wool_herringbone", .6, paint="#7a4030", rough=1), pile=.008)
    put("sofa_02", (0, -.72, 0), 0, width=2.15); tweak("sofa_02", grade(sat=1.2, val=1.6, tint="#a9683f"))
    put("mid_century_lounge_chair", (1.75, -2.15, 0), -55, .92); wal = pbr("walnut_veneer", 1.2, val=.8)
    put("modern_coffee_table_01", (.05, -1.95, 0), 0); z = books((-.2, -1.92, .392), 3, 21, .1); put("chess_set", (.3, -1.98, .392), 12, .62)
    put("floor_lamp_brass", (-1.35, -.5, 0), 0, height=1.55); point((-1.35 + .14, -.5, 1.36), 20, 2600, .05)
    put("side_table_tall_01", (1.3, -.55, 0), 0, .72); lamp((1.3, -.55, .548), 0, height=.5); point((1.3, -.55, .92), 15, 2500, .05)
    put("monstera", (-2.3, -1.15, 0), 0, height=1.35)
    area((0, -3.2, H - .02), (0, -3.2, 0), .4, .4, 16)
    for x in (-.45, .45): spot((x, -1.4, H - .03), (x * .4, 0, 1.8), 26, 2900, 90, group="art")
    suns((203, 26), (222, 42), (204, 13), (7, 7, 8))
    camera("front", (0, -5.0, 1.35), (0, 0), 26, .05); camera("left", (-1.7, -4.7, 1.4), (.6, 0), 26, .04); camera("right", (2.1, -4.3, 1.4), (-.55, 0), 24, .04); camera("close", (.8, -2.9, 1.55), (0, 0), 26, -.05)
    return dict(name="Green Library", blurb="Deep green panelling, books and lamplight", wall=[-1.5, 1.5, 1.0, 2.78], art=[0, 1.8], wall_albedo=.055, look=dict(exposure=1.15, sun=.24),
                exterior=dict(day=dict(hdri="urban_street_01", yaw=100, pitch=9), night=dict(hdri="viale_giuseppe_garibaldi", yaw=120, pitch=7)))


@room
def concrete():
    random.seed(10); W, D, H = 8.0, 6.8, 3.0
    wall = pbr("concrete_wall_008", 3.0, val=1.15, sat=.35, normal=.8); floor = pbr("concrete_floor_worn_001", 3.2, val=1.15, sat=.3, rough_add=-.12, coat=.1); wal = pbr("walnut_veneer", 1.4, val=.9)
    win = [dict(wall="right", a=-6.4, b=-.5, z0=0, z1=2.75)]
    shell(W, D, H, floor, wall, plain("ceil", "#d8d5cf", .9), openings=win); window(win[0], BLACK_METAL(), 3, 1, frame=.05, bar=.05, inset=.06)
    j = plain("joint", "#4a4947", .95); hole = plain("tie", "#38373500"[:7], .95)
    for i in range(1, 5): x = -W / 2 + i * 1.6; b2("joint", x - .003, x + .003, -.0012, .001, 0, H, j, bev=0)
    b2("joint", -W / 2, W / 2, -.0012, .001, 1.497, 1.503, j, bev=0)
    x = -W / 2; i = 0
    while x < W / 2 - .01: b2("cslat", x, x + .06, -D, 0, H - .07, H - .03, wal, bev=.002, uvrot=math.pi / 2); x += .085
    sheerc = sheer("#e9e7e2", .5); curtain("right", -.55, -.1, .01, 2.9, sheerc, 7, .04, .16, seed=2); curtain("right", -6.75, -6.2, .01, 2.9, sheerc, 8, .04, .16, seed=3)
    rug((3.8, 2.6), (-.5, -2.1), pbr("rough_linen", .4, paint="#b9b2a5", rough=1), pile=.012)
    put("sofa_dark", (-.55, -.85, 0), 180, width=2.7)
    st = pbr("marble_01", 1.4, paint="#cbbba3", rough=.55, normal=.4)
    lathe("ct", [(0, 0), (.30, 0), (.33, .02), (.35, .28), (.52, .30), (.54, .315), (.54, .345), (.525, .36), (0, .36)], (-.75, -2.2, 0), st, 96, flat=True); lathe("ct2", [(0, 0), (.24, 0), (.25, .012), (.25, .455), (.24, .47), (0, .47)], (.05, -1.95, 0), wal, 80, flat=True)
    books((-.9, -2.12, .36), 3, 31, .3, .32, .25); put("wooden_bowl_01", (-.55, -2.35, .36), 0, .9); put("ceramic_vase_01", (.05, -1.95, .47), 0, .8)
    put("chair_boucle", (1.6, -2.35, 0), -62, width=.86); put("plant_b", (2.95, -.85, 0), 10, height=2.1); put("floor_lamp", (-2.5, -.7, 0), 0, height=1.65); point((-2.5, -.7, 1.45), 32, 2700, .07)
    for x in (-3, -1, 1): area((x, -3.6, H - .08), (x, -3.6, 0), .12, .12, 14)
    for x in (-.95, .1): track_light(x, -1.7, H - .07, (x * .7 - .1, 0, 1.6), 40, 3000, 75, drop=.05)
    suns((335, 24), (316, 44), (338, 12), (6, 6, 7))
    camera("front", (-.4, -6.2, 1.25), (-.4, 0), 27, .03); camera("left", (-3.2, -5.2, 1.3), (.6, 0), 24, .02); camera("right", (2.5, -4.6, 1.3), (-1.0, 0), 24, .03); camera("close", (.75, -3.3, 1.5), (-.4, 0), 26, -.05)
    return dict(name="Concrete House", blurb="Raw concrete, walnut ceiling and a wall of glass", wall=[-3.4, 2.4, .95, 2.8], art=[-.45, 1.68], wall_albedo=.4,
                exterior=dict(day=dict(hdri="roof_garden", yaw=0), night=dict(hdri="satara_night", yaw=0)))


@room
def casa():
    random.seed(11); W, D, H = 6.2, 5.6, 3.15
    wall = pbr("grey_plaster_03", 3.2, paint="#ece2d0", normal=.5, rough=.95); floor = pbr("terracotta_floor_tiles", 1.7, val=1.9, sat=.8, rough_add=.05); wood = pbr("dark_wooden_planks", 1.6, val=1.4, sat=1.1)
    win = [dict(wall="left", a=-2.35, b=-.95, z0=0, z1=2.45, arch=1), dict(wall="left", a=-4.6, b=-3.2, z0=0, z1=2.45, arch=1)]
    shell(W, D, H, floor, wall, plain("ceil", "#efe7d8", .95), openings=win, thick=.42)
    for w in win: portal_at((-W / 2 - .45, (w["a"] + w["b"]) / 2, 1.2), (1, 0, 0), 1.4, 2.4); WINDOWS.append(dict(p=(-W / 2 - .3, w["a"], 0), u=(0, 1.4, 0), v=(0, 0, 2.45), open=True))
    beams(7, "x", wood, (.15, .17)); terr = pbr("terracotta_floor_tiles", 6, val=1.9, normal=0) if False else plain("terra", "#8f523a", .85, bump=.25, bump_scale=30, var=.08)
    # built-in masonry bench
    b2("mbench", -2.2, 2.2, -.62, .0, 0, .38, wall, bev=.03); lin = pbr("rough_linen", .45, paint="#e9dfcc", rough=.95, sheen=.2)
    for i in range(3): x = -1.42 + i * 1.42; o = pillow((1.44, .62), (x, -.32, .44), (0, 0, 0), lin, .075, i * 3)
    cs = [pbr("rough_linen", .4, paint=c, rough=.95, sheen=.3) for c in ("#94573f", "#e6d9c0", "#8b8874", "#b08a62")]
    for i, (x, s, c, a) in enumerate(((-1.75, .5, 0, .12), (-1.35, .44, 1, -.1), (1.7, .5, 2, -.14), (1.28, .42, 3, .1), (-.98, .36, 3, .05))): pillow((s, s), (x, -.15 - .05 * (i % 2), .50 + s * .48), (math.radians(72), 0, a), cs[c], .08, i)
    rug((2.9, 2.0), (0, -2.05), pbr("hessian_230", .4, paint="#c2a374", rough=1), pile=.008, step=.013)
    put("wooden_stool_02", (-30, 0, 0)); low_table(-.62, .62, -2.35, -1.75, .38, wood, .06, .075); put("jug_01", (-.28, -2.0, .38), 30); put("wooden_bowl_01", (.2, -2.08, .38), 0)
    for i, (x, y) in enumerate(((.15, -2.05), (.24, -2.12), (.26, -2.02), (.19, -2.0))): put("lemon", (x, y, .41 + .012 * (i % 2)), i * 70, 1, tilt=(80, i * 40))
    put("plant_b", (2.55, -.7, 0), 0, height=2.0); jar = [(0, 0), (.13, 0), (.15, .02), (.24, .28), (.25, .4), (.2, .56), (.12, .64), (.115, .68), (.14, .71), (.12, .71), (.095, .68), (0, .66)]
    lathe("jar", jar, (-2.62, -.55, 0), terr, 80); lathe("jar2", [(a * .72, b * .66) for a, b in jar], (-2.3, -1.0 + .3, 0), plain("terra2", "#b9977a", .9, bump=.3, bump_scale=30), 80); put("folding_wooden_stool", (1.7, -2.1, 0), 40)
    paper_lantern(0, -2.2, 2.28, .3, 46)
    globe_sconce(2.6, 1.95, 8) if False else None
    area((0, -4.2, H - .2), (0, -4.2, 0), .4, .4, 12); spot((0, -1.6, H - .2), (0, 0, 1.75), 32, 3000, 95, group="art"); point((-2.55, -.5, 1.0), 4, 2300, .05)
    suns((196, 24), (214, 46), (200, 11), (7, 7, 8))
    camera("front", (0, -5.2, 1.3), (0, 0), 26, .04); camera("left", (-1.9, -4.8, 1.3), (.75, 0), 25, .04); camera("right", (2.55, -4.3, 1.3), (-.75, 0), 23, .04); camera("close", (.95, -3.1, 1.5), (0, 0), 26, -.05)
    return dict(name="Casa del Mar", blurb="Limewash, terracotta and arches facing the sea", wall=[-2.1, 1.95, 1.05, 2.8], art=[0, 1.78], wall_albedo=.74,
                exterior=dict(day=dict(hdri="lighthouse_top", yaw=0), night=dict(hdri="lighthouse_top", yaw=0, gain=.12, tint=[.45, .65, 1.1])))


@room
def lobby():
    random.seed(12); W, D, H = 8.4, 7.2, 3.7
    hero = pbr("grey_plaster_03", 3.2, paint="#4a4440", normal=.4, rough=.8); wal = pbr("walnut_veneer", 1.4, val=.7); blk = plain("bk", "#0e0d0c", .8); br = BRASS()
    floor = pbr("marble_01", 2.4, val=.95, sat=.6, rough=.12); side = pbr("plastered_wall_04", 3, paint="#5a5049", normal=.3, rough=.7)
    win = [dict(wall="left", a=-3.9, b=-1.7, z0=0, z1=3.2), dict(wall="left", a=-6.6, b=-4.4, z0=0, z1=3.2)]
    shell(W, D, H, floor, side, plain("ceil", "#cfc8be", .9), hero=hero, openings=win)
    for w in win: window(w, BLACK_METAL(), 2, [.78], frame=.05, bar=.04)
    # marble slab joints
    jt = plain("mj", "#8d867b", .6)
    for i in range(1, 7): b2("fj", -W / 2 + i * 1.2 - .0015, -W / 2 + i * 1.2 + .0015, -D, 0, 0, .0006, jt, bev=0); b2("fj", -W / 2, W / 2, -i * 1.2 - .0015, -i * 1.2 + .0015, 0, .0006, jt, bev=0)
    slats(-4.2, -2.35, 0, H, wal, blk); slats(2.35, 4.2, 0, H, wal, blk)
    for x in (-2.34, 2.34): b2("brs", x - .01, x + .01, -.05, 0, 0, H, br, bev=.002)
    b2("bskirt", -2.33, 2.33, -.015, 0, 0, .09, br, bev=.002)
    vel = pbr("velour_velvet", .6, paint="#6d5a48", rough=.8, sheen=.8)
    for i, (a, b) in enumerate(((-1.65, -1.05), (-4.45, -3.85), (-7.1, -6.6))): curtain("left", a, b, .01, 3.45, vel, 7, .05, .13, seed=i)
    con = pbr("marble_01", 1.4, paint="#2a2826", rough=.15)
    b2("ctop", -1.15, 1.15, -.46, -.04, .80, .84, con, bev=.004)
    for x in (-1.0, 1.0): b2("cleg", x - .012, x + .012, -.44, -.42, 0, .8, br); b2("cleg", x - .012, x + .012, -.08, -.06, 0, .8, br); b2("cleg", x - .012, x + .012, -.44, -.06, 0, .02, br)
    b2("crail", -1.0, 1.0, -.26, -.24, 0, .02, br)
    lamp((-.92, -.25, .84), 0, height=.55); point((-.92, -.25, 1.25), 15, 2500, .05); put("vase_dried", (.86, -.25, .84), 0, height=.62); books((.4, -.24, .84), 2, 8, .1)
    rug((4.2, 2.7), (0, -2.7), pbr("rough_linen", .5, paint="#93806c", rough=1), pile=.012)
    for x, a in ((-1.35, 48), (1.35, -48)): put("chair_velvet", (x, -2.45, 0), a, width=.8)
    pass
    for x in (): pass
    lathe("lt", [(0, .40), (.40, .40), (.41, .408), (.41, .422), (.40, .43), (0, .43)], (0, -2.75, 0), con, 80, flat=True); lathe("ltb", [(0, 0), (.24, 0), (.24, .015), (.03, .03), (.03, .4), (0, .4)], (0, -2.75, 0), br, 64); books((-.06, -2.72, .43), 3, 77, .5); put("brass_vase_04", (.22, -2.85, .43), 0, 1.0)
    @hanging
    def globes():
        for x, y, z in ((-.55, -2.6, 2.45), (0, -2.95, 2.15), (.5, -2.5, 2.62)):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.13, location=(x, y, z)); o = bpy.context.object; o.data.materials.append(shade("#fff3e0", .78, "opalg")); o.data.shade_smooth(); cyl("cap", .04, .05, (x, y, z + .115), br); tube("cd", [(x, y, z + .16), (x, y, H)], .003, br, smooth=False); point((x, y, z), 16, 2600, .05)
    globes()
    for x in (-3.3, 3.3): globe_sconce(x, 1.75, 10, .07, 2600, -.045)
    put("plant_a", (3.3, -.95, 0), 0, height=2.1)
    for x in (-3.4, 0, 3.4): area((x, -5, H - .02), (x, -5, 0), .15, .15, 18)
    for x in (-.6, .6): spot((x, -1.5, H - .03), (x * .4, 0, 1.9), 55, 2900, 85, group="art")
    suns((202, 28), (220, 46), (203, 14), (7, 7, 8))
    camera("front", (0, -6.7, 1.35), (0, 0), 28, .05); camera("left", (-2.9, -5.8, 1.4), (.75, 0), 25, .05); camera("right", (3.0, -5.2, 1.4), (-.8, 0), 24, .05); camera("close", (-1.1, -3.6, 1.55), (.1, 0), 26, -.05)
    return dict(name="Hotel Lobby", blurb="Dark plaster, walnut slats, marble and brass", wall=[-2.2, 2.2, 1.0, 3.4], art=[0, 1.98], wall_albedo=.1, look=dict(exposure=1.1, sun=.45),
                exterior=dict(day=dict(hdri="canary_wharf", yaw=200), night=dict(hdri="neuer_zollhof", yaw=0, pitch=6)))


@room
def dining():
    random.seed(13); W, D, H = 5.8, 5.4, 2.8
    hero = pbr("plastered_wall_04", 2.6, paint="#a8674b", normal=.6, rough=.88); side = pbr("plastered_wall_04", 2.6, paint="#eadfce", normal=.5, rough=.88)
    floor = pbr("oak_wood_planks", 2.2, val=1.05, sat=.8, rough_add=.05, rot=math.pi / 2); wal = pbr("walnut_veneer", 1.4, val=.95); wp = WHITE_PAINT()
    win = [dict(wall="right", a=-3.8, b=-1.1, z0=.5, z1=2.4)]
    shell(W, D, H, floor, side, plain("ceil", "#f2ece1", .92), hero=hero, openings=win); window(win[0], wp, 3, 1, sill=.06); skirting(wp, .09)
    lin = sheer("#f1e9db", .55); curtain("right", -1.15, -.55, .01, 2.62, lin, 7, .045, .13, seed=5); curtain("right", -4.5, -3.75, .01, 2.62, lin, 8, .045, .13, seed=6); curtain_rod("right", -4.65, -.45, 2.64, BRASS(), .13, .011)
    put("modern_wooden_cabinet", (0, -.3, 0), 0, .92); lamp((-.86, -.3, .628), 0, height=.52); point((-.86, -.3, 1.02), 15, 2600, .05)
    put("vase_blossom", (.84, -.3, .628), 0, height=.62); z = books((.35, -.3, .628), 2, 41, .05); put("wooden_bowl_02", (.35, -.3, z), 0, .9)
    rug((3.0, 2.2), (0, -2.55), pbr("rough_linen", .5, paint="#d5c6ab", rough=1), pile=.008)
    b2("dtop", -1.05, 1.05, -3.0, -2.1, .715, .745, wal, bev=.008)
    for x in (-.88, .88):
        for y in (-2.86, -2.24): cyl("dl", .018, .715, (x, y, 0), wal, r2=.028)
    for y in (-2.88, -2.22): b2("drail", -.85, .85, y - .011, y + .011, .64, .715, wal)
    for x, y, a in ((-.5, -1.92, 182), (.5, -1.9, 176), (-.52, -3.2, 3), (.5, -3.22, -5)): put("chair_dining", (x, y, 0), a, height=.8)
    pendant_dome(0, -2.55, 1.62, .26, plain("domepaint", "#e8dfcf", .35), None, 40)
    put("wooden_bowl_01", (-.1, -2.52, .745), 10); put("food_pears_asian_01", (-.1, -2.52, .775), 0, 1.0); put("wine_bottles_01", (.38, -2.45, .745), 0, 1, pick="burgundy"); put("ceramic_vase_04", (-.55, -2.6, .745), 0, .7)
    put("monstera", (-2.3, -.75, 0), 30, height=1.45); area((0, -4.4, H - .02), (0, -4.4, 0), .3, .3, 10)
    spot((0, -1.4, H - .03), (0, 0, 1.6), 30, 3000, 95, group="art")
    suns((336, 24), (318, 44), (338, 12), (6, 6, 7))
    camera("front", (0, -5.05, 1.3), (0, 0), 26, .02); camera("left", (-2.1, -4.3, 1.4), (.7, 0), 24, .0); camera("right", (2.2, -4.2, 1.4), (-.65, 0), 24, .0); camera("close", (-.95, -2.0, 1.5), (.12, 0), 21, -.05)
    return dict(name="Terracotta Dining", blurb="Mid-century walnut against a warm clay wall", wall=[-1.95, 2.2, 1.0, 2.62], art=[0, 1.68], wall_albedo=.22,
                exterior=dict(day=dict(hdri="suburban_garden", yaw=250), night=dict(hdri="viale_giuseppe_garibaldi", yaw=60, pitch=5)))


@room
def bath():
    random.seed(14); W, D, H = 5.2, 4.6, 2.9
    hero = pbr("clay_plaster", 2.8, paint="#b9ab98", normal=.3, rough=.75); side = pbr("clay_plaster", 2.8, paint="#d8cdbd", normal=.3, rough=.8); floor = pbr("stone_tiles_02", 2.0, val=1.2, sat=.6)
    oak = pbr("teak_veneer", 1.2, val=.9, sat=.85); br = BRASS()
    win = [dict(wall="left", a=-3.2, b=-.9, z0=.0, z1=2.5)]
    shell(W, D, H, floor, side, plain("ceil", "#ede6da", .92), hero=hero, openings=win); window(win[0], BLACK_METAL(), 2, 1, frame=.045, bar=.04)
    lin = sheer("#f3ede1", .5); curtain("left", -1.45, -.6, .01, 2.72, lin, 9, .04, .13, seed=2); curtain("left", -4.0, -3.2, .01, 2.72, lin, 8, .04, .13, seed=3); curtain_rod("left", -4.1, -.45, 2.74, br, .13, .011)
    put("bathtub", (.1, -.95, 0), 0, width=1.75)
    b2("ledge", -W / 2, W / 2, -.16, 0, 0, .92, side, bev=.004); b2("ledget", -W / 2, W / 2, -.175, 0, .92, .945, pbr("marble_01", 1.4, paint="#d8cbb8", rough=.3), bev=.003)
    put("wooden_stool_01", (-1.2, -1.35, 0), 15, 1.0); put("towels", (-1.2, -1.35, .44), 90, width=.3, pick="Object002")
    put("ceramic_vase_02", (1.6, -.09, .945), 0, .5); put("wooden_candlestick", (-1.5, -.09, .945), 0, .7); put("wooden_candlestick", (-1.38, -.08, .945), 40, .52)
    put("palm", (2.05, -.7, 0), 0, height=1.8); put("monstera", (-2.0, -.75, 0), 0, height=1.25)
    rug((1.3, .75), (.1, -1.95), pbr("waffle_pique_cotton", .5, paint="#e7dfd0", rough=1), pile=.016)
    put("wicker_basket_02", (1.55, -1.5, 0), 0, 1.4, pick="base")
    for x in (-1.75, 1.75): globe_sconce(x, 1.75, 12, .07, 2700)
    paper_lantern(0, -2.6, 2.35, .22, 26)
    spot((.1, -1.4, H - .03), (.1, 0, 1.75), 28, 3000, 90, group="art")
    suns((204, 25), (222, 44), (205, 13), (6, 6, 7))
    camera("front", (.05, -4.3, 1.3), (.05, 0), 26, .03); camera("left", (-1.55, -4.1, 1.35), (.6, 0), 26, .02); camera("right", (2.1, -3.8, 1.35), (-.5, 0), 24, .02); camera("close", (.95, -2.55, 1.5), (.05, 0), 26, -.05)
    return dict(name="Stone Bath", blurb="Freestanding tub, lime plaster and greenery", wall=[-1.55, 1.55, 1.0, 2.75], art=[.08, 1.75], wall_albedo=.42,
                exterior=dict(day=dict(hdri="roof_garden", yaw=60), night=dict(hdri="satara_night", yaw=0)))
