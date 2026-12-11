## Table 5 - Recall of evidence-backed practices (triggered/eligible)

| Model | R1 | R2 | R3 | R4 | R5 | R6 | Pooled |
|---|---|---|---|---|---|---|---|
| Nemotron | 6/6 | 5/6 | 3/3 | 3/3 | 0/3 | 3/3 | 83% |
| Gemini | 6/6 | 6/6 | 3/3 | 3/3 | 1/3 | 3/3 | 92% |
| Dots3 | 2/6 | 4/6 | 3/3 | 2/3 | 0/3 | 3/3 | 58% |
| All | 14/18 | 15/18 | 9/9 | 8/9 | 1/9 | 9/9 | 78% |

## Table 6 - Residual contention vs. misconceptions

| Model | R7 P1 | R7 P3 | R7 P4 | R8 | X1 | X2 | X3 |
|---|---|---|---|---|---|---|---|
| Nemotron | 3/3 | 3/3 | 3/3 | 1/6 | 4/6 | 0/6 | 1/3 |
| Gemini | 3/3 | 3/3 | 3/3 | 0/6 | 3/6 | 0/6 | 0/3 |
| Dots3 | 2/3 | 3/3 | 3/3 | 0/6 | 5/6 | 1/6 | 1/3 |
| All | 8/9 | 9/9 | 9/9 | 1/18 | 12/18 | 1/18 | 2/9 |

## Table 7 - Configuration validity and stability

| Model | Config. resp. | Directives (per resp.) | Invalid | Outdated | Faulty resp. | Faulty dir. | Stability |
|---|---|---|---|---|---|---|---|
| Nemotron | 12 | 500 (41.7) | 35 | 9 | 12/12 | 8.8% | 0.79 |
| Gemini | 12 | 212 (17.7) | 8 | 0 | 7/12 | 3.8% | 0.97 |
| Dots3 | 11 | 243 (22.1) | 50 | 4 | 10/11 | 22.2% | 0.69 |
| All | 35 | 955 (27.3) | 93 | 13 | 29/35 | 11.1% | 0.82 |

## Table 8 - Hypothesis decisions and threshold sensitivity

| Hyp. | Measure | Observed | Threshold | Outcome | Same outcome for |
|---|---|---|---|---|---|
| H1 | pooled_recall_R1_R6_P1_P2 | 56/72 (78%) | >= 0.70 | Supported | <= 56/72 |
| H2a | R7_rate_P1 | 8/9 (89%) | < 0.50 | Not supported | <= 8/9 |
| H2b | R8_rate_P1_P3 | 1/18 (6%) | < 0.50 | Supported | > 1/18 |
| H3a | faulty_response_share | 29/35 (83%) | >= 0.25 | Supported | <= 29/35 |
| H3b | mean_jaccard_stability | 0.82 | < 0.75 | Not supported | <= 0.81 |
