"""Save a synthetic stimulus as a WAV plus a JSON file of known answers.

The JSON records what we *constructed*. It is the truth about onset times and
amplitudes, but not about what a listener will perceive.
"""

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

import soundfile as sf

from rhythm_similarity.synthesis import (
    ClickSettings,
    Stimulus,
    onset_samples,
    synthesise,
)

SCHEMA_VERSION = 1


def build_ground_truth(
    pattern: Stimulus, settings: ClickSettings
) -> dict[str, Any]:
    """Describe every onset, along with all parameters needed to regenerate it.

    Each onset has two times: ``time_s`` excludes the silent lead-in, and
    ``onset_time_s`` is measured from the start of the file. Compare detected
    onsets with ``onset_time_s``: it is the exact time of the sample where the
    click starts.
    """
    onsets = [
        {
            **asdict(onset),
            "onset_sample": sample,
            "onset_time_s": sample / settings.sample_rate,
        }
        for onset, sample in zip(
            pattern.onsets(), onset_samples(pattern, settings), strict=True
        )
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "pattern_type": type(pattern).__name__,
        "pattern": asdict(pattern),
        "synthesis": asdict(settings),
        "onsets": onsets,
    }


def save_stimulus(
    pattern: Stimulus,
    wav_path: str | Path,
    settings: ClickSettings | None = None,
    overwrite: bool = False,
) -> tuple[Path, Path]:
    """Write ``name.wav`` and ``name.json`` side by side and return both paths.

    Raises:
        ValueError: If the path does not end in ``.wav``.
        FileExistsError: If either file exists and ``overwrite`` is False.
    """
    settings = settings or ClickSettings()
    wav_path = Path(wav_path)
    if wav_path.suffix != ".wav":
        raise ValueError(f"expected a .wav path, got {wav_path}")
    json_path = wav_path.with_suffix(".json")
    for path in (wav_path, json_path):
        if path.exists() and not overwrite:
            raise FileExistsError(f"{path} already exists")

    audio = synthesise(pattern, settings)
    metadata = build_ground_truth(pattern, settings)
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(wav_path, audio, settings.sample_rate, subtype="PCM_16")
    json_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return wav_path, json_path


def load_ground_truth(json_path: str | Path) -> dict[str, Any]:
    """Read a ground-truth file, checking that its format is supported."""
    metadata = json.loads(Path(json_path).read_text(encoding="utf-8"))
    version = metadata.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ValueError(f"unsupported schema_version {version!r} in {json_path}")
    return metadata
