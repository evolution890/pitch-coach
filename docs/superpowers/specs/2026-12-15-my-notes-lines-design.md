# My notes, rethought: line-by-line feedback + Sing it again — design

Date: 2026-12-15 · Status: draft for Justin's approval
Replaces the bubble view of `docs/superpowers/specs/2026-12-07-my-notes-practise-design.md` (§2). The Practise it! drill from that spec stays.

## Why

Justin (Dec 2026): "I don't find My notes very helpful. It only shows a weird wobbly note and plays a split second of recording with no real feedback or way to tell how to improve." He wants constructive insights: Piper (8) should find out **whether she was in pitch and sounded good, and if not, what she can do to fix it**.

What's wrong today (from the code):

- One bubble per held note, all alike: she can't tell which bubble was which part of her song.
- Tapping a bubble plays only that note's slice (`notesPlay`, often 0.3–1 s), so there is nothing to listen to.
- Marks (⭐ 〰️ ⬆ ⬇) say *what* but never *why* or *what to try*.
- "Wobbly" (`n.wob` > 18 cents RMS over the whole note after 0.1 s) also catches the slide into the next note and the sag at the end, so it flags notes Justin wouldn't call wobbly.

Success: after a take, Piper opens My notes, hears each line of her own singing, sees which notes were clean, gets one tip she understands for a line that wasn't, sings that line again after hearing it in tune, and hears her before and after.

## Decisions (Justin, 2026-12-15)

