"""Trees vs hero buildings: lidar trees that stand inside, or run into, a hand-built hero model.

Some lidar "trees" are returns off arcades, colonnades, overhangs or rooftop parts; others are real trees whose
trunk now sits inside a modelled volume. Either way they render through the geometry. This check loads every
hero manifest in data/heroes/*.json (whatever is there when it runs), decodes its glb (public/models/<slug>.glb,
meshopt + quantized, through the repo's own @gltf-transform / meshoptimizer in Node) and tests every tree of
public/data/trees.json near it:

  trunk-inside      a vertical ray up from the trunk base hits hero geometry an odd number of times (inside a
                    closed volume)
  trunk-covered     hero geometry directly above the trunk below the tree top (arcade, roof, overhang, deck)
  trunk-in-wall     the solid (collider) geometry comes within the trunk radius of the trunk, from the base to
                    the fork
  crown             the crown cylinder (trunk position, rendered radius, from the crown base to h) holds solid
                    geometry more than TOL deep (crown-graze: at most GRAZE x radius deep; crown-deep: deeper)

Solid geometry is the hero's COLLIDER_<SLUG> proxy (facade relief dropped; the visual meshes when a glb has no
proxy); the trunk ray tests use the visual meshes and the collider. Frames: glTF / three.js (X, Y, Z) is local
(x, y, z) = (X, -Z, Y). The crown radius is the one src/landscape/trees.ts draws (max(r, 1.2) x 1.12 for broadleaf),
and the ground is public/data/terrain.bin, as in the runtime.

Fixes go in data/tree_overrides.json (remove / kind, outside every landscape area) or in the landscape spec whose
boundary holds the tree (data/landscape/<area>.json trees.remove / trees.edit h, r), each with a note giving the
clash and the evidence. A clash checked and kept on purpose is acknowledged with "heroClash": "<kind>" on the tree's
data/tree_overrides.json entry or the area's trees.edit entry (plus the note), or on the trees.add entry for a tree
the spec adds itself (e.g. a shrub-tree on a modelled terrace, which is drawn from grade); acknowledged clashes are
listed but don't count. Then rebuild (uv run python build_landscape.py) and run this again until it reports 0 unresolved.

  uv run python tree_hero_clash.py                    # all heroes, exit 1 on any unresolved clash
  uv run python tree_hero_clash.py --hero scott_hall  # some heroes only (repeatable)
  uv run python tree_hero_clash.py --json out.json    # also write the clash list as JSON
  --trees <file>  check another trees.json (default public/data/trees.json)
  --tol <m>       crown tolerance (default 0.5 m)
"""
import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parent.parent
HEROES = ROOT / "data" / "heroes"
LANDSCAPE = ROOT / "data" / "landscape"
OVERRIDES = ROOT / "data" / "tree_overrides.json"
PUBLIC = ROOT / "public"

TOL = 0.5          # m of crown inside solid geometry that still passes
CROWN = 1.12       # broadleaf crown scale the renderer applies to r (used by --fix)
GRAZE = 0.35       # crown-graze up to this fraction of the crown radius, crown-deep beyond
STEP = 0.3         # m between sample points on collider triangles
LIFT = 0.3         # m above the ground where the trunk tests start (floor slabs and paving at grade don't count)
NEAR = 16.0        # m around a hero's bounds where trees are tested

