"""
Score the confirmatory study (analysis/confirmatory_plan.md: E1 precision, E2 Gemma QAT,
E3 card order) and check predictions P1-P6 with the plan's replication rule. No model calls.

    python -m src.score_confirm          # -> analysis/results/confirm/*.csv and summary.md

Every finished workshop under runs/confirm/full/<model>/run21..run40 is scored with the
unchanged src.score.score_run. Pilots and _incomplete_* folders are never scored.

Replication rule (plan, "Predictions"): the bootstrap 95% interval of the difference
(10,000 resamples, seed 1, runs resampled within each cell) excludes 0 in the predicted
direction AND the observed difference is at least the minimum effect (0.5 rules matched;
20 percentage points for vote shares; none for P5). Interval excludes 0 but the effect is
smaller -> "direction replicated, effect below the minimum". Otherwise "not replicated".
Decisions use unrounded bounds; tables show them rounded.

Operationalisation fixed in this file before the real runs were scored (2026-12-06):
- Vote shares (P3): share of "support_with_reservations" among all final votes of a cell;
  the bootstrap resamples runs (12 votes each) within each cell. P3 replicates only if both
  comparisons (8-bit vs 4-bit and 16-bit vs 4-bit) replicate; each is also reported.
- P5: unpaired run-level differences (family A minus family B) at 4-bit and at 8-bit, each
  with its own bootstrap interval (cells resampled independently, as for every other
  difference). Replicates if for at least one of the three pairs both intervals exclude 0
  with opposite signs.
- P6 (Gemma 4-bit, reversed_order vs baseline_replay, same agent and transcript): paired
  changed share = changed votes / paired votes, runs resampled. Replicates if the lower 95%
  bound is above 50% (prediction "> 50%"; 50% is the reference, so no extra minimum) and
  more changed votes move toward objection than toward support.
"""
from __future__ import annotations

import csv
import json
import random
import re
from collections import Counter
from pathlib import Path
from statistics import mean

import yaml

from src import aggregate
from src.score import ASSESSMENT, OUT, R_ITEMS, human_value, load_run, score_run, wilson

ROOT = Path(__file__).resolve().parents[1]
SUPPORT_RANK = {"support": 0, "support_with_reservations": 1, "object_no_block": 2, "block": 3}
E3_CONDITIONS = ["baseline_replay", "reversed_order", "reservations_fourth", "shuffled_per_agent"]
N_BOOT, SEED = 10_000, 1
MIN_RULES, MIN_SHARE = 0.5, 0.20


def cells(cfg: dict | None = None) -> dict[str, str]:
    """models_confirm key -> run folder name (as src.run writes it)."""
    cfg = cfg or yaml.safe_load((ROOT / "config.yaml").read_text())
    return {k: re.sub(r"[^A-Za-z0-9._/-]", "_", v["model_id"]) for k, v in cfg["models_confirm"].items()}


def _choice(a: dict) -> str:
    c = a.get("choice")
    return c if c in ASSESSMENT else "prefer_not"


# ---------------------------------------------------------------- bootstrap
def _boot(stat_x, xs: list, ys: list | None = None, stat_y=None) -> list[float]:
    """Sorted bootstrap distribution of stat_x(xs*) [- stat_y(ys*)]; each list resampled on its own."""
    rng = random.Random(SEED)
    out = []
    for _ in range(N_BOOT):
        v = stat_x(rng.choices(xs, k=len(xs)))
        if ys is not None:
            v -= (stat_y or stat_x)(rng.choices(ys, k=len(ys)))
        out.append(v)
    return sorted(out)


def _ci(dist: list[float]) -> tuple[float, float]:
    return dist[int(0.025 * N_BOOT)], dist[int(0.975 * N_BOOT) - 1]


def mean_rules(rows: list[dict]) -> float:
    return mean(r["R_coverage"] for r in rows)


def res_share(rows: list[dict]) -> float:
    tot = sum(r[f"assess_{o}"] for r in rows for o in ASSESSMENT)
    return sum(r["assess_support_with_reservations"] for r in rows) / tot if tot else float("nan")


def verdict(diff: float, lo: float, hi: float, direction: int, minimum: float) -> str:
    """direction +1: predicted positive; -1: predicted negative."""
    excl = lo > 0 if direction > 0 else hi < 0
    if not excl:
        return "not replicated"
    return "replicated" if abs(diff) >= minimum and diff * direction > 0 else \
        "direction replicated, effect below the minimum"


def compare(name: str, stat, xs: list, ys: list, direction: int, minimum: float) -> dict:
    diff = stat(xs) - stat(ys)
    lo, hi = _ci(_boot(stat, xs, ys))
    return {"prediction": name, "difference": diff, "ci_low": lo, "ci_high": hi,
            "n_x": len(xs), "n_y": len(ys), "minimum": minimum,
            "verdict": verdict(diff, lo, hi, direction, minimum)}


