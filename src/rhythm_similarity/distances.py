"""Distances between recordings, and nearest neighbours, from saved features.

Input is the saved form of ``RhythmFeatures`` (its ``metadata()``), one per
recording. No audio is read and no feature is extracted here. Small distances
mean "similar according to this method", which is not a claim about listeners.

Missing values: a distance needs every value on both sides. Otherwise it is None,
never 0, and the reason is recorded. A summary vector is never shortened for one
pair, because distances over different numbers of features are not comparable.
Instead there are two vectors, with and without tempo, each the same for all pairs.

docs/distances.md explains the choices and their limits.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np
from scipy.stats import wasserstein_distance

Features = Mapping[str, Mapping[str, Any]]  # recording id -> saved features

SUMMARY_VECTORS = {
    "summary_with_tempo": (
        "log2_tempo", "density_per_s", "density_variation", "periodicity_strength"
    ),
    # Not "tempo-independent": density per second still depends on speed.
    "summary_without_tempo": (
        "density_per_s", "density_variation", "periodicity_strength"
    ),
}


# --- distances between two items ------------------------------------------


def euclidean_distance(a: np.ndarray, b: np.ndarray) -> float:
    """Square root of the summed squared differences."""
    a, b = _pair(a, b)
    return float(np.linalg.norm(a - b))


def cosine_distance(a: np.ndarray, b: np.ndarray) -> float | None:
    """1 - cos(angle): 0 for the same direction, 1 at right angles, 2 opposite.

    Computed as half the squared gap between the two unit vectors, which is the
    same number but exactly 0 for identical inputs and never negative. A zero
    vector has no direction, so the distance is None.
    """
    a, b = _pair(a, b)
    size_a, size_b = np.linalg.norm(a), np.linalg.norm(b)
    if size_a == 0 or size_b == 0:
        return None
    return float(0.5 * np.sum((a / size_a - b / size_b) ** 2))


def curve_distance(a: np.ndarray, b: np.ndarray) -> float | None:
    """Cosine distance after subtracting each curve's own mean (protocol, 7).

    This is 1 minus the correlation of the two curves: it compares where they
    rise and fall, not how strongly. A constant curve has no shape: None.
    """
    a, b = _pair(a, b)
    if np.ptp(a) == 0 or np.ptp(b) == 0:
        return None
    return cosine_distance(a - a.mean(), b - b.mean())


def distribution_distance(a: np.ndarray, b: np.ndarray) -> float:
    """Wasserstein distance: the average distance values must move to turn one
    distribution into the other. The two may have different numbers of values."""
    a, b = _finite(a), _finite(b)
    if len(a) == 0 or len(b) == 0:
        raise ValueError("a distribution needs at least one value")
    return float(wasserstein_distance(a, b))


def _finite(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or not np.isfinite(values).all():
        raise ValueError("expected a one-dimensional list of finite numbers")
    return values


def _pair(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    a, b = _finite(a), _finite(b)
    if len(a) != len(b) or len(a) == 0:
        raise ValueError(f"cannot compare lengths {len(a)} and {len(b)}")
    return a, b


# --- summary vectors ------------------------------------------------------


@dataclass(frozen=True)
class Scaling:
    """How one feature is standardised: z = (value - mean) / std."""

    mean: float
    std: float  # population standard deviation (divides by n)
    fitted_on: tuple[str, ...]


def summary_values(features: Mapping[str, Any]) -> dict[str, float | None]:
    """The single-number features of one recording.

    Periodicity strength is the highest value of the periodicity curve in
    seconds, over the whole range that curve covers.
    """
    curve = features["periodicity_s"]
    return {
        "log2_tempo": features["log2_tempo"],
        "density_per_s": features["density_per_s"],
        "density_variation": features["density_variation"],
        "periodicity_strength": None if curve is None else float(max(curve)),
    }


def fit_scaling(summaries: Mapping[str, Mapping[str, float | None]]) -> dict[str, Scaling]:
    """Fit each feature once, on every recording that has a value for it."""
    scaling = {}
    for name in SUMMARY_VECTORS["summary_with_tempo"]:
        known = {rid: s[name] for rid, s in summaries.items() if s[name] is not None}
        values = _finite(list(known.values()))
        if len(values) < 2 or np.ptp(values) == 0:
            raise ValueError(f"{name} does not vary, so it cannot be standardised")
        scaling[name] = Scaling(float(values.mean()), float(values.std()), tuple(known))
    return scaling


# --- all recordings -------------------------------------------------------


@dataclass(frozen=True)
class DistanceTable:
    """One method's distances between every two recordings."""

    representation: str
    scaling: str  # "raw", "standardised", or "none" where it does not apply
    measure: str
    recordings: tuple[str, ...]
    matrix: tuple[tuple[float | None, ...], ...]  # None: cannot be computed
    missing: dict[str, str]  # recording -> why it has no value to compare

    @property
    def label(self) -> str:
        """For example ``summary_with_tempo | standardised | euclidean``."""
        parts = (self.representation, self.scaling, self.measure)
        return " | ".join(p for p in parts if p != "none")

    def neighbours(self) -> dict[str, list[dict[str, Any]]]:
        """For each recording, the others from nearest to farthest.

        Exact ties share a rank. Recordings that cannot be compared are left out
        of the list; the matrix and ``missing`` show which and why.
        """
        result = {}
        for i, rid in enumerate(self.recordings):
            row = sorted(
                (d, other) for j, other in enumerate(self.recordings)
                if j != i and (d := self.matrix[i][j]) is not None
            )
            result[rid] = [
                {"rank": 1 + sum(e < d for e, _ in row), "recording": other, "distance": d}
                for d, other in row
            ]
        return result

    def metadata(self) -> dict[str, Any]:
        """Everything about this method, ready to save as JSON."""
        return {
            "label": self.label,
            "representation": self.representation,
            "scaling": self.scaling,
            "measure": self.measure,
            "recordings": list(self.recordings),
            "matrix": [list(row) for row in self.matrix],
            "missing": self.missing,
            "neighbours": self.neighbours(),
        }


