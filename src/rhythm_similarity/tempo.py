"""Estimate the beat-level tempo of a clip from its onset-strength curve.

0. If the raw curve never rises by at least 0.1 dB per band, there is no tempo.
1. Autocorrelation of the raw curve finds the delays at which it repeats.
2. Each peak between 40 and 240 BPM is a candidate beat period.
3. A candidate's score is its support (how well the curve repeats at 1, 2, 3 and
   4 beats) times a fixed preference for moderate tempos.
4. Beat tracking, run once per candidate, is reported as a diagnostic only. It
   never removes or reorders a candidate.
5. Alternatives are always kept, and close calls are marked ambiguous.

The preference is an assumption about listeners, not evidence from the audio.
Half and double tempo often fit the curve equally well, and then the preference
alone decides. The strongest autocorrelation peak is never chosen automatically.

Step 0 exists because autocorrelation removes the curve's scale: a ripple of
0.001 dB can repeat as perfectly as a drum. Steady pure tones produce such a
ripple from the frame grid itself (see the tests). The floor removes only
fluctuations that small. It cannot tell a weak rhythm from a larger artefact,
and steady chords still get a tempo.

Tempo estimates the beat rate. How strongly the onset pattern repeats
(periodicity) is a separate feature and is not computed here.
"""

from dataclasses import asdict, dataclass, replace
from math import isfinite
from typing import Any

import librosa
import numpy as np

from rhythm_similarity.onsets import OnsetStrength

# Simple ratios used to label a candidate's tempo relative to the main estimate.
RELATIONS = {
    "1/3": 1 / 3, "1/2": 1 / 2, "2/3": 2 / 3, "3/4": 3 / 4, "1": 1.0,
    "4/3": 4 / 3, "3/2": 3 / 2, "2": 2.0, "3": 3.0,
}


@dataclass(frozen=True)
class TempoSettings:
    """Every adjustable setting.

    The preference (120 BPM, one octave) was fixed by the researcher before any
    real recording was analysed. ``min_curve_peak_db``, ``no_tempo_below`` and
    ``ambiguous_ratio`` are PROVISIONAL: they were chosen on synthetic audio.
    """

    min_bpm: float = 40.0
    max_bpm: float = 240.0
    preference_bpm: float = 120.0
    preference_octaves: float = 1.0
    # Provisional. Smallest allowed maximum of the raw curve inside the clip, in
    # dB per band. Below it the result is no_tempo, before autocorrelation.
    # On synthetic audio, pure tones peaked at up to 0.069 and a tone swelling
    # 0.5 dB per beat at 0.59. It is not a minimum loudness: the curve measures
    # rises in dB, so overall volume cancels.
    min_curve_peak_db: float = 0.1
    n_multiples: int = 4  # beat periods averaged to measure support
    peak_floor: float = 0.1  # smallest autocorrelation that can be a candidate
    peak_separation_s: float = 0.04  # a peak must be the highest within this
    no_tempo_below: float = 0.2  # provisional
    ambiguous_ratio: float = 0.75  # provisional
    # Two tempos within this relative difference count as the same. Also used to
    # report whether beat tracking agreed with a candidate.
    match_tolerance: float = 0.04
    tracker_tightness: float = 100.0  # librosa's default
    beat_window_s: float = 0.035  # how near a beat an onset must be
    beat_floor: float = 0.15  # share of the curve's 99.5th percentile

    def __post_init__(self) -> None:
        for name, value in asdict(self).items():
            if not (isfinite(value) and value > 0):
                raise ValueError(f"{name} must be positive, got {value}")
        if not isinstance(self.n_multiples, int):
            raise ValueError("n_multiples must be an integer")
        if self.min_bpm >= self.max_bpm:
            raise ValueError("min_bpm must be below max_bpm")


@dataclass(frozen=True)
class TempoCandidate:
    """One possible beat rate and the evidence for it."""

    bpm: float
    origin: str  # "peak", or "derived" (half or double of a peak)
    acf: float  # autocorrelation at one beat period
    support: float  # mean of the positive autocorrelation at 1..n beat periods
    preference: float  # 0 to 1, from the tempo alone
    score: float  # support * preference
    tracked_bpm: float | None  # from the median gap between tracked beats
    # Diagnostic only: whether tracked_bpm is within match_tolerance of bpm.
    tracker_agrees: bool
    beat_coverage: float | None  # share of tracked beats that fall on a rise
    midpoint_ratio: float | None  # strength halfway between beats / on beats
    relation: str | None = None  # tempo relative to the main estimate


