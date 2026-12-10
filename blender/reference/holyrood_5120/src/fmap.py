import numpy as np, sys
P=np.load('_pts.npy');u,v,h=P.T
u0,u1,v0,v1=[float(a) for a in sys.argv[1:5]]; st=sys.argv[5]; cs=float(sys.argv[6]) if len(sys.argv)>6 else 0.5
f={'med':np.median,'max':np.max,'min':np.min,'n':len,'sd':lambda a: np.std(a)}[st]
print('      '+''.join('%4.0f'%a if abs(a-round(a))<1e-6 and round(a)%2==0 else '    ' for a in np.arange(u0,u1,cs)))
for vv in np.arange(v1,v0-1e-9,-cs):
  row=''
  for uu in np.arange(u0,u1,cs):
    t=(u>=uu)&(u<uu+cs)&(v>=vv)&(v<vv+cs)
    row+='   .' if not t.any() else '%4d'%round(f(h[t])*(1 if st=='n' else 10))
  print('%5.1f '%vv+row)
