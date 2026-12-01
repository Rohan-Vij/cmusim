import sys
from grid import *
Q=Puv()
ax,a0,a1,b0,b1,z0,z1=sys.argv[1],*map(float,sys.argv[2:8])
i,j=(0,1) if ax=='u' else (1,0)   # horizontal axis = ax, band in other
m=(Q[:,j]>=a0)&(Q[:,j]<a1)&(Q[:,i]>=b0)&(Q[:,i]<b1)&(Q[:,2]>=z0)&(Q[:,2]<z1); q=Q[m]
W=int((b1-b0)/0.25); H=int((z1-z0)/0.5)
g=np.zeros((H,W),int)
g[((q[:,2]-z0)/0.5).astype(int),((q[:,i]-b0)/0.25).astype(int)]+=1
for r in range(H-1,-1,-1):
    print('%6.1f '%(z0+r*0.5)+''.join(' ' if c==0 else ('.' if c<3 else ('o' if c<10 else '#')) for c in g[r]))
print('       '+''.join(('|' if abs((b0+k*0.25)%5)<0.01 else ' ') for k in range(W)))
print('       start',b0,'tick every 5 m, 0.25/char')
# dem along
