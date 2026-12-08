# Rehearsal: sing first, see after (design)

Date: 2026-12-08. Status: approved by Justin in the thread (approach B plus feedback after, phrase ends on quiet); this write-up awaits his OK.

## Why
In Rehearsal (Echo Songs) Piper slides her voice up and down hunting for each note instead of singing the phrase, and the game feels choppy. Justin noticed her best singing happens when she doesn't watch the bird, and that Showtime, which never stops, keeps her flowing.

Today the phrase waits on every note (held 0.3 s in the band before the next counts), and the bird, the green band and glow, the ▲/▼ hints and the progress ring all react live. Together these train "try, look, adjust". Research agrees: live pitch displays can get in beginners' way (Wilson, Sydney), and feedback after an attempt builds skill better than feedback during it.

## Goals
- While she sings a phrase she sees the note bubbles (the shape of the tune) and the words, and nothing that reacts to her pitch.
- The phrase ends when she stops singing, not when every note is caught, so it never stalls.
- After each phrase she sees where her bird went across the bubbles, and which notes she caught.

## Non-goals
- No change to how notes are judged (tolerance by difficulty, 0.3 s hold, notes in order, repeated notes must be re-sung), to stars, the sticker flow, history lines, keys, ▼/▲, or the hear-again button.
- No change to Showtime, Catch the Star, Practise it or Sing Along.
- No voice model or "think it" pause in this change (possible later).

## Anti-goals
- Anything live that reveals pitch while she sings (bird, trail, green band, arrows, current-note ring, bursts on a caught note, a word highlight that only moves on a catch).
- A screen that sits and waits without telling her why.

## Approaches considered
- **A. Echo in time, then reveal:** count-in, sing at the song's pace with a moving word highlight, stars after. Not chosen: Justin wanted to keep Rehearsal's bubbles and its own pace.
- **B. No peeking on today's Rehearsal (chosen), plus feedback after:** hide the live feedback, keep the bubbles; the phrase ends on quiet and her path is shown afterwards.
- **C. An echo mode inside Showtime:** loses the game built for learning a song piece by piece.

## Design
**Listen:** unchanged (phrase plays, the bubble being played grows gold).

**Your turn (state `sing`):** the title says "Your turn!", the bubbles are drawn plain (no gold outline on the current note, no hold ring, no green/yellow band), the words sit on their strip without the moving highlight, and the bird, its glow and its trail are hidden. The spotlight rests on the middle of the stage. A small mic picture at the top pulses with her loudness only (not pitch), so she can see the app is listening. Scoring runs as today, silently: `songTick` still advances `SG.ri`/`SG.lit` but draws nothing for it and shows no ▲/▼. Her pitch is recorded for the phrase (`SG.path`, `{t,m}` every frame, plus the time each note was caught).

**When the phrase ends:**
- She has sung (at least 0.3 s voiced) and then is quiet for 1 s; or
- She keeps going past the phrase length × 1.5 + 2 s (a cap); or
- All notes are caught and she is quiet for 0.4 s.
- If she never starts singing within 7 s: "Let's listen again" (counts as a try, as now).

**Reveal (state `show`, about 2.5 s):** the bird appears at the first bubble and flies along her recorded path over about 1.5 s, leaving the usual coloured trail (green on a note, yellow near, red off). Time maps to x piecewise: the moment she caught note j sits at that bubble's x, and times in between are interpolated (before the first catch and after the last, stretched evenly to the first and last bubble), so the path visibly passes through the notes she caught. Each caught bubble flips to a gold star as the bird reaches it, with a small burst. No numbers.

**Then:**
- All caught: chime, "Perfect echo!" (rotating praise, as now), next phrase.
- Some missed, first try: "Let's try that again", the phrase plays again.
- Some missed, second try: "Good try!", next phrase. Stars per song as today (3 if every phrase caught, 2 if half, else 1).

**Tests:** `window.__song` gains `state` `show`, `path` and `caughtAt`. songs_test and repeat_test follow the new flow (a phrase now ends on quiet); bird_test's Echo Songs glow check becomes "no bird or glow while singing"; theater_test's Rehearsal spotlight check follows the new spot. A new check: nothing pitch-reactive is drawn during `sing` (the bird isn't drawn, `#sub` shows no arrows), the reveal draws the bird, and caught bubbles become stars only after the phrase.

## Calls left to the builder
Exact timings (1 s quiet, 1.5 s fly-over), the mic picture's look, and the wording of the prompts, within the design rules: big, encouraging, no digits.
