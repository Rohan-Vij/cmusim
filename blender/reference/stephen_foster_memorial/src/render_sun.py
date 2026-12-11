"""render_view.py with the sun placed for the view (the stock sun is fixed at az 215, which leaves south faces in shadow).

    blender -b blender/stephen_foster_memorial.blend --python blender/reference/stephen_foster_memorial/src/render_sun.py -- \
        --sun-z <deg> <render_view.py args...>

--sun-z rotates the sun about Z: 0 = light from the south, 30 = from the SE, -60 = from the WSW, 180 = from the north.
Run inside node scripts/render-lock.mjs acquire/release. Never saves.
"""
import sys
from pathlib import Path

argv = sys.argv[sys.argv.index("--") + 1:]
sun_z = float(argv[argv.index("--sun-z") + 1]) if "--sun-z" in argv else 215.0
src = (Path(__file__).resolve().parents[3] / "scripts" / "render_view.py").read_text(encoding="utf-8")
src = src.replace("math.radians(215)", f"math.radians({sun_z})")
exec(compile(src, "render_view.py", "exec"), {"__name__": "__main__"})
