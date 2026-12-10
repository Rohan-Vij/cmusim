"""Wall-face returns under the eaves in grid G (histograms)."""
import numpy as np
exec(open('blender/reference/fifth_4914/src/fit.py').read().split("if __name__")[0])
def hist(m,axis,lo,hi,step=0.1,lab=''):
    x=(u if axis=='u' else v)[m]
    print(f'--- {lab} n={len(x)}')
    for a in np.arange(lo,hi,step):
        k=((x>=a)&(x<a+step)).sum()
        if k: print('  %s %.2f %3d %s'%(axis,a,k,'#'*min(k,60)))
hist(box(157,161,229.5,237.8,9.5,13.3),'u',157,161,lab='W wall')
hist(box(160,167.5,227,231,9.5,13.3),'v',227,231,lab='S wall W part')
hist(box(174.5,180,227,231,9.5,12.7),'v',227,231,lab='S wall E part')
hist(box(168,174.5,226,230,9.5,13.3),'v',226,230,lab='S gable face')
hist(box(160,166,236.5,239.5,9.5,13.3),'v',236.5,239.5,lab='N wall W part')
hist(box(174.5,179,236,240,9.5,12.7),'v',236,240,lab='N wall E part')
hist(box(168.5,174.5,237,241,9.5,13.3),'v',237,241,lab='N gable E face')
hist(box(165,168.5,237,240,9.5,13.3),'v',237,240,lab='N gable W face')
hist(box(177,183,230,237.5,9.5,12.7),'u',177,183,lab='E wall')
hist(box(155.5,158,231.5,236,9.5,20),'u',155.5,159.5,lab='W chimney u')
hist(box(157,160.2,230,237,17,20),'v',230,237,lab='W chimney v (top)')
hist(box(166.5,170.5,227,232,17.3,20),'u',166.5,170.5,lab='S chimney u (top)')
hist(box(166.5,170.5,227,232,17.3,20),'v',227,232,lab='S chimney v (top)')
