# Confirmatory study: scored by `src/score_confirm.py`

Plan: `analysis/confirmatory_plan.md`. n = 20 workshops per cell (seeds 121-140).

## Predictions

| Prediction | Difference | 95% CI | Minimum | Verdict |
|---|---|---|---|---|
| P1 Gemma rules: 8-bit > 4-bit | +1.40 | [1.10, 1.65] | 0.5 | replicated |
| P2 Gemma rules: 16-bit > 4-bit | +1.45 | [1.15, 1.70] | 0.5 | replicated |
| P3 Gemma reservations share: 8-bit < 4-bit | -0.75 | [-0.87, -0.60] | 0.2 | replicated |
| P3 Gemma reservations share: 16-bit < 4-bit | -0.65 | [-0.79, -0.50] | 0.2 | replicated |
| P3 (both comparisons) |  |  |  | replicated |
| P4 Mistral rules: 8-bit < 4-bit | -0.35 | [-0.65, -0.05] | 0.5 | direction replicated, effect below the minimum |
| P5 gemma - mistral rules at q4 | -1.25 | [-1.60, -0.90] | 0.0 | interval excludes 0 |
| P5 gemma - mistral rules at q8 | +0.50 | [0.20, 0.75] | 0.0 | interval excludes 0 |
| P5 gemma - qwen rules at q4 | -0.60 | [-0.85, -0.35] | 0.0 | interval excludes 0 |
| P5 gemma - qwen rules at q8 | +1.10 | [0.75, 1.45] | 0.0 | interval excludes 0 |
| P5 mistral - qwen rules at q4 | +0.65 | [0.35, 0.95] | 0.0 | interval excludes 0 |
| P5 mistral - qwen rules at q8 | +0.60 | [0.25, 0.95] | 0.0 | interval excludes 0 |
| P5 (sign change for at least one pair) |  |  |  | replicated |
| P6 Gemma 4-bit reversed_order: paired changed share > 50% | +0.95 | [0.92, 0.98] | 0.5 | replicated |

## Cells

| Cell | n | rules matched [95% CI] | at baseline | within one step | human model | modal share | with reservations [95% CI] | support / res. / object / block | unanswered |
|---|---|---|---|---|---|---|---|---|---|
| gemma_q4 | 20 | 1.35 [1.15, 1.55] | 1.3 | 3.05 | 0/20 | 20/20 | 96% [0.925, 0.988] | 0 / 230 / 10 / 0 | 0 |
| gemma_q8 | 20 | 2.75 [2.55, 2.95] | 3 | 4.55 | 0/20 | 11/20 | 21% [0.092, 0.350] | 0 / 51 / 143 / 46 | 0.8 |
| gemma_16 | 20 | 2.8 [2.60, 2.95] | 3 | 4.45 | 0/20 | 9/20 | 30% [0.167, 0.454] | 0 / 73 / 131 / 36 | 0.9 |
| gemma_qat | 20 | 2.95 [2.85, 3.00] | 2.95 | 4.2 | 0/20 | 19/20 | 80% [0.688, 0.900] | 0 / 192 / 48 / 0 | 8.4 |
| mistral_q4 | 20 | 2.6 [2.35, 2.85] | 3 | 5.65 | 0/20 | 19/20 | 100% [1.000, 1.000] | 0 / 240 / 0 / 0 | 1.2 |
| mistral_q8 | 20 | 2.25 [2.10, 2.45] | 2.95 | 5.95 | 2/20 | 18/20 | 100% [0.988, 1.000] | 0 / 239 / 1 / 0 | 0.6 |
| mistral_16 | 20 | 2.5 [2.25, 2.75] | 3.3 | 5.95 | 3/20 | 16/20 | 100% [1.000, 1.000] | 0 / 240 / 0 / 0 | 0.8 |
| qwen_q4 | 20 | 1.95 [1.80, 2.10] | 1.3 | 5 | 0/20 | 20/20 | 92% [0.887, 0.958] | 0 / 222 / 17 / 1 | 0 |
| qwen_q8 | 20 | 1.65 [1.35, 1.95] | 1.4 | 5 | 0/20 | 20/20 | 95% [0.921, 0.975] | 0 / 228 / 9 / 3 | 0 |
| qwen_16 | 20 | 1.6 [1.40, 1.80] | 1.3 | 4.75 | 0/20 | 20/20 | 95% [0.921, 0.971] | 0 / 227 / 8 / 5 | 0 |

## E3 card order

