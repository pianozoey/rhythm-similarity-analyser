# Annotations

## `detection_review.csv`

The researcher's listening verdicts on onsets detected in the development
recordings. Detections came from `BASELINE` (`post_max_s = 0`), the default at
the time; see `src/rhythm_similarity/onset_configs.py`. The regions were
flagged by inspecting the plots in `outputs/development/`. Each region was then
checked by ear in Sonic Visualiser.

This is a review of **flagged regions only**, not a full hand annotation. It
cannot give overall precision or recall, because unflagged regions were not
checked.

### Counting rule

An onset counts if it is a **rhythmically distinct new attack**, however faint:
a drum hit, a strum, a plucked note or a sung syllable. A sustained or
fluctuating sound with no new attack does not count. A strum counts as one
onset, however many detections it produces.

### Columns

| Column | Meaning |
|---|---|
| `recording_id` | As in `data/metadata/development_recordings.csv` |
| `region_start_s`, `region_end_s` | Region checked, in seconds from the start of the full file |
| `region_start_mmss`, `region_end_mmss` | The same, as minutes:seconds |
| `detections_in_region_s` | Detector onset times inside the region, separated by `;` |
| `n_detections` | How many there are |
| `attacks_heard` | Number of distinct attacks heard |
| `verdict` | The researcher's judgement |
| `valid_detection_s` | The detection the heard attack corresponds to, when known |
| `observation` | What was heard |
| `method`, `settings`, `reviewed_on` | How, with which detector settings, and when |
