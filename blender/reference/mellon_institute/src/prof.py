# profile lidar points perpendicular to each OSM outer edge (analysis helper; not part of the model)
import numpy as np, json, sys
P=np.load('_pts.npy')
F=[(-515.399,155.634),(-481.431,162.871),(-444.603,170.709),(-436.952,165.412),(-430.143,92.878),(-434.81,86.982),(-488.13,74.981),(-495.629,80.023),(-519.887,148.738)]
def prof(a,b,t0=0.2,t1=0.8,dmin=-6,dmax=14):
    a=np.array(a);b=np.array(b);L=np.linalg.norm(b-a);t=(b-a)/L;n=np.array([t[1],-t[0]])  # n: right of travel
    # footprint is CW? test centroid
    c=np.array([-475,125.]); 
    if np.dot(c-a,n)<0: n=-n   # n points inward
    rel=P[:,:2]-a; s=rel@t/L; d=rel@n
    m=(s>t0)&(s<t1)&(d>dmin)&(d<dmax)
    out=[]
    for k in np.arange(dmin,dmax,0.5):
        mm=m&(d>=k)&(d<k+0.5); z=P[mm,2]
        out.append((k,len(z),*(np.percentile(z,[10,50,90]) if len(z) else (np.nan,)*3)))
    return out
for i in range(len(F)):
    a,b=F[i],F[(i+1)%len(F)]
    L=np.hypot(b[0]-a[0],b[1]-a[1])
    if L<12: continue
    print(f'edge {i} {a}->{b} L={L:.1f} ang={np.degrees(np.arctan2(b[1]-a[1],b[0]-a[0])):.2f}')
    for k,nn,p10,p50,p90 in prof(a,b):
        print(f'   d{k:5.1f} n{nn:5d}  {p10:6.2f} {p50:6.2f} {p90:6.2f}')
