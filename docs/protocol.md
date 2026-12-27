# Research protocol

**Version 1.3 (28 December 2026).** Version 1.0 was approved at the end of
Day 1. Version 1.1 changed where recordings come from. Version 1.2 allows up to
4 development recordings instead of 3 (section 3). Version 1.3 records how tempo
feeds the features and simplifies the listener analysis to descriptive reporting
(section 10). The questions and hypotheses are unchanged.

**Status.** Four development recordings have been analysed. No evaluation song
has been chosen or analysed. Onset detection and tempo estimation are frozen
([tempo_freeze.md](tempo_freeze.md)). Feature and similarity settings are not
frozen yet. Any change after freezing goes in section 10. Items marked
**[decide]** are open.

## 1. Questions

**Central question:** Which mathematical representations of musical rhythm best
correspond to human judgements of rhythmic similarity?

It is answered in two parts.

**Q1, computational:** How do the choice of rhythmic features, representation
and similarity measure change which musical excerpts are judged similar, and why?

**Q2, perceptual:** Which of those representations correspond most closely to
listeners' ratings?

Both are planned core parts. Q1 is designed to stand alone if the listening study
for Q2 cannot go ahead. In that case, no claim is made about perception.

## 2. Terms

| Term | Meaning here |
|---|---|
| Onset | A moment where the sound's spectrum suddenly increases. It may be a drum, a syllable, a chord change or a detection error. |
| Beat | A regular pulse a listener might tap. It is inferred, and can fall on silence. |
| IOI | Inter-onset interval: the time between consecutive *detected* onsets. |
| Algorithmic similarity | A number produced by a chosen method. |
| Perceived similarity | What a listener reports. Never inferred from the number above. |

## 3. Recordings

- **12 evaluation songs**, giving 12 x 11 / 2 = **66 pairs**. They are not
  analysed until settings are frozen. Quality and diversity come first.
- **Up to 4 additional development songs**, kept separate from the evaluation
  songs throughout. They are used for development and manual validation: to test
  the feature-extraction pipeline, to check detections by ear against the
  audio, and to practise the analysis. They are never part of the 12-song
  evaluation dataset, the 66 pairs or the listening study.
- Development songs may be used to fix errors and to choose settings by **how
  accurately onsets and tempo are detected**, checked by hand. They must not be
  used to choose settings because the similarity results look favourable.
- If suitable development songs are impractical to find, the project continues
  with the 12 evaluation songs. Settings are then chosen on synthetic audio and
  library defaults, fixed before the evaluation songs are analysed, and the lack
  of a check on separate real music is reported as a limitation.
- From each recording, take **two 20-second clips** from sections that sound
  rhythmically alike. Clip A is used for the main comparisons and the listening
  study, and clip B only for the same-track check.
- Twenty seconds is the initial length. Listeners and algorithms must judge *the
  same audio*, so if it changes, it changes for both, before settings are frozen.

A recording is suitable if:

- it is **openly licensed**, and its own licence has been checked on its source
  page;
- its use in the participant study has been checked **separately** (section 11);
- it is a full musical mix, not a drum loop, isolated beat or sound effect;
- it contains genuine musical performance. Tracks that mix live playing with
  programmed instruments are accepted, live recordings are preferred, and fully
  programmed tracks are left out. Each is recorded as *live*, *mixed*,
  *programmed* or *unknown*, with the evidence. An *unknown* track is used only if
  no better option is found, and is reported as unknown;
- it has a reasonably steady tempo in the clips;
- it adds variety in rhythmic organisation, tempo, genre or instrumentation.

The researcher chooses the songs by listening. A published BPM or genre label can
suggest what to listen to, but is never the only reason to choose a song. The
steps are in [dataset_selection.md](dataset_selection.md).

**[decide]** If many songs come from one artist or catalogue, shared production
could make them seem alike. The proposal is no more than 6 of the 12 from one
artist.

