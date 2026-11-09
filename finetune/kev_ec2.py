"""Fine-tune, calibrate and evaluate Kev on one CUDA machine (an EC2 g5 instance) instead of Modal.

A port of the kev-finetune skill's `scripts/kev_modal.py` (github.com/jaredpalmer/kev, skills/kev-finetune): the same
kev.train command, the same temperature fit on calibration, the same scoring, baseline comparison, paired bootstrap and
forgetting check, but with local directories instead of Modal volumes. Run it with the Python of the Kev environment
that `finetune/ec2_setup.sh` builds (it imports `kev`):

    PY=~/kev/.venv/bin/python
    $PY finetune/kev_ec2.py validate --data data/kev/lol-text --init-from jaredpalmer/kev-0.8b
    $PY finetune/kev_ec2.py train    --data data/kev/lol-text --name lol-text-08b-v1 --init-from jaredpalmer/kev-0.8b
    $PY finetune/kev_ec2.py evaluate --dev data/kev/lol-text/test.jsonl --cal data/kev/lol-text/calibration.jsonl \
                                     --run runs/kev/lol-text-08b-v1/checkpoint --name lol-text-08b-v1-test
    $PY finetune/kev_ec2.py evaluate --dev data/kev/lol-text/test.jsonl --cal data/kev/lol-text/calibration.jsonl \
                                     --run jaredpalmer/kev-0.8b --name lol-text-08b-base-test
    $PY finetune/kev_ec2.py compare  --a lol-text-08b-v1-test --b lol-text-08b-base-test

Outputs go to runs/kev/<name>/ (result.json, errors.jsonl, train.log, checkpoint/, rows). Names are immutable.
Environment: KEV_ROOT (the Kev checkout, default ~/kev), KEV_RUNS (default runs/kev), HF_HOME (base weight cache).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

KEV_ROOT = Path(os.environ.get("KEV_ROOT", Path.home() / "kev")).expanduser()
RUNS = Path(os.environ.get("KEV_RUNS", "runs/kev"))
SUITE = KEV_ROOT / "evals/v7/decision-v7"   # the public recipe the released checkpoints trained on: replay source and regression check
DEFAULT_INIT = "jaredpalmer/kev-0.8b"
MAX_DELTA_LR = 5e-5                           # a delta never trains hotter than the released deltas did (as in kev_modal.py)
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
PARTITIONS = ("train", "calibration", "development")


def kev_ref():
    try:
        return subprocess.run(["git", "-C", str(KEV_ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def device():
    import torch
    if torch.cuda.is_available(): return "cuda"
    if torch.backends.mps.is_available(): return "mps"
    return "cpu"


def gpu_name():
    import torch
    return torch.cuda.get_device_name(0) if torch.cuda.is_available() else device()


def stage(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def new_run(name):
    if not NAME.fullmatch(name): raise SystemExit("--name must be letters, digits, - or _ (max 80 characters)")
    out = RUNS / name
    if out.exists(): raise SystemExit(f"{out} already exists; names are immutable, choose a new one (e.g. {name}-2)")
    (out / "data").mkdir(parents=True)
    return out


def copy_data(out, files):
    """{partition: source path} -> out/data/<partition>.jsonl; returns record counts."""
    counts = {}
    for part, src in files.items():
        dst = out / "data" / f"{part}.jsonl"
        shutil.copyfile(src, dst)
        counts[part] = sum(1 for l in dst.read_text(encoding="utf-8").splitlines() if l.strip())
    return counts


# --- the helpers below follow kev_modal.py closely ----------------------------------------------------------------------

def check_partitions(directory, tok, names=PARTITIONS):
    """Load each partition through the training path and count the records Kev's context cannot hold."""
    from kev.api import render
    from kev.data import load_records, materialize
    from kev.model import MAX_STATE, fits
    report = {}
    for part in names:
        path = Path(directory) / f"{part}.jsonl"
        if not path.exists(): continue
        records = load_records(path)
        over = [r["_meta"]["id"] for r in records if not fits(materialize(r), tok)]
        state_tokens = sorted(len(tok(render(r["state"]), add_special_tokens=False).input_ids) for r in records)
        report[part] = {"records": len(records), "over_limit": len(over), "over_limit_ids": over[:20],
                        "state_tokens": {"median": state_tokens[len(state_tokens) // 2], "max": state_tokens[-1], "limit": MAX_STATE},
                        "questions_per_record": round(sum(len(r["questions"]) for r in records) / len(records), 2)}
    return report


def tempered(rows, temperature):
    from kev.metrics import probabilities_at_temperature
    return [{**r, "p": probabilities_at_temperature(r, temperature).tolist()} for r in rows]


def error_rows(rows, records, temperature, limit=200):
    """Wrong answers, most confident first, with the state text."""
    from kev.metrics import probabilities_at_temperature
    by_id = {r["_meta"]["id"]: r for r in records}
    out = []
    for r in rows:
        p = probabilities_at_temperature(r, temperature); i = int(p.argmax())
        if i == r["label"]: continue
        rec = by_id[r["id"]]
        out.append({"id": r["id"], "question": r["question"], "confidence": round(float(p[i]), 3), "predicted": r["keys"][i], "label": r["keys"][r["label"]],
                    "probabilities": {k: round(float(v), 3) for k, v in zip(r["keys"], p)}, "state": rec["state"]})
    return sorted(out, key=lambda e: -e["confidence"])[:limit]


def load_part(out, part):
    from kev.data import load_records
    path = Path(out) / "data" / f"{part}.jsonl"
    return load_records(path) if path.exists() else None


def score(predictor, development, out, calibration=None):
    """Fit a temperature on the calibration records when given (raw-logit min NLL), then score development at it."""
    from kev.benchmark import evaluate_records
    from kev.metrics import fit_temperature
    T = 1.0
    if calibration:
        _, cal_rows = evaluate_records(calibration, predictor, Path(out) / "calibration")
        T = fit_temperature(cal_rows, aggregation="micro")
    report, rows = evaluate_records(development, predictor, Path(out) / "development", T)
    return report, rows, T


def raw_predictor(run):
    from kev.checkpoint import LoadOptions
    from kev.predictors import LocalPredictor
    return LocalPredictor(run, device(), LoadOptions(temperature=1.0))


def score_checkpoint(run, development, out, calibration=None):
    import gc
    import torch
    predictor = raw_predictor(run)
    try:
        return score(predictor, development, out, calibration)
    finally:
        del predictor; gc.collect()
        if torch.cuda.is_available(): torch.cuda.empty_cache()


def summary_block(report, rows, temperature):
    from kev.metrics import grouped_metrics
    clean = [r for r in rows if r["variant"] == "clean"]
    return {"temperature": temperature, "raw": report["clean"], "calibrated": report["calibrated_clean"],
            "per_question": grouped_metrics(clean, "question", temperature), "n_questions": len(clean)}


def write_result(out, development, report, rows, temperature, **fields):
    from kev.suite import write_json, write_jsonl
    result = {**fields, "temperature": temperature, "kev_ref": kev_ref(), "development": summary_block(report, rows, temperature)}
    errors = error_rows(rows, development, temperature)
    write_jsonl(out / "errors.jsonl", errors); result["errors"] = len(errors)
    write_json(out / "result.json", result)
    return result


KEYS = (("accuracy", "acc", "{:.3f}"), ("brier (lower is better)", "brier", "{:.3f}"), ("nll (lower is better)", "nll", "{:.3f}"),
        ("ece (lower is better)", "ece", "{:.3f}"), ("confident errors (p>=0.9, wrong)", "confident_error_rate", "{:.3f}"),
        ("coverage at 5% error", "coverage_at_5pct_error", "{:.2f}"), ("mean confidence", "mean_conf", "{:.3f}"))


def render_table(columns):
    width = max(len(k[0]) for k in KEYS) + 2
    col = max(12, *(len(t) + 2 for t, _ in columns))
    lines = [" " * width + "".join(f"{t:>{col}}" for t, _ in columns)]
    for label, key, fmt in KEYS:
        cells = "".join(f"{(fmt.format(m[key]) if m.get(key) is not None else '-'):>{col}}" for _, m in columns)
        lines.append(f"{label:<{width}}{cells}")
    return "\n".join(lines)


def print_result(result):
    dev, base = result["development"], (result.get("baseline") or {}).get("development")
    init = result.get("init_from") or result.get("run", "")
    cols = [(f"{init} raw", base["raw"]), (f"{init} calibrated", base["calibrated"])] if base else []
    cols += [(f"{result['name']} raw", dev["raw"]), (f"{result['name']} calibrated", dev["calibrated"])]
    print(f"\n== development ({dev['n_questions']} questions), fitted temperature {dev['temperature']:.2f}" + (f" (baseline {base['temperature']:.2f})" if base else ""))
    print(render_table(cols))
    print("\nper question (calibrated accuracy / brier):")
    for qid, m in dev["per_question"].items():
        b = base["per_question"].get(qid) if base else None
        print(f"  {qid:<24} " + (f"baseline {b['acc']:.3f} / {b['brier']:.3f}   finetuned " if b else "") + f"{m['acc']:.3f} / {m['brier']:.3f}   n={m['n']}")
    for metric, boot in result.get("bootstrap", {}).items():
        lo, hi = boot["ci95"]
        print(f"  {metric} delta (finetuned - baseline): {boot[f'micro_{metric}_delta']:+.3f}  95% CI [{lo:+.3f}, {hi:+.3f}]" + ("  significant" if lo > 0 or hi < 0 else ""))
    reg = result.get("regression")
    if reg:
        before = f"baseline acc {reg['baseline']['acc']:.3f} brier {reg['baseline']['brier']:.3f} -> " if reg.get("baseline") else ""
        print(f"\n== regression check on {reg['n']} public decision-v7 development records (raw logits): {before}finetuned acc {reg['finetuned']['acc']:.3f} brier {reg['finetuned']['brier']:.3f}")
    if result.get("errors"): print(f"\n{result['errors']} wrong answers listed in errors.jsonl (most confident first)")


def train_subprocess(cmd, log_path):
    """Run kev.train, tee its output to train.log and echo the progress lines."""
    with log_path.open("w", encoding="utf-8") as log, subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=KEV_ROOT) as proc:
        for line in proc.stdout:
            log.write(line); log.flush()
            if line.startswith(("ep", "saved", "device", "delta", "replay", "dropped", "step")) or "Error" in line or "Traceback" in line: print(line.rstrip(), flush=True)
    if proc.returncode: raise subprocess.CalledProcessError(proc.returncode, cmd, "kev.train failed; see train.log")


def regression_sample(n_groups, seed):
    """Whole groups from the public decision-v7 development partition (kept whole: variants are scored against their parents)."""
    import random
    from kev.suite import load_split
    groups = {}
    for r in load_split(str(SUITE), "development"): groups.setdefault(r["_meta"]["group_id"], []).append(r)
    chosen = random.Random(seed).sample(sorted(groups), min(n_groups, len(groups)))
    return [r for g in chosen for r in groups[g]]


# --- commands -------------------------------------------------------------------------------------------------------------

def cmd_validate(a):
    from kev.checkpoint import Checkpoint
    from kev.model import load_tokenizer
    ck = Checkpoint(a.init_from)
    tok = load_tokenizer(ck.meta.base, revision=ck.meta.base_revision)
    report = check_partitions(a.data, tok, (*PARTITIONS, "test", "test-ctx"))
    print(json.dumps({"base": ck.meta.base, "partitions": report}, indent=1))
    for part, c in report.items():
        if c["over_limit"]: print(f"warning: {c['over_limit']} of {c['records']} {part} records exceed Kev's context and would be dropped")


def cmd_train(a):
    import torch
    from kev.checkpoint import Checkpoint, read_meta, write_meta
    from kev.metrics import metrics, paired_bootstrap
    from kev.model import load_tokenizer
    from kev.suite import write_json

    out = new_run(a.name)
    counts = copy_data(out, {p: Path(a.data) / f"{p}.jsonl" for p in PARTITIONS})
    started = time.time()
    init = Checkpoint(a.init_from)
    meta, args = init.meta, init.meta.extra["args"]   # the init checkpoint's own training args are the recipe
    cfg = {"lr": min(args["lr"], MAX_DELTA_LR), **{k: args[k] for k in ("batch", "accum", "checkpointing")},
           **{k: getattr(a, k) for k in ("lr", "batch", "accum") if getattr(a, k)},   # 0 = keep the checkpoint's value
           "epochs": a.epochs, "seed": a.seed, "replay": a.replay, "p_none_pair": a.p_none_pair}
    if a.checkpointing is not None: cfg["checkpointing"] = a.checkpointing
    tok = load_tokenizer(meta.base, revision=meta.base_revision)
    checks = check_partitions(out / "data", tok)
    write_json(out / "config.json", {"name": a.name, "init_from": a.init_from, "init_resolved": str(init.path), "base": meta.base, "base_revision": meta.base_revision,
                                     "config": cfg, "data": checks, "data_source": str(a.data), "kev_ref": kev_ref(), "gpu": gpu_name()})
    stage(f"{meta.base} from {a.init_from}; config {json.dumps(cfg)}; data {counts}")
    for part, c in checks.items():
        if c["over_limit"]: print(f"warning: {c['over_limit']} {part} records exceed Kev's training context and will be dropped", flush=True)

    run = out / "checkpoint"
    dev = device()
    cmd = [sys.executable, "-m", "kev.train", "--data", (out / "data/train.jsonl").resolve(), "--init_from", a.init_from, "--out", run.resolve(), "--device", dev,
           "--dtype", "bf16" if dev == "cuda" else "fp32",
           "--base", meta.base, "--lora", meta.lora, "--head_dim", meta.head_dim, "--lora_targets", args["lora_targets"],
           "--option_isolation", int(meta.option_isolation), "--special_embeddings", int(meta.special_embeddings), "--weights_dtype", meta.weights_dtype,
           "--epochs", cfg["epochs"], "--lr", cfg["lr"], "--batch", cfg["batch"], "--accum", cfg["accum"], "--checkpointing", cfg["checkpointing"],
           "--seed", cfg["seed"], "--p_none_pair", cfg["p_none_pair"]]
    if meta.base_revision: cmd += ["--base_revision", meta.base_revision]
    if cfg["replay"]: cmd += ["--suite", SUITE, "--replay", cfg["replay"]]
    if a.max_steps: cmd += ["--max_steps", a.max_steps]
    cmd = [str(c) for c in cmd]
    stage("training: " + " ".join(cmd[2:]))
    train_subprocess(cmd, out / "train.log")
    run = run.resolve()

    calibration, development = load_part(out, "calibration"), load_part(out, "development")
    stage(f"scoring {a.name} on {len(calibration)} calibration + {len(development)} development records")
    report, rows, T = score_checkpoint(str(run), development, out, calibration)
    m = read_meta(run); m.temperature = T
    m.extra["temperature_fit"] = {"rows": "calibration.jsonl", "n": len(calibration), "method": "min NLL, micro, kev.metrics.fit_temperature", "value": T}
    write_meta(run, m)   # the checkpoint now serves calibrated probabilities by default
    result = write_result(out, development, report, rows, T, name=a.name, init_from=a.init_from, base=meta.base, config=cfg, data=checks)

    if not a.no_baseline:
        stage(f"scoring the baseline {a.init_from} on the same records")
        b_report, b_rows, b_T = score_checkpoint(a.init_from, development, out / "baseline", calibration)
        result["baseline"] = {"run": a.init_from, "development": summary_block(b_report, b_rows, b_T)}
        result["bootstrap"] = {metric: paired_bootstrap(tempered(rows, T), tempered(b_rows, b_T), metric=metric, aggregation="micro") for metric in ("acc", "brier", "ece")}
        write_json(out / "result.json", result)
    if a.regression:
        sample = regression_sample(a.regression, cfg["seed"])
        stage(f"regression check: {len(sample)} public decision-v7 development records")
        _, r_rows, _ = score_checkpoint(str(run), sample, out / "regression/finetuned")
        result["regression"] = {"n": len(sample), "suite": "evals/v7/decision-v7", "finetuned": metrics([r for r in r_rows if r["variant"] == "clean"])}
        if not a.no_baseline:
            _, rb_rows, _ = score_checkpoint(a.init_from, sample, out / "regression/baseline")
            result["regression"]["baseline"] = metrics([r for r in rb_rows if r["variant"] == "clean"])
    result["wall_seconds"] = round(time.time() - started); result["gpu"] = gpu_name()
    write_json(out / "result.json", result)
    print_result(result)
    print(f"\nreports in {out}/ (result.json, errors.jsonl, train.log); checkpoint in {run}")


def cmd_evaluate(a):
    """Score one checkpoint (run dir or Hub id) on --dev, with a temperature fitted on --cal when given."""
    out = new_run(a.name)
    files = {"development": a.dev, **({"calibration": a.cal} if a.cal else {})}
    counts = copy_data(out, files)
    stage(f"scoring {a.run} on {counts}")
    development, calibration = load_part(out, "development"), load_part(out, "calibration")
    if a.limit:
        development = development[:a.limit]
        calibration = calibration[:a.limit] if calibration else None
    report, rows, T = score_checkpoint(a.run, development, out, calibration)
    result = write_result(out, development, report, rows, T, name=a.name, run=a.run, data=counts)
    print_result(result)
    print(f"\nreports in {out}/ (result.json, errors.jsonl, development/report.json)")


def cmd_compare(a):
    """Paired bootstrap (calibrated probabilities) between two runs scored on the same development file."""
    from kev.metrics import paired_bootstrap
    from kev.suite import read_json
    sides = []
    for name in (a.a, a.b):
        result = read_json(RUNS / name / "result.json")
        rows = read_json(RUNS / name / "development/rows.json")
        sides.append((tempered(rows, result["temperature"]), result["development"]["calibrated"]))
    print(render_table([(a.a, sides[0][1]), (a.b, sides[1][1])]))
    for metric in ("acc", "brier", "ece"):
        boot = paired_bootstrap(sides[0][0], sides[1][0], metric=metric, aggregation="micro")
        lo, hi = boot["ci95"]
        print(f"{metric} delta ({a.a} - {a.b}): {boot[f'micro_{metric}_delta']:+.3f}  95% CI [{lo:+.3f}, {hi:+.3f}]" + ("  significant" if lo > 0 or hi < 0 else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate", help="token-level check of a data directory (CPU only)")
    v.add_argument("--data", required=True); v.add_argument("--init-from", default=DEFAULT_INIT)
    t = sub.add_parser("train", help="delta fine-tune + calibrate + score vs baseline")
    t.add_argument("--data", required=True); t.add_argument("--name", required=True); t.add_argument("--init-from", default=DEFAULT_INIT)
    t.add_argument("--epochs", type=int, default=1); t.add_argument("--lr", type=float, default=0.0); t.add_argument("--replay", type=int, default=2000)
    t.add_argument("--batch", type=int, default=0); t.add_argument("--accum", type=int, default=0)
    t.add_argument("--checkpointing", type=int, default=None, help="gradient checkpointing 0/1 (default: the init checkpoint's)")
    t.add_argument("--seed", type=int, default=0); t.add_argument("--p-none-pair", type=float, default=0.25)
    t.add_argument("--regression", type=int, default=300, help="public decision-v7 groups for the forgetting check (0 = skip)")
    t.add_argument("--no-baseline", action="store_true"); t.add_argument("--max-steps", type=int, default=0, help="stop early (smoke test)")
    e = sub.add_parser("evaluate", help="score a checkpoint or Hub id on a file")
    e.add_argument("--dev", required=True); e.add_argument("--cal"); e.add_argument("--run", required=True); e.add_argument("--name", required=True)
    e.add_argument("--limit", type=int, default=0, help="score only the first N records (smoke test)")
    c = sub.add_parser("compare", help="paired bootstrap between two evaluated runs")
    c.add_argument("--a", required=True); c.add_argument("--b", required=True)
    a = ap.parse_args()
    {"validate": cmd_validate, "train": cmd_train, "evaluate": cmd_evaluate, "compare": cmd_compare}[a.cmd](a)


if __name__ == "__main__":
    main()
