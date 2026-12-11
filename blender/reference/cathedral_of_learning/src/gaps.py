import json, numpy as np, math
from PIL import Image, ImageDraw
r=json.load(open('../ref.json')); plan=json.load(open('_plan.json'))
dsm=np.load('_dsm.npy'); dem=np.load('_dem.npy'); x0,y0=-732.0,-156.0
TH=math.radians(43.5); C,S=math.cos(TH),math.sin(TH)
def pip(x,y,ring):
  ins=False; n=len(ring)
  for i in range(n):
    x1,y1=ring[i]; x2,y2=ring[(i+1)%n]
    if (y1>y)!=(y2>y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: ins=not ins
  return ins
fp=r['footprint'][0]
def nearfp(x,y,d):
  n=len(fp)
  for i in range(n):
    ax,ay=fp[i]; bx,by=fp[(i+1)%n]; dx,dy=bx-ax,by-ay
    t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/max(dx*dx+dy*dy,1e-9)))
    if math.hypot(ax+dx*t-x,ay+dy*t-y)<d: return True
  return False
ny,nx=dsm.shape
L=np.zeros((ny,nx),bool); M=np.zeros((ny,nx),bool)
for j in range(ny):
  for i in range(nx):
    x,y=x0+i,y0+j
    if not (pip(x,y,fp) or nearfp(x,y,6.0)): continue
    L[j,i]=dsm[j,i]-dem[j,i]>2.5
    M[j,i]=any(pip(x,y,rg) for rg in plan.values())
from scipy.ndimage import binary_dilation
Md=binary_dilation(M,np.ones((3,3),bool)); Ld=binary_dilation(L,np.ones((3,3),bool))
OL=L&~Md; OM=M&~Ld
print('lidar-only',OL.sum(),'model-only',OM.sum(),'union',(L|M).sum())
# image in u,v frame
ua,ub,va,vb,sc=-585,-478,335,455,6
im=Image.new('RGB',(int((ub-ua)*sc),int((vb-va)*sc))); d=ImageDraw.Draw(im)
for j in range(ny):
  for i in range(nx):
    x,y=x0+i,y0+j; u=x*C+y*S; v=-x*S+y*C
    if not(ua<u<ub and va<v<vb): continue
    col=None
    if OL[j,i]: col=(255,60,60)
    elif OM[j,i]: col=(60,160,255)
    elif L[j,i] and M[j,i]: col=(90,90,90)
    elif L[j,i]: col=(140,60,60)
    elif M[j,i]: col=(40,80,140)
    if col:
      px=(u-ua)*sc; py=(vb-v)*sc; d.rectangle([px-3,py-3,px+3,py+3],fill=col)
for uu in range(-580,-478,10):
  px=(uu-ua)*sc; d.line([(px,0),(px,im.size[1])],fill=(200,200,200)); d.text((px+2,2),str(uu),fill=(255,255,255))
for vv in range(340,455,10):
  py=(vb-vv)*sc; d.line([(0,py),(im.size[0],py)],fill=(200,200,200)); d.text((2,py+2),str(vv),fill=(255,255,255))
im.save('../renders/gaps.png')

# ---- classify lidar-only cells against the raw points (tree crowns are rough, multi-level)
P=np.load('_pts.npy')
ix=np.floor(P[:,0]-x0+0.5).astype(int); iy=np.floor(P[:,1]-y0+0.5).astype(int)
from collections import defaultdict
cells=defaultdict(list)
sel=OL[np.clip(iy,0,ny-1),np.clip(ix,0,nx-1)]&(ix>=0)&(ix<nx)&(iy>=0)&(iy<ny)
for k in np.nonzero(sel)[0]: cells[(iy[k],ix[k])].append(P[k,2])
tree=flat=empty=0; flats=[]
for j,i in zip(*np.nonzero(OL)):
  z=np.array(cells.get((j,i),[]))
  if z.size<2: empty+=1; continue
  if np.ptp(z)>1.0 or z.std()>0.3: tree+=1
  else:
    flat+=1; x,y=x0+i,y0+j; flats.append((round(x*C+y*S,1),round(-x*S+y*C,1),round(float(z.max()),1),round(float(dem[j,i]),1)))
print('lidar-only cells: tree-like (raw z spread >1 m or sd >0.3)',tree,'smooth',flat,'no raw points',empty)
print('smooth (u,v,zmax,dem):',flats[:60])
un=(L|M).sum(); print('tolerant IoU with tree-like cells masked', round(1-(OL.sum()-tree+OM.sum())/(un-tree),4))
for j,i in zip(*np.nonzero(OM)):
  x,y=x0+i,y0+j; print('model-only (u,v)',round(x*C+y*S,1),round(-x*S+y*C,1),'dsm',dsm[j,i],'dem',dem[j,i])
