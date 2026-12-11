import numpy as np, sys
img=np.load('_rimg.npy'); u0,v0,c=-596.4538649553921,319.3106433463899,0.5
mode=sys.argv[1]; a,b=float(sys.argv[2]),float(sys.argv[3]); seed=float(sys.argv[4]); lo,hi=float(sys.argv[5]),float(sys.argv[6])
# fill small nan gaps: treat nan as building if neighbours along line are building
res=[]
for t in np.arange(a,b,0.5):
  if mode=='row': line=img[int((t-v0)/c),:]; s=int((seed-u0)/c); base=u0
  else: line=img[:,int((t-u0)/c)]; s=int((seed-v0)/c); base=v0
  ok=lambda z: (not np.isnan(z)) and z>=lo
  def run(dirn):
    i=s; miss=0; last=s
    while 0<=i<len(line):
      z=line[i]
      if np.isnan(z): miss+=1
      elif z>=lo and z<=hi: miss=0; last=i
      else: break
      if miss>3: break
      i+=dirn
    return last
  l=run(-1); r=run(1)
  res.append(f'{t:.1f}:[{base+l*c:.1f},{base+(r+1)*c:.1f}]')
print(' '.join(res))
