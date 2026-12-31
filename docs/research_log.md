# Research log

Keep hypotheses, observations and conclusions separate. Record failures too.

## 17 December 2026: first look at onset detection on synthetic clicks

**Set-up.** 14 clicks, 0.5 s apart, at three loudness levels. Default librosa
settings apart from the time between analysis frames. The throwaway script was
not kept, so this must be repeated properly before it is relied on.

**Observations**

| Frame spacing | Onsets found | Mean timing error |
|---|---|---|
| 23.2 ms | 14 of 14 | 14.9 ms |
| 5.8 ms | 14 of 14 | 5.4 ms |

- Onset strength did not follow the clicks' loudness levels reliably.
- Estimated tempo was 117.5 BPM; the true value was 120.

**Conclusion.** One easy synthetic file says nothing about full mixes. It does
suggest checking frame spacing on the development recordings, and not treating
onset strength as accent.

## 17 December 2026: simulated listening-study designs

**Set-up.** Invented excerpts, ratings and two imperfect measures, one better
than the other; 3,000 runs per design. The throwaway script was not kept.

**Observations.** The better measure was identified in 82% of runs with 24
shared random pairs, and 90% with all 66 pairs split between participants. Going
from 12 to 30 participants changed these by two points or less.

**Conclusion.** Rating more pairs helps more than adding people beyond about 12.
This concerns study design only, and depends on the assumptions used.

## 17 December 2026: final listening-study design

**Decision (researcher).** 20 of 66 pairs, 12 participants, 10 pairs each, 6
ratings per pair, 20-second clips. This replaces the all-pairs design above. It
is shorter for participants and easier to run.

**Observations.** In the same kind of simulation, with invented data, this design
identified the better measure in 78% of 3,000 runs. A trial assignment gave
exactly 10 pairs per person, 6 ratings per pair and 120 in total.

**Conclusion.** The design is workable, with less certainty than rating every
pair. It is treated as exploratory.

## 17 December 2026: protocol decisions

**Decisions (researcher)**

- Up to 3 development songs, separate from the 12 evaluation songs. They are not
  used in the 66 pairs or the listening study, or to seek favourable results. If
  they are impractical to find, continue without them and report the limitation.
- 20 listening pairs: 6 similar rhythm and far tempo, 6 different rhythm and
  close tempo, 8 other varied pairs.
- Relative tempo difference uses the average of the two tempos. Close is 8% or
  less, far is 25% or more, and anything between is neither.
- No timbre feature or baseline. The scope stays on rhythm, and the possible
  influence of timbre, melody, genre and production is a stated limitation.
- The average rating per pair is the main human score. Adjusting for individual
  tendencies is secondary.

**Consequences noted**

- Excluding development songs from the study removed the practice trials.
- Without a timbre baseline, the study cannot tell whether listeners responded
  partly to sound colour.

## 17 December 2026: no practice trials

**Decision (researcher).** No practice trials and no separate practice songs.
Everyone gets the same written instructions and can ask questions first. The 20
pairs and the randomised order are unchanged.

**Consequence noted.** First ratings may include a learning effect. Random order
spreads it across pairs but does not remove it. This is listed as a limitation.

## 17 December 2026: Day 1 complete

**Decision (researcher).** Protocol version 1.0 approved. Participants are told:
"By rhythm, we mean the timing and spacing of sounds in the music."

**State.** Hypotheses written before any recording was chosen. No features
extracted, no similarity scores computed and no participants recruited.

## 17 December 2026: dataset sources

**Decisions (researcher)**

- The core project uses openly licensed, full-mix music with genuine
  performances, for both the computational analysis and the listening study.
- Commercial songs are an optional, later, computational-only extension.
- The researcher chooses songs by listening, not from published BPMs.
- Hypotheses, pair design, participants and analysis are unchanged.
- Tracks mixing live and programmed instruments are accepted. Fully programmed
  tracks are not.

**Background.** Public metadata from one catalogue (Incompetech) was searched
earlier for possible starting points. Those suggestions came from descriptions
and published BPMs only. Nobody had listened to them, and none is selected.

**Reasons.** Open licences make permission for the study easier to establish, and
lesser-known songs should reduce the effect of familiarity on ratings.

## 17 December 2026: audio loading (Day 2, step 1)

**Decisions (researcher)**

- 22,050 Hz is the initial default. It stays configurable, to be compared with
  44,100 Hz on development recordings.
- The 0.25 stereo-cancellation warning is provisional.
- Development recordings are obtained separately, before onset detection is
  evaluated on music.

**Observations.** Synthetic files only. An MP3 without a length header decoded
1,105 samples (25 ms) late. A variable-bitrate one lost about two thirds of its
audio with no error. Different decoders placed the same MP3 up to 13 ms apart.

**Conclusion.** The loader rejects MP3s without that header, and all times refer
to our own decoded audio. Details are in [audio_loading.md](audio_loading.md).
This does not show how often real downloads have these problems.

**Still to check.** Whether overall volume affects onset strength, using the
calculation we implement.

## 18 December 2026: onset strength and detection (Day 2, step 2)

