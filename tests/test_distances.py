"""Checks of distances and rankings on small examples worked out by hand."""

import json
from dataclasses import asdict

import numpy as np
import pytest

from rhythm_similarity.distances import (
    compare_recordings,
    cosine_distance,
    curve_distance,
    distance_table,
    distribution_distance,
    euclidean_distance,
    fit_scaling,
    summary_values,
)
from rhythm_similarity.features import FeatureSettings

ALL_DISTANCES = [euclidean_distance, cosine_distance, curve_distance, distribution_distance]


def recording(density, variation, log2_tempo, curve_s, curve_beats, shape):
    return {
        "density_per_s": density, "density_variation": variation,
        "log2_tempo": log2_tempo, "periodicity_s": curve_s, "periodicity_beats": curve_beats,
        "ioi_shape": shape,
        "settings": asdict(FeatureSettings()),
    }


def example():
    """Three recordings; the third has no tempo."""
    return {
        "a": recording(2.0, 1.0, 7.0, [0.1, 0.5, 0.1], [0.0, 1.0, 0.0], [1.0, 1.0]),
        "b": recording(4.0, 2.0, 6.0, [0.1, 0.1, 0.7], [0.0, 0.5, 0.0], [0.5, 1.5]),
        "c": recording(6.0, 3.0, None, [0.3, 0.1, 0.1], None, [0.5, 0.5, 2.0]),
    }


def by_label(features):
    return {t.label: t for t in compare_recordings(features)[0]}


# --- known distances ------------------------------------------------------


def test_euclidean_known_value():
    assert euclidean_distance([0, 0], [3, 4]) == 5


@pytest.mark.parametrize("a, b, expected", [
    ([1, 0], [5, 0], 0),  # same direction, different size
    ([1, 0], [0, 1], 1),  # right angle
    ([1, 0], [-2, 0], 2),  # opposite
    ([1, 0], [1, 1], 1 - 1 / np.sqrt(2)),  # 45 degrees
])
def test_cosine_known_values(a, b, expected):
    assert cosine_distance(a, b) == pytest.approx(expected)


def test_curve_distance_ignores_offset_and_size_but_not_position():
    assert curve_distance([0, 1, 0], [5, 7, 5]) == pytest.approx(0)
    # Centred: (-1, 2, -1)/3 and (-1, -1, 2)/3, so cos = -3/6.
    assert curve_distance([0, 1, 0], [0, 0, 1]) == pytest.approx(1.5)
    assert curve_distance([0, 1], [1, 0]) == pytest.approx(2)


def test_wasserstein_known_values():
    # The protocol's example (section 5) gives 0.5.
    assert distribution_distance([1, 1, 1, 1], [0.5, 1.5, 0.5, 1.5]) == pytest.approx(0.5)
    # Different counts: 2/3 of the mass moves 0.5 and 1/3 moves 1.
    assert distribution_distance([1, 1], [0.5, 0.5, 2.0]) == pytest.approx(2 / 3)


def test_wasserstein_ignores_order():
    assert distribution_distance([0.5, 1.5, 1.0], [1.5, 1.0, 0.5]) == 0


# --- general properties ---------------------------------------------------


@pytest.mark.parametrize("distance", ALL_DISTANCES)
def test_symmetric_non_negative_and_zero_for_itself(distance):
    rng = np.random.default_rng(0)
    for _ in range(50):
        a, b = rng.normal(size=(2, 7))
        assert distance(a, a) == 0
        assert distance(a, b) > 0
        assert distance(a, b) == pytest.approx(distance(b, a), rel=1e-12)


@pytest.mark.parametrize("distance", ALL_DISTANCES[:3])
def test_different_lengths_are_refused(distance):
    with pytest.raises(ValueError, match="cannot compare"):
        distance([1, 2, 3], [1, 2])


@pytest.mark.parametrize("distance", ALL_DISTANCES)
def test_nan_is_refused(distance):
    with pytest.raises(ValueError, match="finite"):
        distance([1, float("nan")], [1, 2])


def test_no_direction_or_shape_gives_none_not_zero():
    assert cosine_distance([0, 0], [1, 2]) is None
    assert curve_distance([0.1, 0.1, 0.1], [1, 2, 3]) is None


