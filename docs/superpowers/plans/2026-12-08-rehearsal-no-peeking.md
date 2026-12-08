# Rehearsal: sing first, see after — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** In Rehearsal (Echo Songs) nothing reacts to her pitch while she sings; the phrase ends when she goes quiet; then the bird replays her path over the bubbles and caught notes become stars.

**Architecture:** All in `index.html`. `songTick` keeps scoring silently, records `SG.path`/`SG.caughtAt`, and ends the phrase on quiet (`phraseEnd`). A new state `show` replays the path in `drawSky`. Drawing in state `sing` skips the bird, trail, glow, band, current-note ring and word highlight.

**Tech Stack:** vanilla JS canvas; Playwright (Python) tests with a simulated singer.

**Spec:** `docs/superpowers/specs/2026-12-08-rehearsal-no-peeking-design.md`

## Global Constraints
- Kid screens: no digits, cents or charts; encouraging words; buttons unchanged.
- Judging unchanged: `SONG_TOL` by difficulty, `SHOLD` 300 ms, notes in order, repeated notes re-sung (`songOnset`).
- Stars, history line (`x/y phrases`), keys, ▼/▲, hear-again unchanged. Showtime, Catch the Star, Practise it untouched.

## Review Focus
- She pauses mid-phrase for a breath (< 1 s): the phrase must not end early.
- She never stops singing: the cap ends it (phrase length × 1.5 + 2 s).
- She never starts: after 7 s "Let’s listen again", as today.
- She taps ▼/▲ or 👂 during `show`: `songShift`/hear-again must not leave timers that fire a second reveal (they call `songClear`).
- Leaving Rehearsal during `show`: timers check `M.mode==='song'`.

---

### Task 1: New behaviour, test first

**Files:** Create `tests/rehearsal_test.py`; modify `index.html` (`SG`, `songListen`, `songTick`, new `phraseEnd`, `birdX`, `drawSky` song branch, `drawLyrics`); `tests/run_all.py` picks up `*_test.py` (check).

**Interfaces — Produces:** `SG.state` gains `'show'`; `SG.path=[{t,m}]` (ms since `SG.t0`), `SG.caughtAt=[ms|null per note]`, `SG.rx/SG.ry` (replay bird); `SC.stars` = star bubbles drawn this frame; `window.__bird.hidden` true while she sings in Rehearsal; `const SEND={quiet:1000,done:400,voiced:300,show:2500,fly:1500}`.

- [ ] Step 1: write `tests/rehearsal_test.py` (singer `window.__v={f,g}` as in `repeat_test.py`, Cuckoo):
  - during `sing`, after the first note is caught: `__song.lit>=1`, `__scene.stars==0`, `__bird.hidden===true`, `#sub` has no ▲/▼ (also while a semitone off), `__scene.spot` within 2 px of W/2;
  - a 600 ms breath gap mid-phrase does not end it (`state=='sing'`);
  - sing the phrase then quiet → `state=='show'` within 1.5 s; during show `__bird.hidden` false and `__bird.x` grows; at the end `__scene.stars==notes`; then a praise message;
  - second run: sing only the first note then quiet → `show` (no stall) then “Let’s listen again”;
  - third run: hold a note a semitone off without stopping → `show` before phrase length × 1.5 + 3 s;
  - no page errors. Prints PASS / FAIL, exits 1 on failure.
- [ ] Step 2: run `python3 tests/run_all.py rehearsal` → FAIL.
- [ ] Step 3: implement per the spec (reveal mapping: knots (first voiced t → note 0), (caughtAt[j]−150 ms → noteX(j)), (last voiced t → last note), increasing only; linear between).
- [ ] Step 4: run → PASS. Commit.

### Task 2: Existing suites follow the new flow
**Files:** `tests/bird_test.py` (Echo Songs: hidden bird, `on` false, instead of glow), `tests/repeat_test.py` (wait up to 5 s for the praise after the reveal), `tests/songs_test.py`, `tests/theater_test.py` only if they fail.
- [ ] Run `python3 tests/run_all.py songs repeat bird theater`, fix tests that assert the old live feedback, re-run → PASS. Commit.

### Task 3: Docs, full run, PR
- [ ] CLAUDE.md (Echo Songs, Testing, How it's built glow line), `docs/PROJECT_BRIEF.md` roadmap (iPad check). `python3 tests/run_all.py` → all PASS. Push, PR with template.
