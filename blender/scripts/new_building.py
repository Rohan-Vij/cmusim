"""Bootstrap a hero-building .blend in BACKGROUND Blender (parallel-safe: one file per building).

    blender -b --factory-startup --python blender/scripts/new_building.py -- <slug>

Prerequisite: `cd pipeline && uv run python export_reference.py <osm-id> <slug>` wrote
blender/reference/<slug>/ref.json. Creates blender/<slug>.blend with:
  - metric units, 1 unit = 1 m, the shared local frame (X east, Y north, Z = NAVD88 - 272)
  - collection REF (lidar points, DSM, terrain, OSM footprint, neighbours — never export/modify)
  - empty collection <SLUG> (upper-case) for the model with an empty child <SLUG>_MASSING (the passes add
    <SLUG>_FACADE_*, <SLUG>_ROOF*, <SLUG>_*_DETAIL ...; see tools/skills/hero-building/SKILL.md)
  - a camera "CAM" and a sun "SUN" for render_view.py
Re-running refreshes REF and keeps the model collections. Prints `CMUSIM_RESULT {...}` (kit/common.py).
"""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import common  # noqa: E402

ROOT = common.ROOT
slug = common.positional(common.script_args())[0]
blend = ROOT / "blender" / f"{slug}.blend"
if blend.exists():
    bpy.ops.wm.open_mainfile(filepath=str(blend))
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)

g = {"REF_JSON": str(ROOT / "blender" / "reference" / slug / "ref.json"), "__name__": "__ref__"}
exec((ROOT / "blender" / "scripts" / "import_reference.py").read_text(), g)

scene = bpy.context.scene
name = common.collection_name(slug)
if name not in bpy.data.collections:
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
if common.child_collection(bpy.data.collections[name], "MASSING") is None:
    bpy.data.collections[name].children.link(bpy.data.collections.new(f"{name}_MASSING"))
if "CAM" not in bpy.data.objects:
    cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM"))
    scene.collection.objects.link(cam)
    scene.camera = cam
if "SUN" not in bpy.data.objects:
    sun = bpy.data.objects.new("SUN", bpy.data.lights.new("SUN", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (0.9, 0.2, 2.4)
    scene.collection.objects.link(sun)
bpy.ops.wm.save_as_mainfile(filepath=str(blend))
print(f"ready: {blend} | REF {g['result']['pointCount']} lidar points | model collection {name}")
common.emit({"blend": str(blend), "collection": name, "lidarPoints": g["result"]["pointCount"]})
