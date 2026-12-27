# Tempo diagnostics v1: why the estimator behaved as it did on the development recordings

Written 27 December 2026. **Investigation only: nothing was changed.** The estimator, tests, thresholds, protocol and frozen results (`tempo_estimates_v1.json`, `tempo_comparison_v1.*`) are untouched, and the four recordings were not re-run.

**Sources of evidence**

1. The frozen blind results and the comparison (read only).
2. The saved Day 2 onset times for each excerpt (`outputs/development/devNN_onsets.json`, read only). They come from the BASELINE onset detector (`post_max_s = 0`), and the curve itself was not saved.
3. Synthetic click experiments run in a scratch folder. Their code is in the appendix.

The tapped tempos were not used to choose any parameter. One disclosure: the BPM search ranges for the onset-grid check (section 5) were set around the slower metrical level, after the tapped tempos were known.

Each statement below is labelled:

- **Observed:** read directly from saved results.
- **Reproduced:** shown in a synthetic experiment.
- **Hypothesis:** not yet tested.

## Summary

| Recording | What happened | Most likely cause | Stage |
|---|---|---|---|
| dev01 | 178.90 beat 86.87 by 1% of score | The support measure favours the faster level when repetition fades at longer delays. The preference *favoured* 86.87. | Ranking |
| dev02 | No tempo, strongest repetition 0.157 | 0.157 measures how much of the whole curve repeats, which is diluted by dense non-beat onsets. It does not measure whether a beat exists. | Status |
| dev03 | 110.13, matched | Steady tempo and strong repetition | — |
| dev04 | 148.44 marked clear; no candidate within 4% of 78 | The tempo slows during the excerpt (about 77.5 to 73 BPM in the onset times), and the support bias widens the score gap. | Generation (one tempo for a drifting excerpt), ranking and status |

**Beat tracking** follows whichever tempo it is given. It confirms that a tempo can be followed, but it cannot choose between metrical levels.

## 1. How a candidate is scored

`score = support x preference`, where `support` is the mean of the positive autocorrelation at 1, 2, 3 and 4 beat periods.

Four beat periods last different amounts of time at different levels. In dev01, they span 1.34 s for 178.90 but 2.76 s for 86.87. Two consequences follow:

- **The faster candidate's multiples include the slower level's own peak.** Two fast beats are about one slow beat. The slower candidate's multiples never include the faster level.
- **When repetition weakens at longer delays,** because of timing variation or tempo change, the slower candidate's support falls more.

## 2. dev01: preference and ranking

**Observed** (from `tempo_estimates_v1.json`):

| Candidate | Repetition at 1 beat | Implied mean at beats 2–4\* | Support | Preference | Score |
|---|---|---|---|---|---|
| 178.90 | 0.183 | 0.174 | 0.176 | 0.847 | 0.14920 |
| 86.87 | **0.301** | 0.119 | 0.165 | **0.897** | 0.14765 |

\*Calculated as (4 x support − repetition at 1 beat) / 3. This assumes none of the four values was negative. Those individual values were not saved.

- **86.87 has the strongest single repetition in the clip, and the preference favours it.** 86.87 is 0.47 octaves below 120, and 178.90 is 0.58 octaves above.
- **178.90 wins only through support:** 0.176 against 0.165, about 7% higher. That outweighs the preference's 6% advantage for 86.87.
- **Without any preference, 178.90 would still win.** The preference is not the cause.
- **The result is a knife-edge.** Holding everything else fixed, a centre of 119.17 BPM would make the two scores equal. This is reported to show how fragile the result is, not as a setting to adopt.

**Reproduced:** synthetic beats with weak 8ths at 88 BPM.

| Timing | Main estimate |
|---|---|
| Perfectly steady (0 BPM per beat) | 88 |
| Tempo wandering by 0.5–2 BPM per beat, accumulating | the faster level in 5 of 6 runs (175.8 to 180.9) |

As the wander grows, the slower level's support falls faster than the faster level's. This matches dev01: a live recording, with the slow level ahead on single repetition and behind on support.

**Not explained:** dev01's two peaks are 2.06 times apart, not 2. In the synthetic runs the faster peak stayed within about 1.5% of exactly double. One hypothesis, untested: the off-beat sounds are not exactly halfway between beats.
- The most common gaps between pairs of onsets are 0.335 s and 0.695 s.
- Twice 0.335 s is 0.67 s.

