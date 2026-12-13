# Vocal Coach, step 2 (talk and show) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The coach can play a piece of one of Piper's saved takes, start Practise it! on a saved Spotlight take, or open Rehearsal / Showtime! (with a named song), Catch the Star or Vocal Warm-up; she confirms with a big tap, and when the activity ends (or she taps ✕ / the round back button) she comes back to the same conversation and the coach hears how it went.

**Architecture:** All in `index.html`. Three new strict tools join `COACH_TOOLS`. `play_my_take` runs inside the coach screen (like `play_notes`). `start_practise` and `open_activity` are terminal: they set `CK.go`, and after the turn the coach screen shows a confirm (`#ckGo`). "Let's go!" stashes the conversation in `CKA` ("coach away"), leaves the screen and starts the activity. While `CKA` is set, end cards get **🦉 Back to coach** as the first button, and ✕ / `#back` return to the coach. `coachReturn()` restores the conversation and sends a hidden turn carrying the result.

**Tech Stack:** vanilla JS, Claude Messages API (SSE), Playwright Python tests with the API mocked (`tests/coach_test.py`).

**Spec:** `docs/superpowers/specs/2026-12-08-vocal-coach-design.md` (section "Talk and show", actions 2–4, and "Ship in two PRs" item 2). Step 1 plan: `docs/superpowers/plans/2026-12-08-vocal-coach-step1.md`.

## Global Constraints

- Kid screens: no digits, cents or charts; buttons 60–72 px tall; encouraging words; theater look and names (`NAMES`).
- Her singing audio never leaves the device: `play_my_take` plays audio locally; only take ids, times and measurements go to the API.
- Tools are `strict:true` with `additionalProperties:false` on every object and no `minimum`/`maximum`/`maxItems`; the code clamps values.
- Every `tool_use` gets a `tool_result` first in the next user message (terminal tools park theirs in `CK.pend`).
- Leaving the coach screen needs her tap on **"Let's go!"** (`#ckGoYes`); **"Not now"** (`#ckGoNo`) stays. Saying yes out loud never leaves.
- Activities she starts herself behave exactly as today: no Back to coach button, ✕ and `#back` unchanged.
- Encore! and Take a bow still work on coach-started cards. Take a bow ends the away state (chat already saved).
- Minutes (`coachTick`) count only while the coach screen is open; time away isn't counted. Turn caps, the flag/hold and limits work after a return as before.
- The key stays in `localStorage['pck.key']`; nothing new goes into backups.

## Review Focus

1. **The take named by the coach was deleted** (only the newest 10 are kept) or has no audio: tool error result, the coach carries on; nothing thrown. → Task 1 `takes`, Task 3 `prac-go`.
2. **A song name the coach half-remembers** ("twinkle twinkle", "ode to joy!"): case- and punctuation-insensitive match on `songList()` names; unknown names give an error result listing the real names. → Task 2 `go`.
3. **She leaves mid-activity** via `#back` or ✕ (Catch the Star has no end): she still returns to the coach with "stopped early" in the result, and the mic stops. → Task 2 `back`.
4. **Take a bow on a coach-started end card**: goes Home, the away state is cleared, the next Home → coach opens a fresh chat. → Task 2 `back`.
5. **Minutes ran out or the coach was switched off while away**: Back to coach opens the sleeping owl (`coachSleepOpen`) or goes Home (off) instead of sending a turn. → Task 2 `back`.

---

### Task 1: Take ids in the context and `play_my_take`

**Files:**
- Modify: `index.html` (`COACH_TOOLS`, `COACH_SYS`, `coachContext`, `coachTool`, new `coachPlayTake`)
- Test: `tests/coach_test.py` new group `takes`; update `engine` (tool count 3 → 4 now, 6 after Task 2/3: assert the names list instead of a count)

