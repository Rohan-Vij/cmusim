import numpy as np, math
P=np.load('C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/spirit_house/src/_pts.npy')
TH=29.5; c,s=math.cos(math.radians(TH)),math.sin(math.radians(TH))
U=P[:,0]*c+P[:,1]*s;V=-P[:,0]*s+P[:,1]*c;Z=P[:,2]
roof=lambda u: 30.0-0.893*np.abs(u-411.6)
above=Z-roof(U)
def fit(name,m):
    A=np.c_[np.ones(m.sum()),U[m],V[m]]; co=np.linalg.lstsq(A,Z[m],rcond=None)[0]
    for _ in range(3):
        r=Z[m]-A@co; k=np.abs(r)<0.1; co=np.linalg.lstsq(A[k],Z[m][k],rcond=None)[0]
    r=Z[m]-A@co;k=np.abs(r)<0.1
    print(f"{name}: z = {co[0]:.3f} + {co[1]:.4f} u + {co[2]:.4f} v  n {m.sum()} in {k.sum()} mad {np.median(np.abs(r)):.3f}; inl u {U[m][k].min():.2f}..{U[m][k].max():.2f} v {V[m][k].min():.2f}..{V[m][k].max():.2f}")
    return co
# East dormer: points >0.4 above main roof, u 411.8..415.9, v -576.5..-570.3, excl chimney (z>29.95 & u>414)
mE=(U>411.9)&(U<415.9)&(V>-576.2)&(V<-570.4)&(above>0.35)&(Z<29.95)
E=fit("E dormer",mE)
mW=(U>407.2)&(U<411.3)&(V>-582.5)&(V<-575.5)&(above>0.35)&(Z<29.95)
W=fit("W dormer",mW)
# per-v: v extents of dormer points
for name,co,ua,ub in (("E",E,412.3,415.8),("W",W,407.5,410.9)):
    k=(U>ua)&(U<ub)&(np.abs(Z-(co[0]+co[1]*U+co[2]*V))<0.12)&(above>0.3)
    print(name,"dormer pts v range", np.percentile(V[k],[0,1,2,98,99,100]).round(2), "u range", np.percentile(U[k],[0,1,99,100]).round(2))
    for vv in np.arange(-583,-569.5,0.5):
        kk=k&(V>=vv)&(V<vv+0.5)
        if kk.any(): print(f"   v {vv+.25:.2f} n {kk.sum():3d} u {U[kk].min():.2f}..{U[kk].max():.2f}")
# chimney
mc=(U>413.5)&(U<416.3)&(V>-574.5)&(V<-571.5)&(Z>29.9)&(Z<30.4)
print("chimney u", np.percentile(U[mc],[0,5,95,100]).round(2), "v", np.percentile(V[mc],[0,5,95,100]).round(2), "z", np.percentile(Z[mc],[5,50,95,100]).round(2), mc.sum())
