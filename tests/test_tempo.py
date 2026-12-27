"""Synthetic checks of tempo estimation.

The "true" tempo here is the one the rhythm was built from. Nobody has listened
to these signals, so passing shows that the code recovers constructed timing,
not that it finds the tempo a person would tap.

Where the same audio fits two tempos, a test asks for both to be reported. It
never asks for one "right" answer. "Offered" means the main estimate or an
alternative close to its score.
"""

import json
from dataclasses import replace

import numpy as np
import pytest
import soundfile as sf

from rhythm_similarity.audio import load_clip
from rhythm_similarity.onsets import OnsetSettings, OnsetStrength, onset_strength
from rhythm_similarity.patterns import OnsetSequence
from rhythm_similarity.synthesis import ClickSettings, synthesise
from rhythm_similarity.tempo import (
    TempoSettings,
    autocorrelation,
    estimate_tempo,
    tempo_preference,
)

SR = 22050
CLICK = ClickSettings(sample_rate=SR, decay_s=0.00625, duration_s=0.05)
LENGTH_S = 21.5  # rhythms run past the end of the 20 s clip, which starts at 1 s

# Each rhythm is ((position in beats, amplitude), ...) and its length in beats.
BEATS = ((0, 1),), 1
WEAK_8THS = ((0, 1), (1 / 2, 0.3)), 1
EQUAL_8THS = ((0, 1), (1 / 2, 1)), 1
WEAK_16THS = ((0, 1), (1 / 4, 0.2), (1 / 2, 0.4), (3 / 4, 0.2)), 1
WEAK_TRIPLETS = ((0, 1), (1 / 3, 0.3), (2 / 3, 0.3)), 1
SWING = ((0, 1), (2 / 3, 0.4)), 1
ALTERNATING = ((0, 1), (1, 0.3)), 2
TRESILLO = ((0, 1), (1.5, 1), (3, 1)), 4
TRESILLO_WITH_BEATS = ((0, 1), (1, 0.3), (1.5, 1), (2, 0.3), (3, 1)), 4
CLAVE = ((0, 1), (1.5, 1), (3, 1), (5, 1), (6, 1)), 8
OFF_BEATS = ((1 / 2, 1),), 1
BEATS_1_AND_3 = ((0, 1), (2, 1)), 4
BEATS_1_AND_4 = ((0, 1), (3, 1)), 4


def times_and_accents(rhythm, bpm):
    positions, length = rhythm
    pairs = [
        ((cycle * length + position) * 60 / bpm, accent)
        for cycle in range(int(LENGTH_S * bpm / 60 / length) + 1)
        for position, accent in positions
    ]
    return zip(*[(t, a) for t, a in pairs if t <= LENGTH_S], strict=True)


def render(times, accents=()):
    audio = synthesise(OnsetSequence(tuple(times), tuple(accents)), CLICK)
    return np.pad(audio, (0, max(0, round(22.5 * SR) - len(audio))))


def curve(tmp_path, audio, noise=0.003, gain=0.9, seed=0):
    audio = audio + noise * np.random.default_rng(seed).standard_normal(len(audio))
    path = tmp_path / "a.wav"
    sf.write(path, gain * audio, SR, subtype="FLOAT")
    return onset_strength(load_clip(path, 1.0, 20.0))


def estimate(tmp_path, rhythm, bpm, **options):
    return estimate_tempo(
        curve(tmp_path, render(*times_and_accents(rhythm, bpm)), **options)
    )


def flat_curve(values):
    """A curve object with given values: no audio, no extra context."""
    return OnsetStrength(
        values=values, times_s=np.arange(len(values)) * 128 / SR,
        excerpt_start_s=0.0, excerpt_end_s=len(values) * 128 / SR,
        sample_rate=SR, settings=OnsetSettings(), max_db=0.0, warnings=(),
    )


def offered(result):
    if result.tempo_bpm is None:
        return []
    return [result.tempo_bpm, *(c.bpm for c in result.alternatives)]


