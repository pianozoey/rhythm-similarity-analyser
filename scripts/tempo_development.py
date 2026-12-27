"""Run the frozen tempo estimator once on the four development recordings.

Blind evaluation: the researcher's tapped tempos are not read here, and this run
is made before they are revealed. Nothing here chooses or changes a setting.

Steps:

1. Pre-flight: run the full test suite and record the commit and the
   fingerprints (SHA-256) of the estimator and its inputs' code.
2. For each recording, load the same 20-second excerpt as Day 2, compute the
   onset-strength curve with the default ``OnsetSettings`` and estimate tempo
   with the default ``TempoSettings``. A failure is recorded, not retried.
3. Post-run: recompute the fingerprints and confirm they are unchanged.
4. Save the complete, unrounded ``result.metadata()`` for every recording in a
   JSON file (the authoritative record), a simplified CSV and a log, then make
   all three read-only. Existing files are never overwritten.

Files read: the four MP3s in data/audio/development/, the recording list in
scripts/inspect_development.py (IDs, file names and start times only), and
data/metadata/development_recordings.csv (IDs, file fingerprints and excerpt
times only, to check each file is the one analysed on Day 2).

Run from the repository root:
    .venv/bin/python scripts/tempo_development.py
"""

import csv
import hashlib
import json
import platform
import subprocess
import sys
import traceback
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import librosa  # noqa: E402
import numpy as np  # noqa: E402
import scipy  # noqa: E402
import soundfile  # noqa: E402

from inspect_development import AUDIO_DIR, DURATION_S, RECORDINGS  # noqa: E402
from rhythm_similarity.audio import load_clip  # noqa: E402
from rhythm_similarity.onsets import OnsetSettings, onset_strength  # noqa: E402
from rhythm_similarity.tempo import TempoSettings, estimate_tempo  # noqa: E402

VERSION = "v1"
OUT_DIR = ROOT / "outputs" / "development" / "tempo"
JSON_PATH = OUT_DIR / f"tempo_estimates_{VERSION}.json"
CSV_PATH = OUT_DIR / f"tempo_estimates_{VERSION}_summary.csv"
LOG_PATH = OUT_DIR / f"tempo_estimates_{VERSION}_log.txt"
METADATA = ROOT / "data" / "metadata" / "development_recordings.csv"
FINGERPRINTED = [
    "src/rhythm_similarity/tempo.py",
    "src/rhythm_similarity/onsets.py",
    "src/rhythm_similarity/audio.py",
    "src/rhythm_similarity/onset_configs.py",
    "tests/test_tempo.py",
    "scripts/tempo_development.py",
    "scripts/inspect_development.py",
]

log_lines: list[str] = []


def log(message: str = "") -> None:
    print(message, flush=True)
    log_lines.append(message)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprints() -> dict[str, str]:
    return {name: sha256(ROOT / name) for name in FINGERPRINTED}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()


def run_tests() -> dict:
    done = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q"],
        cwd=ROOT, capture_output=True, text=True,
    )
    lines = done.stdout.strip().splitlines()
    return {"exit_code": done.returncode, "summary": lines[-1] if lines else ""}


def day2_metadata() -> dict[str, dict[str, str]]:
    """IDs, fingerprints and excerpt times only; no other column is used."""
    with METADATA.open(newline="") as f:
        return {
            row["recording_id"]: {
                "sha256": row["sha256"],
                "excerpt_start_s": row["excerpt_start_s"],
                "excerpt_end_s": row["excerpt_end_s"],
            }
            for row in csv.DictReader(f)
        }


def analyse(rec: dict, expected: dict, onset_settings, tempo_settings) -> dict:
    entry = {
        "recording_id": rec["recording_id"],
        "artist": rec["artist"],
        "title": rec["title"],
        "file_name": rec["file_name"],
        "excerpt_start_s": rec["start_s"],
        "excerpt_end_s": rec["start_s"] + DURATION_S,
    }
    try:
        clip = load_clip(AUDIO_DIR / rec["file_name"], start_s=rec["start_s"],
                         duration_s=DURATION_S)
        source = clip.source.sha256
        entry["source_sha256"] = source
        entry["matches_day2"] = {
            "sha256": source == expected.get("sha256"),
            "excerpt_start_s": float(expected.get("excerpt_start_s", "nan"))
            == rec["start_s"],
            "excerpt_end_s": float(expected.get("excerpt_end_s", "nan"))
            == rec["start_s"] + DURATION_S,
        }
        entry["clip"] = clip.metadata()
        strength = onset_strength(clip, onset_settings)
        entry["curve_warnings"] = list(strength.warnings)
        entry["curve_volume_dependent"] = bool(strength.volume_dependent)
        result = estimate_tempo(strength, tempo_settings)
        entry["result"] = result.metadata()  # complete and unrounded
        entry["error"] = None
    except Exception as error:  # recorded, never retried
        entry["result"] = None
        entry["error"] = {"type": type(error).__name__, "message": str(error),
                          "traceback": traceback.format_exc()}
    return entry


