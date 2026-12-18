"""Synthetic checks of onset strength and peak picking.

These check that the code does what its maths says, on signals with known
answers. They say nothing about accuracy on real music: that needs onsets
marked by ear on development recordings.
"""

import json

import librosa
import numpy as np
import pytest
import soundfile as sf

from rhythm_similarity.audio import load_clip
from dataclasses import replace

from rhythm_similarity.onsets import (
    OnsetSettings,
    OnsetStrength,
    count_by_threshold,
    detect_onsets,
    onset_strength,
    pick_peaks,
)
from rhythm_similarity.patterns import OnsetSequence, RhythmPattern
from rhythm_similarity.synthesis import ClickSettings, onset_samples, synthesise

SR = 44100
FRAME_S = 128 / 22050  # default frame spacing, about 5.8 ms
SHORT_CLICK = ClickSettings(decay_s=0.001, duration_s=0.004)


def analyse(tmp_path, audio, start_s=0.25, end_margin_s=0.25, **load_options):
    """Write audio, load the clip between the margins, return curve and onsets."""
    path = tmp_path / "a.wav"
    sf.write(path, audio, SR, subtype="FLOAT")
    duration = len(audio) / SR - start_s - end_margin_s
    clip = load_clip(path, start_s, duration, **load_options)
    strength = onset_strength(clip)
    return strength, detect_onsets(strength)


def with_settings(strength, **changes):
    return replace(strength, settings=replace(strength.settings, **changes))


def tone(seconds, level=0.5, frequency=440):
    return level * np.sin(2 * np.pi * frequency * np.arange(round(seconds * SR)) / SR)


# --- Agreement with librosa and recorded settings --------------------------


def test_curve_and_peaks_match_librosa_without_context(tmp_path):
    noise = np.random.default_rng(0).normal(0, 0.1, 3 * SR + 1000)
    strength, onsets = analyse(tmp_path, noise, 0, 0, context_s=0)
    samples = load_clip(tmp_path / "a.wav", 0, len(noise) / SR, context_s=0).samples
    expected = librosa.onset.onset_strength(
        y=samples, sr=22050, n_fft=2048, hop_length=128, lag=4, fmax=11025
    )
    np.testing.assert_allclose(strength.values, expected, atol=1e-4)
    # librosa's defaults except post_max, which is 0.03 s here (6 frames).
    frames = librosa.onset.onset_detect(
        onset_envelope=expected, sr=22050, hop_length=128,
        post_max=0.03 * 22050 // 128 + 1,
    )
    np.testing.assert_allclose(onsets.times_s, frames * FRAME_S, atol=1e-9)


def test_peak_settings_are_reported_in_frames_and_milliseconds():
    described = OnsetSettings().describe(22050)
    frames = {name: v["frames"] for name, v in described["peak_picking"].items()}
    # floor(seconds * 22050 / 128), plus 1 for the "post" windows
    assert frames == {"pre_max": 5, "post_max": 6, "pre_avg": 17, "post_avg": 18,
                      "wait": 5}
    assert described["peak_picking"]["pre_avg"]["ms"] == pytest.approx(98.68, abs=0.01)
    assert described["min_separation"] == {"frames": 6, "ms": pytest.approx(34.83, abs=0.01)}
    assert described["window_ms"] == pytest.approx(92.88, abs=0.01)
    assert described["lag_ms"] == pytest.approx(23.22, abs=0.01)
    # librosa's default hop gives onset_detect's own defaults, except post_max:
    # 0.03 s here, 0 s in librosa.
    old = OnsetSettings(hop_length=512).peak_frames(22050)
    assert old == {"pre_max": 1, "post_max": 2, "pre_avg": 4, "post_avg": 5, "wait": 1}


@pytest.mark.parametrize("hop", [64, 100, 128, 300, 512])
def test_frame_conversion_follows_librosa_exactly(hop):
    # The rule onset_detect uses for its own defaults, written out by hand.
    # post_max is 0.03 s here; librosa's own default is 0 s.
    expected = {
        "pre_max": 0.03 * 22050 // hop,
        "post_max": 0.03 * 22050 // hop + 1,
        "pre_avg": 0.10 * 22050 // hop,
        "post_avg": 0.10 * 22050 // hop + 1,
        "wait": 0.03 * 22050 // hop,
    }
    assert OnsetSettings(hop_length=hop).peak_frames(22050) == expected


