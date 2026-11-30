"""Fetch OSM data for the AOI: buildings, building:parts and ground cover.

Tries Overpass (POST, real User-Agent, several mirrors); falls back to the
main OSM API bbox call, which returns everything in the box. Output is
standard OSM JSON ({"elements": [...]}) cached at data/raw/osm.json.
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
  way["natural"]({b}); way["amenity"="parking"]({b});
  way["barrier"]({b}); node["natural"="tree"]({b});
);
(._;>;);
out body;"""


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
        r = requests.get(OSM_API, params={"bbox": ",".join(f"{v:.6f}" for v in bbox)},
                         headers=headers, timeout=180)
        r.raise_for_status()
        data = r.json()
        data["_source"] = OSM_API
    OSM_RAW.write_text(json.dumps(data))
    kinds = {}
    for e in data["elements"]:
        kinds[e["type"]] = kinds.get(e["type"], 0) + 1
    print(f"saved {OSM_RAW} from {data['_source']}: {kinds}")


if __name__ == "__main__":
    main(force="--force" in sys.argv)
