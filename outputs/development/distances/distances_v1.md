# Distances between the development recordings (v1)

Written by `scripts/distances_development.py`. Methods and limits are in
`docs/distances.md`. A dash means the distance cannot be computed. Distances
from different methods are in different units and cannot be compared.

## Summary features and standardisation

| Feature | dev01 | dev02 | dev03 | dev04 | Mean | Standard deviation | Fitted on |
|---|---|---|---|---|---|---|---|
| log2_tempo | 7.483 | – | 6.783 | 7.214 | 7.160 | 0.2882 | dev01, dev03, dev04 |
| density_per_s | 2.000 | 4.850 | 5.550 | 4.250 | 4.162 | 1.331 | dev01, dev02, dev03, dev04 |
| density_variation | 0.8660 | 0.7433 | 0.9341 | 0.8732 | 0.8542 | 0.06925 | dev01, dev02, dev03, dev04 |
| periodicity_strength | 0.4737 | 0.1562 | 0.7213 | 0.3590 | 0.4275 | 0.2042 | dev01, dev02, dev03, dev04 |

## summary_with_tempo, raw, euclidean

|  | dev01 | dev02 | dev03 | dev04 | Nearest to farthest |
|---|---|---|---|---|---|
| dev01 | 0 | – | 3.627 | 2.269 | dev04, dev03 |
| dev02 | – | – | – | – | – |
| dev03 | 3.627 | – | 0 | 1.418 | dev04, dev01 |
| dev04 | 2.269 | – | 1.418 | 0 | dev03, dev01 |

dev02: missing log2_tempo.

## summary_with_tempo, raw, cosine

|  | dev01 | dev02 | dev03 | dev04 | Nearest to farthest |
|---|---|---|---|---|---|
| dev01 | 0 | – | 0.08752 | 0.03623 | dev04, dev03 |
| dev02 | – | – | – | – | – |
| dev03 | 0.08752 | – | 0 | 0.01232 | dev04, dev01 |
| dev04 | 0.03623 | – | 0.01232 | 0 | dev03, dev01 |

dev02: missing log2_tempo.

## summary_with_tempo, standardised, euclidean

|  | dev01 | dev02 | dev03 | dev04 | Nearest to farthest |
|---|---|---|---|---|---|
| dev01 | 0 | – | 3.931 | 2.015 | dev04, dev03 |
| dev02 | – | – | – | – | – |
| dev03 | 3.931 | – | 0 | 2.666 | dev04, dev01 |
| dev04 | 2.015 | – | 2.666 | 0 | dev01, dev03 |

dev02: missing log2_tempo.

## summary_with_tempo, standardised, cosine

|  | dev01 | dev02 | dev03 | dev04 | Nearest to farthest |
|---|---|---|---|---|---|
| dev01 | 0 | – | 1.531 | 0.9228 | dev04, dev03 |
| dev02 | – | – | – | – | – |
| dev03 | 1.531 | – | 0 | 1.287 | dev04, dev01 |
| dev04 | 0.9228 | – | 1.287 | 0 | dev01, dev03 |

dev02: missing log2_tempo.

## summary_without_tempo, raw, euclidean

|  | dev01 | dev02 | dev03 | dev04 | Nearest to farthest |
|---|---|---|---|---|---|
| dev01 | 0 | 2.870 | 3.559 | 2.253 | dev04, dev02, dev03 |
| dev02 | 2.870 | 0 | 0.9196 | 0.6465 | dev04, dev03, dev01 |
| dev03 | 3.559 | 0.9196 | 0 | 1.351 | dev02, dev04, dev01 |
| dev04 | 2.253 | 0.6465 | 1.351 | 0 | dev02, dev03, dev01 |

## summary_without_tempo, raw, cosine

|  | dev01 | dev02 | dev03 | dev04 | Nearest to farthest |
|---|---|---|---|---|---|
| dev01 | 0 | 0.04852 | 0.03196 | 0.02922 | dev04, dev03, dev02 |
| dev02 | 0.04852 | 0 | 0.004676 | 0.002559 | dev04, dev03, dev01 |
| dev03 | 0.03196 | 0.004676 | 0 | 0.001645 | dev04, dev02, dev01 |
| dev04 | 0.02922 | 0.002559 | 0.001645 | 0 | dev03, dev02, dev01 |

## summary_without_tempo, standardised, euclidean

|  | dev01 | dev02 | dev03 | dev04 | Nearest to farthest |
|---|---|---|---|---|---|
| dev01 | 0 | 3.185 | 3.091 | 1.785 | dev04, dev03, dev02 |
| dev02 | 3.185 | 0 | 3.940 | 2.170 | dev04, dev01, dev03 |
| dev03 | 3.091 | 3.940 | 0 | 2.208 | dev04, dev01, dev02 |
| dev04 | 1.785 | 2.170 | 2.208 | 0 | dev01, dev02, dev03 |

## summary_without_tempo, standardised, cosine

|  | dev01 | dev02 | dev03 | dev04 | Nearest to farthest |
|---|---|---|---|---|---|
| dev01 | 0 | 1.400 | 1.335 | 1.187 | dev04, dev03, dev02 |
| dev02 | 1.400 | 0 | 1.709 | 0.9577 | dev04, dev01, dev03 |
| dev03 | 1.335 | 1.709 | 0 | 1.104 | dev04, dev01, dev02 |
| dev04 | 1.187 | 0.9577 | 1.104 | 0 | dev02, dev03, dev01 |

## periodicity_s, mean-centred cosine

|  | dev01 | dev02 | dev03 | dev04 | Nearest to farthest |
|---|---|---|---|---|---|
| dev01 | 0 | 0.9038 | 0.9884 | 1.045 | dev02, dev03, dev04 |
| dev02 | 0.9038 | 0 | 1.033 | 0.9491 | dev01, dev04, dev03 |
| dev03 | 0.9884 | 1.033 | 0 | 1.014 | dev01, dev04, dev02 |
| dev04 | 1.045 | 0.9491 | 1.014 | 0 | dev02, dev03, dev01 |

## periodicity_beats, mean-centred cosine

|  | dev01 | dev02 | dev03 | dev04 | Nearest to farthest |
|---|---|---|---|---|---|
| dev01 | 0 | – | 0.9004 | 0.2321 | dev04, dev03 |
| dev02 | – | – | – | – | – |
| dev03 | 0.9004 | – | 0 | 0.7402 | dev04, dev01 |
| dev04 | 0.2321 | – | 0.7402 | 0 | dev01, dev03 |

dev02: missing periodicity_beats.

## ioi_shape, wasserstein

|  | dev01 | dev02 | dev03 | dev04 | Nearest to farthest |
|---|---|---|---|---|---|
| dev01 | 0 | 0.2215 | 0.2688 | 0.3200 | dev02, dev03, dev04 |
| dev02 | 0.2215 | 0 | 0.1513 | 0.1200 | dev04, dev03, dev01 |
| dev03 | 0.2688 | 0.1513 | 0 | 0.1215 | dev04, dev02, dev01 |
| dev04 | 0.3200 | 0.1200 | 0.1215 | 0 | dev02, dev03, dev01 |
