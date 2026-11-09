#!/usr/bin/env bash
# Extra 0.8B runs after the first queue (text + chat). Each starts only if it should end before ~21:00 PST (05:00 UTC).
cd ~/lol
while [ ! -f runs/kev/QUEUE-DONE ]; do sleep 60; done
deadline() { local h=$1; local now=$(date -u +%s); local d=$(date -u -d "$(date -u +%Y-%m-%d) $h" +%s); [ "$(date -u +%H)" -ge 12 ] && d=$((d+86400)); [ "$now" -lt "$d" ]; }
if deadline 04:00; then RUN=lol-text-08b-s1 EXTRA="--seed 1" bash finetune/ec2_run.sh text 0.8b; else echo "skip seed 1: too late" >> runs/kev/queue2.log; fi
if deadline 03:30; then RUN=lol-text-08b-e2 EXTRA="--epochs 2" bash finetune/ec2_run.sh text 0.8b; else echo "skip epochs 2: too late" >> runs/kev/queue2.log; fi
if deadline 05:15; then RUN=lol-chat-08b-s1 EXTRA="--seed 1" bash finetune/ec2_run.sh chat 0.8b; else echo "skip chat seed 1: too late" >> runs/kev/queue2.log; fi
echo ALL-DONE > runs/kev/QUEUE2-DONE