@dataclass(frozen=True)
class TempoEstimate:
    """The main estimate, all candidates (best first) and why it was flagged."""

    status: str  # "clear", "ambiguous" or "no_tempo"
    tempo_bpm: float | None
    candidates: tuple[TempoCandidate, ...]
    reasons: tuple[str, ...]
    curve_peak_db: float  # maximum of the raw curve inside the clip
    # Highest autocorrelation peak in the tempo range: 0 if there is none, and
    # None if the curve was below min_curve_peak_db, so none was computed.
    strongest_acf: float | None
    settings: TempoSettings
    warnings: tuple[str, ...]

    @property
    def log2_bpm(self) -> float | None:
        """The protocol's tempo feature, or None when there is no estimate."""
        return None if self.tempo_bpm is None else float(np.log2(self.tempo_bpm))

    @property
    def alternatives(self) -> tuple[TempoCandidate, ...]:
        """Candidates, other than the main one, close to its score."""
        if self.tempo_bpm is None:
            return ()
        lead = next(c for c in self.candidates if c.bpm == self.tempo_bpm)
        limit = self.settings.ambiguous_ratio * lead.score
        return tuple(
            c for c in self.candidates if c is not lead and c.score >= limit
        )

    def metadata(self) -> dict[str, Any]:
        """Everything needed to reproduce and interpret the result, as JSON."""
        return {
            "status": self.status,
            "tempo_bpm": self.tempo_bpm,
            "log2_bpm": self.log2_bpm,
            "alternatives_bpm": [c.bpm for c in self.alternatives],
            "curve_peak_db": self.curve_peak_db,
            "strongest_acf": self.strongest_acf,
            "candidates": [asdict(c) for c in self.candidates],
            "reasons": list(self.reasons),
            "settings": {**asdict(self.settings), "librosa": librosa.__version__},
            "warnings": list(self.warnings),
        }


def autocorrelation(values: np.ndarray) -> np.ndarray:
    """How well the curve matches itself after each delay, in frames.

    With x the curve minus its mean and N its length,

        r(d) = [sum of x(t) x(t + d) / (N - d)] / [sum of x(t)^2 / N].

    r(0) is 1. Dividing by N - d stops long delays being penalised for their
    shorter overlap, at the cost of noisier values there. A constant curve has
    nothing to correlate and gives zeros.
    """
    x = np.asarray(values, dtype=np.float64)
    if np.ptp(x) == 0:
        return np.zeros(len(x))
    x = x - x.mean()
    total = librosa.autocorrelate(x)
    n = len(x)
    return (total / (n - np.arange(n))) / (total[0] / n)


def tempo_preference(bpm: float, settings: TempoSettings) -> float:
    """exp(-d^2 / 2), where d is the distance from the centre in spreads."""
    octaves = np.log2(bpm / settings.preference_bpm)
    return float(np.exp(-0.5 * (octaves / settings.preference_octaves) ** 2))


def estimate_tempo(
    strength: OnsetStrength, settings: TempoSettings | None = None
) -> TempoEstimate:
    """Estimate tempo from the raw curve inside the clip."""
    settings = settings or TempoSettings()
    values = strength.values[strength.in_excerpt]
    frame_rate = strength.sample_rate / strength.settings.hop_length
    warnings = strength.warnings
    longest = 60 * frame_rate / settings.min_bpm
    if len(values) < 2 * longest:
        raise ValueError(
            f"the clip is too short: {settings.min_bpm:g} BPM needs at least "
            f"{2 * longest / frame_rate:.1f} s"
        )
    if len(values) < 2 * settings.n_multiples * longest:
        warnings += (
            "short clip: slow candidates are judged on fewer repetitions",
        )

    peak_db = float(values.max())
    result = {"curve_peak_db": peak_db, "settings": settings, "warnings": warnings}
    if peak_db < settings.min_curve_peak_db:
        reason = (
            f"the curve never rises by {settings.min_curve_peak_db:g} dB per band "
            f"(highest {peak_db:.3g})"
        )
        return TempoEstimate(status="no_tempo", tempo_bpm=None, candidates=(),
                             reasons=(reason,), strongest_acf=None, **result)

    r = autocorrelation(values)
    peaks = _peak_periods(r, frame_rate, settings)
    strongest = max((height for _, height in peaks), default=0.0)

    periods = [(period, "peak") for period, _ in peaks]
    for period, _ in peaks:
        for other in (period / 2, period * 2):
            bpm = 60 * frame_rate / other
            if settings.min_bpm <= bpm <= settings.max_bpm and not any(
                abs(other / known - 1) <= settings.match_tolerance
                for known, _ in periods
            ):
                periods.append((other, "derived"))

    candidates = [
        _measure(values, r, period, origin, strength, settings)
        for period, origin in periods
    ]
    candidates.sort(key=lambda c: -c.score)
    # A derived tempo has no peak of its own, so it can only be an alternative.
    leaders = [c for c in candidates if c.origin == "peak"]

    reasons: list[str] = []
    if not peaks:
        reasons.append("the curve has no repetition in the tempo range")
    elif strongest < settings.no_tempo_below:
        reasons.append(
            f"the strongest repetition is {strongest:.2f}, below "
            f"{settings.no_tempo_below:g}"
        )
    if reasons:
        return TempoEstimate(status="no_tempo", tempo_bpm=None,
                             candidates=tuple(candidates), reasons=tuple(reasons),
                             strongest_acf=strongest, **result)

    lead = leaders[0]
    candidates = [
        replace(c, relation=_relation(c.bpm / lead.bpm, settings))
        for c in candidates
    ]
    estimate = TempoEstimate(status="clear", tempo_bpm=lead.bpm,
                             candidates=tuple(candidates), reasons=(),
                             strongest_acf=strongest, **result)
    if not estimate.alternatives:
        return estimate
    reasons = [
        f"{c.bpm:.1f} BPM scores {100 * c.score / lead.score:.0f}% of the main estimate"
        for c in estimate.alternatives
    ]
    return replace(estimate, status="ambiguous", reasons=tuple(reasons))


