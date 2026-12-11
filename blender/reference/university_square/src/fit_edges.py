"""Edge profiles of the University Square roof (plan frame u,v at 5.38 deg). Prints the 1st/99th percentile
of the perpendicular coordinate of roof-level points in slices along each wall."""
import numpy as np, math
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/university_square/src/_pts.npy")
U, V, Z = P.T
m = (Z > 31.8) & (Z < 33.6)
def prof(name, axis, lo, hi, step, rng, side, mask=m, UU=None, VV=None):
    UU = U if UU is None else UU; VV = V if VV is None else VV
    out = []; vals = []
    for a in np.arange(lo, hi, step):
        if axis == 'u':
            s = mask & (UU >= a) & (UU < a + step) & (VV > rng[0]) & (VV < rng[1]); x = VV[s]
        else:
            s = mask & (VV >= a) & (VV < a + step) & (UU > rng[0]) & (UU < rng[1]); x = UU[s]
        if len(x) >= 5:
            q = np.percentile(x, 1) if side < 0 else np.percentile(x, 99); vals.append(q)
            out.append('%.0f:%.2f' % (a, q))
        else:
            out.append('%.0f:-' % a)
    print(name.ljust(22), 'med %.2f' % np.median(vals) if vals else '', ' '.join(out))
# main bar south walls (v ~280.1)
prof('S wall W seg', 'u', -262, -247, 3, (277, 284), -1)
prof('S wall mid seg', 'u', -231, -198, 3, (277, 284), -1)
prof('S wall E seg', 'u', -182, -167, 3, (277, 284), -1)
prof('N wall W seg', 'u', -262, -247, 3, (290, 297), 1)
prof('N wall mid seg', 'u', -231, -198, 3, (290, 297), 1)
prof('N wall E seg', 'u', -181, -157, 3, (293, 300), 1)
# west end block
prof('W end W wall', 'v', 278, 296, 3, (-278, -268), -1)
prof('W end S wall', 'u', -273, -264, 2, (273, 280), -1)
prof('W end N wall', 'u', -273, -264, 2, (294, 300), 1)
prof('W end E jog (S)', 'v', 277, 279.5, 0.8, (-266, -260), 1)
prof('W end E jog (N)', 'v', 294, 296.5, 0.8, (-266, -260), 1)
# S legs
prof('S leg W: W wall', 'v', 262, 279, 3, (-250, -240), -1)
prof('S leg W: E wall', 'v', 262, 279, 3, (-238, -228), 1)
prof('S leg W: S wall', 'u', -245, -233, 2, (256, 266), -1)
prof('S leg E: W wall', 'v', 262, 279, 3, (-200, -190), -1)
prof('S leg E: E wall', 'v', 262, 279, 3, (-188, -178), 1)
prof('S leg E: S wall', 'u', -195, -184, 2, (256, 266), -1)
# N leg W
prof('N leg W: W wall', 'v', 295, 306, 2, (-250, -240), -1)
prof('N leg W: E wall', 'v', 295, 306, 2, (-238, -228), 1)
prof('N leg W: N wall', 'u', -245, -233, 2, (302, 312), 1)
# N leg E
prof('N leg E: W wall', 'v', 295, 322, 3, (-200, -190), -1)
prof('N leg E: E wall', 'v', 297, 312, 3, (-188, -176), 1)
# E end
prof('E end E wall', 'v', 277, 296, 3, (-160, -150), 1)
prof('E end S wall', 'u', -164, -156, 2, (272, 280), -1)
prof('E end notch W', 'v', 276.8, 279.8, 0.8, (-170, -162), -1)
# NE arm in its own frame, rotated by PHI
PHI = math.radians(15.4)
S2 = U * math.cos(PHI) + V * math.sin(PHI); T2 = -U * math.sin(PHI) + V * math.cos(PHI)
print('arm frame: s = u cos15.4 + v sin15.4, t = -u sin + v cos')
print('  arm s,t ranges sample:', np.percentile(S2[m & (U > -183) & (V > 316)], [1, 99]), np.percentile(T2[m & (U > -183) & (V > 316)], [1, 99]))
print('--- east end detail')
prof('N edge E (fine)', 'u', -184, -155, 1, (291, 302), 1)
for PHd in (15.0, 15.4, 15.8):
    PHI = math.radians(PHd)
    S2 = U * math.cos(PHI) + V * math.sin(PHI); T2 = -U * math.sin(PHI) + V * math.cos(PHI)
    print('PHI', PHd)
    prof(' arm N wall (max t)', 'u', -100, -60, 3, (355, 372), 1, UU=S2, VV=T2)
    prof(' arm S wall (min t)', 'u', -88, -60, 3, (343, 356), -1, UU=S2, VV=T2)
    prof(' arm E wall (max s)', 'v', 345, 366, 2, (-75, -55), 1, UU=S2, VV=T2)
print('--- podium (z 10.3-10.8) in arm frame PHI 15.8')
PHI = math.radians(15.8)
S2 = U * math.cos(PHI) + V * math.sin(PHI); T2 = -U * math.sin(PHI) + V * math.cos(PHI)
mp = (Z > 10.3) & (Z < 10.8)
prof('podium N (max t)', 'u', -100, -70, 3, (340, 352), 1, mask=mp, UU=S2, VV=T2)
prof('podium E (max s)', 'v', 330, 350, 2, (-80, -60), 1, mask=mp, UU=S2, VV=T2)
prof('podium W (min u)', 'v', 297, 312, 2, (-186, -170), -1, mask=mp)
prof('podium S (min v)', 'u', -182, -167, 2, (292, 300), -1, mask=mp)
prof('podium S2 (min v)', 'u', -165, -156, 1, (295, 302), -1, mask=mp)
print('podium z', np.percentile(Z[mp & (U > -180) & (V > 299)], [1, 50, 99]))
print('high strip near -166:', np.percentile(Z[(U > -167.5) & (U < -165.5) & (V > 297.6) & (V < 300)], [10, 50, 90]) )
