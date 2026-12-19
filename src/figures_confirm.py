"""
Figure for the confirmatory study (MultiDems paper).

    python -m src.figures_confirm    # -> analysis/figures/confirm/fig_confirm.{pdf,png}

a  rules matched (of 7) per cell, mean with bootstrap 95% CI; random-panel mean as reference line.
   (The pilot runs and the humans' baseline line were dropped from the paper figure, 2026-12-19.)
b  final votes per cell (share of 240), with the human workshop (n = 10) on top.
fig_card: final votes of the same agents under four cards (E3), four settings.
Reads analysis/results/confirm/{cells,e3_card}.csv and the random floor; no model calls.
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
            ticks.append(x)
            labels.append(lab.replace(" 4-bit", ""))
            x += 1
        ax.text(x - 2.0 if fam != "gemma" else x - 2.5, 3.75, name, ha="center", fontsize=FONT["annot"], color=colour)
        x += 0.7
    ax.axhline(float(floor["rules_mean"]), color=PALETTE["grey"], lw=0.8, zorder=1)
    ax.text(6.1, float(floor["rules_mean"]) - 0.08, "random panels (mean)", ha="center", va="top",
            fontsize=FONT["annot"], color=PALETTE["grey"])
    ax.set_xticks(ticks)
    ax.set_xticklabels(labels, rotation=0)
    ax.set_ylim(0.8, 4.0)
    ax.set_xlim(-0.6, x - 0.5)
    ax.set_ylabel("Rules matched (of 7)")
    ax.set_title("a   Rules matching the people", loc="left",
                 fontsize=FONT["title"])

    # b: final votes
    rows = [("People (n = 10)", HUMAN_VOTES)]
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


CARDS = [("baseline_replay", "Original"), ("reversed_order", "Reversed"),
         ("reservations_fourth", "Res. 4th"), ("shuffled_per_agent", "Shuffled")]
CARD_CELLS = [("gemma_q4", "Gemma 4-bit"), ("gemma_q8", "Gemma 8-bit"), ("mistral_q8", "Mistral 8-bit"),
              ("qwen_q8", "Qwen 8-bit")]
SHARE = {"assess_support": "support_share", "assess_support_with_reservations": "support_with_reservations_share",
         "assess_object_no_block": "object_no_block_share", "assess_block": "block_share"}


def card_figure() -> Path:
    """Final votes of the same agents under the four cards, for four settings (E3)."""
    apply_style()
    rows = {(r["cell"], r["condition"]): r for r in csv.DictReader((RES / "confirm" / "e3_card.csv").open())}
    fig, axes = plt.subplots(2, 2, figsize=(3.15, 2.6), sharex=True, sharey=True)
    for ax, (cell, title) in zip(axes.flat, CARD_CELLS):
        for y, (cond, _) in enumerate(reversed(CARDS)):
            left = 0.0
            for k, name, colour in ASSESS:
                w = float(rows[(cell, cond)][SHARE[k]])
                ax.barh(y, w, left=left, color=colour, height=0.72, edgecolor="white", linewidth=0.3)
                left += w
        ax.set_title(title, loc="left", fontsize=FONT["title"])
        ax.set_yticks(range(len(CARDS)))
        ax.set_yticklabels([c[1] for c in reversed(CARDS)])
        ax.set_xlim(0, 1)
        ax.set_xticks([0, 0.5, 1])
        ax.set_xticklabels(["0%", "50%", "100%"])
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in ASSESS]
    fig.legend(handles, [n for _, n, _ in ASSESS], ncol=4, loc="lower center", handlelength=1,
               columnspacing=0.8, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.06, 1, 1), h_pad=0.6, w_pad=0.6)
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"fig_card.{ext}")
    plt.close(fig)
    return FIG / "fig_card.pdf"


if __name__ == "__main__":
    print(main())
    print(card_figure())
