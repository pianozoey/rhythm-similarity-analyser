"""Onset strength (spectral flux) and onset picking.

Two separate outputs:

* ``onset_strength`` - the primary output: a curve, in dB per mel band, of how
  much the spectrum rises at each moment.
* ``detect_onsets`` - the moments picked from that curve as onsets.

Peak picking compares each frame with its neighbours on a copy of the curve
scaled to 0-1 within the clip. That scaling alone cannot tell a strong rise from
a trivial one, so an optional minimum in dB per band can also be required.

An onset is any sudden spectral rise: a drum, a syllable, a chord change or a
detection error. Nothing here identifies which.

Both work on the analysis segment (the clip plus up to 0.5 s either side), but
only onsets inside the clip are kept. All times are decoded-file times.
"""

import math
from dataclasses import asdict, dataclass, replace
from typing import Any

import librosa
import numpy as np

from rhythm_similarity.audio import AudioClip

# Fixed parts of the calculation, recorded with every result.
FIXED = {
    "window": "hann",
    "center": True,
    "pad_mode": "constant",
    "spectrogram_power": 2.0,
    "fmin_hz": 0.0,
    "fmax": "sample_rate / 2",
    "mel_scale": "slaney",
    "mel_norm": "slaney",
    "db_reference": 1.0,
    "aggregate": "mean over mel bands",
    "normalisation": "(x - min) / (max - min), min and max over the clip's frames",
    "peak_method": "greedy, earliest first (librosa's rule, written out here)",
}


