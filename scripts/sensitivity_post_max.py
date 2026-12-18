"""Downstream sensitivity of rhythm features to Option 1 (post_max_s = 0.03).

Development recordings only. The feature definitions follow the protocol
(sections 4, 5, 7 and H3) but are PROVISIONAL: step 5 of the pipeline is not
built yet, and the window length and lag range below are working choices for
this check, not frozen settings.

* Density: onsets per second over the 20 s clip.
* Density variation: standard deviation of onsets per second in 2 s windows.
* IOI shape: each IOI divided by the clip's mean IOI.
* IOI variation: standard deviation of IOIs divided by their mean (H3).
* Periodicity: autocorrelation of the onset-strength curve over the clip's
  frames, mean removed, divided by its value at lag 0. Periodicity strength is
  its largest value between 0.2 and 2.0 s.

Distances between recordings use the protocol's measures: absolute difference
for single values, Wasserstein distance for IOI shape, cosine after removing the
mean for periodicity curves, and Euclidean distance on the standardised summary
vector (density, density variation, periodicity strength).

Results are compared to see how much the detector change moves each feature,
relative to how far apart the recordings are. They are not used to choose any
setting by its similarity results.

Run from the repository root:
    .venv/bin/python scripts/sensitivity_post_max.py
"""

import itertools
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr, wasserstein_distance

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from inspect_development import AUDIO_DIR, DURATION_S, RECORDINGS  # noqa: E402
from rhythm_similarity.audio import load_clip  # noqa: E402
from rhythm_similarity.onset_configs import BASELINE  # noqa: E402
from rhythm_similarity.onsets import detect_onsets, onset_strength  # noqa: E402

CONFIGS = {"baseline": BASELINE, "option1": replace(BASELINE, post_max_s=0.03)}
WINDOW_S = 2.0
LAG_RANGE_S = (0.2, 2.0)
OUT = ROOT / "outputs" / "development" / "post_max_test" / "sensitivity.json"


def features(strength, onsets):
    t = onsets.times_s
    start, end = onsets.excerpt_start_s, onsets.excerpt_end_s
    ioi = np.diff(t)
    edges = np.arange(start, end + 1e-9, WINDOW_S)
    per_window = np.histogram(t, edges)[0] / WINDOW_S

    x = strength.values[strength.in_excerpt]
    x = x - x.mean()
    ac = np.correlate(x, x, "full")[len(x) - 1:]
    ac = ac / ac[0]
    frame_s = strength.settings.hop_length / strength.sample_rate
    lags = np.arange(len(ac)) * frame_s
    band = (lags >= LAG_RANGE_S[0]) & (lags <= LAG_RANGE_S[1])
    k = np.argmax(np.where(band, ac, -np.inf))
    return {
        "n_onsets": len(t),
        "density": len(t) / (end - start),
        "density_variation": float(per_window.std()),
        "mean_ioi_s": float(ioi.mean()),
        "ioi_variation": float(ioi.std() / ioi.mean()),
        "ioi_shape": (ioi / ioi.mean()).tolist(),
        "ioi_s": ioi.tolist(),
        "min_ioi_ms": float(1000 * ioi.min()),
        "periodicity_strength": float(ac[k]),
        "periodicity_lag_s": float(lags[k]),
        "periodicity_curve": ac[band].tolist(),
    }


