"""Run the bundled Xsens example on a server without a display."""
import argparse
import pickle
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]

from general_motion_retargeting import GeneralMotionRetargeting
from general_motion_retargeting.utils.xsens import load_xsens_file

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--end", type=int, default=None)
    parser.add_argument("--save_path", type=Path, default=ROOT / "retargeting_data/g1/boxing.pkl")
    args = parser.parse_args()
    args.bvh_file = str(ROOT / "assets/xsens_bvh_test/251021_04_boxing_120Hz_cm_3DsMax.bvh")
    args.scale, args.start, args.reset_to_zero, args.bvh_format = 0.01, None, True, "3DSM"
    frames, height, dt = load_xsens_file(args)
    solver = GeneralMotionRetargeting(src_human="bvh_xsens", tgt_robot="unitree_g1",
                                      actual_human_height=height, verbose=False)
    q = np.stack([solver.retarget(frame).copy() for frame in frames])
    if q.shape[1] != 36 or not np.isfinite(q).all():
        raise ValueError("Invalid G1 trajectory")
    motion = dict(root_pos=q[:, :3], root_rot=q[:, [4,5,6,3]], dof_pos=q[:, 7:],
                  fps=round(1/dt), local_body_pos=None, link_body_list=None)
    args.save_path.parent.mkdir(parents=True, exist_ok=True)
    with args.save_path.open("wb") as f:
        pickle.dump(motion, f)
    print(args.save_path, q.shape, motion["fps"], "fps")

if __name__ == "__main__":
    main()
