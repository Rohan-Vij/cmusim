import math, numpy as np
TH = math.radians(18.8)
P = np.load("_pts.npy"); X, Y, Z = P.T
U = X * math.cos(TH) + Y * math.sin(TH); V = -X * math.sin(TH) + Y * math.cos(TH)
