"""Turn the LoL CONDA-style labels (labels/conda/<set>/final.csv) into Kev fine-tuning records.

    uv run python -I finetune/convert_lol.py --variant text      # state = the utterance alone
    uv run python -I finetune/convert_lol.py --variant chat      # state = teams, speaker, channel, earlier chat, message

Writes data/kev/lol-<variant>/:
  train.jsonl, calibration.jsonl, development.jsonl   lol-train split by game (70 / 15 / 15, seed 230)
  test.jsonl       lol-test, gold = the chat-only meaning (what a model that sees only chat can know)
  test-ctx.jsonl   lol-test, gold = the meaning read with the game events (contextClass + its fine fields)
  summary.json     counts and label distributions

Questions and their wording come from finetune/workload.json (toxic, conda_class, severity, target, category).
Rows whose meaning class and severity contradict each other (A/O with severity > 0, or E/I with severity 0) are dropped.
In the `text` variant identical utterances in train are merged into one record with a soft target over their labels, so
"gg" does not dominate training; evaluation files keep every row, as the real chat has them.
"""
import argparse
import csv
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKLOAD = json.loads((ROOT / "finetune/workload.json").read_text(encoding="utf-8"))
MAX_STATE_CHARS = 1300          # Kev trains on states of at most 384 tokens (~1400 characters of English)
EARLIER = 6                     # earlier chat lines in the `chat` variant
CHAT_LINE = re.compile(r"^\d+:\d+ chat P(\d+) \[(\w+)\] #\d+: (.*)$")
GOLD = {"chat": ("chatMeaningClass", "chatSeverity", "chatTarget", "chatCategory"),
        "ctx": ("contextClass", "severity", "target", "category")}