def cosine_distance(a, b):
    a, b = np.asarray(a) - np.mean(a), np.asarray(b) - np.mean(b)
    return float(1 - a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


def pair_distances(F):
    ids = list(F)
    vec = np.array([[F[i]["density"], F[i]["density_variation"],
                     F[i]["periodicity_strength"]] for i in ids])
    z = (vec - vec.mean(0)) / vec.std(0)
    out = {}
    for (a, i), (b, j) in itertools.combinations(enumerate(ids), 2):
        out[f"{i}-{j}"] = {
            "density": abs(F[i]["density"] - F[j]["density"]),
            "density_variation": abs(F[i]["density_variation"] - F[j]["density_variation"]),
            "ioi_variation": abs(F[i]["ioi_variation"] - F[j]["ioi_variation"]),
            "ioi_shape_wasserstein": wasserstein_distance(F[i]["ioi_shape"], F[j]["ioi_shape"]),
            "periodicity_cosine": cosine_distance(F[i]["periodicity_curve"], F[j]["periodicity_curve"]),
            "summary_standardised": float(np.linalg.norm(z[a] - z[b])),
        }
    return out


def main() -> None:
    if OUT.exists():
        raise SystemExit(f"{OUT} exists; not overwriting")
    F = {name: {} for name in CONFIGS}
    for rec in RECORDINGS:
        clip = load_clip(AUDIO_DIR / rec["file_name"], start_s=rec["start_s"],
                         duration_s=DURATION_S)
        strength = onset_strength(clip, CONFIGS["baseline"])
        for name, settings in CONFIGS.items():
            s = replace(strength, settings=settings)
            F[name][rec["recording_id"]] = features(s, detect_onsets(s))

    keys = ["n_onsets", "density", "density_variation", "mean_ioi_s", "ioi_variation",
            "min_ioi_ms", "periodicity_strength", "periodicity_lag_s"]
    print("Per-recording features: baseline -> option1 (change)")
    for rid in F["baseline"]:
        b, o = F["baseline"][rid], F["option1"][rid]
        within = wasserstein_distance(b["ioi_shape"], o["ioi_shape"])
        per_curve = cosine_distance(b["periodicity_curve"], o["periodicity_curve"])
        print(f"\n{rid}")
        for k in keys:
            d = o[k] - b[k]
            rel = f" ({100 * d / b[k]:+.1f}%)" if b[k] else ""
            print(f"  {k:22s} {b[k]:9.4f} -> {o[k]:9.4f}  {d:+.4f}{rel}")
        print(f"  IOI shape Wasserstein, baseline vs option1: {within:.4f}")
        print(f"  periodicity curve cosine distance, baseline vs option1: {per_curve:.2e}")
        # how much each IOI in seconds changed, for IOIs whose two ends were both kept
        print(f"  IOI s percentiles baseline {np.percentile(b['ioi_s'], [10, 50, 90]).round(3)}"
              f" option1 {np.percentile(o['ioi_s'], [10, 50, 90]).round(3)}")

    D = {name: pair_distances(F[name]) for name in CONFIGS}
    print("\nPairwise distances between recordings: baseline -> option1")
    measures = list(next(iter(D["baseline"].values())))
    for m in measures:
        b = np.array([D["baseline"][p][m] for p in D["baseline"]])
        o = np.array([D["option1"][p][m] for p in D["option1"]])
        rank_b = np.argsort(np.argsort(b))
        rank_o = np.argsort(np.argsort(o))
        rho = spearmanr(b, o).statistic if np.ptp(b) and np.ptp(o) else float("nan")
        print(f"\n  {m}: Spearman between configs {rho:.3f}; "
              f"ranks {'unchanged' if np.array_equal(rank_b, rank_o) else 'CHANGED'}")
        for p, x, y, rb, ro in zip(D["baseline"], b, o, rank_b, rank_o):
            print(f"    {p:12s} {x:8.4f} -> {y:8.4f}   rank {rb + 1} -> {ro + 1}")
        nn = {}
        for name, d in (("baseline", b), ("option1", o)):
            ids = sorted({i for p in D["baseline"] for i in p.split("-")})
            nn[name] = {}
            for i in ids:
                cand = [(d[n], p) for n, p in enumerate(D["baseline"]) if i in p.split("-")]
                nn[name][i] = min(cand)[1].replace(i, "").strip("-")
        same = nn["baseline"] == nn["option1"]
        print(f"    nearest neighbours {'unchanged' if same else 'CHANGED'}: "
              f"{nn['baseline']} -> {nn['option1']}")

    # H3: Spearman between density and IOI variation across the four recordings
    for name in CONFIGS:
        dens = [F[name][r]["density"] for r in F[name]]
        var = [F[name][r]["ioi_variation"] for r in F[name]]
        print(f"\nH3-style density vs IOI variation, {name}: Spearman "
              f"{spearmanr(dens, var).statistic:.2f} (4 recordings: illustration only)")

    OUT.write_text(json.dumps({"features": F, "pair_distances": D,
                               "window_s": WINDOW_S, "lag_range_s": LAG_RANGE_S}, indent=1))


if __name__ == "__main__":
    main()
