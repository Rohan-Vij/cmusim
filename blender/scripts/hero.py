"""Headless entry point of the hero-building kit. Opens the .blend read-only: it never saves.

    blender -b blender/<slug>.blend --python blender/scripts/hero.py -- <slug> <command> [options]

commands
    stats     triangles, objects, materials, glass naming, proxy sizes and budget checks
    verify    lidar check (verify_against_lidar.py) against blender/reference/<slug>/ref.json
    proxies   build SHADOW_<SLUG> / COLLIDER_<SLUG> in memory and report their size (nothing written)
    export    glTF export with proxies + extras (export_glb.py) to --out (default public/models/<slug>.raw.glb)
options
    --out <path>    export target
    --ref <path>    ref.json for verify (default blender/reference/<slug>/ref.json, then next to the .blend)
    --json <path>   also write the result JSON to this file
    --no-proxies    export without proxies
    --accept-iou "<reason>"   verify: waive the IoU gate (recorded in verify.json and the manifest)

Every command prints one line `CMUSIM_RESULT <json>` (kit/common.py) and exits non-zero when a hard
budget check fails (stats) or the command errors. Example: `... --python blender/scripts/hero.py -- tepper stats`.
Budgets (ARCHITECTURE.md, "Hero buildings"): <= 60k triangles, proxies within SHADOW/COLLIDER budgets.
"""
import sys
import traceback
from pathlib import Path

import bpy

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
from kit import common, proxies  # noqa: E402

TRI_BUDGET = 60000
COMMANDS = ("stats", "verify", "proxies", "export")


def glass_check(objs):
    """Glass naming: see-through materials (alpha < 1 or transmission > 0) must have Glass in the name, because
    the runtime finds glass by name (night interiors, reflections). Opaque spandrels are *SpandrelGlass*."""
    issues, glass = [], []
    for m in sorted({s.material for o in objs if o.type == "MESH" for s in o.material_slots if s.material},
                    key=lambda m: m.name):
        name = m.name.lower()
        alpha, transmission = 1.0, 0.0
        if m.node_tree is not None:
            bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is not None:
                alpha = float(bsdf.inputs["Alpha"].default_value)
                t = bsdf.inputs.get("Transmission Weight") or bsdf.inputs.get("Transmission")
                transmission = float(t.default_value) if t is not None else 0.0
        see_through = alpha < 0.999 or transmission > 0.001
        if "glass" in name:
            glass.append(m.name)
        if see_through and "glass" not in name:
            issues.append(f"{m.name}: transparent (alpha {alpha:.2f}, transmission {transmission:.2f}) but not named *Glass*")
    return glass, issues


def cmd_stats(slug, coll, args):
    objs = common.model_objects(coll)
    meshes = [o for o in objs if o.type == "MESH"]
    tris = common.evaluated_triangles(objs)
    mats = sorted(common.material_names(objs))
    glass, glass_issues = glass_check(objs)
    signs = [o.name for o in objs if o.name.upper().startswith("SIGN_")]
    sign_issues = [f"{n}: no custom property 'text'" for n in signs if "text" not in bpy.data.objects[n]]
    built, report = proxies.build_all(coll, slug)
    proxies.remove(built)
    children = [c.name for c in coll.children]
    checks = {
        "triangles": {"value": tris, "max": TRI_BUDGET, "ok": tris <= TRI_BUDGET},
        "glassNaming": {"issues": glass_issues, "ok": not glass_issues},
        "signs": {"issues": sign_issues, "ok": not sign_issues},
        "massing": {"collection": f"{coll.name}_MASSING", "ok": common.child_collection(coll, "MASSING") is not None},
    }
    for name, info in report.items():
        checks[name] = {"value": info["tris"], "max": info["budget"], "ok": info["ok"]}
    return {
        "slug": slug, "blend": bpy.data.filepath, "collection": coll.name, "children": children,
        "objects": len(objs), "meshObjects": len(meshes), "triangles": tris, "materials": len(mats),
        "materialNames": mats, "glassMaterials": glass, "signs": signs, "proxies": report, "checks": checks,
        "ok": all(c["ok"] for k, c in checks.items() if k != "massing"),
    }


