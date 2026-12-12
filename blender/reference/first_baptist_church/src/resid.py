"""List every roof-residual cell hero verify compares (plan frame u, v, model z, dsm z). Headless, does not save."""
import math
REF_JSON = r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/first_baptist_church/ref.json"
MODEL_COLLECTION = "FIRST_BAPTIST_CHURCH"
exec(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/scripts/verify_against_lidar.py").read())
c, s = math.cos(math.radians(43.5)), math.sin(math.radians(43.5))
for w in sorted(worst, key=lambda w: (w[1] * c + w[2] * s)):
    _, x, y, zm, zd = w
    print("RES u %7.1f v %6.1f model %6.2f dsm %6.2f d %+.2f" % (x * c + y * s, -x * s + y * c, zm, zd, zm - zd))
