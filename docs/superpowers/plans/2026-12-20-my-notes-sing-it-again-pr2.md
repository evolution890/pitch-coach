# Sing it again (My notes PR 2) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** From a My notes line that has a tip, Piper hears her line, hears it in tune, thinks it, sings it again, then sees and hears her before and after, with notes that got cleaner turning to stars.

**Architecture:** A new stage mode `again` (state `AG` = `window.__again`) modelled on Practise it! (`PR`, `pAt`, run counter, `CTL`), reusing `noteLines`/`notePic`/`PIC`/`linePlay` from PR 1, Rehearsal's quiet-ends-the-phrase rule (`SEND`) and Karaoke's recording (`MediaRecorder` + `recDone`). The before/after result is a curtain-call card built from HTML rows like My notes.

**Tech Stack:** single `index.html`, Playwright Python tests.

**Spec:** `docs/superpowers/specs/2026-12-15-my-notes-lines-design.md` §4 (Sing it again).

## Global Constraints

- Kid screens: no digits, cents or charts; buttons ≥ 60 px (note pictures ≥ 56 px, 48 on a phone); encouraging words only; it can't be failed.
- While she sings nothing reacts to her pitch (no bird, trail, glow or arrows): only the line's bubbles and a 🎤 that pulses with loudness, as in Rehearsal.
- The detector is muted while the app plays (her line, the piano), and unmuted when she sings or quits.
- Practice notes stay inside her saved range (`rangeLoHi()`).
- `python3 tests/run_all.py` passes; new suite `tests/again_test.py`.

## Review Focus

1. She never sings (silence): after 7 s with no voice the attempt ends kindly ("Let's try again another time!") and the card shows Before only, no star. → Task 2 test `silent`.
2. Quitting with ✕ during any step stops sound and timers and returns to My notes with the detector unmuted. → Task 2 test `quit`.
3. A take with no audio (old or test take): step 1 is skipped and ▶ Before plays the piano. → Task 2 test `no_audio`.
4. Singing an octave below the targets still matches and counts. → Task 2 test `octave`.
5. Again on the result card does not award a second star for the same line. → Task 3 test `star_once`.

---

### Task 1: Entry button and the hear / think steps

**Files:** Modify `index.html` (`notesOpen` rows, `winClick`, `CTL.again`, main tick and draw dispatch, `goHome`, `show`, `sfxSinging`). Create `tests/again_test.py` (simulated mic from `practise_test.py`'s `INIT`, `window.__voice={m}`; takes from `mynotes_test.py`'s `PHR`).

**Interfaces:**
- Produces: row button `button.lnag[data-w="ag<li>"]` "🔁 Sing it again" (≥ 60 px) on lines with a tip; the first such row's button has class `pulse`.
- `agStart(li)`; `AG = {run, li, state:'hear'|'tune'|'think'|'sing'|'done'|'idle', notes:[{m, d}], played:[], pts:[], t0, voiced, quiet, timers:[], mr, chunks, bp, before:[pic], now:[pic]}`; `window.__again = AG`.
- Targets `AG.notes`: Spotlight = each line note's `k` with its length clamped to 0.3–1.2 s, moved by octaves into `rangeLoHi()` only if the whole line sits outside it; Showtime = the tune's notes (`ks.notes[i].m`) with their lengths.
- Steps: `hear` plays the line in her voice (`takeBuffer`, from `l.t0` to `l.t1`; skipped with no audio) and pushes `'yours'` to `AG.played`; `tune` plays `AG.notes` on `piano()` with 0.1 s gaps and pushes `'tune'`; `think` 🦉 1.5 s; then `sing`. Detector muted through `hear`/`tune`.

- [ ] **Step 1: Failing tests** (`again_test.py`): `entry` — the THREE take from `mynotes_test` (line 2 sag, line 3 scoop) → `.lnag` on rows 2 and 3 only, row 2's has `pulse`, height ≥ 60; click row 3's → `__again.state` goes `hear` → `tune` → `think` → `sing`, `played == ['yours','tune']`, `notes` MIDI equal line 3's `k`s; title is `Sing it again`; no digits on screen.
- [ ] **Step 2: Run** `python3 tests/again_test.py entry` → FAIL.
- [ ] **Step 3: Implement** Task 1.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `Sing it again: entry and hear / think steps`.

### Task 2: Sing, record and score

**Files:** Modify `index.html` (`agTick`, `agEnd`, `agScore`, `drawAgain`, `agQuit`). Test groups `sing silent quit no_audio octave`.

