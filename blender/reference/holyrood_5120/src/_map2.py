import json,numpy as np,sys
r=json.load(open('ref.json'))
d=r['dsm'];e=r['dem'];nx,ny=d['nx'],d['ny']
D=np.array(d['z']).reshape(ny,nx);E=np.array(e['z']).reshape(ny,nx);H=D-E
fp=r['footprint'][0]
def pip(x,y,ring):
  ins=False;n=len(ring)
  for i in range(n):
    x1,y1=ring[i];x2,y2=ring[(i+1)%n]
    if (y1>y)!=(y2>y) and x<(x2-x1)*(y-y1)/(y2-y1+1e-12)+x1: ins=not ins
  return ins
X0,X1,Y0,Y1=[int(a) for a in sys.argv[2:6]] if len(sys.argv)>5 else (530,595,18,60)
mode=sys.argv[1]
print('      '+' '.join('%2d'%((x)%100) for x in range(X0,X1)))
for y in range(Y1,Y0-1,-1):
  j=int(y-d['y0']); row=''
  for x in range(X0,X1):
    i=int(x-d['x0']); ins=pip(x,y,fp)
    v = D[j,i] if mode=='z' else (H[j,i] if mode=='h' else E[j,i])
    s='%2d'%int(round(v)) if mode!='z' else '%2d'%int(round(v-40))
    row+=('[' if ins else ' ')+s
  print('%4d '%y+row)
