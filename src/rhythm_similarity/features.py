"""Turn one clip's onsets, onset-strength curve and tempo into rhythm features.

* Onset density: detected onsets per second.
* Density variation: how much that rate changes between 2 s windows.
* IOIs: the gaps between successive onsets, in seconds, and as *shape* (each gap
  divided by the clip's mean gap), the form the protocol uses for comparison.
* Periodicity in seconds: the autocorrelation of the onset-strength curve, read
  at fixed delays in seconds.
* Periodicity in beats: the same autocorrelation, read at fixed delays in beats
  of the estimated tempo.
* log2 tempo.

This module only describes one clip at a time. It never compares clips: distances,
scaling across recordings and weights belong elsewhere.

A feature that cannot be computed is None, never 0 or a guess, and ``notes`` says
why. Without a tempo, only the two tempo-dependent features are None (protocol,
section 10). Tapped tempos are never used.
"""

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Any

import numpy as np

from rhythm_similarity.onsets import Onsets, OnsetStrength
from rhythm_similarity.tempo import TempoEstimate, autocorrelation


@dataclass(frozen=True)
class FeatureSettings:
    """The density window, and the delays at which periodicity is read.

    PROVISIONAL: working choices, not frozen. The range in beats is 0.2 to 2.0 s
    (the range in scripts/sensitivity_post_max.py) at 120 BPM, the centre of the
    tempo preference. The range in seconds ends at 6.0 s, which is 4 beats at 40
    BPM, so it reaches 4 beats at every tempo from 40 BPM up. The estimator's
    slack allows 39.8 BPM, where 4 beats last 6.03 s. The 2 s density window also
    comes from that script.
    """

    min_lag_s: float = 0.2
    max_lag_s: float = 6.0
    lag_step_s: float = 0.005  # just under one frame (5.8 ms)
    min_lag_beats: float = 0.4
    max_lag_beats: float = 4.0
    lag_step_beats: float = 0.01
    density_window_s: float = 2.0

    def __post_init__(self) -> None:
        for name, value in asdict(self).items():
            if not (isfinite(value) and value > 0):
                raise ValueError(f"{name} must be positive, got {value}")
        if self.min_lag_s >= self.max_lag_s:
            raise ValueError("min_lag_s must be below max_lag_s")
        if self.min_lag_beats >= self.max_lag_beats:
            raise ValueError("min_lag_beats must be below max_lag_beats")

    @property
    def lags_s(self) -> np.ndarray:
        """The delays, in seconds, of every periodicity-in-seconds curve."""
        return _grid(self.min_lag_s, self.max_lag_s, self.lag_step_s)

    @property
    def lags_beats(self) -> np.ndarray:
        """The delays, in beats, of every periodicity-in-beats curve."""
        return _grid(self.min_lag_beats, self.max_lag_beats, self.lag_step_beats)


@dataclass(frozen=True, eq=False)
class RhythmFeatures:
    """The features of one clip. None means the feature could not be computed."""

    n_onsets: int
    density_per_s: float
    density_variation: float  # onsets per second
    ioi_s: np.ndarray | None  # in time order
    ioi_shape: np.ndarray | None  # ioi_s / mean(ioi_s), so its mean is 1
    periodicity_s: np.ndarray | None  # at settings.lags_s
    periodicity_beats: np.ndarray | None  # at settings.lags_beats
    log2_tempo: float | None
    # Not features: where the tempo came from, so octave doubts stay visible.
    tempo_bpm: float | None
    tempo_status: str  # "clear", "ambiguous" or "no_tempo"
    tempo_alternatives_bpm: tuple[float, ...]
    settings: FeatureSettings
    notes: tuple[str, ...]  # why anything is missing
    warnings: tuple[str, ...]  # carried over from the earlier steps

    def metadata(self) -> dict[str, Any]:
        """Every feature and setting, unrounded, ready to save as JSON."""

        def plain(values: np.ndarray | None) -> list[float] | None:
            return None if values is None else values.tolist()

        return {
            "n_onsets": self.n_onsets,
            "density_per_s": self.density_per_s,
            "density_variation": self.density_variation,
            "ioi_s": plain(self.ioi_s),
            "ioi_shape": plain(self.ioi_shape),
            "periodicity_s": plain(self.periodicity_s),
            "periodicity_beats": plain(self.periodicity_beats),
            "log2_tempo": self.log2_tempo,
            "tempo_bpm": self.tempo_bpm,
            "tempo_status": self.tempo_status,
            "tempo_alternatives_bpm": list(self.tempo_alternatives_bpm),
            "settings": asdict(self.settings),
            "notes": list(self.notes),
            "warnings": list(self.warnings),
        }


def onset_density(onsets: Onsets) -> float:
    """Detected onsets divided by the clip's length in seconds."""
    return len(onsets.times_s) / (onsets.excerpt_end_s - onsets.excerpt_start_s)


