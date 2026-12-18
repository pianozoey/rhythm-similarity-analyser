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
| `post_max` | 0 s | 1 | 5.8 ms |
| `pre_avg` | 0.10 s | 17 | 98.7 ms |
| `post_avg` | 0.10 s | 18 | 104.5 ms |
| `wait` | 0.03 s | 5 | 29.0 ms |
| `delta` | 0.07, on the 0-1 curve | | |
| `min_strength_db` | **Unset** (no minimum) | | |

**The rule.** The curve x is scaled to 0-1 using the min and max over the clip's
own frames, so a loud event in the extra audio cannot set the scale. Frames are
visited in order. Frame n is an onset if it:

- equals the max of frames n-5 ... n (29 ms back, nothing ahead, because
  `post_max` = 1 frame means n only);
- is at least 0.07 above the mean of frames n-17 ... n+17 (about 99 ms either
  side);
- is at least `min_strength_db` on the raw curve, if a minimum is set;
- is at least 6 frames (34.8 ms) after the previous onset.

A frame that fails the minimum is treated like one that fails the other rules:
it does not start the 6-frame wait. If weak peaks were removed *after* picking
instead, a rejected rise could still block a strong onset up to 35 ms later.
The rule is written out in `pick_peaks` for this reason. A test confirms that,
with no minimum, it picks exactly the same frames as librosa.

The window ranges stop one frame short of `n + post`. With librosa's default hop
of 512 the same seconds give 1, 1, 4, 5 and 1 frames. At 44,100 Hz, use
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
| Clicks at 60 to 180 BPM, 1,000 Hz, light noise | All found, none extra. **Always late**, by 4 to 11 ms (mean about 8 ms) |
| Two equal clicks | Merged when 60 ms apart or less, separate at 80 ms |
| Steady tone | Curve below 0.01 dB per band, but **dozens of onsets** (see below) |
| Low clicks cut off abruptly at 100 ms | Extra onsets about 130 ms after each click |
| Gain 0.1 and 0.01 | Same curve (within 10^-5) and identical onset times |

**Late detections.** The bias is not corrected. Correcting it would fit a
constant to one kind of synthetic click. It cancels in IOIs, but not when
comparing with hand-marked onsets.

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

## Known limits, unchanged

- **Late by 4 to 11 ms** on synthetic clicks. Not corrected.
- **Equal onsets 60 ms apart or less merge**, mainly because of the 93 ms window.
  The window is unchanged until development recordings have been inspected.
