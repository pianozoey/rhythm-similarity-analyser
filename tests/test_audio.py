"""Check the loader against synthetic files whose contents are known exactly."""

import hashlib
import json

import numpy as np
import pytest
import soundfile as sf

from rhythm_similarity.audio import (
    cancellation_ratio,
    load_clip,
    longest_quiet_stretch,
)

SR = 44100


def tone(frequency, seconds=2.0, sr=SR, level=0.5):
    return level * np.sin(2 * np.pi * frequency * np.arange(round(seconds * sr)) / sr)


def pulses(times, seconds, sr):
    """Smooth 1 ms bumps, each with its peak at exactly the given time."""
    t = np.arange(round(seconds * sr)) / sr
    return 0.5 * sum(np.exp(-0.5 * ((t - time) / 0.001) ** 2) for time in times)


def write(path, audio, sr=SR, **options):
    sf.write(path, audio, sr, **options)
    return path


def amplitude(samples, frequency, sr):
    """Amplitude of one sine in a signal holding whole cycles of it."""
    t = np.arange(len(samples)) / sr
    return 2 * abs((samples * np.exp(-2j * np.pi * frequency * t)).mean())


# --- Timing and conversion -------------------------------------------------


@pytest.mark.parametrize("source_rate", [44100, 48000])
@pytest.mark.parametrize("target_rate", [22050, 44100])
def test_events_stay_at_the_right_time(tmp_path, source_rate, target_rate):
    audio = pulses([1.25, 2.4], 4, source_rate)
    path = write(tmp_path / "a.wav", audio, source_rate, subtype="FLOAT")
    clip = load_clip(path, 1.0, 2.0, target_rate)
    assert clip.sample_rate == target_rate
    assert len(clip.samples) == 2 * target_rate
    for expected in (0.25, 1.4):
        around = slice(
            round((expected - 0.1) * target_rate), round((expected + 0.1) * target_rate)
        )
        found = (around.start + clip.samples[around].argmax()) / target_rate
        assert found == pytest.approx(expected, abs=1 / target_rate)


def test_default_rate_removes_high_frequencies_without_aliasing(tmp_path):
    path = write(tmp_path / "a.wav", tone(1000) + tone(15000, level=0.3))
    middle = slice(5000, 5000 + 22050)  # one second, away from the clip edges
    low = load_clip(path, 0, 2).samples[middle]
    assert amplitude(low, 1000, 22050) == pytest.approx(0.5, abs=0.001)
    # 15,000 Hz would fold down to 22,050 - 15,000 = 7,050 Hz if not filtered.
    assert amplitude(low, 7050, 22050) < 0.001

    high = load_clip(path, 0, 2, target_sample_rate=44100).samples[:SR]
    assert amplitude(high, 15000, 44100) == pytest.approx(0.3, abs=0.001)


def test_loudness_is_not_normalised(tmp_path):
    loud = write(tmp_path / "loud.wav", tone(440), subtype="FLOAT")
    soft = write(tmp_path / "soft.wav", 0.1 * tone(440), subtype="FLOAT")
    np.testing.assert_allclose(
        load_clip(soft, 0, 1).samples, 0.1 * load_clip(loud, 0, 1).samples, atol=1e-6
    )


# --- Mixing to mono --------------------------------------------------------


def test_stereo_is_averaged(tmp_path):
    left, right = tone(440), tone(700, level=0.2)
    path = write(tmp_path / "a.wav", np.column_stack([left, right]), subtype="FLOAT")
    clip = load_clip(path, 0, 2, SR)
    np.testing.assert_allclose(clip.samples, (left + right) / 2, atol=1e-6)


@pytest.mark.parametrize(
    ("right_gain", "expected"),
    # R = g L gives ((1 + g) / 2)^2 / ((1 + g^2) / 2), worked out by hand.
    [(1, 1.0), (0, 0.5), (-1, 0.0), (0.5, 0.9), (-0.5, 0.1)],
)
def test_cancellation_ratio_matches_hand_calculation(right_gain, expected):
    left = tone(440)
    ratio = cancellation_ratio(np.column_stack([left, right_gain * left]))
    assert ratio == pytest.approx(expected, abs=1e-12)


