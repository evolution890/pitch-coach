# My notes + Practise it! (Sing Along) — design

Date: 2026-12-07 · Status: draft for Justin's approval (builder check done; the calls it raised are marked in "Calls made after the builder check")

## Why

Justin watched Piper (8) use the app (Dec 2026):

- She loves **Sing Along** because she can sing whatever she wants.
- The end-of-take card **doesn't give enough constructive criticism** to help her get better. Today it gives up to two good things and one general tip ("Listen to that part, then sing it slowly") without saying which part or how.
- When Justin showed her the **grown-ups' analysis**, two things caught her: **seeing which notes were wobbly** and **what to practise next**. He wants her to have her own, approachable version.
- **Pitch accuracy** is the main thing she needs to work on.
- She gets frustrated in Echo Songs and Karaoke (reason not yet known), so the practice must not feel like a test.

Success: after a Sing Along take, Piper can see her own notes, find the shaky ones herself, and do a short, specific practice on one of them that makes it better, and she wants to do it again.

## What the research says (and what it changes)

| Finding | Source | Design consequence |
|---|---|---|
| Children are most accurate on single notes, less on intervals, least on patterns/songs. | Nichols 2020, *Psychology of Music* (61 children) | Practice goes single note → the few notes around it. |
| Children match a singing voice better than a piano (≈53 vs 80 cents error on single pitches). | Nichols 2020 | Where she sang that same note well elsewhere in the take, her own good version is the model; the piano note is the fallback. |
| "Breathe, pause, hear the note in your mind, then sing"; poor pitch is linked to a fuzzy inner image of the tune. | Berklee *Woodshed: Improving Vocal Pitch Accuracy*; Univ. at Buffalo 2019 (Pfordresher) | Every try has a short quiet "think it" beat (🦉) between hearing and singing. |
| Guide, don't correct: "ride the elevator up a little". | Prodigies, *Teaching your kids to sing in tune* | Shaky notes show which way to go (up/down), never "wrong". |
| Real-time visual pitch feedback improves accuracy, but complex displays add load; mixed results for 8–11-year-olds (SINGAD). | Univ. of Sydney thesis; Howard, Angus & Welch (IOA) | Simple pictures: bubbles, one target line, the bird. No graphs. |
| Short daily practice beats long weekly; accuracy grows with singing experience; praise effort. | Prodigies; Demorest & Pfordresher 2015, *Music Perception* | Drill is under a minute, every try earns praise, finishing earns a star. |
| Pitch sags at phrase ends when breath runs out. | Berklee | Wobbly/low last notes of a phrase get the tip "keep your air going to the end". |

## Goals

1. **My notes** view: her Sing Along take as a row of note bubbles she can read and tap to hear.
2. **Practise it!**: one specific, short, no-fail drill on the note the app picks, opened from the card and from My notes.
3. A **more specific "Try this next"** row on the Sing Along card, pointing at that note.
4. Grown-ups see what she practised and whether it got closer.

## Non-goals

