"""Fetch OSM data for the AOI: buildings, building:parts and ground cover.

Tries Overpass (POST, real User-Agent, several mirrors); falls back to the
main OSM API bbox call, which returns everything in the box (split into tiles,
because /map refuses boxes with more than 50,000 nodes). Output is standard OSM
JSON ({"elements": [...]}) cached at data/raw/<AOI tag>/osm.json (config.OSM_RAW).
"""
import json
import sys

import requests

from config import OSM_RAW, USER_AGENT, aoi_bbox_wgs

MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
OSM_API = "https://api.openstreetmap.org/api/0.6/map.json"


def overpass_query(bbox):
    w, s, e, n = bbox
    b = f"{s},{w},{n},{e}"
    return f"""[out:json][timeout:90];
(
  way["building"]({b}); relation["building"]({b});
  way["building:part"]({b}); relation["building:part"]({b});
  way["highway"]({b}); way["area:highway"]({b});
  way["landuse"]({b}); relation["landuse"]({b});
  way["leisure"]({b}); relation["leisure"]({b});
  way["natural"]({b}); relation["natural"]({b});
  way["amenity"="parking"]({b}); relation["amenity"="parking"]({b}); way["parking"]({b});
  way["place"="square"]({b}); relation["place"="square"]({b});
  way["barrier"]({b}); node["natural"="tree"]({b});
);
(._;>;);
out body;"""


def api_map(bbox, headers, depth=0):
    """Elements of an OSM API /map call over `bbox`, quartering the box while the API says it is too big."""
    w, s, e, n = bbox
    r = requests.get(OSM_API, params={"bbox": f"{w:.6f},{s:.6f},{e:.6f},{n:.6f}"}, headers=headers, timeout=300)
    if r.status_code == 400 and depth < 4:  # "You requested too many nodes"
        print(f"  /map box too big ({r.text.strip()[:80]}), splitting")
        mx, my = (w + e) / 2, (s + n) / 2
        seen, out = set(), []
        for sub in ((w, s, mx, my), (mx, s, e, my), (w, my, mx, n), (mx, my, e, n)):
            for el in api_map(sub, headers, depth + 1):
                k = (el["type"], el["id"])
                if k not in seen:
                    seen.add(k)
                    out.append(el)
        return out
    r.raise_for_status()
    els = r.json()["elements"]
    print(f"  /map {w:.4f},{s:.4f},{e:.4f},{n:.4f}: {len(els)} elements")
    return els


def main(force=False):
    if OSM_RAW.exists() and not force:
        print(f"have {OSM_RAW}")
        return
    OSM_RAW.parent.mkdir(parents=True, exist_ok=True)
    bbox = aoi_bbox_wgs(pad_m=60)  # pad so buildings straddling the edge are complete
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    data = None
    for url in MIRRORS:
        try:
            print(f"overpass: {url}")
            r = requests.post(url, data={"data": overpass_query(bbox)}, headers=headers, timeout=120)
            if r.ok and r.headers.get("content-type", "").startswith("application/json"):
                data = r.json()
                data["_source"] = url
                break
            print(f"  HTTP {r.status_code}")
        except requests.RequestException as e:
            print(f"  failed: {e!r}")
    if data is None:
        print("falling back to OSM API /map")
        data = {"elements": api_map(bbox, headers), "_source": OSM_API}
    OSM_RAW.write_text(json.dumps(data))
    kinds = {}
    for e in data["elements"]:
        kinds[e["type"]] = kinds.get(e["type"], 0) + 1
    print(f"saved {OSM_RAW} from {data['_source']}: {kinds}")


if __name__ == "__main__":
    main(force="--force" in sys.argv)
