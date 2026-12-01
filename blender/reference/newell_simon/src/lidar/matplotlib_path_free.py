import numpy as np
def pip_arr(x,y,ring):
    ins=np.zeros(x.shape,bool); n=len(ring)
    for i in range(n):
        x1,y1=ring[i]; x2,y2=ring[(i+1)%n]
        c=((y1>y)!=(y2>y))&(x<(x2-x1)*(y-y1)/(y2-y1+1e-12)+x1); ins^=c
    return ins
def dist_ring(x,y,ring):
    d=np.full(x.shape,1e9); n=len(ring)
    for i in range(n):
        ax,ay=ring[i]; bx,by=ring[(i+1)%n]; dx,dy=bx-ax,by-ay; L=dx*dx+dy*dy
        t=np.clip(((x-ax)*dx+(y-ay)*dy)/max(L,1e-9),0,1); d=np.minimum(d,np.hypot(ax+t*dx-x,ay+t*dy-y))
    return d
