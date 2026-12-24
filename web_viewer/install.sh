#!/usr/bin/env bash
# Linux x86_64, NVIDIA CUDA 12.4-compatible driver for GPU acceleration.
set -euo pipefail
cd "$(dirname "$0")/.."
for file in three.module.min.js OrbitControls.js LICENSE; do
    if [[ ! -s web_viewer/static/$file ]]; then
        echo "Missing web_viewer/static/$file. Restore the complete web_viewer folder." >&2
        exit 1
    fi
done
export UV_HTTP_TIMEOUT="${UV_HTTP_TIMEOUT:-600}"
export UV_DEFAULT_INDEX="${UV_DEFAULT_INDEX:-https://pypi.tuna.tsinghua.edu.cn/simple}"
export PATH="$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null; then
    bootstrap="$(mktemp -d)"
    trap 'rm -rf -- "$bootstrap"' EXIT
    python3 -m pip install --index-url "$UV_DEFAULT_INDEX" --target "$bootstrap" --no-deps uv
    export PATH="$bootstrap/bin:$PATH"
fi
if [[ ! -x .venv/bin/python ]]; then
    uv venv --python 3.10 .venv
fi
py="$PWD/.venv/bin/python"
"$py" -c 'import sys; assert (3,10)<=sys.version_info[:2]<=(3,12), "Use Python 3.10-3.12 for this setup"'
# Use PyPI smplx to avoid fetching the Git dependency from GitHub.
uv pip install --python "$py" torch==2.6.0 daqp mink==1.3.0 mujoco==3.17.0 \
    loop_rate_limiters numpy scipy 'qpsolvers[proxqp]' rich tqdm opencv-python \
    natsort psutil protobuf 'redis[hiredis]' 'imageio[ffmpeg]' smplx==0.1.28
uv pip install --python "$py" -e . --no-deps
"$py" -c 'import general_motion_retargeting, torch, mujoco; print("MuJoCo",mujoco.__version__,"PyTorch",torch.__version__,"GPU",torch.cuda.is_available())'
if [[ ! -e retargeting_data/g1/boxing.pkl ]]; then
    "$py" web_viewer/boxing_headless.py
fi
echo "Ready. Run: .venv/bin/python web_viewer/web_viewer.py"

