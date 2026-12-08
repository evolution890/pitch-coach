# Vocal Coach, step 1 (the coach talks) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Piper can open a Vocal Coach from Home or from a Spotlight/Showtime! report card and hold a short spoken conversation with Claude about her singing; the coach can play notes to demonstrate; Justin controls it and reads every chat in Backstage.

**Architecture:** All in `index.html` (one file, no build). A new kid screen `#coach` (theater look) talks to the Claude Messages API with raw streaming `fetch` using Justin's key from Backstage. A small engine (`coachTurn`) runs the request/tool loop; speech in is `webkitSpeechRecognition`/`SpeechRecognition` (hold to talk), speech out is `speechSynthesis`, captions always shown. Step 2 (a later plan) adds `play_my_take`, `start_practise`, `open_activity` and returning to the coach.

**Tech Stack:** vanilla JS, Web Speech API, Claude Messages API (SSE), Playwright tests in Python with the API mocked by `page.route`.

**Spec:** `docs/superpowers/specs/2026-12-08-vocal-coach-design.md`

## Global Constraints

- Kid screens: no digits, cents or charts; buttons 60–72 px tall; Fredoka text; encouraging words; theater look (cream captions, gold, Limelight title "Vocal Coach").
- Her singing audio never leaves the device. Only text goes to `https://api.anthropic.com/v1/messages`.
- The key is stored in `localStorage['pck.key']` (outside `pc.`, so `backupData()` never includes it) and is never logged or rendered unmasked.
- Request headers: `x-api-key`, `anthropic-version: 2023-06-01`, `anthropic-dangerous-direct-browser-access: true`, `content-type: application/json`, `anthropic-beta: server-side-fallback-2026-07-01`. Body: `model` (from settings, default `claude-opus-5-5`; other choice `claude-sonnet-5-5`), `max_tokens: 1024`, `stream: true`, `output_config: {effort: "low"}`, `fallbacks: "default"`, system blocks with `cache_control: {type: "ephemeral"}` on the last one. No `thinking` field.
- Settings `pc.coach` = `{on:false, name:'', mins:15, turns:20, model:'claude-opus-5-5'}`. Usage `pc.coachDay` = `{d:'YYYY-MM-DD', s:<seconds>}`. Pause `pc.coachHold` = `{why:'worry'|'throat', t:<ms>}` or absent. Chats `pc.chats` = newest first, max 30: `{id:<ms>, from:'home'|'sing'|'kara', lines:[{who:'her'|'coach', t:<text>, flag?:'worry'|'throat'}]}`.
- Coach replies on screen and in speech have no digits: the client strips any digit run from captions before showing/speaking (safety net; the prompt also forbids numbers).
- Theater names are used on kid screens (`NAMES`); add `coach:'Vocal Coach'`.

## Review Focus

1. **Speech recognition missing or erroring** (Home Screen web app on iOS): the 🎤 button must be replaced by the Type button and replies; no dead button. → Task 3 test `fallback`.
2. **Network/key/limit failure mid-chat** (401, 429, 529, offline, malformed SSE): sleeping owl "Your coach is resting. Ask a grown-up to check Backstage.", the exact error in Backstage, nothing thrown. → Task 2 test `errors`.
3. **She taps 🎤 while the coach is still talking**: speech stops, the new turn starts; an older in-flight reply must not speak over the new one (run token). → Task 3 test `interrupt`.
4. **Leaving mid-reply** (✕ while streaming/speaking): fetch aborted, speech cancelled, detector unmuted, the partial chat still saved. → Task 3 test `quit`.
5. **No range / no takes yet** (coach from Home on a fresh iPad): context says so, nothing throws. → Task 2 test `context-empty`.

---

### Task 1: Backstage Vocal Coach settings and the key

**Files:**
- Modify: `index.html` (new band in `#grown` after Backup; home `.tops` gets `#coachBtn`; JS near the backup code)
- Test: `tests/coach_test.py` (new; groups run by name like `theater_test.py`: `python3 tests/coach_test.py setup`)