def near(values, bpm, tolerance=0.04):
    return any(abs(v / bpm - 1) <= tolerance for v in values)


def summary(result):
    return (f"{result.status} {result.tempo_bpm}, offered {offered(result)}, "
            f"curve peak {result.curve_peak_db:.4f}, "
            f"strongest {result.strongest_acf}, {result.reasons}")


# --- The calculation -------------------------------------------------------


def test_autocorrelation_matches_the_formula():
    x = np.random.default_rng(0).random(50)
    d = x - x.mean()
    expected = [
        (np.sum(d[: 50 - k] * d[k:]) / (50 - k)) / (np.sum(d**2) / 50) for k in range(50)
    ]
    np.testing.assert_allclose(autocorrelation(x), expected, atol=1e-10)


def test_preference_is_fixed_at_120_bpm_and_one_octave():
    settings = TempoSettings()
    assert (settings.preference_bpm, settings.preference_octaves) == (120, 1)
    assert tempo_preference(120, settings) == 1
    assert tempo_preference(60, settings) == pytest.approx(np.exp(-0.5))
    assert tempo_preference(240, settings) == pytest.approx(np.exp(-0.5))


@pytest.mark.parametrize(
    "bad", [{"min_bpm": 0}, {"min_bpm": 300}, {"n_multiples": 2.5},
            {"ambiguous_ratio": -1}, {"preference_bpm": float("nan")}]
)
def test_invalid_settings_are_rejected(bad):
    with pytest.raises(ValueError):
        TempoSettings(**bad)


# --- Precision -------------------------------------------------------------


@pytest.mark.parametrize(
    "bpm", [45, 47.3, 63.7, 78, 95.5, 112, 131.4, 152, 188.6, 219, 235]
)
def test_plain_beats_give_a_precise_candidate(tmp_path, bpm):
    result = estimate(tmp_path, BEATS, bpm)
    assert near([c.bpm for c in result.candidates], bpm, 0.005), summary(result)


# --- Subdivision and syncopation -------------------------------------------


@pytest.mark.parametrize("bpm", [74, 108, 133])
@pytest.mark.parametrize(
    "rhythm",
    [WEAK_8THS, EQUAL_8THS, WEAK_16THS, WEAK_TRIPLETS, SWING],
    ids=["weak_8ths", "equal_8ths", "weak_16ths", "weak_triplets", "swing"],
)
def test_subdivided_beat_is_offered(tmp_path, rhythm, bpm):
    result = estimate(tmp_path, rhythm, bpm)
    assert near(offered(result), bpm), summary(result)


CLAVE_126_FAILS = pytest.mark.xfail(
    strict=True,
    reason="KNOWN FAILURE: the correct 126 BPM is omitted. It scores about 73% of "
    "the main estimate (84 BPM), just below the provisional 75% ambiguity "
    "threshold, so it is not offered as an alternative and the result is "
    "marked clear. The threshold is deliberately not lowered to make this pass.",
)
SYNCOPATED = {
    "tresillo": TRESILLO,
    "tresillo_with_beats": TRESILLO_WITH_BEATS,
    "clave": CLAVE,
    "off_beats": OFF_BEATS,
}


@pytest.mark.parametrize(
    "rhythm, bpm",
    [
        pytest.param(
            rhythm, bpm, id=f"{name}-{bpm}",
            marks=CLAVE_126_FAILS if (name, bpm) == ("clave", 126) else (),
        )
        for name, rhythm in SYNCOPATED.items()
        for bpm in (84, 104, 126)
    ],
)
def test_syncopated_beat_is_offered(tmp_path, rhythm, bpm):
    result = estimate(tmp_path, rhythm, bpm)
    assert near(offered(result), bpm), summary(result)


# --- Sparse events ---------------------------------------------------------


@pytest.mark.parametrize("bpm", [92, 116, 138])
@pytest.mark.parametrize(
    "rhythm", [BEATS_1_AND_3, BEATS_1_AND_4], ids=["beats_1_3", "beats_1_4"]
)
def test_sparse_beat_is_listed(tmp_path, rhythm, bpm):
    result = estimate(tmp_path, rhythm, bpm)
    assert near([c.bpm for c in result.candidates], bpm), summary(result)


