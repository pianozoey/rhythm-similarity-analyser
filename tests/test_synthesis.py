import numpy as np
import pytest

from rhythm_similarity.patterns import OnsetSequence, RhythmPattern
from rhythm_similarity.synthesis import (
    ClickSettings,
    make_click,
    onset_samples,
    synthesise,
)


def test_onset_samples_match_hand_calculation():
    # (0.5 + k * 0.5) s * 44100 samples/s
    pattern = RhythmPattern((3,), tempo_bpm=120, n_cycles=1)
    assert onset_samples(pattern, ClickSettings()) == [22050, 44100, 66150]


@pytest.mark.parametrize("tempo", [60, 97.3, 133, 240])
def test_clicks_are_found_where_expected(tempo):
    """Locate clicks from the waveform itself, not from onset_samples()."""
    settings = ClickSettings()
    pattern = RhythmPattern((4,), tempo_bpm=tempo, n_cycles=3)
    nonzero = np.flatnonzero(synthesise(pattern, settings))
    gaps = np.flatnonzero(np.diff(nonzero) > 100)
    first_nonzero = nonzero[np.concatenate(([0], gaps + 1))]
    expected = [(0.5 + k * 60 / tempo) * settings.sample_rate for k in range(12)]
    # sin(0) = 0, so the first non-zero sample is one after the click start.
    assert first_nonzero - 1 == pytest.approx(expected, abs=0.5 + 1e-6)


def test_only_amplitude_differs_between_beats():
    settings = ClickSettings()
    pattern = RhythmPattern((3, 3, 2), n_cycles=1)
    audio = synthesise(pattern, settings)
    click = make_click(settings)
    for beat, start in zip(pattern.beats(), onset_samples(pattern, settings)):
        segment = audio[start : start + len(click)]
        np.testing.assert_allclose(segment, beat.accent * click, atol=1e-12)


def test_lead_in_is_silent_and_audio_does_not_clip():
    audio = synthesise(RhythmPattern((4,)))
    assert not audio[:22050].any()
    assert 0.5 < np.abs(audio).max() <= 1


def test_uneven_onsets_land_at_the_requested_times():
    sequence = OnsetSequence((0.0, 0.25, 1.0), (1.0, 0.5, 0.8))
    audio = synthesise(sequence)
    for time, accent in zip(sequence.times_s, sequence.accents):
        start = round((0.5 + time) * 44100)
        assert not audio[start - 100 : start].any()
        peak = audio[start : start + 4410].max()
        assert peak == pytest.approx(accent * make_click(ClickSettings()).max())


def test_overlapping_clicks_are_rejected():
    with pytest.raises(ValueError, match="overlap"):
        synthesise(RhythmPattern((4,), tempo_bpm=700))
    with pytest.raises(ValueError, match="overlap"):
        synthesise(OnsetSequence((0.0, 1.0, 1.05)))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"sample_rate": 0},
        {"frequency_hz": 30000},
        {"decay_s": 0},
        {"duration_s": -1},
        {"gain": 1.5},
        {"lead_in_s": -0.1},
    ],
)
def test_invalid_settings_are_rejected(kwargs):
    with pytest.raises(ValueError):
        ClickSettings(**kwargs)
