"""Plan drawings of the NPC network (a check for people; docs/NPC.md): python npc_plan.py <out.png> cx cy half [ppm]."""
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

from config import OUT
from landscape_context import font

GROUND = {"road": (92, 92, 96), "sidewalk": (205, 203, 198), "path": (214, 210, 200), "asphalt": (150, 150, 152), "grass": (178, 205, 160),
          "lawn": (170, 205, 150), "forest": (130, 165, 120), "scrub": (150, 175, 130), "water": (130, 170, 215), "parking": (120, 120, 124),
          "pitch": (150, 200, 150), "planting": (120, 165, 100), "mulch": (150, 120, 90), "hedge": (90, 130, 70), "turf": (120, 190, 120),
          "flower_bed": (190, 140, 170), "groundcover": (130, 170, 110), "meadow": (160, 190, 120), "rain_garden": (120, 165, 130)}
KIND = {"door": (220, 0, 220), "bench": (0, 90, 255), "cafe": (255, 110, 0), "busstop": (255, 0, 0), "lawn": (0, 130, 0), "stand": (90, 0, 160),
        "court": (0, 160, 160), "edge": (0, 0, 0)}


def draw(out, nav, cx, cy, half, ppm=6.0, what=("lanes", "walk", "spots"), hero=None):
    x0, y1 = cx - half, cy + half
    W = int(2 * half * ppm)
    img = Image.new("RGB", (W, W), (225, 225, 220))
    d = ImageDraw.Draw(img)
    px = lambda p: ((p[0] - x0) * ppm, (y1 - p[1]) * ppm)
    near = lambda pts: any(abs(p[0] - cx) < half + 40 and abs(p[1] - cy) < half + 40 for p in pts)
    J = lambda f: json.loads((OUT / f).read_text(encoding="utf-8"))
    L, S = J("landscape.json"), J("streets.json")
    for f in J("ground.json")["features"] + [{"cls": s["type"], "rings": s["rings"]} for s in L["surfaces"]]:
        if near(f["rings"][0]) or len(f["rings"][0]) > 60:
            m = Image.new("1", (W, W))
            md = ImageDraw.Draw(m)
            md.polygon([px(p) for p in f["rings"][0]], fill=1)
            for h in f["rings"][1:]:
                md.polygon([px(p) for p in h], fill=0)
            img.paste(GROUND.get(f["cls"], (200, 198, 192)), mask=m)
    for s in L["steps"] + L["ramps"]:
        if near(s["bottom"]):
            d.polygon([px(p) for p in s["bottom"] + s["top"][::-1]], fill=(235, 190, 120), outline=(160, 110, 40))
    for b in J("buildings.json")["buildings"]:
        for p in b["parts"]:
            if near(p["outer"]):
                d.polygon([px(q) for q in p["outer"]], fill=(190, 150, 145), outline=(150, 90, 90))
    if hero is not None:   # the obstacle raster
        hero(img, x0, y1, ppm)
        d = ImageDraw.Draw(img)
    for l in L["lines"]:
        if near(l["path"]):
            d.line([px(p) for p in l["path"] + ([l["path"][0]] if l.get("closed") else [])], fill=(120, 60, 20), width=max(1, int(l.get("width", 0.2) * ppm)))
    for c in S["curbs"]:
        if near(c["path"]):
            d.line([px(p) for p in c["path"]], fill=(140, 140, 140), width=1)
    for m in S["markings"] + L["markings"]:
        if near(m["path"]):
            d.line([px(p) for p in m["path"]], fill=(240, 200, 40) if m.get("colour") == "yellow" else (250, 250, 250), width=max(1, int(m["width"] * ppm)))
    for b in J("bridges.json")["bridges"]:
        if near([p[:2] for p in b["path"]]):
            d.line([px(p) for p in b["path"]], fill=(170, 170, 200), width=int(b["width"] * ppm))
    for c in S["crosswalks"] + L["crosswalks"]:
        if near([c["a"]]):
            d.line([px(c["a"]), px(c["b"])], fill=(235, 235, 235), width=int(c["width"] * ppm))
    f = font(11)
    try:
        for s in J("parked_cars.json")["stalls"]:
            if near([s[:2]]):
                x, y = px(s[:2])
                d.ellipse([x - 3, y - 3, x + 3, y + 3], outline=(255, 255, 0))
    except Exception:
        pass
    if "lanes" in what:
        for t in nav.get("turns", []):
            if near(t["path"]):
                d.line([px(p) for p in t["path"]], fill={"left": (40, 90, 230), "right": (0, 160, 90), "straight": (210, 120, 0)}.get(t["kind"], (0, 0, 0)), width=1)
        for l in nav.get("lanes", []):
            if near(l["path"]):
                col = (150, 0, 200) if l.get("bus") else (220, 0, 0)
                d.line([px(p) for p in l["path"]], fill=col, width=2)
                a, b = l["path"][-2:]
                h = math.atan2(b[1] - a[1], b[0] - a[0])
                for s in (2.6, -2.6):
                    d.line([px(b), px((b[0] - 1.5 * math.cos(h + s - math.pi if s < 0 else h + s + math.pi), b[1] - 1.5 * math.sin(h + s - math.pi if s < 0 else h + s + math.pi)))], fill=col, width=2)
                m = l["path"][len(l["path"]) // 2]
                if ppm >= 5:
                    d.text(px(l["path"][0]), str(l["id"]), fill=(90, 0, 0), font=f)
    if "walk" in what:
        for i, e in enumerate(nav.get("edges", [])):
            if near(e["path"]):
                col = {"sidewalk": (0, 60, 200), "path": (0, 110, 160), "plaza": (110, 60, 200), "steps": (230, 110, 0), "crosswalk": (0, 200, 60)}[e["kind"]]
                d.line([px(p) for p in e["path"]], fill=col, width=2)
        for n in nav.get("nodes", []):
            if near([n]):
                x, y = px(n)
                d.rectangle([x - 1.5, y - 1.5, x + 1.5, y + 1.5], fill=(0, 0, 60))
    if "spots" in what:
        for s in nav.get("spots", []):
            if near([s["at"]]):
                x, y = px(s["at"])
                h = s["heading"]
                col = KIND[s["kind"]]
                d.line([(x, y), px(nav["nodes"][s["node"]])], fill=tuple((c + 510) // 3 for c in col), width=1)
                d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col)
                d.line([(x, y), (x + math.sin(h) * 9, y - math.cos(h) * 9)], fill=col, width=2)
    img.save(out)


if __name__ == "__main__":
    out, cx, cy, half = sys.argv[1], *map(float, sys.argv[2:5])
    draw(out, json.loads((OUT / "npc_nav.json").read_text()), cx, cy, half, float(sys.argv[5]) if len(sys.argv) > 5 else 6.0)
