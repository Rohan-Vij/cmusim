"""Shared helpers for the headless Blender scripts (export_glb.py, verify_against_lidar.py, hero.py).

Conventions (see ARCHITECTURE.md, "Hero buildings"):
  - one .blend per building: blender/<slug>.blend
  - the model lives in collection <SLUG> (upper-case slug) and its child collections, e.g.
    <SLUG>_MASSING, <SLUG>_FACADE_*, <SLUG>_*_DETAIL; REF holds lidar/terrain context and is never exported
  - objects with hide_render are not part of the model
  - results are printed as one line `CMUSIM_RESULT <json>` so callers (scripts/hero.mjs) can parse them
"""
import json
import sys
from pathlib import Path

import bpy

MODEL_TYPES = {"MESH", "CURVE", "FONT"}
RESULT_TAG = "CMUSIM_RESULT"

# repo root = blender/scripts/kit/../../..
ROOT = Path(__file__).resolve().parents[3]


# --------------------------------------------------------------------------- CLI
def script_args(argv=None):
    """Arguments after Blender's `--` separator (empty list when there is none)."""
    argv = sys.argv if argv is None else argv
    return argv[argv.index("--") + 1:] if "--" in argv else []


def opt(args, name, default=None):
    """Value of `--name value` in args, else default."""
    return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else default


def positional(args):
    """Arguments that are neither `--flags` nor their values."""
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
            continue
        if a.startswith("--"):
            skip = a not in BOOL_FLAGS
            continue
        out.append(a)
    return out


BOOL_FLAGS = {"--no-proxies", "--quiet"}


# --------------------------------------------------------------------------- collections / objects
def all_objects(c):
    """Objects of collection c and all its child collections (depth first, collection order)."""
    objs = list(c.objects)
    for ch in c.children:
        objs += all_objects(ch)
    return objs


def collection_name(slug):
    return slug.upper()


def model_collection(name_or_slug):
    """The model's top collection: exact name first, then the upper-case slug."""
    for name in (name_or_slug, collection_name(name_or_slug)):
        c = bpy.data.collections.get(name)
        if c is not None:
            return c
    have = ", ".join(sorted(c.name for c in bpy.data.collections if not c.name.startswith("REF")))
    raise KeyError(f"no collection {name_or_slug!r} (or {collection_name(name_or_slug)!r}) in {bpy.data.filepath}; have: {have}")


def child_collection(coll, suffix):
    """Child collection named <COLL>_<SUFFIX> anywhere below coll, or None."""
    want = f"{coll.name}_{suffix}".upper()
    stack = list(coll.children)
    while stack:
        c = stack.pop()
        if c.name.upper() == want:
            return c
        stack += list(c.children)
    return None


def model_objects(coll, types=MODEL_TYPES):
    """Renderable model objects (what export_glb.py exports): given types, hide_render off."""
    return [o for o in all_objects(coll) if o.type in types and not o.hide_render]


def collections_of(obj, root):
    """Names of the collections between root and obj (inclusive of the one holding obj)."""
    path = []

    def walk(c, trail):
        if obj.name in c.objects:
            path.extend(trail + [c.name])
            return True
        return any(walk(ch, trail + [c.name]) for ch in c.children)

    walk(root, [])
    return path


# --------------------------------------------------------------------------- stats
def evaluated_triangles(objs, deps=None):
    """Triangles after modifiers (what the glTF exporter writes with export_apply=True)."""
    deps = deps or bpy.context.evaluated_depsgraph_get()
    tris = 0
    for o in objs:
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        ev.to_mesh_clear()
    return tris


def material_names(objs):
    return {s.material.name for o in objs if o.type == "MESH" for s in o.material_slots if s.material}


def world_mesh_data(objs, deps=None):
    """(verts, polys) of the evaluated meshes in world space — for BVH ray casts / proxies."""
    deps = deps or bpy.context.evaluated_depsgraph_get()
    verts, polys = [], []
    for obj in objs:
        if obj.type != "MESH":
            continue
        ev = obj.evaluated_get(deps)
        me = ev.to_mesh()
        mw = obj.matrix_world
        base = len(verts)
        verts += [mw @ v.co for v in me.vertices]
        polys += [[base + i for i in p.vertices] for p in me.polygons]
        ev.to_mesh_clear()
    return verts, polys


# --------------------------------------------------------------------------- results
def emit(result, out_json=None, tag=RESULT_TAG):
    """Print `<tag> <json>` on one line (machine-readable) and optionally write the JSON to a file."""
    text = json.dumps(result, default=str)
    if out_json:
        Path(out_json).parent.mkdir(parents=True, exist_ok=True)
        Path(out_json).write_text(json.dumps(result, indent=1, default=str))
    print(f"{tag} {text}", flush=True)
    return result
