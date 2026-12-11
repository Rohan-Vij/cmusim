"""print render_view.py --eye/--target strings for named views (plan frame -> world)"""
import math, sys, json
TH = math.radians(43.5); C, S = math.cos(TH), math.sin(TH)
W = lambda u, v: (u * C - v * S, u * S + v * C)
V = {
 "far_sw": ((-760, 330, 45), (-516, 392, 85), 24),
 "far_n": ((-470, 640, 60), (-516, 392, 85), 24),
 "fifth": ((-516.5, 447, 9.7), (-516.5, 428, 15), 20),
 "fifth_ob": ((-545, 445, 9.7), (-516.5, 427, 16), 20),
 "forbes": ((-516.5, 336, 6.3), (-516.5, 357, 13), 20),
 "bigelow": ((-592, 393, 6.0), (-565, 393, 11), 20),
 "east": ((-466, 392.8, 9.7), (-490, 392.8, 14), 20),
 "terrace": ((-569.5, 393.05, 9.7), (-562, 393.05, 11.5), 20),
 "bigelow_ob": ((-585, 372, 6.0), (-567, 392, 9.0), 20),
 "crown": ((-516, 290, 150), (-516, 392, 140), 35),
}
for k, ((u, v, z), (tu, tv, tz), lens) in V.items():
    x, y = W(u, v); tx, ty = W(tu, tv)
    print(k, f"{x:.2f},{y:.2f},{z}", f"{tx:.2f},{ty:.2f},{tz}", lens)
