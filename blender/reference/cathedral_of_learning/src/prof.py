import numpy as np, sys
img=np.load('_rimg.npy'); u0,v0,c=-596.4538649553921,319.3106433463899,0.5
axis=sys.argv[1]; at=float(sys.argv[2]); a,b=float(sys.argv[3]),float(sys.argv[4]); w=float(sys.argv[5]) if len(sys.argv)>5 else 1
out=[]
for t in np.arange(a,b,0.5):
  if axis=='u':  # profile along v at u=at
    blk=img[int((t-v0)/c), int((at-w-u0)/c):int((at+w-u0)/c)]
  else:
    blk=img[int((at-w-v0)/c):int((at+w-v0)/c), int((t-u0)/c)]
  blk=blk[~np.isnan(blk)]
  out.append(f'{t:.1f}:{np.median(blk):.1f}' if blk.size else f'{t:.1f}:-')
print(' '.join(out))
