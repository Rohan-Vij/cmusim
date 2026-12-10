import numpy as np, json
exec(open('blender/reference/devonshire_1019/src/fit.py').read().split("W=fit")[0])
RS=np.array([-168.104,1.0105]); RN=np.array([202.779,-1.0184])
m=(box(176,184,179.5,186)) & ((np.abs(z-(RS[0]+RS[1]*v))<0.25)|(np.abs(z-(RN[0]+RN[1]*v))<0.25))
for a in np.arange(176,184,0.25):
    s=m&(u>=a)&(u<a+0.25); print('u %.2f n=%d'%(a,s.sum()))
print('--- low north strip ---')
for vv in np.arange(185.5,189,0.25):
    s=box(166,178,vv,vv+0.25,11.5,14); 
    if s.sum(): print('v %.2f n=%3d z med %.2f  u %.2f..%.2f'%(vv,s.sum(),np.median(z[s]),u[s].min(),u[s].max()))
r=json.load(open('blender/reference/devonshire_1019/ref.json'))
d=r['dem']; Z=np.array(d['z']).reshape(d['ny'],d['nx'])
def dem(x,y): return Z[int(round((y-d['y0'])/d['cell'])), int(round((x-d['x0'])/d['cell']))]
def G2W(uu,vv): return uu*np.cos(TH)-vv*np.sin(TH), uu*np.sin(TH)+vv*np.cos(TH)
print('--- DEM ---')
for lab,uu,vv in [('W front S',158,175),('W front mid',158,181),('W front N',158,187),('N side W',161,189.5),('N side E',172,188),('S side W',161,172.5),('S side E',170,177.5),('E rear',181,180),('E rear N',181,185),('inside centre',163,181)]:
    x,y=G2W(uu,vv); print('%-14s %.2f'%(lab,dem(x,y)))