def _peak_periods(
    r: np.ndarray, frame_rate: float, settings: TempoSettings
) -> list[tuple[float, float]]:
    """Autocorrelation peaks in the tempo range, as (period in frames, height).

    A parabola through each peak and its two neighbours places it between
    frames. Whole frames alone would be up to about 1% out at fast tempos.
    """
    first = int(60 * frame_rate / settings.max_bpm) - 1
    last = int(np.ceil(60 * frame_rate / settings.min_bpm)) + 1
    reach = int(settings.peak_separation_s * frame_rate)
    found = []
    for k in range(first, min(last, len(r) - 2) + 1):
        if not (r[k] >= settings.peak_floor and r[k - 1] < r[k] >= r[k + 1]):
            continue
        if r[k] < r[max(0, k - reach) : k + reach + 1].max():
            continue
        offset = 0.5 * (r[k - 1] - r[k + 1]) / (r[k - 1] - 2 * r[k] + r[k + 1])
        bpm = 60 * frame_rate / (k + offset)
        # 0.5% of slack, so that a beat exactly at a limit is not lost.
        if settings.min_bpm / 1.005 <= bpm <= settings.max_bpm * 1.005:
            found.append((float(k + offset), float(r[k])))
    return found


def _measure(
    values: np.ndarray,
    r: np.ndarray,
    period: float,
    origin: str,
    strength: OnsetStrength,
    settings: TempoSettings,
) -> TempoCandidate:
    """Score one beat period and describe how beat tracking follows it.

    The beat-tracking values are diagnostics. They do not affect the score.
    """
    frame_rate = strength.sample_rate / strength.settings.hop_length
    bpm = 60 * frame_rate / period
    # Multiples beyond half the clip rest on too little overlap to be used.
    delays = period * np.arange(1, settings.n_multiples + 1)
    delays = delays[delays <= max(len(r) / 2, period)]
    at_delays = np.interp(delays, np.arange(len(r)), r)
    support = float(np.maximum(0.0, at_delays).mean())
    preference = tempo_preference(bpm, settings)

    _, beats = librosa.beat.beat_track(
        onset_envelope=values,
        sr=strength.sample_rate,
        hop_length=strength.settings.hop_length,
        bpm=bpm,
        tightness=settings.tracker_tightness,
        trim=False,
    )
    tracked = coverage = midpoint_ratio = None
    if len(beats) >= 3:
        tracked = float(60 * frame_rate / np.median(np.diff(beats)))
        reach = int(settings.beat_window_s * frame_rate)
        on = _local_maxima(values, beats, reach)
        between = _local_maxima(values, (beats[:-1] + beats[1:]) // 2, reach)
        floor = settings.beat_floor * np.percentile(values, 99.5)
        coverage = float((on > floor).mean())
        if on.mean() > 0:
            midpoint_ratio = float(between.mean() / on.mean())
    return TempoCandidate(
        bpm=float(bpm),
        origin=origin,
        acf=float(at_delays[0]),
        support=support,
        preference=preference,
        score=support * preference,
        tracked_bpm=tracked,
        tracker_agrees=tracked is not None
        and abs(tracked / bpm - 1) <= settings.match_tolerance,
        beat_coverage=coverage,
        midpoint_ratio=midpoint_ratio,
    )


def _local_maxima(values: np.ndarray, frames: np.ndarray, reach: int) -> np.ndarray:
    """The highest value within ``reach`` frames of each given frame."""
    return np.array([values[max(0, f - reach) : f + reach + 1].max() for f in frames])


def _relation(ratio: float, settings: TempoSettings) -> str | None:
    """Name a simple tempo ratio, or None if none is close."""
    for name, value in RELATIONS.items():
        if abs(ratio / value - 1) <= settings.match_tolerance:
            return name
    return None
