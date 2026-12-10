"""
Figure for the confirmatory study (MultiDems paper).

    python -m src.figures_confirm    # -> analysis/figures/confirm/fig_confirm.{pdf,png}

a  rules matched (of 7) per cell, mean with bootstrap 95% CI (filled), next to the exploratory
   runs of the same model (hollow, seeds 101-120); random-panel mean and the humans' own
   baseline-vs-endline match as reference lines.
b  final votes per cell (share of 240), with the human workshop (n = 10) on top.
Reads analysis/results/confirm/cells.csv and the exploratory result files; no model calls.
"""
from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.figures import ASSESS
from src.paper_style import FONT, PALETTE, apply_style

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "analysis" / "results"
FIG = ROOT / "analysis" / "figures" / "confirm"
FAM = {"qwen": ("Qwen 3.5 27B", "#6B4EE6", "o"), "gemma": ("Gemma 3 27B", "#1A9BE8", "s"),
       "mistral": ("Mistral Small 3.2 24B", "#FA520F", "^")}
LEVELS = [("q4", "4-bit"), ("q8", "8-bit"), ("16", "16-bit"), ("qat", "QAT 4-bit")]
# exploratory means (seeds 101-120): reference runs (4-bit) and post-review B4 (8-bit, Gemma 16-bit)
EXPLORATORY = {"gemma_q4": 1.35, "gemma_q8": 2.6, "gemma_16": 2.8, "mistral_q4": 3.1, "mistral_q8": 2.25,
               "qwen_q4": 1.9, "qwen_q8": 1.65}
HUMAN_VOTES = {"assess_support": 4, "assess_support_with_reservations": 2, "assess_object_no_block": 2,
               "assess_block": 2}       # workshop records, n = 10 (inputs/human_ground_truth.yaml)


def _ci(s: str) -> tuple[float, float]:
    a, b = s.strip("[]").split(",")
    return float(a), float(b)


def main() -> Path:
    apply_style()
    cells = {r["cell"]: r for r in csv.DictReader((RES / "confirm" / "cells.csv").open())}
    floor = next(csv.DictReader((RES / "post_review" / "a1_random_floor.csv").open()))
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(6.3, 2.3), gridspec_kw={"width_ratios": [1.15, 1]})

    # a: rules matched
    x, ticks, labels = 0.0, [], []
    for fam in ("gemma", "mistral", "qwen"):
        name, colour, marker = FAM[fam]
        for lvl, lab in LEVELS:
            key = f"{fam}_{lvl}"
            if key not in cells:
                continue
            m, (lo, hi) = float(cells[key]["rules_mean"]), _ci(cells[key]["rules_ci"])
            ax.errorbar([x], [m], yerr=[[m - lo], [hi - m]], fmt=marker, color=colour, ms=4.5,
                        elinewidth=1.0, capsize=0, zorder=3)
            if key in EXPLORATORY:
                ax.scatter([x + 0.28], [EXPLORATORY[key]], marker=marker, s=14, facecolors="white",
                           edgecolors=colour, linewidths=0.8, zorder=3)
            ticks.append(x)
            labels.append(lab.replace(" 4-bit", ""))
            x += 1
        ax.text(x - 2.0 if fam != "gemma" else x - 2.5, 3.75, name, ha="center", fontsize=FONT["annot"], color=colour)
        x += 0.7
    ax.axhline(float(floor["rules_mean"]), color=PALETTE["grey"], lw=0.8, zorder=1)
    ax.axhline(3, color=PALETTE["ink"], lw=0.8, ls=(0, (3, 2)), zorder=1)
    ax.text(6.1, float(floor["rules_mean"]) - 0.08, "random panels (mean)", ha="center", va="top",
            fontsize=FONT["annot"], color=PALETTE["grey"])
    ax.text(x - 0.6, 3.06, "humans, baseline vs endline", ha="right", va="bottom",
            fontsize=FONT["annot"], color=PALETTE["ink"])
    ax.set_xticks(ticks)
    ax.set_xticklabels(labels, rotation=0)
    ax.set_ylim(0.8, 4.0)
    ax.set_xlim(-0.6, x - 0.5)
    ax.set_ylabel("Rules matching the humans (of 7)")
    ax.set_title("a   Rules matched. Filled = confirmatory, hollow = exploratory", loc="left",
                 fontsize=FONT["title"])

    # b: final votes
    rows = [("Humans (n = 10)", HUMAN_VOTES)]
    for fam in ("gemma", "mistral", "qwen"):
        for lvl, lab in LEVELS:
            key = f"{fam}_{lvl}"
            if key in cells:
                rows.append((f"{FAM[fam][0].split()[0]} {lab}", {k: int(cells[key][f"votes_{k[7:]}"]) for k, _, _ in ASSESS}))
    for y, (lab, v) in enumerate(reversed(rows)):
        tot, left = sum(v.values()), 0.0
        for k, name, colour in ASSESS:
            w = v[k] / tot
            bx.barh(y, w, left=left, color=colour, height=0.72, edgecolor="white", linewidth=0.3,
                    label=name if y == 0 else None)
            left += w
    bx.set_yticks(range(len(rows)))
    bx.set_yticklabels([r[0] for r in reversed(rows)])
    bx.set_xlim(0, 1)
    bx.set_xticks([0, 0.5, 1])
    bx.set_xticklabels(["0%", "50%", "100%"])
    bx.set_title("b   Final votes", loc="left", fontsize=FONT["title"])
    bx.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.45, -0.1), handlelength=1, columnspacing=0.8)
    fig.tight_layout(w_pad=1.5)
    FIG.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_confirm.{ext}")
    plt.close(fig)
    return FIG / "fig_confirm.pdf"


if __name__ == "__main__":
    print(main())
