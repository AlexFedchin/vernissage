"""Download the CC0 Poly Haven assets used by the rooms into studio/assets/ph."""
import json, os, sys, urllib.request, concurrent.futures as cf
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "ph")
UA = {"User-Agent": "asset-client"}
MODELS = """sofa_02 Sofa_01 ArmChair_01 GreenChair_01 modern_arm_chair_01 mid_century_lounge_chair Ottoman_01 coffee_table_round_01
modern_coffee_table_01 industrial_coffee_table modern_wooden_cabinet side_table_01 side_table_tall_01 round_wooden_table_01 small_wooden_table_01
wooden_table_02 dining_table WoodenTable_01 steel_frame_shelves_01 steel_frame_shelves_03 drawer_cabinet vintage_wooden_drawer_01 wooden_stool_01 wooden_stool_02 folding_wooden_stool
metal_stool_01 chinese_tea_table chinese_console_table chinese_stool ClassicConsole_01 painted_wooden_bench wooden_display_shelves_01 vintage_day_bed
Chandelier_01 Chandelier_02 Chandelier_03 modern_ceiling_lamp_01 hanging_industrial_lamp industrial_pipe_lamp desk_lamp_arm_01 industrial_wall_sconce
potted_plant_01 potted_plant_02 potted_plant_04 anthurium_botany_01 calathea_orbifolia_01 pachira_aquatica_01 fern_02 tree_small_02 island_tree_01 searsia_lucida
ceramic_vase_01 ceramic_vase_02 ceramic_vase_03 ceramic_vase_04 antique_ceramic_vase_01 brass_vase_01 brass_vase_03 brass_vase_04 brass_candleholders brass_goblets
book_encyclopedia_set_01 decorative_book_set_01 binder_notebook marble_bust_01 horse_head horse_statue_01 bronze_whale_statue mantel_clock_01 ornate_mirror_01
wooden_bowl_01 wooden_bowl_02 carved_wooden_plate wicker_basket_01 wicker_basket_02 planter_pot_clay jug_01 tea_set_01 throw_pillows_01 wooden_candlestick
food_pears_asian_01 food_pomegranate_01 lemon wine_bottles_01 lambis_shell classic_laptop chess_set concrete_cat_statue wooden_lantern_01 vintage_grandfather_clock_01""".split()
TEX4 = """herringbone_parquet laminate_floor_02 laminate_floor_03 oak_wood_planks hinoki_planks dark_wooden_planks wood_floor_worn factory_brick red_brick whitewashed_brick brick_wall_006
painted_plaster_wall beige_wall_001 clay_plaster grey_plaster_03 plastered_wall_03 plastered_wall_04 plastered_wall_05 concrete_wall_008 concrete_wall_009 concrete_wall_007 wood_textured_concrete concrete_slab_wall
smooth_concrete_floor concrete_floor_worn_001 brushed_concrete_03 terracotta_floor_tiles terrazzo_tiles grey_cartago_01 interior_tiles marble_01 slate_floor_02 stone_tiles_02 white_plaster_02 patterned_clay_plaster""".split()
TEX2 = """oak_veneer_01 oak_veneer_03 white_oak_veneer walnut_veneer american_walnut_veneer black_walnut_veneer_01 black_oak_veneer smoked_walnut_veneer teak_veneer
curly_teddy_natural velour_velvet rough_linen hessian_230 poly_wool_herringbone ribbed_corduroy caban brown_leather fabric_leather_02 terry_cloth waffle_pique_cotton cotton_jersey wool_boucle""".split()
HDRIS = """suburban_garden studio_garden killesberg_park roof_garden balcony potsdamer_platz canary_wharf hotel_rooftop_balcony lighthouse_top illovo_beach_balcony urban_street_01 schadowplatz
shanghai_bund night_bridge neuer_zollhof satara_night courtyard_night viale_giuseppe_garibaldi""".split()

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read()
def save(url, path, size=None):
    if os.path.exists(path) and (size is None or os.path.getsize(path) == size): return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    for i in range(4):
        try:
            d = get(url); open(path + ".part", "wb").write(d); os.replace(path + ".part", path); return
        except Exception as e: err = e
    raise err
def inside(base, rel):
    p = os.path.normpath(os.path.join(base, rel))
    if not p.startswith(os.path.normpath(base) + os.sep): raise ValueError("bad path " + rel)
    return p
def model(n):
    f = json.loads(get(f"https://api.polyhaven.com/files/{n}"))["blend"]
    r = f.get("2k") or f[sorted(f)[0]]
    b = r["blend"]; d = os.path.join(ROOT, "models", n)
    save(b["url"], os.path.join(d, n + ".blend"), b["size"])
    for rel, i in b.get("include", {}).items(): save(i["url"], inside(d, rel), i["size"])
def tex(n, res):
    f = json.loads(get(f"https://api.polyhaven.com/files/{n}")); d = os.path.join(ROOT, "tex", n)
    for key, short in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough"), ("Displacement", "disp")):
        k = key if key in f else next((x for x in f if x.lower().startswith(key.lower())), None)
        if not k: 
            if short!="disp": print("  missing", n, key, list(f)[:12])
            continue
        r = f[k].get(res) or f[k].get("2k") or f[k]["1k"]; e = r.get("jpg") or r.get("png")
        save(e["url"], os.path.join(d, short + "." + e["url"].rsplit(".", 1)[1]), e["size"])
def hdri(n):
    f = json.loads(get(f"https://api.polyhaven.com/files/{n}"))["hdri"]
    e = (f.get("8k") or f["4k"])["hdr"]; save(e["url"], os.path.join(ROOT, "hdri", n + ".hdr"), e["size"])
jobs = [(model, m) for m in MODELS] + [(tex, t, "4k") for t in TEX4] + [(tex, t, "2k") for t in TEX2] + [(hdri, h) for h in HDRIS]
with cf.ThreadPoolExecutor(10) as ex:
    fs = {ex.submit(j[0], *j[1:]): j for j in jobs}
    for i, f in enumerate(cf.as_completed(fs)):
        if f.exception(): print("FAIL", fs[f][1], repr(f.exception()))
print("done", len(jobs))
