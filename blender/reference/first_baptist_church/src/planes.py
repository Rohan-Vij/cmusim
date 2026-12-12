import numpy as np, sys
U=np.load('src/_uvz.npy')
def sel(u0,u1,v0,v1,z0=-1e9,z1=1e9):
    return (U[:,0]>u0)&(U[:,0]<u1)&(U[:,1]>v0)&(U[:,1]<v1)&(U[:,2]>z0)&(U[:,2]<z1)
def plane(m,name):
    p=U[m]; A=np.c_[p[:,0],p[:,1],np.ones(len(p))]
    for it in range(4):
        c,*_=np.linalg.lstsq(A,p[:,2],rcond=None); r=p[:,2]-A@c; k=np.abs(r)<2.5*r.std()+0.05; A,p=A[k],p[k]
    print(f'{name:10s} a_u={c[0]:+.4f} a_v={c[1]:+.4f} c={c[2]:+.2f} rms={r.std():.3f} n={len(p)}'); return c
def inter_v(c1,c2,u):
    d=c1-c2; v=-(d[0]*u+d[2])/d[1]; return v, c1[0]*u+c1[1]*v+c1[2]
def inter_u(c1,c2,v):
    d=c1-c2; u=-(d[1]*v+d[2])/d[0]; return u, c1[0]*u+c1[1]*v+c1[2]
nS=plane(sel(-274,-234,644.3,649,34),'naveS'); nN=plane(sel(-274,-234,651,656,34),'naveN')
nS2=plane(sel(-250,-234,644.3,649,34),'naveS_E'); nN2=plane(sel(-250,-234,651,656,34),'naveN_E')
for u in (-274,-262,-240): print('  ridge',u,[round(x,2) for x in inter_v(nS,nN,u)])
tW=plane(sel(-267.5,-263.2,638.8,643,34)|sel(-267.5,-263.2,657.2,661.3,34),'transW')
tE=plane(sel(-261.8,-257,638.8,643,34)|sel(-261.8,-257,657.2,661.3,34),'transE')
for v in (639,660): print('  t-ridge',v,[round(x,2) for x in inter_u(tW,tE,v)])
cW=plane(sel(-279.6,-276.5,646,654,35.5),'chancelEnd')
print('  chancel end at z35.1 -> u', (35.1-cW[2]-cW[1]*650)/cW[0], ' meets ridge 41.35 at u',(41.35-cW[2]-cW[1]*650)/cW[0])
wW=plane(sel(-274.8,-271.3,659,675),'wingWw'); wE=plane(sel(-270.7,-268.3,659,670),'wingWe')
for v in (660,674): print('  wingW ridge',[round(x,2) for x in inter_u(wW,wE,v)])
nn=plane(sel(-266,-252,672.3,675.5),'wingNn'); ns=plane(sel(-266,-258,670.3,671.7),'wingNs')
print('  wingN ridge',[round(x,2) for x in inter_v(nn,ns,-260)])
ew=plane(sel(-256.3,-254,659,670),'wingEw'); ee=plane(sel(-253,-250.5,659,670),'wingEe')
print('  wingE ridge',[round(x,2) for x in inter_u(ew,ee,665)])
print('---')
tW=plane(sel(-267.3,-263.0,657.6,661.5,34.2),'transW_N')
tE=plane(sel(-261.9,-257.8,657.6,661.5,34.2),'transE_N')
for v in (659,661): print('  t-ridge N',v,[round(x,2) for x in inter_u(tW,tE,v)])
tW=plane(sel(-265.5,-263.0,639,643,34.2),'transW_S')
tE=plane(sel(-261.9,-257.8,639,643,34.2),'transE_S')
for v in (640,642): print('  t-ridge S',v,[round(x,2) for x in inter_u(tW,tE,v)])
