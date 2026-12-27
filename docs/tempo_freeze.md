# Freeze note: onset detection and tempo estimation (freeze 1)

**Date:** 28 December 2026. Recorded before any evaluation song was chosen or
analysed. Decisions on how tempo feeds the features are in the
[protocol](protocol.md), section 10. Any later change is recorded there, with its
date, reason and whether results had been seen, and gets a new freeze number.

## Code state

The frozen code was committed together with this note, on top of commit
`97e692b1d0d03c772a05bc8ccbc237aa88c84bdc`. That commit is the one that adds
this file (`git log --diff-filter=A -- docs/tempo_freeze.md`). The fingerprints
below identify the frozen files, and must still match.

| File | SHA-256 |
|---|---|
| `src/rhythm_similarity/__init__.py` | `3c981586f9f6613a639dcd03a6c9dad15696cac62e330846139f2ebdf040e629` |
| `src/rhythm_similarity/audio.py` | `e87e27a6a58d5c3112a9f963bfbfa2251f4ca99ca7cfb584554d1a48f534b3f1` |
| `src/rhythm_similarity/generate.py` | `73ec29f0289c0bb42a49de0dc39c3d0ed2ead205e3b127b293adf5dae115cefa` |
| `src/rhythm_similarity/ground_truth.py` | `f92cc1c2c570f696938a518a48f4289a25a1c0b405d2074304c9fbe4bc11face` |
| `src/rhythm_similarity/onset_configs.py` | `848aa6691d5da356f10bf5d84d63d8e13fa7a0482102afc245371c3f0e0a6bdd` |
| `src/rhythm_similarity/onsets.py` | `d5fdeba4c1f2b84a53b07813e24c1ce983fd9d896c528cdb1f9ebcbb5108f445` |
| `src/rhythm_similarity/patterns.py` | `af413f0000abbcf7ba1b5f5909d03bb1cbd56466fa29a2185b4b0ba32ebf8802` |
| `src/rhythm_similarity/synthesis.py` | `5ab20b5e5e611a84c57dea87c49cc7de19d2e3654552bd204c07bbb4380cdcc2` |
| `src/rhythm_similarity/tempo.py` | `af92165aa474ef8cb8a39f6c0faed98e23fc8de5ae88b4b14c3416ac187e8790` |
| `tests/test_tempo.py` | `c05bbf51dbe5a06e266f6b12cdac37ff6a232f41217a7a3a20d8d37a00d7df53` |
| `scripts/tempo_development.py` | `7c939d0fa0434b48630568070be8b1cf484a055c9267d5cf76fc250c59320275` |
| `scripts/compare_tempo_development.py` | `399ef63db0eb5f0be892cfa55e08dd7dd2ecd2a600166f741ca60280408d4cb1` |
| `requirements.txt` | `7c1ea699c4c015ca340b5e651eb6d81d4bcb7863aea62b927446a23281131610` |
| `pyproject.toml` | `064c99c35450bd393ffc0d3085d9512c356b89a5435f1700d163d524bdc3a260` |

## Settings

Default settings, as printed by the code. The values marked provisional are
frozen as they stand.

- **`OnsetSettings()`:** n_fft 2048, hop_length 128, n_mels 128, lag 4,
  top_db 80.0, amin 1e-10, pre_max_s 0.03, post_max_s 0.03, pre_avg_s 0.1,
  post_avg_s 0.1, wait_s 0.03, delta 0.07, min_strength_db unset.
- **`TempoSettings()`:**
  - Range and preference: min_bpm 40.0, max_bpm 240.0, preference_bpm 120.0,
    preference_octaves 1.0.
  - Thresholds: min_curve_peak_db 0.1 (provisional), no_tempo_below 0.2
    (provisional), ambiguous_ratio 0.75 (provisional).
  - Other values: n_multiples 4, peak_floor 0.1, peak_separation_s 0.04,
    match_tolerance 0.04, tracker_tightness 100.0, beat_window_s 0.035,
    beat_floor 0.15.

The sample rate of 22,050 Hz and the 0.5 s of context either side are
unchanged from Day 2. Beat tracking is report-only.

## Environment

Python 3.13.5 on macOS 26.6.2 (arm64). librosa 1.1.0, numpy 2.5.5,
scipy 1.18.1, soundfile 0.14.0, pytest 9.2.0. The pinned versions are in
`requirements.txt`.

## Tests

**Command:** `.venv/bin/python -B -m pytest -p no:cacheprovider -rA -q`. The
run exited with code 0. The full output, with every test name and outcome, is
in [tempo_freeze_test_output.txt](tempo_freeze_test_output.txt).

| Outcome | Count |
|---|---|
| Passed | 314 |
| Expected failures (strict xfail) | 3 |
| Unexpected failures, errors or unexpected passes | 0 |
| Skipped | 0 |

**Expected failures**, each documented in the test with its reason:

- `test_syncopated_beat_is_offered[clave-126]`: the correct 126 BPM scores
  about 73% of the main estimate (84 BPM), so it is not offered.
- `test_steady_chord_gives_no_tempo[equal_tempered]` and `[just]`: steady
  chords get a tempo. This is probably caused by the frame-grid ripple, but it
  is unconfirmed.

## Known limitations that are not test failures

- **Results on real music:** on the four development recordings, the main
  estimate matched the tapped tempo for 1 of 4 recordings:
  - dev01 was at double the tapped tempo, and flagged ambiguous;
  - dev02 got no tempo;
  - dev04 was about double the tapped tempo, just outside the 4% tolerance.

  See `outputs/development/tempo/`.
- **Thresholds:** the provisional thresholds were set on synthetic audio.
- **Unresolved onset problem:** Type 2 duplicate onsets (35–93 ms apart) are
  unresolved ([onset_detection.md](onset_detection.md)).
- **Unconfirmed causes:** the diagnosed causes (faster-level bias in support,
  dense extra onsets, tempo drift) are unconfirmed. The experiments in
  [tempo_experiments.md](tempo_experiments.md) were not run.

## Provenance

- **Settings were chosen using:** synthetic audio, library defaults, and the
  four development recordings, which were used for onset review on Day 2 and the
  blind tempo run on Day 3.
- **Tapped tempos:** they were revealed after the blind run on 27 December 2026.
  No setting was changed after that.
- **No evaluation audio:** no evaluation-song audio had been obtained or
  analysed when these settings were frozen.
