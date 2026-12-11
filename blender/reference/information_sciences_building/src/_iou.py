"""Offline replica of verify's lidar-only cells; prints them in the plan frame with DSM-DEM heights."""
import json, math, numpy as np
TH = math.radians(19.2); C, S = math.cos(TH), math.sin(TH); OX, OY = -610.0, 264.0
d = json.load(open('blender/reference/information_sciences_building/ref.json'))
plan = json.load(open('blender/reference/information_sciences_building/src/_plan.json'))
dsm, dem = d['dsm'], d['dem']; nx, ny = dsm['nx'], dsm['ny']
fp = d['footprint'][0]
def pin(x, y, ring):
    ins=False; n=len(ring)
    for i in range(n):
        x1,y1=ring[i]; x2,y2=ring[(i+1)%n]
        if (y1>y)!=(y2>y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: ins=not ins
    return ins
def segd(px,py,ring):
    best=1e9
    for i in range(len(ring)):
        ax,ay=ring[i]; bx,by=ring[(i+1)%len(ring)]
        dx,dy=bx-ax,by-ay; t=max(0,min(1,((px-ax)*dx+(py-ay)*dy)/(dx*dx+dy*dy)))
        best=min(best,math.hypot(ax+dx*t-px,ay+dy*t-py))
    return best
tall = [k for k in plan if k not in ('M_Plinth_E',)]
cm, cl = set(), set(); info={}
for j in range(ny):
    for i in range(nx):
        x,y = dsm['x0']+i, dsm['y0']+j
        if not pin(x,y,fp) and segd(x,y,fp)>=6: continue
        zd, zg = dsm['z'][j*nx+i], dem['z'][j*nx+i]
        if any(pin(x,y,plan[k]) for k in tall): cm.add((i,j))
        if zd-zg>2.5: cl.add((i,j))
        info[(i,j)]=(x,y,zd,zg)
dil=lambda s:{(a+p,b+q) for a,b in s for p in (-1,0,1) for q in (-1,0,1)}
ol=sorted(cl-dil(cm)); om=sorted(cm-dil(cl))
print('lidar-only', len(ol), 'model-only', len(om), 'iou_tol', 1-(len(ol)+len(om))/len(cm|cl))
rows={}
for c in ol:
    x,y,zd,zg=info[c]; X,Y=x-OX,y-OY; u=X*C+Y*S; v=-X*S+Y*C
    rows.setdefault(round(v),[]).append((round(u),zd-zg))
for v in sorted(rows, reverse=True):
    print('%4d'%v, ' '.join('%d:%.0f'%(u,h) for u,h in sorted(rows[v])))
# --- classify the lidar-only cells by area
cats = {}
for c in ol:
    x,y,zd,zg=info[c]; X,Y=x-OX,y-OY; u=X*C+Y*S; v=-X*S+Y*C
    if v > 13.5: k='N tree (sycamore by the church)'
    elif u < -12.5 and v < -9.5: k='SW trees'
    elif u > 19 and v < -10: k='SE (tree + south steps/walls)'
    elif u > 19: k='E front (2 small trees, ramp walls)'
    elif u < -19: k='W strip (unknown low element 17-19)'
    elif v > 12: k='N v13 (raked piers?)'
    else: k='other'
    cats[k]=cats.get(k,0)+1
print(cats)
