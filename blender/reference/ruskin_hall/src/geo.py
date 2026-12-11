"""Plan helpers for the facade pass: (u, v) / (s, t) -> world x, y -> lat/lon, plus DEM grade.
    pipeline/.venv/Scripts/python blender/reference/ruskin_hall/src/geo.py
"""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "pipeline"))
from config import to_wgs  # noqa
import numpy as np

HERE = Path(__file__).resolve().parents[1]
TH, PH = math.radians(43.6), math.radians(-24.5)
C, S, CP, SP = math.cos(TH), math.sin(TH), math.cos(PH), math.sin(PH)
W = lambda u, v: (u * C - v * S, u * S + v * C)
ST = lambda s, t: (s * CP - t * SP, s * SP + t * CP)
ref = json.load(open(HERE / "ref.json"))
d = ref["dem"]
DZ = np.array(d["z"]).reshape(d["ny"], d["nx"])


def gz(x, y):
    i = min(max(int(round((x - d["x0"]) / d["cell"])), 0), d["nx"] - 1)
    j = min(max(int(round((y - d["y0"]) / d["cell"])), 0), d["ny"] - 1)
    return float(DZ[j, i])


def ll(x, y):
    lon, lat = to_wgs(x, y)
    return lat, lon


if __name__ == "__main__":
    pts = {"SW corner": W(-323.8, 571.6), "NW corner": W(-323.8, 621.15), "N wing NE": W(-294.35, 621.15),
           "S wall mid": W(-280, 571.6), "annex SE": W(*ST(-471.65, 411.2)), "annex NE": W(*ST(-471.65, 429.1)),
           "annex front mid": W(*ST(-471.65, 420.15)), "W court mouth": W(-323.8, 596.4), "spine E mid": W(-297.25, 596)}
    for k, (u, v) in pts.items():
        x, y = u, v
        print(f"{k:16s} x {x:8.2f} y {y:8.2f}  lat/lon {ll(x, y)[0]:.7f},{ll(x, y)[1]:.7f}  dem {gz(x, y):.2f}")
