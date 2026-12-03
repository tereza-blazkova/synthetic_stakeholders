"""Confirmatory study (analysis/confirmatory_plan.md): run numbers, seeds, models, E3 replay."""
import json
import subprocess
import sys

import pytest
import yaml

from src import variants as V
from src.llm import FakeBackend
from src.replay_assessment import replay_run
from src.run import check_run_numbers, parse_runs
from src.workshop import ROOT
from src.workshop_full import FullWorkshop

CFG = yaml.safe_load((ROOT / "config.yaml").read_text())
DOC = V.load()


def test_confirm_runs_use_seeds_121_to_140():
    runs = parse_runs("21-40", CFG)
    assert [r for r, _ in runs] == [f"run{k}" for k in range(21, 41)]
    assert [s for _, s in runs] == list(range(121, 141))
    assert parse_runs("1-20", CFG) == [(f"run{k:02d}", 100 + k) for k in range(1, 21)]   # unchanged


@pytest.mark.parametrize("spec,tier,ok", [
    ("21-40", "confirm", True), ("pilot", "confirm", True), ("1-20", "confirm", False),
    ("20-21", "confirm", False), ("1-20", "large", True), ("21", "large", False),
    ("pilot", "post_review", True), ("15-25", "post_review", False)])
def test_run_numbers_are_kept_apart(spec, tier, ok):
    if ok:
        check_run_numbers(spec, tier)
    else:
        with pytest.raises(SystemExit):
            check_run_numbers(spec, tier)


def test_confirm_models_cover_the_design():
    m = CFG["models_confirm"]
    for fam in ("gemma", "mistral", "qwen"):
        assert {f"{fam}_q4", f"{fam}_q8", f"{fam}_16"} <= set(m)
    assert "gemma_qat" in m
    # 4-bit and 8-bit cells use exactly the models (and digests) of the earlier runs
    earlier = {v["model_id"]: v["digest"] for sec in ("models_large", "models_post_review")
               for v in CFG[sec].values()}
    for key, v in m.items():
        if key.endswith(("_q4", "_q8")):
            assert earlier[v["model_id"]] == v["digest"], key


def test_confirm_tier_refuses_other_options():
    r = subprocess.run([sys.executable, "-m", "src.run", "--backend", "fake", "--tier", "confirm",
                        "--protocol", "lite", "--run", "21"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode != 0 and "full protocol only" in r.stderr


@pytest.fixture(scope="module")
def source(tmp_path_factory):
    d = tmp_path_factory.mktemp("src") / "fake" / "run21"
    FullWorkshop(FakeBackend(), d, run_seed=121, log=lambda *_: None).run()
    return d


def test_e3_replay_uses_its_own_seeds(source, tmp_path):
    conds = ["baseline_replay", "reversed_order"]
    replay_run(FakeBackend(), source, tmp_path / "e3", conds, DOC, log=lambda *_: None, study="E3")
    replay_run(FakeBackend(), source, tmp_path / "b1", conds, DOC, log=lambda *_: None)
    for cond in conds:
        e3 = json.loads((tmp_path / "e3" / cond / "fake" / "run21" / "replay_meta.json").read_text())
        b1 = json.loads((tmp_path / "b1" / cond / "fake" / "run21" / "replay_meta.json").read_text())
        assert e3["study"] == "confirm_E3_card" and e3["seed_rule"].startswith("int(sha256('E3|")
        assert b1["study"] == "post_review_B1_card"
        seeds = lambda root: [json.loads(l)["request"]["seed"]          # fake backend: top-level seed
                              for l in (tmp_path / root / cond / "fake" / "run21" / "calls.jsonl").open()]
        assert set(seeds("e3")).isdisjoint(seeds("b1"))


def test_interrupted_confirm_run_is_redone_not_skipped(tmp_path, monkeypatch):
    from src import run as R
    for f in ("config.yaml",):
        (tmp_path / f).write_text((ROOT / f).read_text())
    d = tmp_path / "runs/confirm/full/_fake/run21"
    d.mkdir(parents=True)
    (d / "calls.jsonl").write_text("{}\n")                 # interrupted: no run_meta.json
    monkeypatch.setattr(R, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["run", "--backend", "fake", "--tier", "confirm",
                                      "--protocol", "full", "--run", "21"])
    R.main()
    assert (d / "run_meta.json").exists()
    assert len(list(d.parent.glob("_incomplete_run21_*"))) == 1