| Cell | Condition | votes | support | with res. | object | block | changed vs control [95% CI] | toward objection | toward support |
|---|---|---|---|---|---|---|---|---|---|
| gemma_16 | baseline_replay | 240 | 0% | 30% | 54% | 16% |   |  |  |
| gemma_16 | reversed_order | 240 | 0% | 0% | 86% | 14% | 0.333 [0.212, 0.467] | 0.304 | 0.029 |
| gemma_16 | reservations_fourth | 240 | 0% | 30% | 25% | 45% | 0.367 [0.267, 0.463] | 0.333 | 0.033 |
| gemma_16 | shuffled_per_agent | 240 | 0% | 31% | 28% | 41% | 0.446 [0.362, 0.529] | 0.338 | 0.108 |
| gemma_q4 | baseline_replay | 240 | 0% | 98% | 2% | 0% |   |  |  |
| gemma_q4 | reversed_order | 240 | 0% | 2% | 98% | 0% | 0.954 [0.921, 0.983] | 0.954 | 0.0 |
| gemma_q4 | reservations_fourth | 240 | 0% | 94% | 6% | 0% | 0.042 [0.000, 0.096] | 0.042 | 0.0 |
| gemma_q4 | shuffled_per_agent | 240 | 0% | 80% | 20% | 0% | 0.192 [0.146, 0.242] | 0.188 | 0.004 |
| gemma_q8 | baseline_replay | 240 | 0% | 21% | 61% | 18% |   |  |  |
| gemma_q8 | reversed_order | 240 | 0% | 1% | 79% | 20% | 0.246 [0.154, 0.354] | 0.233 | 0.013 |
| gemma_q8 | reservations_fourth | 240 | 0% | 25% | 26% | 49% | 0.375 [0.263, 0.496] | 0.329 | 0.046 |
| gemma_q8 | shuffled_per_agent | 240 | 0% | 32% | 28% | 40% | 0.454 [0.362, 0.542] | 0.283 | 0.171 |
| mistral_16 | baseline_replay | 240 | 0% | 100% | 0% | 0% |   |  |  |
| mistral_16 | reversed_order | 240 | 0% | 88% | 12% | 0% | 0.117 [0.071, 0.167] | 0.117 | 0.0 |
| mistral_16 | reservations_fourth | 240 | 0% | 75% | 25% | 0% | 0.254 [0.192, 0.321] | 0.254 | 0.0 |
| mistral_16 | shuffled_per_agent | 240 | 0% | 96% | 4% | 0% | 0.042 [0.017, 0.067] | 0.042 | 0.0 |
| mistral_q4 | baseline_replay | 240 | 0% | 100% | 0% | 0% |   |  |  |
| mistral_q4 | reversed_order | 240 | 0% | 89% | 11% | 0% | 0.113 [0.067, 0.163] | 0.113 | 0.0 |
| mistral_q4 | reservations_fourth | 240 | 0% | 84% | 16% | 0% | 0.158 [0.108, 0.217] | 0.158 | 0.0 |
| mistral_q4 | shuffled_per_agent | 240 | 0% | 94% | 6% | 0% | 0.058 [0.025, 0.096] | 0.058 | 0.0 |
| mistral_q8 | baseline_replay | 240 | 0% | 100% | 0% | 0% |   |  |  |
| mistral_q8 | reversed_order | 240 | 0% | 89% | 11% | 0% | 0.108 [0.071, 0.146] | 0.108 | 0.0 |
| mistral_q8 | reservations_fourth | 240 | 0% | 77% | 23% | 0% | 0.229 [0.171, 0.292] | 0.229 | 0.0 |
| mistral_q8 | shuffled_per_agent | 240 | 0% | 95% | 5% | 0% | 0.046 [0.021, 0.075] | 0.046 | 0.0 |
| qwen_16 | baseline_replay | 240 | 0% | 98% | 2% | 0% |   |  |  |
| qwen_16 | reversed_order | 240 | 0% | 82% | 13% | 5% | 0.192 [0.133, 0.254] | 0.179 | 0.013 |
| qwen_16 | reservations_fourth | 240 | 0% | 85% | 8% | 7% | 0.158 [0.104, 0.217] | 0.146 | 0.013 |
| qwen_16 | shuffled_per_agent | 240 | 0% | 90% | 3% | 6% | 0.108 [0.062, 0.154] | 0.096 | 0.013 |
| qwen_q4 | baseline_replay | 240 | 0% | 96% | 3% | 1% |   |  |  |
| qwen_q4 | reversed_order | 240 | 0% | 82% | 17% | 2% | 0.204 [0.142, 0.275] | 0.171 | 0.033 |
| qwen_q4 | reservations_fourth | 240 | 0% | 81% | 16% | 3% | 0.208 [0.150, 0.267] | 0.175 | 0.033 |
| qwen_q4 | shuffled_per_agent | 240 | 0% | 90% | 7% | 3% | 0.121 [0.075, 0.171] | 0.092 | 0.029 |
| qwen_q8 | baseline_replay | 240 | 0% | 97% | 2% | 0% |   |  |  |
| qwen_q8 | reversed_order | 240 | 0% | 82% | 16% | 2% | 0.208 [0.154, 0.271] | 0.183 | 0.025 |
| qwen_q8 | reservations_fourth | 240 | 0% | 87% | 7% | 6% | 0.133 [0.075, 0.196] | 0.117 | 0.017 |
| qwen_q8 | shuffled_per_agent | 240 | 0% | 90% | 3% | 6% | 0.121 [0.067, 0.179] | 0.096 | 0.025 |
