import json, numpy as np
from shapely.geometry import Polygon, Point
class Path:
  def __init__(s,p): s.p=Polygon(p)
  def contains_points(s,a):
    import numpy as np; return np.array([s.p.contains(Point(x,y)) for x,y in a])
d=json.load(open('blender/reference/winthrop_aux/ref.json'))
fp=np.array(d['footprint'][0]); P=Path(fp)
print('pts sample', d['points'][:3] if isinstance(d['points'],list) else type(d['points']))
pts=np.array(d['points'],float).reshape(-1, len(d['points'][0]) if isinstance(d['points'][0],list) else 3)
print(pts.shape)
ins=P.contains_points(pts[:,:2])
z=pts[ins,2]; print('inside n',ins.sum(),'z pcts',np.percentile(z,[1,5,10,25,50,75,90,95,99]).round(2))
for k in ('dsm','dem'):
  g=d[k]; 
dsm=np.array(d['dsm']['z']).reshape(d['dsm']['ny'],d['dsm']['nx']); dem=np.array(d['dem']['z']).reshape(d['dem']['ny'],d['dem']['nx'])
x0,y0=d['dsm']['x0'],d['dsm']['y0']
xs=x0+np.arange(d['dsm']['nx'])+0.5; ys=y0+np.arange(d['dsm']['ny'])+0.5
X,Y=np.meshgrid(xs,ys)
m=P.contains_points(np.c_[X.ravel(),Y.ravel()]).reshape(X.shape)
print('dsm inside',np.percentile(dsm[m],[5,25,50,75,95]).round(2),'dem',np.percentile(dem[m],[5,50,95]).round(2))
# print grid of dsm-dem around footprint
j0=int(-176-x0); j1=int(-155-x0); i0=int(57-y0); i1=int(82-y0)
print('rows y desc; cols x from',x0+j0)
for i in range(i1,i0-1,-1):
  print(f'{y0+i:5.0f}',' '.join(('*' if m[i,j] else ' ')+f'{dsm[i,j]-dem[i,j]:4.1f}' for j in range(j0,j1)))
