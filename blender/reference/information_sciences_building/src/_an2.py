import json, math, numpy as np, sys
TH = math.radians(18.83); C, S = math.cos(TH), math.sin(TH)
P = np.load('blender/reference/information_sciences_building/src/_pts.npy')
u = P[:,0]*C + P[:,1]*S; v = -P[:,0]*S + P[:,1]*C
d = json.load(open('blender/reference/information_sciences_building/ref.json'))
fp = np.array(d['footprint'][0]); fu = fp[:,0]*C+fp[:,1]*S; fv = -fp[:,0]*S+fp[:,1]*C
print('fp uv', np.round(np.c_[fu,fv],2))
U0,U1,V0,V1 = fu.min()-8, fu.max()+8, fv.min()-8, fv.max()+8
step = float(sys.argv[1]) if len(sys.argv)>1 else 1.0
nu = int((U1-U0)/step)+1; nv=int((V1-V0)/step)+1
G = np.full((nv,nu), np.nan)
iu = ((u-U0)/step).astype(int); iv=((v-V0)/step).astype(int)
m = (iu>=0)&(iu<nu)&(iv>=0)&(iv<nv)
for a,b,z in zip(iu[m],iv[m],P[m,2]):
    if np.isnan(G[b,a]) or z>G[b,a]: G[b,a]=z
print('U0 %.1f V0 %.1f step %.1f  (cols=u, rows=v top=north) value = (z-14) as int' % (U0,V0,step))
hdr = ''.join('%d' % (int(U0+i*step) % 10 if True else 0) for i in range(nu))
for j in range(nv-1,-1,-1):
    row=''.join('.' if np.isnan(z) else (chr(ord('0')+int(min(z-14,35))) if z-14<10 else chr(ord('A')+int(min(z-24,25)))) for z in G[j])
    print('%7.1f %s' % (V0+j*step, row))
print('        '+''.join(str(int(abs(U0+i*step))%10) for i in range(nu)))
