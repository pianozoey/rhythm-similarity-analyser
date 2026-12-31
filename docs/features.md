# Rhythm features

`src/rhythm_similarity/features.py` turns one clip into a set of features. It
describes one clip at a time and never compares clips. Distances come later, in
separate code.

    strength = onset_strength(clip)
    features = extract_features(strength, detect_onsets(strength), estimate_tempo(strength))

## Definitions

| Feature | Field | Definition | Unit |
|---|---|---|---|
| Onset density | `density_per_s` | Detected onsets / clip length | per second |
| Density variation | `density_variation` | Standard deviation (dividing by n) of onsets per second between 2 s windows, from the start of the clip | per second |
| IOIs | `ioi_s` | Gaps between successive onsets, in time order | seconds |
| IOI shape | `ioi_shape` | Each gap / the clip's mean gap | none (mean is 1) |
| Periodicity in seconds | `periodicity_s` | Autocorrelation of the onset-strength curve at delays of 0.2 to 6.0 s, every 0.005 s | none (1 is a perfect repeat) |
| Periodicity in beats | `periodicity_beats` | The same autocorrelation at delays of 0.4 to 4.0 beats, every 0.01 beats | none |
| Log2 tempo | `log2_tempo` | log2 of the estimated BPM | octaves |

- **Density variation** is 0 when every window is equally busy. The windows must
  fill the clip exactly, so a 20 s clip has 10.
- **IOIs** are stored as the gaps themselves, not a histogram, so there are no
  bin widths to choose. Shape is the form chosen for the main comparison in
  section 5 of the [protocol](protocol.md).
- **Periodicity** uses the tempo estimator's own `autocorrelation`. A delay of
  *b* beats is *b* x 60 / BPM seconds. Values between frames are read off a
  straight line.
- **Log2 tempo** makes equal ratios equal steps: doubling the tempo adds 1.

## When something is missing

A missing feature is `None`, and `notes` gives the reason.

| Situation | Left blank | Kept |
|---|---|---|
| No tempo | Log2 tempo, periodicity in beats | Everything else |
| Fewer than two onsets | IOIs, IOI shape | Everything else |
| Onset-strength curve almost flat (the estimator's 0.1 dB floor) | Periodicity in seconds and in beats, log2 tempo | Density, density variation, and IOIs if there are any |

An ambiguous tempo is used as it is, with its alternatives recorded. Tapped
tempos are never used.

## Limits

- **The delay ranges are provisional.** The range in beats is 0.2 to 2.0 s, from
  the earlier sensitivity check, at 120 BPM. The range in seconds ends at 6.0 s,
  which is 4 beats at 40 BPM. The estimator's 0.5% slack allows 39.8 BPM, where 4
  beats last 6.03 s. The longest delay may not exceed half the clip, so clips must
  last at least 12 s, or 12.06 s at that slowest tempo.
- **The two periodicity curves still cover different spans.** The curve in
  seconds now reaches 4 beats at every tempo from 40 BPM up, but above 40 BPM it
  also goes further. Its highest values in dev01 (2.715 s) and dev03 (4.365 s) are both at
  about 8 estimated beats, which the curve in beats never sees. At the short end,
  0.4 beats is less than 0.2 s above 120 BPM. A difference between the curves can
  therefore still come from the range as well as from the change of unit.
- **Tempo errors carry over.** At double the tempo a listener hears, every
  delay in beats is doubled too.
- **Density and IOIs depend on the detector**, including its unresolved duplicate
  onsets ([onset_detection.md](onset_detection.md)).
- **Density variation rests on 10 windows**, so it is a rough estimate.
- Density per beat is in the protocol but is not computed yet. Periodicity strength
  is read from the saved curve in the distance step ([distances.md](distances.md)).

## Development output

`python scripts/features_development.py` writes
`outputs/development/features/features_v1.json`, with settings and fingerprints.
A repeat run in the same environment gives an identical file.