@pytest.mark.parametrize("seed", [10, 11, 12])
def test_beat_is_listed_when_40_percent_of_beats_are_missing(tmp_path, seed):
    times, _ = times_and_accents(BEATS, 110)
    keep = np.random.default_rng(seed).random(len(times)) > 0.4
    result = estimate_tempo(curve(tmp_path, render(np.array(times)[keep])))
    assert near([c.bpm for c in result.candidates], 110), summary(result)


# --- Half and double tempo -------------------------------------------------


def test_identical_audio_for_two_tempos_is_flagged_with_both(tmp_path):
    slow = render(*times_and_accents(WEAK_8THS, 72))
    fast = render(*times_and_accents(ALTERNATING, 144))
    np.testing.assert_allclose(slow, fast, atol=1e-12)
    result = estimate_tempo(curve(tmp_path, slow))
    assert result.status == "ambiguous", summary(result)
    assert near(offered(result), 72) and near(offered(result), 144), summary(result)


def test_equal_8ths_are_flagged_with_both_levels(tmp_path):
    result = estimate(tmp_path, EQUAL_8THS, 96)
    assert result.status == "ambiguous", summary(result)
    assert near(offered(result), 96) and near(offered(result), 192), summary(result)


def test_strongest_peak_is_not_chosen_automatically(tmp_path):
    result = estimate(tmp_path, TRESILLO, 110)
    strongest = max(result.candidates, key=lambda c: c.acf)
    assert strongest.bpm != result.tempo_bpm, summary(result)


def test_beat_tracking_never_removes_or_reorders_candidates(tmp_path):
    # At 84 BPM the tracker drifts to about 111, but 84 must still lead on score.
    result = estimate(tmp_path, TRESILLO, 84)
    scores = [c.score for c in result.candidates]
    assert scores == sorted(scores, reverse=True)
    lead = next(c for c in result.candidates if c.origin == "peak")
    assert result.tempo_bpm == lead.bpm, summary(result)
    assert any(not c.tracker_agrees for c in result.candidates), summary(result)


# --- No beat ---------------------------------------------------------------


@pytest.mark.parametrize("seed", range(100, 110))
def test_random_clicks_give_no_tempo(tmp_path, seed):
    gaps = 0.06 + np.random.default_rng(seed).exponential(0.35, 90)
    times = np.cumsum(gaps)
    result = estimate_tempo(curve(tmp_path, render(times[times < LENGTH_S])))
    assert result.status == "no_tempo", summary(result)


def test_three_clicks_give_no_tempo(tmp_path):
    result = estimate_tempo(curve(tmp_path, render([2, 5.3, 12.9])))
    assert result.status == "no_tempo", summary(result)


# --- The curve-peak floor (provisional 0.1 dB per band) --------------------
#
# Autocorrelation ignores scale, so a steady tone's tiny frame-grid ripple can
# look like a perfect beat. Its period depends on how the tone's cycles line up
# with the 5.8 ms frame spacing. Measured on 23 frequencies, 3 phases and 2
# levels, the highest tone peak was 0.069 at 179 Hz: only 1.45x below the floor.
# Tones locked to the frame grid or centred on an FFT bin show no ripple.


def sine(frequency, level=0.5, phase=0.0):
    return level * np.sin(2 * np.pi * frequency * np.arange(round(22.5 * SR)) / SR + phase)


def swelling_tone(depth_db, bpm, frequency=440):
    """A steady tone that rises by depth_db on each beat and decays back."""
    n = round(22.5 * SR)
    envelope = np.ones(n)
    for start in np.arange(0, 22.5, 60 / bpm):
        i = int(start * SR)
        k = np.arange(n - i) / SR
        envelope[i:] += (10 ** (depth_db / 20) - 1) * np.minimum(k / 0.01, 1) * np.exp(
            -np.maximum(k - 0.01, 0) / 0.15
        )
    return sine(frequency) * envelope