# Node half: decode each glb (meshopt, KHR_mesh_quantization) into world-space triangle soups in the local frame.
NODE_DECODE = r"""
import fs from 'node:fs';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const [outDir, ...jobs] = process.argv.slice(2);
const report = {};
for (const job of jobs) {
  const [slug, file] = job.split('=');
  const doc = await io.read(file);
  const soups = { vis: [], col: [] };
  const v = [0, 0, 0], e = new Array(16);
  for (const node of doc.getRoot().listNodes()) {
    const mesh = node.getMesh();
    if (!mesh) continue;
    const name = node.getName() || mesh.getName() || '';
    if (name.startsWith('SHADOW_')) continue;
    const kind = name.startsWith('COLLIDER_') ? 'col' : 'vis';
    const m = node.getWorldMatrix();
    for (const p of mesh.listPrimitives()) {
      if (p.getMode() !== 4) continue;
      const pos = p.getAttribute('POSITION');
      if (!pos) continue;
      const n = pos.getCount();
      const xyz = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) {
        pos.getElement(i, v);
        const X = m[0] * v[0] + m[4] * v[1] + m[8] * v[2] + m[12];
        const Y = m[1] * v[0] + m[5] * v[1] + m[9] * v[2] + m[13];
        const Z = m[2] * v[0] + m[6] * v[1] + m[10] * v[2] + m[14];
        xyz[i * 3] = X; xyz[i * 3 + 1] = -Z; xyz[i * 3 + 2] = Y;   // three (X, Y, Z) -> local (x, y, z)
      }
      const idx = p.getIndices();
      const nt = idx ? idx.getCount() / 3 : n / 3;
      const tri = new Float32Array(nt * 9);
      for (let t = 0; t < nt * 3; t++) {
        const k = idx ? idx.getScalar(t) : t;
        tri[t * 3] = xyz[k * 3]; tri[t * 3 + 1] = xyz[k * 3 + 1]; tri[t * 3 + 2] = xyz[k * 3 + 2];
      }
      soups[kind].push(tri);
    }
  }
  report[slug] = {};
  for (const kind of ['vis', 'col']) {
    const len = soups[kind].reduce((s, a) => s + a.length, 0);
    const all = new Float32Array(len);
    let o = 0;
    for (const a of soups[kind]) { all.set(a, o); o += a.length; }
    fs.writeFileSync(`${outDir}/${slug}.${kind}.f32`, Buffer.from(all.buffer));
    report[slug][kind] = len / 9;
  }
}
console.log(JSON.stringify(report));
"""


def load_heroes(only=None):
    """Every manifest with a glb on disk -> [{slug, name, osm, glb, vis (N,3,3), col (M,3,3), colProxy}]."""
    mans = []
    for p in sorted(HEROES.glob("*.json")):
        try:
            m = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            print(f"warn: {p.name}: unreadable manifest ({e})")
            continue
        slug = m.get("slug") or p.stem
        if only and slug not in only:
            continue
        glb = PUBLIC / m.get("model", f"models/{slug}.glb")
        if not glb.exists():
            print(f"warn: {slug}: no glb at {glb.relative_to(ROOT)}; skipped")
            continue
        mans.append({"slug": slug, "name": m.get("name", slug), "osm": m.get("osm"), "glb": glb})
    if not mans:
        return []
    with tempfile.TemporaryDirectory(prefix="tree_hero_clash_") as tmp:
        jobs = [f"{h['slug']}={h['glb']}" for h in mans]
        res = subprocess.run(["node", "--input-type=module", "-", tmp, *jobs], input=NODE_DECODE, text=True,
                             capture_output=True, cwd=ROOT)
        if res.returncode != 0:
            sys.exit(f"glb decode failed:\n{res.stderr}")
        counts = json.loads(res.stdout.strip().splitlines()[-1])
        for h in mans:
            for kind in ("vis", "col"):
                a = np.fromfile(Path(tmp) / f"{h['slug']}.{kind}.f32", dtype="<f4").astype("float64")
                h[kind] = a.reshape(-1, 3, 3)
            h["colProxy"] = counts[h["slug"]]["col"] > 0
            if not h["colProxy"]:
                h["col"] = h["vis"]
    return mans


class Terrain:
    """Bilinear heights from public/data/terrain.bin (the runtime's heightAt)."""

    def __init__(self):
        meta = json.loads((PUBLIC / "data" / "meta.json").read_text(encoding="utf-8"))["terrain"]
        self.nx, self.ny, self.cell = meta["nx"], meta["ny"], meta["cell"]
        self.x0, self.y0 = meta["x0"], meta["y0"]
        self.h = np.fromfile(PUBLIC / "data" / meta.get("float32File", "terrain.bin"), dtype="<f4").reshape(self.ny, self.nx)

    def __call__(self, x, y):
        fx = min(max((x - self.x0) / self.cell, 0), self.nx - 1.001)
        fy = min(max((y - self.y0) / self.cell, 0), self.ny - 1.001)
        i, j = int(fx), int(fy)
        u, v = fx - i, fy - j
        h = self.h
        return float((h[j, i] * (1 - u) + h[j, i + 1] * u) * (1 - v) + (h[j + 1, i] * (1 - u) + h[j + 1, i + 1] * u) * v)