def test_settings_keep_their_meaning_in_milliseconds_at_another_rate():
    at_44k = OnsetSettings(n_fft=4096, hop_length=256).describe(44100)
    at_22k = OnsetSettings().describe(22050)
    for name in ("frame_spacing_ms", "window_ms", "lag_ms"):
        assert at_44k[name] == pytest.approx(at_22k[name])
    assert at_44k["peak_picking"] == at_22k["peak_picking"]


@pytest.mark.parametrize(
    "bad", [{"hop_length": 0}, {"lag": 1.5}, {"hop_length": 4096}, {"delta": -1},
            {"wait_s": float("nan")}, {"amin": 0},
            {"min_strength_db": -1}, {"min_strength_db": float("inf")}]
)
def test_invalid_settings_are_rejected(bad):
    with pytest.raises(ValueError):
        OnsetSettings(**bad)


# --- Known clicks ----------------------------------------------------------


@pytest.mark.parametrize("tempo", [60, 97.3, 133, 180])
def test_known_clicks_are_all_found_slightly_late(tmp_path, tempo):
    pattern = RhythmPattern((4,), tempo_bpm=tempo, n_cycles=6)
    audio = synthesise(pattern)
    audio += np.random.default_rng(1).normal(0, 1e-3, len(audio))
    strength, onsets = analyse(tmp_path, audio)
    true = np.array(onset_samples(pattern, ClickSettings())) / SR
    true = true[(true >= onsets.excerpt_start_s) & (true < onsets.excerpt_end_s)]
    assert len(onsets.times_s) == len(true)
    errors = onsets.times_s - true
    # Measured, not designed: with the default post_max_s = 0.03, detections
    # fall 20 to 27 ms (3.5 to 4.6 frames) after the click, with a spread of
    # about 1.7 ms. The earlier BASELINE (0 to 2 frames late) is checked in
    # test_onset_configs.py.
    assert np.all(errors >= 3 * FRAME_S)
    assert np.all(errors <= 5 * FRAME_S + 0.001)


# --- Steady tones ----------------------------------------------------------


def test_steady_tone_has_a_near_zero_curve(tmp_path):
    strength, _ = analyse(tmp_path, tone(4), start_s=1, end_margin_s=1)
    assert strength.values[strength.in_excerpt].max() < 0.01  # dB per band


def test_steady_tone_gives_onsets_only_without_a_minimum(tmp_path):
    # Known behaviour: scaling to the clip's maximum turns a near-zero curve
    # into onsets. 0.1 dB is a test value, not a chosen threshold.
    strength, onsets = analyse(tmp_path, tone(4), start_s=1, end_margin_s=1)
    assert len(onsets.times_s) > 10
    assert np.all(onsets.strengths < 0.01)
    with_minimum = detect_onsets(with_settings(strength, min_strength_db=0.1))
    assert len(with_minimum.times_s) == 0
    assert with_minimum.n_below_minimum == len(onsets.times_s)


# --- Volume ----------------------------------------------------------------


@pytest.fixture
def accented():
    audio = synthesise(RhythmPattern((3, 3, 2), tempo_bpm=110, n_cycles=4))
    return audio + np.random.default_rng(2).normal(0, 1e-3, len(audio))


@pytest.mark.parametrize("gain", [0.1, 0.01])
def test_scaling_changes_neither_curve_nor_onsets(tmp_path, accented, gain):
    reference, reference_onsets = analyse(tmp_path, accented)
    scaled, scaled_onsets = analyse(tmp_path, gain * accented)
    assert not scaled.volume_dependent
    np.testing.assert_allclose(scaled.values, reference.values, atol=1e-4)
    np.testing.assert_array_equal(scaled_onsets.times_s, reference_onsets.times_s)


@pytest.mark.parametrize("hiss", [True, False])
def test_near_silence_breaks_scaling_and_is_flagged(tmp_path, accented, hiss):
    audio = accented if hiss else synthesise(RhythmPattern((3, 3, 2), 110, n_cycles=4))
    reference, _ = analyse(tmp_path, audio)
    quiet, quiet_onsets = analyse(tmp_path, 0.001 * audio)
    # max_db falls by exactly 60 dB, which moves the floor onto amin (-100 dB).
    assert quiet.max_db == pytest.approx(reference.max_db - 60, abs=0.01)
    assert quiet.volume_dependent
    assert any("overall volume" in message for message in quiet_onsets.warnings)
    assert np.abs(quiet.values - reference.values).max() > 1  # dB per band


# --- Close onsets ----------------------------------------------------------


def two_clicks(gap_s):
    return synthesise(OnsetSequence((0, 1.0, 1.0 + gap_s, 2.0)), SHORT_CLICK)


