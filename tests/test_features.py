"""Checks of feature extraction against known answers.

Simple features are checked on hand-made onset times. Periodicity is checked on
synthetic clicks that go through the real loading, onset and tempo code, so the
"true" timing is the one the clicks were built from.
"""

import json
from dataclasses import replace

import numpy as np
import pytest
import soundfile as sf

from rhythm_similarity.audio import load_clip
from rhythm_similarity.features import (
    FeatureSettings,
    beats_to_seconds,
    density_variation,
    extract_features,
    inter_onset_intervals,
    ioi_shape,
    onset_density,
    periodicity_at,
)
from rhythm_similarity.onsets import Onsets, detect_onsets, onset_strength
from rhythm_similarity.patterns import OnsetSequence
from rhythm_similarity.synthesis import ClickSettings, synthesise
from rhythm_similarity.tempo import TempoSettings, estimate_tempo

SR = 22050
CLIP_START_S = 1.0
CLIP_S = 20.0
CLICK = ClickSettings(sample_rate=SR, decay_s=0.00625, duration_s=0.05)
# (position in beats, amplitude): a beat with a weaker, uneven off-beat.
UNEVEN = ((0, 1.0), (0.75, 0.4))


def onsets_at(times, start=0.0, end=20.0):
    times = np.asarray(times, dtype=float)
    return Onsets(times_s=times, strengths=np.ones(len(times)),
                  excerpt_start_s=start, excerpt_end_s=end, curve_min=0.0,
                  curve_max=1.0, n_below_minimum=0, settings={}, warnings=())


def analyse(tmp_path, bpm, rhythm=UNEVEN):
    """Clicks at a known tempo, through the real pipeline."""
    beat = 60 / bpm
    pairs = [((k + position) * beat, accent)
             for k in range(int(21.5 / beat) + 1) for position, accent in rhythm]
    times, accents = zip(*[p for p in pairs if p[0] <= 21.5], strict=True)
    audio = synthesise(OnsetSequence(times, accents), CLICK)
    audio = np.pad(audio, (0, max(0, round(22.5 * SR) - len(audio))))
    audio = audio + 0.003 * np.random.default_rng(0).standard_normal(len(audio))
    path = tmp_path / f"{bpm}.wav"
    sf.write(path, 0.9 * audio, SR, subtype="FLOAT")
    strength = onset_strength(load_clip(path, CLIP_START_S, CLIP_S))
    return strength, detect_onsets(strength), estimate_tempo(strength)


@pytest.fixture(scope="module")
def clicks_120(tmp_path_factory):
    return analyse(tmp_path_factory.mktemp("clicks"), 120)


@pytest.fixture(scope="module")
def clicks_90(tmp_path_factory):
    return analyse(tmp_path_factory.mktemp("clicks"), 90)


def no_tempo(tempo, **changes):
    return replace(tempo, status="no_tempo", tempo_bpm=None,
                   reasons=("made up for this test",), **changes)


# --- density and intervals ------------------------------------------------


def test_density_uses_clip_length_not_onset_span():
    assert onset_density(onsets_at([5.0, 5.5, 6.0, 6.5])) == 4 / 20


def test_density_ignores_where_the_clip_starts_in_the_file():
    times = np.array([1.0, 2.0, 4.0])
    assert onset_density(onsets_at(times)) == onset_density(
        onsets_at(times + 87, start=87.0, end=107.0)
    )


def test_density_variation_by_hand():
    # Windows of 2 s hold 4, 0, 2 and 2 onsets: 2, 0, 1 and 1 per second, whose
    # mean is 1 and variance (1 + 1 + 0 + 0) / 4.
    times = [0.0, 0.5, 1.0, 1.9, 4.0, 5.0, 6.5, 7.0]
    assert density_variation(onsets_at(times, end=8.0), 2.0) == pytest.approx(np.sqrt(0.5))
    later = onsets_at(np.array(times) + 87, 87.0, 95.0)
    assert density_variation(later, 2.0) == pytest.approx(np.sqrt(0.5))


