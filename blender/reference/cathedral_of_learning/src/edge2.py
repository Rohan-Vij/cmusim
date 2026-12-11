import numpy as np, sys
img=np.load('_rimg.npy'); u0,v0,c=-596.4538649553921,319.3106433463899,0.5
side=sys.argv[1]; a,b=float(sys.argv[2]),float(sys.argv[3]); start=float(sys.argv[4]); stop=float(sys.argv[5]); lo,hi=float(sys.argv[6]),float(sys.argv[7])
out=[]
for t in np.arange(a,b,0.5):
  if side in 'SN':
    col=int((t-u0)/c); idx=np.arange(int((start-v0)/c), int((stop-v0)/c), 1 if stop>start else -1)
    vals=img[idx,col]; pos=v0+idx*c
  else:
    row=int((t-v0)/c); idx=np.arange(int((start-u0)/c), int((stop-u0)/c), 1 if stop>start else -1)
    vals=img[row,idx]; pos=u0+idx*c
  e=None
  for k in range(len(vals)-2):
    w=vals[k:k+3]
    if np.all((w>=lo)&(w<=hi)): e=pos[k]; break
  out.append(f'{t:.1f}:{e if e is None else round(e+(0 if stop>start else c),1)}')
print(' '.join(out))
