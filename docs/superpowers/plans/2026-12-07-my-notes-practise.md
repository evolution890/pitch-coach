# My notes + Practise it! Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** After a Sing Along take, Piper sees her notes as bubbles (🫧 My notes), and a no-fail 🎯 Practise it! drill works on one shaky note.

**Architecture:** Everything lives in `index.html`. The analysis (`analyze`) gains per-note wobble and a piano-relative centre; a new `practicePick(r)` chooses the note. The card (`takeCard`/`cardHtml`) uses it. My notes is an HTML view inside the existing `#win` box (like My recordings). The drill is a new stage mode `prac` with its own tick/draw, like Warm-ups.

**Tech Stack:** Vanilla JS/CSS in one file; Playwright (Python) tests with a simulated singer.

**Spec:** `docs/superpowers/specs/2026-12-07-my-notes-practise-design.md`

## Global Constraints

- Kid screens: no digits, cents or charts; Fredoka; buttons 60–72 px; encouraging words only.
- Practice notes stay inside `rangeLoHi()` (her saved range minus 1 semitone each side; 60–67 with no range).
- Detector muted while the app plays (`muteUntil`), as in Catch the Star.
- Tolerance = Echo Songs tolerance for her difficulty (`SONG_TOL[store.get('diff','easy')]`).
- Every finished drill earns exactly 1 star (`addStars(1)`); nothing can be failed.
- Sing Along takes only (not Karaoke takes: `r.mel` present → no My notes / Practise it!).
- Tests print `PASS`/`FAIL ...`; `python3 tests/run_all.py` must pass.

## Review Focus

1. A take with no shaky notes: no 🎯 button, My notes all gold, card tip as today.
2. A take opened from My recordings with no audio: bubbles and the drill's model fall back to the piano.
3. No saved range: target moved into 60–67 by octaves.
4. A long take (40+ bubbles) on a phone width: bubbles wrap and the view scrolls; buttons stay reachable.
5. Leaving mid-drill (Home / ✕) stops timers and sound and unmutes the detector.

Each is pinned by a test in the owning task (marked RF1–RF5).

---

### Task 1: Per-note measures and `practicePick`

**Files:**
- Modify: `index.html` (`analyze`, after `pitchyTip`)
- Test: `tests/take_test.py`

