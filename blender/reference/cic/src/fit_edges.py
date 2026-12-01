import json, numpy as np
r=json.load(open('C:/Users/Rohan/Documents/code/2026/cmusim/blender/reference/cic/ref.json'))
P=np.array(r['points']).reshape(-1,3)
P=P[(P[:,0]>-125)&(P[:,0]<-62)&(P[:,1]>-160)&(P[:,1]<-70)]
def scan(zlo,zhi,axis,lo,hi,ext,w=0.25,st=0.5):
    Q=P[(P[:,2]>zlo)&(P[:,2]<zhi)]; o=1-axis; res=[]
    for c in np.arange(lo,hi,st):
        q=Q[np.abs(Q[:,axis]-c)<w]
        if len(q): res.append((c,(q[:,o].max() if ext=='max' else q[:,o].min())))
    return np.array(res)
def fit(name,a):
    c,v=a[:,0],a[:,1]
    for _ in range(4):
        m,b=np.polyfit(c,v,1); rr=v-(m*c+b); k=np.abs(rr)<max(0.25,2.5*np.median(np.abs(rr))); c,v=c[k],v[k]
    m,b=np.polyfit(c,v,1); rr=v-(m*c+b)
    print(f'{name:10s} m={m:+.4f} b={b:+9.3f} n={len(c)}/{len(a)} med={np.median(np.abs(rr)):.2f} ang={np.degrees(np.arctan(m)):+.2f} range=[{a[0,0]},{a[-1,0]}]')
fit('O_W x(y)', scan(15,40,1,-138,-84,'min'))
fit('O_S y(x)', scan(15,40,0,-112,-78,'min'))
fit('O_Nw y(x)', scan(15,40,0,-101,-92,'max'))
fit('O_Ne y(x)', scan(15,40,0,-88,-72,'max'))
fit('O_E1 x(y)', scan(15,40,1,-86,-79,'max'))
fit('O_E2 x(y)', scan(15,40,1,-128,-89,'max'))
fit('SE x(y)', scan(19.4,40,1,-152,-137,'max'))
fit('U_E x(y)', scan(19.4,40,1,-128,-80,'max'))
fit('U_N y(x)', scan(19.4,40,0,-88,-73,'max'))
fit('U_Wn x(y)', scan(19.4,40,1,-114,-80,'min'))
fit('U_Ws x(y)', scan(19.4,40,1,-138,-121,'min'))
fit('P_E x(y)', scan(20.4,40,1,-128,-80,'max'))
fit('P_N y(x)', scan(20.4,40,0,-88,-73,'max'))
fit('P_Wn x(y)', scan(20.4,40,1,-114,-80,'min'))
fit('P_Ws x(y)', scan(20.4,40,1,-138,-121,'min'))
fit('P_S y(x)', scan(20.4,40,0,-112,-78,'min'))
print('notch xmax(y) z>15', scan(15,40,1,-137,-128,'max',st=0.5).round(2).tolist())
print('NE corner ymax(x) z>15', scan(15,40,0,-73,-66,'max').round(2).tolist())
print('NE east xmax(y) z>15', scan(15,40,1,-90,-76,'max').round(2).tolist())
print('Nstep ymax(x) z>15', scan(15,40,0,-93,-87,'max').round(2).tolist())
print('U Nstep ymax(x) z>19.4', scan(19.4,40,0,-93,-87,'max').round(2).tolist())