**Interfaces:**
- `agTick(now, dt)`: while `sing`, push `{t:(now-AG.t0)/1000, m:cur}` to `AG.pts`; quiet ends it by `SEND` (1 s quiet after ≥ 0.3 s voiced), or a cap of line length × 1.5 + 2 s; no voice for 7 s → `agEnd(true)`. Audio recorded with `MediaRecorder(stream)` into `AG.bp = recDone(mr, chunks)`.
- `agScore(notes, pts) -> pic[]` (one per target): held notes found with `analyze({pts, dur})` (≥ 0.3 s); targets matched in order, each taking the first later held note whose mean pitch is within 150 cents of the target, octave-folded (`fold`). For a match, error `e = fold(mean − target) × 100`: `|e| > 25` → `up`/`down` by sign; else `scoop || hunt` → `frog`; `wobM > WOBM` → `wob`; `sag` → `sag`; else `star`. No match → `plain`. `analyze` null → all `plain`.
- `drawAgain(g, now)`: `stage()` look, the line's notes as cream bubbles left to right (heights by pitch, as `drawPrac`'s pattern step); the note playing glows gold during `tune`; 🎤 pulses with `lvl` during `sing`; no bird.
- `agQuit()` (✕): clear timers, stop audio and recorder (`silent`), unmute, back to `notesOpen()`.

- [ ] **Step 1: Failing tests:** `sing` — the singer follows `__again` and sings `notes` clean, 0.1 s late → state `done` within cap, `AG.now` all `star`. `silent` — sings nothing → `done` after ~7 s, card text "Let’s try again another time!", no star added. `quit` — ✕ during `tune` and during `sing` → My notes rows visible, `window.__mute()<=now+50`, no timers firing (state `idle` 1 s later). `no_audio` — `__show` with no buffer → `played == ['tune']`. `octave` — sings 12 below → all `star`.
- [ ] **Step 2: Run** groups → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `Sing it again: sing, record and score`.

### Task 3: Before / after card, star, history, coach trip

**Files:** Modify `index.html` (`agDone`, `agPlay`, `winClick`, `coachNow`). Test groups `card star_once history coach`.

**Interfaces:**
- `agDone(silent)`: `curtainCall(starNew?1:'', head, '', btns, html)`; `html` = two rows `.agrow` "Before" / "Now" as picture rows (`.lnb` + `PIC`) with ▶ buttons `[data-w=agb]` / `[data-w=agn]` (≥ 60 px), cleaner notes (before ≠ star, now = star) get class `up2` and a burst. Head: all now star → "Super clean!"; any cleaner → "That line got cleaner!"; else "Great practice! Every try helps your voice." Words carry no digits.
- Buttons: `...coachEndBtns()`, `['agagain','🔁 Again','b-red']`, `['notes','🫧 My notes','b-white']`, `['home','Take a bow','b-white']`.
- Star: `addStars(1)` the first time this line of this take finishes (`SHOW.r.agDone` = Set of line indexes); never on `silent`.
- History: `logHist({a:'Sing it again', r:\`line at ${mmss(l.t0)} (${tip word}): ${cleaner} of ${n} notes cleaner\`})`; Claude report shows it through history.
- `agPlay('before'|'now')`: before = her line span from the take (piano if no audio, as `linePlay`); now = `AG.bp` decoded (`ac().decodeAudioData`), piano of `AG.notes` if none. Mutes the detector while playing.
- Coach: while `CKA` is set, `coachNow()` for mode `again` returns "sang a line again: N of M notes cleaner" or "stopped early"; `CKA.done` keeps the result like other end cards.

- [ ] **Step 1: Failing tests:** `card` — after a clean redo of the scooped line: Before row has 🐸, Now row all ⭐, two `.up2`, head "That line got cleaner!", buttons ≥ 60 px, no digits. `star_once` — stars +1, then Again and another clean redo → stars unchanged. `history` — Backstage history has `Sing it again` and `notes cleaner`. `coach` — `__cka` set by test (as in `coach_test`), card puts Back to coach first.
- [ ] **Step 2: Run** groups → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS, then `python3 tests/run_all.py mynotes practise theater coach`.
- [ ] **Step 5: Commit** `Sing it again: before and after card`; screenshots to `/mnt/project-files/my-notes/again/`.

### Task 4: Docs, full run, review, PR

- [ ] `CLAUDE.md` (Screens: Sing it again under My notes, `AG`; Testing: `again_test.py`), `docs/PROJECT_BRIEF.md` (Sing it again shipped, iPad checks).
- [ ] `python3 tests/run_all.py` → all suites pass.
- [ ] Fresh reviewer on the whole branch (design rules included); fix findings.
- [ ] Push, open PR with the template; iPad checks: her line plays before the piano, the mic picks her up after the 🦉 pause, quiet ends the try at the right moment, ▶ Now plays her new try.
