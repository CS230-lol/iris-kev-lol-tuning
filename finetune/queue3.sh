#!/usr/bin/env bash
# Overnight queue (11/25): (a) Kev-4B, chat input, 2 epochs; (b) Kev-0.8B, text input, 2,042 optimizer steps
# (= chat 2 epochs, so text vs chat is compared at equal steps). Each runs even if the other fails. Then paired
# comparisons against the 0.8B runs already scored (their result.json + rows.json are uploaded), and the instance
# shuts down (Shutdown behavior must be Stop). Run in tmux from ~/lol:
#   tmux new -d -s kev 'bash finetune/queue3.sh'
#   ORDER=ba ... to run (b) first; B4/A4 set the 4B batch / accumulation (effective batch stays 8)
cd ~/lol || exit 1
mkdir -p runs/kev/logs
Q=runs/kev/logs/queue3-$(date +%Y%m%d-%H%M).log
say() { echo "### $(date '+%F %T') $*" | tee -a "$Q"; }
PY=${PY:-$HOME/kev/.venv/bin/python}
B4=${B4:-2}; A4=${A4:-4}
run_a() { RUN=lol-chat-4b-e2 EXTRA="--epochs 2 --batch $B4 --accum $A4 --checkpointing 1" bash finetune/ec2_run.sh chat 4b; }
run_b() { RUN=lol-text-08b-st2042 EXTRA="--epochs 3 --max-steps 2042" bash finetune/ec2_run.sh text 0.8b; }
for x in $(echo "${ORDER:-ab}" | fold -w1); do
  say "start ($x)"; run_$x; say "end ($x) exit $?"
done
cmp() { [ -f "runs/kev/$1/result.json" ] && [ -f "runs/kev/$2/result.json" ] && { echo "== $1 vs $2"; "$PY" finetune/kev_ec2.py compare --a "$1" --b "$2"; } >> "$Q" 2>&1; }
for g in test test-ctx; do
  cmp lol-chat-4b-e2-$g lol-chat-08b-e2-$g
  cmp lol-text-08b-st2042-$g lol-text-08b-e2-$g
  cmp lol-chat-08b-e2-$g lol-text-08b-st2042-$g
done
say "QUEUE3 done; shutting down"
echo done > runs/kev/QUEUE3-DONE
sync; sleep 60; sudo shutdown -h now
