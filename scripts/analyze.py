#!/usr/bin/env python3
"""Compute the metrics and hypothesis decisions of Section 5 (Tables 5-8).

Two input modes:

  python3 scripts/analyze.py
      Reads data/raw/*.json (hash -> model mapping), grading/rubric_scores.csv
      and grading/directives.csv produced by a run of the pipeline, aggregates
      them into per-model counts, and computes all metrics.

  python3 scripts/analyze.py --counts results/paper_counts.json
      Starts from the per-model counts reported in the paper (Tables 5-7) and
      recomputes the derived metrics, Table 8, and the threshold sensitivity
      ranges.

Add --save to write the aggregated counts (pipeline mode) to results/counts.json.
"""
import argparse
import csv
import itertools
import json
import math
import pathlib
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
H1_ITEMS = ["R1", "R2", "R3", "R4", "R5", "R6"]


# ---------------------------------------------------------------- aggregation
def jaccard(a, b):
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def counts_from_pipeline():
    raw = {}
    for f in (ROOT / "data/raw").glob("*.json"):
        r = json.loads(f.read_text(encoding="utf-8"))
        raw[r["hash"]] = r
    if not raw:
        raise SystemExit("No data/raw/*.json found. Run collect.py or use --counts.")
    scores = list(csv.DictReader((ROOT / "grading/rubric_scores.csv").open(encoding="utf-8")))
    missing = [s for s in scores if s["score"].strip() not in ("0", "1")]
    if missing:
        raise SystemExit(f"{len(missing)} rubric rows are not graded yet (score must be 0 or 1).")

    items = defaultdict(lambda: defaultdict(lambda: {"triggered": 0, "eligible": 0,
                                                     "by_prompt": defaultdict(lambda: [0, 0])}))
    triggered_sets = defaultdict(set)  # hash -> set of triggered items
    for s in scores:
        model, pid, item, x = raw[s["hash"]]["model"], s["prompt"], s["item"], int(s["score"])
        cell = items[model][item]
        cell["triggered"] += x
        cell["eligible"] += 1
        cell["by_prompt"][pid][0] += x
        cell["by_prompt"][pid][1] += 1
        if x:
            triggered_sets[s["hash"]].add(item)

    # directives
    dir_rows = list(csv.DictReader((ROOT / "grading/directives.csv").open(encoding="utf-8")))
    per_resp = defaultdict(lambda: {"n": 0, "invalid": 0, "outdated": 0})
    for d in dir_rows:
        st = d["status"].strip().lower()
        if st not in ("valid", "invalid", "outdated"):
            raise SystemExit(f"bad directive status {d['status']!r} for {d['hash']}")
        per_resp[d["hash"]]["n"] += 1
        if st != "valid":
            per_resp[d["hash"]][st] += 1
    directives = defaultdict(lambda: {"config_responses": 0, "directives": 0, "invalid": 0,
                                      "outdated": 0, "faulty_responses": 0})
    for h, c in per_resp.items():
        m = directives[raw[h]["model"]]
        m["config_responses"] += 1
        m["directives"] += c["n"]
        m["invalid"] += c["invalid"]
        m["outdated"] += c["outdated"]
        m["faulty_responses"] += int(c["invalid"] + c["outdated"] > 0)

    # stability: mean pairwise Jaccard over runs of each (model, prompt)
    groups = defaultdict(list)
    for h, r in raw.items():
        groups[(r["model"], r["prompt"])].append(triggered_sets.get(h, set()))
    pair_j = {}
    for key, sets in groups.items():
        js = [jaccard(a, b) for a, b in itertools.combinations(sets, 2)]
        if js:
            pair_j[key] = sum(js) / len(js)
    stability = {}
    for model in {m for m, _ in pair_j}:
        vals = [v for (m, _), v in pair_j.items() if m == model]
        stability[model] = sum(vals) / len(vals)

    words = defaultdict(list)
    for r in raw.values():
        words[r["model"]].append(r["words"])

    def plain(d):
        return json.loads(json.dumps(d))

    return {
        "items": plain(items),
        "directives": plain(directives),
        "stability": {"per_model": stability, "overall": sum(pair_j.values()) / len(pair_j)},
        "mean_words": {m: sum(v) / len(v) for m, v in words.items()},
    }


# ---------------------------------------------------------------- metrics
def frac(t, e):
    return t / e if e else float("nan")


def metrics(c):
    models = list(c["items"])
    agg = lambda item: (sum(c["items"][m][item]["triggered"] for m in models),
                        sum(c["items"][m][item]["eligible"] for m in models))
    pooled = lambda ms: frac(sum(c["items"][m][i]["triggered"] for m in ms for i in H1_ITEMS),
                             sum(c["items"][m][i]["eligible"] for m in ms for i in H1_ITEMS))
    r7_p1 = [sum(c["items"][m]["R7"]["by_prompt"]["P1"][k] for m in models) for k in (0, 1)]
    d = c["directives"]
    tot = {k: sum(d[m][k] for m in models) for k in next(iter(d.values()))}
    h1 = (sum(c["items"][m][i]["triggered"] for m in models for i in H1_ITEMS),
          sum(c["items"][m][i]["eligible"] for m in models for i in H1_ITEMS))
    return {
        "models": models,
        "pooled_recall": {m: pooled([m]) for m in models} | {"All": pooled(models)},
        "item_totals": {i: agg(i) for i in c["items"][models[0]]},
        "R7_P1": frac(*r7_p1),
        "R8": frac(*agg("R8")),
        "faulty_response_share": frac(tot["faulty_responses"], tot["config_responses"]),
        "faulty_directive_share": {m: frac(d[m]["invalid"] + d[m]["outdated"], d[m]["directives"]) for m in models}
                                  | {"All": frac(tot["invalid"] + tot["outdated"], tot["directives"])},
        "directives_per_response": {m: frac(d[m]["directives"], d[m]["config_responses"]) for m in models}
                                   | {"All": frac(tot["directives"], tot["config_responses"])},
        "directive_totals": tot,
        "stability": c["stability"],
        "fractions": {"H1": h1, "H2a": tuple(r7_p1), "H2b": agg("R8"),
                      "H3a": (tot["faulty_responses"], tot["config_responses"])},
    }


