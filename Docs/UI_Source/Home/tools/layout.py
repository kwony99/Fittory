import numpy as np, math, json, sys
W,H=1672.,941.
def basis(cam):
    x,y,z,yaw,pitch,fov=cam
    p,yw=math.radians(pitch),math.radians(yaw)
    f=np.array([math.cos(p)*math.cos(yw),math.cos(p)*math.sin(yw),math.sin(p)])
    r=np.array([-math.sin(yw),math.cos(yw),0.])
    u=np.array([-math.sin(p)*math.cos(yw),-math.sin(p)*math.sin(yw),math.cos(p)])
    th=math.tan(math.radians(fov/2)); tv=th*H/W
    return np.array([x,y,z],float),f,r,u,th,tv
def proj(cam,P):
    C,f,r,u,th,tv=basis(cam); d=np.array(P,float)-C
    fw,rr,uu=d@f,d@r,d@u
    return np.array([W/2*(1+rr/fw/th), H/2*(1-uu/fw/tv)])
def ray(cam,px,py):
    C,f,r,u,th,tv=basis(cam)
    return C, f + r*(2*px/W-1)*th + u*(1-2*py/H)*tv
def floor_pt(cam,px,py,z=0.0):
    C,d=ray(cam,px,py); t=(z-C[2])/d[2]; return C+d*t
def solve(cam, ring=(452,818), ring_w=715, ring_h=80, feet=(495,800), top=115, back=45, turn=20, cab=(65,685), cab_top=515):
    C,f,r,u,th,tv=basis(cam)
    out={}
    rc=floor_pt(cam,*ring)
    fh=np.array([f[0],f[1],0]); fh/=np.linalg.norm(fh); rh=np.array([-fh[1],fh[0],0])
    # inner ring radius in Y (width): find R so that proj(rc +- R*rh) spans ring_w px
    lo,hi=10,2000
    for _ in range(60):
        R=(lo+hi)/2; w=proj(cam,rc+R*rh)[0]-proj(cam,rc-R*rh)[0]
        lo,hi=(R,hi) if w<ring_w else (lo,R)
    Rw=R
    lo,hi=5,300
    for _ in range(60):
        R=(lo+hi)/2; h=proj(cam,rc-R*fh)[1]-proj(cam,rc+R*fh)[1]
        lo,hi=(R,hi) if h<ring_h else (lo,R)
    Rd=R
    k=640/2048*100   # inner ring radius (cm) at scale 1 (plane 100cm, texture 2048, r=640)
    out['mark']=(round(rc[0],1),round(rc[1],1)); out['mark_sx']=round(Rd/k,3); out['mark_sy']=round(Rw/k,3)
    out['mark_yaw']=round(cam[3],2)
    b=floor_pt(cam,*feet)+fh*back
    d=C[:2]-b[:2]; d/=np.linalg.norm(d)
    psi=math.degrees(math.atan2(-d[0],d[1]))-turn
    lo,hi=0.5,6
    for _ in range(60):
        s=(lo+hi)/2; ty=proj(cam,b+np.array([0,0,176*s]))[1]
        lo,hi=(s,hi) if ty>top else (lo,s)
    out['bunny']=(round(b[0],1),round(b[1],1),0.0); out['bunny_yaw']=round(psi,1); out['bunny_s']=round(s,3)
    cf=floor_pt(cam,*cab)
    lo,hi=0.1,3
    for _ in range(60):
        s=(lo+hi)/2; ty=proj(cam,cf+np.array([0,0,190*s]))[1]
        lo,hi=(s,hi) if ty>cab_top else (lo,s)
    out['cab_front']=(round(cf[0],1),round(cf[1],1)); out['cab_s']=round(s,3)
    out['cab_x']=round(cf[0]+35*s,1); out['cab_y']=round(cf[1],1)
    return out
if __name__=='__main__':
    for cam in [[-120,60,215,-10,-4,80],[-120,60,215,-10,-5,80],[-160,0,215,-8,-4.5,78]]:
        o=solve(cam); print(cam); print('  ',o)
        print('   bunny feet->',np.round(proj(cam,o['bunny'])),' ring->',np.round(proj(cam,(o['mark'][0],o['mark'][1],0))))
