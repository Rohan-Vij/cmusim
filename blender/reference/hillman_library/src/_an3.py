import math, numpy as np, sys
P=np.load('blender/reference/hillman_library/src/_pts.npy')
TH=math.radians(float(sys.argv[1]) if len(sys.argv)>1 else 18.72); C,S=math.cos(TH),math.sin(TH)
u=P[:,0]*C+P[:,1]*S; v=-P[:,0]*S+P[:,1]*C; z=P[:,2]
def prof(axis, lo, hi, a0, a1, step=0.5):
  # profile along axis ('u' or 'v'), band on the other coordinate lo..hi
  A,B=(u,v) if axis=='u' else (v,u)
  m=(B>=lo)&(B<hi)
  out=[]
  for a in np.arange(a0,a1,step):
    k=m&(A>=a)&(A<a+step)
    if k.sum()==0: out.append('%6.1f    .'%a); continue
    zz=z[k]; out.append('%6.1f %5.2f %5.2f %5.2f n%d'%(a,np.percentile(zz,10),np.median(zz),np.percentile(zz,95),k.sum()))
  print('\n'.join(out))
for spec in sys.argv[2:]:
  ax,lo,hi,a0,a1=spec.split(',');print('==',spec);prof(ax,float(lo),float(hi),float(a0),float(a1))