def test_cancellation_ratio_is_half_for_unrelated_channels():
    # Whole cycles of different frequencies have mean(L R) = 0.
    channels = np.column_stack([tone(440), tone(700, level=0.1)])
    assert cancellation_ratio(channels) == pytest.approx(0.5, abs=1e-9)


def test_strong_cancellation_warns_and_complete_cancellation_fails(tmp_path):
    left = tone(440)
    partial = write(tmp_path / "p.wav", np.column_stack([left, -0.5 * left]))
    clip = load_clip(partial, 0, 1)
    assert clip.diagnostics.cancellation_ratio == pytest.approx(0.1, abs=0.001)
    assert any("mono" in message for message in clip.warnings)

    full = write(tmp_path / "f.wav", np.column_stack([left, -left]))
    with pytest.raises(ValueError, match="cancel completely"):
        load_clip(full, 0, 1)


# --- Metadata and warnings -------------------------------------------------


def test_metadata_traces_every_step(tmp_path):
    stereo = np.column_stack([tone(440, 3, 48000)] * 2)
    path = write(tmp_path / "song.flac", stereo, 48000)
    metadata = load_clip(path, 0.5, 2).metadata()
    assert metadata["source"] == {
        "file_name": "song.flac",
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "format": "FLAC",
        "subtype": "PCM_16",
        "sample_rate": 48000,
        "channels": 2,
        "n_frames": 144000,
        "duration_s": 3.0,
        "mp3_encoder_delay": None,
    }
    assert metadata["clip"] == {
        "start_frame": 24000,
        "n_source_frames": 96000,
        "start_s": 0.5,
        "duration_s": 2.0,
    }
    assert metadata["output"]["sample_rate"] == 22050
    assert metadata["output"]["n_samples"] == 44100
    assert metadata["output"]["resampler"] == "soxr_hq"
    assert str(tmp_path) not in json.dumps(metadata)


def test_clean_mono_audio_gives_no_warnings(tmp_path):
    clip = load_clip(write(tmp_path / "a.wav", tone(440)), 0, 2, SR)
    assert clip.warnings == ()
    assert clip.diagnostics.cancellation_ratio is None
    assert clip.metadata()["output"]["resampler"] is None


def test_full_scale_audio_warns(tmp_path):
    clipped = np.clip(tone(440, level=2), -1, 1)
    clip = load_clip(write(tmp_path / "a.wav", clipped), 0, 2)
    # |2 sin x| >= 0.999 for this fraction of each cycle.
    expected = 1 - 2 * np.arcsin(0.999 / 2) / np.pi
    assert clip.diagnostics.full_scale_fraction == pytest.approx(expected, abs=0.01)
    assert any("full scale" in message for message in clip.warnings)


@pytest.mark.parametrize("gain", [1, 0.001])
def test_quiet_stretch_is_measured_relative_to_the_clip(gain):
    audio = gain * tone(440, 5)
    audio[SR : round(2.5 * SR)] = 0
    assert longest_quiet_stretch(audio, SR) == pytest.approx(1.5)


def test_long_quiet_stretch_warns(tmp_path):
    audio = tone(440, 4)
    audio[SR : 3 * SR] = 0
    clip = load_clip(write(tmp_path / "a.wav", audio), 0, 4)
    assert any("nearly silent" in message for message in clip.warnings)


# --- MP3 -------------------------------------------------------------------


@pytest.fixture
def mp3(tmp_path):
    return write(tmp_path / "a.mp3", pulses([1.0, 2.5], 4, SR), format="MP3")


def damage(path, old, new):
    data = path.read_bytes()
    assert old in data
    path.write_bytes(data.replace(old, new, 1))


