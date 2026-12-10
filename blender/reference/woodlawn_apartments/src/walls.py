import json, math, os
import numpy as np
TH = 29.1
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ref.json")))
P = np.array(d["points"]).reshape(-1, 3)
c_, s_ = math.cos(math.radians(TH)), math.sin(math.radians(TH))
U = P[:, 0] * c_ + P[:, 1] * s_; V = -P[:, 0] * s_ + P[:, 1] * c_; Z = P[:, 2]
def pct(a): return " ".join(f"{np.percentile(a,p):.2f}" for p in (5,25,50,75,95)) + f" n{len(a)}"
# N wall: points in v -564..-562.5, z 19..27.2, u 428..450
m=(V>-564.2)&(V<-562.5)&(Z>19.5)&(Z<27.3)&(U>428)&(U<450); print("N wall v:",pct(V[m]))
m=(V>-564.2)&(V<-562.5)&(Z>27.4)&(U>427)&(U<450.5); print("N parapet top v:",pct(V[m]))
m=(V<-576.3)&(V>-578)&(Z>20.5)&(Z<26.3)&(((U>441)&(U<450))); print("S wall v (u441-450):",pct(V[m]))
m=(V<-576.3)&(V>-578)&(Z>27.4)&(U>427)&(U<450.5)&~((U>437.5)&(U<441)); print("S parapet top v:",pct(V[m]))
m=(U>449.5)&(U<452)&(Z>19.5)&(Z<27.0)&(V>-576.5)&(V<-564); print("E wall u:",pct(U[m]))
m=(U>449.5)&(U<452)&(Z>27.4)&(V>-576.5)&(V<-564); print("E parapet top u:",pct(U[m]))
m=(U>425)&(U<427.5)&(Z>19.5)&(Z<26.3)&(V>-576.5)&(V<-570.5); print("W wall u (S of awning):",pct(U[m]))
m=(U>425)&(U<427.5)&(Z>27.4)&(V>-576.5)&(V<-563.5); print("W parapet top u:",pct(U[m]))
# notch
m=(U>437)&(U<442)&(V>-577.5)&(V<-573.8)&(Z>19.5)&(Z<26.5); 
for lo,hi in ((437,438.6),(440,442)):
    k=m&(U>lo)&(U<hi); print("notch side wall u",lo,hi,pct(U[k]))
k=m&(U>438.3)&(U<440.5); print("notch back wall v:",pct(V[k]))
# W awning
m=(U>423.5)&(U<426.5)&(Z>26.0)&(Z<27.3); print("W awning u",pct(U[m])," v",pct(V[m])," z",pct(Z[m]))
m=(V<-577.3)&(V>-579.5)&(Z>26.2)&(Z<27.3)&(U>428)&(U<438); print("S awning u",pct(U[m])," v",pct(V[m])," z",pct(Z[m]))