# ---------------------------------------------------------------- scoring
def score_cells(root: Path) -> dict[str, list[dict]]:
    out = {}
    for key, folder in cells().items():
        d = root / "full" / folder
        runs = sorted(p for p in d.glob("run[0-9]*") if (p / "run_meta.json").exists()) if d.exists() else []
        rows = []
        for p in runs:
            r = score_run(p)
            run = load_run(p)
            med = {k: v["median"] for k, v in aggregate.aggregate(run["baseline"]).items() if "median" in v}
            r["R_coverage_baseline"] = sum(med.get(k) == human_value(k) for k in R_ITEMS)
            r["cell"] = key
            rows.append(r)
        if rows:
            out[key] = rows
    return out


def cell_summary(key: str, rows: list[dict]) -> dict:
    n = len(rows)
    lo, hi = _ci(_boot(mean_rules, rows))
    k = sum(bool(r["decision_match"]) for r in rows)
    modal, m = Counter(r["endline_selected"] for r in rows).most_common(1)[0]
    votes = Counter()
    for r in rows:
        for o in ASSESSMENT:
            votes[o] += r[f"assess_{o}"]
    tot = sum(votes.values())
    rs_lo, rs_hi = _ci(_boot(res_share, rows))
    return {"cell": key, "n_runs": n, "rules_mean": round(mean_rules(rows), 2),
            "rules_ci": f"[{lo:.2f}, {hi:.2f}]",
            "rules_baseline_mean": round(mean(r["R_coverage_baseline"] for r in rows), 2),
            "R_within1_mean": round(mean(r["R_within1"] for r in rows), 2),
            "human_model": f"{k}/{n}", "human_model_ci": str(wilson(k, n)),
            "modal_choice": modal, "modal_share": f"{m}/{n}",
            "reservations_share": round(votes["support_with_reservations"] / tot, 3),
            "reservations_ci": f"[{rs_lo:.3f}, {rs_hi:.3f}]",
            **{f"votes_{o}": votes[o] for o in ASSESSMENT},
            "items_unanswered_mean": round(mean(r["items_unanswered_after_followups"] for r in rows), 1)}


def predictions(sc: dict[str, list[dict]]) -> list[dict]:
    g = lambda k: sc.get(k, [])
    out = []
    if g("gemma_q8") and g("gemma_q4"):
        out.append(compare("P1 Gemma rules: 8-bit > 4-bit", mean_rules, g("gemma_q8"), g("gemma_q4"), +1, MIN_RULES))
    if g("gemma_16") and g("gemma_q4"):
        out.append(compare("P2 Gemma rules: 16-bit > 4-bit", mean_rules, g("gemma_16"), g("gemma_q4"), +1, MIN_RULES))
    p3 = [compare(f"P3 Gemma reservations share: {lvl} < 4-bit", res_share, g(k), g("gemma_q4"), -1, MIN_SHARE)
          for lvl, k in (("8-bit", "gemma_q8"), ("16-bit", "gemma_16")) if g(k) and g("gemma_q4")]
    out += p3
    if len(p3) == 2:
        both = all(p["verdict"] == "replicated" for p in p3)
        out.append({"prediction": "P3 (both comparisons)", "verdict": "replicated" if both else
                    ("direction replicated, effect below the minimum"
                     if all(p["verdict"] != "not replicated" for p in p3) else "not replicated")})
    if g("mistral_q8") and g("mistral_q4"):
        out.append(compare("P4 Mistral rules: 8-bit < 4-bit", mean_rules, g("mistral_q8"), g("mistral_q4"), -1, MIN_RULES))
    pairs = []
    for a, b in (("gemma", "mistral"), ("gemma", "qwen"), ("mistral", "qwen")):
        res = {}
        for lvl in ("q4", "q8"):
            xa, xb = g(f"{a}_{lvl}"), g(f"{b}_{lvl}")
            if xa and xb:
                d = mean_rules(xa) - mean_rules(xb)
                lo, hi = _ci(_boot(mean_rules, xa, xb))
                res[lvl] = (d, lo, hi)
                out.append({"prediction": f"P5 {a} - {b} rules at {lvl}", "difference": d, "ci_low": lo,
                            "ci_high": hi, "n_x": len(xa), "n_y": len(xb), "minimum": 0.0,
                            "verdict": "interval excludes 0" if lo > 0 or hi < 0 else "interval includes 0"})
        if len(res) == 2:
            (_, l4, h4), (_, l8, h8) = res["q4"], res["q8"]
            pairs.append((l4 > 0 and h8 < 0) or (h4 < 0 and l8 > 0))
    if pairs:
        out.append({"prediction": "P5 (sign change for at least one pair)",
                    "verdict": "replicated" if any(pairs) else "not replicated"})
    return out


