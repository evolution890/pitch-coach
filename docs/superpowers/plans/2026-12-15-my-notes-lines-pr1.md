# My notes lines (PR 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace My notes' bubbles with a line-by-line page (her voice per line, a picture per note, one tip or praise per line) for Spotlight and Showtime takes, with the new clean-start / steady-middle / clean-finish checks and one fairer wobble measure.

**Architecture:** Pure measuring functions (`analyze` additions, `noteLines`) feed a rebuilt `notesOpen` that renders rows into the existing `#win` card. Playback reuses `takeBuffer`. Grown-ups' room and the Claude report read the same `noteLines` result. Sing it again is PR 2 (separate plan); no button for it in this PR.

**Tech Stack:** single `index.html` (inline JS/CSS), Playwright Python tests.

**Spec:** `docs/superpowers/specs/2026-12-15-my-notes-lines-design.md`

## Global Constraints

- Kid screens: no digits, cents or charts; Fredoka; buttons ≥ 60 px tall; encouraging words only.
- Theater look: cream card, gold accents (`--gold`), existing `.winbox` card.
- Notes outside her key (`n.out`) are drawn plain (🎵) and never judged or tipped.
- One wobble measure everywhere: `wobM` replaces `wob` in `shakyN`, `practicePick`, `an.wob`, grown-ups and report.
- `python3 tests/run_all.py` must pass; new suite `tests/mynotes_test.py` prints `PASS` or `FAIL ...` lines and exits 1 on failure, and is picked up by `run_all.py`.

## Review Focus

1. A take with one long phrase and no pauses (Twinkle sung without breaths): lines split at most 8 notes, never a one-note line. → Task 2 test `long_phrase`.
2. A take whose only held notes are outside her key, or under 0.3 s: My notes opens with the friendly summary and no crash. → Task 4 test `empty_lines`.
3. A slide into the next note at a note's end is not wobble and not a sag. → Task 1 test `slide_not_wobble`.
4. Tapping ▶ on a second row while the first is playing stops the first. → Task 4 test `play_switch`.
5. A saved Showtime take from before this PR (has `ks` without `lines`) opens My notes. → Task 4 test `old_showtime`.

---

### Task 1: Per-note wobble (`wobM`) and sag in `analyze`

**Files:** Modify `index.html` (`analyze`, `WOBN`/`shakyN`, `pracFor`, grown-ups held notes, compare table, Claude report lines ~1448–1515, 1590, 1610, 1629, 1774–1777). Create `tests/mynotes_test.py` (group `measure`). Modify `tests/take_test.py`, `tests/practise_test.py` only where an expectation tied to old `wob` changes.

