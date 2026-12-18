"""Load one clip from a recording, check it, and record how it was made.

The steps are: decode -> cut the clip -> average the channels -> resample.
Nothing is normalised, trimmed or filtered beyond what resampling requires.

The clip (the excerpt listeners hear) is converted on its own. Separately, the
clip plus up to ``context_s`` of audio either side is converted for analysis,
so that onsets near the clip's edges can be judged properly.

Times are on the *decoded* timeline: second 0 is the first sample our decoder
returns. docs/audio_loading.md explains why other software may disagree.
"""

import hashlib
import math
from dataclasses import asdict, dataclass
from itertools import groupby
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import soundfile as sf

DEFAULT_SAMPLE_RATE = 22050
DEFAULT_DURATION_S = 20.0
DEFAULT_CONTEXT_S = 0.5
SUPPORTED_FORMATS = ("WAV", "WAVEX", "FLAC", "MP3")
RESAMPLER = "soxr_hq"

# A clip whose peak is below this (-80 dB relative to full scale) is silent.
SILENCE_PEAK = 1e-4

# PROVISIONAL warning thresholds. They prompt a listen and are not established
# cutoffs. The measured values are always kept, so they can be revised later.
CANCELLATION_WARNING = 0.25  # ratio defined in cancellation_ratio()
FULL_SCALE_LEVEL = 0.999
FULL_SCALE_WARNING = 0.001  # fraction of samples at or above that level
QUIET_LEVEL_DB = -60.0  # relative to the loudest window of the clip
QUIET_WARNING_S = 1.0
QUIET_WINDOW_S = 0.1


@dataclass(frozen=True)
class SourceInfo:
    """The original file, before anything is done to it."""

    file_name: str  # no folder, so that private paths are never shared
    sha256: str
    format: str
    subtype: str
    sample_rate: int
    channels: int
    n_frames: int  # decoded length; one frame is one sample per channel
    duration_s: float
    # Start delay stated in an MP3's header, in samples. None if not stated,
    # and for other formats.
    mp3_encoder_delay: int | None


@dataclass(frozen=True)
class Diagnostics:
    """Measurements of the clip, made at the original sample rate."""

    peak: float  # largest absolute value in any channel
    full_scale_fraction: float
    cancellation_ratio: float | None  # None for a mono source
    longest_quiet_s: float


@dataclass(frozen=True, eq=False)
class AnalysisSegment:
    """The clip plus whatever extra audio exists either side, mono, resampled.

    Sample n is at decoded-file time ``start_s + n / sample_rate``. The extra
    audio only helps judge the clip's edges; results are kept for the clip only.
    """

    samples: np.ndarray  # mono, float32
    sample_rate: int
    start_s: float  # decoded-file time of samples[0]
    excerpt_start_s: float
    excerpt_end_s: float
    context_requested_s: float
    context_before_s: float  # extra audio actually available before the clip
    context_after_s: float

    def boundary_warnings(self) -> tuple[str, ...]:
        """Name each edge where the recording has less extra audio than asked."""
        messages = []
        for side, available in (
            ("start", self.context_before_s),
            ("end", self.context_after_s),
        ):
            if available < self.context_requested_s - 1e-9:
                messages.append(
                    f"only {available:.3f} s of audio exists beyond the clip's "
                    f"{side} (asked for {self.context_requested_s:g} s); onsets "
                    "near that edge are less reliable"
                )
        return tuple(messages)


@dataclass(frozen=True, eq=False)
class AudioClip:
    """A mono clip and everything needed to trace it back to its source.

    Output sample n is at decoded-file time
    ``start_frame / source.sample_rate + n / sample_rate``.
    """

    samples: np.ndarray  # mono, float32
    sample_rate: int
    source: SourceInfo
    start_frame: int  # first decoded source frame used
    n_source_frames: int  # number of source frames used
    diagnostics: Diagnostics
    warnings: tuple[str, ...]
    segment: AnalysisSegment

    def metadata(self) -> dict[str, Any]:
        """Describe the clip without its audio, ready to save as JSON."""
        return {
            "source": asdict(self.source),
            "clip": {
                "start_frame": self.start_frame,
                "n_source_frames": self.n_source_frames,
                "start_s": self.start_frame / self.source.sample_rate,
                "duration_s": self.n_source_frames / self.source.sample_rate,
            },
            "output": {
                "sample_rate": self.sample_rate,
                "n_samples": len(self.samples),
                "channels": 1,
                "downmix": "mean of channels",
                "resampler": (
                    None
                    if self.sample_rate == self.source.sample_rate
                    else RESAMPLER
                ),
            },
            "decoder": {
                "soundfile": sf.__version__,
                "libsndfile": sf.__libsndfile_version__,
            },
            "analysis_segment": {
                "start_s": self.segment.start_s,
                "n_samples": len(self.segment.samples),
                "context_requested_s": self.segment.context_requested_s,
                "context_before_s": self.segment.context_before_s,
                "context_after_s": self.segment.context_after_s,
                "boundary_warnings": list(self.segment.boundary_warnings()),
            },
            "diagnostics": asdict(self.diagnostics),
            "warnings": list(self.warnings),
        }


