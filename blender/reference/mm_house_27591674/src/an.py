# Writes src/_pts.npy (world xyz) and src/_uv.npy (grid G u, v, z) from ref.json and prints a 0.5 m max-z map ((z-24)*3). Run from the repo root.
import json, math, sys, numpy as np
SLUG='mm_house_27591674'
TH=float(sys.argv[1]) if len(sys.argv)>1 else 29.0
d=json.load(open(f'blender/reference/{SLUG}/ref.json'))
P=np.array(d['points']).reshape(-1,3); np.save(f'blender/reference/{SLUG}/src/_pts.npy',P)
c,s=math.cos(math.radians(TH)),math.sin(math.radians(TH))
U=P[:,0]*c+P[:,1]*s; V=-P[:,0]*s+P[:,1]*c; Z=P[:,2]
fp=np.array(d['footprint'][0]); fu=fp[:,0]*c+fp[:,1]*s; fv=-fp[:,0]*s+fp[:,1]*c
print('fp uv',np.round(np.c_[fu,fv],2))
np.save(f'blender/reference/{SLUG}/src/_uv.npy',np.c_[U,V,Z])
u0,u1,v0,v1=fu.min()-5,fu.max()+5,fv.min()-5,fv.max()+5
m=(U>u0)&(U<u1)&(V>v0)&(V<v1)
print(m.sum())
cs=0.5
ui=np.arange(u0,u1,cs); vi=np.arange(v0,v1,cs)
Gm=np.full((len(vi),len(ui)),np.nan)
for uu,vv,zz in zip(U[m],V[m],Z[m]):
    i=int((uu-u0)/cs); j=int((vv-v0)/cs)
    if i>=len(ui) or j>=len(vi): continue
    if np.isnan(Gm[j,i]) or zz>Gm[j,i]: Gm[j,i]=zz
print('u from',u0,'step',cs, 'cols', len(ui))
for j in range(len(vi)-1,-1,-1):
    print('%7.1f '%vi[j]+''.join(' .' if np.isnan(g) else '%2d'%max(0,min(99,round((g-24)*3))) for g in Gm[j]))
