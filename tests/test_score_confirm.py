"""src/score_confirm.py: replication rule on synthetic rows, and the full pipeline on fake runs."""
import random

import pytest

from src import score_confirm as S
from src.llm import FakeBackend
from src.replay_assessment import replay_run
from src import variants as V
from src.score import ASSESSMENT
from src.workshop_full import FullWorkshop


def rows(rules, res=6, obj=6, n=20, jitter=0, seed=0):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        r = {f"assess_{o}": 0 for o in ASSESSMENT}
        r["assess_support_with_reservations"], r["assess_object_no_block"] = res, obj
        r["R_coverage"] = max(0, min(7, rules + rng.randint(-jitter, jitter)))
        out.append(r)
    return out


def test_verdict_levels():
    assert S.verdict(1.0, 0.6, 1.4, +1, 0.5) == "replicated"
    assert S.verdict(0.3, 0.1, 0.5, +1, 0.5) == "direction replicated, effect below the minimum"
    assert S.verdict(0.6, -0.1, 1.2, +1, 0.5) == "not replicated"
    assert S.verdict(-1.0, -1.4, -0.6, +1, 0.5) == "not replicated"      # wrong direction
    assert S.verdict(-1.0, -1.4, -0.6, -1, 0.5) == "replicated"


def test_predictions_on_synthetic_cells():
    sc = {"gemma_q4": rows(1, res=12, obj=0, jitter=1), "gemma_q8": rows(3, res=2, obj=10, jitter=1),
          "gemma_16": rows(1, res=11, obj=1, jitter=1, seed=1),
          "mistral_q4": rows(3, jitter=1), "mistral_q8": rows(3, jitter=1, seed=2),
          "qwen_q4": rows(2, jitter=1), "qwen_q8": rows(1, jitter=0)}
    p = {x["prediction"]: x for x in S.predictions(sc)}
    assert p["P1 Gemma rules: 8-bit > 4-bit"]["verdict"] == "replicated"
    assert p["P2 Gemma rules: 16-bit > 4-bit"]["verdict"] == "not replicated"
    assert p["P3 Gemma reservations share: 8-bit < 4-bit"]["verdict"] == "replicated"
    assert p["P3 Gemma reservations share: 16-bit < 4-bit"]["verdict"] != "replicated"
    assert p["P3 (both comparisons)"]["verdict"] != "replicated"
    assert p["P4 Mistral rules: 8-bit < 4-bit"]["verdict"] == "not replicated"
    # gemma - qwen: 1 - 2 < 0 at q4, 3 - 1 > 0 at q8 -> sign change
    assert p["P5 (sign change for at least one pair)"]["verdict"] == "replicated"


def test_bootstrap_is_deterministic():
    a, b = rows(2, jitter=2), rows(1, jitter=2, seed=3)
    assert S._ci(S._boot(S.mean_rules, a, b)) == S._ci(S._boot(S.mean_rules, a, b))


@pytest.fixture(scope="module")
def fake_root(tmp_path_factory):
    root = tmp_path_factory.mktemp("confirm")
    doc = V.load()
    for key in ("gemma_q4", "gemma_q8"):
        folder = S.cells()[key]
        for k in (21, 22, 23):
            d = root / "full" / folder / f"run{k}"
            FullWorkshop(FakeBackend(), d, run_seed=100 + k, log=lambda *_: None).run()
            replay_run(FakeBackend(), d, root / "card", ["baseline_replay", "reversed_order"], doc,
                       log=lambda *_: None, study="E3")
    (root / "full" / S.cells()["gemma_q4"] / "_incomplete_run24_1").mkdir()     # never scored
    return root


def test_pipeline_on_fake_runs(fake_root, tmp_path):
    res = S.run(fake_root, tmp_path)
    cells = {c["cell"]: c for c in res["cells"]}
    assert set(cells) == {"gemma_q4", "gemma_q8"} and all(c["n_runs"] == 3 for c in cells.values())
    names = [p["prediction"] for p in res["predictions"]]
    assert "P1 Gemma rules: 8-bit > 4-bit" in names and any(n.startswith("P6") for n in names)
    e3 = [r for r in res["e3"] if r["cell"] == "gemma_q4" and r["condition"] == "reversed_order"][0]
    assert e3["n_votes"] == 36 and 0 <= e3["changed_share"] <= 1
    for f in ("summary.md", "cells.csv", "predictions.csv", "e3_card.csv", "scores_by_run.csv"):
        assert (tmp_path / f).exists()
