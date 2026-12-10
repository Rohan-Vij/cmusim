"""Height grid in building grid G (rotated TH deg CCW): python grid.py TH cell stat u0 u1 v0 v1"""
import numpy as np, sys
P=np.load('blender/reference/fifth_4914/src/_pts.npy')
th=np.radians(float(sys.argv[1]) if len(sys.argv)>1 else 0.93)
u=P[:,0]*np.cos(th)+P[:,1]*np.sin(th); v=-P[:,0]*np.sin(th)+P[:,1]*np.cos(th)
c=float(sys.argv[2]) if len(sys.argv)>2 else 0.5
stat=sys.argv[3] if len(sys.argv)>3 else 'max'
u0,u1,v0,v1=[float(a) for a in (sys.argv[4:8] if len(sys.argv)>7 else (150,180,228,247))]
for vv in np.arange(v1-c,v0-c,-c):
    row=''
    for uu in np.arange(u0,u1,c):
        m=(u>=uu)&(u<uu+c)&(v>=vv)&(v<vv+c)
        z=P[m,2]
        if len(z)==0: row+='    .'
        else:
            val={'min':z.min(),'max':z.max(),'med':np.median(z),'n':len(z),'rng':z.max()-z.min()}[stat]
            row+='%5.1f'%val
    print('%6.1f'%vv,row)
print('      '+''.join('%5.0f'%uu if abs(uu-round(uu))<1e-6 else '     ' for uu in np.arange(u0,u1,c)))
