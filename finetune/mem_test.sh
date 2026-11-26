#!/usr/bin/env bash
# ~10-min check that Kev-4B trains on this GPU: 40 optimizer steps on the real chat train set + replay, tiny eval
# sets, no baseline or forgetting check. Prints peak GPU memory and seconds per record.
#   B4=2 A4=4 bash finetune/mem_test.sh
cd ~/lol || exit 1
PY=${PY:-$HOME/kev/.venv/bin/python}
B4=${B4:-2}; A4=${A4:-4}
D=data/kev/mem4b; mkdir -p $D
cp data/kev/lol-chat/train.jsonl $D/
head -20 data/kev/lol-chat/calibration.jsonl > $D/calibration.jsonl
head -20 data/kev/lol-chat/development.jsonl > $D/development.jsonl
NAME=mem4b-b${B4}a${A4}-$(date +%H%M)
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -lms 1000 > runs/kev/logs/$NAME.gpu &
SMI=$!
"$PY" finetune/kev_ec2.py train --data $D --name $NAME --init-from jaredpalmer/kev-4b \
  --batch $B4 --accum $A4 --checkpointing 1 --max-steps 40 --no-baseline --regression 0 2>&1 | tee runs/kev/logs/$NAME.log
kill $SMI
echo "peak GPU MiB: $(sort -n runs/kev/logs/$NAME.gpu | tail -1) of $(nvidia-smi --query-gpu=memory.total --format=csv,noheader)"
grep -E "s/rec|step " runs/kev/logs/$NAME.log | tail -3
