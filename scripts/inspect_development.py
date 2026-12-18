"""Prepare and plot the development recordings.

Development recordings only: never evaluation songs (protocol, section 3).
For each recording this script:

1. loads the selected 20-second excerpt with the existing loader, unchanged;
2. runs onset detection with the default ``OnsetSettings``, unchanged;
   the plots and onset files made before 18 December 2026's change of default
   used BASELINE (post_max_s = 0), and the plot title records post_max;
3. saves a plot of the waveform and the raw onset-strength curve, with the
   detected onsets marked, and the onset results as JSON;
4. writes ``data/metadata/development_recordings.csv`` if it does not exist yet.

Nothing here chooses or changes a setting. Existing output files are never
overwritten: delete them by hand to regenerate.

Run from the repository root:
    .venv/bin/python scripts/inspect_development.py [recording_id ...]

Give recording IDs to process only those, e.g. after changing an excerpt.
"""

import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from rhythm_similarity.audio import load_clip  # noqa: E402
from rhythm_similarity.onsets import (  # noqa: E402
    OnsetSettings,
    detect_onsets,
    onset_strength,
)

AUDIO_DIR = ROOT / "data" / "audio" / "development"
METADATA = ROOT / "data" / "metadata" / "development_recordings.csv"
OUT_DIR = ROOT / "outputs" / "development"
CHECKED_ON = "2026-12-18"

# Facts copied from each track's own page on the date above. The licence is
# the one stated on that page, not the album's or the artist's catalogue.
RECORDINGS = [
    {
        "recording_id": "dev01",
        "artist": "Pachyderm",
        "title": "Drift Away (instrumental)",
        "album": "Live at the Fillmore (instrumental version)",
        "source_url": "https://freemusicarchive.org/music/Pachyderm/Live_at_the_Fillmore_instrumental_version/Pachyderm_-_Live_at_the_Fillmore_Ultra-Deluxe_Instrumental_Version_-_02_Drift_Away_instrumental/",
        "file_url": "https://files.freemusicarchive.org/storage-freemusicarchive-org/music/ccCommunity/Pachyderm/Live_at_the_Fillmore_instrumental_version/Pachyderm_-_02_-_Drift_Away_instrumental.mp3",
        "file_name": "Pachyderm_-_02_-_Drift_Away_instrumental.mp3",
        "licence": "CC BY-SA 4.0",
        "licence_url": "https://creativecommons.org/licenses/by-sa/4.0/",
        "licence_evidence": "Track page: 'Drift Away (instrumental) by Pachyderm is licensed under a Attribution-ShareAlike License', linking to by-sa/4.0",
        "start_s": 87.0,  # 1:27
        "role_note": "Clear live drums; timing accuracy baseline",
    },
    {
        "recording_id": "dev02",
        "artist": "Josh Woodward",
        "title": "She Dreams in Blue",
        "album": "Not Quite Connected",
        "source_url": "https://www.joshwoodward.com/song/SheDreamsinBlue",
        "file_url": "https://www.joshwoodward.com/mp3/NotQuiteConnected/JoshWoodward-NQC-03-SheDreamsInBlue.mp3",
        "file_name": "JoshWoodward-NQC-03-SheDreamsInBlue.mp3",
        "licence": "CC BY 4.0",
        "licence_url": "https://creativecommons.org/licenses/by/4.0/",
        "licence_evidence": "Song page, License section: 'This work is licensed under a Creative Commons Attribution 4.0 License', linking to by/4.0",
        "start_s": 214.0,  # 3:34
        "role_note": "Acoustic, vocal-led, no drums by tags; soft attacks and strums",
    },
    {
        "recording_id": "dev03",
        "artist": "Catharsy",
        "title": "Drift",
        "album": "Apertures",
        "source_url": "https://freemusicarchive.org/music/Catharsy/Apertures/Catharsy_-_Apertures__-_04_Drift/",
        "file_url": "https://files.freemusicarchive.org/storage-freemusicarchive-org/music/Music_Manumit/Catharsy/Apertures/Catharsy_-_04_-_Drift.mp3",
        "file_name": "Catharsy_-_04_-_Drift.mp3",
        "licence": "CC BY-NC-SA 4.0",
        "licence_url": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
        "licence_evidence": "Track page: 'Drift by Catharsy is licensed under a Attribution-NonCommercial-ShareAlike License', linking to by-nc-sa/4.0",
        "start_s": 98.0,  # 1:38
        "role_note": "Dense, sustained texture over drums; masked onsets",
    },
    {
        "recording_id": "dev04",
        "artist": "The Freak Fandango Orchestra",
        "title": "No means no",
        "album": "Tales Of A Dead Fish",
        "source_url": "https://freemusicarchive.org/music/The_Freak_Fandango_Orchestra/Tales_Of_A_Dead_Fish/No_means_no/",
        "file_url": "https://files.freemusicarchive.org/storage-freemusicarchive-org/music/WFMU/The_Freak_Fandango_Orchestra/Tales_Of_A_Dead_Fish/The_Freak_Fandango_Orchestra_-_04_-_No_means_no.mp3",
        "file_name": "The_Freak_Fandango_Orchestra_-_04_-_No_means_no.mp3",
        "licence": "CC BY-SA 3.0",
        "licence_url": "https://creativecommons.org/licenses/by-sa/3.0/",
        "licence_evidence": "FMA track page: 'No means no by The Freak Fandango Orchestra is licensed under a Attribution-ShareAlike 3.0 International License', linking to by-sa/3.0 (Unported; there is no 3.0 International). Internet Archive listing not used",
        "start_s": 30.0,  # 0:30
        "role_note": "Fast, busy subdivisions; merging limit",
    },
]
DURATION_S = 20.0