def test_widely_spaced_clicks_are_separated(tmp_path):
    _, onsets = analyse(tmp_path, two_clicks(0.1))
    assert len(onsets.times_s) == 4


@pytest.mark.parametrize("gap_s", [0.01, 0.03, 0.06])
def test_close_equal_clicks_merge(tmp_path, gap_s):
    # Measured: equal clicks up to 60 ms apart give one onset. The 35 ms wait
    # is not the only cause: the second click raises a 93 ms window that
    # already contains the first by only about 3 dB.
    _, onsets = analyse(tmp_path, two_clicks(gap_s))
    assert len(onsets.times_s) == 3


def test_no_two_onsets_are_closer_than_the_wait_allows(tmp_path):
    rng = np.random.default_rng(3)
    times = np.cumsum(rng.uniform(0.006, 0.08, 60))
    audio = synthesise(OnsetSequence(tuple(times), tuple(rng.uniform(0.2, 1, 60))),
                       SHORT_CLICK)
    _, onsets = analyse(tmp_path, audio)
    assert len(onsets.times_s) > 10
    assert np.diff(onsets.times_s).min() >= 6 * FRAME_S - 1e-9


# --- Clip edges ------------------------------------------------------------


def test_only_onsets_inside_the_clip_are_kept(tmp_path):
    # Clicks 0.3 s before the clip and 0.1 s into it, at decoded 0.5 and 0.9 s.
    audio = synthesise(OnsetSequence((0, 0.4, 1.5)))
    strength, onsets = analyse(tmp_path, audio, start_s=0.8, end_margin_s=0.1)
    assert strength.times_s[0] < 0.5 < onsets.excerpt_start_s
    # Within the measured delay of the default settings (up to 5 frames late).
    assert onsets.times_in_clip_s[0] == pytest.approx(0.1 + 2.5 * FRAME_S,
                                                      abs=2.5 * FRAME_S)
    assert np.all(onsets.times_s >= onsets.excerpt_start_s)


def test_context_removes_a_false_onset_at_the_clip_start(tmp_path):
    # Steady broadband noise sounds throughout, as a sustained sound cut by the
    # clip would. (A single tone moves only 1 of 128 bands, too little to show.)
    clicks = synthesise(OnsetSequence((0.5, 1.5, 2.5)))  # at 1.0, 2.0, 3.0 s
    noise = 0.01 * np.random.default_rng(4).standard_normal(4 * SR)
    audio = noise + np.pad(clicks, (0, 4 * SR - len(clicks)))
    _, with_context = analyse(tmp_path, audio, start_s=1.2, end_margin_s=0.3)
    _, without = analyse(tmp_path, audio, start_s=1.2, end_margin_s=0.3, context_s=0)
    assert not np.any(with_context.times_in_clip_s < 0.2)
    # Without context the first 12 frames (70 ms) are padding, and the first
    # real frame looks like a rise from nothing.
    assert without.times_in_clip_s[0] == pytest.approx(12 * FRAME_S, abs=1e-6)


def test_missing_context_is_flagged_and_the_clip_is_unchanged(tmp_path):
    audio = synthesise(RhythmPattern((4,), n_cycles=2))
    path = tmp_path / "a.wav"
    sf.write(path, audio, SR)
    whole = len(audio) / SR
    clip = load_clip(path, 0, whole - 0.2)
    assert clip.segment.context_before_s == 0
    assert clip.segment.context_after_s == pytest.approx(0.2)
    warnings = clip.segment.boundary_warnings()
    assert len(warnings) == 2 and "start" in warnings[0] and "end" in warnings[1]

    middle = load_clip(path, 0.6, 1.0)
    assert middle.segment.boundary_warnings() == ()
    assert middle.segment.start_s == pytest.approx(0.1)
    np.testing.assert_array_equal(
        middle.samples, load_clip(path, 0.6, 1.0, context_s=0).samples
    )
    assert len(middle.segment.samples) == pytest.approx(2.0 * 22050, abs=1)


# --- Output record ---------------------------------------------------------


def test_metadata_records_settings_and_is_json(tmp_path, accented):
    strength, onsets = analyse(tmp_path, accented)
    record = json.loads(json.dumps(onsets.metadata()))
    assert record["n_onsets"] == len(onsets.times_s)
    assert record["settings"]["hop_length"] == 128
    assert record["settings"]["peak_picking"]["wait"]["frames"] == 5
    assert record["settings"]["librosa"] == librosa.__version__
    assert len(strength.values) == len(strength.times_s)


