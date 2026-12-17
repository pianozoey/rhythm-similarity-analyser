import json

import numpy as np
import pytest
import soundfile as sf

from rhythm_similarity.ground_truth import load_ground_truth, save_stimulus
from rhythm_similarity.patterns import AccentLevels, OnsetSequence, RhythmPattern
from rhythm_similarity.synthesis import ClickSettings, synthesise


@pytest.mark.parametrize(
    "pattern",
    [
        RhythmPattern((3, 3, 2), tempo_bpm=97.3, start_position=3),
        OnsetSequence((0.0, 0.31, 0.5, 1.27), (0.9, 0.3, 1.0, 0.6)),
    ],
)
def test_saved_wav_agrees_with_its_metadata(tmp_path, pattern):
    """Measure the WAV on disk and compare it with the JSON."""
    wav_path, json_path = save_stimulus(pattern, tmp_path / "sub" / "a.wav")
    audio, sample_rate = sf.read(wav_path)
    truth = load_ground_truth(json_path)

    assert sample_rate == truth["synthesis"]["sample_rate"]
    assert truth["pattern_type"] == type(pattern).__name__
    assert len(truth["onsets"]) == len(pattern.onsets())
    peaks = []
    for onset in truth["onsets"]:
        start = onset["onset_sample"]
        assert onset["onset_time_s"] == start / sample_rate
        assert not audio[start - 100 : start].any()  # silence just before
        assert audio[start + 1] != 0  # sound straight after
        peaks.append(audio[start : start + 4410].max())
    accents = np.array([onset["accent"] for onset in truth["onsets"]])
    np.testing.assert_allclose(
        np.array(peaks) / max(peaks), accents / accents.max(), atol=1e-4
    )


def test_metadata_is_enough_to_regenerate_the_audio(tmp_path):
    pattern = RhythmPattern(
        (2, 4), 90, AccentLevels(0.5, 0.9, 0.3), start_position=2, n_cycles=2
    )
    settings = ClickSettings(sample_rate=22050, lead_in_s=0.25)
    _, json_path = save_stimulus(pattern, tmp_path / "a.wav", settings)
    truth = load_ground_truth(json_path)

    saved = truth["pattern"]
    levels = AccentLevels(**saved.pop("accent_levels"))
    rebuilt = RhythmPattern(**saved, accent_levels=levels)
    assert rebuilt == pattern
    np.testing.assert_array_equal(
        synthesise(rebuilt, ClickSettings(**truth["synthesis"])),
        synthesise(pattern, settings),
    )


def test_existing_files_are_not_overwritten_by_default(tmp_path):
    path = tmp_path / "a.wav"
    save_stimulus(RhythmPattern((4,)), path)
    with pytest.raises(FileExistsError):
        save_stimulus(RhythmPattern((3,)), path)
    _, json_path = save_stimulus(RhythmPattern((3,)), path, overwrite=True)
    assert load_ground_truth(json_path)["pattern"]["grouping"] == [3]


def test_wrong_extension_and_schema_are_rejected(tmp_path):
    with pytest.raises(ValueError, match=".wav"):
        save_stimulus(RhythmPattern((4,)), tmp_path / "a.mp3")
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"schema_version": 99}))
    with pytest.raises(ValueError, match="schema_version"):
        load_ground_truth(bad)
