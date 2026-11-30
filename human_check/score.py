"""Score human labels against the LLM labels, against each other, and (optionally) against Kev.

Each labeler fills a copy of label_me.csv (columns `toxic`: y/n, `class`: E/I/A/O) and saves it as
human_<name>.csv in this folder. Rows left empty are skipped and counted.

    python3 -I human_check/score.py                       # every human_*.csv here
    python3 -I human_check/score.py --kev runs/kev/lol-chat-08b-e2-test/development/rows.json

Reports accuracy and Cohen's kappa for `toxic` (E or I) and the 4-way class, overall and per stratum (LLM labelers
agreed / needed adjudication). LLM gold: chat-only meaning (`chatMeaningClass`, what Kev's main gold uses) and the
CONDA-convention label (`intentClass`, what Kev's `conda_class` question was trained on).
"""
import argparse
import csv
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLASSES = ("E", "I", "A", "O")
YES = {"y", "yes", "1", "true", "t"}
NO = {"n", "no", "0", "false", "f"}


def kappa(pairs):
    n = len(pairs)
    if not n:
        return float("nan")
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n / n
    return (po - pe) / (1 - pe) if pe < 1 else float("nan")


def stats(pairs):
    if not pairs:
        return "n=0"
    acc = sum(a == b for a, b in pairs) / len(pairs)
    return f"acc {acc:.3f}  kappa {kappa(pairs):.3f}  n={len(pairs)}"


def read_human(path):
    """item -> (class or None, toxic bool or None); class implies toxic when toxic is blank."""
    out, bad = {}, 0
    with open(path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            c = (r.get("class") or "").strip().upper()[:1] or None
            t = (r.get("toxic") or "").strip().lower()
            tox = True if t in YES else False if t in NO else None
            if c and c not in CLASSES:
                bad += 1
                c = None
            if tox is None and c:
                tox = c in "EI"
            if c or tox is not None:
                out[int(r["item"])] = (c, tox)
    if bad:
        print(f"  ({path.name}: {bad} rows with a class other than E/I/A/O ignored)")
    return out


def kev_labels(rows_path, key):
    """item -> (conda_class argmax, toxic argmax) from a Kev rows.json."""
    by_id = {}
    for r in json.loads(Path(rows_path).read_text()):
        if r["question"] in ("conda_class", "toxic"):
            p = r["p"]
            by_id.setdefault(r["id"], {})[r["question"]] = r["keys"][max(range(len(p)), key=p.__getitem__)]
    out = {}
    for item, k in key.items():
        d = by_id.get(k["Id"])
        if d:
            out[item] = (d["conda_class"], d["toxic"] == "true")
    return out


def compare(name_a, a, name_b, b, key):
    items = sorted(set(a) & set(b))
    print(f"\n{name_a} vs {name_b} ({len(items)} items both labelled)")
    for stratum in (None, "agree", "adjudicated"):
        sel = [i for i in items if stratum is None or key[i]["stratum"] == stratum]
        tox = [(a[i][1], b[i][1]) for i in sel if a[i][1] is not None and b[i][1] is not None]
        cls = [(a[i][0], b[i][0]) for i in sel if a[i][0] and b[i][0]]
        tag = stratum or "all"
        print(f"  {tag:12s} toxic: {stats(tox)}   class: {stats(cls)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("humans", nargs="*", help="filled CSVs (default: human_*.csv here)")
    ap.add_argument("--key", default=HERE / "key.csv")
    ap.add_argument("--kev", help="Kev rows.json on lol-test (adds Kev vs human)")
    a = ap.parse_args()

    with open(a.key, encoding="utf-8") as f:
        key = {int(r["item"]): r for r in csv.DictReader(f)}
    paths = [Path(p) for p in a.humans] or sorted(HERE.glob("human_*.csv"))
    if not paths:
        raise SystemExit("no human_*.csv found: fill a copy of label_me.csv and save it as human_<name>.csv")
    humans = {p.stem.removeprefix("human_"): read_human(p) for p in paths}
    for name, h in humans.items():
        print(f"{name}: {len(h)} of {len(key)} items labelled; classes {dict(Counter(c for c, _ in h.values() if c))}")

    gold = {
        "LLM chat-only meaning": {i: (k["chatMeaningClass"], k["chatMeaningClass"] in ("E", "I")) for i, k in key.items()},
        "LLM CONDA convention": {i: (k["intentClass"], k["intentClass"] in ("E", "I")) for i, k in key.items()},
    }
    for name, h in humans.items():
        for gname, g in gold.items():
            compare(f"human {name}", h, gname, g, key)
    for (na, ha), (nb, hb) in combinations(humans.items(), 2):
        compare(f"human {na}", ha, f"human {nb}", hb, key)
    if a.kev:
        kev = kev_labels(a.kev, key)
        for name, h in humans.items():
            compare("Kev", kev, f"human {name}", h, key)
        # Kev's own golds: toxic = chat-only meaning in {E, I}; conda_class = CONDA-convention class.
        own = {i: (k["intentClass"], k["chatMeaningClass"] in ("E", "I")) for i, k in key.items()}
        compare("Kev", kev, "its LLM gold (class: CONDA convention, toxic: chat-only meaning)", own, key)


if __name__ == "__main__":
    main()
