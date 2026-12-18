"""Checks of the default (Option 1) against the earlier BASELINE settings.

The default has post_max_s = 0.03; BASELINE is the earlier default with
post_max_s = 0, kept for comparison. Both are measured here, including their
timing on synthetic clicks, so the earlier results stay on record.
"""

from dataclasses import asdict, replace

import numpy as np
import pytest
import soundfile as sf

from rhythm_similarity.audio import load_clip
from rhythm_similarity.onset_configs import BASELINE, DEFAULT
from rhythm_similarity.onsets import OnsetSettings, detect_onsets, onset_strength, pick_peaks
from rhythm_similarity.patterns import OnsetSequence, RhythmPattern
from rhythm_similarity.synthesis import ClickSettings, onset_samples, synthesise

SR = 44100
FRAME_S = 128 / 22050
SHORT_CLICK = ClickSettings(decay_s=0.001, duration_s=0.004)


def analyse(tmp_path, audio, settings, start_s=0.25, end_margin_s=0.25):
    path = tmp_path / "a.wav"
    sf.write(path, audio, SR, subtype="FLOAT")
    clip = load_clip(path, start_s, len(audio) / SR - start_s - end_margin_s)
    return detect_onsets(onset_strength(clip, settings))


def test_default_is_option1_and_baseline_is_kept():
    assert DEFAULT == OnsetSettings()
    assert OnsetSettings().post_max_s == 0.03
    assert BASELINE.post_max_s == 0.0


def test_default_differs_from_baseline_only_in_post_max():
    base, default = asdict(BASELINE), asdict(DEFAULT)
    assert {k for k in base if base[k] != default[k]} == {"post_max_s"}
    assert DEFAULT.min_strength_db is None
    assert DEFAULT.peak_frames(22050)["post_max"] == 6  # looks 5 frames ahead
    assert BASELINE.peak_frames(22050)["post_max"] == 1  # looks at n only
    assert DEFAULT.peak_frames(22050)["wait"] == BASELINE.peak_frames(22050)["wait"]


def test_a_slow_rise_gives_one_onset_not_two():
    # A rise lasting 12 frames (70 ms): the Type 1 duplicate seen in music.
    x = np.zeros(80)
    x[40:52] = np.linspace(0.08, 1, 12)
    x[52:60] = np.linspace(0.9, 0.1, 8)
    base = pick_peaks(x, BASELINE.peak_frames(22050), BASELINE.delta)
    default = pick_peaks(x, DEFAULT.peak_frames(22050), DEFAULT.delta)
    assert len(base) == 2  # fires on the rise, waits 35 ms, fires again
    np.testing.assert_array_equal(default, [51])  # the top of the peak


@pytest.mark.parametrize("tempo", [60, 97.3, 133, 180])
def test_baseline_timing_is_kept_on_record(tmp_path, tempo):
    # The earlier default's measurement: 4-11 ms late (0.7-1.9 frames).
    pattern = RhythmPattern((4,), tempo_bpm=tempo, n_cycles=6)
    audio = synthesise(pattern)
    audio += np.random.default_rng(1).normal(0, 1e-3, len(audio))
    onsets = analyse(tmp_path, audio, BASELINE)
    true = np.array(onset_samples(pattern, ClickSettings())) / SR
    true = true[(true >= onsets.excerpt_start_s) & (true < onsets.excerpt_end_s)]
    assert len(onsets.times_s) == len(true)
    errors = onsets.times_s - true
    assert np.all(errors >= 0)
    assert np.all(errors <= 2 * FRAME_S + 0.001)


@pytest.mark.parametrize("gap_s, expected", [(0.03, 3), (0.06, 3), (0.08, 4), (0.1, 4)])
def test_default_merges_close_clicks_like_the_baseline(tmp_path, gap_s, expected):
    audio = synthesise(OnsetSequence((0, 1.0, 1.0 + gap_s, 2.0)), SHORT_CLICK)
    for settings in (BASELINE, DEFAULT):
        assert len(analyse(tmp_path, audio, settings).times_s) == expected


def test_baseline_keeps_the_35_ms_minimum_gap(tmp_path):
    rng = np.random.default_rng(3)
    times = np.cumsum(rng.uniform(0.006, 0.08, 60))
    audio = synthesise(OnsetSequence(tuple(times), tuple(rng.uniform(0.2, 1, 60))),
                       SHORT_CLICK)
    onsets = analyse(tmp_path, audio, BASELINE)
    assert np.diff(onsets.times_s).min() >= 6 * FRAME_S - 1e-9


def test_both_settings_share_one_curve(tmp_path):
    # The curve does not depend on post_max, so one curve serves both.
    audio = synthesise(RhythmPattern((3, 3, 2), tempo_bpm=110, n_cycles=4))
    path = tmp_path / "a.wav"
    sf.write(path, audio, SR, subtype="FLOAT")
    clip = load_clip(path, 0.25, len(audio) / SR - 0.5)
    a = onset_strength(clip, BASELINE)
    b = onset_strength(clip, DEFAULT)
    np.testing.assert_array_equal(a.values, b.values)
    via_replace = detect_onsets(replace(a, settings=DEFAULT))
    np.testing.assert_array_equal(via_replace.times_s, detect_onsets(b).times_s)
