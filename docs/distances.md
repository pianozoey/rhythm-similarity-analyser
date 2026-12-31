# Distances and nearest neighbours

`src/rhythm_similarity/distances.py` compares recordings using their saved
[features](features.md). It reads no audio and extracts nothing. A small distance
means "similar according to this method", not "similar to a listener".

## Methods

| Representation | Scaling | Measure |
|---|---|---|
| `summary_with_tempo`: log2 tempo, density, density variation, periodicity strength | raw, standardised | Euclidean, cosine |
| `summary_without_tempo`: density, density variation, periodicity strength | raw, standardised | Euclidean, cosine |
| `periodicity_s`: curve in seconds, 0.2 to 6.0 s | – | cosine after subtracting each curve's mean |
| `periodicity_beats`: curve in beats, 0.4 to 4.0 beats | – | cosine after subtracting each curve's mean |
| `ioi_shape`: gaps divided by their mean | – | Wasserstein |

- **Euclidean:** the square root of the summed squared differences.
- **Cosine:** 1 - cos(angle). 0 is the same direction, 1 a right angle, 2 opposite.
  For a mean-centred curve it is 1 minus the correlation.
- **Wasserstein:** the average distance the values of one distribution must move
  to become the other. It ignores the order of the gaps.
- **Periodicity strength:** the highest value of the curve in seconds, over its
  whole range.
- **Rankings:** for each recording, the others from nearest to farthest. Exact
  ties share a rank.

Distances from different methods have different units. Compare their rankings,
not their sizes.

## Missing values

A distance needs every value on both sides. Otherwise it is blank (`null` in the
JSON), with the reason, and the recording is left out of that method's rankings.
Nothing is replaced by 0 or an average. A summary vector is never shortened for
one pair, because distances over different numbers of features are not comparable.
`summary_without_tempo` exists so that a recording with no tempo still has its
other features compared.

A zero vector (cosine) or a constant curve also gives a blank. Different curve
lengths or extraction settings are refused with an error.

## Standardisation

z = (value - mean) / standard deviation, dividing by n. Each feature is fitted
once, on every recording that has a value for it, and the same numbers are used
for every pair and both vectors. In the development set, log2 tempo is fitted on 3
recordings, because dev02 has no tempo, and the other features on 4. The values are
saved with the results.

## Limits

- **The two periodicity curves cover different spans.** The curve in seconds
  reaches 4 beats at 40 BPM and further at faster tempos (6 s is 12 beats at 120
  BPM). At the estimator's very slowest, 39.8 BPM, it stops 0.03 s short of 4. Above 120 BPM the curve in beats starts earlier than 0.2 s.
  So a difference between the two methods can come from the span as well as from
  the change of unit.
- **`summary_without_tempo` is not tempo-independent.** Density per second and
  periodicity in seconds still depend on speed.
- **Raw distances depend on units.** In the development set density has the largest
  spread, so it dominates raw Euclidean distance.
- **Raw cosine is always small here**, because every value is positive.
- **Standardised cosine depends on the group's average**, and ignores how far a
  recording is from it. With three or four features it is a coarse measure.
- **Standardised values change with the set of recordings.** These parameters
  describe the development set only and must not be reused for evaluation songs.
- **Tempo errors carry over** to log2 tempo and to the curve in beats.
- **Standardising can magnify small differences.** Density variation runs only from
  0.74 to 0.93 per second in the development set. A standard deviation from 10
  windows is typically uncertain by about 0.2 at this size, so these differences may
  be chance, yet standardising gives them the same weight as any other feature.
- **Four recordings check the code, not the methods.** The rankings cannot show
  which method is better, and no setting was chosen from them.

## Development output

`python scripts/distances_development.py` writes the full record,
`distances_v1.json`, and readable tables, `distances_v1.md`, to
`outputs/development/distances/`.
