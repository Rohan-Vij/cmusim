"""Fetch the bus route relations and bus stops of the map area from OSM (Overpass, the mirrors of fetch_osm.py).

Output: data/raw/<AOI tag>/bus_routes.json: the relations with their members' geometry inside the area, and the stops.
A small query of its own, so the big OSM extract (and everything built from it) stays as it is.
"""
import json
import sys

import requests

from config import RAW_AOI, USER_AGENT, aoi_bbox_wgs
from fetch_osm import MIRRORS

BUS_RAW = RAW_AOI / "bus_routes.json"


def query(bbox):
    w, s, e, n = bbox
    b = f"{s},{w},{n},{e}"
    return f"""[out:json][timeout:60];
(relation["type"="route"]["route"="bus"]({b}););
out body geom({b});
(node["highway"="bus_stop"]({b}); node["public_transport"="platform"]({b}); node["public_transport"="stop_position"]({b}););
out meta;"""


def main(force=False):
    if BUS_RAW.exists() and not force:
        print(f"have {BUS_RAW}")
        return
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    for url in MIRRORS:
        try:
            r = requests.post(url, data={"data": query(aoi_bbox_wgs(pad_m=60))}, headers=headers, timeout=90)
        except requests.RequestException as e:
            print(f"  {url}: {e!r}")
            continue
        if r.ok and r.headers.get("content-type", "").startswith("application/json"):
            data = r.json()
            data["_source"] = url
            BUS_RAW.parent.mkdir(parents=True, exist_ok=True)
            BUS_RAW.write_text(json.dumps(data))
            print(f"saved {BUS_RAW}: {len(data['elements'])} elements, {len(r.content) / 1e3:.0f} kB, base {data.get('osm3s', {}).get('timestamp_osm_base')}")
            return
        print(f"  {url}: HTTP {r.status_code}")
    sys.exit("no Overpass mirror answered")


if __name__ == "__main__":
    main(force="--force" in sys.argv)
