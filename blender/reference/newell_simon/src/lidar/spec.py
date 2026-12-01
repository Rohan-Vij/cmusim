# draft spec (uv grid, TH=-15.6). roof function only, for fitting against DSM
import numpy as np
ZE=13.9
PARTS=[
 dict(name='NBar', kind='hip', r=(2.55,73.35,-174.2,-153.8), ze=13.9, k=0.5),
 dict(name='NPavW', kind='hip', r=(2.55,22.75,-174.2,-149.85), ze=13.9, k=0.5),
 dict(name='NPavE', kind='hip', r=(53.15,73.35,-174.2,-149.85), ze=13.9, k=0.5),
 dict(name='SBar', kind='hip', r=(8.65,73.4,-203.62,-180.25), ze=13.85, k=0.5),
 dict(name='Cross', kind='ridge_u', r=(24.0,37.9,-192.0,-164.5), ur=29.6, zr=18.97, k=0.5),
 dict(name='InfillW', kind='flat', r=(11.0,21.0,-181.5,-174.5), z=13.85),
 dict(name='InfillWStrip', kind='flat', r=(21.0,24.0,-181.5,-174.5), z=13.3),
 dict(name='InfillE', kind='flat', r=(37.9,73.3,-179.6,-174.6), z=14.25),
 dict(name='BridgeDormer', kind='barrel_u', r=(39.2,47.6,-204.3,-196.2), ur=43.4, zs=15.9, zr=17.55),
 dict(name='Bridge', kind='barrel_u', r=(40.8,46.0,-228.6,-203.0), ur=43.4, zs=12.7, zr=13.45),
 dict(name='DormerN', kind='barrel_u', r=(33.8,41.4,-159.7,-153.6), ur=37.6, zs=15.6, zr=16.85),
 dict(name='CanopyN', kind='flat', r=(35.5,43.5,-154.6,-152.3), z=8.6),
 dict(name='Stack1', kind='cyl', c=(38.0,-169.85), rad=1.0, z=18.71),
 dict(name='Stack2', kind='cyl', c=(41.3,-169.85), rad=1.0, z=18.70),
 dict(name='Stack3', kind='cyl', c=(39.0,-185.0), rad=1.0, z=18.80),
 dict(name='Stack4', kind='cyl', c=(42.6,-185.0), rad=1.0, z=18.80),
 dict(name='Stack5', kind='cyl', c=(46.35,-185.0), rad=1.0, z=18.80),
 dict(name='Stack6', kind='cyl', c=(50.0,-185.0), rad=1.0, z=18.80),
 dict(name='VentPavW', kind='box', r=(19.5,20.5,-159.6,-158.5), z=17.87),
 dict(name='LinkGates', kind='flat', r=(73.0,85.8,-171.2,-167.0), z=14.05),
]
def roof(u,v,parts=PARTS):
    z=np.full(u.shape,np.nan)
    for p in parts:
        if p['kind']=='cyl':
            m=np.hypot(u-p['c'][0],v-p['c'][1])<=p['rad']; z=np.where(m,np.fmax(z,p['z']),z); continue
        u0,u1,v0,v1=p['r']; m=(u>=u0)&(u<=u1)&(v>=v0)&(v<=v1)
        if p['kind']=='hip':
            d=np.minimum(np.minimum(u-u0,u1-u),np.minimum(v-v0,v1-v)); zz=p['ze']+p['k']*d
        elif p['kind']=='ridge_u':
            zz=p['zr']-p['k']*np.abs(u-p['ur'])
        elif p['kind']=='ridge_v':
            zz=p['zr']-p['k']*np.abs(v-p['vr'])
        elif p['kind']=='barrel_u':
            a=(u1-u0)/2; d=np.clip(np.abs(u-p['ur'])/a,0,1); zz=p['zs']+(p['zr']-p['zs'])*np.sqrt(1-d*d)
        else: zz=np.full(u.shape,p['z'])
        z=np.where(m, np.fmax(z, zz), z)
    return z
