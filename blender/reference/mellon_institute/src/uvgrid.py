# analysis helper: lidar in the plan frame (u along Fifth Ave, v toward Fifth); not part of the model
import numpy as np, json, math, sys
TH=math.radians(12.3); C,S=math.cos(TH),math.sin(TH)
P=np.load('_pts.npy')
U=P[:,0]*C+P[:,1]*S; V=-P[:,0]*S+P[:,1]*C; Z=P[:,2]
def W(u,v): return (u*C-v*S, u*S+v*C)
if __name__=='__main__':
    from PIL import Image, ImageDraw
    import colorsys
    u0,u1,v0,v1=-487,-383,170,270; c=0.25; K=4
    nx=int((u1-u0)/c); ny=int((v1-v0)/c)
    g=np.full((ny,nx),np.nan)
    i=((U-u0)/c).astype(int); j=((V-v0)/c).astype(int); m=(i>=0)&(i<nx)&(j>=0)&(j<ny)
    order=np.argsort(Z[m]); ii,jj,zz=i[m][order],j[m][order],Z[m][order]
    g[jj,ii]=zz
    lo,hi=float(sys.argv[1]),float(sys.argv[2])
    t=np.clip((g-lo)/(hi-lo),0,1)
    img=np.zeros((ny,nx,3),np.uint8)
    ok=~np.isnan(t)
    for b,a in zip(*np.nonzero(ok)):
        r,gg,bb=colorsys.hsv_to_rgb(0.75*(1-t[b,a]),1,1); img[b,a]=(int(r*255),int(gg*255),int(bb*255))
    im=Image.fromarray(img[::-1]).resize((nx*2,ny*2),Image.NEAREST)
    d=ImageDraw.Draw(im)
    px=lambda u,v:((u-u0)/c*2,(v1-v)/c*2)
    ref=json.load(open('../ref.json')); F=ref['footprint'][0]
    d.line([px(x*C+y*S,-x*S+y*C) for x,y in F+[F[0]]],fill=(255,255,255))
    for u in range(int(u0),int(u1),5):
        d.line([px(u,v0),px(u,v0+(2 if u%10==0 else 1))],fill=(255,255,255))
        if u%10==0: d.text(px(u+0.3,v0+3.5),str(u),fill=(255,255,255))
    for v in range(int(v0),int(v1),5):
        d.line([px(u0,v),px(u0+(2 if v%10==0 else 1),v)],fill=(255,255,255))
        if v%10==0: d.text(px(u0+2.5,v+0.5),str(v),fill=(255,255,255))
    im.save(sys.argv[3]); print(im.size)