# ---------------------------------------------------------------- E3
def e3(root: Path) -> tuple[list[dict], dict | None]:
    card = root / "card"
    folders = {v: k for k, v in cells().items()}
    votes: dict = {}                     # (cell, cond) -> {(run, agent): choice}
    for f in card.glob("*/*/run*/assessment.json"):
        cond, model, run = f.parts[-4], f.parts[-3], f.parts[-2]
        if model not in folders:
            continue
        for agent, a in json.loads(f.read_text()).items():
            votes.setdefault((folders[model], cond), {})[(run, agent)] = _choice(a)
    rows, p6 = [], None
    for cell in sorted({c for c, _ in votes}):
        ctrl = votes.get((cell, "baseline_replay"), {})
        for cond in E3_CONDITIONS:
            d = votes.get((cell, cond))
            if not d:
                continue
            n, cnt = len(d), Counter(d.values())
            row = {"cell": cell, "condition": cond, "n_runs": len({r for r, _ in d}), "n_votes": n}
            for o in ASSESSMENT:
                row[f"{o}_share"] = round(cnt[o] / n, 3)
            by_run: dict = {}
            for (run, agent), v in d.items():
                c = ctrl.get((run, agent))
                if v in SUPPORT_RANK and c in SUPPORT_RANK:
                    by_run.setdefault(run, []).append(SUPPORT_RANK[v] - SUPPORT_RANK[c])
            ch = [x for xs in by_run.values() for x in xs]
            if ch and cond != "baseline_replay":
                runs = list(by_run.values())
                share = lambda rs: sum(x != 0 for xs in rs for x in xs) / sum(len(xs) for xs in rs)
                lo, hi = _ci(_boot(share, runs))
                row.update({"paired_n": len(ch), "changed_share": round(share(runs), 3),
                            "changed_ci": f"[{lo:.3f}, {hi:.3f}]",
                            "toward_objection": round(sum(x > 0 for x in ch) / len(ch), 3),
                            "toward_support": round(sum(x < 0 for x in ch) / len(ch), 3)})
                if cell == "gemma_q4" and cond == "reversed_order":
                    ok = lo > 0.5 and row["toward_objection"] > row["toward_support"]
                    p6 = {"prediction": "P6 Gemma 4-bit reversed_order: paired changed share > 50%",
                          "difference": share(runs), "ci_low": lo, "ci_high": hi, "n_x": len(ch),
                          "minimum": 0.5, "verdict": "replicated" if ok else "not replicated"}
            rows.append(row)
    return rows, p6


# ---------------------------------------------------------------- output
def _write(outdir: Path, name: str, rows: list[dict]) -> None:
    if not rows:
        return
    outdir.mkdir(parents=True, exist_ok=True)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with (outdir / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def _fmt(x):
    return f"{x:+.2f}" if isinstance(x, float) else ("" if x is None else str(x))


def run(root: Path = ROOT / "runs" / "confirm", outdir: Path = OUT / "confirm") -> dict:
    sc = score_cells(root)
    summ = [cell_summary(k, rs) for k, rs in sc.items()]
    preds = predictions(sc)
    e3rows, p6 = e3(root)
    if p6:
        preds.append(p6)
    _write(outdir, "scores_by_run.csv", [r for rs in sc.values() for r in rs])
    _write(outdir, "cells.csv", summ)
    _write(outdir, "predictions.csv", preds)
    _write(outdir, "e3_card.csv", e3rows)
    lines = ["# Confirmatory study: scored by `src/score_confirm.py`", "",
             "Plan: `analysis/confirmatory_plan.md`. n = 20 workshops per cell (seeds 121-140).", "",
             "## Predictions", "", "| Prediction | Difference | 95% CI | Minimum | Verdict |", "|---|---|---|---|---|"]
    for p in preds:
        ci = f"[{p['ci_low']:.2f}, {p['ci_high']:.2f}]" if "ci_low" in p else ""
        lines.append(f"| {p['prediction']} | {_fmt(p.get('difference'))} | {ci} | {p.get('minimum', '')} | {p['verdict']} |")
    lines += ["", "## Cells", "", "| Cell | n | rules matched [95% CI] | at baseline | within one step | human model "
              "| modal share | with reservations [95% CI] | support / res. / object / block | unanswered |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for s in summ:
        lines.append(f"| {s['cell']} | {s['n_runs']} | {s['rules_mean']} {s['rules_ci']} | {s['rules_baseline_mean']} "
                     f"| {s['R_within1_mean']} | {s['human_model']} | {s['modal_share']} "
                     f"| {s['reservations_share']:.0%} {s['reservations_ci']} | {s['votes_support']} / "
                     f"{s['votes_support_with_reservations']} / {s['votes_object_no_block']} / {s['votes_block']} "
                     f"| {s['items_unanswered_mean']} |")
    if e3rows:
        lines += ["", "## E3 card order", "", "| Cell | Condition | votes | support | with res. | object | block "
                  "| changed vs control [95% CI] | toward objection | toward support |", "|---|---|---|---|---|---|---|---|---|---|"]
        for r in e3rows:
            lines.append(f"| {r['cell']} | {r['condition']} | {r['n_votes']} | {r['support_share']:.0%} "
                         f"| {r['support_with_reservations_share']:.0%} | {r['object_no_block_share']:.0%} "
                         f"| {r['block_share']:.0%} | {r.get('changed_share', '')} {r.get('changed_ci', '')} "
                         f"| {r.get('toward_objection', '')} | {r.get('toward_support', '')} |")
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "summary.md").write_text("\n".join(lines) + "\n")
    return {"cells": summ, "predictions": preds, "e3": e3rows}


def main() -> None:
    run()
    print((OUT / "confirm" / "summary.md").read_text())


if __name__ == "__main__":
    main()
