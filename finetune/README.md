# Fine-tuning Kev on the LoL labels (AWS EC2)

Kev (github.com/jaredpalmer/kev) answers typed questions about a text with calibrated probabilities. Its `kev-finetune`
skill trains on Modal; `kev_ec2.py` runs the same steps on one CUDA machine instead (an EC2 g5 instance, one A10G 24 GB).

| File | What |
|---|---|
| `workload.json` | the five questions (wording, options) and where each label comes from |
| `convert_lol.py` | `labels/conda/<set>/final.csv` -> `data/kev/lol-<variant>/` |
| `ec2_setup.sh` | one-time environment on the instance (Kev at the skill's pinned commit, fla 0.5.2, triton 3.7.1: 3.9 breaks fla 0.5.2) |
| `kev_ec2.py` | `validate`, `train`, `evaluate`, `compare` (port of the skill's `kev_modal.py`) |
| `ec2_run.sh` | the whole experiment for one variant and size, with a log |
| `queue2.sh` | the extra runs queued after the first two (seed 1, 2 epochs), with start deadlines |
| `report_metrics.py` | results tables (macro-F1, toxic F1, paired bootstrap) from saved predictions, no GPU |

## Questions

| id | type | label |
|---|---|---|
| `toxic` | noul | meaning class is E or I (shared yes/no question for cross-dataset transfer) |
| `conda_class` | choice E / I / A / O | `intentClass` (CONDA conventions) |
| `severity` | score 0-3 | meaning severity |
| `target` | choice teammate / enemy / everyone / self / none | meaning target |
| `category` | choice slur / threat / sexual_crude / flame_teammate / insult / taunt / other / none | meaning category |

"Meaning" is the chat-only reading (`chatMeaningClass`, `chatSeverity`, ...), since the model sees no game events.
`test-ctx.jsonl` scores the same model against the game-aware reading (`contextClass`, `severity`, ...).

## Data

```bash
uv run python -I finetune/convert_lol.py --variant text   # state = the utterance
uv run python -I finetune/convert_lol.py --variant chat   # state = teams, speaker, channel, 6 earlier chat lines, message
```

`lol-train` (1,000 games) is split by game, 70 / 15 / 15 (seed 230), into train / calibration / development; the
temperature is fitted on calibration only. `lol-test` (300 games, 2,729 utterances) is never trained or calibrated on.
In the `text` variant identical utterances in train are merged into one record with a soft target (6,168 -> 4,347).

| variant | train | calibration | development | test | max state |
|---|---|---|---|---|---|
| text | 4,347 | 1,421 | 1,354 | 2,729 | 256 chars |
| chat | 6,168 | 1,421 | 1,354 | 2,729 | 910 chars |

Rare labels (under 5% of train): `conda_class` A, `severity` 3, `target` everyone / self, `category` slur / threat /
sexual_crude / other. Per-question accuracy on these will be noisy.

## On the instance

```bash
bash finetune/ec2_setup.sh
tmux new -s kev
bash finetune/ec2_run.sh text 0.8b
bash finetune/ec2_run.sh chat 0.8b
EXTRA="--batch 2 --accum 4 --checkpointing 1" bash finetune/ec2_run.sh text 4b
```

Each run writes `runs/kev/<name>/` (result.json, errors.jsonl, train.log, checkpoint/) and a log in `runs/kev/`.
`train` also scores the baseline on lol-train development and checks forgetting on 300 public decision-v7 groups.
Run on 2026-11-07 on one g5.2xlarge in us-east-2 (see the top-level README). With `--max-steps` below about 40, Kev's
OneCycleLR warm-up has zero steps and training fails with ZeroDivisionError; use 40 or more for a smoke test.