The set should include tracks with similar tempos but different rhythms, and
tracks that feel related at different tempos. H1 cannot be tested without both
kinds. Genre and tempo should not always change together, or their effects
cannot be told apart.

**Before computing any similarity score**, fix the clip times and classify every
evaluation pair as described below. Recordings may be replaced for quality
reasons before that point, but never because of their scores.

### Classifying pairs

**Rhythmic organisation, by ear.** Label each pair *alike*, *different* or
*unsure*, by listening for specific things: how patterns repeat, how sounds are
spaced, and where the accents fall. Write a brief rationale for every label, and
note any shared genre or instruments that might have influenced it.

**Tempo, by tapping.** Estimate each song's BPM by tapping along, not with
software. The relative tempo difference is:

    |BPM1 - BPM2| / ((BPM1 + BPM2) / 2) x 100

| Difference | Class |
|---|---|
| 8% or less | Close |
| More than 8% and less than 25% | Neither |
| 25% or more | Far |

| Example | Difference | Class |
|---|---|---|
| 100 and 108 BPM | 7.7% | Close |
| 100 and 115 BPM | 14.0% | Neither |
| 100 and 125 BPM | 22.2% | Neither |
| 100 and 130 BPM | 26.1% | Far |

Dividing by the average makes the order of the songs irrelevant. It also means
that "far" requires one song to be about 29% faster than the other, not 25%.
Use unrounded values, and apply the same rule to every pair.

**Uncertain tempos.** One listener may tap at 80 BPM and another at 160 for the
same song. Record the estimate that feels most natural, any plausible half or
double value, and whether the estimate is uncertain. If the alternative would
change a pair's class, mark the pair *tempo uncertain*. It is then neither close
nor far, but can still be one of the "other varied pairs".

These categories are **one musician's judgements, used for sampling. They are
not objective ground truth.**

## 4. Features

All four start from the **onset-strength curve** (spectral flux): at each
moment, how much the spectrum has increased, averaged over frequency.

| Feature | Definition | Main weakness |
|---|---|---|
| Tempo | log2(BPM) | Half-time and double-time errors |
| Periodicity | Autocorrelation of the onset-strength curve | Ignores where a pattern starts and its direction in time |
| Density | Onsets per second, and its variation between windows | Depends on the detection threshold |
| IOI distribution | The gaps between detected onsets, mainly as *shape*: each gap divided by the clip's mean gap | Ignores order; one missed onset merges two gaps |

Energy patterns are left out: onset strength already responds to energy
changes, and loudness is not the same as musical accent.

## 5. Do density and IOIs tell us different things?

Only partly. For N+1 onsets filling a clip, the mean IOI is about 1 / density.
**Using both density and mean IOI would count one fact twice.**

Measuring IOIs in beats does not remove the link. It brings in tempo:

    mean IOI in beats  ≈  (BPM / 60) / density

Any two of tempo, density and mean beat-normalised IOI almost fix the third.

What density cannot see is the **shape** of the distribution:

| Rhythm | Density | Mean IOI | IOIs divided by their mean |
|---|---|---|---|
| 0.5, 0.5, 0.5, 0.5 s | about 2/s | 0.5 s | 1, 1, 1, 1 |
| 0.25, 0.75, 0.25, 0.75 s | about 2/s | 0.5 s | 0.5, 1.5, 0.5, 1.5 |

