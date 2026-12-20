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
pairs=[((490,-560,357),(50,195)),((810,-560,357),(365,227)),((490,-560,195),(50,387)),((810,-560,195),(365,385)),
       ((868,-96,208),(805,383)),((868,250,208),(1615,375)),((572,-545,0),(65,685)),((572,-545,152),(65,515))]
def res(c, use=None):
    out=[]
    for i,(Pw,s) in enumerate(pairs):
        if use is not None and i not in use: continue
        out.extend(proj(c,Pw)-np.array(s))
    return np.array(out)
c0=[-80,-120,200,-6,-3,75]
for use,name in [(None,'all'),([0,1,2,3,4,5],'no cabinet')]:
    r=least_squares(lambda c: res(c,use), c0)
    c=r.x
    print(name,'cam',np.round(c,1),'rms',round(float(np.sqrt(np.mean(res(c,use)**2))),1))
    for Pw,s in pairs:
        print('   ',Pw,'->',np.round(proj(c,Pw)),'target',s)
print('v7 cam check lamp1', proj(c0,(868,-96,208)))
print('---- bounded ----')
lb=[-500,-450,120,-15,-10,60]; ub=[150,250,320,15,6,100]
for use,name in [(None,'all'),([0,1,2,3,4,5],'no cabinet'),([0,1,2,3,4],'window+lamp1')]:
    best=None
    for x0 in [-300,-80,50]:
        for yw in [-8,0,6]:
            r=least_squares(lambda c: res(c,use), [x0,-120,200,yw,-3,75], bounds=(lb,ub))
            if best is None or r.cost<best.cost: best=r
    c=best.x
    print(name,'cam',np.round(c,1),'rms',round(float(np.sqrt(np.mean(res(c,use)**2))),1))
    for Pw,s in pairs:
        print('   ',Pw,'->',np.round(proj(c,Pw)),'target',s)
