# Theater look step 2: the stage on the singing screens — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Put Spotlight, Catch the Star, Rehearsal, Showtime and Audition on a painted theater stage (curtains, floor with footlights, spotlight on the bird), give the bird a top hat and bow tie, and restyle notes, bars, trail and words for the dark stage, without moving anything.

**Architecture:** One painter `stage(g,now,o)` in `index.html` draws the backdrop. Its static part (backdrop gradient, faint staff, curtains, floor, footlights) is pre-rendered to an offscreen canvas `ST.c` whenever the canvas size or the mode family (rocket / stage) changes; each frame blits it and adds the spotlight cone at the bird's x (skipped for Audition). `drawSky` and `drawKara` call it instead of filling their own gradient. Positions (`y()`, `noteX`, `birdX`, `KPPS`, lyric rows) are not changed.

**Tech Stack:** single-file `index.html` (inline JS, Canvas 2D), Playwright Python tests.

**Spec:** `docs/superpowers/specs/2026-12-07-theater-look-design.md` (Step 2 section)

## Global Constraints
- Game logic, scoring, thresholds and flows do not change; no new stored data.
- No digits, cents or charts added to kid screens; encouraging words.
- No per-frame blur filters; static parts pre-rendered.
- Curtains narrow: width `cw = Math.max(12, Math.min(40, W*.035))` per side; nothing a game needs to read sits under them (first bubble starts at `W*.16`, rocket stars at `W*.94`).
- Nothing copyrighted; drawings are original shapes.

## Review Focus
1. Phone width (390 px): curtains must not cover the rocket's gold stars on the right or the note-name labels on the left (labels move to `cw+8`).
2. Resize / rotate the iPad mid-song: the static layer must rebuild at the new size (no stretched or stale curtains).
3. Switching between Audition and another mode must rebuild the static layer (rocket has no spotlight, a night-sky backdrop).
4. Green "on it" glow must still read on the burgundy stage and under the spotlight.
5. Showtime words: the surtitle panel must not hide the next-line text or bars near the bottom.

---

### Task 1: stage painter on drawSky and drawKara

**Files:** Modify `index.html` (the sky section near `drawSky`, `drawKara`); Test `tests/theater_test.py` (new group `stage`).

**Interfaces:** Produces `const ST={c:null,key:'',builds:0,cw:0,floor:0,spot:null}; window.__stage=ST;` and `function stage(g,now,o)` with `o={spot:x|null,rocket:bool}`. `ST.floor` is the y where the floor strip starts (`H - Math.max(18,Math.min(34,H*.05))`), `ST.spot` the spotlight x drawn this frame or null.

- [ ] Step 1: tests in group `stage`: open Spotlight at 1024×768 and 390×844; after 600 ms check `__stage.builds>=1`, `__stage.cw` between 12 and 40; pixel at (cw/2, H/2) is velvet (r>90, r>2g); pixel at (W/2, H-4) is the floor (brown: r>g>b, r<200); with the simulated singer holding a note, pixel 3 px inside the spotlight column near the floor is brighter than the pixel the same y at `W*.3`; wait 1 s and `builds` hasn't grown; resize the viewport and `builds` grows by 1; open Audition: `__stage.spot` is null and builds grows; Rehearsal (Cuckoo): every `noteX(j)-r` > cw (via `window.__stage.notes`, the bubble x list set by drawSky); Showtime: `__stage.spot` ≈ `W*.28`.
- [ ] Step 2: run `python3 tests/theater_test.py stage`, expect FAIL (no `__stage`).
- [ ] Step 3: implement `stage()`; drawSky and drawKara call it; note-name labels drawn at `cw+8`; `__stage.notes` set from the bubbles drawn.
- [ ] Step 4: run again, expect PASS; then `python3 tests/run_all.py songs karaoke bird activities`.
- [ ] Step 5: commit.

### Task 2: top-hat bird, notes, bars and trail for the dark stage

**Files:** Modify `index.html` (`bird`, `glow`, Rehearsal bubbles in drawSky, bars in drawKara, `#stage` CSS vars `--ok/--near/--off`); Test `tests/theater_test.py` group `stage`.

**Interfaces:** `window.__bird` gains `x,y` (the drawn bird centre). Trail colours read from `#stage` CSS `--ok`, `--near`, `--off`.

- [ ] Step 1: tests: in Spotlight with the singer on a note, the pixel at (`__bird.x`, `__bird.y - r*1.35`) is near-black (the hat: r,g,b < 60); trail colours `--ok/--near/--off` computed on `#stage` each have contrast ≥ 3:1 against `#3d0d1a` and are distinct; glow alpha check: pixel at (`x - r*1.5`, `y`) is greener than with `on` false (compare g-r).
- [ ] Step 2: run, expect FAIL.
- [ ] Step 3: bird gets a black top hat with a red band above the head and a small red bow tie under the beak; glow inner alpha .75 → .9 and radius ×1.9 → ×2.1; Rehearsal bubbles cream `#fbeedd`, current outline gold `#d9a441`, caught gold star unchanged; Showtime upcoming bars cream at .6, current bar outlined gold (was red), hit bars unchanged; `#stage` vars `--ok:#8fb8ff;--near:#ffc35a;--off:#ff9fb0`.
- [ ] Step 4: run `python3 tests/theater_test.py stage` PASS, then `python3 tests/run_all.py bird karaoke songs`.
- [ ] Step 5: commit.

### Task 3: words on the stage, docs

**Files:** Modify `index.html` (`drawLyrics`, `drawLine` in `drawKara`); `CLAUDE.md` (Screens: Theater look step 2, Testing); `docs/PROJECT_BRIEF.md` roadmap; Test `tests/theater_test.py` group `stage`.

**Interfaces:** `__stage.words` = the rect `{x,y,w,h}` of the strip (Rehearsal) or surtitle panel (Showtime) drawn this frame.

- [ ] Step 1: tests: Rehearsal with words shows `__stage.words` with h>0 under the bubbles (y > max bubble y); Showtime panel rect contains the line baseline and its pixel is darker than the backdrop next to it; `cv.dataset.words` unchanged behaviour (karaoke suite).
- [ ] Step 2: run, expect FAIL.
- [ ] Step 3: Rehearsal: a soft translucent strip (`rgba(20,4,10,.55)`, rounded) behind the word row(s); text cream, caught gold `#ffc93c`, current white with a 3 px underline. Showtime: dark translucent rounded panel behind both lines; current line cream, sung part gold, current word white underlined, next line cream at .55. Positions unchanged.
- [ ] Step 4: run group PASS, then the full `python3 tests/run_all.py`.
- [ ] Step 5: docs, commit.
