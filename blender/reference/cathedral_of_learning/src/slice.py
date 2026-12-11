import numpy as np, sys, math
from PIL import Image, ImageDraw
U=np.load('_uvz.npy'); u,v,z=U.T
ua,ub,va,vb,cell,sc=[float(a) for a in sys.argv[1:7]]; out=sys.argv[7]
bands=[(float(a.split(':')[0]),float(a.split(':')[1])) for a in sys.argv[8].split(',')]
cols=[(255,60,60),(60,255,60),(80,140,255),(255,255,0),(255,0,255),(0,255,255),(255,160,0),(255,255,255)]
nu=int((ub-ua)/cell); nv=int((vb-va)/cell); sc=int(sc)
im=Image.new('RGB',(nu*sc,nv*sc)); d=ImageDraw.Draw(im)
for k,(z0,z1) in enumerate(bands):
  m=(u>=ua)&(u<ub)&(v>=va)&(v<vb)&(z>=z0)&(z<z1)
  for a,b in zip(u[m],v[m]):
    x=(a-ua)/cell*sc; y=(nv-(b-va)/cell)*sc
    d.rectangle([x-1,y-1,x+1,y+1],fill=cols[k%8])
for uu in np.arange(math.ceil(ua/5)*5,ub,5):
  x=(uu-ua)/cell*sc; d.line([(x,0),(x,nv*sc)],fill=(70,70,70)); d.text((x+2,2),f'{uu:g}',fill=(255,255,255))
for vv in np.arange(math.ceil(va/5)*5,vb,5):
  y=(nv-(vv-va)/cell)*sc; d.line([(0,y),(nu*sc,y)],fill=(70,70,70)); d.text((2,y+2),f'{vv:g}',fill=(255,255,255))
d.text((10,nv*sc-20),' '.join(f'{b}' for b in bands),fill=(255,255,255))
im.save(out)
