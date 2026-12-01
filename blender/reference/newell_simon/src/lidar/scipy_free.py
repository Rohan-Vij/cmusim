import numpy as np
def dilate(m,r=1):
    out=m.copy(); H,W=m.shape
    pad=np.pad(m,r)
    for dj in range(-r,r+1):
        for di in range(-r,r+1): out|=pad[r+dj:r+dj+H, r+di:r+di+W]
    return out
