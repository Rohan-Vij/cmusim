import math, numpy as np, sys
P=np.load('blender/reference/hillman_library/src/_pts.npy')
TH=math.radians(float(sys.argv[1])); C,S=math.cos(TH),math.sin(TH)
u=P[:,0]*C+P[:,1]*S; v=-P[:,0]*S+P[:,1]*C; z=P[:,2]
hi=z>20
def edge(along, band, lo, hi_, side):
  A,B=(u,v) if along=='v' else (v,u)   # along v -> we find u extreme
  res=[]
  for b in np.arange(lo,hi_,2.0):
    m=hi&(B>=b)&(B<b+2)
    if m.sum()<5: continue
    a=A[m]; res.append((b+1, np.percentile(a,99.5) if side=='max' else np.percentile(a,0.5)))
  r=np.array(res); k=np.polyfit(r[:,0],r[:,1],1); print(along,side,'slope',round(k[0],4),'deg',round(math.degrees(math.atan(k[0])),3),'mean',round(r[:,1].mean(),2), np.round(r[:,1],2))
edge('v',0,-48,2,'max')   # east edge u max over v
edge('v',0,-18,2,'min')   # west edge (avoid stair tower)
edge('u',0,-800,-760,'max') # north edge
edge('u',0,-810,-760,'min') # south
