"""Render one room.  blender -b --factory-startup -P render.py -- ROOM [--mode preview|final|light] [--views a,b] [--width 960] [--spp 96] [--save]

preview: low-res layers + graded contact PNGs       -> studio/preview/ROOM_view.png
final:   4K denoised layers (EXR, one per view)      -> studio/out/ROOM/view.exr
light:   wall light field and reflection panoramas   -> studio/out/ROOM/wall_*.exr, probe.exr
"""
import sys, os, json, time, math, argparse, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, mathutils, numpy as np
import kit
import rooms

ap = argparse.ArgumentParser(); ap.add_argument("room"); ap.add_argument("--mode", default="preview"); ap.add_argument("--views"); ap.add_argument("--width", type=int)
ap.add_argument("--spp", type=int); ap.add_argument("--limit", type=int, default=200, help="seconds per final view"); ap.add_argument("--resume", action="store_true", help="skip views that already exist"); ap.add_argument("--save", action="store_true"); ap.add_argument("--looks", default="noon,golden,night")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
OUT = os.path.join(HERE, "out", A.room); PRE = os.path.join(HERE, "preview"); os.makedirs(OUT, exist_ok=True); os.makedirs(PRE, exist_ok=True)


def setup(scene, w, h, spp, thr):
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.refresh_devices()
    for d in p.devices: d.use = d.type == "OPTIX"
    s = scene; r = s.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.film_transparent = True; r.use_persistent_data = True; r.compositor_device = "GPU"; r.compositor_denoise_device = "GPU"; r.compositor_precision = "FULL"
    r.compositor_denoise_final_quality = "HIGH"
    c = s.cycles; c.device = "GPU"; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = thr; c.adaptive_min_samples = min(64, spp)
    c.use_denoising = False; c.max_bounces = 10; c.diffuse_bounces = 6; c.glossy_bounces = 5; c.transmission_bounces = 8; c.transparent_max_bounces = 32
    c.sample_clamp_indirect = 5; c.sample_clamp_direct = 0; c.caustics_reflective = False; c.caustics_refractive = False; c.blur_glossy = 1.0; c.use_light_tree = True
    c.film_transparent_glass = False; c.pixel_filter_type = "BLACKMAN_HARRIS"; c.filter_width = 1.4; c.tile_size = 4096
    s.view_layers[0].cycles.denoising_store_passes = True
    s.view_settings.view_transform = "Standard"
    ng = bpy.data.node_groups.new("Layers", "CompositorNodeTree"); s.compositing_node_group = ng; N, L = ng.nodes, ng.links
    rl = N.new("CompositorNodeRLayers"); f = N.new("CompositorNodeOutputFile"); f.name = "OUT"
    f.format.media_type = "MULTI_LAYER_IMAGE"; f.format.file_format = "OPEN_EXR_MULTILAYER"; f.format.color_depth = "16"; f.format.exr_codec = "ZIP"
    f.save_as_render = False
    for g in kit.GROUPS:
        d = N.new("CompositorNodeDenoise")
        L.new(rl.outputs["Combined_" + g], d.inputs["Image"]); L.new(rl.outputs["Denoising Albedo"], d.inputs["Albedo"]); L.new(rl.outputs["Denoising Normal"], d.inputs["Normal"])
        f.file_output_items.new("RGBA", g); L.new(d.outputs[0], f.inputs[g])
    f.file_output_items.new("FLOAT", "alpha"); L.new(rl.outputs["Alpha"], f.inputs["alpha"])
    f.file_output_items.new("FLOAT", "wall"); L.new(rl.outputs["wall"], f.inputs["wall"])
    return f


def shoot(f, path):
    f.directory = os.path.dirname(path) + os.sep; f.file_name = os.path.basename(path)[:-4]
    for x in os.listdir(os.path.dirname(path)):
        if x.startswith(f.file_name) and x.endswith(".exr"): os.remove(os.path.join(os.path.dirname(path), x))
    t = time.time(); bpy.ops.render.render(); dt = time.time() - t
    got = [x for x in os.listdir(os.path.dirname(path)) if x.startswith(f.file_name) and x.endswith(".exr")]
    src = os.path.join(os.path.dirname(path), got[0])
    if os.path.abspath(src) != os.path.abspath(path): os.replace(src, path)
    print(f"RENDERED {path} in {dt:.0f}s", flush=True)
    open(os.path.join(HERE, "progress.log"), "a").write(f"{time.strftime('%H:%M:%S')} {path[len(HERE):]} {dt:.0f}s\n")


def cam_meta(o, w, h):
    c = o.data; return dict(m=[list(r) for r in o.matrix_world], lens=c.lens, sensor=c.sensor_width, shift=[c.shift_x, c.shift_y], aspect=w / h)


t0 = time.time(); s = kit.reset(); meta = rooms.BUILD[A.room](); bpy.context.view_layer.update()
RELIEF = []
def flag_relief():
    """Joints and mouldings lying flat on the hero wall count as wall, so hung art covers them."""
    x0, x1, z0, z1 = meta["wall"]; n = 0
    for o in [o for o in bpy.data.objects if o.type == "MESH" and o.name != "HERO" and o.visible_camera and o.data.materials]:
        c = np.array([o.matrix_world @ mathutils.Vector(b) for b in o.bound_box]); a, b = c.min(0), c.max(0)
        if a[1] > -.03 and b[1] < .05 and b[0] > x0 and a[0] < x1 and b[2] > z0 and a[2] < z1:
            if o.data.users > 1: o.data = o.data.copy()
            for i, m in enumerate(o.data.materials):
                if m: q = m.copy(); o.data.materials[i] = q; t = q.node_tree.nodes.new("ShaderNodeOutputAOV"); t.aov_name = "wall"; t.inputs["Value"].default_value = 1
            RELIEF.append(o); n += 1
    print("RELIEF objects DONE", n, flush=True)


