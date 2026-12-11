import math, sys
sys.path.insert(0, "C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/heinz_memorial_chapel/src/fix")
from ground_probe import g
vs = [385.4 + 0.5 * j for j in range(23)]
print("w\\v  " + " ".join(f"{v:6.1f}" for v in vs))
for k in range(-3, 12):
    w = 0.4 * k
    print(f"{w:5.2f} " + " ".join(f"{g(-395.5 - w, v):6.2f}" for v in vs))
