import pytest

from rhythm_similarity.generate import main
from rhythm_similarity.ground_truth import load_ground_truth


def test_every_option_reaches_the_metadata(tmp_path):
    options = (
        "--grouping 3 3 2 --tempo 90 --downbeat 0.4 --group-start 1 "
        "--unaccented 0.5 --start-position 5 --cycles 2"
    )
    main([str(tmp_path / "a.wav"), *options.split()])
    assert load_ground_truth(tmp_path / "a.json")["pattern"] == {
        "grouping": [3, 3, 2],
        "tempo_bpm": 90.0,
        "accent_levels": {"downbeat": 0.4, "group_start": 1.0, "unaccented": 0.5},
        "start_position": 5,
        "n_cycles": 2,
    }


def test_invalid_input_gives_a_clear_message(tmp_path, capsys):
    with pytest.raises(SystemExit):
        main([str(tmp_path / "a.wav"), "--grouping", "4", "--tempo", "-5"])
    assert "tempo_bpm must be positive" in capsys.readouterr().err
    assert not list(tmp_path.iterdir())
