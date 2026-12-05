# analysis helper: lidar max-z grid as a colour image (not part of the model)
import numpy as np, json, sys
from PIL import Image, ImageDraw
P=np.load('_pts.npy')
ref=json.load(open('../ref.json'))
x0,x1,y0,y1=-545,-404,49,197
c=0.5; S=6
nx=int((x1-x0)/c); ny=int((y1-y0)/c)
g=np.full((ny,nx),np.nan)
i=((P[:,0]-x0)/c).astype(int); j=((P[:,1]-y0)/c).astype(int)
m=(i>=0)&(i<nx)&(j>=0)&(j<ny)
for a,b,z in zip(i[m],j[m],P[m,2]):
    if not (g[b,a]>=z): g[b,a]=z
lo,hi=float(sys.argv[1]) if len(sys.argv)>1 else 0,float(sys.argv[2]) if len(sys.argv)>2 else 36
t=np.clip((g-lo)/(hi-lo),0,1)
import colorsys
img=np.zeros((ny,nx,3),np.uint8)
for b in range(ny):
    for a in range(nx):
        if np.isnan(t[b,a]): continue
        r,gg,bb=colorsys.hsv_to_rgb(0.75*(1-t[b,a]),1,1)
        img[b,a]=(int(r*255),int(gg*255),int(bb*255))
im=Image.fromarray(img[::-1]).resize((nx*S//2*2//2*1,ny*1),Image.NEAREST)
im=Image.fromarray(img[::-1]).resize((nx*3,ny*3),Image.NEAREST)
d=ImageDraw.Draw(im)
def px(x,y): return ((x-x0)/c*3,(y1-y)/c*3)
F=ref['footprint'][0]
d.line([px(*p) for p in F+[F[0]]],fill=(255,255,255),width=1)
for x in range(-540,-400,10):
    d.line([px(x,y0),px(x,y0+1)],fill=(255,255,255)); d.text(px(x,y0+3),str(x),fill=(255,255,255))
for y in range(50,197,10):
    d.line([px(x0,y),px(x0+1,y)],fill=(255,255,255)); d.text(px(x0+1.5,y),str(y),fill=(255,255,255))
im.save(sys.argv[3] if len(sys.argv)>3 else '../renders/analysis/dsm.png')
print(im.size)
