"""Review check: raw lidar vs the model roof planes, eaves and wall faces (grid G, TH 29.4). Run from blender/reference/boss_house: uv run --project ../../../pipeline python -I renders/review/lidar_fit.py"""
import numpy as np, math
P=np.load("src/_pts.npy"); th=math.radians(29.4); c,s=math.cos(th),math.sin(th)
x,y,z=P[:,0],P[:,1],P[:,2]; u=x*c+y*s; v=-x*s+y*c
def model(u):
    return np.where(u<271.89, 36.55-0.4841*(271.89-u), 36.55-0.4761*(u-271.89))
m=(u>265.6)&(u<278.2)&(v>-604.6)&(v<-569.3)&~((u<267.3)&(v>-589.3)&(v<-584.3))&(np.abs(u-271.89)>0.4)&(z>32.5)
r=z[m]-model(u[m])
for side,mm in (("W",u[m]<271.89),("E",u[m]>271.89)):
    rr=r[mm]; rr=rr[np.abs(rr)<1.5]
    print(side,len(rr),"median %.3f p5 %.3f p95 %.3f"%(np.median(rr),np.percentile(rr,5),np.percentile(rr,95)), "outliers>1.5", int((np.abs(r[mm])>=1.5).sum()))
# per 5 m in v
for v0 in range(-605,-569,5):
    mm=(v[m]>=v0)&(v[m]<v0+5); rr=r[mm]; rr=rr[np.abs(rr)<1.5]
    if len(rr): print("v",v0,len(rr),"%.3f"%np.median(rr))
# ridge
mr=(np.abs(u-271.89)<0.4)&(v>-604)&(v<-570)&(z>35.5)
print("ridge pts",mr.sum(),"p50 %.2f p95 %.2f max %.2f"%(np.percentile(z[mr],50),np.percentile(z[mr],95),z[mr].max()))
# eave extremes: points z 32.8-34 outside walls
for nm,cond in (("W eave",(u<266.2)&(u>264)&(z>32.5)&(z<34.5)&(v>-604)&(v<-570)&~((v>-589.3)&(v<-584.3))),("E eave",(u>277.6)&(u<280)&(z>32.5)&(z<34.5)&(v>-604)&(v<-570))):
    print(nm,cond.sum(),"u p5/p50/p95", np.round(np.percentile(u[cond],[5,50,95]),2))
# wall faces: points z 22-32 within 1.5 m of walls
for nm,cond in (("W wall",(u>265)&(u<267.5)&(z>22)&(z<32.5)&(v>-603)&(v<-571)&~((v>-589.5)&(v<-584))),("E wall",(u>276.5)&(u<279)&(z>22)&(z<32.5)&(v>-603)&(v<-571)),("N gable",(v>-571)&(v<-568.5)&(z>22)&(z<33)&(u>267)&(u<277)),("S gable",(v>-605.5)&(v<-603)&(z>26)&(z<33)&(u>267)&(u<277))):
    k='u' if 'wall' in nm else 'v'; a=u if k=='u' else v
    print(nm,cond.sum(),k,"p10/p50/p90",np.round(np.percentile(a[cond],[10,50,90]),2) if cond.sum() else "")
