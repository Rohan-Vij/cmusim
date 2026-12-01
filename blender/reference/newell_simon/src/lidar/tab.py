import sys
from grid import *
Q=Puv()
ax=sys.argv[1]; bands=[float(a) for a in sys.argv[2].split(',')]; w=float(sys.argv[3]); b0,b1,st=map(float,sys.argv[4:7])
i,j=(0,1) if ax=='v' else (1,0)
print('      '+''.join('%7.1f'%a for a in bands))
for b in np.arange(b0,b1,st):
    row='%6.1f'%b
    for a in bands:
        m=(np.abs(Q[:,i]-a)<w/2)&(Q[:,j]>=b)&(Q[:,j]<b+st); s=Q[m,2]
        row+='%7.2f'%np.percentile(s,90) if len(s)>3 else '      .'
    print(row)
