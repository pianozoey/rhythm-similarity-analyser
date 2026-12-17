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

## Template

**Question or hypothesis.** / **Set-up.** / **Observations.** /
**Conclusion, and what it does not show.**