def crown_dims(t):
    """(radius, crown base fraction of h) as src/landscape/trees.ts draws the tree."""
    conifer = t.get("kind") == "conifer" or t.get("form") == "conifer"
    k = 1.0 if conifer or t.get("kind") == "ornamental" else 1.12
    return max(t["r"], 1.2) * k, (0.08 if conifer else 0.25)


def trunk_radius(t):
    """src/physics/trunks.ts"""
    return min(0.55, max(0.12, (0.06 if t.get("kind") == "conifer" else 0.075) * t["r"]))


class Tris:
    """A triangle soup (N, 3, 3) with its per-triangle xy bounds, for vertical rays."""

    def __init__(self, tris):
        self.t = tris
        self.lo, self.hi = tris[:, :, :2].min(1), tris[:, :, :2].max(1)

    def __len__(self):
        return len(self.t)


def ray_up(ts, x, y):
    """z of every triangle crossed by the vertical line through (x, y)."""
    m = (ts.lo[:, 0] <= x) & (ts.hi[:, 0] >= x) & (ts.lo[:, 1] <= y) & (ts.hi[:, 1] >= y)
    tri = ts.t[m]
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    v0, v1 = b[:, :2] - a[:, :2], c[:, :2] - a[:, :2]
    p = np.array([x, y]) - a[:, :2]
    den = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]
    ok = np.abs(den) > 1e-9
    den = np.where(ok, den, 1)
    u = (p[:, 0] * v1[:, 1] - p[:, 1] * v1[:, 0]) / den
    w = (v0[:, 0] * p[:, 1] - v0[:, 1] * p[:, 0]) / den
    hit = ok & (u >= 0) & (w >= 0) & (u + w <= 1)
    z = a[:, 2] + u * (b[:, 2] - a[:, 2]) + w * (c[:, 2] - a[:, 2])
    return np.sort(z[hit])


def sample_tris(tris, step=STEP):
    """Points on every triangle, at most `step` apart along the edges (vectorised per subdivision count)."""
    e = np.stack([np.linalg.norm(tris[:, 1] - tris[:, 0], axis=1), np.linalg.norm(tris[:, 2] - tris[:, 1], axis=1),
                  np.linalg.norm(tris[:, 0] - tris[:, 2], axis=1)], 1).max(1)
    n = np.clip(np.ceil(e / step), 1, 400).astype(int)
    out = []
    for k in np.unique(n):
        sel = tris[n == k]
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing="ij")
        keep = i + j <= k
        u, v = i[keep] / k, j[keep] / k
        w = 1 - u - v
        out.append((sel[:, 0, None, :] * w[None, :, None] + sel[:, 1, None, :] * u[None, :, None]
                    + sel[:, 2, None, :] * v[None, :, None]).reshape(-1, 3))
    return np.concatenate(out) if out else np.zeros((0, 3))


def spec_areas():
    """[(area, file, prepared polygon)] of every landscape spec with a boundary."""
    out = []
    for p in sorted(LANDSCAPE.glob("*.json")):
        try:
            s = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        b = s.get("boundary") or []
        if len(b) >= 3:
            g = shapely.Polygon(b)
            if not g.is_valid:
                g = g.buffer(0)
            shapely.prepare(g)
            out.append((s.get("area", p.stem), p.name, g, s))
    return out


def acknowledged(areas):
    """tree id -> (heroClash value, source) for clashes checked and kept on purpose."""
    ack = {}
    if OVERRIDES.exists():
        for e in json.loads(OVERRIDES.read_text(encoding="utf-8")).get("trees", []):
            if e.get("heroClash"):
                ack[e["id"]] = (e["heroClash"], OVERRIDES.name)
    for area, fname, _, s in areas:
        for e in s.get("trees", {}).get("edit", []):
            if e.get("heroClash"):
                ack[e["id"]] = (e["heroClash"], fname)
        # a tree the spec adds (id <area>:t<k>, build_landscape.apply_tree_edits) carries its own acknowledgement
        for k, a in enumerate(s.get("trees", {}).get("add", [])):
            if a.get("heroClash"):
                ack[f"{area}:t{k}"] = (a["heroClash"], fname)
    return ack


