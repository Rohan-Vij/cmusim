import sys
sys.argv=['x']
from vcheck import *
from scipy_free import dilate
res,M,rm=run(verbose=False)
inside=pip_arr(GX,GY,FP); dfp=dist_ring(GX,GY,FP); region=inside|(dfp<6.0)
mc=(~np.isnan(M))&((M-DEM)>2.0)&region; lc=((DSM-DEM)>2.5)&region
ol=lc&~dilate(mc)
# raw points per DSM cell (cell centred on x0+i*c)
ix=np.round((P[:,0]-X0)/C).astype(int); iy=np.round((P[:,1]-Y0)/C).astype(int)
ok=(ix>=0)&(ix<NX)&(iy>=0)&(iy<NY)
key=iy[ok]*NX+ix[ok]; z=P[ok,2]
order=np.argsort(key); key=key[order]; z=z[order]
starts=np.searchsorted(key,np.arange(NX*NY)); ends=np.searchsorted(key,np.arange(NX*NY),side='right')
cats={'tree':0,'planar':0,'few':0}; planar=[]
for j,i in zip(*np.nonzero(ol)):
    k=j*NX+i; zz=z[starts[k]:ends[k]]
    if len(zz)<4: cats['few']+=1; continue
    spread=np.percentile(zz,90)-np.percentile(zz,10)
    if spread>1.5: cats['tree']+=1
    else: cats['planar']+=1; planar.append((round(GX[j,i],1),round(GY[j,i],1),round(U[j,i],1),round(V[j,i],1),round(DSM[j,i],2),round(DEM[j,i],2),len(zz),round(spread,2)))
print(cats)
for p in planar: print(p)