def density_variation(onsets: Onsets, window_s: float) -> float:
    """Standard deviation (dividing by n) of onsets per second between windows.

    The windows follow one another from the start of the clip and must fill it
    exactly, so that no onset is left out. 0 means equally busy throughout.
    """
    length = onsets.excerpt_end_s - onsets.excerpt_start_s
    n_windows = round(length / window_s)
    if n_windows < 2 or abs(n_windows * window_s - length) > 1e-6:
        raise ValueError(
            f"a {length:g} s clip does not divide into two or more {window_s:g} s windows"
        )
    # Rounding can put an accepted onset up to 1e-9 s before the clip's start.
    times = np.maximum(onsets.times_in_clip_s, 0.0)
    counts, _ = np.histogram(times, n_windows, (0.0, length))
    return float((counts / window_s).std())


def inter_onset_intervals(onsets: Onsets) -> np.ndarray:
    """Gaps between successive onsets, in seconds and in time order.

    N onsets give N - 1 gaps. The stretches before the first onset and after the
    last are not gaps between onsets, so they are left out.
    """
    return np.diff(onsets.times_s)


def ioi_shape(ioi_s: np.ndarray) -> np.ndarray:
    """Each gap divided by the mean gap: how uneven they are, not how long."""
    if len(ioi_s) == 0:
        raise ValueError("there are no intervals")
    return ioi_s / ioi_s.mean()


def periodicity_at(strength: OnsetStrength, lags_s: np.ndarray) -> np.ndarray:
    """The curve's autocorrelation at the given delays in seconds.

    Uses the tempo estimator's own ``autocorrelation`` on the clip's frames, with
    straight lines between frames. 1 is a perfect repeat and 0 is none; values
    can be negative. Delays beyond half the clip rest on too little overlap, the
    limit the tempo estimator also uses, and are refused.
    """
    r = autocorrelation(strength.values[strength.in_excerpt])
    frames = np.asarray(lags_s) * strength.sample_rate / strength.settings.hop_length
    if frames.max() > len(r) / 2:
        raise ValueError(
            f"the clip is too short: a delay of {np.max(lags_s):.2f} s needs a "
            f"clip of at least {2 * np.max(lags_s):.2f} s"
        )
    return np.interp(frames, np.arange(len(r)), r)


def beats_to_seconds(lags_beats: np.ndarray, tempo_bpm: float) -> np.ndarray:
    """One beat lasts 60 / BPM seconds."""
    return np.asarray(lags_beats) * 60 / tempo_bpm


def extract_features(
    strength: OnsetStrength,
    onsets: Onsets,
    tempo: TempoEstimate,
    settings: FeatureSettings | None = None,
) -> RhythmFeatures:
    """Compute every feature of one clip from the outputs of the earlier steps.

    ``onsets`` and ``tempo`` must come from ``strength``. An ambiguous tempo is
    used as it is (protocol, section 10), with its alternatives recorded.
    """
    settings = settings or FeatureSettings()
    if (onsets.excerpt_start_s, onsets.excerpt_end_s) != (
        strength.excerpt_start_s, strength.excerpt_end_s
    ):
        raise ValueError("the onsets and the curve come from different clips")
    notes: list[str] = []

    gaps = shape = None
    if len(onsets.times_s) >= 2:
        gaps = inter_onset_intervals(onsets)
        shape = ioi_shape(gaps)
    else:
        notes.append("fewer than two onsets, so there are no intervals")

    # The estimator reports no autocorrelation when the curve never rises above
    # its floor. A ripple that small can repeat perfectly without being rhythm.
    in_seconds = None
    if tempo.strongest_acf is None:
        notes.append(
            "the onset-strength curve is almost flat, so there is no periodicity"
        )
    else:
        in_seconds = periodicity_at(strength, settings.lags_s)

    in_beats = None
    if tempo.tempo_bpm is None:
        notes.append(
            "no tempo, so log2 tempo and periodicity in beats are missing: "
            + "; ".join(tempo.reasons)
        )
    else:
        in_beats = periodicity_at(
            strength, beats_to_seconds(settings.lags_beats, tempo.tempo_bpm)
        )

    return RhythmFeatures(
        n_onsets=len(onsets.times_s),
        density_per_s=onset_density(onsets),
        density_variation=density_variation(onsets, settings.density_window_s),
        ioi_s=gaps,
        ioi_shape=shape,
        periodicity_s=in_seconds,
        periodicity_beats=in_beats,
        log2_tempo=tempo.log2_bpm,
        tempo_bpm=tempo.tempo_bpm,
        tempo_status=tempo.status,
        tempo_alternatives_bpm=tuple(c.bpm for c in tempo.alternatives),
        settings=settings,
        notes=tuple(notes),
        warnings=tuple(dict.fromkeys(onsets.warnings + tempo.warnings)),
    )


def _grid(first: float, last: float, step: float) -> np.ndarray:
    """Evenly spaced values from first to last, both included."""
    return first + step * np.arange(round((last - first) / step) + 1)
