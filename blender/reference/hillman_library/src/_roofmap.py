import math, numpy as np, sys
P=np.load('blender/reference/hillman_library/src/_pts.npy')
TH=math.radians(18.95); C,S=math.cos(TH),math.sin(TH)
u=P[:,0]*C+P[:,1]*S; v=-P[:,0]*S+P[:,1]*C; z=P[:,2]
U0,U1,V0,V1=[float(a) for a in sys.argv[1:5]]; cell=float(sys.argv[5]) if len(sys.argv)>5 else 1.0
iu=np.floor((u-U0)/cell).astype(int); iv=np.floor((v-V0)/cell).astype(int)
nu=int((U1-U0)/cell); nv=int((V1-V0)/cell)
m=(iu>=0)&(iu<nu)&(iv>=0)&(iv<nv)
G=np.full((nv,nu),np.nan)
order=np.lexsort((z[m],))
from collections import defaultdict
buck=defaultdict(list)
for a,b,c in zip(iu[m],iv[m],z[m]): buck[(b,a)].append(c)
for (b,a),l in buck.items(): G[b,a]=np.median(l)
def ch(x):
  if np.isnan(x): return ' '
  if x<4: return '_'
  if x<5.0: return ','
  if x<6.0: return '.'
  if x<8: return '-'
  if x<12: return '+'
  if x<20: return '*'
  if x<25.2: return 'L'
  if x<26.2: return 'o'
  if x<27.5: return 'p'
  if x<29.4: return 'R'
  if x<30.6: return '#'
  if x<32: return 'X'
  return '@'
for b in range(nv-1,-1,-1):
  print('%6.1f '%(V0+b*cell)+''.join(ch(G[b,a]) for a in range(nu)))
print('u from',U0,'step',cell, ' every 10 chars:', [U0+10*k*cell for k in range(nu//10+1)])
