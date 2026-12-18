# Data

Audio never goes into Git. Metadata and compact features are kept separately.

| Folder | Contents | In Git? |
|---|---|---|
| `audio/` | Recordings, clips and generated test sounds | **Never** |
| `private/` | Consent forms, anything identifying a participant, and saved licence pages | **Never** |
| `metadata/` | `candidates.csv`, `excerpts.csv` and `pairs.csv`: facts about the songs, never audio | Yes |
| `annotations/` | Hand-marked onsets and beats | Yes |
| `features/` | Compact extracted features | Yes |
| `ratings/` | Anonymous listening-study ratings | Only if consent covers it |

Folders are created when first needed. Do not commit detailed spectrograms:
they can be used to rebuild an approximation of the audio.

Share features as **CSV or JSON**. Archives (`.zip` and similar) and saved arrays
(`.npy`, `.npz`, `.pkl`) are ignored everywhere, because they can contain songs or
raw waveforms.

## Columns in `metadata/candidates.csv`

One row per song considered, including rejected ones. The steps are in
[dataset_selection.md](../docs/dataset_selection.md). The file currently contains
only its header row.

| Column | Meaning |
|---|---|
| `candidate_id`, `title`, `artist`, `source_url` | Identify the song |
| `licence`, `licence_url`, `licence_checked_on` | The licence and version on the song's own page, and the date checked |
| `third_party_rights` | Any cover, sample or guest performer, or `none found` |
| `study_use`, `study_use_reason` | Whether the participant study is covered: `yes`, `no` or `unclear`, and why |
| `credit_line` | Exact credit to give |
| `performance` | `live`, `mixed`, `programmed` or `unknown` |
| `genre`, `instruments`, `vocals` | For checking variety |
| `bpm_tapped`, `bpm_alternative`, `bpm_uncertain` | Tempo by tapping, any half or double value, and `yes` or `no` |
| `bpm_published` | Filled in only after tapping |
| `rhythm_description` | What the researcher hears, in their own words |
| `section_a_start_s`, `section_b_start_s` | Start of each steady 20-second section |
| `already_known` | Whether the researcher knew the song before |
| `decision`, `decision_reason` | `keep`, `maybe` or `drop`, and why |

## Planned columns for `metadata/excerpts.csv`

| Column | Meaning |
|---|---|
| `excerpt_id` | Short ID, e.g. `s01a` (recording s01, clip A) |
| `role` | `development` or `evaluation`, never both |
| `artist`, `title` | Identify the recording |
| `source_url`, `licence`, `study_use`, `credit_line` | Copied from `candidates.csv`. `study_use` must be `yes` for evaluation songs |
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
