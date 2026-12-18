"""Controlled test of Option 1: forward-looking peak comparison (post_max).

Baseline:     BASELINE in onset_configs.py, the default before 18 December 2026.
Experimental: the same, except post_max_s = 0.03 (now the default) (6 frames at 22,050 Hz and a
              128-sample hop, so a frame must also be at least as high as the
              next 5 frames, 29 ms).

Nothing else differs: same files, excerpts, loader, onset-strength curve,
delta, averaging windows, 35 ms minimum gap and no min_strength_db. The curve
is computed once per recording and both pickers run on it.

Outputs go to outputs/development/post_max_test/. Existing files there are
never overwritten.

Run from the repository root:
    .venv/bin/python scripts/compare_post_max.py
"""

import csv
import json
import sys
from dataclasses import replace
from pathlib import Path

import librosa
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from inspect_development import AUDIO_DIR, DURATION_S, RECORDINGS  # noqa: E402
from rhythm_similarity.audio import load_clip  # noqa: E402
from rhythm_similarity.onset_configs import BASELINE  # noqa: E402
from rhythm_similarity.onsets import detect_onsets, onset_strength  # noqa: E402

EXPERIMENTAL = replace(BASELINE, post_max_s=0.03)
OUT_DIR = ROOT / "outputs" / "development" / "post_max_test"
REVIEW = ROOT / "data" / "annotations" / "detection_review.csv"

# A baseline onset and an experimental onset are the same detection if the
# experimental one is at most 1 frame earlier or 6 frames (35 ms) later. The
# forward comparison can only keep a frame or move the choice later in a rise.
MATCH_EARLY_S = 0.006
MATCH_LATE_S = 0.035


def match(base: np.ndarray, exp: np.ndarray) -> list[tuple[int, int]]:
    """Pair detections one to one, in time order, within the match window."""
    pairs, j = [], 0
    used = set()
    for i, b in enumerate(base):
        best = None
        for k in range(len(exp)):
            if k in used:
                continue
            d = exp[k] - b
            if -MATCH_EARLY_S <= d <= MATCH_LATE_S:
                best = k
                break
            if d > MATCH_LATE_S:
                break
        if best is not None:
            used.add(best)
            pairs.append((i, best))
    return pairs


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    outputs = [OUT_DIR / n for n in ("onsets.json", "matches.csv", "review_regions.csv")]
    for p in outputs:
        if p.exists():
            raise SystemExit(f"{p} exists; not overwriting")

    results, match_rows = {}, []
    for rec in RECORDINGS:
        rid = rec["recording_id"]
        clip = load_clip(AUDIO_DIR / rec["file_name"], start_s=rec["start_s"],
                         duration_s=DURATION_S)
        strength = onset_strength(clip, BASELINE)
        base = detect_onsets(strength)
        exp = detect_onsets(replace(strength, settings=EXPERIMENTAL))

        # Check the written-out picker against librosa with the new setting.
        f = EXPERIMENTAL.peak_frames(strength.sample_rate)
        lib = librosa.util.peak_pick(
            strength.normalised(), pre_max=f["pre_max"], post_max=f["post_max"],
            pre_avg=f["pre_avg"], post_avg=f["post_avg"],
            delta=EXPERIMENTAL.delta, wait=f["wait"])
        lib = lib[strength.in_excerpt[lib]]
        assert np.array_equal(strength.times_s[lib], exp.times_s), rid

        bt, et = base.times_s, exp.times_s
        pairs = match(bt, et)
        matched_b = {i for i, _ in pairs}
        matched_e = {k for _, k in pairs}
        shifts = np.array([et[k] - bt[i] for i, k in pairs])
        for i, b in enumerate(bt):
            k = next((k for i2, k in pairs if i2 == i), None)
            match_rows.append({
                "recording_id": rid, "baseline_s": round(b, 3),
                "experimental_s": "" if k is None else round(et[k], 3),
                "shift_ms": "" if k is None else round(1000 * (et[k] - b), 1),
                "baseline_strength": round(float(base.strengths[i]), 2),
                "status": "kept" if k is not None else "removed",
            })
        for k, e in enumerate(et):
            if k not in matched_e:
                match_rows.append({
                    "recording_id": rid, "baseline_s": "", "experimental_s": round(e, 3),
                    "shift_ms": "", "baseline_strength": "", "status": "new"})
        results[rid] = {
            "baseline": [round(t, 3) for t in bt],
            "experimental": [round(t, 3) for t in et],
            "baseline_settings": base.settings["peak_picking"],
            "experimental_settings": exp.settings["peak_picking"],
            "pairs": [(round(bt[i], 3), round(et[k], 3)) for i, k in pairs],
        }
        mi = lambda a: round(1000 * float(a), 1) if len(shifts) else None  # noqa: E731
        print(f"{rid}: baseline {len(bt)}, experimental {len(et)}, kept {len(pairs)}, "
              f"removed {len(bt) - len(matched_b)}, new {len(et) - len(matched_e)}; "
              f"shift ms min {mi(shifts.min())} median {mi(np.median(shifts))} "
              f"mean {mi(shifts.mean())} max {mi(shifts.max())}; "
              f"unchanged {int(np.sum(np.abs(shifts) < 1e-6))}")

    outputs[0].write_text(json.dumps(results, indent=2))
    with outputs[1].open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(match_rows[0]))
        w.writeheader()
        w.writerows(match_rows)

    # The manually reviewed regions: which baseline detections survive.
    review_rows = []
    for r in csv.DictReader(REVIEW.open()):
        rid = r["recording_id"]
        res = results[rid]
        bmap = dict(res["pairs"])
        base_in = [float(x) for x in r["detections_in_region_s"].split(";") if x]
        a, b = float(r["region_start_s"]), float(r["region_end_s"])
        matched_exp = {e for e in bmap.values()}
        new_in = [e for e in res["experimental"]
                  if e not in matched_exp and a - MATCH_EARLY_S <= e <= b + MATCH_LATE_S]
        review_rows.append({
            "recording_id": rid, "region": f"{r['region_start_mmss']}-{r['region_end_mmss']}",
            "verdict": r["verdict"], "valid_detection_s": r["valid_detection_s"],
            "baseline": ";".join(f"{x:.3f}" for x in base_in),
            "experimental": ";".join(f"{bmap[x]:.3f}" if x in bmap else "removed"
                                     for x in base_in),
            "new_in_region": ";".join(f"{x:.3f}" for x in new_in),
        })
    with outputs[2].open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(review_rows[0]))
        w.writeheader()
        w.writerows(review_rows)
    for row in review_rows:
        print(" | ".join(row.values()))


if __name__ == "__main__":
    main()
