# Returns 0.3..3 m above the main roof (hipped model from fit.py) inside the roof outline: chimney search.
import os, math, numpy as np
D = os.path.dirname(os.path.abspath(__file__))
P = np.load(os.path.join(D, '_pts.npy'))
OX, OY, TH = 654.745, -379.095, 28.87
c, s = math.cos(math.radians(TH)), math.sin(math.radians(TH))
dx, dy = P[:, 0] - OX, P[:, 1] - OY
U = dx * c + dy * s; V = -dx * s + dy * c; Z = P[:, 2]
def roof(u, v, ue=14.3):
    f = 40.759 + 0.0026 * u + 0.4137 * v
    b = 42.954 - 0.0043 * u - 0.4130 * v
    h1 = 40.830 + 0.3536 * u
    h2 = 40.830 + 0.3536 * (ue - 1.02 - u) + 0.3536*0  # mirrored NE hip, eave at ue
    return np.minimum.reduce([f, b, h1, 40.47 + 0.3536 * (ue - u)])
m = (U > -1.2) & (U < 15.5) & (V > -0.9) & (V < 6.2)
r = Z - roof(U, V)
k = m & (r > 0.25) & (r < 3.5)
for a, b, z, rr in sorted(zip(U[k], V[k], Z[k], r[k])):
    print(f'u {a:6.2f} v {b:5.2f} z {z:6.2f} above {rr:5.2f}')
