# Data

Audio never goes into Git. Metadata and compact features are kept separately.

| Folder | Contents | In Git? |
|---|---|---|
| `audio/` | Recordings, clips and generated test sounds | **Never** |
| `private/` | Consent forms or anything identifying a participant | **Never** |
| `metadata/` | `excerpts.csv`: what each clip is and where it came from | Yes |
| `annotations/` | Hand-marked onsets and beats | Yes |
| `features/` | Compact extracted features | Yes |
| `ratings/` | Anonymous listening-study ratings | Only if consent covers it |

Folders are created when first needed. Do not commit detailed spectrograms:
they can be used to rebuild an approximation of the audio.

## Planned columns for `metadata/excerpts.csv`

| Column | Meaning |
|---|---|
| `excerpt_id` | Short ID, e.g. `s01a` (recording s01, clip A) |
| `role` | `development` or `evaluation`, never both |
| `artist`, `title` | Identify the recording |
| `source`, `licence` | Where it was lawfully obtained, and on what terms |
| `start_s`, `end_s` | Clip position in the original recording |
| `sha256` | Fingerprint of the source file, to confirm the same file is used |
| `bpm_tapped`, `bpm_alternative` | Tempo by tapping, and any plausible half or double value |
| `bpm_uncertain` | `yes` or `no` |
| `notes` | Reason for inclusion |

## Planned columns for `metadata/pairs.csv`

Evaluation songs only. Completed before any similarity score is computed.

| Column | Meaning |
|---|---|
| `pair_id`, `excerpt_1`, `excerpt_2` | Which clips are compared |
| `rhythm_label` | `alike`, `different` or `unsure`, judged by ear |
| `tempo_difference_pct` | Relative tempo difference, as defined in the protocol |
| `tempo_class` | `close`, `neither`, `far` or `uncertain` |
| `rationale` | Brief reason for the label, with any shared genre or instruments |
| `selected` | Whether it is one of the 20 listening pairs |