**Status:** correctly flagged ambiguous, and the tapped tempo was offered.

**A related finding:** the main estimate's own repetition, 0.183, is below the 0.2 threshold that rejected dev02. The threshold is applied only to the clip's *strongest* peak, here 0.301, never to the candidate that wins.

## 3. dev02: what 0.157 measures

**Definition (from the code):**
- `strongest_acf` is the highest autocorrelation peak between 40 and 240 BPM.
- It is calculated on the raw curve with its mean removed, and divided by the curve's own variance.
- It is the share of the curve's frame-to-frame variation that repeats after one period.
- It is not a probability, and not a measure of how audible the beat is.

**Observed:**
- dev02 had 4.85 onsets per second on Day 2, and 23% of them lie on a 90 BPM grid.
- Its two peaks, 90.56 and 179.20, are within 1% of the tapped tempo and its double.
- Beat coverage is 0.97 for every candidate, and the midpoint ratio is about 0.5. In such a dense clip almost any grid lands on an onset, so neither measure can tell levels apart.

**Reproduced:** a perfectly steady 90 BPM beat with random extra onsets of the same loudness.

| Random extra onsets per second | 0 | 1 | 2 | 4 |
|---|---|---|---|---|
| Strongest repetition | 1.00 | 0.62 | 0.41 | **0.16** |

At 4 per second the result is no tempo, although the beat is fully present and the 89.6 BPM candidate is still found. Varying each beat's loudness by up to 90% lowered it only to 0.94.

**Interpretation:**
- The 0.2 threshold was calibrated on synthetic audio: random clicks reached up to 0.14, and click rhythms at least 0.39.
- It works as "is there any repetition at all". It is being read as "is there a beat".
- In dense music, a real beat can repeat weakly relative to everything else in the curve.

**Hypothesis, untested:**
- dev02's extra events are strums, vocal syllables and the Type 2 double detections found on Day 2.
- Local grid estimates jump between 90 and 104 BPM across 8-second windows (section 5), so tempo flexibility may also lower the repetition.
- The saved evidence can't separate the two causes.

## 4. dev04: why "clear"

**Observed:**

| Candidate | Repetition at 1 beat | Support | Preference | Score |
|---|---|---|---|---|
| 148.44 | 0.359 | 0.250 | 0.954 | 0.238 |
| 73.93 | 0.329 | 0.179 | 0.783 | 0.140 |

- On single repetition the two levels are close: 0.329 is 92% of 0.359.
- On score, the slower level reaches only 59%. Both support (72%) and preference (82%) favour the faster level.
- The ambiguity rule compares scores against 75%, so 73.93 is not offered and the result is "clear".
- Beat tracking is report-only by design, so its agreement at 76 and 152 cannot affect the status.

**Why no candidate is within 4% of 78:** the onset times show the excerpt slowing down.

| Window | 0–8 s | 4–12 s | 8–16 s | 12–20 s | Whole clip |
|---|---|---|---|---|---|
| Best-fitting grid (BPM) | 77.5 | 76.0 | 74.25 | 73.0 | 74.0 |

- **The whole-clip autocorrelation reports roughly the average:** 73.93, and 148.44, which is about double that. The beat tracker's 76 is the median gap between the beats it tracked.
- **The tapped 78 matches the start of the excerpt.** Whether you tapped there, or follow tempo differently, can't be known from the data.

**Reproduced:** beats with weak 8ths, slowing linearly.

| Tempo | Status | Main | Slower level | Slower level's support |
|---|---|---|---|---|
| Steady 78 | ambiguous | 156.0 | 78.0, scoring 95% | 0.99 |
| 78 → 72 (mean 75.0) | **clear** | 150.4 | 75.3, scoring 48% | 0.28 (against 0.49) |
| 80 → 70 (mean 75.0) | clear | 150.9 | 76.4 | 0.14 |

The slowing collapses the slower level's support and turns an ambiguous case into a confident one, matching dev04.

**Interpretation:** autocorrelation assumes one period for the whole clip. For a clip that slows by about 6%, there is no single right BPM. The 4% match measures agreement with one choice of reference, not correctness.

