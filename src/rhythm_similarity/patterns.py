"""Symbolic descriptions of synthetic test rhythms. No audio is involved here.

These exist to test the analysis code against known answers. They are not the
research dataset, which consists of real recordings.

* ``RhythmPattern`` - evenly spaced beats with a repeating accent grouping
* ``OnsetSequence`` - sounds at any chosen times, for uneven rhythms

Both describe what we put into a signal, not what a listener perceives in it.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from itertools import accumulate, pairwise


@dataclass(frozen=True)
class AccentLevels:
    """Relative amplitude for each structural role, in the range (0, 1].

    These are test parameters, not a claim about musical convention. No
    ordering is enforced, so the downbeat need not be the loudest beat.
    "Downbeat" means only "position 0 of the cycle".
    """

    downbeat: float = 1.0
    group_start: float = 0.7
    unaccented: float = 0.4

    def __post_init__(self) -> None:
        for name in ("downbeat", "group_start", "unaccented"):
            value = getattr(self, name)
            # Zero is rejected: a silent beat would be listed in the ground
            # truth as an onset that no detector could ever find.
            if not 0 < value <= 1:
                raise ValueError(f"{name} must be in (0, 1], got {value}")


@dataclass(frozen=True)
class Onset:
    """One sound: when it starts and how strong it is."""

    index: int  # order in the sequence: 0, 1, 2, ...
    time_s: float  # seconds after the sequence begins
    accent: float  # relative amplitude


@dataclass(frozen=True)
class Beat(Onset):
    """An onset that is also a beat, with a known place in a cycle.

    Every beat here is an onset, but the reverse is not true in real music:
    many onsets fall between beats, and a beat can fall on silence.
    """

    cycle_position: int  # 0 .. beats_per_cycle - 1
    group_index: int  # which group of the cycle the beat belongs to
    is_cycle_start: bool
    is_group_start: bool  # also True at the cycle start


@dataclass(frozen=True)
class RhythmPattern:
    """An evenly spaced beat sequence with a repeating grouping.

    Args:
        grouping: Beats in each group, e.g. ``(3, 3, 2)``.
        tempo_bpm: Beats per minute.
        accent_levels: Amplitude for each structural role.
        start_position: Cycle position of the first beat heard.
        n_cycles: Number of complete cycles' worth of beats.
    """

    grouping: tuple[int, ...]
    tempo_bpm: float = 120.0
    accent_levels: AccentLevels = field(default_factory=AccentLevels)
    start_position: int = 0
    n_cycles: int = 4

    def __post_init__(self) -> None:
        # Accept lists too, but store an immutable tuple.
        object.__setattr__(self, "grouping", tuple(self.grouping))
        if not self.grouping or any(
            not isinstance(size, int) or size < 1 for size in self.grouping
        ):
            raise ValueError(
                f"grouping needs one or more positive integers, got {self.grouping}"
            )
        if not (math.isfinite(self.tempo_bpm) and self.tempo_bpm > 0):
            raise ValueError(f"tempo_bpm must be positive, got {self.tempo_bpm}")
        if not (
            isinstance(self.start_position, int)
            and 0 <= self.start_position < self.beats_per_cycle
        ):
            raise ValueError(
                f"start_position must be an integer from 0 to "
                f"{self.beats_per_cycle - 1}, got {self.start_position}"
            )
        if not isinstance(self.n_cycles, int) or self.n_cycles < 1:
            raise ValueError(f"n_cycles must be a positive integer, got {self.n_cycles}")

    @property
    def beats_per_cycle(self) -> int:
        """Cycle length n, the sum of the group sizes."""
        return sum(self.grouping)

    @property
    def beat_interval_s(self) -> float:
        """Seconds between consecutive beats: 60 / BPM."""
        return 60.0 / self.tempo_bpm

    def group_indices(self) -> list[int]:
        """Group number at each cycle position. (3, 3, 2) -> [0,0,0,1,1,1,2,2]."""
        return [g for g, size in enumerate(self.grouping) for _ in range(size)]

    def group_start_positions(self) -> list[int]:
        """Cycle positions where groups begin. (3, 3, 2) -> [0, 3, 6]."""
        return [sum(self.grouping[:g]) for g in range(len(self.grouping))]

    def cycle_accents(self) -> list[float]:
        """Accent at each cycle position, always counted from position 0."""
        starts = set(self.group_start_positions())
        levels = self.accent_levels
        return [
            levels.downbeat
            if position == 0
            else levels.group_start
            if position in starts
            else levels.unaccented
            for position in range(self.beats_per_cycle)
        ]

    def onsets(self) -> list[Beat]:
        """Return the sounds to synthesise: here, one per beat."""
        return self.beats()

    def beats(self) -> list[Beat]:
        """Expand the pattern into the sequence of beats actually heard."""
        n = self.beats_per_cycle
        accents = self.cycle_accents()
        groups = self.group_indices()
        starts = set(self.group_start_positions())
        result = []
        for k in range(n * self.n_cycles):
            position = (k + self.start_position) % n
            result.append(
                Beat(
                    index=k,
                    # Multiply rather than repeatedly add, so that floating
                    # point error does not build up over a long sequence.
                    time_s=k * self.beat_interval_s,
                    cycle_position=position,
                    group_index=groups[position],
                    is_cycle_start=position == 0,
                    is_group_start=position in starts,
                    accent=accents[position],
                )
            )
        return result


@dataclass(frozen=True)
class OnsetSequence:
    """Sounds at arbitrary times, for testing uneven rhythms.

    Args:
        times_s: Strictly increasing onset times in seconds, none negative.
        accents: Amplitude of each onset in (0, 1]. Defaults to 1.0 for all.
    """

    times_s: tuple[float, ...]
    accents: tuple[float, ...] = ()

    def __post_init__(self) -> None:
        times = tuple(self.times_s)
        accents = tuple(self.accents) or (1.0,) * len(times)
        if not times or not all(math.isfinite(t) and t >= 0 for t in times):
            raise ValueError("times_s needs one or more finite times >= 0")
        if any(later <= earlier for earlier, later in pairwise(times)):
            raise ValueError("times_s must be strictly increasing")
        if len(accents) != len(times):
            raise ValueError(f"got {len(accents)} accents for {len(times)} onsets")
        if not all(0 < accent <= 1 for accent in accents):
            raise ValueError("accents must be in (0, 1]")
        object.__setattr__(self, "times_s", times)
        object.__setattr__(self, "accents", accents)

    @classmethod
    def from_intervals(
        cls, intervals_s: Sequence[float], repeats: int = 1
    ) -> "OnsetSequence":
        """Build a repeating rhythm from its inter-onset intervals.

        N intervals separate N + 1 onsets, so ``[0.5, 0.25]`` gives onsets at
        0, 0.5 and 0.75 seconds.
        """
        if repeats < 1:
            raise ValueError(f"repeats must be at least 1, got {repeats}")
        return cls(tuple(accumulate(list(intervals_s) * repeats, initial=0.0)))

    def onsets(self) -> list[Onset]:
        """Return the sounds to synthesise."""
        return [
            Onset(index=i, time_s=time, accent=accent)
            for i, (time, accent) in enumerate(
                zip(self.times_s, self.accents, strict=True)
            )
        ]
