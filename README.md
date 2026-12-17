# rhythm-similarity-analyser

How do different mathematical representations of rhythm change which pieces of
music are judged similar, and why?

This independent project compares short excerpts of real recordings using four
rhythmic features (tempo, periodicity, onset density and inter-onset intervals)
and several similarity measures. It looks at where the methods disagree, and a
small exploratory listening study is planned to compare them with people's ratings.

**Design in brief**

- 12 evaluation songs, compared in all 66 possible pairs
- Up to 3 separate development songs, used only to test the pipeline
- Rhythmic features only; timbre, melody and genre are not measured
- Listening study: 12 people each rate 10 of 20 selected pairs, so each pair gets
  6 ratings. There are no practice trials

**Status:** Day 1 complete: research protocol approved and test tools built. No
recordings have been analysed and no listeners tested, so there are no results yet.

- [Research protocol](docs/protocol.md)
- [Research log](docs/research_log.md)
- [Data layout and copyright rules](data/README.md)

## Setup

Requires Python 3.13.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install --no-deps -e .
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

No audio is stored in this repository. Only metadata and compact features are
shared.
