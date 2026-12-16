# Loads the CAD mesh (mm, Y-up) and converts it to metres, Z-up; also a tiny point-splat preview renderer.
import os,trimesh,numpy as np
GLB=os.environ.get('A1_GLB',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','A1_V10_Cosmetic.glb'))
from PIL import Image
def load():
    s=trimesh.load(GLB)
    out={}
    for n,g in s.geometry.items():
        v=g.vertices[:,[0,2,1]]*np.array([1,-1,1])/1000.0  # mm Y-up -> m Z-up (x fwd, y left)
        out[n]=trimesh.Trimesh(v,g.faces,process=False)
    return out
def render(meshes,cols,R,W=900,H=600,samples=3):
    # sample points on surfaces
    P=[];N=[];C=[]
    for m,c in zip(meshes,cols):
        n=max(20000,int(m.area*400000))
        pts,fi=trimesh.sample.sample_surface_even(m,n) if False else trimesh.sample.sample_surface(m,n)
        P.append(pts);N.append(m.face_normals[fi]);C.append(np.tile(c,(len(pts),1)))
    P=np.vstack(P)@R.T;N=np.vstack(N)@R.T;C=np.vstack(C)
    light=np.array([0.3,0.5,0.8]);light/=np.linalg.norm(light)
    sh=0.35+0.65*np.abs(N@light)
    x,y=P[:,0],P[:,1];z=P[:,2]
    sc=min(W/(np.ptp(x)*1.05),H/(np.ptp(y)*1.1))
    u=((x-x.mean())*sc+W/2).astype(int);v=(H/2-(y-y.mean())*sc).astype(int)
    img=np.full((H,W,3),255,np.uint8);zb=np.full((H,W),-1e9)
    order=np.argsort(z)
    for d in [(0,0),(1,0),(0,1),(1,1)]:
        uu=np.clip(u+d[0],0,W-1);vv=np.clip(v+d[1],0,H-1)
        for i in order[::1]: pass
        break
    idx=order
    uu=np.clip(u[idx],0,W-2);vv=np.clip(v[idx],0,H-2)
    col=(C[idx]*sh[idx,None]*255).clip(0,255).astype(np.uint8)
    for dx in (0,1):
        for dy in (0,1):
            img[vv+dy,uu+dx]=col  # later (nearer) overwrite
    return Image.fromarray(img)
def rot(az,el):
    a,e=np.radians(az),np.radians(el)
    Rz=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
    # camera: x right, y up, z toward viewer
    Rx=np.array([[1,0,0],[0,np.cos(e),-np.sin(e)],[0,np.sin(e),np.cos(e)]])
    base=np.array([[0,1,0],[0,0,1],[1,0,0]])  # world y->right? set later
    return Rx@base@Rz