def test_mp3_delay_is_recorded_and_removed(mp3):
    clip = load_clip(mp3, 0, 4, SR)
    assert clip.source.mp3_encoder_delay == 576
    assert clip.source.n_frames == 4 * SR
    assert not any("start delay" in message for message in clip.warnings)
    assert clip.samples[: 2 * SR].argmax() == pytest.approx(SR, abs=2)


def test_mp3_header_is_found_after_cover_art(mp3):
    # The picture data contains a decoy "Info", and is longer than 4096 bytes.
    art = b"Info" + bytes(9996)
    size = len(art)
    tag = b"ID3\x03\x00\x00" + bytes([0, 0, size >> 7, size & 127])
    mp3.write_bytes(tag + art + mp3.read_bytes())
    assert load_clip(mp3, 0, 4).source.mp3_encoder_delay == 576


def test_mp3_without_a_length_header_is_rejected(mp3):
    damage(mp3, b"Xing", bytes(4))
    with pytest.raises(ValueError, match="no MP3 length header"):
        load_clip(mp3, 0, 1)


def test_mp3_without_a_stated_delay_warns(mp3):
    damage(mp3, b"LAME3.100", b"OTHER" + bytes(4))
    clip = load_clip(mp3, 0, 1.5)
    assert clip.source.mp3_encoder_delay is None
    assert any("start delay" in message for message in clip.warnings)


def test_incomplete_mp3_is_rejected(mp3):
    data = mp3.read_bytes()
    mp3.write_bytes(data[: len(data) // 2])
    with pytest.raises(ValueError, match="damaged or incomplete"):
        load_clip(mp3, 0, 1)


# --- Files and requests that cannot be used --------------------------------


def test_clip_may_end_exactly_at_the_end_of_the_file(tmp_path):
    path = write(tmp_path / "a.wav", tone(440, 2))
    assert len(load_clip(path, 1, 1).samples) == 22050
    with pytest.raises(ValueError, match="past the end"):
        load_clip(path, 1, 1.001)


@pytest.mark.parametrize(
    "arguments",
    [
        {"start_s": -1},
        {"start_s": float("nan")},
        {"duration_s": 0},
        {"duration_s": float("inf")},
        {"duration_s": 1e-9},
        {"target_sample_rate": 0},
        {"target_sample_rate": 22050.0},
    ],
)
def test_invalid_requests_are_rejected(tmp_path, arguments):
    path = write(tmp_path / "a.wav", tone(440))
    with pytest.raises(ValueError):
        load_clip(path, **{"duration_s": 1, **arguments})


def test_unusable_audio_is_rejected(tmp_path):
    silent = write(tmp_path / "silent.wav", np.zeros(SR))
    with pytest.raises(ValueError, match="silent"):
        load_clip(silent, 0, 1)

    broken = tone(440)
    broken[100] = np.nan
    with pytest.raises(ValueError, match="invalid sample"):
        load_clip(write(tmp_path / "nan.wav", broken, subtype="FLOAT"), 0, 1)

    surround = write(tmp_path / "six.wav", np.ones((SR, 6)) * 0.1)
    with pytest.raises(ValueError, match="6 channels"):
        load_clip(surround, 0, 1)


def test_upsampling_is_rejected(tmp_path):
    path = write(tmp_path / "a.wav", tone(440, sr=32000), 32000)
    assert load_clip(path, 0, 1).sample_rate == 22050
    with pytest.raises(ValueError, match="below the target"):
        load_clip(path, 0, 1, target_sample_rate=44100)


def test_missing_and_unreadable_files(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_clip(tmp_path / "missing.wav")
    fake = tmp_path / "fake.wav"
    fake.write_text("not audio")
    with pytest.raises(ValueError, match="cannot read fake.wav"):
        load_clip(fake)
    aiff = write(tmp_path / "a.aiff", tone(440))
    with pytest.raises(ValueError, match="use WAV, FLAC or MP3"):
        load_clip(aiff)