def test_floor_is_provisional_and_applies_to_the_raw_curve_peak():
    assert TempoSettings().min_curve_peak_db == 0.1
    # A perfect 120 BPM pulse train in the curve itself, at two sizes.
    pulses = np.zeros(3446)
    pulses[::86] = 1.0
    small = estimate_tempo(flat_curve(0.09 * pulses))
    assert small.status == "no_tempo" and small.candidates == ()
    assert small.strongest_acf is None  # stopped before autocorrelation
    assert small.curve_peak_db == pytest.approx(0.09)
    assert "0.1 dB" in small.reasons[0]
    large = estimate_tempo(flat_curve(0.11 * pulses))
    assert large.curve_peak_db == pytest.approx(0.11)
    assert large.tempo_bpm == pytest.approx(120.2, abs=0.1), summary(large)


@pytest.mark.parametrize(
    "frequency, note",
    [(179.0, "worst found: 0.069"), (220, "0.049"), (440, "0.001"), (1000, "0.00005"),
     (22050 / 128, "frame-locked"), (2 * 22050 / 128, "frame-locked"),
     (20 * 22050 / 2048, "on an FFT bin"), (40 * 22050 / 2048, "on an FFT bin")],
)
def test_steady_tone_gives_no_tempo(tmp_path, frequency, note):
    result = estimate_tempo(curve(tmp_path, sine(frequency), noise=0))
    assert result.status == "no_tempo", summary(result)
    assert result.curve_peak_db < 0.1, note


@pytest.mark.parametrize("frequency", [22050 / 128, 20 * 22050 / 2048])
def test_frame_locked_and_bin_centred_tones_have_no_ripple(tmp_path, frequency):
    result = estimate_tempo(curve(tmp_path, sine(frequency), noise=0))
    assert result.curve_peak_db < 1e-4, summary(result)


def test_worst_tone_ripple_ignores_phase_and_level(tmp_path):
    peaks = [
        estimate_tempo(curve(tmp_path, sine(179.0, level, phase), noise=0)).curve_peak_db
        for level in (0.5, 0.005)
        for phase in (0.0, np.pi / 2, 2.3)
    ]
    assert max(peaks) - min(peaks) < 1e-4, peaks


def test_tone_with_faint_noise_passes_the_floor_but_does_not_repeat(tmp_path):
    result = estimate_tempo(curve(tmp_path, sine(440), noise=0.003))
    assert result.curve_peak_db >= 0.1
    assert result.status == "no_tempo", summary(result)
    assert result.strongest_acf < 0.2


@pytest.mark.parametrize("depth_db", [6, 1, 0.5])
@pytest.mark.parametrize("bpm", [76, 118, 164])
def test_weak_swells_on_a_steady_tone_keep_their_beat(tmp_path, depth_db, bpm):
    result = estimate_tempo(curve(tmp_path, swelling_tone(depth_db, bpm), noise=0))
    assert result.curve_peak_db >= 0.1, summary(result)
    assert near(offered(result), bpm), summary(result)


def test_quiet_sparse_clicks_keep_their_beat(tmp_path):
    result = estimate(tmp_path, BEATS_1_AND_4, 104, gain=0.009)
    assert result.curve_peak_db >= 0.1
    assert near(offered(result), 104), summary(result)


def test_slow_beating_between_two_close_tones_is_found(tmp_path):
    # 220 and 221 Hz really do swell once a second.
    audio = sine(220, 0.3) + sine(221, 0.3)
    result = estimate_tempo(curve(tmp_path, audio, noise=0))
    assert near(offered(result), 60), summary(result)


@pytest.mark.xfail(
    strict=True,
    reason="KNOWN FAILURE: steady chords peak at 0.38-0.44 dB per band and get a "
    "tempo. Probably the same frame-grid ripple, larger with more notes "
    "(unconfirmed). The floor is deliberately not raised to hide this.",
)
@pytest.mark.parametrize(
    "notes", [(220, 277.18, 329.63), (220, 275, 330)], ids=["equal_tempered", "just"]
)
def test_steady_chord_gives_no_tempo(tmp_path, notes):
    audio = sum(sine(f, 0.2) for f in notes)
    result = estimate_tempo(curve(tmp_path, audio, noise=0))
    assert result.status == "no_tempo", summary(result)


