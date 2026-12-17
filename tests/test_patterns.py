import pytest

from rhythm_similarity.patterns import AccentLevels, OnsetSequence, RhythmPattern


def accents(pattern: RhythmPattern) -> list[float]:
    return [beat.accent for beat in pattern.beats()]


def times(pattern: RhythmPattern) -> list[float]:
    return [beat.time_s for beat in pattern.beats()]


def test_grouped_pattern_matches_hand_worked_example():
    pattern = RhythmPattern((3, 3, 2), tempo_bpm=120, n_cycles=1)
    assert pattern.beats_per_cycle == 8
    assert pattern.group_indices() == [0, 0, 0, 1, 1, 1, 2, 2]
    assert pattern.group_start_positions() == [0, 3, 6]
    assert accents(pattern) == [1.0, 0.4, 0.4, 0.7, 0.4, 0.4, 0.7, 0.4]
    assert times(pattern) == pytest.approx([0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5])


def test_cycle_repeats():
    beats = RhythmPattern((4,), n_cycles=2).beats()
    assert len(beats) == 8
    assert beats[4].time_s == pytest.approx(2.0)
    assert [b.index for b in beats if b.is_cycle_start] == [0, 4]


def test_grouping_changes_accents_but_not_timing():
    a, b = RhythmPattern((4, 4)), RhythmPattern((3, 3, 2))
    assert times(a) == times(b)
    assert accents(a) != accents(b)


def test_tempo_changes_timing_but_not_accents():
    slow, fast = RhythmPattern((4,), tempo_bpm=60), RhythmPattern((4,), tempo_bpm=120)
    assert accents(slow) == accents(fast)
    assert times(slow) == pytest.approx([2 * t for t in times(fast)])


def test_start_position_rotates_the_cycle():
    pattern = RhythmPattern((2, 4), start_position=2, n_cycles=1)
    beats = pattern.beats()
    assert beats[0].time_s == 0  # the sequence still begins at time zero
    assert [b.cycle_position for b in beats] == [2, 3, 4, 5, 0, 1]
    assert accents(pattern) == [0.7, 0.4, 0.4, 0.4, 1.0, 0.4]


def test_downbeat_may_be_the_quietest_beat():
    levels = AccentLevels(downbeat=0.3, group_start=1.0, unaccented=0.5)
    pattern = RhythmPattern((2, 2), accent_levels=levels, n_cycles=1)
    assert accents(pattern) == [0.3, 0.5, 1.0, 0.5]


def test_from_intervals_accumulates_gaps():
    sequence = OnsetSequence.from_intervals([0.5, 0.25], repeats=2)
    assert sequence.times_s == pytest.approx((0, 0.5, 0.75, 1.25, 1.5))
    assert sequence.accents == (1.0,) * 5


@pytest.mark.parametrize(
    "kwargs",
    [
        {"times_s": ()},
        {"times_s": (-0.1, 0.5)},
        {"times_s": (0.0, float("nan"))},
        {"times_s": (0.0, 0.5, 0.5)},
        {"times_s": (0.0, 0.5), "accents": (1.0,)},
        {"times_s": (0.0, 0.5), "accents": (1.0, 0.0)},
    ],
)
def test_invalid_onset_sequences_are_rejected(kwargs):
    with pytest.raises(ValueError):
        OnsetSequence(**kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"grouping": ()},
        {"grouping": (3, 0, 2)},
        {"grouping": (3, 2.5)},
        {"grouping": (4,), "tempo_bpm": 0},
        {"grouping": (4,), "tempo_bpm": float("nan")},
        {"grouping": (4,), "start_position": 4},
        {"grouping": (4,), "start_position": -1},
        {"grouping": (4,), "n_cycles": 0},
    ],
)
def test_invalid_patterns_are_rejected(kwargs):
    with pytest.raises(ValueError):
        RhythmPattern(**kwargs)


@pytest.mark.parametrize("level", [0, -0.1, 1.1, float("nan")])
def test_invalid_accent_levels_are_rejected(level):
    with pytest.raises(ValueError):
        AccentLevels(unaccented=level)
