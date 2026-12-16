"""Colour the A1 CAD mesh after the field photos: white airframe, double blue cheat-line nose->fins.
Writes parts.pkl (white / blue / blue_dark sub-meshes). Requires: pip install trimesh numpy scipy"""
import numpy as np, trimesh
from splat import load
ms=load(); m=trimesh.util.concatenate(list(ms.values()))
m.merge_vertices()  # weld for smooth normals
V=m.vertices; c=m.triangles_center; n=m.face_normals
# fuselage height profile
_pts,_=trimesh.sample.sample_surface(m,3000000,seed=1)
core=_pts[np.abs(_pts[:,1])<0.12]
bins=np.arange(-3.0,2.05,0.02); zmin=np.full(len(bins),np.nan); zmax=zmin.copy()
idx=np.digitize(core[:,0],bins)-1
for i in range(len(bins)):
    s=core[idx==i]
    if len(s): zmin[i]=s[:,2].min(); zmax[i]=s[:,2].max()
ok=~np.isnan(zmin)
zmin=np.interp(bins,bins[ok],zmin[ok]); zmax=np.interp(bins,bins[ok],zmax[ok])
# boom top (exclude fin): use zmax for x>-1.9, extrapolate linearly behind
sl=(bins>-1.9)&(bins<-1.2); p=np.polyfit(bins[sl],zmax[sl],1); q=np.polyfit(bins[sl],zmin[sl],1)
boomtop=np.where(bins<-1.9,np.polyval(p,bins),zmax); boombot=np.where(bins<-1.9,np.polyval(q,bins),zmin)
zt=np.interp(c[:,0],bins,boomtop); zb=np.interp(c[:,0],bins,boombot)
t=(c[:,2]-zb)/(zt-zb)
side=(np.abs(n[:,1])>0.2)&(np.abs(c[:,1])<0.42)
body=(np.abs(c[:,1])<0.42)
blue=np.zeros(len(c),bool); blue2=blue.copy()
fwd=c[:,0]>-1.95
# cheat line rises slightly from nose to tail
t0=0.50+0.10*np.clip((1.9-c[:,0])/3.8,0,1)
blue|= side&fwd&(t>t0)&(t<t0+0.12)
blue2|=side&fwd&(t>t0-0.09)&(t<t0-0.05)
# fin: leading edge x as function of z
fin=_pts[(np.abs(_pts[:,1])<0.45)&(_pts[:,0]<-1.7)&(_pts[:,2]>0.3)]
zb2=np.arange(0.3,0.92,0.02); le=np.array([fin[np.abs(fin[:,2]-z)<0.012][:,0].max() if (np.abs(fin[:,2]-z)<0.012).any() else np.nan for z in zb2])
le_raw=le.copy(); okk=~np.isnan(le); le=np.interp(c[:,2],zb2[okk],le[okk])
_sel=okk&(zb2>0.5)&(zb2<0.84); _pf=np.polyfit(zb2[_sel],le_raw[_sel],1); le=np.polyval(_pf,c[:,2])
d=le-c[:,0]
finzone=side&(~fwd)&(c[:,2]>np.interp(c[:,0],bins,boomtop)-0.02)&(c[:,2]<0.86)
# blend: boom part behind x=-1.95 under the fin keeps t-band too
blue|= side&(~fwd)&~finzone&(t>0.62)&(t<0.74)
blue2|=side&(~fwd)&~finzone&(t>0.53)&(t<0.57)
blue|= finzone&(d>0.03)&(d<0.13)
blue2|=finzone&(d>0.16)&(d<0.20)
blue2&=~blue
cand=side&(((t>t0-0.16)&(t<t0+0.18)&(d<0.08))|((d>-0.04)&(d<0.26)&(t>t0-0.16)))
sub=m.submesh([np.where(cand)[0]],append=True); rest=m.submesh([np.where(~cand)[0]],append=True)
v2,f2=trimesh.remesh.subdivide_to_size(sub.vertices,sub.faces,max_edge=0.012,max_iter=12)
sub=trimesh.Trimesh(v2,f2,process=False)
print('subdivided faces',len(f2))
m=trimesh.util.concatenate([rest,sub]); m.merge_vertices()
V=m.vertices; c=m.triangles_center; n=m.face_normals
zt=np.interp(c[:,0],bins,boomtop); zb=np.interp(c[:,0],bins,boombot)
t=(c[:,2]-zb)/(zt-zb)
side=(np.abs(n[:,1])>0.2)&(np.abs(c[:,1])<0.42)
fwd=c[:,0]>-1.95
t0=0.50+0.10*np.clip((1.9-c[:,0])/3.8,0,1)
sel=okk&(zb2>0.5)&(zb2<0.84); pf=np.polyfit(zb2[sel],le_raw[sel],1); print('fin LE fit x=%.3f*z+%.3f'%tuple(pf)); le=np.polyval(pf,c[:,2]); d=le-c[:,0]
finzone=side&(~fwd)&(c[:,2]>np.interp(c[:,0],bins,boomtop)-0.02)&(c[:,2]<0.86)
tb=t0  # band start
band1=(t>tb)&(t<tb+0.12); band2=(t>tb-0.09)&(t<tb-0.05)
cap=c[:,2]<0.86
blue = side&cap&( (band1&(d<0.03)) | ((d>=0.03)&(d<0.13)&(t>tb)) )
blue2= side&cap&( (band2&(d<0.16)) | ((d>=0.16)&(d<0.20)&(t>tb-0.09)) )
blue2&=~blue
blue&=c[:,0]<1.95
groups={'white':~(blue|blue2),'blue':blue,'blue_dark':blue2}
print({k:int(v.sum()) for k,v in groups.items()})
parts={k:m.submesh([np.where(v)[0]],append=True) for k,v in groups.items()}
np.save('groups.npy',np.stack([groups['white'],groups['blue'],groups['blue_dark']]))
m.export('a1_welded.ply')
import pickle;pickle.dump(parts,open('parts.pkl','wb'))