COLUMNS = [
    "recording_id", "role", "artist", "title", "album", "source_url", "file_url",
    "licence", "licence_url", "licence_evidence", "licence_checked_on",
    "credit_line", "file_name", "original_format", "original_subtype",
    "original_sample_rate", "original_channels", "duration_s", "sha256",
    "mp3_encoder_delay", "excerpt_start_s", "excerpt_end_s", "notes",
]


def credit_line(rec: dict) -> str:
    return (
        f"\"{rec['title']}\" by {rec['artist']}, {rec['source_url']}. "
        f"Licensed under {rec['licence']} ({rec['licence_url']}). "
        f"Used locally as a 20-second development excerpt for analysis only."
    )


def plot(rec: dict, clip, strength, onsets, path: Path) -> None:
    seg = clip.segment
    t_wave = seg.start_s + np.arange(len(seg.samples)) / seg.sample_rate
    fig, (ax_w, ax_c) = plt.subplots(2, 1, figsize=(14, 6.5), sharex=True)

    for ax in (ax_w, ax_c):
        ax.axvspan(t_wave[0], seg.excerpt_start_s, color="0.9", lw=0)
        ax.axvspan(seg.excerpt_end_s, t_wave[-1], color="0.9", lw=0)
        ax.vlines(onsets.times_s, 0, 1, transform=ax.get_xaxis_transform(),
                  color="#c0392b", lw=0.6, alpha=0.6)

    ax_w.plot(t_wave, seg.samples, color="#34495e", lw=0.3)
    ax_w.set_ylabel("Amplitude (mono)")
    ax_w.set_title(
        f"{rec['recording_id']}: {rec['artist']}, \"{rec['title']}\"  "
        f"({len(onsets.times_s)} onsets, default settings, post_max "
        f"{1000 * strength.settings.post_max_s:.0f} ms; grey = extra audio "
        f"outside the excerpt, red = detected onsets)", fontsize=10)

    ax_c.plot(strength.times_s, strength.values, color="#2c3e50", lw=0.7)
    ax_c.plot(onsets.times_s, onsets.strengths, "o", ms=2.5, color="#c0392b")
    ax_c.set_ylabel("Onset strength\n(mean rise, dB per mel band)")
    ax_c.set_xlabel("Time in the decoded file (s)")
    ax_c.set_xlim(t_wave[0], t_wave[-1])
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    settings = OnsetSettings()  # defaults, unchanged
    only = set(sys.argv[1:])
    rows = []
    for rec in RECORDINGS:
        if only and rec["recording_id"] not in only:
            continue
        audio = AUDIO_DIR / rec["file_name"]
        clip = load_clip(audio, start_s=rec["start_s"], duration_s=DURATION_S)
        strength = onset_strength(clip, settings)
        onsets = detect_onsets(strength)
        meta = clip.metadata()
        src = clip.source

        png = OUT_DIR / f"{rec['recording_id']}_onsets.png"
        js = OUT_DIR / f"{rec['recording_id']}_onsets.json"
        for p in (png, js):
            if p.exists():
                raise SystemExit(f"{p} exists; not overwriting")
        plot(rec, clip, strength, onsets, png)
        js.write_text(json.dumps(
            {"recording_id": rec["recording_id"], "clip": meta,
             "onsets": onsets.metadata()}, indent=2))

        rows.append({
            "recording_id": rec["recording_id"], "role": "development",
            **{k: rec[k] for k in ("artist", "title", "album", "source_url",
                                   "file_url", "licence", "licence_url",
                                   "licence_evidence")},
            "licence_checked_on": CHECKED_ON,
            "credit_line": credit_line(rec),
            "file_name": rec["file_name"],
            "original_format": src.format, "original_subtype": src.subtype,
            "original_sample_rate": src.sample_rate,
            "original_channels": src.channels,
            "duration_s": f"{src.duration_s:.3f}", "sha256": src.sha256,
            "mp3_encoder_delay": src.mp3_encoder_delay,
            "excerpt_start_s": rec["start_s"],
            "excerpt_end_s": rec["start_s"] + DURATION_S,
            "notes": rec["role_note"],
        })
        print(f"{rec['recording_id']}: {len(onsets.times_s)} onsets "
              f"({len(onsets.times_s) / DURATION_S:.2f}/s); "
              f"curve {onsets.curve_min:.3f}-{onsets.curve_max:.3f} dB/band; "
              f"warnings: {list(clip.warnings) + list(onsets.warnings)}")

    if METADATA.exists():
        print(f"{METADATA} exists; not overwriting")
    else:
        with METADATA.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        print(f"wrote {METADATA}")


if __name__ == "__main__":
    main()
