"""Review check: raw lidar vs the model roof planes, eaves and wall faces (grid G, TH 29.4). Run from blender/reference/mcgill_house: uv run --project ../../../pipeline python -I renders/review/lidar_fit.py"""
import numpy as np, math
P=np.load("src/_pts.npy"); th=math.radians(29.4); c,s=math.cos(th),math.sin(th)
x,y,z=P[:,0],P[:,1],P[:,2]; u=x*c+y*s; v=-x*s+y*c
UR,ZR=299.83,36.72
def model(u):
    return np.where(u<UR, ZR-0.5042*(UR-u), ZR-0.5043*(u-UR))
chim=(u>304.4)&(v>-589.6)&(v<-584.8)
m=(u>293.6)&(u<306.1)&(v>-604.8)&(v<-569.5)&~chim&(np.abs(u-UR)>0.4)&(z>32.5)
r=z[m]-model(u[m])
for side,mm in (("W",u[m]<UR),("E",u[m]>UR)):
    rr=r[mm]; rr=rr[np.abs(rr)<1.5]
    print(side,len(rr),"median %.3f p5 %.3f p95 %.3f"%(np.median(rr),np.percentile(rr,5),np.percentile(rr,95)), "outliers>1.5", int((np.abs(r[mm])>=1.5).sum()))
for v0 in range(-605,-569,5):
    mm=(v[m]>=v0)&(v[m]<v0+5); rr=r[mm]; rr=rr[np.abs(rr)<1.5]
    if len(rr): print("v",v0,len(rr),"%.3f"%np.median(rr))
mr=(np.abs(u-UR)<0.4)&(v>-604)&(v<-570)&(z>35.5)
print("ridge pts",mr.sum(),"p50 %.2f p95 %.2f max %.2f"%(np.percentile(z[mr],50),np.percentile(z[mr],95),z[mr].max()))
for nm,cond in (("W eave",(u<294.2)&(u>292)&(z>32.5)&(z<34.5)&(v>-604)&(v<-570)),("E eave",(u>305.6)&(u<308)&(z>32.5)&(z<34.5)&(v>-604)&(v<-570)&~((v>-590)&(v<-584.5)))):
    print(nm,cond.sum(),"u p5/p50/p95", np.round(np.percentile(u[cond],[5,50,95]),2))
for nm,cond in (("W wall",(u>293)&(u<295.5)&(z>22)&(z<32.5)&(v>-603)&(v<-571)),("E wall",(u>304.3)&(u<306.6)&(z>22)&(z<32.5)&(v>-603)&(v<-571)&~((v>-589.8)&(v<-584.6))),("breast",(u>305)&(u<307)&(z>24)&(z<33)&(v>-589)&(v<-585.5)),("N gable",(v>-571)&(v<-568.5)&(z>22)&(z<33)&(u>295)&(u<305)),("S gable",(v>-605.5)&(v<-603)&(z>26)&(z<33)&(u>295)&(u<305))):
    k='v' if 'gable' in nm else 'u'; a=u if k=='u' else v
    print(nm,cond.sum(),k,"p10/p50/p90",np.round(np.percentile(a[cond],[10,50,90]),2) if cond.sum() else "")
# E wall foot / plaza: points between the wall and u 309 by height band, along v
for v0 in range(-604,-570,3):
    mm=(v>=v0)&(v<v0+3)&(u>305.6)&(u<309)
    if mm.sum(): print("Eside v",v0,"n",mm.sum(),"z p5/p50/p95",np.round(np.percentile(z[mm],[5,50,95]),2),"u-near(305.6-306.6) zmin", np.round(z[mm&(u<306.6)].min(),2) if (mm&(u<306.6)).sum() else None)