1. **Lines, not notes.** Her take is shown line by line (a phrase between breaths). ▶ plays the whole line in her voice. One plain sentence per line: praise if clean, else the one most useful tip.
2. **Feedback = in pitch / sounded good / clean notes.** "Clean" is split into **clean start** (lands right on it, no scoop or slide), **steady middle** (holds still, settles in the middle), **clean finish** (doesn't sag or fall off at the end). Tone (breathy vs clear) is **deferred** until checked on her real takes.
3. **Spotlight is judged against herself** (option A): she keeps singing anything; no song pick, no song guessing. **Showtime** takes get the same view, plus right-note feedback because the tune is known.
4. **Sing it again** (option A): hear her line → hear it in tune on the piano → 🦉 think it → sing → before/after side by side, cleaner notes turn to stars. Can't fail. The one-note **Practise it!** drill stays, offered when a line's tip is about one note.
5. **Build:** approach 1 — My notes becomes a "lines" page in the same card; Sing it again is a stage activity reusing Practise it!'s hear/think/sing steps. **Two PRs**: (1) lines page + clean checks + wobble re-tune, for Spotlight and Showtime; (2) Sing it again.

## Goals / non-goals / anti-goals

Goals: the lines page (both take kinds); the three clean checks; a re-tuned wobble check; Sing it again with before/after; grown-ups see the same per-line facts.

Non-goals: tone/breathiness; guessing what song she sang; right/wrong notes in Spotlight; new kinds of report-card tips (it stays one tip; only the wobble measure behind 🕯️ changes, see §2); saving Sing it again attempts as takes.

Anti-goals: it feels like a test or loops her on a line she can't get; numbers, cents or charts on her screens; every line marked as a problem (praise must be as loud as tips); anything that pushes her voice outside her saved range.

## Approaches considered

1. **Lines page in the card + Sing it again on the stage (chosen).** Builds on the most existing code (`analyze`, `karaScore`, the `#win` card, `pracHear`/`pracThink`/`pracSing`), keeps the look she knows, splits cleanly into two PRs.
2. **Lines on the report card itself.** No extra page, but a long take has many lines and the card must already fit six buttons without scrolling on the iPad.
3. **My notes as a stage replay** (the bird re-sings each line with the tip under it). Lovely, but the biggest build and overlaps Watch me.

## Design

### 1. Lines (`noteLines(r)`, cached on `r.an.lines` or on the karaoke score)

- **Spotlight:** held notes from `analyze` (≥0.3 s, as today's `notesList`). A new line starts where she paused: a gap of ≥0.35 s between one held note's end and the next one's start, or any run of ≥0.25 s without pitch. A line has at most 8 notes (a longer run is split at its biggest gap). Lines shorter than 2 notes are merged into the neighbour closer in time, unless the take has only one line.
- **Showtime:** lines are the song's phrases (`n.ph` in `ks.notes`), the same lines she saw as surtitles. Notes are the melody notes; per note: hit/missed from `karaScore`, and the clean checks below run on her pitch in that note's window.
- Each line: `{i, t0, t1, notes:[{i, t0, t1, k, start, mid, fin, lowhigh, clean}], verdict, tip}` where `t0`/`t1` include 0.15 s before the first note and 0.25 s after the last (so playback isn't clipped).

### 2. The three clean checks (per held note, Spotlight and Showtime)

Measured against her own grid in Spotlight (`q`, as `analyze` does now) and against the tune (with her usual offset `ks.shift` removed, as `ks.pitch` does now) in Showtime.

- **Clean start:** not `scoop` and not `hunt` (both exist today). Showtime: computed on the same rule from her pitch in the note's window (new; reuse the scoop/hunt code by factoring it into a helper).
- **Steady middle:** two parts. *Settled in the middle:* `|c| ≤ 25` (today's `offc`); else `lowhigh` = `low`/`high`. *Held still:* new **middle wobble** `wobM` = RMS of pitch around its own median over the note's middle only (skip the first 0.15 s and the last 0.2 s; needs ≥0.3 s left), with a slow trend removed (least-squares line), so slides in and out and a gentle drift don't count. Wobbly if `wobM` > 20 cents (re-tune; the builder checks the old wobbly test takes and the bird-test vibrato still read as intended and that an in-tune synthetic note with a 60-cent fall in its last 0.2 s is **not** wobbly).
- **Clean finish (new):** the last 0.25 s of the note (before the pitch stops or jumps to the next note) falls ≥ 35 cents below the note's centre `c` (a sag). Only judged on notes ≥ 0.4 s. Rising at the end is not counted (it's usually the slide to the next note). *Showtime only*, also a trail-off: her voicing stops ≥ 0.3 s before the tune's note ends while the note's middle was sung (the melody gives the note's real length; in Spotlight a note simply ends where her voice stops, so trail-off isn't judged there).
- **Clean** = all three pass. In Showtime a note must also be **hit** (`karaScore`) to count as clean. Notes outside her key (Spotlight, `out`) are drawn plain and never judged or tipped (as today).

**One wobble measure everywhere (PR 1):** `wobM` replaces `wob` as the per-note wobble in `practicePick`, `shakyN`, the take-level `an.wob` (mean of `wobM`, which drives the card's 🕯️ tip and 🕯️ steady row), the grown-ups' held-notes table, Wobble tile, compare table and Claude report. So the card can never call a note wobbly that My notes shows as a star. `take_test.py`, `practise_test.py` and karaoke tip checks are updated to match.

### 3. The lines page (kid screen, replaces the bubbles in `notesOpen`)

```
            🫧 My notes
   "Most of your notes were clean!"          ← one summary line
 ┌──────────────────────────────────────────────────────┐
 │ ▶   ⭐ ⭐ ⭐ ⭐          Clean and steady!               │
 │ ▶   ⭐ ⭐ ⭐ 🎈          Keep your air going to the end!  [🔁 Sing it again] │
 │ ▶   🐸 ⭐ ⭐            Land right on it, like a bird on a branch! [🔁 Sing it again] │
 └──────────────────────────────────────────────────────┘
        [ 🎯 Practise it! ]  [ Back ]  [ Take a bow ]
```

- One row per line, in order, in a scroll area inside the card (the card's buttons always visible). No line numbers.
- **Note pictures** (one per note, height nudged by pitch like today's bubbles): ⭐ clean; 🐸 start not clean (scoop or slid onto it); 〰️ middle wobbly; ⬆ settled low ("aim a little higher"), ⬇ settled high; 🎈 finish sagged/trailed off; 🎵 plain (outside her key, or too short to judge). One picture per note, priority: start → middle (⬆/⬇ before 〰️) → finish. Showtime: a hit note that passes the checks shows ⭐; a hit note with a problem shows that problem's picture; a missed note shows ⬆/⬇ for which way to go to reach the tune (from her error sign, octave-folded), or 🎵 if she didn't sing it. No separate 🎯 mark.
- **▶ on a row** plays that line in her own voice (`takeBuffer`, from `t0` to `t1`), and the note pictures light up in time as it plays, so she links the sound to the pictures. Tapping a note picture plays the line from 0.3 s before that note to the line's end. With no audio (old/test takes) ▶ plays the line on the piano at her notes' in-tune pitches.
- **Line sentence** (no digits): clean line (≥ all but one note clean, and no 🐸/⬆⬇ on its longest note) → praise, varied: "Clean and steady!", "Right in the middle!", "Beautiful landing!". Otherwise the tip for the line's most common problem, ties broken by start → middle → finish → wobble:
  - start 🐸: "Land right on it, like a bird on a branch!"
  - low ⬆: "Aim a little higher, like a floating balloon!" · high ⬇: "Sing it softer and a little lower."
  - wobble 〰️: "Hold it still, like a candle flame."
  - finish 🎈: "Keep your air going to the end!"
  - Showtime missed notes ⬆/⬇ (more than half the line's notes missed in one direction): "This line goes higher — reach up a little!" / "…lower — sink down a little!"
- **Summary line** at top: share of clean notes → "So many clean notes!" (≥70%), "Lots of clean notes!" (≥40%), else "Let's make some notes even cleaner!" Never negative.
- **Sing it again** button (PR 2) on lines with a tip; the first such line gets a gentle pulse.
- **🎯 Practise it!** stays under the list when `practicePick` finds a note (Spotlight only), as today. When the picked note is in a line, that line's row shows a small 🎯 too.
- Opened from: the Spotlight card and its My recordings card (as now), and **new:** the Showtime card and Showtime My recordings card (🫧 My notes added to their buttons; the card must still fit at 1024×768 and 768×1024, `theater_test` checks this).
- Old takes in My recordings work: lines are computed from saved `pts` (and `mel`/`ks` for Showtime).

### 4. Sing it again (PR 2; stage activity, mode `again`, state `AG` = `window.__again`)

For one line:
1. **Hear yours:** her line's audio (as ▶). No audio → skip.
2. **Hear it in tune:** the piano plays the line's notes at their in-tune pitches — Spotlight: each note's `k` (her own grid's note) moved by octaves into her saved range only if the whole line is outside it; Showtime: the tune's notes in her key. Lengths: her note lengths, clamped 0.3–1.2 s, gaps under 0.15 s. Detector muted while it plays.
3. **🦉 Think it** 1.5 s.
4. **Sing:** bubbles for the notes on the stage (Rehearsal look; nothing reacts to her pitch while she sings, as Rehearsal's "sing first, see after", since that worked better for her). Recorded like a take (`pts` every 25 ms + MediaRecorder audio). Ends on quiet like Rehearsal (`SEND` rules) or at line length × 1.5 + 2 s.
5. **Before / after:** scored by matching her new notes to the line's notes in order (each target note takes the first sung note within 1.5 semitones, octave-folded, after the previous match); each matched note gets the same three clean checks, against the piano pitch. The screen shows two rows of note pictures, "Before" (from the take) and "Now", with two buttons ▶ Before / ▶ Now; notes that went from not clean to clean turn to stars with a burst. Words: any note got cleaner → "That line got cleaner!"; all clean → "Super clean!"; else "Great practice! Every try helps your voice."
6. Buttons: **Again** (same line, up to as many times as she likes), **🫧 My notes**, **Take a bow**. ✕ returns to My notes. Finishing earns **1 star** (first finish per line per take only), logs history `Sing it again: line at 0:12 (keep air going): 2 of 4 notes cleaner`.

Attempts aren't saved to My recordings. While `CKA` (coach trip) is set, its end card uses `coachEndBtns()` like the other activities; `coachNow`/`coachResult` describe it ("sang a line again, N notes cleaner"). The coach gets no new tool for it in this round.

### 5. Report card and grown-ups

- The report card's tips and stars are unchanged. Its 🫧 My notes button now also shows on Showtime cards.
- Grown-ups' room: under Held notes, a **Lines** table (start time, notes, clean count, start/middle/finish problems, tip shown). The Claude report gets a `Lines:` block with the same, and a `Sing it again:` history line.
- The held notes table marks "sagged at the end" for failed finishes and uses `wobM` for "wobbly".

## Constraints

- Single `index.html`, no build. Kid-screen rules: Fredoka, 60–72 px buttons (the ▶ per row and Sing it again ≥ 60 px tall), no digits on any kid screen, encouraging words. Theater look: cream card, gold; Sing it again uses `stage()`.
- Practice notes stay inside her saved range.
- iPad can't be tested headless: Justin checks on the iPad that ▶ plays the right stretch, that the pictures light in time, and (PR 2) that the recording and before/after play.

## Tests

- New `tests/mynotes_test.py` (PR 1): synthetic Spotlight takes (Twinkle in D: clean; scooped starts in one phrase; sagging ends in one phrase; a real wobble ±40 cents at 6 Hz; a note 35 cents low) → the right lines (by pauses), the right picture on each note, the right sentence per line, clean praise, no digits, ▶ plays the line's span (`window.__mn` exposes the last play's `t0`/`t1`), pictures light during playback, old saved takes and no-audio takes, Showtime take (pictures incl. 🎯, missed-note direction tip), phone and iPad layouts, card buttons fit. Wobble re-tune: a clean note with a fall in its last 0.2 s and a slide into the next note are not wobbly.
- `take_test.py` / `practise_test.py` updated for the bubble removal and `wobM`.
- PR 2: `tests/again_test.py`, a simulated singer: line plays in her voice, then the in-tune piano notes; quiet ends the sing; a cleaner second attempt turns notes to stars; star once per line; history line; ✕; coach trip return text.
- `python3 tests/run_all.py` passes for each PR.

## Calls made after the builder check (Claude's, for Justin to check)

1. Trail-off (voice stopping early) is judged only in Showtime, where the tune says how long the note is; Spotlight judges the finish by sag only.
2. In Showtime, ⭐ needs the note hit *and* clean; problems show their own picture; missed notes show which way to go.
3. The new middle-wobble measure replaces the old one everywhere (card 🕯️, Practise it! pick, grown-ups), so the card and My notes always agree.

## Left to the builder

Exact thresholds after checking the synthetic takes (gap length, `wobM` and sag limits); row layout and picture sizes on phone/portrait; praise word rotation; how lighting in time is animated; the Lines table layout in the grown-ups' room.