**Decisions (researcher).** 2,048-sample window, 128-sample hop, 128 mel bands,
lag 4, all adjustable. 0.5 s of extra audio either side is analysed, keeping only
onsets inside the clip. Peak-picking settings are set explicitly and reported in
frames and milliseconds.

**Observations (synthetic audio only)**

- The curve matches librosa's to within 10^-6, and the picked frames are
  identical.
- Clicks were all found, but 4 to 11 ms late.
- Two equal clicks merged up to 60 ms apart and separated at 80 ms.
- Scaling by 0.1 or 0.01 changed nothing. At 0.001, a fixed floor took over and
  the curve changed; this is now flagged.
- A steady tone gave dozens of onsets from a near-zero curve, because the curve
  is scaled to the clip's own maximum.
- Without extra audio, sustained noise gave a false onset 70 ms into the clip.
  With it, there was none.

**Conclusion.** The code does what its maths says. These results do not show how
well onsets are detected in real music. The late bias and the merging limit
apply to these synthetic clicks.

**Open decision.** How to handle clips whose curve is weak everywhere. Details are
in [onset_detection.md](onset_detection.md).

## 18 December 2026: absolute onset-strength minimum

**Decisions (researcher)**

- The raw curve in dB per band is the primary output. The 0-1 scaled curve is
  for peak picking and plots.
- An optional minimum in dB per band is added. It is unset until development
  recordings have been inspected.
- No timing correction and no window change yet.

**Observations (synthetic audio only).** A steady tone produced over 10 onsets
with no minimum and none with a test minimum of 0.1 dB. Rejected weak peaks no
longer block a stronger onset that follows within the wait.

**Conclusion.** This adds a way to require a real rise. It does not say what the
right minimum is for music.

## 18 December 2026: four development recordings

**Decision (researcher).** The development allowance rises from up to 3 to up
to 4 recordings (protocol version 1.2, section 3). Four recordings were chosen
to cover different onset-detection weaknesses: clear live drums, a soft acoustic
song, a dense distorted mix, and fast busy subdivisions. They are used for
development and manual validation only, never in the evaluation dataset, the 66
pairs or the listening study. The questions, hypotheses and listening-study
design are unchanged.

## 18 December 2026: forward-looking peak comparison (Option 1), proposed

**Question.** Does requiring an onset to be the top of its curve peak
(`post_max_s` 0 to 0.03 s) remove duplicate detections without losing real
attacks, and does it change downstream features materially?

**Set-up.** Baseline and proposed settings on the four development excerpts,
using one onset-strength curve for both. Compared against the researcher's
listening verdicts in `data/annotations/detection_review.csv`, on synthetic
clicks, and on provisional density, IOI and periodicity features.
Scripts: `compare_post_max.py`, `synthetic_post_max.py`,
`sensitivity_post_max.py`. Results: `outputs/development/post_max_test/`.

**Observations.**

- Removed exactly the five Type 1 duplicates, which were 35 ms apart (four in
  dev03, one in dev04). Nothing else was removed and nothing was added.
- All genuine close attacks and all weak attacks confirmed by ear were kept.
- Type 2 duplicates (8 in dev02, 35 to 93 ms apart) all remain.
- Clicks are now 20 to 27 ms late instead of 4 to 11 ms, with the same spread.
  On music, onsets moved 0 to 29 ms later (mean 12 ms).
- Periodicity was identical. Density changed only where onsets were removed. The
  timing shift alone changed IOI variation by at most 0.007. dev03's IOI
  variation fell from 0.539 to 0.502 (-0.037): -0.030 from removing the
  duplicates and -0.007 from the timing shift.
- Some rankings of the 6 recording pairs changed, all involving near ties,
  density variation, or dev03's corrected value.

**Conclusion, and what it does not show.** The change corrects a mechanical
artefact at a small, documented timing cost. It does not resolve Type 2
duplicates. It is not shown to give more accurate onset times, and four
recordings checked only in flagged regions cannot show overall accuracy.
**Not yet the default:** awaiting the researcher's decision. Details are in
[onset_detection.md](onset_detection.md).

## 18 December 2026: forward-looking peak comparison adopted as default

**Decision (researcher).** After reviewing the comparison and the downstream
sensitivity check above, `post_max_s = 0.03` becomes the default. The 35 ms
minimum gap stays, and `min_strength_db` stays unset. No other detector setting
changes.

- The earlier default is kept as `BASELINE` in `onset_configs.py`, and every
  result made with it is kept and labelled as such.
- The timing test now expects clicks 3 to 5 frames late (measured 20 to 27 ms).
  The baseline's 0 to 2 frames is still checked, against `BASELINE`.
- Type 2 duplicates remain unresolved and documented.
- A correction to the entry above: dev03's IOI variation changed from 0.539 to
  0.502 in all. An earlier draft gave 0.538 to 0.508, which was the
  duplicates-only step computed from onset times rounded to 1 ms.

## 27 December 2026: tempo estimation (Day 3)

**Decisions (researcher).**

- **Method.** Autocorrelation of the onset-strength curve. Each candidate is
  scored by its support (repetition at 1 to 4 beat periods) times a preference
  centred on 120 BPM with a spread of one octave.
