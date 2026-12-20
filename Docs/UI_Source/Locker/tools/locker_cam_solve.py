# locker_cam_solve.py - where to put the locker camera HomeCamLocker (2026-11-20, HANDOFF 16)
# Same projection as Docs/UI_Source/Home/tools/camfit.py: the bunny (Home_Bunny at (408.6, -220.2, 0), scale 2.127 -> 362 cm with ears)
# should stand at mockup x 672 with feet at y 862 and ear tips at y 146 (1672x941), seen from 152 deg around it.
# Picked: fov 55, angle 152 -> camera (-312.0, 163.0, 197.9), pitch 0, yaw -22.2; bunny yaw in the locker 52 (LockerYaw).
# Check the candidates in Unreal with claude_tools/locker_cam_preview.py
import numpy as np, math
from scipy.optimize import least_squares
W,H=1672.,941.
def proj(cam, P):
    x,y,z,yaw,pitch,fov=cam
    p,yw=math.radians(pitch),math.radians(yaw)
    f=np.array([math.cos(p)*math.cos(yw),math.cos(p)*math.sin(yw),math.sin(p)])
    r=np.array([-math.sin(yw),math.cos(yw),0.])
    u=np.array([-math.sin(p)*math.cos(yw),-math.sin(p)*math.sin(yw),math.cos(p)])
    th=math.tan(math.radians(fov/2)); tv=th*H/W
    d=np.array(P,float)-np.array([x,y,z])
    fw,rr,uu=d@f,d@r,d@u
    return np.array([W/2*(1+rr/fw/th), H/2*(1-uu/fw/tv)])
B=np.array([408.6,-220.2,0.])
X=672.
pairs=[(B,(X,862)),(B+[0,0,181],(X,504)),(B+[0,0,362],(X,146))]
for fov in [50,55]:
    for ang in [148,152,156]:
        def res(c):
            cam=list(c)+[fov]; out=[]
            for Pw,s in pairs: out.extend(proj(cam,Pw)-np.array(s))
            d=np.array(c[:2])-B[:2]; a=math.degrees(math.atan2(d[1],d[0])); out.append((a-ang)*3)
            return np.array(out)
        r=least_squares(res,[-150,60,200,-15,-3]); c=r.x; d=np.linalg.norm(np.array(c[:2])-B[:2])
        print('fov',fov,'ang',ang,'cam',np.round(c,1),'dist',round(d))