def read_final(s):
    with open(ROOT / f"labels/conda/{s}/final.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def games(s):
    return {str(g["game_id"]): g for g in json.loads((ROOT / f"data/conda/{s}/games.json").read_text(encoding="utf-8"))}


def norm(text):
    return " ".join(text.casefold().split())


def questions(row, gold):
    cls, sev, tgt, cat = (row[k] for k in GOLD[gold])
    if not cls or sev == "" or not tgt or not cat:
        return None                                   # unresolved
    sev = int(sev)
    if (cls in "AO") != (sev == 0):
        return None                                   # contradictory label (one row in lol-train)
    labels = {"toxic": cls in "EI", "conda_class": row["intentClass"], "severity": sev, "target": tgt, "category": cat}
    return {qid: {**q, "label": labels[qid]} for qid, q in WORKLOAD["questions"].items()}


def player(roster, pid):
    p = roster[pid - 1]
    return f"P{pid} {p['team']} {p['champion']} {p['position']}"


def chat_state(row, game):
    """Teams, speaker, channel, up to EARLIER earlier chat lines (oldest dropped first to fit), the message."""
    roster = game["roster"]
    uid = int(row["Id"].rsplit("-", 1)[1])
    unit = next(u for u in game["units"] if u["id"] == uid)
    own = set(unit["lines"])
    lines = [l for l in game["lines"] if l["chat"]]
    first = next(l for l in lines if l.get("uid") == uid)
    channel = CHAT_LINE.match(first["line"]).group(2)
    earlier = []
    for l in lines:
        if l["t"] > unit["t"] or l is first:
            break
        if l.get("uid") == uid:
            continue
        m = CHAT_LINE.match(l["line"])
        if m:
            pid = int(m.group(1))
            earlier.append(f"P{pid} {roster[pid - 1]['team']} {roster[pid - 1]['champion']} [{m.group(2)}]: {m.group(3)}")
    earlier = earlier[-EARLIER:]
    teams = {t: ", ".join(f"P{p['participant_id']} {p['champion']} {p['position']}" for p in roster if p["team"] == t) for t in ("blue", "red")}

    def build(prev):
        return {"blue team": teams["blue"], "red team": teams["red"], "speaker": player(roster, unit["actor"]),
                "channel": "all chat (both teams see it)" if channel == "All" else "team chat",
                "earlier chat": "\n".join(prev) if prev else "(none)", "message": row["utterance"]}
    state = build(earlier)
    while earlier and len(json.dumps(state, ensure_ascii=False)) > MAX_STATE_CHARS:
        earlier = earlier[1:]
        state = build(earlier)
    return state


def records(rows, variant, gold, game_of):
    out, dropped = [], 0
    for row in rows:
        qs = questions(row, gold)
        if qs is None:
            dropped += 1
            continue
        state = row["utterance"] if variant == "text" else chat_state(row, game_of[row["matchId"]])
        out.append({"state": state, "questions": qs, "_meta": {"id": row["Id"], "game": row["matchId"]}})
    return out, dropped


def merge_duplicates(recs):
    """text variant, train only: one record per distinct utterance; disagreeing labels become a soft target."""
    by = defaultdict(list)
    for r in recs:
        by[norm(r["state"])].append(r)
    out = []
    for group in by.values():
        if len(group) == 1:
            out.append(group[0])
            continue
        qs = {}
        for qid, q in group[0]["questions"].items():
            counts = Counter(str(g["questions"][qid]["label"]).lower() if q["type"] == "noul" else str(g["questions"][qid]["label"]) for g in group)
            top = counts.most_common(1)[0][0]
            label = top == "true" if q["type"] == "noul" else (int(top) if q["type"] == "score" else top)
            qs[qid] = {**q, "label": label}
            if len(counts) > 1:
                qs[qid]["target"] = dict(counts)
        out.append({"state": group[0]["state"], "questions": qs,
                    "_meta": {"id": group[0]["_meta"]["id"], "game": group[0]["_meta"]["game"], "merged": len(group)}})
    return out


def label_counts(recs):
    out = defaultdict(Counter)
    for r in recs:
        for qid, q in r["questions"].items():
            out[qid][str(q["label"]).lower() if q["type"] == "noul" else str(q["label"])] += 1
    return {k: dict(v.most_common()) for k, v in out.items()}


def write(path, recs):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--variant", choices=("text", "chat"), default="text")
    ap.add_argument("--seed", type=int, default=230)
    ap.add_argument("--calibration", type=float, default=0.15)
    ap.add_argument("--development", type=float, default=0.15)
    a = ap.parse_args()
    out = ROOT / f"data/kev/lol-{a.variant}"
    out.mkdir(parents=True, exist_ok=True)
    summary = {"variant": a.variant, "seed": a.seed, "partitions": {}}

    train_rows = read_final("lol-train")
    ids = sorted({r["matchId"] for r in train_rows})
    random.Random(a.seed).shuffle(ids)
    n_dev, n_cal = round(len(ids) * a.development), round(len(ids) * a.calibration)
    part_of = {g: ("development" if i < n_dev else "calibration" if i < n_dev + n_cal else "train") for i, g in enumerate(ids)}
    train_games = games("lol-train") if a.variant == "chat" else {}
    recs, dropped = records(train_rows, a.variant, "chat", train_games)
    summary["dropped_lol_train"] = dropped
    parts = defaultdict(list)
    for r in recs:
        parts[part_of[r["_meta"]["game"]]].append(r)
    if a.variant == "text":
        parts["train"] = merge_duplicates(parts["train"])
    for name in ("train", "calibration", "development"):
        write(out / f"{name}.jsonl", parts[name])
        summary["partitions"][name] = {"records": len(parts[name]), "games": len({r["_meta"]["game"] for r in parts[name]}),
                                       "labels": label_counts(parts[name])}

    test_rows = read_final("lol-test")
    test_games = games("lol-test") if a.variant == "chat" else {}
    for name, gold in (("test", "chat"), ("test-ctx", "ctx")):
        recs, dropped = records(test_rows, a.variant, gold, test_games)
        write(out / f"{name}.jsonl", recs)
        summary["partitions"][name] = {"records": len(recs), "dropped": dropped, "games": len({r["_meta"]["game"] for r in recs}),
                                       "labels": label_counts(recs)}
    lengths = sorted(len(json.dumps(json.loads(l)["state"], ensure_ascii=False)) for l in open(out / "train.jsonl", encoding="utf-8"))
    summary["state_chars"] = {"median": lengths[len(lengths) // 2], "max": lengths[-1]}
    (out / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for name, p in summary["partitions"].items():
        print(f"{name:12} {p['records']:5} records, {p['games']:4} games  toxic {p['labels']['toxic']}")
    print(f"dropped from lol-train: {summary['dropped_lol_train']}; state chars {summary['state_chars']}; -> {out}")


if __name__ == "__main__":
    main()
