from grid import *
Q=Puv()
def fitplane(ax, a0,a1, b0,b1, zlo=13.5):
    # points with ax-coord in [a0,a1], other in [b0,b1]; robust fit z = c0 + c1*ax
    i,j=(0,1) if ax=='u' else (1,0)
    m=(Q[:,i]>=a0)&(Q[:,i]<a1)&(Q[:,j]>=b0)&(Q[:,j]<b1)&(Q[:,2]>zlo); q=Q[m]
    A=np.c_[np.ones(len(q)),q[:,i]]; z=q[:,2]
    for it in range(4):
        c,*_=np.linalg.lstsq(A,z,rcond=None); r=z-A@c; s=np.median(np.abs(r))*1.5+0.05; keep=np.abs(r)<2.5*s
        A,z=A[keep],z[keep]
    return c, len(z), np.median(np.abs(z-A@c))
def report(name, ax,a0,a1,b0,b1, ze=13.9, zr=None):
    c,n,mad=fitplane(ax,a0,a1,b0,b1)
    edge=(ze-c[0])/c[1]
    s='%-22s slope %.3f  n %5d mad %.3f  edge@%.2f: %.2f'%(name,c[1],n,mad,ze,edge)
    if zr: s+='  ridge@%.2f: %.2f'%(zr,(zr-c[0])/c[1])
    print(s)
# N bar north slope: v in [-162,-155.5], u band 23..33 and 45..52 (avoid dormer, pavilions)
report('NBar N slope',  'v',-162.5,-155,  24,33, zr=18.95)
report('NBar N slope b','v',-162.5,-155,  44,52, zr=18.95)
report('NBar S slope',  'v',-174,-166.5,  44,70, zr=18.95)
report('NBar S slope W','v',-174,-166.5,  13,22, zr=18.95)
report('NBar W hip',    'u',2.5,10,  -170,-161, zr=18.95)
report('NBar E hip',    'u',64.5,72.5, -170,-160, zr=18.95)
report('PavW N slope',  'v',-158,-151,  9,16, ze=13.9)
report('PavE N slope',  'v',-158,-151,  59,66, ze=13.9)
report('PavW W slope',  'u',2.5,9,  -158,-151.5)
report('PavW E slope',  'u',15.5,21.5,  -156.5,-151.5)
report('PavE W slope',  'u',53.5,60,  -156.5,-151.5)
report('PavE E slope',  'u',66,72.5,  -158,-151.5)
report('SBar S slope',  'v',-203,-193.5, 20,40, ze=13.85, zr=19.67)
report('SBar S slope E','v',-203,-193.5, 50,62, ze=13.85, zr=19.67)
report('SBar N slope',  'v',-191,-183.5, 50,62, ze=13.85, zr=19.67)
report('SBar N slope W','v',-191,-182.5, 12,22, ze=13.85, zr=19.67)
report('SBar W hip',    'u',9.5,18, -196,-188, ze=13.85, zr=19.67)
report('SBar E hip',    'u',64,72.5, -196,-188, ze=13.85, zr=19.67)
report('Cross W',       'u',24.2,28.6, -184,-170, ze=13.9, zr=18.97)
report('Cross E',       'u',29.6,37.5, -184,-176, ze=13.9, zr=18.97)
