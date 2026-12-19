# Confirmatory plan: weight precision and ballot order (fixed before any confirmatory call)

Written 2026-11-25 by Claude for Tereza; conditions and seeds approved by Tereza on 2026-11-25.
To be committed **before the first confirmatory model call**, so the commit date records that
the plan came first. Any change after that call is logged at the bottom with date and reason.

## Why

The post-review runs (`analysis/post_review_plan.md`, exploratory) found that weight precision
moved results by about as much as the choice of model family, and that the order of options
on the final card moved Gemma's votes. Those runs have three weaknesses:

1. The comparison with 4-bit was not made on equal terms: the 4-bit reference runs and the
   8-bit runs were made in different jobs with different server settings (parallel slots).
2. 16-bit was run for Gemma only, and was added after seeing results.
3. The card order was replayed on 4-bit workshops only.

This study repeats the comparison on fresh seeds, under one setting for every cell, with
predictions written down first.

## Design

All runs: full protocol (`inputs/materials/facilitator_script.yaml`), the original personas,
Ollama 0.30.11, temperature 1.0, reasoning off, `gpu.num_ctx` 65536, `sampling.max_output_tokens`
4000, the same prompts, aggregation, rule applier and scoring as the reference setting.
**Every Ollama server processes one request at a time** (`OLLAMA_NUM_PARALLEL=1`; the
exploratory reference runs used 2, the later ones various numbers of slots); several servers may share a GPU (CUDA MPS). Speed settings change only speed.
Seeds: runs 21–40 = seeds 121–140, the same 20 seeds in every cell (matched speaking orders).
Models: `config.yaml` → `models_confirm`, digests pinned before the main runs.

| Exp. | Cells | Workshops |
|---|---|---|
| **E1** precision | {Gemma 3 27B, Mistral Small 3.2 24B, Qwen 3.5 27B} × {4-bit `q4_K_M`, 8-bit `q8_0`, 16-bit} | 9 × 20 = 180 |
| **E2** second 4-bit build | Gemma 3 27B quantisation-aware 4-bit (`gemma3:27b-it-qat`) | 20 |
| **E3** card order | final-assessment replay of every E1 workshop under 4 card conditions | 9 × 20 × 4 replays |

16-bit is BF16 for Gemma and Qwen and FP16 for Mistral (the tags Ollama provides).
E3 conditions, unchanged from `inputs/variants/card_variants.yaml`: `baseline_replay` (control),
`reversed_order`, `reservations_fourth`, `shuffled_per_agent`. Same replay rules as B1
(`src/replay_assessment.py --tier confirm`), seeds tagged `E3`.

Pilots: one pilot workshop (seed 100) for each model not run before (Gemma QAT, Mistral 16-bit,
Qwen 16-bit), checked for answer rates and timing. Pilots are never scored.

Order of work: Gemma cells (E1 Gemma, E2) first, then Mistral and Qwen, then E3. Within a model,
runs go in seed order. **Stopping rule, independent of results:** if GPU hours run out, E3 is
cut first (keep `baseline_replay` and `reversed_order`), then Qwen 16-bit. Cells are never
stopped part-way because of what their results look like; a cell that is incomplete at the
deadline is reported with its n.

## Outcomes

- **Primary:** rules matched of 7 (`R_coverage`, unchanged from the pre-registered checklist).
- **Secondary:** share of "support with reservations" among final votes; vote distribution;
  human model chosen (k/20); modal-choice share; `R_within1`.
- **E3:** share of each option per card condition; paired change against `baseline_replay`
  (same agent, same transcript).

## Predictions (from the exploratory runs; written before any confirmatory call)

A prediction **replicates** if the bootstrap 95% interval of the difference (10,000 resamples,
seed 1, runs resampled within each cell) excludes 0 in the predicted direction **and** the
observed difference is at least the minimum effect below. Minimum effects: **0.5 rules matched**
(the largest change that rewording the personas produced in the exploratory runs: Mistral, −0.5)
and **20 percentage points** for vote shares. An interval that excludes 0 with a smaller
difference is reported as "direction replicated, effect below the minimum".

| # | Prediction | Exploratory estimate |
|---|---|---|
| P1 | Gemma: rules matched higher at 8-bit than at 4-bit | +1.25 [0.9, 1.6] |
| P2 | Gemma: rules matched higher at 16-bit than at 4-bit | +1.45 [1.1, 1.75] |
| P3 | Gemma: "with reservations" share lower at 8-bit and at 16-bit than at 4-bit | 25%, 25% vs 96% |
| P4 | Mistral: rules matched lower at 8-bit than at 4-bit | −0.85 [−1.2, −0.5] |
| P5 | The ordering of the families by rules matched differs between 4-bit and 8-bit | 4-bit M > Q > G; 8-bit G > M > Q |
| P6 | Gemma 4-bit: `reversed_order` moves votes from "with reservations" to "object" (paired share changed > 50%) | 94% changed |

