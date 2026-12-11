import json, math, numpy as np
P=np.load('blender/reference/hillman_library/src/_pts.npy').reshape(-1,3)
np.save('blender/reference/hillman_library/src/_pts.npy', P)
TH=math.radians(18.72); C,S=math.cos(TH),math.sin(TH)
u=P[:,0]*C+P[:,1]*S; v=-P[:,0]*S+P[:,1]*C; z=P[:,2]
print(len(P), z.min(), z.max())
# grid 2m max-z map
U0,U1,V0,V1=-834,-716,-74,30
for vv in np.arange(V1,V0,-2):
  row=''
  for uu in np.arange(U0,U1,2):
    m=(u>=uu)&(u<uu+2)&(v>=vv-2)&(v<vv)
    if m.sum()==0: row+='  .'; continue
    row+='%3d'%int(round(np.percentile(z[m],90)))
  print('%4d'%vv,row)
print('     '+''.join('%3d'%((uu)%100) for uu in np.arange(U0,U1,2)))
