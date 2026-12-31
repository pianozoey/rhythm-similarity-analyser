"""Extract rhythm features for the four development recordings.

Development recordings only: never evaluation songs. The same 20-second excerpts
as Days 2 and 3 go through the frozen onset detector and tempo estimator with
their default settings, then ``extract_features``. Nothing is compared between
recordings, and nothing here chooses or changes a setting.

The JSON file holds every feature, unrounded, with the settings, the delay grids,
library versions and fingerprints (SHA-256) of the audio and code. It holds no
time or date, so a repeat run in the same environment gives an identical file.
An existing file is never overwritten.

Run from the repository root:
    .venv/bin/python scripts/features_development.py [--out FILE]
"""

import argparse
import csv
import hashlib
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import librosa  # noqa: E402
import numpy as np  # noqa: E402
import scipy  # noqa: E402
import soundfile  # noqa: E402

from inspect_development import AUDIO_DIR, DURATION_S, METADATA, RECORDINGS  # noqa: E402
from rhythm_similarity.audio import load_clip  # noqa: E402
from rhythm_similarity.features import FeatureSettings, extract_features  # noqa: E402
from rhythm_similarity.onsets import (  # noqa: E402
    OnsetSettings,
    detect_onsets,
    onset_strength,
)
from rhythm_similarity.tempo import TempoSettings, estimate_tempo  # noqa: E402

OUT = ROOT / "outputs" / "development" / "features" / "features_v1.json"
CODE = ["audio.py", "onsets.py", "tempo.py", "features.py"]


def show(rid: str, f) -> None:
    """Print a readable summary. The JSON file is the full record."""

    def strongest(curve, lags, unit):
        if curve is None:
            return "missing"
        k = int(np.argmax(curve))
        return f"{len(curve)} values, highest {curve[k]:.3f} at {lags[k]:.3f} {unit}"

    print(f"\n{rid}")
    print(f"  density            {f.density_per_s:.2f} per s ({f.n_onsets} onsets)")
    print(f"  density variation  {f.density_variation:.3f} per s")
    if f.ioi_s is None:
        print("  IOIs               missing")
    else:
        for name, values in (("IOIs, seconds", f.ioi_s), ("IOIs, shape", f.ioi_shape)):
            low, mid, high = np.percentile(values, [10, 50, 90])
            print(f"  {name:18s} {len(values)} values; 10th, 50th, 90th percentile "
                  f"{low:.3f}, {mid:.3f}, {high:.3f}")
    print("  periodicity, s     "
          + strongest(f.periodicity_s, f.settings.lags_s, "s"))
    print("  periodicity, beats "
          + strongest(f.periodicity_beats, f.settings.lags_beats, "beats"))
    if f.log2_tempo is None:
        print("  log2 tempo         missing")
    else:
        print(f"  log2 tempo         {f.log2_tempo:.3f} ({f.tempo_bpm:.2f} BPM)")
    print(f"  tempo status       {f.tempo_status}; alternatives "
          f"{[round(b, 2) for b in f.tempo_alternatives_bpm]}")
    for note in f.notes + f.warnings:
        print(f"  note: {note}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=OUT)
    out = parser.parse_args().out
    if out.exists():
        raise SystemExit(f"{out} exists; not overwriting")
    with METADATA.open(newline="") as file:
        expected = {row["recording_id"]: row["sha256"] for row in csv.DictReader(file)}

    settings = FeatureSettings()
    recordings = {}
    for rec in RECORDINGS:
        rid = rec["recording_id"]
        clip = load_clip(AUDIO_DIR / rec["file_name"], start_s=rec["start_s"],
                         duration_s=DURATION_S)
        if clip.source.sha256 != expected[rid]:
            raise SystemExit(f"{rid}: the audio file is not the one in the metadata")
        strength = onset_strength(clip, OnsetSettings())
        features = extract_features(strength, detect_onsets(strength),
                                    estimate_tempo(strength, TempoSettings()), settings)
        recordings[rid] = {
            "source_sha256": clip.source.sha256,
            "excerpt_start_s": rec["start_s"],
            "excerpt_end_s": rec["start_s"] + DURATION_S,
            **features.metadata(),
        }
        show(rid, features)

    record = {
        "description": "Rhythm features of the four development recordings. "
        "Definitions are in docs/features.md.",
        "code_sha256": {
            name: hashlib.sha256(
                (ROOT / "src" / "rhythm_similarity" / name).read_bytes()
            ).hexdigest()
            for name in CODE
        },
        "libraries": {
            "python": platform.python_version(), "librosa": librosa.__version__,
            "numpy": np.__version__, "scipy": scipy.__version__,
            "soundfile": soundfile.__version__,
        },
        "lags_s": settings.lags_s.tolist(),
        "lags_beats": settings.lags_beats.tolist(),
        "recordings": recordings,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1, allow_nan=False) + "\n")
    print(f"\nSaved {out}")


if __name__ == "__main__":
    main()