def summary_row(entry: dict) -> dict:
    result = entry["result"] or {}
    fmt = lambda v, d: "" if v is None else f"{v:.{d}f}"  # noqa: E731
    return {
        "recording_id": entry["recording_id"],
        "status": result.get("status", "error"),
        "tempo_bpm": fmt(result.get("tempo_bpm"), 2),
        "alternatives_bpm": "; ".join(
            f"{b:.2f}" for b in result.get("alternatives_bpm", [])
        ),
        "curve_peak_db": fmt(result.get("curve_peak_db"), 3),
        "strongest_acf": fmt(result.get("strongest_acf"), 3),
        "n_candidates": len(result.get("candidates", [])),
        "reasons": " | ".join(result.get("reasons", [])),
        "warnings": " | ".join(result.get("warnings", [])),
        "error": "" if entry["error"] is None else entry["error"]["message"],
    }


def main() -> None:
    for path in (JSON_PATH, CSV_PATH, LOG_PATH):
        if path.exists():
            raise SystemExit(f"{path} exists; not overwriting. Use a new VERSION.")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat()

    log(f"Tempo estimation, development recordings, {VERSION}, started {started}")
    tests = run_tests()
    log(f"Pre-flight test suite: {tests['summary']} (exit code {tests['exit_code']})")
    if tests["exit_code"] != 0:
        raise SystemExit("tests failed; nothing analysed")
    before = fingerprints()
    commit = git("rev-parse", "HEAD")
    tracked_changes = git("status", "--porcelain", "--untracked-files=no")
    log(f"Commit {commit}; tracked files changed since it: "
        f"{'none' if not tracked_changes else tracked_changes}")
    for name, digest in before.items():
        log(f"  {digest}  {name}")

    onset_settings = OnsetSettings()
    tempo_settings = TempoSettings()
    expected = day2_metadata()

    entries = []
    for rec in RECORDINGS:
        entry = analyse(rec, expected.get(rec["recording_id"], {}),
                        onset_settings, tempo_settings)
        entries.append(entry)
        row = summary_row(entry)
        log(f"{row['recording_id']}: status {row['status']}, tempo {row['tempo_bpm']}, "
            f"alternatives [{row['alternatives_bpm']}], curve peak "
            f"{row['curve_peak_db']}, strongest repetition {row['strongest_acf']}, "
            f"{row['n_candidates']} candidates; matches Day 2: "
            f"{entry.get('matches_day2')}; warnings: {row['warnings'] or 'none'}; "
            f"error: {row['error'] or 'none'}")

    after = fingerprints()
    unchanged = after == before
    log(f"Post-run fingerprints unchanged: {unchanged}")
    if not unchanged:
        for name in FINGERPRINTED:
            if before[name] != after[name]:
                log(f"  CHANGED: {name}")

    record = {
        "description": "Blind run of the frozen tempo estimator on the four "
        "development recordings, made before the researcher's tapped tempos "
        "were revealed. Each recording was analysed once.",
        "version": VERSION,
        "started_utc": started,
        "finished_utc": datetime.now(timezone.utc).isoformat(),
        "run": {
            "command": " ".join([Path(sys.executable).name, *sys.argv]),
            "git_commit": commit,
            "tracked_changes_since_commit": tracked_changes,
            "pre_flight_tests": tests,
            "fingerprints_before": before,
            "fingerprints_after": after,
            "fingerprints_unchanged": unchanged,
            "python": platform.python_version(),
            "platform": platform.platform(),
            "libraries": {
                "librosa": librosa.__version__, "numpy": np.__version__,
                "scipy": scipy.__version__, "soundfile": soundfile.__version__,
            },
        },
        "configuration": {
            "excerpt_duration_s": DURATION_S,
            "load_clip": "defaults: 22,050 Hz mono, 0.5 s of context either side",
            "onset_settings": onset_settings.describe(22050),
            "tempo_settings": asdict(tempo_settings),
        },
        "recordings": entries,
    }
    JSON_PATH.write_text(json.dumps(record, indent=2, allow_nan=False) + "\n")
    with CSV_PATH.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_row(entries[0])))
        writer.writeheader()
        writer.writerows(summary_row(e) for e in entries)
    log(f"Saved {JSON_PATH.relative_to(ROOT)} and {CSV_PATH.relative_to(ROOT)}")
    LOG_PATH.write_text("\n".join(log_lines) + "\n")
    for path in (JSON_PATH, CSV_PATH, LOG_PATH):
        path.chmod(0o444)  # read-only, so the record is not edited by accident


if __name__ == "__main__":
    main()
