"""Aerial progress render of a hero building's work-in-progress .blend (headless Blender, render-locked).

    python scripts/progress_shot.py <slug> <out.png> [--engine EEVEE|WORKBENCH] [--heading 225]

Frames the building from its reference footprint (blender/reference/<slug>/ref.json): an oblique from the
given compass heading (default 225 = from the south-west), looking at the footprint centre. Hides the
lidar reference except the terrain so the model reads clearly. Never saves the .blend.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"

args = sys.argv[1:]
slug, out = args[0], args[1]
engine = args[args.index("--engine") + 1] if "--engine" in args else "EEVEE"
heading = float(args[args.index("--heading") + 1]) if "--heading" in args else 225.0

ref = json.loads((ROOT / "blender" / "reference" / slug / "ref.json").read_text())
pts = [p for ring in ref["footprint"] for p in ring]
xs, ys = [p[0] for p in pts], [p[1] for p in pts]
cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
span = max(max(xs) - min(xs), max(ys) - min(ys), 20.0)
g = ref["ground"]["median"]
z_top = g + 25.0
p = ref["points"]
if p:
    zs = sorted(p[2::3])
    z_top = zs[int(len(zs) * 0.97)]
height = max(z_top - g, 10.0)
dist = span * 1.15 + height
t = math.radians(heading)
eye = (cx + math.sin(t) * dist, cy + math.cos(t) * dist, g + height * 0.9 + span * 0.35)
target = (cx, cy, g + height * 0.35)

lock = ["node", str(ROOT / "scripts" / "render-lock.mjs")]
label = f"progress-{slug}"
subprocess.run(lock + ["acquire", label], check=True)
try:
    cmd = [BLENDER, "-b", str(ROOT / "blender" / f"{slug}.blend"), "--python", str(ROOT / "blender" / "scripts" / "render_view.py"), "--",
           "--out", str(Path(out).resolve()), "--eye", ",".join(f"{v:.2f}" for v in eye), "--target", ",".join(f"{v:.2f}" for v in target),
           "--lens", "28", "--size", "1280x720", "--engine", engine, "--hide-ref"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    ok = Path(out).exists()
    print(("rendered " + out) if ok else ("FAILED\n" + r.stdout[-1500:] + r.stderr[-1500:]))
finally:
    subprocess.run(lock + ["release", label])
