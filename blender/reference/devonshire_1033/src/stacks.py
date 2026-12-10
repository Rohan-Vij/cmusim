"""Returns standing > 0.4 m above the fitted roof planes (chimneys, dormers) on the main block and wing."""
import numpy as np
TH=np.radians(0.9)
P=np.load('blender/reference/devonshire_1033/src/_pts.npy')
u=P[:,0]*np.cos(TH)+P[:,1]*np.sin(TH); v=-P[:,0]*np.sin(TH)+P[:,1]*np.cos(TH); z=P[:,2]
def main_z(uu): return np.minimum(-120.533+0.8339*uu, 156.469-0.8266*uu)
def wing_z(vv): return np.minimum(-98.447+0.8148*vv, 131.235-0.8199*vv)
def show(m,lab):
    print(f'{lab}: n={m.sum()} u {u[m].min():.2f}..{u[m].max():.2f} v {v[m].min():.2f}..{v[m].max():.2f} z p50 {np.median(z[m]):.2f} max {z[m].max():.2f}' if m.sum() else lab+': none')
mm=(u>162)&(u<171.3)&(v>132.5)&(v<146.5)&(z>main_z(u)+0.4)&(z<21.5)
show(mm&(v<134.5),'S chimney'); show(mm&(v>144),'N chimney')
show(mm&(v>134.5)&(v<144)&(u<166.5),'W slope bumps')
for vv in np.arange(132.5,146.5,0.5):
    k=mm&(v>=vv)&(v<vv+0.5)
    if k.sum(): print('  v %.1f n %d u %.2f..%.2f z %.2f..%.2f'%(vv,k.sum(),u[k].min(),u[k].max(),z[k].min(),z[k].max()))
mw=(u>171.5)&(u<178)&(v>136.5)&(v<144.4)&(z>wing_z(v)+0.4)&(z<17)
show(mw,'wing bumps')
for uu in np.arange(171.5,178,0.5):
    k=mw&(u>=uu)&(u<uu+0.5)
    if k.sum(): print('  u %.1f n %d v %.2f..%.2f z %.2f..%.2f'%(uu,k.sum(),v[k].min(),v[k].max(),z[k].min(),z[k].max()))
mc=(u>169)&(u<173)&(v>143.8)&(v<146.5)&(z>11.8)&(z<13.2)
show(mc,'rear canopy')
