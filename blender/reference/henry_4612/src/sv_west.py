# W gable from pano oNHbHq2-uvP1mKDS43s1xw (Nov 2024), heading 125, 50 deg vertical fov: fit the camera on the NW corner
# (x 1195) and the porch's N end (x 1380, deck v ~6.5), then read the two upper W windows (x 1320..1340, 1352..1372).
exec(open(r"C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/henry_4612/src/svcal.py").read())
W = 1536; H = 695
f = (H / 2) / math.tan(math.radians(25))
C, hd, f = fit(40.4464042, -79.9484362, 125, f, [(G(0.98, 15.40), 1195), (G(0.98, 6.5), 1380)])
print("cam G", [round(t, 2) for t in toG(*C)], "hdg", round(math.degrees(hd), 1))
for px in (1195, 1320, 1340, 1352, 1372, 1380):
    sx, _ = on_wall(C, hd, f, 0, px, 300, G(0.98, 15.40), G(0.98, 4.45))
    print(px, "v", round(15.40 - sx, 2))