def check(trees, heroes, terrain, tol=TOL):
    clashes = []
    txy = np.array([[t["x"], t["y"]] for t in trees]) if trees else np.zeros((0, 2))
    for h in heroes:
        allv = np.concatenate([h["vis"], h["col"]]) if h["colProxy"] else h["vis"]
        if not len(allv):
            continue
        lo, hi = allv.reshape(-1, 3).min(0), allv.reshape(-1, 3).max(0)
        near = np.where((txy[:, 0] > lo[0] - NEAR) & (txy[:, 0] < hi[0] + NEAR) &
                        (txy[:, 1] > lo[1] - NEAR) & (txy[:, 1] < hi[1] + NEAR))[0]
        if not len(near):
            continue
        pts = sample_tris(h["col"])
        kd = cKDTree(pts[:, :2])
        vis, col = Tris(h["vis"]), Tris(h["col"])
        for k in near:
            t = trees[k]
            g = terrain(t["x"], t["y"])
            R, base = crown_dims(t)
            top = g + max(t["h"], 2.5)
            found = []
            # trunk tests: vertical ray through the trunk against the visual meshes and the collider
            zv, zc = ray_up(vis, t["x"], t["y"]), ray_up(col, t["x"], t["y"])
            above_v, above_c = zv[zv > g + LIFT], zc[zc > g + LIFT]
            above = np.concatenate([above_v, above_c])
            if len(above_c) % 2 == 1 or (not h["colProxy"] and len(above_v) % 2 == 1):
                found.append({"kind": "trunk-inside", "detail": f"inside a closed volume, {len(above_c)} collider faces above"})
            elif len(above) and above.min() < top:
                found.append({"kind": "trunk-covered", "detail": f"hero geometry {above.min() - g:.1f} m above the trunk base, tree {t['h']:.1f} m tall"})
            # trunk in a wall
            tr = trunk_radius(t)
            fork = g + max(1.8, 0.3 * t["h"])
            idx = kd.query_ball_point([t["x"], t["y"]], tr + 0.05)
            if idx:
                z = pts[idx, 2]
                if np.any((z > g + LIFT) & (z < fork)):
                    found.append({"kind": "trunk-in-wall", "detail": f"solid geometry within the {tr:.2f} m trunk radius below the fork"})
            # crown cylinder
            idx = kd.query_ball_point([t["x"], t["y"]], R)
            if idx:
                p = pts[idx]
                band = (p[:, 2] > g + base * t["h"]) & (p[:, 2] < top)
                if band.any():
                    d = np.hypot(p[band, 0] - t["x"], p[band, 1] - t["y"])
                    depth = R - d.min()
                    if depth > tol:
                        kind = "crown-graze" if depth <= GRAZE * R else "crown-deep"
                        zs = p[band, 2] - g
                        found.append({"kind": kind, "detail": f"solid geometry {depth:.1f} m into the {R:.1f} m crown "
                                      f"(nearest {d.min():.1f} m from the trunk, at {zs.min():.0f}-{zs.max():.0f} m)",
                                      "depth": round(float(depth), 2)})
            if found:
                clashes.append({"tree": t["id"], "hero": h["slug"], "x": t["x"], "y": t["y"], "h": t["h"], "r": t["r"],
                                "kind": t.get("kind"), "source": t.get("edited") or t.get("added") or "lidar",
                                "clashes": found})
    return clashes