Equal density, different shape (Wasserstein distance 0.5 between the last
column's distributions). So the plan is:

- **Density** represents *how many* events there are.
- **IOI shape**, each IOI divided by the clip's own mean IOI, represents *how
  unevenly* they are spaced. It needs no tempo estimate, so a half- or
  double-time error cannot affect it.

**Decided (17 December 2026):** IOI shape is used in the main comparison. IOIs
in seconds belong to the absolute-tempo set (section 6), and IOIs in beats are a
secondary check only.

The cost of this choice: dividing by the mean removes how long the gaps are, so
shape alone cannot tell a busy clip from a sparse one. Density carries that.
Shape is also still affected by missed or false onsets.

We then test whether the features really differ on our recordings:

1. Correlate the pairwise distances from density, mean IOI and IOI shape.
   Density and mean IOI should agree closely, as a check on the code.
2. Remove one feature at a time and see whether the rankings change.
3. If density and IOI shape still give nearly the same ranking, report them as
   one family rather than two pieces of evidence.

Shared detection errors can also make them agree, because both use the same
detected onsets.

## 6. With and without tempo

Removing the tempo column is **not** enough, because other features contain
tempo. The same rhythm played faster has more onsets per second. So there are
two parallel sets:

| | Absolute-tempo set | Tempo-independent set |
|---|---|---|
| Tempo | log2(BPM) | left out |
| Density | onsets per second | onsets per beat |
| Periodicity | delay in seconds | delay in beats |
| IOIs | seconds | divided by their mean |

Example: 4 onsets/s at 120 BPM and 2.67 onsets/s at 80 BPM are both 2 onsets
per beat.

"Per beat" values depend on the tempo estimate. Which tempo is used, and what
happens when the estimate is ambiguous or missing, is fixed in section 10
(28 December 2026). Every tempo is therefore checked
by tapping, and the tempo-independent scores are recomputed at half and double
tempo to see whether the conclusions hold.

The pairs whose ranking changes most between the two sets are examined by
listening. A pair ranked closer without tempo is a **difference between
methods**, not evidence that the tempo-independent method is right.

## 7. Representations and measures

| Representation | Measure | Known trap |
|---|---|---|
| Summary vector | Euclidean, raw and standardised | Raw: the largest unit dominates |
| Summary vector | Cosine, raw and standardised | Ignores magnitude; raw vectors all look alike |
| Periodicity curve | Cosine after subtracting the mean | Sensitive to tempo differences |
| IOI distribution | Wasserstein distance | Ignores order |

The summary vector holds tempo (absolute set only), density, density variation
and periodicity strength. Weights start equal and are then varied to test
stability. They are not learned, because there is too little data.

## 8. Analysis

1. Rank all evaluation pairs under each method.
2. Compare the rankings with Spearman correlation and nearest neighbours.
   Pairs share recordings, so they are not independent: correlations are
   descriptive, without ordinary p-values.
3. Find the pairs the methods disagree on most, and trace the cause to a
   feature, the scaling, the measure or a detection error.
4. Test H2 and H3 (section 9), then compare with listeners (section 11).

**Sanity checks, not evidence about perception**

- *Known answers:* features are tested on synthetic audio.
- *Same track:* clips A and B are compared. A large distance prompts a closer
  look and is not automatically a failure, since sections of one song can
  differ. Different songs may also be genuinely closer. This check is not used
  to choose a "best" method.
- *Speed change:* a time-stretched clip should stay close under the
  tempo-independent set. Stretching can blur sharp sounds, so synthetic audio is
  tested too.

**Settings are frozen** before the evaluation recordings are analysed.

## 9. Hypotheses

The predictions are the researcher's own, written on 17 December 2026 before any
recording was chosen. "How we test it" turns each into a rule fixed in advance.

### H1: Tempo and rhythmic structure

> I predict that excerpts with similar patterns of repetition and relative
> accent placement will be identified as rhythmically similar even when their
> tempos differ substantially, because I think the organisation of rhythmic
> events matters more than their absolute speed. I'd be wrong if excerpts at
> different tempos consistently receive lower similarity scores despite having
> comparable relative rhythmic structures.

**Issues**

- *Identified by whom?* A tempo-independent method ignores tempo by design, so
  its agreement would prove nothing. The real test is the **listeners' ratings**.
- *Who says two structures are comparable?* If our own features decide, the
  argument is circular. Pairs are labelled by ear before any scores exist,
  ideally by a second musician too, working independently.
- *Accent placement is not measured.* None of the four features identifies
  accents. H1 is tested for repetition and spacing. The by-ear labels may
  consider accents, but the algorithms' results cannot support that part.

**How we test it.** Each pair falls into one of four groups:

| | Close tempo | Far tempo |
|---|---|---|
| **Structure alike** | A | B |
| **Structure different** | C | D |

- *Main comparison, B against C.* If organisation matters more than speed, B
  should be rated higher than C. H1 fails if B is rated the same or lower.
  *Since version 1.3, this comparison is reported descriptively, without a
  significance test (section 10, 28 December 2026).*
- *Cost of tempo, A against B.* If A is rated higher, tempo still matters even
  when structure is alike.
- Close means a relative tempo difference of 8% or less, and far means 25% or
  more (section 3). Pairs in between, labelled *unsure* or marked *tempo
  uncertain* are left out of this test. Section 11 sets how many pairs of each
  kind are rated.
- *What this can show.* The same musical ear that defines "alike" is related to
  what listeners are asked to rate. If B beats C, then listeners heard the
  likeness that one musician heard, despite the tempo difference. It does not
  prove that the two structures are objectively the same.
- *For the algorithms:* does the tempo-independent periodicity curve match the
  ratings better than the same curve in seconds?

### H2: Feature scaling and similarity rankings

> I predict that standardisation will change the closest-match rankings for a
> substantial proportion of songs, because it will alter the relative influence
> of tempo, density and periodicity in the distance calculation. I am uncertain
> which feature will become most influential, and want to investigate that
> through the results. I'd be wrong if most songs retain the same closest match
> before and after standardisation.

**Issues**

- *"Substantial" needs a number.* "Wrong if most songs keep their match" implies
  a line at one half.
- *Influence needs care.* After standardisation, every feature contributes
  **exactly the same average squared distance**, because each then has the same
  variance. Measuring influence that way would always give a tie.

**How we test it.** Compute each evaluation recording's closest match using Euclidean
distance on the absolute-tempo summary vector, raw and then standardised.

- Supported if **at least half** of the recordings change closest match.
  Otherwise not supported.
- Report how near the second-closest match was. A swap between near-ties means
  little.
- Measure influence by **leaving out one feature at a time** and counting how
  many closest matches change.

### H3: Density and IOI variation

> I predict that rhythmic density and IOI variation will not have a consistent
> relationship across all musical excerpts, because increased activity can come
> from either regular subdivisions or irregular clusters of notes. I'd be wrong
> if the dataset shows a consistent relationship between density and IOI
> variation.

**Issues**

- *It predicts an absence, which a small sample cannot prove.* With 12
  recordings, an observed correlation of 0 is compatible with true values from
  roughly -0.57 to 0.57.
- *Detection can create a false link.* Detectors merge sounds that are very
  close together, which limits how irregular a busy clip can appear.

**How we test it.** IOI variation is the standard deviation of the IOIs divided
by their mean, which is the spread of the IOI shape. Equal gaps give 0, and
alternating 0.25 and 0.75 s gives 0.5.

- *Relationship:* Spearman correlation between density and IOI variation. It
  counts as **consistent** (H3 wrong) if its size is at least 0.6 and the
  direction holds when any one recording is removed.
- *Reason:* the explanation predicts that busy songs come in both kinds. Among
  the busier half, look for recordings both above and below the median IOI
  variation, and confirm them by listening.
- If no consistent relationship appears, report "none detected in this dataset",
  not "there is none".

## 10. Changes after freezing

Record the date, the change, the reason, and whether any results had already
been seen.

### 28 December 2026: tempo decisions and descriptive listener analysis

Recorded at the onset and tempo freeze ([tempo_freeze.md](tempo_freeze.md)).
**Results already seen:** tempo estimates for the four development recordings,
and their comparison with the researcher's tapped tempos. No evaluation song had
been chosen or analysed, and no similarity score had been computed for any
recording.

**Tempo**

1. **Source.** Features use the frozen estimator's main tempo only: log2(BPM),
   density per beat, periodicity in beats, IOIs in beats and the tempo-alone
   baseline. Tapped tempos are never feature inputs. *Reason:* the
   representations stay fully computational, so octave errors are part of what
   is tested, and they are reported.
2. **Ambiguous or missing estimates.** If the estimate is *ambiguous*, its main
   tempo is used and the alternatives are recorded. If there is *no tempo*, that
   song's tempo-dependent features are left blank. Its other features are
   computed as normal, and it stays in the 66 pairs and the listening study. The
   beats-against-seconds comparison uses only pairs where both values exist, and
   reports how many pairs were left out. *Reason:* no song is excluded or chosen
   because of how the method being evaluated behaves.
3. **Tapped tempos are kept separate.** They are used only to classify pairs
   (section 3), to form H1's groups, and in one table comparing them with the
   estimates. The 20 listening pairs are still chosen by tapped tempo, so the
   listener results describe those pairs, not all 66 or music in general.
4. **Freeze.** Onset detection and tempo estimation are fixed as recorded in
   [tempo_freeze.md](tempo_freeze.md) before any evaluation song is analysed.

**Listener analysis** (replaces the decision rules in section 11; the study
design is unchanged)

5. **Main comparison.** Report the Spearman correlation of each periodicity
   curve, in beats and in seconds, with the average ratings, and the difference
   between them. Recompute the difference leaving out each song in turn, with
   all its pairs. If its sign changes for any song, the result is "no clear
   difference". This is a description, not a significance test.
6. **H1, groups B and C.** Show all 12 pair averages, labelled with their songs,
   and the average of each group. The comparison is described, without a
   significance test.
7. **Everything else** is labelled exploratory. No method is called "best", and
   no correction for multiple comparisons is applied.

*Reason for 5 to 7:* with 20 selected pairs that share songs, formal tests
would assume more independence than the design provides. This is an exploratory
study, so its results are reported descriptively.

## 11. Listening study

This study is **exploratory**. It asks how 12 listeners judge 20 pairs, and its
results cannot be generalised to all music or all listeners.

### Design at a glance

| | |
|---|---|
| Pairs rated | 20 of the 66 |
| Participants | 12 |
| Pairs per participant | 10 |
| Ratings per pair | exactly 6, from different people |
| Total ratings | 12 x 10 = 20 x 6 = **120** |

### Selecting the 20 pairs

Selection happens **before any feature or similarity score is computed for the
evaluation songs**. It uses only the by-ear labels and tapped tempos from
section 3.

| Kind of pair | Number | Purpose |
|---|---|---|
| Similar rhythm, far tempo (group B) | 6 | Tests H1 |
| Different rhythm, close tempo (group C) | 6 | Tests H1 |
| Other varied pairs | 8, including at least 3 alike and close (group A) | Covers the rest of the range |

Even numbers let each kind be shared equally between participants.

1. Classify all 66 pairs, with a rationale for each, and sort them into these
   kinds.
2. Draw pairs **at random** within each kind, using a recorded random seed.
3. Redraw until every song appears in **3 or 4** pairs. Twenty pairs have 40
   places, so 8 songs appear three times and 4 songs appear four times.
4. Save the list, the categories, the rationales and the seed before computing
   any scores.

If a kind has too few pairs, take all of them, fill the gap from "other", and
record it. Do not relabel pairs to fill a quota. Pairs are never chosen or
replaced because of computational results.

### Assigning pairs to participants

Participants are grouped in twos. For each two, the 20 pairs are split at
random: one person gets 10, the other gets the remaining 10. Six different
splits give every pair exactly 6 ratings.

Each half contains 3 pairs from group B, 3 from group C and 4 others, and no song
appears more than 3 times for one person. A trial run confirmed that this can be
done. Each person hears their 10 pairs in a **different random order**, and which
clip plays first is also random.

If someone withdraws or is excluded, a new participant takes **the same list**,
so that each pair keeps exactly 6 ratings.

### The session

Each person rates their 10 pairs. At about 47 seconds each (20 s, pause, 20 s,
answer), this is about 8 minutes of listening, or 12 to 15 minutes in total.

There are **no practice trials** and no separate practice songs. Everyone reads
the same written instructions and can ask questions before starting, but hears no
example pair.

**Written instructions**

> *You will hear 10 pairs of short musical excerpts. After each pair, please rate
> how similar their **rhythms** are.*
>
> *By rhythm, we mean the timing and spacing of sounds in the music. Please focus
> on this, and not on melody, lyrics, instruments, genre or how much you like the
> music.*
>
> *Use any whole number from 1 to 7:*
>
> | 1 | 4 | 7 |
> |---|---|---|
> | Not at all rhythmically similar | Moderately similar | Extremely rhythmically similar |
>
> *There are no right or wrong answers. Please answer on your own. If anything is
> unclear, ask before we begin.*

The definition of rhythm is deliberately broad. Mentioning patterns, repetition,
accents or speed would hint at what to listen for, and could produce H1's result
artificially.

- Clarification questions are answered **before** the first pair. Repeat or
  rephrase the instructions without adding examples, and note any question asked.
- Do not reveal the tempo hypothesis or tell people to ignore tempo. If asked
  whether speed counts, say: "Judge the rhythm in whatever way feels natural to
  you."
- Participants answer independently, without discussing it or seeing others'
  answers.
- Clips are matched in loudness, with short fades, and played on headphones.
- Afterwards, ask about musical training and which songs were familiar.
- The researcher does not take part.

**Exclusions, fixed now:** unfinished sessions, or the same answer for all 10
pairs. Report how many were excluded and replaced.

### Summarising the ratings

- **Main result:** each pair's human score is the **average of its 6 ratings**.
  Every headline comparison uses this score. Report the spread too.
- **Secondary analysis, reported separately:** people hear different pairs, so a
  generous rater lifts only some averages. Subtract each person's own average
  first, and say whether the conclusions change. This never replaces the main
  result.

### How consistently do participants agree?

Divide the six twos into three and three. Each group then has exactly 3 ratings
of every pair. Correlate the two groups' averages, and repeat for all 10 possible
divisions. Average these, then correct for the smaller groups with `2r / (1 + r)`:
for example, r = 0.6 becomes 0.75.

If listeners disagree with each other, no algorithm can match them well, so this
is reported **before** any comparison.

### Comparing algorithms with listeners

*Since version 1.3, the main comparison and H1 are reported descriptively, and
all other comparisons are exploratory (section 10, 28 December 2026).*

1. For each method, take its similarity scores **for the same 20 pairs** and rank
   them. Reverse the order for distances, where small means similar.
2. Compute the **Spearman rank correlation** with the average ratings. It
   compares order only, so it needs no equal steps on the 1 to 7 scale and no
   shared units. Tied values receive their average rank.
3. **Main comparison, fixed now:** the periodicity curve in beats against the
   same curve in seconds. Only tempo treatment differs, so it matches H1. All
   other method comparisons are exploratory.
4. *Chance:* shuffle the song labels many times and see how often a correlation
   this large appears (a Mantel-style test). This respects the fact that pairs
   share songs.
5. *Stability:* leave out one song at a time. If the better method changes, say
   the result is unclear.
6. **Baseline:** tempo alone. A method that does no better than tempo has not
   shown that its extra detail helps.
7. Examine the largest disagreements by listening.

For H1, compare the average ratings of groups B and C, and show every pair rather
than only the averages.

### What 20 pairs can and cannot show

- An observed correlation of 0.5 has a rough 95% range of **0.07 to 0.77**.
- Even with no real relationship, chance alone gives values up to about 0.45 in
  size 19 times out of 20.
- Both figures assume independent pairs. These pairs share songs, so the true
  uncertainty is probably larger.
- In a simulation with invented data, this design identified the better of two
  measures in 78% of runs. Small differences between methods are therefore not
  evidence that one is better.
- The pairs were chosen to include contrasts, so the correlations describe this
  set, not all 66 pairs or music in general.
- H1 rests on 6 pairs against 6, so one unusual pair can change the outcome.
- **There are no practice trials, so first ratings may be less reliable.** People
  may still be learning the task and settling on how to use the scale. Each
  person's random order spreads this effect across pairs, but does not remove it:
  12 of the 120 ratings are someone's first.
- **Ratings may reflect more than rhythm.** Timbre, melody, genre and production
  can influence people even when they are asked to focus on rhythm. Timbre is
  not measured, so this cannot be ruled out. It matters most if pairs labelled
  *alike* also tend to share a genre.

### Before recruiting anyone

This is an independent personal project, so the researcher is responsible for
checking each of these:

**Participants**

- [ ] A short written consent form is ready
- [ ] A parent or guardian also consents for anyone under 18
- [ ] Everyone knows that taking part is voluntary
- [ ] If the study may later be submitted somewhere with ethics rules, those rules
      have been checked *before* data collection

**Recordings**

- [ ] Each recording's licence has been checked on its own source page
- [ ] Use in the participant study has been checked separately and recorded as
      *yes*. Recordings marked *no* or *unclear* are not played
- [ ] The credit line for each recording is ready

**Consent.** Explain the task, its length, what is stored and what may be
published. People can refuse, or stop at any time, without giving a reason.

**Anonymity.** Each person gets a random code, and no name is stored with the
ratings. Consent forms stay in `data/private/` or on paper, never linked to
codes. Participants keep their code, so they can ask for their data to be removed
until analysis begins. With only 12 people, publish musical training in broad
bands only.

**Copyright.** Two questions are kept apart for every recording:

1. *What is its licence?* This is a fact recorded from the source page.
2. *Does that licence, or separate permission, cover this study?* The study
   copies the track, cuts 20-second clips, matches loudness, adds fades, and plays
   the clips to participants.

Giving credit is a condition of most open licences. **It does not grant
permission by itself.** The checks are listed in
[dataset_selection.md](dataset_selection.md).

Credits are shown after the session, so that names and titles do not influence
ratings. Sessions are in person on one device. Clips are not sent out, hosted or
uploaded to GitHub, even where a licence would allow it.

### If things do not go to plan

| Situation | What we do |
|---|---|
| Fewer than 12 people | Stop at an even number, so every pair still has equal ratings: 10 people give 5 each, 8 give 4. Report the change |
| Fewer than 8 people | Describe the ratings only, without comparing methods |
| Some songs cannot be played | Replace them before pairs are selected |
| The study cannot go ahead | Report Q1, H2 and H3. H1's listener test is marked untested |

## 12. Limits

- Results describe these recordings, not music in general.
- Only rhythmic features are measured. Timbre, melody, genre and production are
  outside the computational scope, but may influence listeners.
- Pair categories come from one musician's ear and tapped tempos.
- Features come from full mixes and cannot be assigned to an instrument.
- Metre, downbeats and grouping are not estimated.
- Listeners have no practice trials, so early ratings may include a learning
  effect.
- Listeners will be a convenience sample, probably of similar age and background.
- A steady-tempo requirement excludes some kinds of music.

## 13. Optional future extension

Commercial songs the researcher knows well could later be analysed as separate
**computational case studies**, if time permits. They are not a deliverable. They
would not join the 12 songs, the 66 pairs or the listening study, and their
results would be reported separately.