def distance_table(
    items: Mapping[str, Any],
    distance: Callable[[Any, Any], float | None],
    representation: str,
    measure: str,
    scaling: str = "none",
    missing: Mapping[str, str] | None = None,
) -> DistanceTable:
    """Compare every two items. An item that is None gives None throughout."""
    ids = tuple(items)
    matrix = tuple(
        tuple(
            None if items[a] is None or items[b] is None else distance(items[a], items[b])
            for b in ids
        )
        for a in ids
    )
    return DistanceTable(representation, scaling, measure, ids, matrix, dict(missing or {}))


def compare_recordings(
    features: Features,
) -> tuple[list[DistanceTable], dict[str, Scaling]]:
    """Every method on every two recordings, and the scaling that was fitted."""
    if len(features) < 2:
        raise ValueError("at least two recordings are needed")
    settings = [f["settings"] for f in features.values()]
    if any(s != settings[0] for s in settings):
        # Equal lengths alone would not show that the delays are the same.
        raise ValueError("the recordings were extracted with different settings")

    summaries = {rid: summary_values(f) for rid, f in features.items()}
    scaling = fit_scaling(summaries)
    tables = []
    for representation, names in SUMMARY_VECTORS.items():
        missing = {
            rid: "missing " + ", ".join(n for n in names if s[n] is None)
            for rid, s in summaries.items() if any(s[n] is None for n in names)
        }
        raw = {
            rid: None if rid in missing else np.array([s[n] for n in names])
            for rid, s in summaries.items()
        }
        mean = np.array([scaling[n].mean for n in names])
        std = np.array([scaling[n].std for n in names])
        standardised = {
            rid: None if v is None else (v - mean) / std for rid, v in raw.items()
        }
        for kind, vectors in (("raw", raw), ("standardised", standardised)):
            for measure, distance in (
                ("euclidean", euclidean_distance), ("cosine", cosine_distance)
            ):
                tables.append(distance_table(
                    vectors, distance, representation, measure, kind, missing))

    for representation, measure, distance in (
        ("periodicity_s", "mean-centred cosine", curve_distance),
        ("periodicity_beats", "mean-centred cosine", curve_distance),
        ("ioi_shape", "wasserstein", distribution_distance),
    ):
        items = {rid: f[representation] for rid, f in features.items()}
        missing = {rid: f"missing {representation}"
                   for rid, item in items.items() if item is None}
        tables.append(distance_table(
            items, distance, representation, measure, missing=missing))
    return tables, scaling
