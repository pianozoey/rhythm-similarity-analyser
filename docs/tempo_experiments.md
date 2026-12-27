# Tempo estimator: experimental design

Saved 27 December 2026, as proposed in the design discussion and before any of these experiments were run. The text below is the design as given, unchanged.

---

I recommend testing equal-duration support first, together with a short check of how the current estimator handles drifting tempo. My prediction is that equal-duration support removes most of the bias toward the faster level but adds two smaller problems. I've designed four experiments to test that and the other three questions.

None of these has been run, and nothing has changed. All four use synthetic audio only. Synthetic results can show whether a mechanism exists, not how accurate the estimator is on music.

## Shared rules for all four
- **Write the pass and fail criteria down before running anything.** After the results, record any change to them as a deviation.
- **Compare methods on the same audio.** Each method sees identical signals and seeds, at least 20 seeds per condition.
- **Use the current candidate generator unchanged.** Only the part being studied differs between methods.
- **Analyse ranking with the preference switched off first,** then with the frozen 120 BPM preference. That keeps the support effect apart from the preference effect.
- **Keep these fixed:** 20 s clips, the same click sound and noise, and the frozen onset and tempo settings. As a robustness check, repeat with a second, lower-pitched click.
- **Run the existing tempo tests against any variant.** This happens in the scratch folder by temporarily swapping the function, without editing project files, to catch regressions.
- **No development recordings.** They're no longer blind, so they can't judge a change. Real-music confirmation needs recordings whose tempos are still unseen.

## Experiment 1: equal-duration support

**Hypothesis:** the bias toward faster levels comes from measuring support over a fixed number of beats. Four fast beats cover half the time of four slow ones. Measuring both over the same time span should make timing problems weaken both levels equally.

**Methods compared**
- **S0, current:** the mean of the positive autocorrelation at 1 to 4 beat periods.
- **S1, equal duration:** the mean of the positive autocorrelation at every multiple of the period up to a fixed span D. A fast candidate then averages more values than a slow one.
- **S2, diagnostic only:** the autocorrelation at odd multiples of the fast candidate's period, which is where a slower level has no peak. This is the evidence that the fast pulse exists in its own right. It isn't a candidate replacement.

**What varies:** D at 2, 3, 4 and 6 s. D must be at least 3 s, two beats at 40 BPM.

**Synthetic conditions**

| Group | Conditions |
|---|---|
| Steady | Beats only; beats with 8ths at 0.3, 0.6 and 1.0 strength; 16ths; triplets; tempos 60–180 BPM |
| Timing variation | Random wobble that doesn't build up (5, 10, 20 ms); wobble that builds up (0.5, 1, 2 BPM per beat) |
| Weakening repetition | 10–40% of sounds randomly missing; a bar pattern that changes gradually over the clip |
| Density | 0–4 random extra sounds per second; dense structured subdivisions |
| Levels not exactly 2:1 | Off-beats placed at 0.50, 0.55, 0.60 and 0.667 of the beat; the candidate's period deliberately shifted by ±1–3% |

**Measurements**
- **Bias index Δ:** the ratio of slow to fast support under a disturbance, divided by the same ratio for the steady version. A method with no bias gives about 1.
- **Ranking:** which level ranks first, without and with the preference.
- **Noise:** how much support varies across seeds.
- **Sensitivity:** how much support falls per 1% error in the candidate's period.
- **Regressions:** existing test results.

**Supports the hypothesis if:**
- Δ stays near 1 under S1 but falls well below 1 under S0;
- steady signals rank the same under both;
- there are no regressions.

**Contradicts it if:**
- S1 still gives Δ well below 1, meaning the bias comes from somewhere else;
- S1 tips the bias the other way;
- S1's noise or sensitivity makes rankings unstable.

**Possible confounds**
- **Errors build up with distance:** a fast candidate averages more multiples, so a small period error accumulates, as with dev01's 2.06 ratio.
- **Unequal averaging:** at a fixed D, slow tempos average only 2 values and fast tempos up to 12.
- **Noisier long delays:** dividing by the shorter overlap at long delays makes those values noisier.
- **Zeroing negatives:** negative values set to zero hide evidence against a level.
- **Weak accents:** the curve in dB compresses accent differences.
- **The test clicks themselves.**

**Prediction:** S1 removes the effect of repetition fading over time, but adds the accumulating period error.

## Experiment 2: whether a beat exists vs how strong its evidence is

**Hypothesis:** the current "strongest repetition" mixes three separate things:
1. **Existence:** is there a periodic component at all?
2. **Share:** how much of the curve does it account for?
3. **Reliability:** is it stable across the clip?

Dense music lowers the share while existence and reliability stay high.

**Candidate measures, recorded as distributions, with no threshold proposed**
- **Share:** the current repetition value.
- **Significance:** how unusual the peak is compared with surrogate signals. Surrogates keep the sounds and their density but destroy any regular timing, for example by shuffling the gaps between sounds. The check takes the maximum over the whole 40–240 BPM range, so chance peaks are accounted for.
- **Reliability:** whether the best period agrees between the first and second half of the clip, and how sharp the peak is.

**Synthetic conditions**

