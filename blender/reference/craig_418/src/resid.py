# Prints every roof residual cell of the lidar check (model - DSM) with its grid-G position. Read-only, never saves:
#   blender -b blender/craig_418.blend --python blender/reference/craig_418/src/resid.py
import math
ROOT = r"C:/Users/Rohan/Documents/code/2026/cmusim"
g = {"REF_JSON": ROOT + "/blender/reference/craig_418/ref.json", "MODEL_COLLECTION": "CRAIG_418", "__name__": "__v__"}
exec(open(ROOT + "/blender/scripts/verify_against_lidar.py").read(), g)
OX, OY, TH = -294.912, -36.072, 1.1
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
for ar, x, y, zm, zd in sorted(g["worst"], key=lambda w: (w[2], w[1])):
    dx, dy = x - OX, y - OY
    print("RES u %5.2f v %5.2f  model %.2f dsm %.2f  r %+.2f" % (dx * c + dy * s, -dx * s + dy * c, zm, zd, zm - zd))
