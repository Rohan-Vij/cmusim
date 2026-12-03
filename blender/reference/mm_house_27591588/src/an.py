# Writes src/_pts.npy (world xyz) and src/_uv.npy (grid G u, v, z) from ref.json and prints a 0.5 m max-z map ((z-20)*3). Run from the repo root.
import json, math, numpy as np
d=json.load(open('blender/reference/mm_house_27591588/ref.json'))
P=np.array(d['points']).reshape(-1,3); np.save('blender/reference/mm_house_27591588/src/_pts.npy',P)
TH=28.55; c,s=math.cos(math.radians(TH)),math.sin(math.radians(TH))
U=P[:,0]*c+P[:,1]*s; V=-P[:,0]*s+P[:,1]*c; Z=P[:,2]
fp=np.array(d['footprint'][0]); fu=fp[:,0]*c+fp[:,1]*s; fv=-fp[:,0]*s+fp[:,1]*c
print('fp uv',np.round(np.c_[fu,fv],2))
np.save('blender/reference/mm_house_27591588/src/_uv.npy',np.c_[U,V,Z])
u0,u1,v0,v1=fu.min()-6,fu.max()+6,fv.min()-6,fv.max()+6
m=(U>u0)&(U<u1)&(V>v0)&(V<v1)
print(m.sum())
# grid 0.5m max z
import collections
cs=0.5
ui=np.arange(u0,u1,cs); vi=np.arange(v0,v1,cs)
G=np.full((len(vi),len(ui)),np.nan)
for uu,vv,zz in zip(U[m],V[m],Z[m]):
    i=int((uu-u0)/cs); j=int((vv-v0)/cs)
    if np.isnan(G[j,i]) or zz>G[j,i]: G[j,i]=zz
print('u from',u0,'step',cs)
for j in range(len(vi)-1,-1,-1):
    print('%7.1f '%vi[j]+''.join(' .' if np.isnan(g) else '%2d'%min(99,round((g-20)*3)) for g in G[j]))