**Interfaces:**
- Produces: tool `play_my_take` input `{take:string, start_s:number, length_s:number}`; `coachPlayTake(inp, live): Promise<{err:boolean, txt:string}>`; `coachFindTake(id:string): Promise<savedTake|null>` (matches `String(t.id)`; the literal `"current"` means `CK.S`'s take: `CK.S.id` if saved, else plays `CK.S` directly). `window.__ckPlay` = last `{take, start, len}` played, for tests.
- Context: the "Recent saved takes" line lists each with `id <t.id>` and its length in seconds; the current take shows `id current`.

- [ ] **Step 1: Write failing test `takes`**: put two saved takes in IndexedDB (reuse `recordings_test`'s way of singing, or inject `tkPut` records with a short generated `audio` WAV buffer); open the coach from Home with a mocked API whose first reply calls `play_my_take` `{take:"<id>",start_s:1,length_s:30}` then text. Assert: the first request's system/context text contains `id <id>`; `window.__ckPlay` = `{take:<id>, start:1, len:6}` (clamped to 6 s; `start_s` clamped into `[0, dur-0.5]`, `length_s` into `[0.5, 6]`); the second request's first user block is a `tool_result` for it without `is_error`; a reply naming an unknown id yields `is_error:true` and text containing `not found`; a take with no audio yields `is_error:true` and `no sound`. Captions have no digits.
- [ ] **Step 2: Run** `python3 tests/coach_test.py takes` → FAIL.
- [ ] **Step 3: Implement.** Tool description: "Play part of one of her saved takes (her own voice) so she can hear something you are talking about, e.g. the shaky note. Use the take ids from the context and the held-note times; keep it short." `coachPlayTake` waits for `coachQuiet()`, decodes with `takeBuffer({blob:tkBlob(t)})`, plays `src.start(0,start,len)` with the take's gain (same as `notesPlay`), raises `muteUntil`, resolves when it ends (or `live()` goes false: stop the source). `COACH_SYS` gains one paragraph on the three new tools: ask her first in words, then call the tool; the app shows the big confirm itself.
- [ ] **Step 4: Run** `python3 tests/coach_test.py takes engine` → PASS.
- [ ] **Step 5: Commit** `feat(coach): play_my_take and take ids in the context`.

### Task 2: Going away and coming back (`open_activity`, confirm, Back to coach)

**Files:**
- Modify: `index.html` (coach screen DOM `#ckGo`; `COACH_TOOLS`; `coachTool`; `coachAfter`; new `coachGo`, `coachReturn`, `coachResult`, `coachScreen`; `goHome`; `winClick`; end cards in `phraseNext`, `karaFinish`, `warmDone`; `#back` listener)
- Test: `tests/coach_test.py` new groups `go`, `back`

**Interfaces:**
- Consumes: `coachPlayTake` names from Task 1 only for the tool list.
- Produces:
  - tool `open_activity` input `{kind:"rehearsal"|"showtime"|"catch_star"|"warmup", song:string}` (`song` is `""` unless rehearsal/showtime). Bad or missing song → non-terminal error result listing `songList()` names. Valid → terminal, `CK.go={kind, i?, label}`, tool_result `"Asked her. You will hear what she chose."` into `CK.pend`.
  - `#ckGo` box (hidden by default) with `#ckGoT` (picture + theater name + song name, no digits), `#ckGoYes` "Let's go!" (b-red) and `#ckGoNo` "Not now" (b-white), both ≥60 px; shown by `coachUI` when `CK.go && !CK.busy`; the mic, Type and replies hide while it shows.
  - `#ckGoNo` → `CK.go=null`, `coachTurn('(She tapped Not now.)').then(coachAfter)`.
  - `coachGo()` (on `#ckGoYes`): `coachUnlock()`, copy `{msgs,pend,turns,ctx,lines,id,from,S}` of `CK` plus `kind,label,t0` into `CKA` after `coachOff()`, then start: rehearsal `go('song')` then `songStart(i)`; showtime `go('kara')` then `karaStart(i)`; catch_star `go('game')`; warmup `go('warm')`. (Await `go()` before starting the song.) `window.__cka` mirrors `CKA` (null when not away).
  - `goHome()` sets `CKA=null` (so Take a bow and any home exit end the away state). `coachReturn` reads `CKA` before calling `goHome`.
  - `coachResult(): string`: one plain-English line for the model, e.g. `Rehearsal of Twinkle: finished, 2 of 3 stars, caught 4 of 6 phrases.`; Showtime: stars plus the card's good rows and tip (`SHOW.r.card`); Catch the Star: `caught N stars`; Warm-up: steps done from `WU.log`; anything not at its end card: `stopped early` plus what was done so far.
  - `coachReturn()`: result = `coachResult()`; saved = `CKA`; `goHome()`; mode = `coachMode()`: `off` → stay Home; `hold`/`limit` → `coachSleepOpen(mode)`; `ready` → `coachScreen()` (the UI part of `coachOpen`, factored out), restore saved fields into `CK` (new `run`, state idle), then `coachTurn('(<name> is back. ' + result + ')').then(coachAfter)`.
  - End-card helper `coachCardBtns(): btn[]` → `CKA?[['ckback','🦉 Back to coach','b-sun']]:[]`, prepended to the buttons in `phraseNext`, `karaFinish`, `warmDone` (and Task 3's `pracDone`); where a card already offers `['coach','🦉 Talk to my coach']`, that entry is left out while `CKA` is set. `winClick` routes `ckback` → `coachReturn()` (Home if `CKA` is null).
  - `#back` click → `CKA ? coachReturn() : goHome()`.

- [ ] **Step 1: Write failing test `go`**: mocked reply calls `open_activity {kind:"rehearsal",song:"twinkle twinkle!"}` → after the turn `#ckGo` is visible, its text names Rehearsal and Twinkle, no digits, `#ckMic` hidden, buttons ≥60 px. `#ckGoNo` → next request starts with the tool_result, then text `(She tapped Not now.)`; `#ckGo` hidden. Again with `song:"Baby Shark"` → that request's tool_result has `is_error:true` listing `Twinkle`, and no confirm shows. Again valid then `#ckGoYes` → `#stage` visible, Rehearsal running Twinkle (`window.__song` song name), `window.__cka.kind=='rehearsal'`, and no request was sent while away. Same for `catch_star`, `warmup`, `showtime` (Cuckoo).
- [ ] **Step 2: Write failing test `back`**: (a) Rehearsal from the coach sung to the end with the `songs_test` singer → the end card's first button is `🦉 Back to coach`, Encore! and Take a bow still there; tap it → `#coach` visible, the next request has the earlier messages, the pending tool_result first, then text containing `back` and `stars`; (b) Catch the Star from the coach, catch one, tap `#back` → coach screen, text contains `caught`; (c) Take a bow on a coach-started card → Home, `window.__cka` null; (d) Rehearsal started from Home by hand → its end card has no Back to coach, `#back` goes Home; (e) away, then set today's `pc.coachDay` to the limit, tap Back to coach → sleeping owl, no request sent; (f) chat transcript after the return is one chat (same `id`) holding lines from before and after.
- [ ] **Step 3: Run** `python3 tests/coach_test.py go back` → FAIL.
- [ ] **Step 4: Implement** per the Interfaces above.
- [ ] **Step 5: Run** `python3 tests/coach_test.py go back engine screen quit limits` and `python3 tests/run_all.py songs karaoke warmup theater` → PASS.
- [ ] **Step 6: Commit** `feat(coach): open_activity with a confirm, Back to coach, the result goes back to the coach`.

### Task 3: `start_practise`, docs

**Files:**
- Modify: `index.html` (`COACH_TOOLS`, `coachTool`, `coachGo`, `coachResult`, `pracQuit`, `pracDone`, the take cards' coach button), `CLAUDE.md` (Screens → Vocal Coach, Testing → coach groups), `docs/PROJECT_BRIEF.md` (roadmap: step 2 shipped)
- Test: `tests/coach_test.py` new group `prac-go`

**Interfaces:**
- Consumes: `CK.go`, `CKA`, `coachGo`, `coachReturn`, `coachCardBtns`, `coachFindTake` (Tasks 1–2).
- Produces: tool `start_practise` input `{take:string}`. Not a saved Spotlight take, not found, or `practicePick` gives nothing → non-terminal error result (`not found` / `not a Spotlight take` / `no note to practise`). Valid → terminal, `CK.go={kind:'prac', take:t, label:'Practise it!'}`. On Let's go: `showTake(tkTake(t), tkBlob(t))`, `SHOW.id=t.id`, set `WCR` to that take's card (the `shelfShow` card, whose coach entry is now Back to coach), `go('sing')` awaited, then `pracStart()`. `pracQuit()` with `CKA` → `coachReturn()`. `pracDone` card gets `coachCardBtns()` first. `coachResult` for prac: tries hit (`PR.hits` of 3), pattern notes lit, or stopped early.

- [ ] **Step 1: Write failing test `prac-go`**: save a pitchy Spotlight take (as `practise_test` builds one) so `practicePick` picks a note; mocked reply calls `start_practise {take:"<id>"}` → confirm names Practise it!; Let's go → `window.__prac` running; sing the drill with the `practise_test` singer → end card first button Back to coach → coach screen, request text mentions practice and the tries; again, ✕ (`#pquit`) mid-drill → coach screen, text contains `stopped early`; `start_practise` with a Showtime take id → `is_error` `not a Spotlight take`; with an in-tune take → `no note to practise`.
- [ ] **Step 2: Run** `python3 tests/coach_test.py prac-go` → FAIL.
- [ ] **Step 3: Implement** per Interfaces; update `CLAUDE.md` (Vocal Coach entry: step 2 behaviour, `CKA`/`window.__cka`, `#ckGo`, Back to coach; Testing: groups `takes go back prac-go`) and `docs/PROJECT_BRIEF.md` (Vocal Coach step 2 shipped; iPad checks: her clip audible after the coach speaks, Back to coach flow).
- [ ] **Step 4: Run** `python3 tests/coach_test.py` (all groups) and `python3 tests/run_all.py practise recordings` → PASS.
- [ ] **Step 5: Commit** `feat(coach): start_practise; docs for coach step 2`.