def main():
    ap = argparse.ArgumentParser(description="Lidar trees inside or through hand-built hero buildings")
    ap.add_argument("--hero", action="append", help="check this hero slug only (repeatable)")
    ap.add_argument("--trees", default=str(PUBLIC / "data" / "trees.json"))
    ap.add_argument("--tol", type=float, default=TOL, help="crown tolerance in m (default %(default)s)")
    ap.add_argument("--json", help="write the clash list here")
    ap.add_argument("--fix", action="store_true", help="write default fixes for unresolved clashes (trunk -> remove, crown -> shrink r)")
    a = ap.parse_args()
    trees = json.loads(Path(a.trees).read_text(encoding="utf-8"))["trees"]
    heroes = load_heroes(set(a.hero) if a.hero else None)
    print(f"{len(heroes)} heroes, {len(trees)} trees ({Path(a.trees).name})")
    terrain = Terrain()
    areas = spec_areas()
    ack = acknowledged(areas)
    clashes = check(trees, heroes, terrain, a.tol)
    unresolved = 0
    per_hero = {}
    for c in clashes:
        c["area"] = next((f"{area} ({fname})" for area, fname, g, _ in areas
                          if shapely.contains_xy(g, c["x"], c["y"])), None)
        kinds = {f["kind"] for f in c["clashes"]}
        a_kind = ack.get(c["tree"])
        # an acknowledgement covers the clash kinds it names ("crown-graze", or "any")
        c["acknowledged"] = bool(a_kind) and (a_kind[0] == "any" or kinds <= set(a_kind[0].split(",")))
        if not c["acknowledged"]:
            unresolved += 1
        per_hero.setdefault(c["hero"], []).append(c)
    for slug, cs in per_hero.items():
        print(f"\n{slug}: {len(cs)} clash(es)")
        for c in cs:
            where = c["area"] or "no landscape area -> data/tree_overrides.json"
            tag = f"  [acknowledged in {ack[c['tree']][1]}]" if c["acknowledged"] else ""
            print(f"  {c['tree']:>8} ({c['x']:.1f}, {c['y']:.1f}) h {c['h']} r {c['r']} {c['kind']}, {c['source']}; {where}{tag}")
            for f in c["clashes"]:
                print(f"           {f['kind']}: {f['detail']}")
    print(f"\n{len(clashes)} clash(es) over {len(per_hero)} hero(es); {len(clashes) - unresolved} acknowledged, "
          f"{unresolved} unresolved")
    if a.json:
        Path(a.json).write_text(json.dumps(clashes, indent=1, ensure_ascii=False), encoding="utf-8")
    if a.fix and unresolved:
        fix_clashes([c for c in clashes if not c["acknowledged"]])
        print("fixed: now run `uv run python build_landscape.py` and re-check")
    return 1 if unresolved else 0


def fix_clashes(clashes):
    """Default decisions (--fix): any trunk clash -> remove (a return off the building, or a tree the building now
    occupies); a crown-only clash -> shrink r so the drawn crown (r * CROWN) clears the geometry by TOL, or remove if
    that leaves less than MIN_R. Trees inside a landscape area are edited in that area's spec, others in
    data/tree_overrides.json. JSON is written with indent=1 like the hand-edited files."""
    MIN_R = 1.5
    by_file = {}
    for c in clashes:
        kinds = {f["kind"] for f in c["clashes"]}
        R = c["r"] * CROWN
        nearest = min((R - f["depth"] for f in c["clashes"] if "depth" in f), default=None)
        new_r = None if nearest is None else math.floor((nearest - TOL) / CROWN * 10) / 10
        why = "; ".join(f"{f['kind']}: {f['detail']}" for f in c["clashes"])
        if any(k.startswith("trunk") for k in kinds) or new_r is None or new_r < MIN_R:
            entry = {"id": c["tree"], "remove": True, "note": f"hero clash with {c['hero']} (auto --fix): {why}"}
        else:
            entry = {"id": c["tree"], "r": new_r, "note": f"hero clash with {c['hero']} (auto --fix): {why}; crown shrunk"}
        fname = c["area"].split("(")[-1].rstrip(")") if c.get("area") else None
        by_file.setdefault(fname, []).append(entry)
    for fname, entries in by_file.items():
        path = OVERRIDES if fname is None else ROOT / "data" / "landscape" / fname
        raw = path.read_text(encoding="utf-8")
        j = json.loads(raw)
        if fname is None:
            have = {e["id"]: e for e in j.setdefault("trees", [])}
            for e in entries:
                old = have.get(e["id"])
                if old is None:
                    j["trees"].append(e)
                    continue
                # the tree already has an entry (a kind fix, or an earlier hero's shrink): merge into it
                if e.get("remove"):
                    old["remove"] = True
                    old.pop("r", None)
                elif not old.get("remove"):
                    old["r"] = min(e["r"], old.get("r", e["r"]))
                old["note"] = f"{old['note']}; {e['note']}" if old.get("note") else e["note"]
        else:
            t = j.setdefault("trees", {})
            for e in entries:
                if e.get("remove"):
                    t.setdefault("remove", []).append(e["id"])
                else:
                    t.setdefault("edit", []).append({"id": e["id"], "r": e["r"], "note": e["note"]})
        path.write_text(json.dumps(j, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""),
                        encoding="utf-8", newline="\n")
        print(f"  {len(entries)} fix(es) -> {path.name}")


if __name__ == "__main__":
    sys.exit(main())
