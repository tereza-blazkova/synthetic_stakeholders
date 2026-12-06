# Confirmatory study: results (scored 2026-12-06)

Plan: `analysis/confirmatory_plan.md` (pushed before the first confirmatory call). Outputs
pushed before scoring (9bb4487); scoring code and its operationalisation pushed before it was
run on the real data (7a7e0aa). Full tables: `analysis/results/confirm/summary.md` and CSVs,
made by `python -m src.score_confirm`. n = 20 workshops per cell, seeds 121–140. Agreement
with the human workshop is agreement with one human reference, not validity.

## Predictions

| # | Prediction | Exploratory | Confirmatory [95% CI] | Verdict |
|---|---|---|---|---|
| P1 | Gemma rules matched: 8-bit > 4-bit | +1.25 | +1.40 [1.10, 1.65] | replicated |
| P2 | Gemma rules matched: 16-bit > 4-bit | +1.45 | +1.45 [1.15, 1.70] | replicated |
| P3 | Gemma "with reservations" share lower at 8-bit and 16-bit than 4-bit | 25%, 25% vs 96% | 21%, 30% vs 96% (−75 pp [−87, −60]; −65 pp [−79, −50]) | replicated |
| P4 | Mistral rules matched: 8-bit < 4-bit | −0.85 | −0.35 [−0.65, −0.05] | direction replicated, effect below the 0.5 minimum |
| P5 | Family ordering differs between 4-bit and 8-bit | Q−G sign change | sign change for Gemma−Mistral (−1.25 → +0.50) and Gemma−Qwen (−0.60 → +1.10); all intervals exclude 0 | replicated |
| P6 | Gemma 4-bit, reversed card order: paired votes changed > 50% | 94% | 95% [92%, 98%], 95% toward objection, 0% toward support | replicated |

Five of six replicate; P4 only in direction.

## Cells (rules matched of 7)

| Cell | 4-bit | 8-bit | 16-bit | QAT 4-bit |
|---|---|---|---|---|
| Gemma | 1.35 [1.15, 1.55] | 2.75 [2.55, 2.95] | 2.80 [2.60, 2.95] | 2.95 [2.85, 3.00] |
| Mistral | 2.60 [2.35, 2.85] | 2.25 [2.10, 2.45] | 2.50 [2.25, 2.75] | – |
| Qwen | 1.95 [1.80, 2.10] | 1.65 [1.35, 1.95] | 1.60 [1.40, 1.80] | – |

Random-panel mean 1.66 (range 0–4); the humans' own baseline→endline match 3 of 7.
Human-chosen model selected: 0/20 in every cell except Mistral 8-bit (2/20) and 16-bit (3/20).
No cell has any plain "support" vote.

## Open questions (descriptive, as the plan says)

- **16-bit closer to 8-bit or 4-bit?** Gemma: 8-bit (2.80 vs 2.75 and 1.35). Qwen: 8-bit (1.60
  vs 1.65 and 1.95). Mistral: in between (2.50 vs 2.60 and 2.25).
- **Baseline or endline?** Gemma's precision difference is already in the baseline survey,
  before deliberation (rules matched at baseline 1.30 at 4-bit vs 3.00 at 8-bit and 16-bit),
  as in the exploratory runs. Qwen moves little (1.3–1.4 at baseline). Mistral matches about
  3 at baseline in every cell and loses some during deliberation.
- **E2, Gemma QAT:** on rules matched it resembles 8/16-bit (2.95), on votes it resembles
  standard 4-bit (80% "with reservations", no block). So "4-bit" is not one condition: two
  4-bit builds of the same model differ by 1.6 rules. Caveats: the QAT build is Ollama's
  `Q4_0`, not `q4_K_M`, and it leaves more items unanswered (8.4 of 864 per workshop on
  average, vs 0 for standard 4-bit).
- **E3, card order at other precisions and families:** the near-total flip is specific to
  Gemma 4-bit (95% of votes change). Elsewhere reversed order changes 11–33% of votes, almost
  all toward objection. At Gemma 8/16-bit, `reservations_fourth` and `shuffled_per_agent`
  raise "block" from 16–18% to 40–49%. Mistral never blocks under any card.
- **4-bit cells vs exploratory reference (same models, other seeds and 2 server slots):**
  Gemma 1.35 vs 1.35 (difference 0.00 [−0.35, 0.35]); Qwen 1.95 vs 1.90 (+0.05 [−0.25, 0.35]);
  Mistral 2.60 vs 3.10 (−0.50 [−0.85, −0.10]). The design cannot say whether Mistral's
  difference comes from the seeds or the server setting. It explains most of P4's smaller
  effect: Mistral 8-bit matches the exploratory value exactly (2.25).

## Wording for the paper

"Replicated on fresh seeds": P1, P2, P3, P5, P6. P4: "direction replicated, effect below the
pre-set minimum". Everything under "Open questions" is descriptive.