# --- standardisation ------------------------------------------------------


def test_scaling_is_fitted_on_every_recording_with_a_value():
    scaling = fit_scaling({rid: summary_values(f) for rid, f in example().items()})
    density, tempo = scaling["density_per_s"], scaling["log2_tempo"]
    assert (density.mean, density.fitted_on) == (4, ("a", "b", "c"))
    assert density.std == pytest.approx(np.sqrt(8 / 3))  # divides by n, not n - 1
    assert (tempo.mean, tempo.std, tempo.fitted_on) == (6.5, 0.5, ("a", "b"))


def test_a_feature_that_never_varies_is_refused():
    features = example()
    for f in features.values():
        f["density_per_s"] = 3.0
    with pytest.raises(ValueError, match="density_per_s does not vary"):
        compare_recordings(features)


def test_summary_distances_by_hand():
    tables = by_label(example())
    # Strengths are 0.5, 0.7 and 0.3, so their standard deviation is
    # sqrt((0 + 0.04 + 0.04) / 3).
    raw = tables["summary_with_tempo | raw | euclidean"].matrix
    assert raw[0][1] == pytest.approx(np.sqrt(1**2 + 2**2 + 1**2 + 0.2**2))
    # In standard deviations, a and b differ by 2 in tempo, 2/sqrt(8/3) in
    # density, 1/sqrt(2/3) in density variation and 0.2/sqrt(0.08/3) in strength.
    # Squared: 4 + 1.5 + 1.5 + 1.5.
    scaled = tables["summary_with_tempo | standardised | euclidean"].matrix
    assert scaled[0][1] == pytest.approx(np.sqrt(8.5))
    scaled = tables["summary_without_tempo | standardised | euclidean"].matrix
    assert scaled[0][1] == pytest.approx(np.sqrt(4.5))


# --- all recordings -------------------------------------------------------


def test_every_method_is_present_and_labelled():
    vectors = [f"summary_{w}_tempo | {s} | {m}" for w in ("with", "without")
               for s in ("raw", "standardised") for m in ("euclidean", "cosine")]
    assert list(by_label(example())) == vectors + [
        "periodicity_s | mean-centred cosine",
        "periodicity_beats | mean-centred cosine",
        "ioi_shape | wasserstein",
    ]


def test_missing_tempo_blanks_only_methods_that_need_it():
    for label, table in by_label(example()).items():
        needs_tempo = "with_tempo" in label or "beats" in label
        c = table.recordings.index("c")
        for i in range(3):
            assert (table.matrix[c][i] is None) == needs_tempo
            assert (table.matrix[i][c] is None) == needs_tempo
        assert table.matrix[0][1] is not None
        assert list(table.missing) == (["c"] if needs_tempo else [])
        assert len(table.neighbours()["c"]) == (0 if needs_tempo else 2)


def test_matrices_are_symmetric_with_a_zero_diagonal():
    features = example()
    features["c"].update(log2_tempo=6.2, periodicity_beats=[0.2, 0.0, 0.1])
    for label, table in by_label(features).items():
        matrix = np.array(table.matrix, dtype=float)
        np.testing.assert_allclose(matrix, matrix.T, rtol=1e-12, err_msg=label)
        assert (np.diag(matrix) == 0).all() and (matrix >= 0).all(), label


def test_different_extraction_settings_are_refused():
    features = example()
    features["b"]["settings"] = asdict(FeatureSettings(max_lag_s=2.0))
    with pytest.raises(ValueError, match="different settings"):
        compare_recordings(features)


def test_neighbours_run_from_nearest_to_farthest_and_ties_share_a_rank():
    items = {"a": [0.0], "b": [3.0], "c": [-1.0], "d": [1.0], "e": None}
    table = distance_table(items, euclidean_distance, "x", "euclidean")
    ranked = [(n["rank"], n["recording"], n["distance"]) for n in table.neighbours()["a"]]
    assert ranked == [(1, "c", 1), (1, "d", 1), (3, "b", 3)]
    assert table.neighbours()["e"] == []


def test_results_save_as_json_and_repeat_exactly():
    runs = [json.dumps([t.metadata() for t in compare_recordings(example())[0]],
                       allow_nan=False) for _ in range(2)]
    assert runs[0] == runs[1]