def load_clip(
    path: str | Path,
    start_s: float = 0.0,
    duration_s: float = DEFAULT_DURATION_S,
    target_sample_rate: int = DEFAULT_SAMPLE_RATE,
    context_s: float = DEFAULT_CONTEXT_S,
) -> AudioClip:
    """Load, check and convert one clip, and its analysis segment.

    The whole file is decoded even for a short clip, because an MP3's stated
    length can be wrong and only decoding reveals that. ``context_s`` changes
    only the analysis segment, never the clip's own samples.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file or the requested clip cannot be used.
    """
    path = Path(path)
    if not (math.isfinite(start_s) and start_s >= 0):
        raise ValueError(f"start_s must be zero or more, got {start_s}")
    if not (math.isfinite(duration_s) and duration_s > 0):
        raise ValueError(f"duration_s must be positive, got {duration_s}")
    if not isinstance(target_sample_rate, int) or target_sample_rate < 1:
        raise ValueError("target_sample_rate must be a positive integer")
    if not (math.isfinite(context_s) and context_s >= 0):
        raise ValueError(f"context_s must be zero or more, got {context_s}")
    if not path.is_file():
        raise FileNotFoundError(f"no such file: {path}")

    decoded, source = _decode(path)
    if source.sample_rate < target_sample_rate:
        raise ValueError(
            f"{path.name} has a sample rate of {source.sample_rate} Hz, below the "
            f"target of {target_sample_rate} Hz; upsampling cannot restore detail"
        )

    start_frame = round(start_s * source.sample_rate)
    n_frames = round(duration_s * source.sample_rate)
    if n_frames < 1:
        raise ValueError(f"duration_s is shorter than one sample: {duration_s}")
    if start_frame + n_frames > source.n_frames:
        raise ValueError(
            f"the clip {start_s} to {start_s + duration_s} s runs past the end of "
            f"{path.name}, which lasts {source.duration_s:.3f} s"
        )
    context_frames = round(context_s * source.sample_rate)
    before = min(context_frames, start_frame)
    after = min(context_frames, source.n_frames - start_frame - n_frames)
    extended = decoded[start_frame - before : start_frame + n_frames + after]
    if not np.isfinite(extended).all():
        raise ValueError(f"{path.name} contains invalid sample values (NaN or inf)")
    channels = extended[before : before + n_frames].astype(np.float64)
    mono = channels.mean(axis=1)
    if np.abs(channels).max() < SILENCE_PEAK:
        raise ValueError(f"the clip from {path.name} is silent")
    if np.abs(mono).max() < SILENCE_PEAK:
        raise ValueError(
            f"the two channels of {path.name} cancel completely when averaged"
        )

    diagnostics = Diagnostics(
        peak=float(np.abs(channels).max()),
        full_scale_fraction=float((np.abs(channels) >= FULL_SCALE_LEVEL).mean()),
        cancellation_ratio=(
            cancellation_ratio(channels) if source.channels == 2 else None
        ),
        longest_quiet_s=longest_quiet_stretch(mono, source.sample_rate),
    )
    rate = source.sample_rate
    segment = AnalysisSegment(
        samples=_resample(
            extended.astype(np.float64).mean(axis=1), rate, target_sample_rate
        ),
        sample_rate=target_sample_rate,
        start_s=(start_frame - before) / rate,
        excerpt_start_s=start_frame / rate,
        excerpt_end_s=(start_frame + n_frames) / rate,
        context_requested_s=context_s,
        context_before_s=before / rate,
        context_after_s=after / rate,
    )
    return AudioClip(
        samples=_resample(mono, rate, target_sample_rate),
        sample_rate=target_sample_rate,
        source=source,
        start_frame=start_frame,
        n_source_frames=n_frames,
        diagnostics=diagnostics,
        warnings=_warnings(source, diagnostics),
        segment=segment,
    )


