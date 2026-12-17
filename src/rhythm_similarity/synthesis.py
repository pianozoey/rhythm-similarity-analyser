"""Turn a symbolic rhythm into an audio waveform, for testing only.

Every onset uses the *same* click, multiplied by its accent. Loudness is
therefore the only acoustic property that differs between onsets. Accents are
linear amplitudes, which are not the same thing as perceived loudness.
"""

from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from rhythm_similarity.patterns import OnsetSequence, RhythmPattern

Stimulus = RhythmPattern | OnsetSequence


@dataclass(frozen=True)
class ClickSettings:
    """Sound of the click and silence around the sequence.

    Args:
        sample_rate: Samples per second.
        frequency_hz: Pitch of the click (f).
        decay_s: Time for the click to fade to 1/e, about 37% (tau).
        duration_s: Length of each click. The default is 8 decay times, so
            the click is cut off at e^-8 = 0.03% of its starting level.
        gain: Overall scaling (G), below 1 to avoid clipping.
        lead_in_s: Silence before the sequence begins.
        tail_s: Silence after the last click.
    """

    sample_rate: int = 44100
    frequency_hz: float = 1000.0
    decay_s: float = 0.0125
    duration_s: float = 0.1
    gain: float = 0.8
    lead_in_s: float = 0.5
    tail_s: float = 0.5

    def __post_init__(self) -> None:
        if not isinstance(self.sample_rate, int) or self.sample_rate < 1:
            raise ValueError("sample_rate must be a positive integer")
        # A sampled signal can only represent frequencies below sr / 2.
        if not 0 < self.frequency_hz < self.sample_rate / 2:
            raise ValueError("frequency_hz must be between 0 and sample_rate / 2")
        if not (self.decay_s > 0 and self.duration_s > 0):
            raise ValueError("decay_s and duration_s must be positive")
        if not 0 < self.gain <= 1:
            raise ValueError("gain must be in (0, 1]")
        if not (self.lead_in_s >= 0 and self.tail_s >= 0):
            raise ValueError("lead_in_s and tail_s cannot be negative")


def make_click(settings: ClickSettings) -> np.ndarray:
    """Return one click before accent scaling: G * exp(-t / tau) * sin(2 pi f t)."""
    t = np.arange(round(settings.duration_s * settings.sample_rate)) / settings.sample_rate
    return (
        settings.gain
        * np.exp(-t / settings.decay_s)
        * np.sin(2 * np.pi * settings.frequency_hz * t)
    )


def onset_samples(pattern: Stimulus, settings: ClickSettings) -> list[int]:
    """Return the sample index where each click starts.

    Each index is rounded separately from its ideal time, so the error never
    exceeds half a sample and does not accumulate.
    """
    return [
        round((settings.lead_in_s + onset.time_s) * settings.sample_rate)
        for onset in pattern.onsets()
    ]


def synthesise(
    pattern: Stimulus, settings: ClickSettings | None = None
) -> np.ndarray:
    """Render a rhythm as a mono waveform with values in [-1, 1].

    Raises:
        ValueError: If onsets are so close that clicks would overlap, which
            would change their amplitudes and blur the ground truth.
    """
    settings = settings or ClickSettings()
    click = make_click(settings)
    starts = onset_samples(pattern, settings)
    if any(later - earlier < len(click) for earlier, later in pairwise(starts)):
        raise ValueError(
            f"clicks of {settings.duration_s} s would overlap; "
            "space the onsets further apart or shorten duration_s"
        )
    tail = round(settings.tail_s * settings.sample_rate)
    audio = np.zeros(starts[-1] + len(click) + tail)
    for onset, start in zip(pattern.onsets(), starts, strict=True):
        audio[start : start + len(click)] += onset.accent * click
    return audio
