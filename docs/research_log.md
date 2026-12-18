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

## Template

**Question or hypothesis.** / **Set-up.** / **Observations.** /
**Conclusion, and what it does not show.**
