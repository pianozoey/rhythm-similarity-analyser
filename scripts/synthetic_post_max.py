"""Re-measure synthetic timing and merging for the baseline and Option 1.

Uses the same signals as tests/test_onsets.py: clicks at four tempos with faint
noise, and pairs of equal short clicks at a range of gaps. Prints the measured
errors; asserts nothing, so it can report whatever happens.

Run from the repository root:
    .venv/bin/python scripts/synthetic_post_max.py
"""

import sys
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from rhythm_similarity.audio import load_clip  # noqa: E402
from rhythm_similarity.onset_configs import BASELINE  # noqa: E402
from rhythm_similarity.onsets import detect_onsets, onset_strength  # noqa: E402
from rhythm_similarity.patterns import OnsetSequence, RhythmPattern  # noqa: E402
from rhythm_similarity.synthesis import ClickSettings, onset_samples, synthesise  # noqa: E402

SR = 44100
FRAME_MS = 1000 * 128 / 22050
SHORT_CLICK = ClickSettings(decay_s=0.001, duration_s=0.004)
CONFIGS = {"baseline": BASELINE, "post_max 30 ms": replace(BASELINE, post_max_s=0.03)}


def analyse(audio, settings, start_s=0.25, end_margin_s=0.25):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "a.wav"
        sf.write(path, audio, SR, subtype="FLOAT")
        clip = load_clip(path, start_s, len(audio) / SR - start_s - end_margin_s)
    strength = onset_strength(clip, settings)
    return detect_onsets(strength)


def main() -> None:
    print("Known clicks (as test_known_clicks_are_all_found_slightly_late)")
    for name, settings in CONFIGS.items():
        all_errors = []
        for tempo in (60, 97.3, 133, 180):
            pattern = RhythmPattern((4,), tempo_bpm=tempo, n_cycles=6)
            audio = synthesise(pattern)
            audio += np.random.default_rng(1).normal(0, 1e-3, len(audio))
            onsets = analyse(audio, settings)
            true = np.array(onset_samples(pattern, ClickSettings())) / SR
            true = true[(true >= onsets.excerpt_start_s) & (true < onsets.excerpt_end_s)]
            found = len(onsets.times_s)
            if found == len(true):
                errors = 1000 * (onsets.times_s - true)
                all_errors.extend(errors)
                print(f"  {name:15s} {tempo:6} BPM: {found}/{len(true)} found, error ms "
                      f"min {errors.min():.1f} mean {errors.mean():.1f} max {errors.max():.1f}")
            else:
                print(f"  {name:15s} {tempo:6} BPM: {found} detections for {len(true)} clicks")
        e = np.array(all_errors)
        print(f"  {name:15s} all: n={len(e)}, min {e.min():.1f}, mean {e.mean():.1f}, "
              f"sd {e.std():.1f}, max {e.max():.1f} ms "
              f"({e.min() / FRAME_MS:.2f} to {e.max() / FRAME_MS:.2f} frames)")

    print("\nTwo equal short clicks (4 = separated, 3 = merged)")
    gaps = (0.01, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.1, 0.12)
    for name, settings in CONFIGS.items():
        counts = []
        for gap in gaps:
            audio = synthesise(OnsetSequence((0, 1.0, 1.0 + gap, 2.0)), SHORT_CLICK)
            counts.append(len(analyse(audio, settings).times_s))
        print(f"  {name:15s} " + "  ".join(f"{int(g * 1000)}ms:{c}" for g, c in zip(gaps, counts)))

    print("\nRandom clicks 6-80 ms apart (as test_no_two_onsets_are_closer_than_the_wait_allows)")
    rng = np.random.default_rng(3)
    times = np.cumsum(rng.uniform(0.006, 0.08, 60))
    audio = synthesise(OnsetSequence(tuple(times), tuple(rng.uniform(0.2, 1, 60))), SHORT_CLICK)
    for name, settings in CONFIGS.items():
        t = analyse(audio, settings).times_s
        print(f"  {name:15s} {len(t)} onsets, closest pair {1000 * np.diff(t).min():.1f} ms")


if __name__ == "__main__":
    main()