## 5. Do the recordings break autocorrelation's assumptions?

From saved onset times: the best grid in 8-second windows, with the share of onsets within 35 ms of it.

| Recording | 0–8 s | 4–12 s | 8–16 s | 12–20 s | Whole clip | Assessment |
|---|---|---|---|---|---|---|
| dev01 | 88.0 | 88.25 | 87.25 | 88.5 | 88.75 (42%) | Steady to within about 1%. Sparse (2 onsets/s) |
| dev02 | 94.25 | 90.25 | 95.0 | 104.25 | 90.0 (23%) | Unstable and weak grid evidence. Dense (4.85/s) |
| dev03 | 109.25 | 109.5 | 109.25 | 109.5 | 110.0 (31%) | Steady |
| dev04 | 77.5 | 76.0 | 74.25 | 73.0 | 74.0 (24%) | Slowing, about 6% |

**Caveats:**
- Only 24–42% of onsets lie on any grid, because onsets include subdivisions and other events.
- Each window has only 13–48 onsets.
- The detector was BASELINE, about 8 ms late on clicks.
- The local values are rough indicators, not tempo measurements.

**Assessment:** the steady-tempo assumption holds for dev03, approximately for dev01, and not for dev04. dev02 is unclear.

## 6. Where the problems are

| Stage | Finding | Evidence |
|---|---|---|
| **Candidate generation** | Works: the tapped tempo or its double was within 4% in dev01, dev02 and dev03. In dev04, one whole-clip period cannot represent a slowing excerpt. | Observed. dev04 reproduced. |
| **Candidate ranking** | The support measure favours faster levels when repetition fades at long delays. This decided dev01 and widened dev04's gap. The 120 preference was secondary: it favoured the slower candidate in dev01 and the faster one in dev04. | Observed and reproduced |
| **Status** | (a) "No tempo" reads repetition share as beat evidence, which is diluted in dense music (dev02). (b) The 0.2 check uses the strongest peak, not the winning candidate (dev01's winner 0.183). (c) "Clear" uses scores, which carry the ranking bias. dev04's levels were 92% equal on repetition but 59% on score. | Observed. (a) and (c) reproduced. |
| **Beat tracking** | Given a tempo, it follows it within a few percent, and it agreed with both levels in dev01 and dev04. It is guided by the tempo it's given, so it can't independently choose a level. Coverage is close to 1 for every candidate in dense clips, so it can't tell levels apart there. | Observed |

## 7. Uncertainties

- **Four excerpts, one listener.** The tapped tempos are a reference, not ground truth. In dev04 they may reflect where in the excerpt the tapping settled.
- **The curve and individual autocorrelation values weren't saved.** Section 2's implied values assume no negative values were zeroed.
- **The synthetic experiments show mechanisms that *can* produce these patterns, not that they *did*.** The clicks have none of the timbre, density or structure of real music.
- **dev01's 2.06 ratio between levels and dev02's low repetition each have more than one possible explanation.**

## 8. Possible future experiments (none implemented)

**Methodological note.** The four development recordings are no longer blind. Any change tested on them would now be fitted to these tapped tempos. Changes should be judged on synthetic audio, and then on recordings whose tempos are still unseen.

1. **A support measure that doesn't depend on level:** compare candidates over the same time span, or at matched delays. Test on synthetic tempo wander and slowing.
2. **Local tempo:** compute candidates in overlapping windows and report drift and stability. A research decision is needed on what "the tempo" of a drifting excerpt is: start, mean, median or a range. Consider recording drift when tapping.
3. **What "no tempo" should mean:** test the gate against structured, not random, non-beat events, and against shuffled-curve baselines. Decide whether to gate on the winning candidate's own repetition. No new threshold until that is decided.
4. **Ambiguity based on repetition rather than score,** compared on the existing synthetic sets.
5. **Beat tracking with no tempo given** (librosa's `plp` or unguided tracking), to see whether it gives level evidence independent of the candidate.
6. **Human reference:** re-tap dev04's first and last 8 seconds separately. A second listener for all four excerpts would show how much people disagree.

## Appendix: code used

- **Onset-grid analysis** (reads only saved Day 2 onset files; run from the repository root):

```python
# Reads only the saved Day 2 onset files (BASELINE detector). Nothing is re-run.
import json, numpy as np
def grid_fit(t, P, tol=0.035):
    best=0
    for p in np.linspace(0,P,200,endpoint=False):
        d=np.abs(((t-p+P/2)%P)-P/2); best=max(best,(d<=tol).mean())
    return best
def best_bpm(t, lo, hi):
    bpms=np.arange(lo,hi,0.25); f=[grid_fit(t,60/b) for b in bpms]
    i=int(np.argmax(f)); return bpms[i], f[i]
for rid,(lo,hi) in {'dev01':(70,100),'dev02':(75,105),'dev03':(95,125),'dev04':(65,90)}.items():
    t=np.array(json.load(open(f'outputs/development/{rid}_onsets.json'))['onsets']['times_in_clip_s'])
    print(rid, len(t), best_bpm(t,lo,hi), [best_bpm(t[(t>=s)&(t<s+8)],lo,hi) for s in (0,4,8,12)])
```

- **Synthetic mechanism experiments** (scratch only; imports the frozen estimator and the test helpers, changes nothing):

```python
import sys,pathlib,tempfile
R='<repository root>'; sys.path[:0]=[R+'/tests',R+'/src']
import numpy as np, test_tempo as T
from rhythm_similarity.tempo import estimate_tempo
d=pathlib.Path(tempfile.mkdtemp())
def beats_from_tempo(fn, end=21.5):
    t=[0.0]
    while t[-1]<end: t.append(t[-1]+60/fn(t[-1]))
    return np.array(t[:-1])
def with_8ths(b, acc=.3):
    mids=(b[:-1]+b[1:])/2; t=np.concatenate([b,mids]); a=np.concatenate([np.ones(len(b)),acc*np.ones(len(mids))])
    o=np.argsort(t); return t[o],a[o]
def show(lab,t,a,seed=0):
    r=estimate_tempo(T.curve(d,T.render(t,a),seed=seed))
    top=r.candidates[:3]
    s=' | '.join(f"{c.bpm:.1f}{'d' if c.origin=='derived' else ''} acf {c.acf:.2f} sup {c.support:.2f} sc {c.score:.3f} trk {c.tracked_bpm and round(c.tracked_bpm,1)}" for c in top)
    print(f'  {lab:34s} {r.status:9s} main {r.tempo_bpm and round(r.tempo_bpm,1)} strongest {r.strongest_acf if r.strongest_acf is None else round(r.strongest_acf,2)} :: {s}')
    return r
print('T1. Gradual slowing, beats + weak 8ths (true mean tempo shown)')
for a0,a1 in ((78,78),(78,75),(78,72),(80,70)):
    b=beats_from_tempo(lambda x:a0+(a1-a0)*min(x,21.5)/21.5)
    bb=b[(b>=1)&(b<21)]; mean=60/np.mean(np.diff(bb))
    show(f'{a0}->{a1} BPM (clip mean {mean:.1f})',*with_8ths(b))
print('T2. Timing variability that accumulates (tempo random walk) vs not, beats + weak 8ths at 88')
rng=np.random.default_rng(5)
for sd in (0,0.5,1.0,2.0):
    for seed in (1,2):
        g=np.random.default_rng(seed); walk=np.cumsum(g.normal(0,sd,40))
        b=np.cumsum(np.r_[0,60/(88+walk)])
        show(f'tempo walk sd {sd} BPM/beat, seed {seed}',*with_8ths(b,0.5))
print('T3. Steady 90 BPM beat plus random extra onsets (same loudness), showing what strongest repetition measures')
b=beats_from_tempo(lambda x:90)
for rate in (0,1,2,4):
    g=np.random.default_rng(7); x=np.sort(g.uniform(0,21.5,int(rate*21.5)))
    t=np.sort(np.concatenate([b,x])); keep=np.r_[True,np.diff(t)>0.06]; t=t[keep]
    show(f'{rate} random onsets per second',t,np.ones(len(t)))
print('T4. Steady 90 BPM beat with random loudness per beat')
for spread in (0,0.5,0.9):
    g=np.random.default_rng(3); a=np.clip(1-spread*g.random(len(b)),0.05,1)
    show(f'accents vary by up to {spread:.0%}',b,a)
```
