"""Guard against committing copyrighted audio.

.gitignore can be bypassed with ``git add -f``, so the tracked files and the
pre-commit hook are checked as well as the ignore rules.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
AUDIO_SUFFIXES = {
    ".wav", ".mp3", ".flac", ".m4a", ".aac", ".ogg", ".opus",
    ".aif", ".aiff", ".aifc", ".wma", ".alac", ".mp4", ".webm",
    ".m4p", ".m4b", ".ape", ".wv", ".caf", ".mka", ".mkv", ".mov",
}  # fmt: skip
CONTAINER_SUFFIXES = {
    ".zip", ".rar", ".7z", ".tar", ".tar.gz", ".tgz", ".gz", ".bz2", ".xz",
    ".npy", ".npz", ".pkl", ".pickle",
}  # fmt: skip


def git(*args: str, cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


def is_ignored(path: str) -> bool:
    # core.ignorecase=false makes macOS behave like Linux, so that the
    # upper-case rules are really tested.
    result = git(
        "-c", "core.ignorecase=false", "check-ignore", "--no-index", "-q", path
    )
    assert result.returncode in (0, 1), result.stderr
    return result.returncode == 0


@pytest.mark.parametrize("suffix", sorted(AUDIO_SUFFIXES | CONTAINER_SUFFIXES))
def test_audio_and_containers_are_ignored_anywhere(suffix):
    for folder in ("", "data/", "data/audio/", "data/features/", "src/"):
        assert is_ignored(f"{folder}song{suffix}")
        assert is_ignored(f"{folder}song{suffix.upper()}")


@pytest.mark.parametrize("path", ["data/audio/notes.txt", "data/private/consent.pdf"])
def test_private_folders_are_ignored(path):
    assert is_ignored(path)


@pytest.mark.parametrize(
    "path",
    [
        ".githooks/pre-commit",
        ".gitignore",
        "app.py",
        "data/README.md",
        "data/annotations/d01a_onsets.csv",
        "data/features/features.csv",
        "data/features/periodicity.json",
        "data/metadata/excerpts.csv",
        "data/ratings/ratings.csv",
        "docs/figures/periodicity.svg",
        "docs/protocol.md",
        "notebooks/explore.ipynb",
        "results/figure.png",
        "results/similarity.csv",
        "src/rhythm_similarity/audio.py",
        "src/rhythm_similarity/features.py",
        "tests/test_audio.py",
    ],
)
def test_shareable_files_are_not_ignored(path):
    assert not is_ignored(path)


def test_no_tracked_file_is_ignored():
    """The rules must not cover any file that belongs to the project."""
    assert git("ls-files", "-ci", "--exclude-standard").stdout == ""


def test_no_audio_is_tracked_by_git():
    result = git("ls-files")
    assert result.returncode == 0, result.stderr
    tracked = [Path(line) for line in result.stdout.splitlines()]
    assert not [p for p in tracked if p.suffix.lower() in AUDIO_SUFFIXES]


@pytest.fixture
def repo(tmp_path):
    """A throwaway repository that uses this project's rules and hook."""
    shutil.copy(ROOT / ".gitignore", tmp_path)
    shutil.copytree(ROOT / ".githooks", tmp_path / ".githooks")
    for args in (
        ["init", "-q"],
        ["config", "user.name", "Test"],
        ["config", "user.email", "test@example.com"],
        ["config", "commit.gpgsign", "false"],
        ["config", "core.hooksPath", ".githooks"],
    ):
        assert git(*args, cwd=tmp_path).returncode == 0
    return tmp_path


def try_commit(repo: Path, name: str, content: bytes):
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    added = git("add", "-f", "--", name, cwd=repo)
    assert added.returncode == 0, added.stderr
    return git("commit", "-m", "test", cwd=repo)


@pytest.mark.parametrize(
    ("name", "content", "reason"),
    [
        ("song.mp3", b"anything", "covered by .gitignore"),
        ("data/audio/album.zip", b"PK", "covered by .gitignore"),
        ("wave.npy", b"numbers", "covered by .gitignore"),
        ("data/a song\u00e9.M4P", b"anything", "covered by .gitignore"),
        ("renamed.txt", b"RIFF\x00\x00\x00\x00WAVEfmt ", "looks like audio"),
        ("renamed.csv", b"ID3\x04rest of the file", "looks like audio"),
        ("renamed", b"\x00\x00\x00\x20ftypM4A ", "looks like audio"),
        ("a.ipynb", b'{"x": "data:audio/wav;base64,AAAA"}', "embedded audio"),
    ],
)
def test_hook_blocks_audio_even_when_forced(repo, name, content, reason):
    result = try_commit(repo, name, content)
    assert result.returncode != 0
    assert reason in result.stderr


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("data/features/features.csv", b"excerpt_id,bpm\ns01a,100\n"),
        ("src/audio.py", b"# mentions data:audio/ and song.mp3\n"),
        ("figure.png", b"\x89PNG\r\n\x1a\n"),
        ("empty.txt", b""),
        ("utf16.txt", "hello".encode("utf-16")),
    ],
)
def test_hook_allows_ordinary_files(repo, name, content):
    result = try_commit(repo, name, content)
    assert result.returncode == 0, result.stderr


def test_hook_allows_removing_audio(repo):
    """Deleting a recording committed by mistake must not be blocked."""
    (repo / "old.mp3").write_bytes(b"x")
    git("add", "-f", "old.mp3", cwd=repo)
    assert git("commit", "--no-verify", "-m", "mistake", cwd=repo).returncode == 0
    git("rm", "-q", "old.mp3", cwd=repo)
    assert git("commit", "-m", "remove", cwd=repo).returncode == 0
