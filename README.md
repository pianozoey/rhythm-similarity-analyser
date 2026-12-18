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

**Status:** Day 1 is complete, and songs are being selected. None have been chosen
or analysed and no listeners tested, so there are no results yet.

- [Research protocol](docs/protocol.md)
- [How the songs are chosen](docs/dataset_selection.md)
- [Research log](docs/research_log.md)
- [Loading and checking audio](docs/audio_loading.md)
- [Onset strength and detection](docs/onset_detection.md)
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

## Audio and copyright

No audio is stored in this repository. Only code, metadata and compact features
are shared. Each song's licence, and whether it covers the listening study, are
checked separately.
