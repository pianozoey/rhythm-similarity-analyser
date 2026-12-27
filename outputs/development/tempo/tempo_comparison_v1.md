# Tempo comparison v1: blind estimates against tapped tempos

Made 2026-12-27T16:56:46.600314+00:00. Estimates from `outputs/development/tempo/tempo_estimates_v1.json` (SHA-256 `21433329e3a2…`, verified unchanged), which was produced before the tapped tempos were revealed. The estimator was not run again.

The tapped tempos are one listener's natural tempo for each excerpt: an independent human reference, not ground truth. No alternative tempo or uncertainty was recorded with them.

Tolerances, fixed before calculating: tempos match within 4%; a ratio is near-exact within 1% of a simple ratio, approximate within 4%.

## Main estimate

| Recording | Tapped | Status | Main | Error (BPM) | Error (%) | Main / tapped | Tapped offered? |
|---|---|---|---|---|---|---|---|
| dev01 Pachyderm, Drift Away (instrumental) | 88 | ambiguous | 178.90 | +90.90 | +103.29 | 2.033 (nearest 2, +1.65%, approximate) | yes |
| dev02 Josh Woodward, She Dreams in Blue | 90 | no_tempo | — | — | — | — | no |
| dev03 Catharsy, Drift | 110 | clear | 110.13 | +0.13 | +0.12 | 1.001 (nearest 1, +0.12%, near-exact) | yes |
| dev04 The Freak Fandango Orchestra, No means no | 78 | clear | 148.44 | +70.44 | +90.31 | 1.903 (nearest 2, -4.85%, none) | no |

## Candidates nearest the tapped tempo, its double and its half

Score share is the candidate's score divided by the main estimate's (or, with no tempo, the best peak's). Offered means main estimate or alternative.

| Recording | Target | Nearest candidate | Off target (%) | Origin | Repetition (acf) | Score share | Offered? |
|---|---|---|---|---|---|---|---|
| dev01 | tapped | 86.87 | -1.29 | peak | 0.301 | 99% | yes |
| dev01 | 2 x tapped | 178.90 | +1.65 | peak | 0.183 | 100% | yes |
| dev01 | tapped / 2 | 43.06 | -2.13 | peak | 0.137 | 8% | no |
| dev02 | tapped | 90.56 | +0.62 | peak | 0.145 | 100% | no |
| dev02 | 2 x tapped | 179.20 | -0.45 | peak | 0.156 | 99% | no |
| dev02 | tapped / 2 | 45.28 | +0.62 | derived | 0.037 | 22% | no |
| dev03 | tapped | 110.13 | +0.12 | peak | 0.417 | 100% | yes |
| dev03 | 2 x tapped | 217.88 | -0.96 | peak | 0.300 | 49% | no |
| dev03 | tapped / 2 | 55.01 | +0.01 | peak | 0.405 | 64% | no |
| dev04 | tapped | 73.93 | -5.22 (outside 4%) | peak | 0.329 | 59% | no |
| dev04 | 2 x tapped | 148.44 | -4.85 (outside 4%) | peak | 0.359 | 100% | yes |
| dev04 | tapped / 2 | 49.26 | +26.31 (outside 4%) | peak | 0.167 | 15% | no |

## Beat tracking (diagnostic only, not a reference)

| Recording | Candidate | Tracked BPM | Tracked vs tapped (%) | Tracker agrees with candidate | Beat coverage |
|---|---|---|---|---|---|
| dev01 | 178.90 (main) | 178.21 | +102.51 | True | 0.53 |
| dev01 | 86.87 | 88.34 | +0.39 | True | 0.70 |
| dev02 | 90.56 | 94.83 | +5.36 | False | 0.97 |
| dev03 | 110.13 (main) | 109.96 | -0.04 | True | 1.00 |
| dev04 | 148.44 (main) | 152.00 | +94.87 | True | 0.98 |
| dev04 | 73.93 | 76.00 | -2.56 | True | 1.00 |

## Summary, kept separate

- **Estimator accuracy** (main estimate within 4% of the tapped tempo): 1 of 4 (dev03).
- **Tempo-level selection** (main estimate at about 2x or 1/2 the tapped tempo): dev01. This is not counted as agreement.
- **Tapped tempo offered** (main or alternative): dev01, dev03.
- **Tapped tempo listed anywhere among the candidates:** dev01, dev02, dev03.
- **Ambiguity detection:** flagged ambiguous: dev01; marked clear but not matching the tapped tempo: dev04; no tempo: dev02.

Four recordings, one listener. These figures describe these excerpts only.