**Interfaces:**
- Produces: `coachKey(): string` (`''` if none), `coachCfg(): {on,name,mins,turns,model}` (defaults merged), `coachReady(): boolean` (on, key present, not paused, minutes left today), `coachRender()` (shows/hides `#coachBtn` and the card buttons' availability; called from home render and `renderGrown`). DOM ids: `#ckKey` (password input), `#ckSave`, `#ckTest`, `#ckOut`, `#ckOn` (On/Off toggle button like `#sfxOn`), `#ckName`, `#ckMins`, `#ckTurns`, `#ckModel` (select), `#ckChats` (Task 4), `#coachBtn` on Home.

- [ ] **Step 1: Write failing test `setup`** in `tests/coach_test.py` (reuse `INIT`, `URL` from `songs_test`, the `grown()` helper from `backup_test`):
  - fresh page: `#coachBtn` hidden.
  - Backstage: fill `#ckKey` with `sk-test-123`, click `#ckSave`, click `#ckOn` → `localStorage['pck.key']=='sk-test-123'`, `pc.coach.on==true`, `#ckKey` value is masked (input type `password`), back Home → `#coachBtn` visible and ≥60 px tall, its text has no digits.
  - `#ckTest` with a mocked API (route `https://api.anthropic.com/**` → 200 SSE "Hi!") → `#ckOut` contains `Works`; with a 401 mock → `#ckOut` contains `401` and `key`.
  - Save a backup (as `backup_test`) → the file's `data` has `coach` but no key string `sk-test-123` anywhere in the file.
  - Print `PASS setup` or `FAIL setup: ...`; exit 1 on any FAIL.
- [ ] **Step 2: Run** `python3 tests/coach_test.py setup` → FAIL (`#coachBtn` / `#ckKey` missing).
- [ ] **Step 3: Implement** the band "Vocal Coach" in Backstage: short how-to (create a key at console.anthropic.com → API keys; set a monthly spend limit under Billing/Limits, e.g. $5), key field + Save + Test (Test sends a 16-token non-streaming request and shows `Works` or `Didn't work (<status>): <api error message>`), On/Off, her first name, minutes per day (5/10/15/20/30), turns per chat (10/20/30), model select (Opus 5.5 "best", Sonnet 5.5 "faster"). Home: `#coachBtn` in `.tops` beside Playbill, owl icon + "Vocal Coach".
- [ ] **Step 4: Run** `python3 tests/coach_test.py setup` → PASS; `python3 tests/run_all.py backup theater` → pass.
- [ ] **Step 5: Commit** `feat(coach): Backstage settings, key outside backup, Home button`.

### Task 2: The coach engine (context, prompt, streaming, tools, errors)

**Files:**
- Modify: `index.html` (new JS block "Vocal Coach engine")
- Test: `tests/coach_test.py` groups `engine`, `errors`, `context-empty`

**Interfaces:**
- Consumes: `coachKey()`, `coachCfg()` (Task 1); `analyze`, `stats`, `takeCard`/`r.card`, `practicePick`, `karaScore` result `r.ks`, `store`, `NN`, `nm`, `songList`, `tkAll` (existing).
- Produces:
  - `COACH_SYS: string` — the system prompt (rules from the spec's "How the coach behaves", the app glossary, the honesty line, the tool guidance, "about 40 words, end with a question or offer, never digits").
  - `coachContext(from: 'home'|'sing'|'kara', S?: SHOW-like {r,...}): Promise<string>` — plain-text facts: name or "friend", age 8, range and home key as note names, song zone, current take (card good rows + tip text, key, drift word, pitch level, scoops, wobble word, notes outside key, practice note and why, held-note list) when `S` given, last 5 saved takes (kind, song, stars, card tip), last 15 history lines, stars, sticker count, song names. Grown-up numbers allowed here.
  - `CK` state object = `window.__coach`: `{msgs:[], run:0, busy:false, state:'idle'|'listening'|'thinking'|'talking'|'resting'|'paused', caption:'', replies:[], from, err:'', turns:0, log:[] /* requests sent, for tests */}`.
  - `coachTurn(text: string): Promise<void>` — appends the user turn (prefixed with any pending `tool_result` blocks), streams the reply, speaks sentences as they complete via `coachSay(sentence)` (Task 3 supplies it; a no-op stub until then), executes tools, loops while `stop_reason==='tool_use'` and a non-terminal tool ran; stops at terminal tools.
  - Tools (JSON schema, `strict: true`): `play_notes {notes: string[] (1–8 note names like "C4","F#4","Bb3"), detune_cents?: integer −50..50, beats?: number 0.5..2}` (non-terminal: plays with `tone(m+detune/100, …)` at 0.5 s × beats each, clamped F3–C6, mutes the detector for its length, returns `"played"`); `show_replies {replies: string[] (1–3, each ≤ 5 words)}` (terminal: sets `CK.replies`); `flag {why: "worry"|"throat"}` (terminal: Task 4 acts on it; here just records it).
  - `coachErr(status:number|null, msg:string)` sets `CK.state='resting'`, `CK.err`, and stores `{t, status, msg}` in `pc.coachErr`.
- [ ] **Step 1: Write failing tests**:
  - `engine`: mock route returns, for request 1, SSE text "Great singing today! Listen to this." + `tool_use play_notes {notes:["D4","E4"]}` (`stop_reason: tool_use`); for request 2, text "That was your home note and the next one. Want to try?" + `show_replies {replies:["Yes!","What's a key?"]}`. Call `coachTurn('hi')` (inject via script tag as in `take_test.py`). Assert: 2 requests; request 1 has the headers above, `model=='claude-opus-5-5'`, `stream==true`, a system block containing `40 words`, a context mentioning `D4` home (state from `backup_test.STATE`); request 2 contains a `tool_result` for the `play_notes` id; `window.__played` got two notes; `CK.replies` equals the two strings; no digits in `CK.caption`.
  - `context-empty`: fresh storage → `coachContext('home')` resolves, contains `not measured`, no exception.
  - `errors`: 401 → `CK.state=='resting'`, `pc.coachErr.status==401`; 529 → resting; `route.abort()` → resting with status null; SSE `event: error` mid-stream → resting; refusal `stop_reason:"refusal"` → caption "Let's try that another way!" and state `idle`, not resting.
- [ ] **Step 2: Run** `python3 tests/coach_test.py engine errors context-empty` → FAIL.
- [ ] **Step 3: Implement** the engine. SSE parsing: read `response.body` with a `TextDecoder`, split on blank lines, handle `content_block_start` (text / tool_use), `content_block_delta` (`text_delta`, `input_json_delta`), `content_block_stop` (parse tool JSON with `JSON.parse` in try/catch → error tool_result), `message_delta` (`stop_reason`), `error`. Sentence split on `.!?` followed by space/end. Abort with `AbortController` stored on `CK`; every async step checks `run===CK.run`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(coach): engine with context, streaming, play_notes and replies`.

### Task 3: The coach screen, voice in and out, fallback

**Files:**
- Modify: `index.html` (new `<section id="coach" class="screen" hidden>`, CSS, JS; report-card buttons at the Sing Along card (`curtainCall` near line 581), the shelf card (near 693, both kinds), and the Karaoke card (where `karaCard` result is shown, near 989); `winClick` handles `coach`)
- Test: `tests/coach_test.py` groups `screen`, `fallback`, `interrupt`, `quit`

**Interfaces:**
- Consumes: Task 2 `coachTurn`, `CK`, `coachContext`; `SHOW` for the take.
- Produces: `coachOpen(from: 'home'|'sing'|'kara')` (opens the screen, resets `CK`, sends an opening turn `"(She just opened the coach from …)"` marked hidden so it isn't captioned as hers), `coachClose()`, `coachSay(sentence)` (queue to `speechSynthesis`, prefers an enhanced `en-*` voice, rate 0.95; captions update per sentence), `coachListenStart()` / `coachListenEnd()` (hold-to-talk on `#ckMic` via pointerdown/pointerup; interim text shown small; on end, final text → `coachTurn`), DOM ids `#ckMic`, `#ckType`, `#ckIn` (text box), `#ckSend`, `#ckReplies` (buttons `.ckr`), `#ckCap` (caption), `#ckOwl`, `#ckX`. Card button `['coach','🦉 Talk to my coach','b-sun']` shown only when `coachReady()`.
- [ ] **Step 1: Write failing tests** (stub `window.webkitSpeechRecognition` with a fake whose `start()` emits `result` "why do I go flat" on `stop()`; stub `speechSynthesis.speak` to record utterances and fire `onend` after 50 ms):
  - `screen`: with key and settings, Home → `#coachBtn` → title "Vocal Coach", owl visible, mocked reply captioned and spoken (utterance texts recorded), reply buttons shown (each ≥60 px); hold `#ckMic` 500 ms → request contains "why do I go flat"; tapping a `.ckr` sends its text; no digits in `#coach` text; every button ≥60 px. Sing Along card (via a synthetic take as in `practise_test.py`) shows `🦉 Talk to my coach` and its first request's context includes that take's tip text; Karaoke card likewise with `from:'kara'`. Screenshot `/tmp/coach/coach-ipad.png` at 1024×768 and `coach-phone.png` at 390×844.
  - `fallback`: no `SpeechRecognition` → `#ckMic` hidden, `#ckType` visible; typing + `#ckSend` sends; recognition `error` event → same fallback.
  - `interrupt`: while the mocked reply is slow (delay 1.5 s), press `#ckMic` → `speechSynthesis.cancel` called, the old run's text never captioned after the new turn starts.
  - `quit`: `#ckX` mid-stream → screen Home, fetch aborted, no further utterances, `CK.state=='idle'`. (Task 4 extends this group to check the partial chat was saved.)
- [ ] **Step 2: Run** `python3 tests/coach_test.py screen fallback interrupt quit` → FAIL.
- [ ] **Step 3: Implement** the screen (stage backdrop via CSS, owl SVG in the theater style, cream caption panel like the surtitle panel, 🎤 72 px round button labelled "Hold to talk", replies row, Type button, ✕ "Take a bow"). The detector is not running on this screen; mute it anyway while speaking (`muteUntil`) in case the mic is open. `goHome` and `show()` callers stop the coach.
- [ ] **Step 4: Run** → PASS; `python3 tests/run_all.py theater recordings karaoke practise` → pass (new card button must not break button-order checks; update those checks only where they assert the exact list, adding the coach button).
- [ ] **Step 5: Commit** `feat(coach): Vocal Coach screen with hold-to-talk, captions, fallback`.

### Task 4: Limits, worry/throat pause, transcripts, report

**Files:**
- Modify: `index.html`
- Test: `tests/coach_test.py` groups `limits`, `flag`, `chats`

**Interfaces:**
- Consumes: Tasks 1–3.
- Produces: `coachTick(dt)` (adds seconds to `pc.coachDay` while `#coach` is visible; at `mins` the coach finishes the current reply, says "That's our time for today! See you tomorrow, superstar!", and closes to the sleeping owl), turn cap (at `turns` user turns: a hidden instruction asks the coach to wrap up in one reply, then the 🎤 and replies hide and "See you next time!" shows with Take a bow), `coachFlag(why)` (saves `pc.coachHold`, marks the line, ends with the card "Let's go find a grown-up to talk to." and a single Take a bow), `coachSaveChat()` (on close), Backstage `#ckChats` list (flagged chats first and highlighted, then newest; each shows date, where it started, lines), a **Resume the coach** button `#ckResume` shown when `pc.coachHold` is set (opening Backstage shows the flagged turn at the top; Resume clears the hold), the Claude report line `Vocal Coach: N chats this week, M flagged` (grown-up text, digits fine).
- [ ] **Step 1: Write failing tests**:
  - `limits`: `pc.coach.mins=5` and `pc.coachDay={d:today,s:299}` → after 2 s on the screen the goodbye shows and `#coachBtn` shows the sleeping state; next day (`d` = yesterday) it's ready again. `turns=2` → after 2 sends, `#ckMic` hidden, "See you next time!" shown.
  - `flag`: mock reply with `flag {why:'worry'}` → card "Let's go find a grown-up to talk to." shown; `pc.coachHold.why=='worry'`; Home `#coachBtn` sleeping; Backstage shows the flagged line at the top of `#ckChats` and `#ckResume`; Resume → `pc.coachHold` absent, button ready.
  - `chats`: two chats → `pc.chats` has 2 newest first with `from` and lines; 31 chats → length 30; Claude report contains `Vocal Coach:`; `quit` group now also asserts the partial chat was saved.
- [ ] **Step 2: Run** `python3 tests/coach_test.py limits flag chats quit` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `python3 tests/coach_test.py` (all groups) → PASS.
- [ ] **Step 5: Commit** `feat(coach): daily limit, turn cap, grown-up pause, transcripts`.

### Task 5: Docs and full verification

**Files:** `CLAUDE.md` (How it's built: `pck.key`, `pc.coach`, `pc.coachDay`, `pc.coachHold`, `pc.chats`, `pc.coachErr`; Screens: Vocal Coach; Testing: `coach_test.py`), `docs/PROJECT_BRIEF.md` (principle 4 wording: singing audio never leaves the device, the coach sends her spoken words as text; What's built; roadmap check items), `docs/superpowers/plans/` (this file).

- [ ] **Step 1:** Update the docs.
- [ ] **Step 2:** `python3 tests/run_all.py` → all suites pass (paste the summary line in the PR).
- [ ] **Step 3:** Commit `docs(coach): CLAUDE.md, brief`; push; open the PR with the template; iPad checks listed (speech recognition in the Home Screen app, voice quality, reply speed, transcripts, spend limit set).
