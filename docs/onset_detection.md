# Onset strength and onset detection

What `src/rhythm_similarity/onsets.py` does. **Everything measured here used
synthetic audio, which checks the code, not its usefulness on music.** That needs
onsets marked by ear on development recordings, compared with detections.

An onset is any sudden spectral rise: a drum, a syllable, a chord change, or an
artefact. Nothing here says which.

## Two outputs

| Output | Contents |
|---|---|
| `OnsetStrength` | **The primary output:** the raw curve in dB per band, with times, `max_db` and warnings, over the whole analysis segment. `normalised()` gives a 0-1 copy for plots |
| `Onsets` | Onset times inside the clip, the raw curve value at each, the scaling used, how many peaks fell below the minimum, every setting and warnings |

All times are decoded-file times (see [audio_loading.md](audio_loading.md)).
`times_in_clip_s` measures from the start of the clip.

## The curve

1. Mel power spectrogram P(b, k), for band b and frame k: Hann window, zero
   padding at the ends, 0 Hz to half the sample rate, Slaney mel bands.
2. D = 10 log10(max(P, amin)). Anything more than `top_db` below the segment's
   maximum is raised to that level.
3. Rise(k) = mean over b of max(0, D(b, k) - D(b, k - lag)). The unit is dB per
   band.
4. Each value is dated at the newest sample of the later window. That is a shift
   of n_fft / (2 x hop) frames, so the first `lag + n_fft / (2 hop)` frames
   (12 frames, 70 ms) are zero. This is why extra audio is analysed either side.

This matches `librosa.onset.onset_strength` with the same settings (tested).

**Volume.** Scaling by g adds 20 log10(g) to every D, which cancels in step 3.
That holds only while the floor is set by `top_db`, that is, while
`max_db - top_db >= 10 log10(amin)`: the loudest band must be above -20 dB with
the defaults. Below that, the fixed floor applies and the curve depends on
volume. `volume_dependent` and a warning report this. A click track at 0.001 of
its original level crossed this line and its curve changed by more than 1 dB per
band. Note the floor is set by the *whole segment's* loudest value.

## Settings

Defaults at 22,050 Hz. Every setting below is adjustable. Peak-picking times are
given in seconds and converted by librosa's own rule,
`floor(seconds x sample_rate / hop)`, plus 1 for the "post" windows. They keep
their meaning when the hop changes, and the frames used are recorded.

| Setting | Value | Frames | Duration |
|---|---|---|---|
| `n_fft` (window) | 2,048 samples | | 92.9 ms |
| `hop_length` (frame spacing) | 128 samples | 1 | 5.8 ms |
| `n_mels` | 128 | | |
| `lag` | 4 frames | 4 | 23.2 ms |
| `top_db`, `amin` | 80 dB, 10^-10 | | |
| `pre_max` | 0.03 s | 5 | 29.0 ms |
| `post_max` | 0.03 s (0 s before 18 December 2026) | 6 | 34.8 ms: the frame and the next 5 (29 ms ahead) |
| `pre_avg` | 0.10 s | 17 | 98.7 ms |
| `post_avg` | 0.10 s | 18 | 104.5 ms |
| `wait` | 0.03 s | 5 | 29.0 ms |
| `delta` | 0.07, on the 0-1 curve | | |
| `min_strength_db` | **Unset** (no minimum) | | |

**The rule.** The curve x is scaled to 0-1 using the min and max over the clip's
own frames, so a loud event in the extra audio cannot set the scale. Frames are
visited in order. Frame n is an onset if it:

