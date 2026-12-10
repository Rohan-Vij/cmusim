# Wall-face returns (z between grade+0.8 and 27.3) near each side, and fine chimney clusters. Run from repo root.
import numpy as np
UV=np.load('blender/reference/roselawn_houses_11/src/_uv.npy'); U,V,Z=UV.T
def hist(lbl,m,A,lo,hi,step=0.1):
    h=[]
    for b in np.arange(lo,hi,step):
        k=m&(A>=b)&(A<b+step)
        if k.sum(): h.append('%.2f:%d'%(b,k.sum()))
    print(lbl,' '.join(h))
low=(Z>23.0)&(Z<27.3)
hist('N wall v (u 397-405)',low&(U>397)&(U<405),V,-568.5,-565.5)
hist('S wall v (u 397-405)',low&(U>397)&(U<405),V,-594,-591)
hist('E wall u (v -590..-569)',low&(V>-590)&(V<-569),U,404.5,408.5)
hist('W wall u (v -590..-569, z<25)',(Z>22.8)&(Z<25.0)&(V>-590)&(V<-569),U,392,397.5)
print('--- chimney candidates, points z 29.5-31.2')
for nm,(u0,u1,v0,v1) in {'S':(398,401,-592.5,-590),'SE':(404.5,407.5,-591,-587.5),'F1':(402.5,405,-586.5,-584.5),
        'F2':(402.5,405,-580.5,-578.5),'F3':(402.5,405,-574.5,-572.5),'F4':(397,400,-580.5,-578),
        'N':(397,400.5,-568.5,-566),'NE':(404,407.5,-571,-567.5)}.items():
    k=(U>u0)&(U<u1)&(V>v0)&(V<v1)&(Z>29.5)&(Z<31.2)
    if k.sum(): print(nm,k.sum(),'u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f p50 %.2f'%(U[k].min(),U[k].max(),V[k].min(),V[k].max(),Z[k].min(),Z[k].max(),np.median(Z[k])))
    else: print(nm,0)
    # list
    for a,b,c in sorted(zip(U[k],V[k],Z[k]),key=lambda t:-t[2])[:12]: print('   %.2f %.2f %.2f'%(a,b,c))
