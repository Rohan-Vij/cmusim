"""Review probe: the ground next to the E wall (raised plaza?) and W wall: per v band and u bin, low percentiles of raw points + DEM. Run from blender/reference/mcgill_house with the pipeline python."""
import numpy as np, math, json
P=np.load("src/_pts.npy"); th=math.radians(29.4); c,s=math.cos(th),math.sin(th)
x,y,z=P[:,0],P[:,1],P[:,2]; u=x*c+y*s; v=-x*s+y*c
d=json.load(open("ref.json"))["dem"]
def dem(uu,vv):
    X=uu*c-vv*s; Y=uu*s+vv*c
    i=int(round((X-d["x0"])/d["cell"])); j=int(round((Y-d["y0"])/d["cell"])); return d["z"][j*d["nx"]+i]
for side,ub in (("E",np.arange(305.5,312.1,0.5)),("W",np.arange(294.0,287.4,-0.5))):
    print("==",side,"u bins",list(ub))
    for v0 in range(-605,-569,2):
        row=[]
        for k in range(len(ub)-1):
            a,b=sorted((ub[k],ub[k+1]))
            mm=(v>=v0)&(v<v0+2)&(u>=a)&(u<b)&(z<34)
            row.append("%5.1f"%z[mm].min() if mm.sum() else "  -  ")
        print("v%5d dem@1m %5.1f |"%(v0,dem(ub[0]+(1 if side=="E" else -1),v0+1))," ".join(row))
