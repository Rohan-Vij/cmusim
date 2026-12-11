import numpy as np, sys, colorsys
from PIL import Image, ImageDraw
img=np.load('_rimg.npy'); zmin=float(sys.argv[1]); zmax=float(sys.argv[2]); out=sys.argv[3]
u0,v0,cell=-596.4538649553921,319.3106433463899,0.5
h,w=img.shape
rgb=np.zeros((h,w,3),np.uint8)
t=np.clip((img-zmin)/(zmax-zmin),0,1)
for i in range(h):
  for j in range(w):
    if np.isnan(img[i,j]): continue
    r,g,b=colorsys.hsv_to_rgb(0.8*(1-t[i,j]),1,1 if zmin<=img[i,j]<=zmax else 0.35)
    rgb[i,j]=(int(r*255),int(g*255),int(b*255))
rgb=rgb[::-1]
im=Image.fromarray(rgb).resize((w*3,h*3),Image.NEAREST)
d=ImageDraw.Draw(im)
for uu in range(-590,-460,10):
  x=(uu-u0)/cell*3; d.line([(x,0),(x,h*3)],fill=(255,255,255) if uu%50==0 else (90,90,90)); d.text((x+2,2),str(uu),fill=(255,255,255))
for vv in range(320,470,10):
  y=(h-(vv-v0)/cell)*3; d.line([(0,y),(w*3,y)],fill=(255,255,255) if vv%50==0 else (90,90,90)); d.text((2,y+2),str(vv),fill=(255,255,255))
im.save(out)