**Interfaces:**
- Produces on each `an.notes[j]`: `wobM: number|null` (cents; null when the middle is under 0.3 s), `sag: boolean|null` (null when note < 0.4 s), `fin0: number` (time the tail check ended). `an.wob` = mean of non-null `wobM`. `const WOBM=20`; `shakyN(n)` = `n.offc||n.hunt||(n.wobM!=null&&n.wobM>WOBM)`.
- Test harness in `mynotes_test.py`: `PHR(o)` JS generator → pts every 25 ms: phrases `o.ph` = list of lists of `[midi, beats]`, 0.5 s/beat, 0.5 s silence between phrases, 0.08 s silence between notes; per-note effects by `"p,n"` key in `o.fx`: `scoop` (first 0.18 s glide from −100 cents), `sag` (last 0.25 s falls linearly to −70 cents), `wob` (±40 cents, 6 Hz, whole note), `low` (−35 cents), `slide` (last 0.06 s glides to the next note's pitch, no silence gap). Small ±3 cent noise, seeded.

- [ ] **Step 1: Write failing tests** in `mynotes_test.py` group `measure` (inject via `add_script_tag` like `practise_test.run`):
  - `clean`: Twinkle phrase 1 + 2 in D, no fx → every note ≥0.4 s has `wobM<12` and `sag===false`.
  - `wobble`: fx `wob` on one note → its `wobM>20`, and `shakyN` true; the old-style slide case below stays false.
  - `sag_detected`: fx `sag` on a 1 s note → `sag===true`, `wobM<=20`.
  - `slide_not_wobble`: fx `slide` on 4 consecutive notes → none has `wobM>20` or `sag`.
  - `card_wobble_tip`: wobble on 4 notes → `takeCard(r).tip[0]==='🕯️'` or a pitchy/higher-priority tip; clean take → `card.good` may contain 🕯️.
- [ ] **Step 2: Run** `python3 tests/mynotes_test.py measure` → expect FAIL (`wobM` undefined).
- [ ] **Step 3: Implement.** In `analyze`, for notes ≥ 0.4 s: middle = points from `t0+0.15` to `t1−0.2`, errors `(q−k)*100`; fit least-squares line over time, `wobM` = RMS of residuals (null if middle < 0.3 s or ≤ 3 points). Tail: points in the last 0.25 s of the note **plus** following voiced points up to 0.25 s after `t1` while `q` stays within 1.2 semitones below `k` and not closer to another note's `k` that starts within 0.1 s; `sag` = (median of the last 0.1 s of that tail − `c`) ≤ −35. Replace every `n.wob`/`WOBN` use (list in Files) with `wobM`/`WOBM`; `an.wob` = mean `wobM`. Remove `s.wob`.
- [ ] **Step 4: Run** `python3 tests/mynotes_test.py measure` → PASS; then `python3 tests/run_all.py take practise karaoke` → PASS (adjust only expectations that named the old `wob` threshold; say which in the commit).
- [ ] **Step 5: Commit** `My notes: middle-only wobble (wobM) and sag per note`.

### Task 2: `noteLines` for Spotlight takes

**Files:** Modify `index.html` (new code beside `notesList`). Test: `tests/mynotes_test.py` group `lines`.

**Interfaces:**
- Consumes: Task 1 fields; `an.notes` `scoop`, `hunt`, `offc`, `c`, `out`, `k`.
- Produces: `noteLines(r) -> Line[]` (cached on `r.an.lines`; `[]` when no analysis), `Line = {t0, t1, notes:[{i, t0, t1, k, pic, clean}], clean:boolean, tip:[emoji,text]|null, praise:string|null}`; `pic ∈ 'star'|'frog'|'up'|'down'|'wob'|'sag'|'plain'`; `const PIC={star:'⭐',frog:'🐸',up:'⬆',down:'⬇',wob:'〰️',sag:'🎈',plain:'🎵'}`; `linesSummary(L) -> string`; `const LTIP` (copy below).
- Rules (from spec §1–§3): notes = held ≥ 0.3 s. New line when next.t0 − prev.t1 ≥ 0.35 or the pts between them hold a ≥ 0.25 s unvoiced run. Lines over 8 notes split at their biggest gap (recursively). A line of 1 note merges into the closer neighbour in time unless it's the only line. `t0` = first note − 0.15, `t1` = last note + 0.25 (clamped to 0..dur). pic priority: `out`→plain; `scoop||hunt`→frog; `offc`→ `c<0`?up:down; `wobM>WOBM`→wob; `sag`→sag; else star. clean = pic==='star'. Line clean = at most one non-star judged note and the longest note is not frog/up/down. Tip = most common problem pic in the line, ties by order frog, up, down, wob, sag.
- Copy (exact): `LTIP={frog:['🐸','Land right on it, like a bird on a branch!'],up:['🎈','Aim a little higher, like a floating balloon!'],down:['🤫','Sing it softer and a little lower.'],wob:['🕯️','Hold it still, like a candle flame.'],sag:['🎈','Keep your air going to the end!'],tuneUp:['⬆','This line goes higher. Reach up a little!'],tuneDn:['⬇','This line goes lower. Sink down a little!']}`; praise rotates `['Clean and steady!','Right in the middle!','Beautiful landing!']` by line index; summary by clean share of judged notes: ≥.7 `So many clean notes!`, ≥.4 `Lots of clean notes!`, else `Let’s make some notes even cleaner!`.

- [ ] **Step 1: Write failing tests** (group `lines`):
  - `three_lines`: 3 phrases of 4 notes; phrase 2 fx `sag` on its last 2 notes, phrase 3 fx `scoop` on 2 notes → 3 lines; line 1 clean with praise; line 2 tip `LTIP.sag`, last notes pic `sag`; line 3 tip `LTIP.frog`.
  - `long_phrase`: one phrase of 14 notes (Twinkle, no rests) → every line has 2–8 notes, total notes 14.
  - `low_line`: phrase fx `low` on 3 of 4 notes → tip `LTIP.up`, pics `up`.
  - `summary`: clean take → `So many clean notes!`; no digit in any tip/praise/summary.
- [ ] **Step 2: Run** `python3 tests/mynotes_test.py lines` → FAIL.
- [ ] **Step 3: Implement** `noteLines`, `linesSummary`, `PIC`, `LTIP` per the rules above.
- [ ] **Step 4: Run** group `lines` → PASS.
- [ ] **Step 5: Commit** `My notes: split a take into lines with a picture per note`.

### Task 3: `noteLines` for Showtime takes

**Files:** Modify `index.html` (`karaScore` keeps per-note window data needed; `noteLines` branch on `r.mel`). Test group `kara`.

**Interfaces:**
- Consumes: `r.ks.notes[j]` `{m,t0,t1,ph,hit,sang,err,c}`; `r.pts`; `ks.shift`.
- Produces: same `Line` shape; cached on `r.ks.lines`. Lines = groups of `ks.notes` by `ph`. For each note, from her pts in `[t0+0.05, t1+0.3]` with error `e = fold(karaErr(m, n.m) − shift)` (cents): `land` = median of the first 0.12 s of voiced points, start clean if `c==null || |land−c|<30`; `wobM`/`sag` by Task 1's method on that window; `trail` = voiced points end ≥ 0.3 s before `n.t1` while ≥ 0.15 s were sung. pic: not `sang` → plain; not `hit` → `err<0`?up:down; frog; up/down by `offc`; wob; sag (sag or trail); star. Line tip: if more than half the line's sung notes are missed in one direction → `LTIP.tuneUp`/`tuneDn`, else Task 2's rule. Compute lazily in `noteLines` from `r.pts` + `r.ks` so old saved takes work (no `karaScore` storage change needed beyond what `ks.notes` already holds).

- [ ] **Step 1: Write failing tests** (group `kara`): build `r={pts,dur,mel,kara:'Cuckoo'}` + `r.ks=karaScore(r,notes)` with notes from `karaLine(SONGS[0],60)`; pts sung on the tune: (a) perfect → all lines clean, all star; (b) phrase 2 sung 2 semitones low → that line's tip `LTIP.tuneUp` and its notes `up`; (c) phrase 1 last note stops 0.5 s early → pic `sag`.
- [ ] **Step 2: Run** group `kara` → FAIL.
- [ ] **Step 3: Implement** the Showtime branch.
- [ ] **Step 4: Run** group `kara` → PASS.
- [ ] **Step 5: Commit** `My notes: Showtime lines with right-note direction`.

### Task 4: The lines page (`notesOpen`) and its buttons

**Files:** Modify `index.html` (`notesOpen`, `notesPlay` → `linePlay`, CSS `.bubs/.bub` → `.lines/.ln/.lnp/.lnb`, `winClick`, Showtime card `karaFinish` buttons, `shelfCard`). Modify `tests/practise_test.py` (My notes section B and the steady-take check now read rows), `tests/theater_test.py` (`bubbles_gold_ring` → row pictures' gold ring; report card fit with Showtime's extra button). Test group `page` in `mynotes_test.py`.

**Interfaces:**
- Consumes: `noteLines`, `linesSummary`, `PIC`, `practicePick`, `takeBuffer`, `SHOW`.
- Produces: rows `#winX .ln` (one per line) each with `button.lnp[data-w="lp<li>"]` (▶, ≥60 px) and note pictures `button.lnb[data-w="ln<li>_<ni>"]` (class `on` while that note plays, `pick` when it is the Practise it! note); row text `.lnt`. `window.__mn = {li, t0, t1, src:'voice'|'piano', playing:boolean}`. `linePlay(li, fromNote?)` stops any running line first (`MN.src.stop()`), mutes the detector for the span, lights pictures on a timer from the audio start time. No audio → plays each note's `k` on `piano()` with its length.
- Card buttons: Showtime curtain call and Showtime My recordings card get `['notes','🫧 My notes','b-white']` after 👀 Watch me!. My notes page buttons: `🎯 Practise it!` (only when `practicePick`), `Back`, `Take a bow`. Header `🫧 My notes`; `#winP` = `linesSummary`.

- [ ] **Step 1: Write failing tests** (group `page`, iPad 1024×768 and phone 390×844):
  - `rows`: the three-line take → 3 `.ln`, pictures match Task 2 pics, row 2 text = `LTIP.sag[1]`, no digits in `#win`.
  - `play_line`: click row 2's ▶ → `__mn` `{li:1, src:'voice'}`, `t0`/`t1` equal line 2's span ±0.01; within 1.5 s some `.lnb.on` in row 2 only.
  - `play_switch`: click row 1 ▶ then row 3 ▶ at once → `__mn.li===2`, no `.on` in row 1 after 300 ms.
  - `tap_note`: click row 3's second picture → `__mn.t0` = that note's t0 − 0.3.
  - `no_audio`: `SHOW={r,blob:null}` → ▶ gives `src:'piano'`.
  - `showtime_card`: a Showtime curtain call has `[data-w=notes]`; card fits without scrolling at 1024×768 and 768×1024 (last button bottom ≤ viewport).
  - `old_showtime`: a Showtime take object whose `ks` lacks `lines` opens My notes with ≥1 row.
  - `empty_lines`: a take of only out-of-key/short notes → page opens, summary shown, 0 or plain rows, no page error.
  - `buttons_60`: every button in `#win` ≥ 60 px tall except note pictures (≥ 44 px).
- [ ] **Step 2: Run** group `page` → FAIL.
- [ ] **Step 3: Implement** the page, `linePlay`, Showtime buttons; delete bubble code and CSS. Row layout: ▶ left, pictures wrap in the middle, text below pictures on phone and right on iPad; the list scrolls inside the card (`max-height:46vh`) so card buttons stay visible.
- [ ] **Step 4: Run** `python3 tests/mynotes_test.py page`, then `python3 tests/run_all.py practise theater recordings coach` → PASS.
- [ ] **Step 5: Commit** `My notes: line-by-line page with her voice per line`; save iPad/phone screenshots to `/mnt/project-files/my-notes/lines/`.

### Task 5: Grown-ups' room and report

**Files:** Modify `index.html` (grown-ups Last take section, held notes table, `Copy report for Claude`). Test group `grown` in `mynotes_test.py`.

**Interfaces:** Consumes `noteLines`. Produces a `#lines` table (columns: Starts at, Notes, Clean, Start/Middle/Finish problems, Tip shown) under Held notes; held notes table marks `sagged at the end` and `wobbly` from `wobM`; report block starting `Lines:` with one line per line: `0:04–0:07, 4 notes, 3 clean, finish sagged ×1, tip "Keep your air going to the end!"`.

- [ ] **Step 1: Failing tests:** three-line take → `#lines tr` count 3 (body), report contains `Lines:` and `sagged`, held notes table contains `sagged at the end`.
- [ ] **Step 2: Run** group `grown` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** group `grown` and `python3 tests/run_all.py grownups_layout` → PASS.
- [ ] **Step 5: Commit** `Grown-ups: lines table and report block`.

### Task 6: Docs, full run, review, PR

- [ ] Update `CLAUDE.md` (Screens: My notes rewrite incl. `noteLines`, `wobM`, `__mn`; Testing: `mynotes_test.py` groups), `docs/PROJECT_BRIEF.md` roadmap (My notes lines shipped, Sing it again next).
- [ ] `python3 tests/run_all.py` → all suites pass.
- [ ] Code review (superpowers:requesting-code-review) incl. design rules; fix findings.
- [ ] Push, open PR to `main` with the template; tell Justin what to check on the iPad (▶ plays the right stretch, pictures light in time, wobble/sag pictures match what he hears).
