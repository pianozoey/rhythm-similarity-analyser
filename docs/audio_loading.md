# Loading and checking audio

What `src/rhythm_similarity/audio.py` does to a recording, and what it cannot
guarantee. It has been tested on synthetic files only, not yet on music.

## Steps

1. **Decode** the whole file (WAV, FLAC or MP3; mono or stereo).
2. **Cut** the clip at whole source samples.
3. **Check** it, at the original sample rate.
4. **Average** the channels: M = (L + R) / 2.
5. **Resample** to `target_sample_rate`, 22,050 Hz by default.

The metadata keeps the original file's name, SHA-256 fingerprint, format, sample
rate, channel count and duration, plus the clip position, conversions, decoder
version, measurements and warnings.

**Sample rate.** A rate of r can only hold frequencies below r / 2, so 22,050 Hz
keeps everything up to about 11,025 Hz. It is a starting default, to be compared
with 44,100 Hz on development recordings by onset accuracy. A file is never
upsampled. When rates are compared, window and hop lengths must be matched in
*seconds*, or two things change at once.

**Loudness** is left unchanged. Whether overall volume affects onset strength
must be **verified on the onset calculation we implement**. It is an open check,
not an assumption.

**Analysis segment.** Separately from the clip, the clip plus up to 0.5 s
either side (`context_s`) is converted for onset analysis. The clip's own samples
do not change, and a warning names any edge with less extra audio.

**Clip edges.** Resampling treats everything outside the clip as silence. With
noise at 44,100 Hz, this changed roughly the first 2 ms by more than 1%. Cutting
into a sounding note can also look like an onset, which step 2 must handle.

## Cancellation ratio

Measured over all samples of the clip, before resampling:

    ratio = mean(M^2) / ((mean(L^2) + mean(R^2)) / 2)
          = 1/2 + mean(L R) / (mean(L^2) + mean(R^2))

The second line follows from M^2 = (L^2 + R^2 + 2LR) / 4.

| Case | Ratio |
|---|---|
| L and R identical | 1 |
| mean(LR) = 0, including sound in one channel only | 0.5 |
| R = -L/2 | 0.1 |
| R = -L | 0, and the clip is rejected |

Below **0.25** gives a warning. For equally loud channels that means a
correlation below -0.5. The threshold is **provisional, not an established
cutoff**. One number covers all frequencies and the whole clip, so a single
cancelling instrument can go unnoticed.

The other warning limits are also provisional: more than 0.1% of samples at 0.999
of full scale or above, and 1 s or more at least 60 dB below the loudest 0.1 s
window. All measurements are saved, so limits can be revised.

## MP3 timing

Three timelines must be kept apart:

| Timeline | Second 0 is |
|---|---|
| **Source** | The start of the audio before it was made into an MP3. Usually unknown to us |
| **Decoded** | The first sample *our* decoder returns. **All our times use this** |
| **Clip** | The first sample of the clip |

    decoded time = start_frame / source rate + n / output rate

MP3 encoding adds silence at the start. A header can state how much, so that a
decoder can remove it. We compared the decoded timeline with the known original,
using one synthetic file and 44,100 Hz MP3s:

| File | libsndfile 1.2.2 (ours) | ffmpeg 8.1.2 | macOS Core Audio |
|---|---|---|---|
| Header, encoded by libsndfile | 0 | 0 | 0 |
| Header, encoded by ffmpeg | 0 | 0 | 576 samples (13 ms) late |
| No header | 1,105 samples (25 ms) late | 1,105 late | 576 late |

Without a header, libsndfile also misjudged the length. A variable-bitrate file
returned 292,086 of about 892,800 frames, **with no error**. So the loader:

- **rejects** an MP3 without a Xing/Info length header;
- rejects an MP3 whose decoded length differs from its stated length;
- records the stated start delay, and **warns** if there is none.

**What this does not solve**

- Even a stated delay may be wrong, and it says nothing about earlier conversions
  or silence added before the MP3 was made.
- **Converting to WAV fixes the timeline but does not correct it.** Any delay the
  converter left in becomes part of the WAV. The WAV is then a new source file
  with its own fingerprint, so record the original and the converter too.
- Onsets marked by hand belong to the timeline of the software used. Mark them
  on the same decoded audio that is analysed. Even then, the marking software may
  add its own offset, so check it with a click at a known time.
- A constant delay cancels in gaps between onsets, (t2 + c) - (t1 + c) = t2 - t1.
  It does not cancel in onset positions, clip boundaries or comparisons with
  hand-marked onsets.

## Other known gaps

- A WAV cut short during download may load normally, because libsndfile accepts
  the shorter length. Compare the recorded duration with the source page.
- Passing every check says nothing about whether a song is musically suitable.
