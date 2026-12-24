"""Browser-side G1 playback. Use trusted local motion files only."""
import argparse,pickle,json,gzip,hashlib
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

args = argparse.ArgumentParser()
args.add_argument("--motion", default=str(ROOT / "retargeting_data/g1/boxing.pkl"))
args.add_argument("--port", type=int, default=8080)
opt = args.parse_args()
with open(opt.motion, "rb") as f:
    motion = pickle.load(f)
q = np.column_stack((motion["root_pos"], motion["root_rot"][:,[3,0,1,2]], motion["dof_pos"]))
model_path=ROOT / "assets/unitree_g1/g1_mocap_29dof.xml"
model = mj.MjModel.from_xml_path(str(model_path))
assert q.shape[1] == model.nq and np.isfinite(q).all()
data = mj.MjData(model)
lib = Path(__file__).resolve().parent / 'static'
ids=np.where((model.geom_group==1)&(model.geom_type==mj.mjtGeom.mjGEOM_MESH))[0]
from scipy.spatial.transform import Rotation
assert np.allclose(model.jnt_pos,0) and np.all(model.jnt_type[1:]==3)
buf=bytearray()
meshes=[]
for g in ids:
    m=model.geom_dataid[g]
    v,f=model.mesh_vertadr[m],model.mesh_faceadr[m]
    nv,nf=model.mesh_vertnum[m],model.mesh_facenum[m]
    r=Rotation.from_quat(np.roll(model.geom_quat[g],-1))
    verts=r.apply(model.mesh_vert[v:v+nv])+model.geom_pos[g]
    meshes.append([int(nv),int(nf),model.geom_rgba[g,:3].tolist(),int(model.geom_bodyid[g])])
    buf.extend(verts.astype('<f4').tobytes())
    buf.extend(model.mesh_face[f:f+nf].astype('<u4').tobytes())
bodies=[]
for i in range(model.nbody):
    j=int(model.body_jntadr[i])
    b=dict(name=model.body(i).name,parent=int(model.body_parentid[i]),pos=model.body_pos[i].tolist(),
           quat=np.roll(model.body_quat[i],-1).tolist())
    if j>0:
        b.update(joint=model.joint(j).name,index=int(model.jnt_qposadr[j]),axis=model.jnt_axis[j].tolist(),
                 limits=model.jnt_range[j].tolist(),ref=float(model.qpos0[model.jnt_qposadr[j]]))
    bodies.append(b)
checks=[]
for k in sorted(set([0,len(q)//2,len(q)-1])):
    data.qpos[:]=q[k]
    mj.mj_forward(model,data)
    checks.append(dict(k=k,pos=data.xpos.tolist(),mat=data.xmat.tolist()))
meta=dict(model=model.names.split(bytes(1),1)[0].decode(),xml=model_path.name,
          robot=model_path.parent.name.replace('_',' ').title(),dof=model.njnt-1,
          feet=[model.body(side+'_ankle_roll_link').id for side in ('left','right')],
          meshes=meshes,bodies=bodies,checks=checks,count=len(q),fps=float(motion['fps']),
          name=Path(opt.motion).stem,version=mj.__version__,dt=model.opt.timestep,
          gravity=model.opt.gravity.tolist(),nu=model.nu)
files={}
versions={}
def add(path,mime,content):
    versions[path]=hashlib.sha256(content).hexdigest()[:20]
    files[path]=(mime,gzip.compress(content,compresslevel=4))
add('/model','application/octet-stream',buf)
add('/poses','application/octet-stream',q.astype('<f4').tobytes())
add('/meta','application/json',json.dumps(meta).encode())
for js in ('three.module.min.js','OrbitControls.js'):
    add('/'+js,'application/javascript',(lib/js).read_bytes())
class Handler(BaseHTTPRequestHandler):
    timeout=10
    def do_GET(self):
        key,_,query=self.path.partition('?')
        cache='no-store'
        if key=='/xml':
            mime,b='application/xml',gzip.compress(model_path.read_bytes())
        elif key=='/':
            page=Path(__file__).with_name('g1_viewer.html').read_text()
            for path,version in versions.items():
                page=page.replace(path+'?v=AUTO',path+'?v='+version)
            mime,b='text/html; charset=utf-8',gzip.compress(page.encode())
        elif key in files:
            if query.startswith('v='):
                if query != 'v='+versions[key]:
                    return self.send_error(409,'Viewer changed, reload page')
                cache='private, max-age=31536000, immutable'
            mime,b=files[key]
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Encoding','gzip')
        self.send_header('Cache-Control',cache)
        self.send_header('Content-Length',str(len(b)))
        self.end_headers()
        self.wfile.write(b)
import errno
try:
    server = ThreadingHTTPServer(('127.0.0.1',opt.port),Handler)
except OSError as exc:
    if exc.errno != errno.EADDRINUSE:
        raise
    raise SystemExit(f"端口 {opt.port} 已被占用。若查看器已启动，请直接打开 http://127.0.0.1:{opt.port}/ 。另开实例可指定 --port {opt.port+1}。") from None
with server:
    print(f"打开 http://127.0.0.1:{server.server_port}/ ，按 Ctrl+C 停止服务。", flush=True)
    print('Ready',opt.port,len(ids),len(q),sum(len(x[1]) for x in files.values()),flush=True)
    server.serve_forever()
