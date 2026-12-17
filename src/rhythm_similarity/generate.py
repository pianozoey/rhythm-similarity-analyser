"""Command-line tool: generate one synthetic test rhythm and its ground truth.

Example:
    python -m rhythm_similarity.generate data/audio/synthetic/demo.wav --grouping 4
"""

import argparse
from collections.abc import Sequence

from rhythm_similarity.ground_truth import save_stimulus
from rhythm_similarity.patterns import AccentLevels, RhythmPattern


def main(argv: Sequence[str] | None = None) -> None:
    """Parse arguments, write the two files and print a summary."""
    parser = argparse.ArgumentParser(
        description="Generate a click pattern (WAV) with ground truth (JSON)."
    )
    parser.add_argument("output", help="path of the WAV file to create")
    parser.add_argument("--grouping", type=int, nargs="+", required=True)
    parser.add_argument("--tempo", type=float, default=120.0, help="BPM")
    parser.add_argument("--downbeat", type=float, default=1.0)
    parser.add_argument("--group-start", type=float, default=0.7)
    parser.add_argument("--unaccented", type=float, default=0.4)
    parser.add_argument(
        "--start-position", type=int, default=0, help="cycle position heard first"
    )
    parser.add_argument("--cycles", type=int, default=4)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    try:
        pattern = RhythmPattern(
            grouping=tuple(args.grouping),
            tempo_bpm=args.tempo,
            accent_levels=AccentLevels(
                args.downbeat, args.group_start, args.unaccented
            ),
            start_position=args.start_position,
            n_cycles=args.cycles,
        )
        wav_path, json_path = save_stimulus(
            pattern, args.output, overwrite=args.overwrite
        )
    except (ValueError, OSError) as error:
        parser.error(str(error))

    print(f"Wrote {wav_path} and {json_path}")
    print("First cycle heard (position:accent):")
    first_cycle = pattern.beats()[: pattern.beats_per_cycle]
    print("  " + "  ".join(f"{b.cycle_position}:{b.accent:g}" for b in first_cycle))


if __name__ == "__main__":
    main()
