"""Prépare un visuel pour les cartes Minecraft : trame fine (Floyd-Steinberg) vers la palette du jeu, au lieu d'aplats faux."""
import sys,glob,os,numpy as np
from numba import njit
from PIL import Image
BASE=[(127,178,56),(247,233,163),(199,199,199),(255,0,0),(160,160,255),(167,167,167),(0,124,0),(255,255,255),(164,168,184),(151,109,77),(112,112,112),(64,64,255),(143,119,72),(255,252,245),(216,127,51),(178,76,216),(102,153,216),(229,229,51),(127,204,25),(242,127,165),(76,76,76),(153,153,153),(76,127,153),(127,63,178),(51,76,178),(102,76,51),(102,127,51),(153,51,51),(25,25,25),(250,238,77),(92,219,213),(74,128,255),(0,217,58),(129,86,49),(112,2,0),(209,177,161),(159,82,36),(149,87,108),(112,108,138),(186,133,36),(103,117,53),(160,77,78),(57,41,35),(135,107,98),(87,92,92),(122,73,88),(76,62,92),(76,50,35),(76,82,42),(142,60,46),(37,22,16),(189,48,49),(148,63,97),(92,25,29),(22,126,134),(58,142,140),(86,44,62),(20,180,133),(100,100,100),(216,175,147),(127,167,150)]
PAL=np.array([[c*s//255 for c in b] for b in BASE for s in(180,220,255,135)],np.float64)
@njit
def fs(a,P,force,lim):
    h,w,_=a.shape; o=np.zeros((h,w),np.int64); e=np.zeros((h+1,w+2,3))
    for y in range(h):
        d=1 if y%2==0 else -1
        for i in range(w):
            x=i if d==1 else w-1-i; v=np.empty(3)
            for c in range(3): v[c]=a[y,x,c]+max(-lim,min(lim,e[y,x+1,c]))
            b=1e18;k=0
            for j in range(P.shape[0]):
                r=v[0]-P[j,0];g=v[1]-P[j,1];q=v[2]-P[j,2];l=.3*r+.59*g+.11*q; z=3*r*r*.3+4*g*g*.3+2*q*q*.3+3*l*l
                if z<b: b=z;k=j
            o[y,x]=k
            for c in range(3):
                u=(v[c]-P[k,c])*force; e[y,x+1+d,c]+=u*7/16; e[y+1,x+1-d,c]+=u*3/16; e[y+1,x+1,c]+=u*5/16; e[y+1,x+1+d,c]+=u/16
    return o
# WzEcrans arrondit chaque canal à 5 bits avant de chercher la couleur : on ne garde que les teintes qu'il sait rendre,
# et on écrit pour chacune une valeur qui y ramène à coup sûr.
_c=np.stack(np.meshgrid(*[np.arange(32)*8+4]*3,indexing='ij'),-1).reshape(-1,3).astype(float)
_t=np.concatenate([(((q[:,None]-PAL[None])**2)*np.array([2,4,3])).sum(2).argmin(1) for q in np.array_split(_c,32)])
SUR=np.array(sorted(set(_t))); CODE=np.array([_c[_t==k][((_c[_t==k]-PAL[k])**2).sum(1).argmin()] for k in SUR]); PALS=PAL[SUR]
def tramer(im,force=.92,lim=70): return CODE[fs(np.asarray(im.convert('RGB'),np.float64),PALS,force,lim)].astype('uint8')
def brut(im):
    a=np.asarray(im.convert('RGB'),float); o=np.empty_like(a)
    for y in range(a.shape[0]): o[y]=PAL[((a[y][:,None]-PAL[None])**2).sum(2).argmin(1)]
    return o.astype('uint8')
if __name__=='__main__':
    for f in sys.argv[2:]: os.makedirs(sys.argv[1],exist_ok=True); Image.fromarray(tramer(Image.open(f))).save(os.path.join(sys.argv[1],os.path.basename(f)))