- **No automatic choice.** The strongest peak is never chosen automatically.
  Close alternatives are kept, and the result is flagged as ambiguous.
- **Beat tracking is report-only.** It never removes or reorders candidates.
- **Provisional thresholds.** The 75% ambiguity threshold, the 0.2 no-tempo
  threshold and a 0.1 dB floor on the curve's peak are provisional. They were
  set on synthetic audio.

**Observations (synthetic audio).** The tests pass apart from three documented
failures. The correct 126 BPM is missed for a clave rhythm, and steady chords
are given a tempo.

**Observations (development recordings).** The estimates were made blind,
before the tapped tempos were revealed, and saved in
`outputs/development/tempo/`. Compared with one listener's taps:

- dev03 matched.
- dev01 was at double the tapped tempo, and flagged ambiguous with the tapped
  tempo offered.
- dev02 got no tempo.
- dev04 was clear, but about 2x the tapped tempo and just outside 4%.

The diagnostics (`tempo_diagnostics_v1.md`) suggest three causes, all
unconfirmed on music:

- the support measure favours the faster level when repetition fades;
- dense extra onsets lower the repetition value;
- dev04's tempo slows during the excerpt.

**Conclusion, and what it does not show.** The estimator works on controlled
audio and makes octave-level choices on real music that a listener may not
share. Four recordings and one tapper cannot give an error rate. Follow-up
experiments were designed (`docs/tempo_experiments.md`) but not run. The tapped
tempos are now known, so the development recordings can no longer judge a
change to the estimator.

## 28 December 2026: freeze and scope

**Decisions (researcher).** The project's remaining scope is kept proportionate,
and similarity modelling comes next. The decisions below are recorded in
section 10 of the protocol (version 1.3):

- Features use the estimator's main tempo only. Tapped tempos never feed
  features.
- If the estimate is ambiguous, its main tempo is used. If there is no tempo,
  only tempo-dependent features are left blank, and the song stays in.
- Tapped tempos are used only to classify pairs, form H1's groups and compare
  with the estimates.
- The listener comparison and H1 are reported descriptively. Everything else
  is exploratory.

Onset detection and tempo estimation are frozen as recorded in
[tempo_freeze.md](tempo_freeze.md). The tempo experiments are not run.

## 31 December 2026: first feature extraction (Day 4)

**Set-up.** Density, IOIs (seconds and shape), periodicity (seconds and beats)
and log2 tempo were extracted from the four development recordings, using the
frozen onset detector and tempo estimator. Definitions are in
[features.md](features.md). No distances were computed.

**Observations.**

- dev02 has no tempo, so its log2 tempo and periodicity in beats are blank. Its
  other features were computed.
- dev01's highest periodicity is at 2.06 estimated beats, not 1. Its tempo is
  flagged ambiguous, with 86.87 BPM as the alternative.
- dev03's highest periodicity (0.675) is at 4 beats, about 2.18 s. The curve in
  seconds stops at 2.0 s and misses it.

**Decision (researcher), same day.** The curve in seconds now runs to 6.0 s, which
is 4 beats at 40 BPM. The curve in beats is unchanged. No similarity had been
computed. The observations above were made with the 2.0 s limit.

**Observations after the change.** The highest values in seconds moved to 2.715 s
in dev01 (0.474) and 4.365 s in dev03 (0.721), both about 8 estimated beats and so
outside the curve in beats. dev02 and dev04 kept the same highest values.

**Conclusion, and what it does not show.** The features can be computed when
tempo is missing. The delay ranges are provisional, and the choice matters: the
two curves still cover different spans. Nothing here shows which feature reflects
similarity.

## 31 December 2026: first distances (Day 4)

**Set-up.** Eleven method variants were run on the saved features of the four
development recordings. Methods, missing values and standardisation are described
in [distances.md](distances.md). No setting was chosen from the results.

**Observations.**

- dev02 has no tempo, so it is blank in the five methods that need one.
- Nearest neighbours differ between methods. With tempo included, standardising
  changed dev04's nearest neighbour from dev03 to dev01 (Euclidean).
- All six distances between the curves in seconds lie between 0.90 and 1.05, so
  the curves are close to uncorrelated and their ranking rests on small gaps.
- In beats, dev01 and dev04 are the closest pair (0.23).

**Decision (researcher), same day.** Density variation, which the protocol lists,
was added to both summary vectors, with the 2 s windows of the earlier sensitivity
check. The observations above were made before this.

**Observations after the change.** The values equal those of the earlier check
(0.87, 0.74, 0.93 and 0.87 per second for dev01 to dev04). The order of neighbours
changed in four of the eight summary methods, and the nearest neighbour changed for
dev01, dev03 or dev04 in all four. The feature's spread is small enough to be
chance, but standardising gives it the same weight as the others.

**Conclusion, and what it does not show.** The methods run and can disagree. Four
recordings cannot show which one is better, and nothing here involves listeners.

## Template

**Question or hypothesis.** / **Set-up.** / **Observations.** /
**Conclusion, and what it does not show.**
