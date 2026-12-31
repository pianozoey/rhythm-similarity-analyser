"""Compare the four development recordings with every distance method.

Reads only the saved features (outputs/development/features/features_v1.json).
No audio is loaded, no feature is extracted and no setting is chosen. Four
recordings are enough to check the code, not to say which method is better.

Writes a full JSON record and a readable Markdown version of the same tables.
Existing files are never overwritten, and a repeat run gives identical files.

Run from the repository root:
    .venv/bin/python scripts/distances_development.py [--out-dir DIR]
"""

import argparse
import hashlib
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import scipy  # noqa: E402

from rhythm_similarity.distances import (  # noqa: E402
    SUMMARY_VECTORS,
    compare_recordings,
    summary_values,
)

FEATURES = ROOT / "outputs" / "development" / "features" / "features_v1.json"
OUT_DIR = ROOT / "outputs" / "development" / "distances"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def number(value: float | None) -> str:
    """Four significant figures, or a dash for a missing value."""
    if value is None:
        return "–"
    return "0" if value == 0 else f"{value:#.4g}"


def row(cells) -> str:
    return "| " + " | ".join(cells) + " |"


def readable(tables, scaling, summaries) -> str:
    lines = [
        "# Distances between the development recordings (v1)", "",
        "Written by `scripts/distances_development.py`. Methods and limits are in",
        "`docs/distances.md`. A dash means the distance cannot be computed. Distances",
        "from different methods are in different units and cannot be compared.", "",
        "## Summary features and standardisation", "",
        row(["Feature", *summaries, "Mean", "Standard deviation", "Fitted on"]),
        "|" + "---|" * (len(summaries) + 4),
    ]
    for name, s in scaling.items():
        lines.append(row([name, *(number(v[name]) for v in summaries.values()),
                          number(s.mean), number(s.std), ", ".join(s.fitted_on)]))
    for table in tables:
        lines += ["", f"## {table.label.replace(' | ', ', ')}", "",
                  row(["", *table.recordings, "Nearest to farthest"]),
                  "|" + "---|" * (len(table.recordings) + 2)]
        near = table.neighbours()
        for rid, distances in zip(table.recordings, table.matrix, strict=True):
            order = ", ".join(n["recording"] for n in near[rid]) or "–"
            lines.append(row([rid, *map(number, distances), order]))
        lines += [f"\n{rid}: {why}." for rid, why in table.missing.items()]
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    out_dir = parser.parse_args().out_dir
    json_path, md_path = out_dir / "distances_v1.json", out_dir / "distances_v1.md"
    for path in (json_path, md_path):
        if path.exists():
            raise SystemExit(f"{path} exists; not overwriting")

    features = json.loads(FEATURES.read_text())["recordings"]
    tables, scaling = compare_recordings(features)
    summaries = {rid: summary_values(f) for rid, f in features.items()}
    record = {
        "description": "Distances between the four development recordings. "
        "Methods are in docs/distances.md.",
        "features_file": str(FEATURES.relative_to(ROOT)),
        "features_sha256": sha256(FEATURES),
        "code_sha256": sha256(ROOT / "src" / "rhythm_similarity" / "distances.py"),
        "libraries": {"numpy": np.__version__, "scipy": scipy.__version__},
        "summary_vectors": {k: list(v) for k, v in SUMMARY_VECTORS.items()},
        "summary_values": summaries,
        "standardisation": {k: asdict(v) for k, v in scaling.items()},
        "methods": [t.metadata() for t in tables],
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(record, indent=1, allow_nan=False) + "\n")
    md_path.write_text(readable(tables, scaling, summaries))
    print(md_path.read_text())
    print(f"Saved {json_path} and {md_path}")


if __name__ == "__main__":
    main()