def test_a_loud_event_outside_the_clip_does_not_set_the_scale(tmp_path):
    # A loud click 0.3 s before the clip, then quiet clicks inside it.
    audio = synthesise(OnsetSequence((0, 0.4, 0.8, 1.2), (1, 0.01, 0.01, 0.01)))
    strength, onsets = analyse(tmp_path, audio, start_s=0.8, end_margin_s=0.1)
    inside = strength.values[strength.in_excerpt]
    assert onsets.curve_max == inside.max() < strength.values.max()
    assert onsets.curve_min == inside.min()
    assert len(onsets.times_s) == 3



# --- Absolute minimum ------------------------------------------------------


@pytest.mark.parametrize("hop", [128, 512])
def test_written_out_picker_matches_librosa(hop):
    rng = np.random.default_rng(5)
    frames = OnsetSettings(hop_length=hop).peak_frames(22050)
    for _ in range(20):
        x = rng.random(400) ** 3
        x[rng.integers(0, 400, 10)] = 1.0  # ties at the maximum
        expected = librosa.util.peak_pick(
            x, **frames, delta=0.07, sparse=True, method="greedy"
        )
        np.testing.assert_array_equal(pick_peaks(x, frames, 0.07), expected)


def make_strength(values, **settings):
    """A hand-made curve at the default frame spacing, all inside the clip."""
    values = np.asarray(values, dtype=float)
    return OnsetStrength(
        values=values,
        times_s=np.arange(len(values)) * FRAME_S,
        excerpt_start_s=0.0,
        excerpt_end_s=len(values) * FRAME_S,
        sample_rate=22050,
        settings=OnsetSettings(**settings),
        max_db=0.0,
        warnings=(),
    )


def test_a_rejected_weak_peak_does_not_hide_a_strong_one():
    # A weak bump at frame 40, then a strong one 3 frames (17 ms) later,
    # inside the 5-frame wait that follows any accepted onset. Uses the
    # BASELINE post_max of 0: the default's forward look would already prefer
    # the strong bump, which would hide what this test checks.
    values = np.zeros(120)
    values[40] = 2.0  # 0.2 after scaling: passes the neighbour rules
    values[43] = 10.0
    no_min = make_strength(values, post_max_s=0.0)
    assert detect_onsets(no_min).times_s.tolist() == [40 * FRAME_S]
    onsets = detect_onsets(make_strength(values, post_max_s=0.0, min_strength_db=3.0))
    assert onsets.times_s.tolist() == [43 * FRAME_S]
    assert onsets.strengths.tolist() == [10.0]
    assert onsets.n_below_minimum == 1


def test_minimum_is_inclusive_and_in_db_per_band():
    values = np.zeros(120)
    values[30], values[80] = 2.0, 3.0
    for minimum, expected in [(2.0, 2), (2.5, 1), (3.0, 1), (3.01, 0)]:
        onsets = detect_onsets(make_strength(values, min_strength_db=minimum))
        assert len(onsets.times_s) == expected


def test_normalised_curve_is_for_display_and_spans_the_clip():
    strength = make_strength(np.linspace(2, 6, 50))
    np.testing.assert_allclose(strength.normalised(), np.linspace(0, 1, 50))
    flat = make_strength(np.full(50, 0.3))
    assert not flat.normalised().any()
    assert len(detect_onsets(flat).times_s) == 0


def test_counts_can_be_compared_across_thresholds(tmp_path, accented):
    strength, onsets = analyse(tmp_path, accented)
    rows = count_by_threshold(strength, [None, 0.0, 1.0, 5.0, 20.0, 1000.0])
    counts = [row["n_onsets"] for row in rows]
    assert counts[0] == counts[1] == len(onsets.times_s)
    assert counts == sorted(counts, reverse=True)
    assert counts[-1] == 0
    assert rows[-1]["n_below_minimum"] == counts[0]
    clip_s = onsets.excerpt_end_s - onsets.excerpt_start_s
    assert rows[0]["onsets_per_s"] == pytest.approx(counts[0] / clip_s)
    # The comparison leaves the original curve and settings untouched.
    assert strength.settings.min_strength_db is None


def test_minimum_is_unset_by_default_and_recorded(tmp_path, accented):
    assert OnsetSettings().min_strength_db is None
    strength, _ = analyse(tmp_path, accented)
    record = detect_onsets(with_settings(strength, min_strength_db=1.5)).metadata()
    assert record["settings"]["min_strength_db"] == 1.5
    assert record["n_below_minimum"] >= 0
