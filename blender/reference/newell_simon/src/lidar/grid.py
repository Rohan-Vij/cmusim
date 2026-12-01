from load import *
import math
TH=-15.6
def setth(t):
    global TH; TH=t
def uv(x,y,th=None):
    t=math.radians(TH if th is None else th); return (x*math.cos(t)+y*math.sin(t), -x*math.sin(t)+y*math.cos(t))
def xy(u,v,th=None):
    t=math.radians(TH if th is None else th); return (u*math.cos(t)-v*math.sin(t), u*math.sin(t)+v*math.cos(t))
def Puv(th=None):
    t=math.radians(TH if th is None else th)
    U=P[:,0]*math.cos(t)+P[:,1]*math.sin(t); V=-P[:,0]*math.sin(t)+P[:,1]*math.cos(t)
    return np.c_[U,V,P[:,2]]