def ref_path(slug, args):
    cands = [args_opt(args, "--ref"), common.ROOT / "blender" / "reference" / slug / "ref.json",
             Path(bpy.data.filepath).resolve().parent / "reference" / slug / "ref.json"]
    for p in cands:
        if p and Path(p).exists():
            return Path(p)
    raise FileNotFoundError(f"no ref.json for {slug} (tried {[str(c) for c in cands if c]}); "
                            f"run: node scripts/hero.mjs ref {slug} --osm <way/N>")


def args_opt(args, name):
    return common.opt(args, name)


def cmd_verify(slug, coll, args):
    ref = ref_path(slug, args)
    g = {"REF_JSON": str(ref), "MODEL_COLLECTION": coll.name, "__name__": "__verify__",
         "__file__": str(SCRIPTS / "verify_against_lidar.py")}
    exec((SCRIPTS / "verify_against_lidar.py").read_text(encoding="utf-8"), g)
    r = dict(g["result"])
    r["ref"] = str(ref)
    # thresholds: kit/common.py VERIFY_GATE (fails the stage) and VERIFY_TARGET (reported only)
    gate = common.threshold_misses(r, common.VERIFY_GATE)
    waiver = args_opt(args, "--accept-iou")
    if waiver:
        r["iou_waiver"] = waiver
        gate = [m for m in gate if not m.startswith("iou_lidar_tolerant ")]
    r["gate_missed"] = gate
    r["targets_missed"] = common.threshold_misses(r, common.VERIFY_TARGET)
    r["ok"] = not gate
    return r


def cmd_proxies(slug, coll, args):
    built, report = proxies.build_all(coll, slug)
    proxies.remove(built)
    return {"slug": slug, "proxies": report, "ok": all(i["ok"] for i in report.values())}


def cmd_export(slug, coll, args):
    out = Path(args_opt(args, "--out") or common.ROOT / "public" / "models" / f"{slug}.raw.glb").resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    g = {"MODEL_COLLECTION": coll.name, "OUT_GLB": str(out), "EXPORT_PROXIES": "--no-proxies" not in args,
         "EXPORT_EXTRAS": True, "__name__": "__export__", "__file__": str(SCRIPTS / "export_glb.py")}
    exec((SCRIPTS / "export_glb.py").read_text(encoding="utf-8"), g)
    r = dict(g["result"])
    r["kb"] = round(out.stat().st_size / 1024, 1)
    r["ok"] = r["triangles"] <= TRI_BUDGET and all(i["ok"] for i in r.get("proxies", {}).values())
    return r


def main():
    args = common.script_args()
    pos = common.positional(args)
    if len(pos) < 2 or pos[1] not in COMMANDS:
        raise SystemExit(f"usage: blender -b <slug>.blend --python hero.py -- <slug> {'|'.join(COMMANDS)} [--out p] [--json p]")
    slug, command = pos[0], pos[1]
    coll = common.model_collection(slug)
    result = {"stats": cmd_stats, "verify": cmd_verify, "proxies": cmd_proxies, "export": cmd_export}[command](slug, coll, args)
    result.setdefault("slug", slug)
    result["command"] = command
    common.emit(result, args_opt(args, "--json"))
    return 0 if result.get("ok", True) else 2


try:
    code = main()
except SystemExit:
    raise
except Exception as e:  # noqa: BLE001 — report as JSON, exit non-zero
    traceback.print_exc()
    common.emit({"ok": False, "error": f"{type(e).__name__}: {e}"})
    code = 1
sys.stdout.flush()
# never save: quit without touching the .blend (Blender -b would otherwise just exit 0)
sys.exit(code)
