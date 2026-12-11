"""Sample REF terrain (ref.json dem) along the faces / at entrances.  python grade.py"""
import json, math, numpy as np
r = json.load(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/bellefield_towers/ref.json"))
d = r["dem"]; Z = np.array(d["z"]).reshape(d["ny"], d["nx"])
TH = math.radians(18.8); C, S = math.cos(TH), math.sin(TH)
def W(u, v): return (u * C - v * S, u * S + v * C)
def gz(u, v):
    x, y = W(u, v); i = int(round((x - d["x0"]) / d["cell"])); j = int(round((y - d["y0"]) / d["cell"]))
    return float(Z[j, i])
print("W face u=-446.5 / -448:", [(v, round(gz(-446.5, v), 2), round(gz(-448.5, v), 2)) for v in range(360, 432, 4)])
print("Fifth S (v=359/361):", [(u, round(gz(u, 359), 2), round(gz(u, 361.5), 2)) for u in range(-440, -412, 2)])
print("SE entrance u=-421:", [(v, round(gz(-421, v), 2)) for v in np.arange(358, 372, 1.0)])
print("north wing N v=430:", [(u, round(gz(u, 430.5), 2)) for u in range(-446, -416, 4)])
print("alley u=-417:", [(v, round(gz(-417, v), 2)) for v in range(366, 430, 4)])
print("curve:", [(a, round(gz(-430.10 + 16.5 * math.cos(math.radians(a)), 379.85 + 16.5 * math.sin(math.radians(a))), 2)) for a in range(180, 260, 10)])