| Group | Conditions |
|---|---|
| Beat present but diluted | A steady beat with 0–6 random extra sounds per second |
| Structured extras | Syncopated fills, strums with two attacks each, irregular "vocal-like" sounds |
| Beat present but drifting | The same beats with slowing or wandering tempo |
| No beat | Random clicks; bursty clusters; heavily jittered near-regular clicks; steady tones and chords |

**Measurements:** for each family, the distribution of share, significance and reliability, and how well each separates "beat present" from "no beat", as overlap plots or curves.

**Supports the hypothesis if:** significance or reliability stays high for diluted beats while share collapses, and stays low for every no-beat family.

**Contradicts it if:**
- significance also collapses as density rises, or
- bursty or near-regular no-beat signals look significant.

**Possible confounds**
- **The choice of surrogate decides what counts as chance.** For example, circular shifting keeps all regularity and is useless as a comparison.
- **Clip length,** and testing many tempos at once.
- **The 0.1 dB floor** acts before any of these measures.
- **The steady-chord ripple** is already a known failure.

## Experiment 3: tempo drift

This has two parts, kept separate in both code and conclusions.

**3A: the current single-tempo estimator, unchanged**
- **Hypotheses:**
  - The whole-clip peak sits near the clip's mean tempo.
  - Drift weakens the slower level's support more than the faster level's, producing confident wrong "clear" results.
- **Conditions:**
  - Steady slowing and speeding of 2, 4, 6 and 10% across the clip.
  - A sudden tempo change halfway through.
  - Slowing only at the end.
  - Smoothly swaying tempo (rubato).
  - Base tempos 70, 100 and 140 BPM, with and without 8ths.
- **Measurements:**
  - The estimate compared with the start, middle, mean, median and end tempo. All are reported, because no single "true" tempo exists.
  - The status.
  - The slow and fast support.
- **Shared runs:** 3A uses Experiment 1's signal generator, so S0 and S1 are compared under drift too.

**3B: a possible windowed estimator, later and separate**
- **Hypothesis:** estimates in overlapping windows can track the tempo's path, at a cost in precision and level consistency.
- **What varies:** window length 4, 6, 8 and 10 s, which must be at least 3 s for 40 BPM.
- **Measurements:**
  - error along the tempo path
  - how often the level flips between windows
  - a drift statistic as a data-quality flag
- **Possible confounds:** the trade-off between window length and lowest tempo, and level flips between windows.

**Needs your decision:** what one number should represent a drifting excerpt (start, mean, median or a range)? This also connects to the protocol's requirement for a "reasonably steady" tempo, because a drift measure could flag clips that don't meet it.

## Experiment 4: beat tracking without a supplied tempo

**Hypothesis:** no available tracker gives independent evidence about the metrical level.
- `beat_track` with no BPM given estimates its own tempo, which carries a built-in preference centred on 120 BPM.
- `plp` with no preference follows the strongest periodicity, which is the same evidence autocorrelation already uses.
- All of them read the same onset curve.

**Variants**
- `beat_track` with no BPM, under built-in preferences centred on 60, 120 and 240 BPM, and under a flat preference.
- `plp` with no preference.
- The tracker's path score for each candidate tempo, normalised per second.

**Synthetic conditions**

| Group | Conditions |
|---|---|
| No defined level | Identical-audio pairs such as 70/140 BPM. Any decision here must come from the preference. |
| Level set by accents | Strong-weak alternation with accent ratios from 0.3 to 1.0 |
| Level set by sound | Low clicks on beats, high clicks on 8ths. This tests whether averaging over frequency bands loses level information. |
| Density | Several onset densities |

**Measurements**
- the level chosen
- whether that choice changes when the preference centre changes
- agreement with the autocorrelation's main estimate
- alternation and midpoint diagnostics

**Supports the hypothesis (no independence) if** the chosen level follows the preference centre or always matches the strongest periodicity.

**Contradicts it if** the choice stays the same across preference centres and follows the accent-defined level.

**Possible confounds:** the shared onset curve, tracker tightness, frame rounding, and the dB scale compressing accents.

## Recommended order

1. **Experiment 1 together with 3A.**
   - This is your top priority, and its cause is the most clearly isolated.
   - It changes one formula.
   - Drift is one of the main ways repetition fades, so S1's advantage has to hold under drift.
   - They share one signal generator.
2. **Experiment 2.** It needs the drift and density signals from step 1 as test families. It doesn't depend on which support formula wins, because the no-tempo check uses repetition, not support.
3. **Experiment 4.** It's the most likely to give a negative result. Level selection is also best studied after ranking is settled, otherwise the ranking bias and the tracker's behaviour get confused.
4. **Experiment 3B last, as a new feature.** It's a separate estimator and needs your decision on what a drifting excerpt's tempo is.

## When a change is justified
A mathematical change is justified only if all of the following hold:
1. **It fixes the problem** in the conditions that isolate its cause: for S1, Δ stays near 1.
2. **It has a clear reason,** not just a better score.
3. **It causes no regressions** in the existing synthetic tests.
4. **It holds up later on recordings whose tempos are still unseen.** Steps 1 to 3 alone can only show that a change is safe to try.
