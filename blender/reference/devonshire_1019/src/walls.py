"""Wall-face returns under the eaves (z 11.0-15.3) in grid G."""
import numpy as np
exec(open('blender/reference/devonshire_1019/src/fit.py').read().split("W=fit")[0])
def hist(m,axis,lo,hi,step=0.1,lab=''):
    x=(u if axis=='u' else v)[m]
    print(f'--- {lab} n={len(x)}')
    for a in np.arange(lo,hi,step):
        k=((x>=a)&(x<a+step)).sum()
        if k: print('  %s %.2f %3d %s'%(axis,a,k,'#'*min(k,60)))
hist(box(157.5,160.5,185.5,188.0,11,15.4),'u',157.5,160.5,lab='W wall (v185.5-188, no tree)')
hist(box(166,168.5,174,178.6,11,15.5),'u',166,168.5,lab='E wall main S part')
hist(box(160,166,186.5,190,11,15.5),'v',186.5,190,lab='N gable wall')
hist(box(160,167,172,175,11,15.5),'v',172,175,lab='S gable wall')
hist(box(168,179.5,177.5,180,10.5,14.9),'v',177.5,180,lab='wing/ell S wall')
hist(box(175,179.5,185.5,188.5,10.5,12.6),'v',185.5,188.5,lab='ell N wall')
hist(box(178.5,182,179.5,186,10.5,12.6),'u',178.5,182,lab='ell E wall')
