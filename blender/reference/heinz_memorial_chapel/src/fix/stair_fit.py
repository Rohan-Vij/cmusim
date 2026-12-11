import sys
sys.path.insert(0, "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/heinz_memorial_chapel/src/fix")
from ground_probe import g
def band(w, v0=387.5, v1=393.5):
    return max(g(-395.5 - w, v0 + (v1 - v0) * j / 24) for j in range(25))
for w in [x * 0.1 for x in range(0, 45)]:
    print(f"w {w:4.1f} band {band(w):.3f} full {band(w,386.4,395.5):.3f} axis {g(-395.5-w,390.95):.3f}")
