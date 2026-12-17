"""Guard against committing copyrighted audio.

.gitignore can be bypassed with ``git add -f``, so the tracked files are
checked as well as the ignore rules.
"""

import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
AUDIO_SUFFIXES = {
    ".wav", ".mp3", ".flac", ".m4a", ".aac", ".ogg", ".opus",
    ".aif", ".aiff", ".aifc", ".wma", ".alac", ".mp4", ".webm",
}  # fmt: skip


def git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def is_ignored(path: str) -> bool:
    # core.ignorecase=false makes macOS behave like Linux, so that the
    # upper-case rules are really tested.
    result = git(
        "-c", "core.ignorecase=false", "check-ignore", "--no-index", "-q", path
    )
    assert result.returncode in (0, 1), result.stderr
    return result.returncode == 0


@pytest.mark.parametrize("suffix", sorted(AUDIO_SUFFIXES))
def test_audio_is_ignored_anywhere(suffix):
    for folder in ("", "data/", "src/", "results/"):
        assert is_ignored(f"{folder}song{suffix}")
        assert is_ignored(f"{folder}song{suffix.upper()}")


@pytest.mark.parametrize("path", ["data/audio/notes.txt", "data/private/consent.pdf"])
def test_private_folders_are_ignored(path):
    assert is_ignored(path)


@pytest.mark.parametrize(
    "path",
    [
        "data/README.md",
        "data/metadata/excerpts.csv",
        "data/features/features.csv",
        "results/figure.png",
    ],
)
def test_shareable_files_are_not_ignored(path):
    assert not is_ignored(path)


def test_no_audio_is_tracked_by_git():
    result = git("ls-files")
    assert result.returncode == 0, result.stderr
    tracked = [Path(line) for line in result.stdout.splitlines()]
    assert not [p for p in tracked if p.suffix.lower() in AUDIO_SUFFIXES]
