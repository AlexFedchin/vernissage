"""Download the chosen CC BY models from Sketchfab (needs SKETCHFAB_TOKEN) into studio/assets/sf and write credits.json."""
import json, os, sys, urllib.request, zipfile, io
HERE = os.path.dirname(os.path.abspath(__file__)); SF = os.path.join(HERE, "assets", "sf"); S = json.load(open(sys.argv[1], encoding="utf-8"))
PICK = dict(sofa_main=("modern_sofa_fabric", 0), sofa_dark=("modern_sofa_dark", 0), bed=("bed_modern", 0), bed_plain=("bed_modern", 2), bathtub=("bathtub", 0), floor_lamp=("floor_lamp", 0), floor_lamp_brass=("floor_lamp", 1),
            table_lamp=("table_lamp", 0), plant_a=("big_plant_a", 0), plant_b=("big_plant_b", 0), palm=("big_plant_b", 1), monstera=("big_plant_a", 1), chair_dining=("dining_chair_modern", 0), fireplace=("fireplace", 1),
            chair_boucle=("lounge_chair_boucle", 0), vase_dried=("vase_dried", 0), vase_blossom=("vase_dried", 1), sconce=("wall_sconce", 0), bench_soft=("gallery_bench", 1), towels=("towels_bath_accessories", 0), chair_velvet=("bar_or_lobby_armchair", 0))
def api(p, auth=False):
    h = {"User-Agent": "asset-client"}
    if auth: h["Authorization"] = "Token " + os.environ["SKETCHFAB_TOKEN"]
    return json.loads(urllib.request.urlopen(urllib.request.Request("https://api.sketchfab.com/v3/" + p, headers=h), timeout=60).read())
credits = []
for name, (slot, i) in PICK.items():
    m = sorted(S[slot], key=lambda x: str(x.get("rank", 0)))[i]; info = api("models/" + m["uid"]); lic = info["license"]["label"]
    if lic not in ("CC Attribution", "CC0 Public Domain"): print("SKIP licence", name, lic); continue
    credits.append(dict(slot=name, title=info["name"], author=info["user"]["displayName"], url=info["viewerUrl"], license=lic, license_url=info["license"].get("url")))
    d = os.path.join(SF, name)
    if os.path.isdir(d): continue
    try:
        dl = api(f"models/{m['uid']}/download", True); k = "glb" if "glb" in dl else "gltf"
        data = urllib.request.urlopen(dl[k]["url"], timeout=600).read()
    except Exception as e: print("FAIL", name, e); continue
    os.makedirs(d)
    if data[:4] == b"glTF": open(os.path.join(d, "model.glb"), "wb").write(data)
    else:
        z = zipfile.ZipFile(io.BytesIO(data))
        for n in z.namelist():
            p = os.path.normpath(os.path.join(d, n))
            if p.startswith(d + os.sep) and not n.endswith("/"): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(z.read(n))
    print("OK", name, info["name"], "|", info["user"]["displayName"], k, len(data) // 1024, "KB")
json.dump(credits, open(os.path.join(HERE, "credits.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
