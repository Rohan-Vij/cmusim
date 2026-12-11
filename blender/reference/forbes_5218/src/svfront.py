# Street View pixel -> grid G helper for the FRONT (facade pass; reference only: pixel readings typed by hand from the
# Chrome viewport 1536 x 639, nothing saved). Pano 8mIFbtbK5kZGCuzsFVlYpA (Forbes Ave in front, Nov 2024), view
# 22y / 238h / 108t. Pinhole, heading + focal fitted on the two front corners (SE px 527, NW px 1265); heights from the
# pitch with the camera height fitted on the main fascia bottom (lidar h 6.53 at v 14.85). The upper-porch slab bottom
# then reads 3.25 against the lidar 3.48, so the low readings carry a ~+0.2 m bias (porch floor 0.86 raw -> 1.00).
#   cd pipeline && uv run python -I ../blender/reference/forbes_5218/src/svfront.py
import math, sys
import numpy as np
sys.path.insert(0, r"C:/Users/Rohan/Documents/code/2026/cmusim/pipeline")
from config import to_local
OX, OY, TH = 672.438, -317.176, math.radians(-60.9)
c, s = math.cos(TH), math.sin(TH)
def G(u, v): return np.array([OX + u*c - v*s, OY + u*s + v*c])
def UV(x, y):
    dx, dy = x-OX, y-OY; return dx*c+dy*s, -dx*s+dy*c
C = np.array(to_local(-79.9372407, 40.4422543))
print("cam", C, "G", UV(*C))
W=1536; H=639
def px(hd, f, P):
    fwd = np.array([math.sin(hd), math.cos(hd)]); rt = np.array([math.cos(hd), -math.sin(hd)])
    d = P - C; return W/2 + f*(d@rt)/(d@fwd), d@fwd
f = 1690*math.tan(math.radians(12.5))/math.tan(math.radians(11))
best=None
for dh in np.arange(-6,6,0.05):
  for ff in np.arange(1000,4000,10):
    hd=math.radians(238+dh)
    e=(px(hd,ff,G(7.45,14.3))[0]-527)**2+(px(hd,ff,G(0.2,14.3))[0]-1265)**2
    if best is None or e<best[0]: best=(e,hd,ff)
e,hd,f=best; print("f",f,"hd",math.degrees(hd),"err",e)
def u_of(p, v=14.3):
    us=np.linspace(-1,9,2001); xs=np.array([px(hd,f,G(u,v))[0] for u in us]); return us[np.argmin(abs(xs-p))]
for nm,p in [("SEwinU a",612),("SEwinU b",697),("upA a",775),("upA b",850),("upB a",945),("upB b",1020),("gw a",778),("gw b",848),("d5220 a",945),("d5220 b",1035),("d5218 a",1105),("d5218 b",1195)]:
    print(nm,p,round(float(u_of(p)),2))
pitch=math.radians(18)
def ang(py): return pitch+math.atan((H/2-py)/f)
# fit zc from fascia bottom (v 14.85, Z 20.45+6.53) at py 80
dF=px(hd,f,G(3.8,14.85))[1]
zc=20.45+6.53-dF*math.tan(ang(80)); print("zc",zc,"ground at cam", )
def h(py, v, u=3.8): return zc + px(hd,f,G(u,v))[1]*math.tan(ang(py)) - 20.45
for nm,py,v,u in [("parapet bottom",325,16.7,3.8),("parapet top",190,16.7,3.8),("porch floor",597,16.7,3.8),("SEwinU top",148,14.3,6.2),("SEwinU bot",270,14.3,6.2),("SEwinG top",400,14.3,6.2),("SEwinG bot",545,14.3,6.2),("door5218 top",420,14.3,1.3),("door5220 top",430,14.3,2.9)]:
    print(nm, round(h(py,v,u),2))
