"""Generate a kinematic G1 squat preview, with fixed feet. No control policy."""
from pathlib import Path
import pickle
import mujoco as mj
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
root=Path(__file__).resolve().parents[1]
model=mj.MjModel.from_xml_path(str(root/'assets/unitree_g1/g1_mocap_29dof.xml'))
d=mj.MjData(model)
def set_angle(name,value):
    d.joint(name+'_joint').qpos[0]=value
feet=[model.body(s+'_ankle_roll_link').id for s in ('left','right')]
mj.mj_forward(model,d)
ground=[]
for g in range(model.ngeom):
    if model.geom_bodyid[g] in feet and model.geom_group[g]==1:
        m=model.geom_dataid[g]
        v=model.mesh_vertadr[m]
        ground.append(d.geom_xpos[g,2]+min(model.mesh_vert[v:v+model.mesh_vertnum[m]]@d.geom_xmat[g,6:]))
d.qpos[2]-=min(ground)
mj.mj_kinematics(model,d)
p=d.xpos[feet].copy()
r=d.xmat[feet].reshape(2,3,3).copy()
base=d.qpos.copy()
def residual(x):
    d.qpos[7:19]=x
    mj.mj_kinematics(model,d)
    rot=d.xmat[feet].reshape(2,3,3)@r.transpose(0,2,1)
    return np.r_[(d.xpos[feet]-p).ravel(),Rotation.from_matrix(rot).as_rotvec().ravel()]
x=np.array([-.15,0,0,.25,-.10,0]*2)
frames=[]
for t in np.arange(121)/120:
    u=.5-.5*np.cos(np.pi*t)
    d.qpos[:3]=base[:3]+[-.105*u,0,-.012-.165*u]
    fit=least_squares(residual,x,bounds=model.jnt_range[1:13].T,gtol=1e-10)
    x=fit.x
    assert max(abs(residual(x)))<1e-5
    set_angle('waist_pitch',.26*u)
    for side,sign in [('left',1),('right',-1)]:
        set_angle(side+'_shoulder_pitch',-.12-1.49*u)
        set_angle(side+'_shoulder_roll',sign*.16)
        set_angle(side+'_elbow',1.34-.18*u)
    frames.append(d.qpos.copy())
q=np.array(frames+frames[-2:0:-1])
assert np.isfinite(q).all() and (q[:,7:]>=model.jnt_range[1:,0]).all() and (q[:,7:]<=model.jnt_range[1:,1]).all()
out=root/'retargeting_data/g1/squat.pkl'
out.parent.mkdir(exist_ok=True,parents=True)
with out.open('wb') as f:
    pickle.dump(dict(fps=60,root_pos=q[:,:3],root_rot=q[:,[4,5,6,3]],dof_pos=q[:,7:],local_body_pos=None,link_body_list=None),f)
print(out,q.shape)
