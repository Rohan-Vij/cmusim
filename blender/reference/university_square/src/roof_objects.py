"""Robust box fits of the rooftop penthouses: for a candidate box and z band, print extents and z percentiles."""
import numpy as np
P = np.load("C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/university_square/src/_pts.npy")
U, V, Z = P.T
def fit(name, u0, u1, v0, v1, zlo, zhi):
    m = (U > u0) & (U < u1) & (V > v0) & (V < v1) & (Z > zlo) & (Z < zhi)
    if m.sum() < 5:
        print(name, 'none'); return
    print(f"{name:12s} n={m.sum():4d} u {np.percentile(U[m],1):.2f}..{np.percentile(U[m],99):.2f}  v {np.percentile(V[m],1):.2f}..{np.percentile(V[m],99):.2f}  z p10/50/90 {np.percentile(Z[m],10):.2f} {np.percentile(Z[m],50):.2f} {np.percentile(Z[m],90):.2f}")
fit('PHW all', -250, -235, 281, 296, 33.2, 45)
fit('PHW main', -250, -235, 281, 296, 37.0, 39.0)
fit('PHW south', -250, -235, 281, 287, 33.2, 36.8)
fit('PHW top', -250, -235, 281, 296, 39.0, 45)
fit('PHW north', -250, -235, 292, 296, 33.2, 37.3)
fit('PHE all', -200, -180, 281, 296, 33.2, 45)
fit('PHE main', -193, -180, 281, 296, 37.0, 39.0)
fit('PHE west', -200, -192.3, 281, 296, 33.2, 37.0)
fit('PHE top', -200, -180, 281, 296, 39.0, 45)
fit('PHE north', -193, -180, 292.5, 296, 33.2, 37.0)
# parapet: points along edges higher than field?
for name, m in [('field mid', (U > -230) & (U < -200) & (V > 283) & (V < 291)),
                ('S edge band', (U > -230) & (U < -200) & (V > 280.2) & (V < 281.2)),
                ('N edge band', (U > -230) & (U < -200) & (V > 293.5) & (V < 294.4)),
                ('W edge band', (U > -273.8) & (U < -272.8) & (V > 279) & (V < 295)),
                ('arm field', (U > -180) & (U < -170) & (V > 322) & (V < 326))]:
    z = Z[m & (Z > 30)]
    print(f"{name:12s} n={len(z)} z p10/50/90/99 {np.percentile(z,[10,50,90,99]).round(2)}")
