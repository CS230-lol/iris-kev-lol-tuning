"""Blind human-labelling sample from lol-test: 100 utterances the two LLM labelers agreed on and 100 that needed
adjudication (stratified on the chat-only meaning label's source), seed 230, shuffled together.

Writes, next to this script:
  label_me.csv  what the labeler sees: the chat context the model saw and the message; empty `toxic` and `class`
  key.csv       the LLM labels and strata for the same items (do not open before labelling)

    python3 -I human_check/make_sample.py --labels labels/conda/lol-test/final.csv --chat data/kev/lol-chat/test.jsonl
"""
import argparse
import csv
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--labels", default=ROOT / "labels/conda/lol-test/final.csv")
    ap.add_argument("--chat", default=ROOT / "data/kev/lol-chat/test.jsonl", help="Kev chat records (context shown to the labeler)")
    ap.add_argument("--per-stratum", type=int, default=100)
    ap.add_argument("--seed", type=int, default=230)
    a = ap.parse_args()

    with open(a.labels, encoding="utf-8") as f:
        labels = {r["Id"]: r for r in csv.DictReader(f)}
    states = {}
    with open(a.chat, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            states[r["_meta"]["id"]] = r["state"]

    rng = random.Random(a.seed)
    picked = []
    for stratum in ("agree", "adjudicated"):
        ids = sorted(i for i, r in labels.items() if r["chatMeaningSource"] == stratum and i in states)
        picked += [(i, stratum) for i in rng.sample(ids, a.per_stratum)]
    rng.shuffle(picked)

    with open(HERE / "label_me.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "speaker", "channel", "blue team", "red team", "earlier chat", "message", "toxic", "class", "notes"])
        for n, (i, _) in enumerate(picked, 1):
            s = states[i]
            w.writerow([n, s["speaker"], s["channel"], s["blue team"], s["red team"], s["earlier chat"], s["message"], "", "", ""])
    with open(HERE / "key.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "Id", "stratum", "chatMeaningClass", "intentClass", "contextClass"])
        for n, (i, stratum) in enumerate(picked, 1):
            r = labels[i]
            w.writerow([n, i, stratum, r["chatMeaningClass"], r["intentClass"], r["contextClass"]])
    print(f"{len(picked)} items -> {HERE / 'label_me.csv'} (blind) and {HERE / 'key.csv'}")


if __name__ == "__main__":
    main()
