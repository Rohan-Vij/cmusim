# analysis helper: profile across the uv frame. usage: line.py u|v <fixed> <halfwidth> <from> <to> [step]
import sys, numpy as np
from uvgrid import U,V,Z
ax,f,hw,a,b=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5])
st=float(sys.argv[6]) if len(sys.argv)>6 else 0.5
along,across=(V,U) if ax=='u' else (U,V)   # 'u -440' = fixed u, walk along v
m0=np.abs(across-f)<hw
for k in np.arange(a,b,st):
    m=m0&(along>=k)&(along<k+st); z=Z[m]
    if len(z): print(f'{k:7.1f} n{len(z):4d} p10 {np.percentile(z,10):6.2f} med {np.median(z):6.2f} p90 {np.percentile(z,90):6.2f} max {z.max():6.2f}')
    else: print(f'{k:7.1f} -')