def test_steady_noise_gives_no_tempo(tmp_path):
    result = estimate_tempo(curve(tmp_path, np.zeros(round(22.5 * SR)), noise=0.1))
    assert result.status == "no_tempo", summary(result)


def test_flat_curve_gives_no_tempo():
    # Silent audio may be refused earlier, so the curve is given directly.
    result = estimate_tempo(flat_curve(np.zeros(3446)))
    assert result.status == "no_tempo"
    assert result.tempo_bpm is None and result.log2_bpm is None
    assert result.candidates == ()


# --- Robustness ------------------------------------------------------------


@pytest.mark.parametrize("seed", [20, 21, 22])
def test_beat_survives_15_ms_of_timing_jitter(tmp_path, seed):
    times, accents = times_and_accents(WEAK_8THS, 112)
    moved = np.array(times) + np.random.default_rng(seed).normal(0, 0.015, len(times))
    result = estimate_tempo(curve(tmp_path, render(np.maximum(0, moved), accents)))
    assert near(offered(result), 112), summary(result)


def test_beat_survives_gradual_drift(tmp_path):
    times = np.cumsum(60 / np.linspace(114, 126, 45))
    result = estimate_tempo(curve(tmp_path, render(times[times < LENGTH_S])))
    assert near(offered(result), 120), summary(result)


@pytest.mark.parametrize("noise", [0.001, 0.01, 0.05])
def test_beat_survives_background_noise(tmp_path, noise):
    result = estimate(tmp_path, WEAK_8THS, 106, noise=noise)
    assert near(offered(result), 106), summary(result)


def test_volume_changes_nothing(tmp_path):
    loud = estimate(tmp_path, WEAK_8THS, 106, gain=0.9)
    quiet = estimate(tmp_path, WEAK_8THS, 106, gain=0.09)
    assert quiet.status == loud.status
    assert offered(quiet) == pytest.approx(offered(loud), rel=1e-4)


# --- Limits and output -----------------------------------------------------


def test_too_short_a_clip_is_refused_and_a_short_one_is_flagged(tmp_path):
    strength = curve(tmp_path, render(*times_and_accents(BEATS, 120)))
    with pytest.raises(ValueError, match="too short"):
        estimate_tempo(replace(strength, excerpt_end_s=3.5))
    result = estimate_tempo(replace(strength, excerpt_end_s=9.0))
    assert any("short clip" in w for w in result.warnings)
    assert near(offered(result), 120), summary(result)


def test_derived_tempo_is_never_the_main_estimate(tmp_path):
    # At 50 BPM, the derived 100 BPM scores higher but has no sounds of its own.
    result = estimate(tmp_path, BEATS, 50)
    assert result.tempo_bpm == pytest.approx(50, rel=0.005), summary(result)
    lead = next(c for c in result.candidates if c.bpm == result.tempo_bpm)
    assert lead.origin == "peak" and lead.relation == "1"


def test_metadata_is_json_and_records_the_decision(tmp_path):
    result = estimate(tmp_path, EQUAL_8THS, 96)
    data = json.loads(json.dumps(result.metadata(), allow_nan=False))
    assert data["status"] == "ambiguous"
    assert data["log2_bpm"] == pytest.approx(np.log2(data["tempo_bpm"]))
    assert len(data["alternatives_bpm"]) == len(data["reasons"]) > 0
    assert data["settings"]["preference_bpm"] == 120
    assert data["settings"]["min_curve_peak_db"] == 0.1
    assert data["curve_peak_db"] == pytest.approx(result.curve_peak_db)
    assert data["curve_peak_db"] > 0.1
    assert "librosa" in data["settings"]
    scores = [c["score"] for c in data["candidates"]]
    assert scores == sorted(scores, reverse=True)