- Karaoke takes (they already have gold bars against the tune; possible later).
- Practising a whole line (option C; a later round once we see how B goes).
- Guessing what song she sang, or correcting "wrong notes" she may have meant (notes outside her key are not picked for practice: we can't know what she intended).
- Changing Warm-ups (breathing feedback is a separate small fix).

## Anti-goals (would be a failure even if it works)

- It feels like a test she can fail, or loops her on a note she can't get (Echo Songs-style frustration).
- Numbers, cents, percentages or charts on her screens.
- Every note marked as a problem: the view must celebrate as loudly as it points out.
- Pushing her voice up: practice notes stay inside her saved range.

## Approaches considered

- **A. Better card + Practise it! only.** Smallest; but drops the "see my wobbly notes" part she liked.
- **B. My notes map + Practise it! (chosen by Justin, 2026-12-07).** Both things she liked; follows single-note → short-pattern order.
- **C. B + practise the whole line with her own best take.** Full ladder; biggest; aligning a made-up line is unreliable. Deferred.

## Design

### 1. Card changes (Sing Along, and takes opened from My recordings that are Sing Along takes)

- The "Try this next" row becomes specific when a practice note is found, e.g. 🎈 "Your long note near the end was a little low. Let's practise it!" / 🕯️ "One note was wobbly. Let's make it steady!", and gets a big **🎯 Practise it!** button.
- New button **🫧 My notes** (opens the map). Card buttons become: ▶ Hear me!, ✨ On stage!, 👀 Watch me!, 🫧 My notes, Again!, Home. (Layout must still fit; see Build notes.)
- When no note needs practice (all steady), the tip stays as today and the 🫧 My notes view celebrates instead (all gold).
- Tip order is unchanged. When a practice note exists, its specific words replace only the note-level tips (pitchy 🏹/🦉, wobble 🕯️, a little pitchy, and the default 🚀). If the take-level tip wins (👂 notes outside her key, 🎈/🤫 drift, 🐸 scoops) its words stay, and the 🎯 Practise it! button still shows under it. The card never shows two tips.
- Takes saved before this ships keep their stored card words; when one is opened from My recordings, the practice note is worked out from its pitch points and the 🫧 My notes and 🎯 Practise it! buttons are added. With no saved audio, tapping a bubble and the drill's model use the piano.

### 2. My notes (kid screen)

```
        🫧 My notes                              [ ✕ ]
   ●      ●  ●                 ◉~              ●
 ●    ●        ●     ●  ●   ●        ●  ⬆    ●   ●
  (gold = steady)  (~ wiggly ring = wobbly)  (⬆ small arrow = aim a little higher)
                    ◎ pulsing ring = "practise me"
     [ ▶ Hear it ]          [ 🎯 Practise it! ]
```

- One bubble per held note (≥0.3 s) in order, wrapping onto more rows on narrow screens; height within a row follows pitch a little (like Echo Songs bubbles), size follows length.
- Colours: **gold** = steady and in the middle; **soft white** = fine; **wiggly outline** = wobbly; small **⬆ / ⬇** = settled a little low / high against her own note grid (the analysis's `c`/`offc`), so a take sung evenly 30 cents flat doesn't put an arrow on every bubble (whole-take flatness is already the card's 🎈/🤫 drift tip); scoops are not shown (keep it simple). Notes outside her key are drawn plain, with no mark.
- Tapping a bubble plays her own voice for that note (from the take's audio); the bubble bounces. With no audio (old take, test), it plays the piano note.
- The practice note has a pulsing ring; **🎯 Practise it!** under it. Tapping a different shaky bubble moves the ring there (she can choose).
- Header words only; no numbers. A friendly line: "Gold notes were super steady!" plus, if there are shaky ones, "Let's make one even better!"

### 3. Practise it! drill (about a minute, no fail)

Target note = the piano note `k` of her shaky note (the analysis rounds her pitch against her own grid, whose offset from the piano is under half a semitone, so `k` is the piano note she was aiming at), moved by octaves into her saved range if needed. The drill plays and judges against the real piano note, because singing in tune with the piano is the goal; if her whole take sat flat, the live ⬆ hint gently tells her so.

**Step 1: the note (3 tries).** Each try:
1. **Hear it**: her own best version of this pitch from the take (a steady, centred note of the same piano note, ≥0.4 s), else the piano note.
2. **Think it** (🦉, ~1.5 s, quiet): "Hear it in your head…".
3. **Sing it**: the bird and one target line (Catch the Star look). Hold within the Echo Songs tolerance for her difficulty for 1 s; up to ~4 s. Live hint arrow when she's settled off: ⬆ "a little higher" / ⬇ "a little lower". The bird glows while steady.
4. Every try ends with praise; a try that hits fills a star in a row of 3.

**Step 2: the bit around it (up to 2 tries).** The note with the held note before and after it from her take, played on the piano at their piano notes `k` (the in-tune version, not her off-centre pitches). A neighbour outside her key is skipped in favour of the next in-key held note within 2 s; with only one neighbour it's 2 notes; with none, step 2 is skipped. The notes are then she sings them back; each note lights gold when held 300 ms within tolerance; timing not judged; ends after 2 tries whatever happens. Skipped if there are no neighbours.

**End:** a small card: ★ (always 1 star for finishing), "That note is getting stronger!" (or "Great practice!"), buttons **Again** (same note), **🫧 My notes**, **Home**. No pass/fail anywhere.

"Next ➜" skips a step; ✕ leaves at any time.

### 4. Which note gets practised (`practicePick`)

From the analysis notes (in her key, ≥0.3 s), score shaky ones: off centre (`offc`), landed off then slid (`hunt`), or wobbly (new per-note wobble > 18 cents RMS, ≥0.4 s). Prefer: longer notes, notes whose pitch she sang well elsewhere (so her own good version can be the model), the more off ones, and notes at phrase ends for the "air" tip. None → no practice note.

Tip words by why it was picked: low → 🎈 "…a little low…", high → 🤫 "…a little high…", wobbly at the end of a phrase → 🕯️ "Keep your air going to the end of the note", wobbly → 🕯️ "Hold it still like a candle flame", landed off then slid → 🦉 "Hear it first, then land right on it".

### 5. Grown-ups' room and data

- History line: `Practise it: A4 (a little low) — 2 of 3 hits, step 2 2/3` (grown-ups only).
- Claude report gets the same lines. Saved takes keep working unchanged (practice is not saved as a take).
- Exposed for tests: `window.__prac` (drill state), `practicePick(r)` result on `r.an`.

## Constraints

- Single `index.html`, no build step; inline CSS/JS. Kid-screen design rules (Fredoka, 60–72 px buttons, no digits).
- Practice notes inside her saved range; with no range, C4–C5 fallback like Warm-ups.
- Detector muted while the app plays (as in Catch the Star); her audio decoded via the existing `takeBuffer`.
- Tests: new `tests/practise_test.py` (simulated singer), checks added to `take_test.py` for the pick; `python3 tests/run_all.py` passes. iPad checks needed for audio timing.

## Left to the builder

Exact bubble sizes/colours and layout on phone/portrait; per-note wobble threshold tuning; the scoring weights in `practicePick`; how the 6 card buttons wrap.

## Calls made after the builder check (Claude's, for Justin to check)

1. Shaky / ⬆⬇ marks are measured against her own note grid; the drill is judged against the piano note.
2. The practice note's specific tip replaces only note-level tips; take-level tips (👂, 🎈/🤫, 🐸) keep their words and still get the Practise it! button.
3. Old saved takes get My notes and Practise it! worked out from their pitch points; their card words stay as she saw them.
4. Step 2 plays the in-tune piano notes, skipping out-of-key neighbours.