def test_density_variation_is_zero_when_equally_busy_or_silent():
    assert density_variation(onsets_at(np.arange(0.5, 20)), 2.0) == 0
    assert density_variation(onsets_at([]), 2.0) == 0


def test_density_variation_keeps_an_onset_rounded_to_just_before_the_clip():
    # The detector accepts onsets up to 1e-9 s before the clip's start.
    onsets = onsets_at([87 - 1e-10, 88.0], 87.0, 91.0)
    assert density_variation(onsets, 2.0) == pytest.approx(0.5)  # 1 and 0 per s


@pytest.mark.parametrize("window_s", [3.0, 20.0])
def test_density_windows_must_fill_the_clip(window_s):
    with pytest.raises(ValueError, match="does not divide"):
        density_variation(onsets_at([1.0]), window_s)


def test_intervals_are_gaps_in_time_order():
    gaps = inter_onset_intervals(onsets_at([1.0, 1.25, 2.0, 2.25]))
    np.testing.assert_allclose(gaps, [0.25, 0.75, 0.25])


def test_shape_matches_the_protocol_example():
    # Protocol, section 5: equal mean gap, different shape.
    np.testing.assert_allclose(ioi_shape(np.array([0.5] * 4)), [1, 1, 1, 1])
    np.testing.assert_allclose(
        ioi_shape(np.array([0.25, 0.75, 0.25, 0.75])), [0.5, 1.5, 0.5, 1.5]
    )


def test_shape_does_not_change_with_speed():
    gaps = np.array([0.2, 0.3, 0.7, 0.4])
    np.testing.assert_allclose(ioi_shape(gaps), ioi_shape(1.7 * gaps))


def test_shape_needs_an_interval():
    with pytest.raises(ValueError, match="no intervals"):
        ioi_shape(np.array([]))


# --- periodicity ----------------------------------------------------------


def test_grids_include_both_ends():
    settings = FeatureSettings()
    assert settings.lags_s[[0, -1]] == pytest.approx([0.2, 6.0])
    assert settings.lags_beats[[0, -1]] == pytest.approx([0.4, 4.0])


def test_seconds_reach_the_longest_beat_delay_at_the_slowest_tempo():
    settings = FeatureSettings()
    slowest = TempoSettings().min_bpm
    longest = beats_to_seconds(settings.lags_beats, slowest).max()
    assert settings.lags_s.max() >= longest - 1e-9


@pytest.mark.parametrize("clicks, beat_s", [("clicks_120", 0.5), ("clicks_90", 2 / 3)])
def test_seconds_curve_peaks_at_the_beat_period(clicks, beat_s, request):
    features = extract_features(*request.getfixturevalue(clicks))
    lags = features.settings.lags_s
    near = np.abs(lags - beat_s) < 0.1
    peak = lags[near][np.argmax(features.periodicity_s[near])]
    assert peak == pytest.approx(beat_s, abs=0.01)


def test_beats_curve_peaks_at_whole_beats(clicks_90):
    features = extract_features(*clicks_90)
    lags = features.settings.lags_beats
    for beats in (1, 2, 3):
        near = np.abs(lags - beats) < 0.15
        peak = lags[near][np.argmax(features.periodicity_beats[near])]
        assert peak == pytest.approx(beats, abs=0.02)


def test_same_rhythm_at_two_tempos_agrees_in_beats_not_seconds(clicks_90, clicks_120):
    slow, fast = extract_features(*clicks_90), extract_features(*clicks_120)
    assert np.corrcoef(slow.periodicity_beats, fast.periodicity_beats)[0, 1] > 0.9
    assert np.corrcoef(slow.periodicity_s, fast.periodicity_s)[0, 1] < 0.5


def test_beats_curve_is_the_seconds_curve_at_rescaled_delays(clicks_90):
    strength, onsets, tempo = clicks_90
    features = extract_features(strength, onsets, tempo)
    expected = periodicity_at(strength, features.settings.lags_beats * 60 / tempo.tempo_bpm)
    np.testing.assert_array_equal(features.periodicity_beats, expected)


