"""Camera, brick data and helpers for the Mobius step pictures (see README.md)."""
import json,os,sys,numpy as np
from PIL import Image,ImageDraw
from scipy.optimize import least_squares
R=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))+'/'
v=open(R+'mobius/index.html').read();D=json.JSONDecoder().raw_decode(v[v.index('const DATA = ')+13:])[0]
B=D['bricks'];T=D['types'];P=D['plan'];S={n for p in P['pillars'] for n in p['later']}   # the 17 grey bricks above the pillars (red until 2026-12-29)
BG=np.array([180,222,246])
def sil(im): return (np.abs(np.asarray(im).astype(int)-BG).max(2)>40)
def corners(ns):
  out=[]
  for n in ns:
    i,j,k,o=B[n][:4];w,h=T[o]
    out+=[(x,y,z) for x in(i,i+w) for y in(j,j+h) for z in(k,k+1)]
  return np.array(out,float)
def bb(m):
  y=np.where(m.any(1))[0];x=np.where(m.any(0))[0];return x[0],x[-1]+1,y[0],y[-1]+1
# unit camera from azimuth/elevation (mm)
def dirs(az,el):
  # screen right = -i cos(az) + j sin(az); depth raises
  r=np.array([-np.cos(az),np.sin(az),0]);f=np.array([np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el)]) # f: toward the eye
  up=np.cross(f,r);up*=np.sign(up[2]);return r*[8,8,9.6],-up*[8,8,9.6],f*[8,8,9.6]
