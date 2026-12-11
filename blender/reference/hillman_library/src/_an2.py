import json, math, numpy as np
r=json.load(open('blender/reference/hillman_library/ref.json'))
TH=math.radians(18.72); C,S=math.cos(TH),math.sin(TH)
for key in ('dem','dsm'):
  d=r[key]; Z=np.array(d['z']).reshape(d['ny'],d['nx'])
  print(key)
  U0,U1,V0,V1=-840,-716,-74,34
  for vv in np.arange(V1,V0,-3):
    row=''
    for uu in np.arange(U0,U1,3):
      x=uu*C-vv*S; y=uu*S+vv*C
      i=int(round((x-d['x0'])/d['cell'])); j=int(round((y-d['y0'])/d['cell']))
      row+= '%5.1f'%Z[j,i] if 0<=i<d['nx'] and 0<=j<d['ny'] else '    .'
    print('%4d'%vv,row)
  print('    '+''.join('%5d'%uu for uu in np.arange(U0,U1,3)))