def test_delays_beyond_half_the_clip_are_refused(clicks_120):
    with pytest.raises(ValueError, match="too short"):
        periodicity_at(clicks_120[0], np.array([CLIP_S / 2 + 0.1]))


# --- the whole set --------------------------------------------------------


def test_clicks_give_the_expected_features(clicks_120):
    features = extract_features(*clicks_120)
    assert features.density_per_s == pytest.approx(4, abs=0.1)
    assert np.sort(np.unique(features.ioi_s.round(1))).tolist() == [0.1, 0.4]
    assert features.ioi_shape.mean() == pytest.approx(1)
    assert features.log2_tempo == pytest.approx(np.log2(120), abs=0.01)
    assert features.notes == ()


def test_missing_tempo_blanks_only_tempo_features(clicks_120):
    strength, onsets, tempo = clicks_120
    full = extract_features(strength, onsets, tempo)
    partial = extract_features(strength, onsets, no_tempo(tempo))
    assert partial.log2_tempo is None and partial.periodicity_beats is None
    assert partial.density_per_s == full.density_per_s
    assert partial.density_variation == full.density_variation
    np.testing.assert_array_equal(partial.ioi_s, full.ioi_s)
    np.testing.assert_array_equal(partial.ioi_shape, full.ioi_shape)
    np.testing.assert_array_equal(partial.periodicity_s, full.periodicity_s)
    assert "made up for this test" in partial.notes[0]


def test_flat_curve_has_no_periodicity(clicks_120):
    strength = replace(clicks_120[0], values=np.zeros_like(clicks_120[0].values))
    features = extract_features(strength, detect_onsets(strength), estimate_tempo(strength))
    assert features.density_per_s == 0
    assert features.ioi_s is None and features.ioi_shape is None
    assert features.periodicity_s is None and features.periodicity_beats is None
    assert len(features.notes) == 3


@pytest.mark.parametrize("times", [[], [5.0]])
def test_too_few_onsets_blanks_only_intervals(clicks_120, times):
    strength, _, tempo = clicks_120
    onsets = onsets_at(times, strength.excerpt_start_s, strength.excerpt_end_s)
    features = extract_features(strength, onsets, tempo)
    assert features.ioi_s is None and features.ioi_shape is None
    assert features.density_per_s == len(times) / CLIP_S
    assert features.periodicity_s is not None and features.log2_tempo is not None


def test_ambiguous_tempo_is_used_with_alternatives_recorded(clicks_120):
    strength, onsets, tempo = clicks_120
    # A ratio near zero makes every scoring candidate a close alternative.
    lenient = replace(tempo, status="ambiguous",
                      settings=replace(tempo.settings, ambiguous_ratio=1e-6))
    features = extract_features(strength, onsets, lenient)
    assert features.tempo_status == "ambiguous"
    assert features.log2_tempo == np.log2(tempo.tempo_bpm)
    assert features.tempo_alternatives_bpm


def test_onsets_from_another_clip_are_refused(clicks_120):
    strength, _, tempo = clicks_120
    with pytest.raises(ValueError, match="different clips"):
        extract_features(strength, onsets_at([1, 2], 50.0, 70.0), tempo)


def test_repeat_run_is_identical_and_saves_as_json(clicks_120):
    strength, _, _ = clicks_120
    runs = [
        json.dumps(extract_features(strength, detect_onsets(strength),
                                    estimate_tempo(strength)).metadata(), allow_nan=False)
        for _ in range(2)
    ]
    assert runs[0] == runs[1]
    saved = json.loads(runs[0])
    assert len(saved["periodicity_s"]) == len(FeatureSettings().lags_s)
    assert len(saved["periodicity_beats"]) == len(FeatureSettings().lags_beats)


@pytest.mark.parametrize("changes", [
    {"lag_step_s": 0.0},
    {"max_lag_beats": float("nan")},
    {"min_lag_s": 6.0},
    {"min_lag_beats": 5.0},
])
def test_bad_settings_are_refused(changes):
    with pytest.raises(ValueError):
        FeatureSettings(**changes)