flag_relief()
print(f"BUILT {A.room} in {time.time() - t0:.0f}s", flush=True)
W = A.width or (3840 if A.mode == "final" else 960); H = round(W * 9 / 16)
cams = {o.name[4:]: o for o in bpy.data.objects if o.type == "CAMERA" and o.name.startswith("CAM_")}
meta.update(id=A.room, suns=kit.ROOM.get("suns", {}), windows=kit.WINDOWS, size=[kit.ROOM["W"], kit.ROOM["D"], kit.ROOM["H"]])
meta["views"] = [dict(id=k, **meta.get("view_names", {}).get(k, {}), **cam_meta(o, W, H)) for k, o in cams.items()]
json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), indent=1)
if A.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "scene.blend"))
views = A.views.split(",") if A.views else list(cams)


def aim(v):
    s.camera = cams[v]
    for o in rooms.PENDANTS: o.visible_camera = v != "front"


if A.mode in ("preview", "final"):
    f = setup(s, W, H, A.spp or (288 if A.mode == "final" else 96), .02 if A.mode == "final" else .05)
    if A.mode == "preview": import look
    else: s.cycles.time_limit = A.limit
    for v in views:
        if A.mode == "final" and A.resume and os.path.exists(os.path.join(OUT, f"{v}.exr")): continue
        aim(v); p = os.path.join(OUT if A.mode == "final" else PRE, f"{v}.exr" if A.mode == "final" else f"{A.room}_{v}.exr"); shoot(f, p)

if A.mode == "mask":   # only the wall mask, for views rendered before a mask change
    f = setup(s, 3840, 2160, 160, .01); s.cycles.use_adaptive_sampling = False; s.cycles.max_bounces = 0
    for v in views: aim(v); shoot(f, os.path.join(OUT, f"mask_{v}.exr"))

for o in rooms.PENDANTS: o.visible_camera = True
if A.mode in ("light", "preview"):
    # Light field on the hero wall: what a matte white sheet hung there receives, for 5 orientations of its surface.
    pv = A.mode == "preview"
    x0, x1, z0, z1 = meta["wall"]; bw, bh = x1 - x0, z1 - z0
    w = 256 if pv else 512; h = max(16, round(w * bh / bw / 2) * 2)
    s.cycles.time_limit = 0; f2 = setup(s, w, h, 64 if pv else 512, .03 if pv else .004); s.cycles.pixel_filter_type = "BOX"; s.cycles.filter_width = 1.0
    hero = bpy.data.objects["HERO"]; m = hero.data.materials[0]; nt = m.node_tree; o = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    orig = o.inputs["Surface"].links[0].from_socket
    d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (.8, .8, .8, 1); n = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(n.outputs[0], d.inputs["Normal"])
    lp = nt.nodes.new("ShaderNodeLightPath"); mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); nt.links.new(orig, mx.inputs[1]); nt.links.new(d.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs["Surface"])
    disp = [l.from_socket for l in o.inputs["Displacement"].links]
    for l in list(o.inputs["Displacement"].links): nt.links.remove(l)
    vis = [q for q in bpy.data.objects if q != hero and q.visible_camera and q.type != "CAMERA"]
    for q in vis: q.visible_camera = False
    for q in RELIEF: q.hide_render = True   # they would leave dark lines in the light that reaches the art
    c = bpy.data.cameras.new("ortho"); c.type = "ORTHO"; c.ortho_scale = max(bw, bh * w / h); c.sensor_fit = "HORIZONTAL"; c.clip_start = .001
    co = bpy.data.objects.new("ORTHO", c); s.collection.objects.link(co); co.location = ((x0 + x1) / 2, -.6, (z0 + z1) / 2); co.rotation_euler = (math.pi / 2, 0, 0); s.camera = co
    k = .6; cz = math.sqrt(1 - k * k)
    for name, nn in dict(flat=(0, -1, 0), px=(k, -cz, 0), nx=(-k, -cz, 0), pz=(0, -cz, k), nz=(0, -cz, -k)).items():
        if pv and name != "flat": continue
        for i in range(3): n.inputs[i].default_value = nn[i]
        shoot(f2, os.path.join(OUT, f"wall_{name}{'_pv' if pv else ''}.exr"))
    if pv:
        for v in views: look.contact(os.path.join(PRE, f"{A.room}_{v}.exr"), os.path.join(OUT, "wall_flat_pv.exr"), meta, v, os.path.join(PRE, f"{A.room}_{v}.jpg"), A.looks.split(","))
    else:
        nt.links.new(orig, o.inputs["Surface"])
        for q in vis: q.visible_camera = True
        for q in RELIEF: q.hide_render = False
        for x in disp: nt.links.new(x, o.inputs["Displacement"])
        f3 = setup(s, 1024, 512, 512, .006)
        c = bpy.data.cameras.new("pano"); c.type = "PANO"; c.panorama_type = "EQUIRECTANGULAR"
        co = bpy.data.objects.new("PANO", c); s.collection.objects.link(co); co.location = (meta["art"][0], -.25, meta["art"][1]); co.rotation_euler = (math.pi / 2, 0, math.pi); s.camera = co
        s.render.film_transparent = False
        shoot(f3, os.path.join(OUT, "probe.exr"))
print("DONE", A.room, f"{time.time() - t0:.0f}s", flush=True)
