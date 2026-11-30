# Kev × League of Legends chat: fine-tuning on LLM toxicity labels

Fine-tunes [Kev](https://github.com/jaredpalmer/kev) (an open decision model that answers typed questions with
calibrated probabilities) on League of Legends in-game chat labelled by an LLM committee, and compares message-only
input with message + game context (rosters, speaker, earlier chat). CS230 project, Iris's part (LoL dataset).

| What | Where |
| --- | --- |
| Code, logs, metrics, error review | this repo (~2 MB) |
| Labels, games, Kev records, per-question test predictions | [datasets/CS230-lol/kev-lol-toxicity](https://huggingface.co/datasets/CS230-lol/kev-lol-toxicity) (private) |
| Fine-tuned 0.8B models (best at the root, the other 5 runs in `variants/`) | [CS230-lol/kev-0.8b-lol-toxicity](https://huggingface.co/CS230-lol/kev-0.8b-lol-toxicity) (private) |
| Fine-tuned Kev-4B (best overall) | [CS230-lol/kev-4b-lol-toxicity](https://huggingface.co/CS230-lol/kev-4b-lol-toxicity) (private) |
| Labelling pipeline (rubric, LLM calls, voting, adjudication) | [CS230-lol/lol-toxicity-review](https://github.com/CS230-lol/lol-toxicity-review) |
| Source match data | `datasets/CS230-lol/lol-replay-events` (private, revision `5bc1042`) |

## Data

- **lol-train**: 1,000 games, 8,944 utterances (a player's lines within 60 s merged, as in CONDA). Split by game
  70 / 15 / 15 into train / calibration / development (seed 230). Temperature is fitted on calibration only.
- **lol-test**: 300 different games, 2,729 utterances. Never trained or calibrated on.
- Labels: two LLMs (GPT-6 and Claude Sonnet 5.5) label every utterance; disagreements go to a third (GPT-6). 23% of
  test utterances needed adjudication. Two golds on lol-test: **chat-only meaning** (main; the model sees only chat)
  and **game-aware meaning** (labelers also saw kills, objectives and pings).
- Two inputs: **text** = the message; **chat** = both teams' champions and roles, speaker, channel, 6 earlier chat
  lines, message. Text train merges identical messages into soft-target records (6,168 -> 4,347).

Five questions per utterance, one forward pass (wording in [`finetune/workload.json`](finetune/workload.json)):

| id | type | options |
|---|---|---|
| `toxic` | noul | true / false (= class E or I); shared with the other datasets for transfer |
| `conda_class` | choice | E / I / A / O, CONDA conventions |
| `severity` | score | 0-3 |
| `target` | choice | teammate / enemy / everyone / self / none |
| `category` | choice | slur / threat / sexual_crude / flame_teammate / insult / taunt / other / none |

## Results (lol-test, chat-only gold)

Calibrated; accuracy and macro-F1 averaged over the 5 questions; toxic F1 = F1 of `toxic = true`.

| Model | Accuracy | Macro-F1 | Brier | ECE | Toxic F1 |
| --- | --- | --- | --- | --- | --- |
| kev-0.8b (base), text input | 0.512 | 0.281 | 0.605 | 0.026 | 0.317 |
| kev-0.8b (base), chat input | 0.413 | 0.272 | 0.655 | 0.082 | 0.474 |
| text, 1 epoch | 0.729 | 0.470 | 0.361 | 0.030 | 0.564 |
| text, 1 epoch, seed 1 | 0.728 | 0.464 | 0.363 | 0.030 | 0.593 |
| text, 2 epochs | 0.768 | 0.532 | 0.320 | 0.025 | 0.667 |
| text, 2,042 steps (= chat 2 epochs) | 0.779 | 0.547 | 0.309 | 0.029 | 0.685 |
| chat, 1 epoch | 0.771 | 0.511 | 0.311 | 0.024 | 0.664 |
| chat, 2 epochs | 0.794 | 0.556 | 0.285 | 0.019 | 0.733 |
| kev-4b (base), chat input | 0.620 | 0.459 | 0.492 | 0.025 | 0.550 |
| **kev-4b, chat, 2 epochs** | **0.849** | **0.697** | **0.220** | **0.018** | **0.794** |

Fine-tuned rows are Kev-0.8B unless they say 4B.

Paired bootstrap (resampling test utterances), accuracy difference with 95% CI:

| Comparison | chat-only gold | game-aware gold |
| --- | --- | --- |
| text 1 epoch vs base | +0.218 [+0.209, +0.228] | +0.204 [+0.195, +0.213] |
| chat 2 epochs vs base | +0.381 [+0.367, +0.394] | +0.360 [+0.346, +0.374] |
| seed 1 vs seed 0 (text, 1 epoch) | -0.002 [-0.006, +0.003] | -0.000 [-0.005, +0.004] |
| 2 epochs vs 1 (text) | +0.038 [+0.031, +0.046] | +0.037 [+0.029, +0.045] |
| chat vs text, 2 epochs | +0.026 [+0.017, +0.036] | +0.032 [+0.022, +0.041] |
| text 2,042 steps vs text 2 epochs | +0.012 [+0.008, +0.015] | +0.011 [+0.007, +0.014] |
| chat vs text, equal steps (2,042) | +0.015 [+0.005, +0.024] | +0.021 [+0.012, +0.031] |
| 4B chat 2 epochs vs 4B base | +0.229 [+0.215, +0.242] | +0.223 [+0.210, +0.236] |
| 4B vs 0.8B, chat 2 epochs | +0.054 [+0.042, +0.067] | +0.063 [+0.053, +0.074] |

Full tables (game-aware gold, per question, macro-F1 and toxic F1 CIs, training runs):
[`results/RESULTS.md`](results/RESULTS.md).

- Fine-tuning helps every question; severity and target go from about 0.28 to 0.80 and 0.30 to 0.78.
- Kev as released does worse with the longer chat input (target 0.04): it has not learned which line to judge.
- Seed noise is about 0.2 points of accuracy; toxic F1 moves more (3 points) because many toxic probabilities sit near 0.5.
- One epoch is undertrained.
- Context helps, but less than the first comparison suggested. Chat beats text by 2.6 points at 2 epochs, but chat also
  takes about 30% more optimizer steps (2,042 vs 1,588). Retraining text to the same 2,042 steps gains 1.2 points, and
  chat still wins by 1.5 points (2.1 on the game-aware gold). Toxic F1 gains 4.8 points; macro-F1 does not change
  significantly (+0.008 [-0.006, +0.021]).
- Size helps most: Kev-4B fine-tuned on chat reaches 0.849, 5.4 points above the 0.8B model (6.3 on the game-aware
  gold). Macro-F1 gains 14 points, mostly on the rare options of target and category. The released 4B already does
  better than the released 0.8B on chat input (0.620 vs 0.413).
- No forgetting: 417 public decision-v7 records stay at about 0.81 for every 0.8B run (0.862 -> 0.858 for 4B).
- Fine-tuned models lose about 2-3 points on the game-aware gold: some meanings need game events the model does not see.

### What the errors are

[`results/ERROR_REVIEW.md`](results/ERROR_REVIEW.md) reads the 200 most confident wrong answers (86 utterances) of
the best model. Accuracy is 0.86 where the two labelers agreed and 0.54 where they needed adjudication, and 70% of the
confident errors fall on adjudicated utterances. Of the 86: Kev wrong 57, ambiguous 26, label wrong 3. Kev misses mild
sarcasm and taunts ("gottem", "ty for kda"), Chinese gamer slang ("sb", "x9"), a slur split across two lines, rare
options (A, sexual_crude), and sometimes answers the 5 questions inconsistently. The review was done by an LLM
(Claude) and still needs a human check.

**Caveat:** all scores above measure agreement with LLM labels, not people. A human check
([`results/HUMAN_CHECK.md`](results/HUMAN_CHECK.md)): Iris labelled 200 test utterances (100 where the two LLMs agreed,
100 adjudicated) blind to all labels. She agrees with the LLM gold on 0.920 of `toxic` (kappa 0.84) and 0.885 of E/I/A/O
(kappa 0.81). Kev-4B agrees with her on `toxic` about as well as with the LLMs (0.845 vs 0.835; adjudicated 0.79 vs
0.75), so the LLM-label scores do not overstate agreement with this annotator. One annotator, so no human-human
agreement yet.

## Setup

One NVIDIA A10G 24 GB: AWS **g5.2xlarge, us-east-2**, Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 22.04),
150 GB gp3. Peak GPU memory 8.1 GB for 0.8B; 4B needs batch 1 x accum 8 (same effective batch 8; 2 x 4 peaked at
20.0 of 22.5 GiB) and about 19.5 GB. Python 3.13, torch 2.8.0+cu128, transformers 5.22.2, flash-linear-attention 0.5.2,
**triton 3.7.1** (3.9 breaks fla 0.5.2), Kev at commit `fc4a17e`.

Training (`kev.train --init_from jaredpalmer/kev-0.8b`, same recipe as the `kev-finetune` skill): LoRA r=16, alpha 32,
dropout 0.05 on attention and MLP projections, plus the pointer head; lr 2e-5, batch 4 x accum 2, bf16, gradient
checkpointing, 2,000 decision-v7 replay records. Speed: about 0.2 s per record (text) and 0.3 s (chat) to train,
0.1 s to evaluate. Run times: text 1 epoch 38 min, chat 2 epochs 2 h; all 5 runs plus evaluation about 9 h of instance
time (about $11 on-demand). Kev-4B: about 1.06 s per record, 8 h 10 min for the 2-epoch training run (with its own dev and forgetting checks), 4 h to score lol-test
(fine-tuned and base, both golds). The 4B and 2,042-step runs used transformers 5.24.1.

## Layout

```
finetune/workload.json      the 5 questions (wording, options, label source)
finetune/convert_lol.py     labels/conda/<set>/final.csv + data/conda/<set>/games.json -> data/kev/lol-{text,chat}/
finetune/kev_ec2.py         validate / train / evaluate / compare on one CUDA box (port of the skill's kev_modal.py)
finetune/ec2_setup.sh       one-time environment on the instance
finetune/ec2_run.sh         one variant x size: train, score lol-test (both golds) vs base, paired bootstrap, log
finetune/queue2.sh          the extra runs (seed 1, 2 epochs) as queued
finetune/queue3.sh          equal-steps text run and Kev-4B, then comparisons and instance stop
finetune/mem_test.sh        40-step memory test for 4B
human_check/                blind 200-utterance human labelling sample, guide and scorer
finetune/report_metrics.py  results/RESULTS.md from the saved predictions (no GPU)
results/                    RESULTS.md, ERROR_REVIEW.md
runs/kev/<run>/             training: result.json, config.json, training_{config,metrics}.json, train.log, errors.jsonl
runs/kev/<run>-test{,-ctx}/ lol-test scores: result.json, errors.jsonl
runs/kev/logs/              full logs of each run
```

## Reproduce

```bash
# data (or rebuild data/kev with convert_lol.py from labels/ and data/conda/)
hf download CS230-lol/kev-lol-toxicity --repo-type dataset --local-dir .
python3 -I finetune/convert_lol.py --variant chat        # optional, rebuilds data/kev/lol-chat

# on the GPU box
rsync -avR finetune data/kev ubuntu@<ip>:lol/
ssh ubuntu@<ip>
cd lol && bash finetune/ec2_setup.sh && tmux new -s kev
bash finetune/ec2_run.sh chat 0.8b                       # RUN=<name> EXTRA="--epochs 2" for the 2-epoch run

# tables, locally (needs runs/kev/*/development/rows.json from the HF dataset)
python3 -I finetune/report_metrics.py > results/RESULTS.md
```

## Credits

- Kev and the base models `jaredpalmer/kev-0.8b`: [jaredpalmer/kev](https://github.com/jaredpalmer/kev) (Apache-2.0);
  `finetune/kev_ec2.py` adapts its `kev-finetune` skill's `kev_modal.py`.
- CONDA: Weld et al., Findings of ACL-IJCNLP 2021 ([paper](https://arxiv.org/abs/2106.06213)); its E/I/A/O scheme.
- LoL match data: collected by the team (`CS230-lol/lol-replay-events`).