def _resample(mono: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    """Convert to the target rate, or leave unchanged if it already matches."""
    if source_rate != target_rate:
        mono = librosa.resample(
            mono, orig_sr=source_rate, target_sr=target_rate, res_type=RESAMPLER
        )
    return mono.astype(np.float32)


def cancellation_ratio(channels: np.ndarray) -> float:
    """Return how much power survives averaging two channels.

    With M = (L + R) / 2, and "mean" taken over every sample of the clip:

        ratio = mean(M^2) / ((mean(L^2) + mean(R^2)) / 2)
              = 1/2 + mean(L R) / (mean(L^2) + mean(R^2))

    It runs from 0 (R = -L) to 1 (R = L). It is 0.5 when mean(L R) = 0, which
    includes a sound present in one channel only, so 0.5 is not a fault.
    One number covers all frequencies and the whole clip, so a single
    instrument can cancel without lowering it much.

    Args:
        channels: Array of shape (samples, 2) that is not all zero.
    """
    channel_power = (channels**2).mean()
    return float((channels.mean(axis=1) ** 2).mean() / channel_power)


def longest_quiet_stretch(mono: np.ndarray, sample_rate: int) -> float:
    """Return the longest run of near-silent 0.1 s windows, in seconds.

    A window is near-silent if its RMS level is 60 dB or more below the loudest
    window's, so the overall volume of the recording does not matter.
    """
    size = max(1, round(QUIET_WINDOW_S * sample_rate))
    n_windows = len(mono) // size
    if n_windows == 0:
        return 0.0
    windows = mono[: n_windows * size].reshape(n_windows, size)
    rms = np.sqrt((windows**2).mean(axis=1))
    quiet = rms <= rms.max() * 10 ** (QUIET_LEVEL_DB / 20)
    runs = [len(list(group)) for is_quiet, group in groupby(quiet) if is_quiet]
    return max(runs, default=0) * size / sample_rate


def _decode(path: Path) -> tuple[np.ndarray, SourceInfo]:
    """Decode a whole file to shape (frames, channels) and describe it."""
    try:
        with sf.SoundFile(path) as file:
            if file.format not in SUPPORTED_FORMATS:
                raise ValueError(
                    f"{path.name} is {file.format}; use WAV, FLAC or MP3"
                )
            if file.channels > 2:
                raise ValueError(
                    f"{path.name} has {file.channels} channels; use mono or stereo"
                )
            delay = _mp3_encoder_delay(path) if file.format == "MP3" else None
            stated_frames = file.frames
            decoded = file.read(dtype="float32", always_2d=True)
            info = (file.format, file.subtype, file.samplerate, file.channels)
    except sf.LibsndfileError as error:
        raise ValueError(
            f"cannot read {path.name} as audio; convert formats such as M4A to WAV "
            f"first ({error})"
        ) from error
    if len(decoded) != stated_frames:
        raise ValueError(
            f"{path.name} states {stated_frames} frames but {len(decoded)} could be "
            "decoded; it may be damaged or incomplete"
        )
    with path.open("rb") as raw:
        sha256 = hashlib.file_digest(raw, "sha256").hexdigest()
    audio_format, subtype, sample_rate, channels = info
    return decoded, SourceInfo(
        file_name=path.name,
        sha256=sha256,
        format=audio_format,
        subtype=subtype,
        sample_rate=sample_rate,
        channels=channels,
        n_frames=len(decoded),
        duration_s=len(decoded) / sample_rate,
        mp3_encoder_delay=delay,
    )


def _mp3_encoder_delay(path: Path) -> int | None:
    """Read the start delay from an MP3's Xing/Info header.

    Returns None if the header does not state a delay. A file without the header
    is rejected: its length is then guessed from its first frames, and most of a
    variable-bitrate file can be lost without any error.
    """
    with path.open("rb") as file:
        # Skip an ID3v2 tag (titles, cover art). Its size is stored as four
        # 7-bit numbers, and does not count the 10-byte tag header.
        start = file.read(10)
        position = 0
        if start[:3] == b"ID3" and len(start) == 10:
            a, b, c, d = start[6:10]
            position = 10 + (a << 21 | b << 14 | c << 7 | d)
        file.seek(position)
        head = file.read(4096)

    found = [i for i in (head.find(b"Xing"), head.find(b"Info")) if i >= 0]
    if not found:
        raise ValueError(
            f"{path.name} has no MP3 length header, so it may be cut short when "
            "decoded; convert it to WAV first"
        )
    tag = head[min(found) :]
    # Four flag bits say which optional fields come before the encoder's name.
    flags = int.from_bytes(tag[4:8], "big")
    sizes = ((1, 4), (2, 4), (4, 100), (8, 4))  # frames, bytes, index, quality
    encoder = 8 + sum(size for bit, size in sizes if flags & bit)
    # The 12-bit delay starts 21 bytes after the start of the encoder's name.
    field = tag[encoder + 21 : encoder + 23]
    if tag[encoder : encoder + 4] not in (b"LAME", b"Lavf", b"Lavc"):
        return None
    return int.from_bytes(field, "big") >> 4 or None


def _warnings(source: SourceInfo, found: Diagnostics) -> tuple[str, ...]:
    """Turn unusual measurements into messages. None of these stops the load."""
    messages = []
    if source.format == "MP3" and source.mp3_encoder_delay is None:
        messages.append(
            "the MP3 header states no start delay, so decoded times may be offset"
        )
    if found.full_scale_fraction > FULL_SCALE_WARNING:
        messages.append(
            f"{found.full_scale_fraction:.2%} of samples are at full scale; "
            "listen for clipping"
        )
    ratio = found.cancellation_ratio
    if ratio is not None and ratio < CANCELLATION_WARNING:
        messages.append(
            f"only {ratio:.2f} of the channels' average power survives mixing to "
            "mono; compare the stereo and mono versions"
        )
    if found.longest_quiet_s >= QUIET_WARNING_S:
        messages.append(
            f"{found.longest_quiet_s:.1f} s in a row are nearly silent"
        )
    return tuple(messages)