- equals the max of frames n-5 ... n+5 (29 ms back and 29 ms ahead, because
  `post_max` = 6 frames means n ... n+5). Before 18 December 2026 it looked
  back only: `post_max` was 1 frame, meaning n only (see "Forward-looking peak
  comparison" below);
- is at least 0.07 above the mean of frames n-17 ... n+17 (about 99 ms either
  side);
- is at least `min_strength_db` on the raw curve, if a minimum is set;
- is at least 6 frames (34.8 ms) after the previous onset.

A frame that fails the minimum is treated like one that fails the other rules:
it does not start the 6-frame wait. If weak peaks were removed *after* picking
instead, a rejected rise could still block a strong onset up to 35 ms later.
The rule is written out in `pick_peaks` for this reason. A test confirms that,
with no minimum, it picks exactly the same frames as librosa given the same
settings. librosa's own default `post_max` is 0, so the default here differs
from librosa's `onset_detect` in that one setting.

The window ranges stop one frame short of `n + post`. With librosa's default hop
of 512 the same seconds give 1, 2, 4, 5 and 1 frames. At 44,100 Hz, use
`n_fft=4096, hop_length=256` to keep the same durations.

## Clip edges

The clip plus up to 0.5 s either side is analysed. Only onsets inside the clip
are kept, and the clip's own samples are unchanged. A warning names any edge with
less than 0.5 s of extra audio.

With steady noise under some clicks and **no** extra audio, a false onset
appeared exactly 70 ms into the clip, the first frame after the padding. With
0.5 s extra it did not.

## Measured on synthetic audio

| Check | Result |
|---|---|
| Clicks at 60 to 180 BPM, 1,000 Hz, light noise | All found, none extra. **Always late**: by 20 to 27 ms (mean about 24 ms, sd 1.7) with the default; by 4 to 11 ms (mean about 8 ms, sd 1.8) with BASELINE |
| Two equal clicks | Merged when 60 ms apart or less, separate at 70 ms and more, with either setting |
| Steady tone | Curve below 0.01 dB per band, but **dozens of onsets** (see below) |
| Low clicks cut off abruptly at 100 ms | Extra onsets about 130 ms after each click (measured with BASELINE) |
| Gain 0.1 and 0.01 | Same curve (within 10^-5) and identical onset times |

**Late detections.** The bias is not corrected. Correcting it would fit a
constant to one kind of synthetic click. On clicks it is nearly constant, so it
cancels in IOIs, but not when comparing with hand-marked onsets. On music the
default's delay varies from onset to onset; see "Timing cost" below.

**Merging.** The 35 ms `wait` is not the main limit. A second equal click raises
a 93 ms window that already contains the first by only about 3 dB. Short IOIs
are therefore under-counted, which affects density and IOI variation (H3).

**Abrupt cut-offs.** The test signal stopped at 3.6% of its starting level. That
is a real broadband transient, and the detector correctly found it, which shows
that onsets need not be musical events.

## Absolute minimum

Scaling to the clip's own maximum means every clip gets onsets, however weak its
largest rise. A steady tone peaking at 0.001 dB per band produced 37. Loud noise
under clicks also produced many. So the scaled curve alone cannot say whether a
peak matters.

`min_strength_db` adds a second condition on the **raw** curve, in dB per band.
It is a rise averaged over all 128 bands, so a large rise confined to a few bands
gives a small value.

- **It is unset by default.** A value will be chosen only after inspecting
  curves and hand-marked onsets on development recordings, by detection
  accuracy, never by its effect on similarity.
- `count_by_threshold(strength, [None, 0.5, 1, 2, ...])` reports the onsets,
  onsets per second and peaks below the minimum at each value, with all other
  settings unchanged.
- With a test value of 0.1 dB, the steady tone gave no onsets. Clicks peak at
  about 30 dB. Neither says where music falls.

## Forward-looking peak comparison (default since 18 December 2026)

**Status.** Adopted as the default on 18 December 2026, after the researcher
reviewed the comparison below. `OnsetSettings()` now has `post_max_s = 0.03`.
The earlier default is kept as `BASELINE` in
`src/rhythm_similarity/onset_configs.py`. Its results are kept too, and were all
made with `BASELINE`: the development plots and onset files in
`outputs/development/`, the listening review in
`data/annotations/detection_review.csv`, and the comparison files in
`outputs/development/post_max_test/`.

**The change.** `post_max_s` goes from 0 to 0.03 s, which is 6 frames: a frame
must now be at least as high as the next 5 frames (29 ms), as well as the
previous 5. Nothing else changes: the curve, `delta`, the averaging windows, the
35 ms minimum gap and the unset `min_strength_db` all stay as they are. The
curve does not depend on `post_max`, so features computed from the curve alone
are identical under both.

### Why it was introduced

The development recordings were checked by ear, in regions flagged from the
plots (`data/annotations/detection_review.csv`). Some attacks heard as one
produced two detections exactly 35 ms apart (**Type 1**). On the curve, each was
a single rise lasting more than 6 frames. With `post_max = 0` a frame only has
to beat the frames before it, so the detector fired early on the rise, waited
its 35 ms, and fired again while the curve was still climbing. Requiring the
frame to beat the next 29 ms too leaves only the top of the peak. This targets
how the duplicate arises; it was not tuned to the counts.

### What it removes

On the four development excerpts it removed exactly these five detections and
no others, and added none:

| Recording | Pair heard as one attack | Kept with the new default |
|---|---|---|
| dev03 Catharsy, "Drift" | 1:48.762 / 1:48.797 | 1:48.797 |
| dev03 | 1:50.933 / 1:50.968 | 1:50.979 |
| dev03 | 1:51.612 / 1:51.647 | 1:51.653 |
| dev03 | 1:53.127 / 1:53.162 | 1:53.162 |
| dev04 Freak Fandango Orchestra, "No means no" | 0:47.925 / 0:47.960 | 0:47.960 |

Every other region checked by ear kept the same detections, shifted slightly
later. That includes all genuine close attacks (116 to 168 ms apart) and all
weak attacks confirmed as real. Counts: dev01 40 to 40, dev02 97 to 97, dev03
115 to 111, dev04 86 to 85.

### Timing cost

Each onset is now dated at the top of its curve peak, not partway up the rise.

| | BASELINE | Default (`post_max_s = 0.03`) |
|---|---|---|
| Synthetic clicks, 96 at four tempos | 3.9 to 11.3 ms late, mean 7.8, sd 1.8 | 20.3 to 26.9 ms late, mean 23.8, sd 1.7 |
| Development recordings, shift from baseline | | 0 to 29 ms later, mean 12.3 ms |

The merging limit on equal clicks (60 ms merge, 70 ms separate) is unchanged.

**What this means for IOIs.** A constant delay cancels in IOIs. On clicks the
extra delay is nearly constant, so their IOIs are unaffected. On music it is
not: how far an onset moves depends on how long its rise lasts (0 to 5 frames),
so IOIs change by different amounts. Measured on the development excerpts, with
the five removals separated out:

- The timing shift alone changed IOI variation by at most 0.007 (about 1%) and
  the IOI-shape distribution by a Wasserstein distance of 0.009 to 0.023.
  Distances between different recordings were 0.107 to 0.315.
- Removing the five duplicates changed more. In dev03, IOI variation fell from
  0.539 to 0.502 in all (-0.037): removing the four duplicates accounts for
  0.539 to 0.508 (-0.030), and the timing shift for the remaining -0.007. That
  is mainly a correction of known errors, not a timing artefact.
- Periodicity (autocorrelation of the curve) and density were unchanged or
  changed only by the removed onsets.

The details are in "Downstream sensitivity" below. Absolute onset times are now
about 24 ms late on clicks instead of 8 ms. That matters only when comparing with
an external reference, such as hand-marked onsets. Neither the rising edge nor
the peak is known to be closer to where a listener places the attack: that needs
onsets marked by ear across a whole stretch.

### Why Type 2 duplicates remain

In "She Dreams in Blue", eight attacks heard as one gave two detections 35 to 93
ms apart (**Type 2**). Here the curve falls to 6 to 36 percent of the first peak
(about 85 percent in two cases) and rises again: there are two separate bursts of
spectral change, such as a pick noise and then the string, or one string after
another in a strum. Each is its own peak, so the forward comparison keeps both.

They are left unresolved because the curve cannot tell them apart from genuine
close attacks. Real attacks 116 ms apart in "No means no" show the same deep dip.
Only the gap separates them, with duplicates up to 93 ms and real attacks from
116 ms, and that margin rests on eight examples in one acoustic song. A longer
minimum gap would also set a hard floor on IOIs. Any fix is a separate decision.

### Downstream sensitivity (provisional features)

Computed by `scripts/sensitivity_post_max.py` on the four development
recordings, with provisional feature definitions (the feature step is not built
yet): density, density variation in 2 s windows, IOI variation and IOI shape as
in the protocol, and periodicity strength as the highest autocorrelation between
0.2 and 2.0 s.

| Feature | Largest change on one recording | Rankings of the 6 recording pairs |
|---|---|---|
| Periodicity curve and strength | none (identical) | unchanged |
| Density | -3.5% (dev03, removed onsets) | unchanged |
| IOI variation | -6.8% (dev03, mostly removed onsets) | one swap, caused by dev03's corrected value |
| IOI shape (Wasserstein) | 0.052 within dev03 | one swap of a near tie (0.107 against 0.110) |
| Density variation (2 s windows) | -5.8% (dev04) | several swaps; differences between recordings are small |
| Standardised summary vector | follows density variation | one pair moved from 5th to 3rd |

Three things drive the ranking changes. Option 1 moved dev03's IOI variation by
0.037 (0.030 of it from removing duplicates), about the size of the smallest
difference between recordings (0.036). Some pairs were nearly tied. And in density variation, one
onset more or less in a 2 s window shifts that window by 0.5 onsets per second.
Standardising over four recordings also magnifies small differences. So
detection errors of this size can reorder close pairs. That is a reason to
treat near ties cautiously in the main analysis whatever the setting, not a
problem specific to this change.

### Limits of this validation

- **Four recordings, one excerpt each.** They cover clear drums, a soft acoustic
  song, a dense distorted mix and fast subdivisions, but not every kind of music
  in the evaluation set.
- **Only flagged regions were checked by ear.** These were chosen from the plots,
  so overall precision and recall are unknown, and duplicates or misses elsewhere
  were not looked for.
- **No onset times were marked by ear across a whole stretch,** so the timing
  cost cannot be compared with where listeners hear attacks.
- **The judgements come from one listener,** the researcher, using Sonic
  Visualiser. Whether it removes the 576-sample MP3 start delay was not checked.
- **The Type 1 count is small:** five cases, four in one recording.

## Known limits

- **Late by 20 to 27 ms** on synthetic clicks with the default (4 to 11 ms with
  `BASELINE`), and by a varying amount on music. Not corrected.
- **Type 2 duplicates are unresolved.** One attack heard as one can still give
  two detections 35 to 93 ms apart when its curve has two separate peaks (eight
  cases in "She Dreams in Blue"). They cannot be told apart from genuine close
  attacks on the curve; see "Why Type 2 duplicates remain".
- **Equal onsets 60 ms apart or less merge**, mainly because of the 93 ms window.
  The window is unchanged until development recordings have been inspected.