P5 replicates if, for at least one pair of families, the difference in rules matched (family A
minus family B, same seeds) has a bootstrap 95% interval that excludes 0 at 4-bit and at 8-bit
with **opposite signs**. The 0.5-rule minimum does not apply to P5. (Replaces an
earlier wording that required non-overlapping intervals of the cell means, which the exploratory
data themselves would probably not have met; changed 2026-12-03 before any confirmatory call.)

**Open questions (no prediction; reported descriptively):**
- Qwen at 8-bit vs 4-bit (exploratory −0.25 [−0.65, 0.15]); Mistral and Qwen at 16-bit.
- Is the 16-bit cell closer to 8-bit than to 4-bit for each family? (Gemma: yes in the exploratory runs.)
- E2: which Gemma cell does the QAT build resemble, on rules matched and on vote shares?
- E3: does the order effect appear at 8-bit and 16-bit, and for Mistral and Qwen?
- Whether precision differences already show in the baseline survey (before deliberation) or
  only at endline (A4 analysis repeated per cell).
- Agreement of the 4-bit cells with the exploratory reference runs (same models, other seeds).

## Analysis rules

- Descriptive; n = 20 per cell. Means with bootstrap 95% intervals, proportions with Wilson
  intervals. No significance tests and no correction beyond reporting all six predictions.
- Confirmatory cells are analysed on their own. The exploratory runs (seeds 101–120) are
  shown next to them but never pooled into the confirmatory estimates.
- Agreement with the human workshop is "agreement with one human reference", never validity.
- Paper wording: "replicated on fresh seeds" only for predictions meeting the rule above;
  everything else is "exploratory" or "not replicated".
- Scoring code for the confirm tier is added to `src/score_post_review.py` (or a sibling)
  using the unchanged `src.score.score_run`; it is written and tested on fake runs before
  the real runs are scored.

## Not part of this plan

Frontier models through APIs (needs a new backend and Tereza's decision); option order in the
baseline and endline surveys; other deliberation tasks. Each would get its own addendum before
any call.

## Change log
- 2026-12-03, before any confirmatory call: (1) added minimum effects (0.5 rules, 20 percentage
  points) to the replication rule; (2) rewrote the P5 rule as a pairwise sign change (see P5). Reason:
  review of the plan with Tereza; the first P5 wording was unlikely to be met even by the
  exploratory data, and a bare "interval excludes 0" accepts trivial differences.
- 2026-12-03, before any confirmatory call: corrected the description of the reference runs. Their
  servers had 2 parallel slots (`ucloud/run_ucloud.sh main`), not 1. The confirmatory setting
  (1 slot in every cell) is unchanged. `src/run.py` now redoes interrupted confirmatory workshops
  (moved to `_incomplete_*`, never scored) instead of skipping them.
- 2026-12-03, before any confirmatory call (approved by Tereza): the 0.5-rule minimum no longer applies
  to P5. Reason: in the exploratory data only Qwen vs Gemma meets the sign change (4-bit +0.55
  [0.15, 0.95], 8-bit -0.95 [-1.3, -0.6]), so the minimum would make P5 depend on 0.05 rules.
  Also noted before any call, from the exploratory logs: Mistral at 8-bit matches fewer rules
  exactly (2.25 vs 3.1) but more within one step (6.0 vs 5.5), so P4 is about exact matches only.
- 2026-12-06, after the runs and before any scoring (outputs pushed in 9bb4487 first): scoring
  code `src/score_confirm.py` (replaces "added to `src/score_post_review.py` (or a sibling)").
  Details the plan left open, fixed in that file before the real runs were scored: vote-share
  bootstraps resample runs (12 votes each); P3 replicates only if both 8-bit and 16-bit comparisons
  replicate; P5 uses unpaired differences with cells resampled independently, like every other
  difference; P6 replicates if the lower 95% bound of the paired changed share (runs resampled) is
  above 50% and more changed votes move toward objection than toward support. Interval decisions
  use unrounded bounds.
- 2026-12-19, after scoring (Tereza): CatBoost removed from the candidate models (`src/rule_applier.py`,
  low explainability tier now XGBoost only), to match the human workshop paper, which dropped it so
  that each explainability level has one model. Re-scoring all 200 confirmatory workshops and the
  2,000 random panels without CatBoost gave identical results (every `scores_by_run.csv` value,
  `cells.csv`, `predictions.csv`, `e3_card.csv`; random floor 1.66 rules, human model 13.9%), because
  no panel had selected CatBoost. The rows stay in `inputs/metrics_2021.csv` as copied source data.

