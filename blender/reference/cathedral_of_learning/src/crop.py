import numpy as np, sys, colorsys, math
from PIL import Image, ImageDraw
U=np.load('_uvz.npy'); u,v,z=U.T
ua,ub,va,vb,zmin,zmax,cell,sc=[float(a) for a in sys.argv[1:9]]; out=sys.argv[9]
zf=float(sys.argv[10]) if len(sys.argv)>10 else -99
m=(u>=ua)&(u<ub)&(v>=va)&(v<vb)&(z>zf)
nu=int((ub-ua)/cell); nv=int((vb-va)/cell)
img=np.full((nv,nu),np.nan)
iu=((u[m]-ua)/cell).astype(int); iv=((v[m]-va)/cell).astype(int); zz=z[m]
o=np.argsort(zz); img[iv[o],iu[o]]=zz[o]
rgb=np.zeros((nv,nu,3),np.uint8)
for i in range(nv):
  for j in range(nu):
    q=img[i,j]
    if np.isnan(q): continue
    t=min(max((q-zmin)/(zmax-zmin),0),1)
    r,g,b=colorsys.hsv_to_rgb(0.8*(1-t),1,1 if zmin<=q<=zmax else 0.3)
    rgb[i,j]=(int(r*255),int(g*255),int(b*255))
sc=int(sc)
im=Image.fromarray(rgb[::-1]).resize((nu*sc,nv*sc),Image.NEAREST); d=ImageDraw.Draw(im)
step=float(sys.argv[11]) if len(sys.argv)>11 else 5
for uu in np.arange(math.ceil(ua/step)*step,ub,step):
  x=(uu-ua)/cell*sc; d.line([(x,0),(x,nv*sc)],fill=(110,110,110)); d.text((x+2,2),f'{uu:g}',fill=(255,255,255))
for vv in np.arange(math.ceil(va/step)*step,vb,step):
  y=(nv-(vv-va)/cell)*sc; d.line([(0,y),(nu*sc,y)],fill=(110,110,110)); d.text((2,y+2),f'{vv:g}',fill=(255,255,255))
im.save(out)