@dataclass(frozen=True)
class OnsetSettings:
    """Every adjustable setting. Peak-picking times are in seconds.

    Peak-picking settings are converted to whole frames by librosa's own rule,
    ``floor(seconds * sample_rate / hop_length)``, plus 1 for the two "post"
    windows, so they keep their meaning when the hop length changes.
    ``describe()`` reports the frames actually used.
    """

    n_fft: int = 2048  # samples per analysis window
    hop_length: int = 128  # samples between frames
    n_mels: int = 128
    lag: int = 4  # frames between the two spectra compared
    top_db: float = 80.0  # dB below the segment's loudest value that is kept
    amin: float = 1e-10  # smallest power converted to dB (-100 dB)
    pre_max_s: float = 0.03
    # Default since 18 December 2026 (Option 1): a peak must also be at least as
    # high as the next 29 ms, so one slow rise gives one onset, at its top.
    # The earlier default, 0.0, is kept as BASELINE in onset_configs.py.
    post_max_s: float = 0.03
    pre_avg_s: float = 0.10
    post_avg_s: float = 0.10
    wait_s: float = 0.03
    delta: float = 0.07  # on the normalised curve
    # Smallest curve value, in dB per band, that can be an onset. None means no
    # minimum. Deliberately unset until development recordings are inspected.
    min_strength_db: float | None = None

    def __post_init__(self) -> None:
        for name in ("n_fft", "hop_length", "n_mels", "lag"):
            value = getattr(self, name)
            if not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer, got {value}")
        if self.hop_length > self.n_fft:
            raise ValueError("hop_length cannot exceed n_fft")
        for name in ("top_db", "amin", "pre_max_s", "post_max_s", "pre_avg_s",
                     "post_avg_s", "wait_s", "delta"):
            value = getattr(self, name)
            if not (math.isfinite(value) and value >= 0):
                raise ValueError(f"{name} must be zero or more, got {value}")
        if self.amin == 0:
            raise ValueError("amin must be positive")
        minimum = self.min_strength_db
        if minimum is not None and not (math.isfinite(minimum) and minimum >= 0):
            raise ValueError(f"min_strength_db must be zero or more, got {minimum}")

    def peak_frames(self, sample_rate: int) -> dict[str, int]:
        """Convert the peak-picking times to frames, as librosa does."""

        def frames(seconds: float) -> int:
            return int(seconds * sample_rate // self.hop_length)

        return {
            "pre_max": frames(self.pre_max_s),
            "post_max": frames(self.post_max_s) + 1,
            "pre_avg": frames(self.pre_avg_s),
            "post_avg": frames(self.post_avg_s) + 1,
            "wait": frames(self.wait_s),
        }

    def describe(self, sample_rate: int) -> dict[str, Any]:
        """Every setting, with frame-based values also given in milliseconds."""
        frame_ms = 1000 * self.hop_length / sample_rate
        peak = self.peak_frames(sample_rate)
        return {
            "sample_rate": sample_rate,
            **asdict(self),
            "frame_spacing_ms": frame_ms,
            "window_ms": 1000 * self.n_fft / sample_rate,
            "lag_ms": self.lag * frame_ms,
            "time_shift_frames": self.lag + self.n_fft // (2 * self.hop_length),
            "peak_picking": {
                name: {"frames": count, "ms": count * frame_ms}
                for name, count in peak.items()
            },
            "min_separation": {
                "frames": peak["wait"] + 1,
                "ms": (peak["wait"] + 1) * frame_ms,
            },
            "fixed": FIXED,
            "librosa": librosa.__version__,
        }


@dataclass(frozen=True, eq=False)
class OnsetStrength:
    """The onset-strength curve over the whole analysis segment.

    ``values[k]`` is the mean rise, in dB per mel band, between the window that
    ends at ``times_s[k]`` and the window ``lag`` frames earlier.
    """

    values: np.ndarray
    times_s: np.ndarray  # decoded-file times
    excerpt_start_s: float
    excerpt_end_s: float
    sample_rate: int
    settings: OnsetSettings
    max_db: float  # loudest mel-band level in the segment, before the floor
    warnings: tuple[str, ...]

    @property
    def volume_dependent(self) -> bool:
        """True if the fixed amin floor, not top_db, sets the quietest level.

        Scaling the audio by g adds 20 log10(g) dB to every value, which cancels
        in the differences, but only while the floor is max_db - top_db. Once
        that falls below 10 log10(amin), quiet parts sit at a fixed floor and
        the curve depends on overall volume.
        """
        return self.max_db - self.settings.top_db < 10 * math.log10(self.settings.amin)

    @property
    def in_excerpt(self) -> np.ndarray:
        """True for frames whose time lies inside the clip."""
        return (self.times_s >= self.excerpt_start_s - 1e-9) & (
            self.times_s < self.excerpt_end_s - 1e-9
        )

    def scale(self) -> tuple[float, float]:
        """The minimum and maximum of the curve over the clip's frames."""
        inside = self.values[self.in_excerpt]
        return float(inside.min()), float(inside.max())

    def normalised(self) -> np.ndarray:
        """The curve scaled so the clip's frames span 0 to 1.

        Used for peak picking and plots only. Frames in the extra audio may fall
        outside 0-1. A flat clip gives zeros rather than dividing by zero.
        """
        low, high = self.scale()
        if high == low:
            return np.zeros_like(self.values)
        return (self.values - low) / (high - low)


@dataclass(frozen=True, eq=False)
class Onsets:
    """Onsets picked inside the clip, with the curve values at each."""

    times_s: np.ndarray  # decoded-file times
    strengths: np.ndarray  # curve value at each onset, dB per band
    excerpt_start_s: float
    excerpt_end_s: float
    curve_min: float  # the normalisation, over the clip's frames
    curve_max: float
    # Peaks inside the clip that met the neighbour rules but fell below
    # min_strength_db. Always 0 when no minimum is set.
    n_below_minimum: int
    settings: dict[str, Any]
    warnings: tuple[str, ...]

    @property
    def times_in_clip_s(self) -> np.ndarray:
        """Onset times measured from the start of the clip."""
        return self.times_s - self.excerpt_start_s

    def metadata(self) -> dict[str, Any]:
        """Everything needed to reproduce and interpret the result, as JSON."""
        return {
            "n_onsets": len(self.times_s),
            "times_in_clip_s": self.times_in_clip_s.tolist(),
            "excerpt_start_s": self.excerpt_start_s,
            "excerpt_end_s": self.excerpt_end_s,
            "curve_min": self.curve_min,
            "curve_max": self.curve_max,
            "n_below_minimum": self.n_below_minimum,
            "settings": self.settings,
            "warnings": list(self.warnings),
        }


def onset_strength(
    clip: AudioClip, settings: OnsetSettings | None = None
) -> OnsetStrength:
    """Compute spectral flux on the clip's analysis segment.

    1. Mel power spectrogram P(b, k): band b, frame k.
    2. D = 10 log10(max(P, amin)), then raise anything more than top_db below
       the segment's maximum up to that level.
    3. Rise(k) = mean over b of max(0, D(b, k) - D(b, k - lag)).
    4. Shift by n_fft / (2 hop) frames, so each value is dated at the newest
       sample of the later window rather than at its centre.
    """
    settings = settings or OnsetSettings()
    segment = clip.segment
    sr = segment.sample_rate
    if len(segment.samples) < settings.n_fft:
        raise ValueError("the analysis segment is shorter than one window")
    power = librosa.feature.melspectrogram(
        y=segment.samples,
        sr=sr,
        n_fft=settings.n_fft,
        hop_length=settings.hop_length,
        window=FIXED["window"],
        center=FIXED["center"],
        pad_mode=FIXED["pad_mode"],
        power=FIXED["spectrogram_power"],
        n_mels=settings.n_mels,
        fmin=FIXED["fmin_hz"],
        fmax=sr / 2,
        htk=False,
        norm=FIXED["mel_norm"],
    )
    db = librosa.power_to_db(
        power, ref=FIXED["db_reference"], amin=settings.amin, top_db=settings.top_db
    ).astype(np.float64)
    max_db = float(10 * np.log10(max(power.max(), settings.amin)))
    lag = settings.lag
    rise = np.maximum(0.0, db[:, lag:] - db[:, :-lag]).mean(axis=0)
    shift = settings.lag + settings.n_fft // (2 * settings.hop_length)
    n_frames = db.shape[1]
    values = np.concatenate([np.zeros(shift), rise])[:n_frames]
    warnings = segment.boundary_warnings()
    if max_db - settings.top_db < 10 * math.log10(settings.amin):
        warnings += (
            f"the loudest mel band is only {max_db:.1f} dB, so the {settings.amin:g} "
            "power floor applies and the curve depends on overall volume",
        )
    return OnsetStrength(
        values=values,
        times_s=segment.start_s + np.arange(n_frames) * settings.hop_length / sr,
        excerpt_start_s=segment.excerpt_start_s,
        excerpt_end_s=segment.excerpt_end_s,
        sample_rate=sr,
        settings=settings,
        max_db=max_db,
        warnings=warnings,
    )


def detect_onsets(strength: OnsetStrength) -> Onsets:
    """Pick onsets from a curve and keep those inside the clip.

    With x the curve scaled to 0-1 over the clip's frames, frame n is an onset
    if, counting in frames:

    * x[n] equals the maximum of x[n - pre_max] ... x[n + post_max - 1];
    * x[n] is at least delta above the mean of x[n - pre_avg] ... x[n + post_avg - 1];
    * the raw curve at n is at least min_strength_db dB per band, if set;
    * it comes more than ``wait`` frames after the previous onset.

    Frames are visited in time order and the first qualifying one is taken.
    A frame rejected by the minimum does not start a wait, so it cannot hide a
    stronger onset just after it.
    """
    settings = strength.settings
    inside = strength.in_excerpt
    low, high = strength.scale()
    passes = pick_peaks(
        strength.normalised(),
        settings.peak_frames(strength.sample_rate),
        settings.delta,
    )
    candidates = passes[inside[passes]]
    minimum = settings.min_strength_db
    if minimum is None:
        peaks = candidates
    else:
        allowed = strength.values >= minimum
        peaks = pick_peaks(
            strength.normalised(),
            settings.peak_frames(strength.sample_rate),
            settings.delta,
            allowed,
        )
        peaks = peaks[inside[peaks]]
    return Onsets(
        times_s=strength.times_s[peaks],
        strengths=strength.values[peaks],
        excerpt_start_s=strength.excerpt_start_s,
        excerpt_end_s=strength.excerpt_end_s,
        curve_min=low,
        curve_max=high,
        n_below_minimum=int(np.sum(strength.values[candidates] < minimum))
        if minimum is not None
        else 0,
        settings=settings.describe(strength.sample_rate),
        warnings=strength.warnings,
    )


def pick_peaks(
    x: np.ndarray,
    frames: dict[str, int],
    delta: float,
    allowed: np.ndarray | None = None,
) -> np.ndarray:
    """librosa's greedy peak picker, with an optional mask of allowed frames.

    Without ``allowed`` this gives the same peaks as
    ``librosa.util.peak_pick(..., method="greedy")``. A frame where ``allowed``
    is False is skipped exactly as if it had failed the other rules.
    """
    n_frames = len(x)
    peaks = []
    n = 0
    while n < n_frames:
        lo_max = max(0, n - frames["pre_max"])
        hi_max = min(n + frames["post_max"], n_frames)
        lo_avg = max(0, n - frames["pre_avg"])
        hi_avg = min(n + frames["post_avg"], n_frames)
        if (
            (allowed is None or allowed[n])
            and x[n] == x[lo_max:hi_max].max()
            and x[n] >= x[lo_avg:hi_avg].mean() + delta
        ):
            peaks.append(n)
            n += frames["wait"] + 1
        else:
            n += 1
    return np.array(peaks, dtype=int)


def count_by_threshold(
    strength: OnsetStrength, thresholds: list[float | None]
) -> list[dict[str, Any]]:
    """Detect onsets once per minimum and report the counts, for comparison.

    Every other setting stays as in ``strength.settings``. Use this to inspect
    how a threshold behaves on development recordings, never to choose one by
    its effect on similarity results.
    """
    clip_s = strength.excerpt_end_s - strength.excerpt_start_s
    rows = []
    for threshold in thresholds:
        settings = replace(strength.settings, min_strength_db=threshold)
        onsets = detect_onsets(replace(strength, settings=settings))
        rows.append(
            {
                "min_strength_db": threshold,
                "n_onsets": len(onsets.times_s),
                "onsets_per_s": len(onsets.times_s) / clip_s,
                "n_below_minimum": onsets.n_below_minimum,
            }
        )
    return rows
