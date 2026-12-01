import sys, importlib
from grid import *
import spec
from matplotlib_path_free import *  # noqa
gx=X0+np.arange(NX)*C; gy=Y0+np.arange(NY)*C
GX,GY=np.meshgrid(gx,gy)
t=np.radians(TH); U=GX*np.cos(t)+GY*np.sin(t); V=-GX*np.sin(t)+GY*np.cos(t)
def run(parts=None, verbose=True):
    M=spec.roof(U,V) if parts is None else spec.roof(U,V,parts)
    inside=pip_arr(GX,GY,FP); dfp=dist_ring(GX,GY,FP)
    region=inside|(dfp<6.0)
    mc=(~np.isnan(M))&((M-DEM)>2.0)&region; lc=((DSM-DEM)>2.5)&region
    from scipy_free import dilate
    nb=np.full(DSM.shape,0.0)
    pad=np.pad(DSM,1,mode='edge')
    stack=np.stack([pad[1+dj:1+dj+NY,1+di:1+di+NX] for dj in (-1,0,1) for di in (-1,0,1)])
    flat=(stack.max(0)-stack.min(0))<1.0
    rm=mc&lc&inside&flat&(dfp>=1.5)
    r=(M-DSM)[rm]
    ol=lc&~dilate(mc); om=mc&~dilate(lc)
    iou=1-(ol.sum()+om.sum())/max((mc|lc).sum(),1)
    res=dict(n=int(rm.sum()),med=float(np.median(np.abs(r))),p95=float(np.sort(np.abs(r))[min(int(0.95*len(r)),len(r)-1)]),bias=float(np.median(r)),iou=float(iou),lidar_only=int(ol.sum()),model_only=int(om.sum()))
    if verbose:
        print(res)
        if len(sys.argv)>1:
            w=np.argsort(-np.abs(np.where(rm,M-DSM,0)).ravel())[:25]
            for k in w:
                j,i=divmod(k,NX); print('  worst x %.1f y %.1f  u %.1f v %.1f  model %.2f dsm %.2f'%(GX[j,i],GY[j,i],U[j,i],V[j,i],M[j,i],DSM[j,i]))
            for name,mask in (('lidar_only',ol),('model_only',om)):
                jj,ii=np.nonzero(mask); print(name, [(round(U[j,i],1),round(V[j,i],1)) for j,i in zip(jj,ii)][:60])
    return res, M, rm
if __name__=='__main__': run()
