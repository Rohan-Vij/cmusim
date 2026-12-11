import numpy as np, sys
img=np.load('_rimg.npy'); u0,v0,c=-596.4538649553921,319.3106433463899,0.5
def R(ua,ub,va,vb):
  a=img[int((va-v0)/c):int((vb-v0)/c), int((ua-u0)/c):int((ub-u0)/c)]
  a=a[~np.isnan(a)]
  return np.round(np.percentile(a,[5,25,50,75,95]),2) if a.size else None
for s in sys.argv[1:]:
  ua,ub,va,vb=map(float,s.split(','))
  print(s, R(ua,ub,va,vb))
