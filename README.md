# rhythm-similarity-analyser

Which mathematical representations of musical rhythm best correspond to human
judgements of rhythmic similarity?

This independent project compares short excerpts of real recordings using four
rhythmic features (tempo, periodicity, onset density and inter-onset intervals)
and several similarity measures. It looks at where the methods disagree, and a
small exploratory listening study is planned to compare them with people's ratings.

**Design in brief**

- 12 openly licensed, full-mix songs, compared in all 66 possible pairs
- Up to 4 separate development songs, used only to test the pipeline
- Rhythmic features only; timbre, melody and genre are not measured
- Listening study: 12 people each rate 10 of 20 selected pairs, so each pair gets
  6 ratings. There are no practice trials

**Status:** Day 4 is complete. Audio loading, onset detection and tempo
estimation are built and frozen ([freeze note](docs/tempo_freeze.md)). Tempo was
estimated blind on the four development recordings and then compared with
tapped tempos: one of four matched. The 12 evaluation songs have not been
chosen, similarity has been calculated only for the development recordings, and
no listeners have been tested, so there are no evaluation results yet.

| Pipeline step | State |
|---|---|
| Load and check audio | Built |
| Onset strength and onset detection | Built; checked on development recordings; frozen |
| Tempo estimation | Built; compared with tapped tempos on development recordings; frozen |
| Density, density variation, IOI, periodicity and log2 tempo features | First version built; settings provisional |
| Similarity measures and nearest neighbours | First version built; run on development recordings only |
| Listening study | Not started |

Onset detection requires each onset to be the top of its peak (`post_max_s =
0.03`), adopted after listening checks. The earlier setting is kept for
comparison, and its known limits are documented.

- [Research protocol](docs/protocol.md)
- [How the songs are chosen](docs/dataset_selection.md)
- [Research log](docs/research_log.md)
- [Loading and checking audio](docs/audio_loading.md)
- [Onset strength and detection](docs/onset_detection.md)
- [Tempo freeze note](docs/tempo_freeze.md)
- [Rhythm features](docs/features.md)
- [Distances and nearest neighbours](docs/distances.md)
- [Tempo experiments (designed, not run)](docs/tempo_experiments.md)
- [Listening review of detections](data/annotations/README.md)
- [Data layout and copyright rules](data/README.md)

## Setup

Requires Python 3.13.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install --no-deps -e .
```

Then turn on the check that stops audio from being committed:

```bash
git config core.hooksPath .githooks
```

## Run the tests

```bash
python -m pytest
```

## Generate a test sound

Synthetic audio is only for testing the code against known answers.

```bash
python -m rhythm_similarity.generate data/audio/synthetic/demo.wav --grouping 4
```

This writes the sound and a JSON file listing exactly when each onset occurs.

## Development recordings

Four openly licensed recordings are used to check the pipeline on real music.
They are never part of the evaluation songs or the listening study. Their
sources, licences, credits, excerpt times and SHA-256 fingerprints are in
[`data/metadata/development_recordings.csv`](data/metadata/development_recordings.csv).

The audio is not in this repository. To reproduce the development results,
download each file from its source into `data/audio/development/`, check its
SHA-256 against the metadata, and run:

```bash
python scripts/inspect_development.py       # waveform and onset plots
python scripts/compare_post_max.py          # earlier and current peak settings
python scripts/sensitivity_post_max.py      # effect on rhythm features
python scripts/synthetic_post_max.py        # timing on synthetic clicks
python scripts/tempo_development.py         # tempo estimates (blind run)
python scripts/compare_tempo_development.py # estimates against tapped tempos
python scripts/features_development.py      # rhythm features
python scripts/distances_development.py     # distances and nearest neighbours
```

Results go to `outputs/development/`. The scripts never overwrite existing
files, so move the old ones aside to regenerate them.

## Audio and copyright

No audio is stored in this repository. Only code, metadata and compact features
are shared. Each song's licence, and whether it covers the listening study, are
checked separately.
