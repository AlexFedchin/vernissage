"""Collect packed rooms into app/rooms/index.json and copy the credits."""
import json, os, re
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, "..", "app", "rooms"); O = "nordic gallery salon loft bedroom concrete casa library japandi dining lobby bath".split(); R = []
for r in O:
    p = os.path.join(D, r, "room.json")
    if os.path.exists(p):
        m = json.load(open(p)); m["views"] = [v for v in m["views"] if "scale" in v]
        if any(v["id"] == "left" for v in m["views"]): R.append(m)
json.dump(R, open(os.path.join(D, "index.json"), "w"), separators=(",", ":")); src = open(os.path.join(H, "rooms.py"), encoding="utf-8").read() + open(os.path.join(H, "kit.py"), encoding="utf-8").read()
json.dump([c for c in json.load(open(os.path.join(H, "credits.json"), encoding="utf-8")) if re.search(r"[\"']%s[\"']" % c["slot"], src)], open(os.path.join(D, "credits.json"), "w", encoding="utf-8")); print([(m["id"], len(m["views"])) for m in R])
