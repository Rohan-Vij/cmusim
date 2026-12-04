# Hero building manifests

One file per hand-built building: `data/heroes/<slug>.json`. A modeling lane writes only its own
manifest, so lanes never serialize on a shared file. `pipeline/build_buildings.py` reads every
manifest and merges it into `public/data/buildings.json`. When a manifest and `data/overrides.json`
disagree on the same OSM id, the manifest wins.

`node scripts/hero.mjs manifest <slug>` writes or updates the file from the stage reports in
`blender/reference/<slug>/hero/` (verify.json, pack.json). It keeps the hand-edited fields
(`name`, `hideProcedural`, `lighting`, `viewpoints`, `sources`, and any extra keys).

## Schema

```jsonc
{
  "slug": "tepper",                 // lower_snake_case; blender/<slug>.blend, collection <SLUG>, public/models/<slug>.glb
  "osm": "way/583510520",           // the OSM outline this model replaces ("way/N" or "relation/N")
  "name": "Tepper Building",        // display name (loading screen, debug tooltip); also the map label of a building
                                    // OSM leaves unnamed (not placeholders like "... (way/N)" or "(identify) ...")
  "model": "models/tepper.glb",     // path under public/
  "hideProcedural": ["way/123"],    // other OSM ids (outlines or building:part ways) whose procedural mesh
                                    // this model also replaces, e.g. separate ways for wings of the same complex
  "cmu": false,                     // only for a hand-built neighbour that isn't CMU's (Phipps, Central Catholic ...):
                                    // the maps draw it gold instead of CMU red (default: CMU's)
  "lighting": {                     // optional night-lighting options (src/render/archLighting.ts):
    "floorHeight": 4.5,             //   m between lit floors in glass
    "spacing": 12,                  //   m between facade uplights around the footprint
    "warm": "#ffc58a",              //   fixture colour
    "intensity": 1,                 //   fixture strength
    "off": false                    //   no architectural lighting at all
  },
  "viewpoints": [                   // named views for checks and screenshots (same fields as the app URL)
    { "name": "forbes-front", "x": -6, "y": -59, "heading": 8, "pitch": 7, "alt": 0 }
  ],
  "metrics": {                      // written by hero.mjs; numbers, not targets
    "iou": 0.9912,                  //   verify_against_lidar iou_lidar_tolerant (gate >= 0.95, target >= 0.97)
    "roofMedian": 0.08,             //   roof_residual_median_abs in m (gate <= 0.3, target <= 0.15)
                                    //   (thresholds: blender/scripts/kit/common.py VERIFY_GATE / VERIFY_TARGET)
    "iouWaiver": "trees ...",       //   only when verify ran with --accept-iou "<reason>"
    "tris": 31993,                  //   visual triangles in the packed glb (budget <= 60k)
    "calls": 17,                    //   visual primitives = main-pass draw calls
    "kb": 662.9                     //   size of the packed glb
  },
  "sources": ["https://..."],       // published facts, drawings and photos used (never Google imagery)
  "standalone": {                   // optional: the model replaces no OSM building (a sculpture, a kiosk);
    "x": 221.6, "y": -95.5,         //   `osm` may then be any OSM id (e.g. "node/N"), and build_buildings.py
    "type": "artwork"               //   emits a model-only entry {id: osm, parts: [], model, hero, lighting}
  },
  "note": "free text"
}
```

Coordinates use the shared local frame: x = east, y = north in metres, origin 40.4450 N, 79.9455 W.
`heading` is a compass bearing (0 = north, 90 = east) and `alt` is metres above the ground (0 = eye level).

## What build_buildings.py emits

For the building whose id equals `osm`:

- `model`: the glb path, which replaces the procedural mesh.
- `modelNote`: the manifest `note`.
- `hero`: `{ "slug", "metrics" }`.
- `lighting`: the manifest `lighting` object (only when it is non-empty).

Each id in `hideProcedural` is dropped, the same as `{"hide": true}` in overrides.json.
A `standalone` manifest whose `osm` id is not an emitted building gets its own entry with no `parts`
(ground from the DEM at `x, y`), so the hero loader picks the glb up like any other hero.

## Steam from a stack

A stack that steams (the Bellefield Boiler Plant's) gets its plume from `data/plumes.json`, not from the manifest:
`x`, `y`, `z` (the lip, same frame as here) and `r` (outer radius at the lip), measured from the lidar. The plume
doesn't read the glb, so model the stack's lip at that position and height and the two line up.

## The glb

`public/models/<slug>.glb` is produced by `scripts/model-pack.mjs`. The node naming contract
(visual meshes, `SHADOW_<SLUG>`, `COLLIDER_<SLUG>`, `SIGN_<n>`, the `_GLASSID` attribute) is described
in ARCHITECTURE.md under "glb conventions". The runtime hero loader (src/heroes/) puts `SHADOW_<SLUG>` on
the shadow-only layer and uses `COLLIDER_<SLUG>` for collision instead of the visual meshes; a glb without
them still loads, on fallbacks (every visual triangle casts and collides). `hero.mjs manifest` refuses a glb
whose `hero/pack.json` is missing or not ok (`--allow-unpacked` registers a legacy export: today `cic` and
`hamburg_hall`).
