"""Context pack for a landscaping agent: a labelled top-down map + JSON of what's already there.

  uv run python landscape_context.py <area> <cx> <cy> [--half 90] [--ppm 5]
      -> data/landscape/_context/<area>/map.png   (Read it as an image)
         data/landscape/_context/<area>/context.json

  uv run python landscape_context.py geo ll2xy <lat> <lon>         -> local x y
  uv run python landscape_context.py geo xy2ll <x> <y>             -> lat lon
  uv run python landscape_context.py geo gmaps <x> <y> [heading] [tilt] [alt]  -> Google Maps 3D URL
  uv run python landscape_context.py geo street <x> <y> [heading]  -> Street View URL

map.png layers: lidar hillshade (DSM), canopy tint, building footprints (red, with names),
OSM ground cover outlines, detected trees (green circles = crown, label = tree id),
the existing landscape spec for this area (blue), and a metre grid (thin every 10 m,
labelled every 50 m). Pixel (0,0) is the north-west corner; north is up.
"""
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import rasters
from config import ELEV_OFFSET, OUT, RAW, ROOT, to_local, to_wgs

CTX_DIR = ROOT / "data" / "landscape" / "_context"
SURF_COL = {"lawn": (120, 200, 90), "planting": (70, 150, 60), "mulch": (140, 100, 60), "pavers_light": (230, 220, 200),
            "pavers_dark": (150, 140, 130), "brick_pavers": (180, 90, 70), "concrete": (210, 210, 205),
            "asphalt": (90, 90, 95), "gravel": (200, 190, 170), "stone": (170, 165, 150), "water": (90, 150, 210),
            "crosswalk": (250, 250, 250), "sports": (80, 160, 80), "wood_deck": (160, 120, 80)}


def geo_cli(args):
    cmd = args[0]
    if cmd == "ll2xy":
        x, y = to_local(float(args[2]), float(args[1]))
        print(f"{x:.2f} {y:.2f}")
    elif cmd == "xy2ll":
        lon, lat = to_wgs(float(args[1]), float(args[2]))
        print(f"{lat:.7f} {lon:.7f}")
    elif cmd == "gmaps":
        lon, lat = to_wgs(float(args[1]), float(args[2]))
        h = float(args[3]) if len(args) > 3 else 0
        t = float(args[4]) if len(args) > 4 else 60
        a = float(args[5]) if len(args) > 5 else 120
        print(f"https://www.google.com/maps/@{lat:.7f},{lon:.7f},{a:.0f}a,35y,{h:.0f}h,{t:.0f}t/data=!3m1!1e3")
    elif cmd == "street":
        lon, lat = to_wgs(float(args[1]), float(args[2]))
        h = float(args[3]) if len(args) > 3 else 0
        print(f"https://www.google.com/maps/@?api=1&map_action=pano&viewpoint={lat:.7f},{lon:.7f}&heading={h:.0f}&pitch=0&fov=80")
    else:
        raise SystemExit(__doc__)