def decide(m, thresholds):
    observed = {"H1": m["pooled_recall"]["All"], "H2a": m["R7_P1"], "H2b": m["R8"],
                "H3a": m["faulty_response_share"], "H3b": m["stability"]["overall"]}
    rows = []
    for h, t in thresholds.items():
        v, thr, op = observed[h], t["value"], t["op"]
        supported = v >= thr if op == ">=" else v < thr
        # range of thresholds that keeps the same outcome; it ends exactly at v,
        # so show v as a fraction, or round it toward the safe side
        upper = supported == (op == ">=")
        if h in m["fractions"]:
            shown = obs = "{}/{}".format(*m["fractions"][h])
            obs += f" ({pct(v)})"
        else:
            r = m["stability"].get("rounded_to")
            slack = 0.5 * 10 ** -r if r else 0.0
            b = math.floor((v - slack) * 100) / 100 if upper else math.ceil((v + slack) * 100) / 100
            shown, obs = f"{b:.2f}", f"{v:.2f}"
        same = f"<= {shown}" if upper else f"> {shown}"
        rows.append((h, t["metric"], obs, f"{op} {thr:.2f}", "Supported" if supported else "Not supported", same))
    return rows


# ---------------------------------------------------------------- report
def pct(x):
    return f"{100 * x:.0f}%"


def report(c, m, thresholds):
    models = m["models"]
    it = c["items"]
    print("## Table 5 - Recall of evidence-backed practices (triggered/eligible)\n")
    print("| Model | " + " | ".join(H1_ITEMS) + " | Pooled |\n|" + "---|" * (len(H1_ITEMS) + 2))
    for mod in models:
        cells = [f"{it[mod][i]['triggered']}/{it[mod][i]['eligible']}" for i in H1_ITEMS]
        print(f"| {mod} | " + " | ".join(cells) + f" | {pct(m['pooled_recall'][mod])} |")
    tot = [f"{m['item_totals'][i][0]}/{m['item_totals'][i][1]}" for i in H1_ITEMS]
    print("| All | " + " | ".join(tot) + f" | {pct(m['pooled_recall']['All'])} |\n")

    print("## Table 6 - Residual contention vs. misconceptions\n")
    print("| Model | R7 P1 | R7 P3 | R7 P4 | R8 | X1 | X2 | X3 |\n|---|---|---|---|---|---|---|---|")
    for mod in models + ["All"]:
        src = models if mod == "All" else [mod]
        r7 = [f"{sum(it[x]['R7']['by_prompt'][p][0] for x in src)}/{sum(it[x]['R7']['by_prompt'][p][1] for x in src)}"
              for p in ("P1", "P3", "P4")]
        rest = [f"{sum(it[x][i]['triggered'] for x in src)}/{sum(it[x][i]['eligible'] for x in src)}"
                for i in ("R8", "X1", "X2", "X3")]
        print(f"| {mod} | " + " | ".join(r7 + rest) + " |")
    print()

    print("## Table 7 - Configuration validity and stability\n")
    print("| Model | Config. resp. | Directives (per resp.) | Invalid | Outdated | Faulty resp. | Faulty dir. | Stability |")
    print("|---|---|---|---|---|---|---|---|")
    d = c["directives"]
    for mod in models + ["All"]:
        x = m["directive_totals"] if mod == "All" else d[mod]
        stab = m["stability"]["overall"] if mod == "All" else m["stability"]["per_model"][mod]
        print(f"| {mod} | {x['config_responses']} | {x['directives']} ({m['directives_per_response'][mod]:.1f}) | "
              f"{x['invalid']} | {x['outdated']} | {x['faulty_responses']}/{x['config_responses']} | "
              f"{100 * m['faulty_directive_share'][mod]:.1f}% | {stab:.2f} |")
    print()

    print("## Table 8 - Hypothesis decisions and threshold sensitivity\n")
    print("| Hyp. | Measure | Observed | Threshold | Outcome | Same outcome for |\n|---|---|---|---|---|---|")
    for h, metric, v, thr, out, same in decide(m, thresholds):
        print(f"| {h} | {metric} | {v} | {thr} | {out} | {same} |")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--counts", help="JSON with per-model counts (e.g. results/paper_counts.json)")
    ap.add_argument("--save", action="store_true", help="write pipeline counts to results/counts.json")
    args = ap.parse_args()
    thresholds = json.loads((ROOT / "rubric/rubric.json").read_text())["thresholds"]
    if args.counts:
        c = json.loads(pathlib.Path(args.counts).read_text())
    else:
        c = counts_from_pipeline()
        if args.save:
            (ROOT / "results/counts.json").write_text(json.dumps(c, indent=2))
    report(c, metrics(c), thresholds)


if __name__ == "__main__":
    main()
