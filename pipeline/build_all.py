"""Run the full data pipeline: fetch (cached) -> rasters -> lidar points -> buildings -> ground -> landscape -> terrain -> meta."""
import json
import sys
from datetime import datetime, timezone

import build_bridges
import build_buildings
import build_canopy
import build_ground
import build_landscape
import build_parking
import build_railway
import build_terrain
import build_trees
import fetch_lidar
import fetch_osm
import lidar_points
import rasters
from config import AOI_CENTER, AOI_HALF, ELEV_OFFSET, HALF_SIZE_M, LIDAR_PROJECT, ORIGIN_LAT, ORIGIN_LON, OUT


def main():
    fetch_osm.main(force="--refresh-osm" in sys.argv)
    fetch_lidar.main()
    rasters.build_cache()
    if "--rebuild-points" in sys.argv or not lidar_points.CACHE.exists():
        lidar_points.build_cache()
    build_buildings.main()
    build_ground.main()
    build_trees.main()
    if not build_landscape.main():
        print("landscape validation errors (see above)")
    build_canopy.main()  # reads the final trees.json
    terrain = build_terrain.main()  # evens the ground under the painted walks and roads: after ground and landscape
    build_bridges.main(terrain)  # reads the painted ground (ground + landscape) at the deck ends; trims streets.json kerbs
    build_railway.main(terrain)  # reads the terrain, the streets.json roads (level crossings) and bridges.json (decks over the line)
    build_parking.main()  # reads the final trees, landscape, ground and streets
    meta = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "origin": {"lat": ORIGIN_LAT, "lon": ORIGIN_LON},
        "crs": f"+proj=tmerc +lat_0={ORIGIN_LAT} +lon_0={ORIGIN_LON} +k=1 +ellps=GRS80 +units=m",
        "elevOffset": ELEV_OFFSET,
        "halfSize": HALF_SIZE_M,
        "aoi": {"center": list(AOI_CENTER), "half": list(AOI_HALF)},
        "lidar": LIDAR_PROJECT,
        "terrain": terrain,
    }
    (OUT / "meta.json").write_text(json.dumps(meta, indent=2))
    print("wrote", OUT / "meta.json")


if __name__ == "__main__":
    main()
