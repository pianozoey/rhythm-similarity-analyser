# Choosing the dataset

How the 12 evaluation songs, and up to 4 development songs, are chosen. The
requirements are in the [protocol](protocol.md), section 3. **The researcher
makes every musical judgement by listening.** No song has been chosen yet.

Record every candidate in `data/metadata/candidates.csv`, including rejected
ones, so the choices can be explained later.

## Step 1: Gather candidates

Aim for about 20 to 25, because many will be dropped.

- **Sources:** Incompetech is a starting point, not a ready-made list. Free Music
  Archive, ccMixter and Jamendo also carry openly licensed music.
- **Look for** full-mix recordings with genuine performances, in varied genres
  and with varied instruments.
- **Leave out** drum loops, isolated beats, sound effects and AI-generated music.
- Use genre labels and published BPMs only to find things worth hearing.

## Step 2: Check the licence

Do this for **each recording**, on its own page. Different tracks on one site can
have different licences. Record the licence, its version, the link and the date,
and save a PDF or screenshot of the page in `data/private/`.

## Step 3: Check use in the participant study

This is a separate question from step 2. The study will copy a track, cut
20-second clips, match loudness, add fades, and play the clips to 12 people in
person.

| Licence | What to consider |
|---|---|
| **CC0 or public domain** | Fewest restrictions. Check that the *recording* is covered, not only the composition |
| **CC BY 4.0** | Preferred. Allows sharing, which its text defines to include public performance, and adapting, if its conditions are met |
| **CC BY-SA 4.0** | Similar. If an adapted version is shared, it must carry the same licence |
| **CC BY-NC 4.0** | Only uses "not primarily intended for or directed towards commercial advantage or monetary compensation". Mark *unclear* if that could ever be in doubt |
| **CC BY-ND 4.0** | Adapted versions may not be shared. Whether cutting, levelling and fading count as adapting is uncertain, so avoid these |
| **Older versions** | Versions 1.0 to 3.0 have different wording. Read that version |
| **"Royalty-free", "free download", site terms** | Not open licences by themselves. Read the terms, or ask the artist |

A licence covers only the rights held by the person who granted it. Look for
signs that somebody else's rights are involved: **cover versions, samples, or
guest performers**.

Record the answer as `yes`, `no` or `unclear`, with a short reason. **Only songs
marked `yes` can be evaluation songs.** To resolve an `unclear`, read the licence
again, or ask the rights holder in writing.

This is a careful reading of licences, not legal advice. The rules also depend on
the country where the sessions happen.

### Credit

For CC BY, record the title, artist, source link and licence link, and say what
was changed. For example:

> "Title" by Artist, source link. Licensed under CC BY 4.0 (link). Shortened to a
> 20-second excerpt, with loudness adjusted and fades added.

Credit is a **condition** of using the song, not a replacement for permission.

## Step 4: Listen

Do this before looking up the published BPM, so that it cannot influence you.

1. Is it a full mix with genuine performance? Record *live*, *mixed*,
   *programmed* or *unknown*. Live is preferred, mixed is accepted, and fully
   programmed is dropped. Use credits or the artist's notes where they exist,
   because good programmed instruments can be hard to tell apart by ear. Say in
   `decision_reason` what the label is based on.
2. **Tap the tempo.** Note any half or double alternative, and whether you are
   unsure.
3. **Describe the rhythm in your own words:** how patterns repeat, how sounds are
   spaced, and where the accents fall. Describe what you hear, not the genre.
4. Find two steady 20-second sections, A and B, that feel rhythmically alike.
5. Write down whether you already knew the song.
6. Decide *keep*, *maybe* or *drop*, with a reason.

Compare with the published BPM afterwards. A mismatch may mean half or double
time, or a wrong label. Your tapped tempo is the one used.

## Step 5: Check the mix

Choosing a set is not the same as choosing 12 good songs one by one. The set must
be able to supply these pairs:

| Kind of pair | Needed |
|---|---|
| Similar rhythm, far tempo | At least 6 |
| Different rhythm, close tempo | At least 6 |
| Similar rhythm, close tempo | At least 3 |

Similar rhythm at far tempos is the hardest to find. Three songs with related
rhythms, each about 29% or more faster than the last, give 3 such pairs. Aim for a
few spares, because one re-tapped tempo can remove a pair.

Also check that:

- songs with similar rhythms come from **different genres** where possible;
- fast, slow and middling tempos all appear in more than one genre;
- no single artist dominates.

If the set falls short, listen to more music. Do not change a rhythm description
or a tempo to fill a gap.

## Step 6: Finalise

1. Confirm the 12 evaluation songs and any development songs. Keep the two groups
   separate.
2. Copy the final details into `data/metadata/excerpts.csv`.
3. Keep audio in `data/audio/` only.
4. **Classify all 66 pairs afresh**, by ear, using section 3 of the protocol. The
   plans from step 5 are not labels, and a pair expected to be similar may turn
   out not to be.

Only then are the 20 listening pairs drawn. No features are extracted from the
evaluation songs before this is finished.
