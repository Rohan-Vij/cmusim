import numpy as np, sys
U=np.load('_uvz.npy'); u,v,z=U.T
u0,u1,v0,v1,st=[float(a) for a in sys.argv[1:6]]
zlo=float(sys.argv[6]) if len(sys.argv)>6 else -99
q=sys.argv[7] if len(sys.argv)>7 else 'max'
us=np.arange(u0,u1,st); vs=np.arange(v1,v0,-st)
print('      '+''.join(f'{x:6.0f}' for x in us))
for vv in vs:
  row=[]
  for uu in us:
    m=(u>=uu)&(u<uu+st)&(v>=vv-st)&(v<vv)&(z>zlo)
    if m.sum()==0: row.append('     .')
    else:
      val=np.max(z[m]) if q=='max' else np.median(z[m]) if q=='med' else np.percentile(z[m],90)
      row.append(f'{val:6.1f}')
  print(f'{vv:6.0f}'+''.join(row))
