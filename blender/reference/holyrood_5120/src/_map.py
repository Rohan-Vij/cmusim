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
mode=sys.argv[1] if len(sys.argv)>1 else 'h'
print('     '+''.join(str((int(d['x0'])+i)//10%10) if (int(d['x0'])+i)%10==0 else ' ' for i in range(nx)))
for j in range(ny-1,-1,-1):
  row=''
  for i in range(nx):
    x,y=d['x0']+i,d['y0']+j
    h=H[j,i]; ins=pip(x,y,fp)
    if h<2.5: c='.' if ins else ' '
    else:
      v=int(D[j,i]-47) if mode=='z' else int(h)
      c='0123456789abcdefghijklmnopqrstuvwxyz'[max(0,min(v,35))]
    row+=c
  print('%4d '%(d['y0']+j)+row)
for n in r['neighbors']: print(n['id'],n['bottom'],n['top'],np.array(n['outer']).mean(0).round(1))