def font(size):
    for name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def main(area, cx, cy, half=90.0, ppm=5.0):
    r = rasters.load()
    xs, ys = rasters.grid_xy()
    x0, x1, y0, y1 = cx - half, cx + half, cy - half, cy + half
    W = H = int(2 * half * ppm)

    def px(x, y):
        return ((x - x0) * ppm, (y1 - y) * ppm)

    # hillshade of the DSM, sampled per pixel
    gx = x0 + (np.arange(W) + 0.5) / ppm
    gy = y1 - (np.arange(H) + 0.5) / ppm
    X, Y = np.meshgrid(gx, gy)
    dsm = rasters.sample(r["dsm"], X, Y)
    dem = rasters.sample(r["dem"], X, Y)
    dzdx = np.gradient(dsm, axis=1) * ppm
    dzdy = -np.gradient(dsm, axis=0) * ppm
    az, alt = math.radians(315), math.radians(45)
    slope = np.arctan(np.hypot(dzdx, dzdy))
    aspect = np.arctan2(dzdy, -dzdx)
    shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    base = np.clip(150 + 90 * shade, 0, 255)
    chm = dsm - dem
    rgb = np.stack([base, base, base], -1)
    import shapely
    bparts = [shapely.Polygon(p["outer"]) for b in json.loads((OUT / "buildings.json").read_text())["buildings"]
              for p in b["parts"]]
    bunion = shapely.union_all(bparts).buffer(1.0)
    shapely.prepare(bunion)
    tree_tint = (chm > 2.0) & ~shapely.contains_xy(bunion, X, Y)
    rgb[tree_tint] = rgb[tree_tint] * 0.65 + np.array([30, 90, 30]) * 0.35
    img = Image.fromarray(rgb.astype("uint8"), "RGB").convert("RGBA")
    over = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    f_small, f_med = font(11), font(14)

    # ground cover (OSM) outlines
    ground = json.loads((OUT / "ground.json").read_text())["features"]
    for g in ground:
        col = {"road": (60, 60, 60, 200), "path": (240, 230, 200, 230), "sidewalk": (240, 240, 240, 230),
               "steps": (255, 140, 0, 230), "grass": (90, 200, 90, 160), "parking": (120, 120, 120, 200)}.get(g["cls"], (200, 200, 200, 140))
        for ring in g["rings"]:
            pts = [px(x, y) for x, y in ring]
            if any(x0 - 20 <= x <= x1 + 20 and y0 - 20 <= y <= y1 + 20 for x, y in ring):
                d.polygon(pts, outline=col)

    # automatic OSM streetscape (build_ground.py): curbs magenta, paint white/yellow, crosswalks cyan
    streets_path = OUT / "streets.json"
    if streets_path.exists():
        st = json.loads(streets_path.read_text())
        near = lambda pts: any(x0 - 20 <= x <= x1 + 20 and y0 - 20 <= y <= y1 + 20 for x, y in pts)
        for c in st.get("curbs", []):
            if near(c["path"]):
                d.line([px(x, y) for x, y in c["path"]], fill=(255, 0, 255, 220), width=2)
        for m in st.get("markings", []):
            if near(m["path"]):
                d.line([px(x, y) for x, y in m["path"]], fill=(255, 220, 0, 230) if m["colour"] == "yellow" else (255, 255, 255, 230), width=1)
        for c in st.get("crosswalks", []):
            if near([c["a"], c["b"]]):
                d.line([px(*c["a"]), px(*c["b"])], fill=(0, 220, 255, 160), width=max(2, int(c["width"] * ppm)))

    # existing spec for this area
    spec_path = ROOT / "data" / "landscape" / f"{area}.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8")) if spec_path.exists() else None
    if spec:
        for k in ("steps", "ramps"):
            for s in spec.get(k, []):
                q = [s["bottom"][0], s["bottom"][1], s["top"][1], s["top"][0]]
                d.polygon([px(x, y) for x, y in q], outline=(255, 140, 0, 255))
        for m in spec.get("markings", []):
            d.line([px(x, y) for x, y in m["path"]], fill=(0, 200, 255, 255), width=1)
        for c in spec.get("crosswalks", []):
            d.line([px(*c["from"]), px(*c["to"])], fill=(0, 200, 255, 200), width=max(2, int(c.get("width", 3) * ppm)))
        for s in spec.get("surfaces", []):
            c = SURF_COL.get(s.get("type"), (0, 120, 255))
            d.polygon([px(x, y) for x, y in s["polygon"]], fill=c + (110,), outline=(0, 90, 255, 255))
        for l in spec.get("lines", []):
            d.line([px(x, y) for x, y in l["path"]], fill=(0, 60, 255, 255), width=max(2, int(l.get("width", 0.4) * ppm)))
        for o in spec.get("objects", []):
            if "x" in o:
                X_, Y_ = px(o["x"], o["y"])
                d.rectangle([X_ - 2, Y_ - 2, X_ + 2, Y_ + 2], fill=(0, 60, 255, 255))

    # buildings
    bld = json.loads((OUT / "buildings.json").read_text())["buildings"]
    near_b = []
    for b in bld:
        for p in b["parts"]:
            ring = p["outer"]
            if not any(x0 <= x <= x1 and y0 <= y <= y1 for x, y in ring):
                continue
            d.polygon([px(x, y) for x, y in ring], outline=(220, 30, 30, 255))
        if any(x0 <= x <= x1 and y0 <= y <= y1 for p in b["parts"] for x, y in p["outer"]):
            allpts = np.array([pt for p in b["parts"] for pt in p["outer"]])
            cxb, cyb = allpts.mean(0)
            near_b.append({"id": b["id"], "name": b["name"], "outline": b["parts"][0]["outer"] if b["parts"] else [],
                           "height": max((p["height"] for p in b["parts"]), default=None)})
            if b["name"] and x0 <= cxb <= x1 and y0 <= cyb <= y1:
                d.text(px(cxb, cyb), b["name"][:28], fill=(160, 0, 0, 255), font=f_med, anchor="mm")

    # trees
    trees = json.loads((RAW / "trees.json").read_text())["trees"]
    near_t = [t for t in trees if x0 - 5 <= t["x"] <= x1 + 5 and y0 - 5 <= t["y"] <= y1 + 5]
    for t in near_t:
        X_, Y_ = px(t["x"], t["y"])
        rr = t["r"] * ppm
        d.ellipse([X_ - rr, Y_ - rr, X_ + rr, Y_ + rr], outline=(0, 140, 0, 255), width=2)
        d.ellipse([X_ - 2, Y_ - 2, X_ + 2, Y_ + 2], fill=(0, 100, 0, 255))
        d.text((X_ + 3, Y_ - 12), t["id"], fill=(0, 70, 0, 255), font=f_small)

    # grid
    for v in range(int(math.floor(x0 / 10) * 10), int(x1) + 1, 10):
        X_, _ = px(v, 0)
        major = v % 50 == 0
        d.line([(X_, 0), (X_, H)], fill=(0, 0, 0, 120 if major else 45), width=1)
        if major:
            d.text((X_ + 2, 2), f"x={v}", fill=(0, 0, 0, 255), font=f_med)
    for v in range(int(math.floor(y0 / 10) * 10), int(y1) + 1, 10):
        _, Y_ = px(0, v)
        major = v % 50 == 0
        d.line([(0, Y_), (W, Y_)], fill=(0, 0, 0, 120 if major else 45), width=1)
        if major:
            d.text((2, Y_ + 2), f"y={v}", fill=(0, 0, 0, 255), font=f_med)
    d.text((W - 8, 8), "N ↑", fill=(0, 0, 0, 255), font=f_med, anchor="ra")
    img = Image.alpha_composite(img, over).convert("RGB")

    dest = CTX_DIR / area
    dest.mkdir(parents=True, exist_ok=True)
    img.save(dest / "map.png")
    lon, lat = to_wgs(cx, cy)
    ctx = {
        "area": area, "center": [cx, cy], "centerLatLon": [round(lat, 7), round(lon, 7)], "half": half,
        "bbox": [x0, y0, x1, y1], "pixelsPerMetre": ppm, "elevOffset": ELEV_OFFSET,
        "pixelToLocal": f"x = {x0} + px/{ppm};  y = {y1} - py/{ppm}",
        "groundZRange": [round(float(dem.min()) - ELEV_OFFSET, 2), round(float(dem.max()) - ELEV_OFFSET, 2)],
        "buildings": near_b,
        "trees": near_t,
        "osmGround": [g for g in ground if any(x0 <= x <= x1 and y0 <= y <= y1 for ring in g["rings"] for x, y in ring)],
    }
    (dest / "context.json").write_text(json.dumps(ctx))
    print(f"{dest / 'map.png'} ({W}x{H}px, {ppm} px/m); {len(near_b)} buildings, {len(near_t)} trees, "
          f"{len(ctx['osmGround'])} OSM ground features; spec {'found' if spec else 'not yet created'}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    if a[0] == "geo":
        geo_cli(a[1:])
    else:
        half = float(a[a.index("--half") + 1]) if "--half" in a else 90.0
        ppm = float(a[a.index("--ppm") + 1]) if "--ppm" in a else 5.0
        main(a[0], float(a[1]), float(a[2]), half, ppm)