**Interfaces:**
- Produces on each `an.notes[i]`: `wob` (cents RMS after the first 0.1 s, for notes ≥0.4 s, else null), `pc` (settle centre `c` plus the grid offset at the note's middle, i.e. cents against the piano note `k`; null when `c` is null).
- Produces `practicePick(r) -> null | {i, k, why, model, nb}`, cached on `r.an.prac` (undefined = not computed):
  - `i`: index into `an.notes`; `k`: target MIDI (note's `k`, moved by octaves into `rangeLoHi()`)
  - `why`: `'low'|'high'|'wobble'|'wobbleEnd'|'hunt'`
  - `model`: `{t0,t1}` of another note with the same `k`, not shaky, `|c|<=15`, ≥0.4 s (longest wins) — else null
  - `nb`: array of 1–3 MIDI notes for step 2: previous in-key held note (≥0.3 s, start within 2 s before), the target, next in-key held note (start within 2 s after), each moved by the same octave shift as the target; length 1 means no step 2.
- Produces `noteTip(p) -> [emoji, text]`:
  - low → `['🎈','One note was a little low. Let’s practise it!']`
  - high → `['🤫','One note was a little high. Let’s practise it!']`
  - wobbleEnd → `['🕯️','Keep your air going to the end of the note. Let’s practise it!']`
  - wobble → `['🕯️','One note was wobbly. Let’s make it steady!']`
  - hunt → `['🦉','Hear it first, then land right on it. Let’s practise it!']`

Selection: candidates are notes with `!out`, `t1-t0>=.3`, and shaky = `offc || hunt || wob>18`. Score = duration (s) + 0.5 if a model exists + |c|/100 + 0.3 if it's a phrase end (next note starts ≥0.6 s after `t1`, or it's the last). Highest wins. `why`: hunt if `hunt`; else wobbleEnd/wobble if `wob>18` and not `offc` (End when phrase end); else low/high by sign of `c`.

- [ ] **Step 1: Write the failing tests** in `take_test.py` (use existing CASES synth + `run()`): 
  - `in tune` → `practicePick(lastTake())===null`
  - `pitchy` → pick not null, `why` in `['low','high']`, `k` within `rangeLoHi()`, `typeof noteTip(p)[1]==='string'` and no digit in it
  - `lands off then slides` → `why==='hunt'`
  - new case `wobbly end`: in-tune Twinkle where the last note (2 beats) has ±35-cent 5 Hz vibrato → `why==='wobbleEnd'`, and `an.notes[p.i].wob>18`
  - `20 cents flat` → pick null (an even offset isn't shaky against her own grid)
  - for any pick: `nb.includes(p.k)` and `nb.length<=3`
- [ ] **Step 2: Run** `python3 tests/run_all.py take` → FAIL (`practicePick is not defined`).
- [ ] **Step 3: Implement** `wob`/`pc` inside `analyze`'s note loop (reuse the existing wobble `e` array and `offAt`), and `practicePick`, `noteTip` after `pitchyTip`.
- [ ] **Step 4: Run** `python3 tests/run_all.py take` → PASS.
- [ ] **Step 5: Commit** `Analysis: per-note wobble and practicePick`.

### Task 2: Card tip + 🎯 Practise it! and 🫧 My notes buttons

**Files:**
- Modify: `index.html` (`takeCard`, `cardHtml`, `stopTake`, `shelfShow`, `#winX`/`#winRow` click handling, CSS `.rc-try`)
- Test: `tests/practise_test.py` (new)

**Interfaces:**
- Consumes: `practicePick`, `noteTip` (Task 1).
- Produces: card objects gain `prac: true|false`. `takeCard(r)`: when `r.mel` is absent and a pick exists, the note-level tips (pitchy 🏹/🦉, wobble 🕯️, a little pitchy, default 🚀) are replaced by `noteTip(pick)`; 👂, 🎈/🤫 drift and 🐸 tips keep their words. `cardHtml(c)` renders `<button class="big b-sun" data-w="prac">🎯 Practise it!</button>` inside `.rc-try` when `c.prac`.
- Card button rows: Sing Along card and Sing Along shelf cards add `['notes','🫧 My notes','b-white']` after `watch`. Shelf takes compute the pick from `tkTake(t)` and add the 🎯 button even if their stored card has no `prac` (stored words unchanged).
- Click handling: `#winX` gets the same delegate as `#winRow` for `data-w` (`prac` → `pracStart()` from Task 4, `notes` → `notesOpen()` from Task 3). In this task those two are empty placeholders; Tasks 3 and 4 fill them in.

- [ ] **Step 1: Write the failing test** `practise_test.py` part A: simulated singer (copy `recordings_test.py` INIT, add `off` per note as in `take_test.py`) sings Twinkle in D with notes 3, 7, 10 sung 35 cents low into Sing Along; assert card has `[data-w=prac]` inside `.rc-try`, `#winRow [data-w]` order begins `hear,stage,watch,notes`, the tip text matches `noteTip` words, and `#win` text has no digits. Then an in-tune take: no `[data-w=prac]` (RF1).
- [ ] **Step 2: Run** `python3 tests/run_all.py practise` → FAIL.
- [ ] **Step 3: Implement** as above.
- [ ] **Step 4: Run** → part A PASS; `python3 tests/run_all.py take recordings` still PASS.
- [ ] **Step 5: Commit** `Card: specific tip, Practise it! and My notes buttons`.

### Task 3: 🫧 My notes view

**Files:**
- Modify: `index.html` (new `notesOpen()`, `notesPlay(i)`, CSS `.bub*`)
- Test: `tests/practise_test.py` part B

**Interfaces:**
- Consumes: `SHOW` (`{r, blob}`), `takeBuffer(S)`, `analyze`, `practicePick`, `piano(m,len)`.
- Produces: `notesOpen()` renders into `#win` (`.winbox.wide`, like `shelfOpen`): header "🫧 My notes", line "Gold notes were super steady!" (+ " Let’s make one even better!" when shaky notes exist), a `.bubs` flex-wrap row of `<button class="bub ..." data-w="nb<i>">` for notes with `t1-t0>=.3` in time order, then buttons `🎯 Practise it!` (`data-w="prac"`, only when a pick exists), `Back` (`data-w="card"`, re-opens the card via `winCard(...WC)` saved before opening), `Home`.
  - Classes: `gold` (not shaky, `|c|<=12`), `wob` (wob>18), `up` (offc and c<0, shows a small ⬆), `dn` (offc and c>0, ⬇), `pick` (pulsing ring). Out-of-key notes: no class. Size: `min-width` grows with duration (56 px base, +12 px per 0.5 s, max 110). Vertical offset within the row: `translateY` by `(meanK - k)*4px`, clamped ±24 px.
  - Tap `nb<i>`: `notesPlay(i)` plays her audio from `t0` to `t1+.1` via an AudioBufferSourceNode (`start(0,t0,dur)`) with `S.gain`, muting the detector for that time; with no buffer, `piano(k, dur)`. If the note is shaky, it also becomes the pick (`r.an.prac` updated with the same rules for `k`, `model`, `nb`, `why`) and the ring moves.
- [ ] **Step 1: Write the failing test** part B: after the low-notes take, click `[data-w=notes]`; assert bubble count == notes ≥0.3 s from `analyze(lastTake())`, exactly one `.bub.pick`, at least one `.bub.up`, no digits in `#win` text; click a different `.bub.up` → it has `.pick`; click `[data-w=card]` → `.rc` visible again. Phone viewport 390×844 with a 40-note synthetic take via `simTake`: `#win .winbox` scrollHeight > clientHeight or all bubbles visible, and `[data-w=home]` is reachable by scrolling (RF4). A shelf take with its audio removed (`tkPut` copy without `audio`) opens My notes and tapping a bubble doesn't throw (RF2).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `My notes: her take as bubbles`.

### Task 4: 🎯 Practise it! drill

**Files:**
- Modify: `index.html` (new mode `prac`: `PR` state, `pracStart`, `pracTick`, `pracStop`, `drawPrac`; `CTL.prac`; `loop`, `drawSky`, `goHome`, `go` title)
- Test: `tests/practise_test.py` part C

**Interfaces:**
- Consumes: `r.an.prac` (`{k, model, nb, why}`), `SHOW`, `takeBuffer`, `piano`/`tone`, `SONG_TOL`, `addStars`, `logHist`, `bird`, `starPath`, `burst`.
- Produces: `window.__prac = PR` with `PR={step:'note'|'pat'|'done', state:'hear'|'think'|'sing'|'rest', k, nb, tries, hits, pi, lit, hint, t0}`.
- Flow (times exact):
  - `pracStart()`: `M.mode='prac'`, title "Practise it!", `#ctl` = `Next ➜` (`#pnext`) + `✕` (`#pquit`, `b-white`), hide `#win`; mic stays live (already on from Sing Along).
  - Note step, `tries` 0..2: **hear** = her model clip (`model.t0..t1`, max 1.5 s) else `tone(k,1.4)`; muted for its length + 0.2 s. **think** 1.5 s: say("🦉 Hear it in your head…"). **sing** up to 4 s: `cur` folded to the octave of `k`; error `e` cents; |e|≤tol accumulates hold; hold ≥1000 ms → hit (star in a row of 3 lights, `burst`), go to rest. While singing and |e|>tol for 300 ms: `PR.hint` = `'up'` if e<0 else `'down'`; say("⬆ A little higher") / ("⬇ A little lower"). **rest** 1.2 s with praise ("Lovely!" on hit, "Good try!" otherwise).
  - Pattern step (only if `nb.length>=2`), `tries` 0..1: play `nb` with `piano` (0.6 s each, gap 0.1 s), think 1.0 s, sing up to `nb.length*2+2` s; each note lights in order when held 300 ms within tol (octave-folded); ends when all lit or time is up.
  - `Next ➜` skips to the next step; `✕` → `pracStop()` then re-opens the card (`winCard(...WC)`); `goHome` calls `pracStop()` (RF5).
  - Done: `addStars(1)`, `logHist({a:'Practise it', r:\`${nm(k)} (${whyTxt}) — ${hits} of 3 hits${pat}\`})` where `whyTxt` ∈ "a little low/a little high/wobbly/landed off" and `pat` = `, pattern ${lit}/${nb.length}` when run; then `winCard(1, hits?'That note is getting stronger!':'Great practice!', '', [['pagain','Again','b-red'],['notes','🫧 My notes','b-white'],['sing','🐦 Sing more','b-sky'],['home','Home','b-white']])`. `pagain` restarts the drill; `sing` returns to Sing Along (`go('sing')` path without re-asking for the mic: set `M.mode='sing'`, `#ctl`=`CTL.sing`, rebind as in `go`).
  - `drawPrac`: the target line at `k` across the sky, the bird at `cur` (Catch the Star look), 3 star outlines top-centre filling gold on hits; in the pattern step, bubbles for `nb` lighting gold. No text digits.
- [ ] **Step 1: Write the failing test** part C: singer follows `window.__prac` (sings `k` -40 cents on try 1, `k` on tries 2–3, `nb` in order in the pattern step, silent otherwise); click `[data-w=prac]`; assert `PR.hint==='up'` seen during try 1, `PR.hits>=2`, pattern `lit===nb.length`, the done card appears with 1 star, `pc.stars` up by 1, `pc.hist[0].a==='Practise it'`, no digits on the stage message or card. Then start again and click `#pquit` mid-sing → card back, `PR.state` idle, `muteUntil<=performance.now()` (RF5). With `pc.range` removed: pick `k` within 60–67 (RF3, add to Task 1 test as a `simTake` case with localStorage cleared).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `python3 tests/run_all.py practise` → PASS.
- [ ] **Step 5: Commit** `Practise it! drill`.

### Task 5: Grown-ups' report, docs, full run

**Files:** `index.html` (Claude report line), `CLAUDE.md` (Screens: Sing Along/My notes/Practise it!; Testing: practise_test.py), `docs/PROJECT_BRIEF.md` (roadmap + "Now" iPad check), `tests/practise_test.py`.

- [ ] **Step 1: Test** in part C: stub `navigator.clipboard.writeText` to capture text, open the grown-ups' room, click `#copy`; the text contains `Practice note:` and the history's `Practise it` line.
- [ ] **Step 2:** Implement: the report lists the last-take practice pick (`Practice note: A4, a little low`) — history lines already show drills.
- [ ] **Step 3:** Update docs.
- [ ] **Step 4: Run** `python3 tests/run_all.py` → all suites pass; screenshots of the card, My notes (iPad landscape + phone) and the drill to `/tmp`.
- [ ] **Step 5: Commit** `Docs and report for My notes + Practise it!`, push, open PR with the template.
