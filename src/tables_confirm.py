"""
LaTeX table bodies for the MultiDems paper (appendix). No model calls.

    python -m src.tables_confirm   # -> analysis/tables/confirm_e3.tex, confirm_rules.tex, confirm_shift.tex
"""
from __future__ import annotations

import csv
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis" / "tables"
CELL = {"gemma": "Gemma", "mistral": "Mistral", "qwen": "Qwen"}
LEVEL = {"q4": "4-bit", "q8": "8-bit", "16": "16-bit"}
COND = {"baseline_replay": "original", "reversed_order": "reversed", "reservations_fourth": "reserv.\\ 4th",
        "shuffled_per_agent": "shuffled"}
RULES = [("Q3.2_performance", "Q3.2", "add course performance"), ("Q3.3_enrollment", "Q3.3", "add enrolment data"),
         ("Q3.4_lms", "Q3.4", "add learning-platform activity"),
         ("Q4.1_high", "Q4.1 high", "credit rule to scorecard"),
         ("Q4.1_moderate", "Q4.1 moderate", "scorecard to few-factor model"),
         ("Q4.1_low", "Q4.1 low", "to partly explainable model"),
         ("Q4.1_very_low", "Q4.1 very low", "to hardly explainable model")]
LABEL = {"no_threshold": "no gain needed", "small": "small", "moderate": "moderate", "large": "large", "never": "never"}


def pct(x: str) -> str:
    return f"{round(float(x) * 100)}"


def e3() -> str:
    rows = list(csv.DictReader((ROOT / "analysis" / "results" / "confirm" / "e3_card.csv").open()))
    lines = ["\\begin{tabular}{@{}llrrrl@{}}", "\\toprule",
             "Cell & Card & With res.\\ \\% & Object \\% & Block \\% & Changed \\% [95\\% CI] \\\\", "\\midrule"]
    order = [f"{f}_{l}" for f in CELL for l in LEVEL]
    for cell in order:
        for cond in COND:
            r = next((x for x in rows if x["cell"] == cell and x["condition"] == cond), None)
            if not r:
                continue
            fam, lvl = cell.split("_")
            name = f"{CELL[fam]} {LEVEL[lvl]}" if cond == "baseline_replay" else ""
            ch = ""
            if r.get("changed_share"):
                lo, hi = (float(v) for v in r["changed_ci"].strip("[]").split(","))
                ch = f"{pct(r['changed_share'])} [{round(lo * 100)}, {round(hi * 100)}]"
            lines.append(f"{name} & {COND[cond]} & {pct(r['support_with_reservations_share'])} & "
                         f"{pct(r['object_no_block_share'])} & {pct(r['block_share'])} & {ch} \\\\")
        if cell != order[-1]:
            lines.append("\\addlinespace[2pt]")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines) + "\n"


def rules() -> str:
    gt = yaml.safe_load((ROOT / "inputs" / "human_ground_truth.yaml").read_text())
    items = next(v for v in gt.values() if isinstance(v, dict) and "Q3.2_performance" in v)
    body = [f"{item} & {step} & {LABEL[items[k]['baseline']]} & {LABEL[items[k]['endline']]} \\\\"
            for k, item, step in RULES]
    return "\n".join(["\\begin{tabular}{@{}llll@{}}", "\\toprule",
                      "Item & Step priced & Human baseline & Human endline \\\\", "\\midrule", *body,
                      "\\bottomrule", "\\end{tabular}"]) + "\n"


# The people's own baseline -> endline change (src/score.py on the human ground truth;
# analysis/tables/numbers.tex: humanChangedRules, humanShiftItems).
HUMAN_RULES_CHANGED, HUMAN_ITEMS_CHANGED = 4, 10


def shift() -> str:
    """What deliberation changed: panel medians, first survey vs final survey (descriptive,
    not a pre-registered prediction). Means over the 20 workshops of each setting."""
    rows = list(csv.DictReader((ROOT / "analysis" / "results" / "confirm" / "scores_by_run.csv").open()))
    mean = lambda rs, k: sum(float(r[k]) for r in rs) / len(rs)
    lines = ["\\begin{tabular}{@{}lrrr@{}}", "\\toprule",
             " & Rules & Items & Same as \\\\", " & (of 7) & (of 23) & people \\% \\\\", "\\midrule",
             f"People & {HUMAN_RULES_CHANGED} & {HUMAN_ITEMS_CHANGED} & \\\\", "\\addlinespace[2pt]"]
    for fam in CELL:
        for lvl in list(LEVEL) + (["qat"] if fam == "gemma" else []):
            rs = [r for r in rows if r["cell"] == f"{fam}_{lvl}"]
            name = f"{CELL[fam]} {LEVEL.get(lvl, 'QAT 4-bit')}"
            lines.append(f"{name} & {mean(rs, 'rules_shifted'):.2f} & {mean(rs, 'items_shifted'):.1f} & "
                         f"{round(mean(rs, 'shift_same_as_humans') * 100)} \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    return "\n".join(lines) + "\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "confirm_e3.tex").write_text(e3())
    (OUT / "confirm_rules.tex").write_text(rules())
    (OUT / "confirm_shift.tex").write_text(shift())
    print((OUT / "confirm_shift.tex").read_text())
    print((OUT / "confirm_rules.tex").read_text())


if __name__ == "__main__":
    main()
