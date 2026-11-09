#!/usr/bin/env bash
# One-time setup on a fresh EC2 GPU instance (g5.xlarge / g5.2xlarge, Deep Learning Base AMI with an NVIDIA driver,
# Ubuntu). Builds the same environment as the kev-finetune skill's Modal image: Kev at KEV_REF, kev[serve], the Gated
# DeltaNet kernels (flash-linear-attention 0.5.2) and triton >= 3.7.1.
#
#   bash finetune/ec2_setup.sh            # then: PY=~/kev/.venv/bin/python
set -euo pipefail
KEV_REF=${KEV_REF:-fc4a17e194bca35a48c57211392ec49ea54a94ac}   # the commit kev_modal.py pins (kev/ is identical at 2074cc4)
KEV_ROOT=${KEV_ROOT:-$HOME/kev}

nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
command -v uv >/dev/null || { curl -LsSf https://astral.sh/uv/install.sh | sh; export PATH="$HOME/.local/bin:$PATH"; }
[ -d "$KEV_ROOT/.git" ] || git clone https://github.com/jaredpalmer/kev.git "$KEV_ROOT"
git -C "$KEV_ROOT" checkout --quiet "$KEV_REF"

cd "$KEV_ROOT"
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -e ".[serve]"
uv pip install --python .venv/bin/python "flash-linear-attention==0.5.2" "triton==3.7.1"   # 3.9 breaks fla 0.5.2 (autotune key BT)

.venv/bin/python - <<'EOF'
import torch, kev, fla
print("torch", torch.__version__, "cuda", torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else "")
print("bf16", torch.cuda.is_bf16_supported(), "fla", fla.__version__)
EOF
echo "ok: PY=$KEV_ROOT/.venv/bin/python"
