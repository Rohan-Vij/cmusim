"""Edge and level statistics in the building frame (analysis helper)."""
import math
from pathlib import Path
import numpy as np
TH = math.radians(18.8)
P = np.load(Path(__file__).resolve().parent / "_pts.npy")
X, Y, Z = P.T
U = X * math.cos(TH) + Y * math.sin(TH)
V = -X * math.sin(TH) + Y * math.cos(TH)


def sel(u0, u1, v0, v1, z0, z1):
    return (U >= u0) & (U < u1) & (V >= v0) & (V < v1) & (Z >= z0) & (Z < z1)


def ext(name, m, axis, side):
    a = (U if axis == "u" else V)[m]
    if len(a) == 0:
        print(name, "none"); return
    q = np.percentile(a, 99.5) if side == "max" else np.percentile(a, 0.5)
    print(f"{name:28s} n={len(a):5d} {side} {axis} = {q:8.2f}  (extreme {a.max() if side=='max' else a.min():8.2f})")


ext("W wall (z>38)", sel(-450, -440, 365, 419, 38, 60), "u", "min")
ext("E wall main v365-377", sel(-428, -420, 365, 377, 38, 60), "u", "max")
ext("E wall main v407-419", sel(-428, -420, 407, 419, 38, 60), "u", "max")
ext("E bump v381-404 (z>44)", sel(-424, -414, 381, 404, 44, 60), "u", "max")
ext("46 block S v (u-428..-419)", sel(-428, -419, 374, 390, 44, 60), "v", "min")
ext("46 block N v", sel(-430, -419, 395, 410, 44.8, 60), "v", "max")
ext("46 block W u (v385-404)", sel(-436, -425, 385, 404, 44.8, 60), "u", "min")
ext("N wall main (z>38)", sel(-444, -425, 410, 425, 38, 60), "v", "max")
ext("low N part N edge", sel(-442, -420, 420, 432, 16, 20), "v", "max")
ext("low N part E edge", sel(-430, -414, 421, 428, 16, 20), "u", "max")
ext("low N part W edge", sel(-450, -436, 421, 428, 16, 20), "u", "min")
ext("low E strip E edge v406-420", sel(-424, -414, 406, 420, 16, 21), "u", "max")
ext("low SE E edge v363-378", sel(-424, -414, 363, 378, 14.5, 21), "u", "max")
for name, m in [("main roof 41", sel(-442, -432, 380, 415, 39, 42.5)),
                ("parapet W (u<-444.5)", sel(-446, -444.3, 375, 418, 42, 45)),
                ("parapet N", sel(-440, -426, 419.3, 421, 42, 45)),
                ("46 roof", sel(-428, -420, 385, 393, 44, 48)),
                ("50 top", sel(-426, -423, 394, 400, 48, 55)),
                ("43 NE plateau", sel(-428, -424.5, 408, 414, 42, 44.5)),
                ("44 unit", sel(-434, -431, 406, 409, 43.5, 46)),
                ("low N 18", sel(-440, -420, 421.5, 428, 16, 20)),
                ("low E 20 v406-411", sel(-423, -419, 406, 411, 18.5, 21)),
                ("low E 18 v412-420", sel(-423, -419, 412, 420, 16, 19)),
                ("SE low 15-16 v363-370", sel(-423, -416, 363, 370, 14, 17.5)),
                ("SE low 18-19 v371-378", sel(-423, -419, 371, 378, 17, 20)),
                ("strip 13", sel(-418, -415, 380, 420, 12, 14.5)),
                ]:
    z = Z[m]
    print(f"{name:28s} n={len(z):5d} z p5 {np.percentile(z,5):.2f} med {np.median(z):.2f} p95 {np.percentile(z,95):.2f}" if len(z) else name + " none")
