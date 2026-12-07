# Theater look step 3: the rest — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Finish the theater look: Vocal Warm-up in a dressing room, Practise it and Watch me on the stage, a spotlight flash for On stage, Playbill pages, a themed sticker pop-up, gold-framed My recordings tiles and My notes bubbles, Backstage title font, plus the leftovers from steps 1 and 2.

**Architecture:** `stage()` gains a third look, `dress` (a dressing-room wall with a bulb-ringed mirror and a dressing-table strip instead of curtains and footlights), cached in `SC.c` like the others. `drawSky` sends every mode through `stage()`: warm → `dress`, prac and Watch me → the stage with the spotlight on their bird. CSS does the rest.

**Tech Stack:** single-file `index.html`, Playwright Python tests (`tests/theater_test.py`, new group `step3`).

**Spec:** `docs/superpowers/specs/2026-12-07-theater-look-design.md` (Step 3 section; deferred minors listed in PR 18 and PR 19)

## Global Constraints
- No change to how any game plays or scores; no new stored data.
- No digits, cents or charts on kid screens; kid buttons ≥ 60 px; encouraging words.
- Nothing copyrighted; all drawing is original shapes, sounds synthesized.
- No per-frame blur; static parts pre-rendered.

## Review Focus
1. Warm-up content (boat line W*.08..W*.92, hill W*.1..W*.9, step icons at the bottom) must stay readable over the mirror and the table.
2. Practise it note labels (bug from step 2: `drawPrac` read `ST.lab`, the On stage object, so labels never drew).
3. The Spotlight report card's last button must be reachable without scrolling on a landscape iPad (1024×768) and in portrait.
4. The bird's hat must stay on screen on very high notes.
5. The sticker pop-up must still delay the curtain call and never cover a card button for longer than today.

---

### Task 1: dressing room, Practise it and Watch me on the stage
- Tests (group `step3`): Warm-up → `__scene.look=='dress'`, the pixel at the mirror frame is gold-ish and a bulb pixel is bright; the static layer is reused (builds unchanged over 1 s). Practise it → `__scene.look=='stage'`, `__scene.spot` equals the bird's x, labels drawn at `SC.lab` (`__scene.lab` > cw). Watch me → `__scene.spot` equals `__bird.x`. Leaving any of them leaves no stale `notes`/`words`.
- Implement: `stage(g,now,{look,spot})` (keep `rocket:true` working); `stageBuild(look)`; `drawSky` always calls `stage`; `drawPrac` labels at `SC.lab`; `drawReplay` sets `window.__bird.x/y/r`; cream note fills in drawPrac/drawReplay.

### Task 2: On stage flash, Playbill, sticker pop-up, tiles, bubbles, Backstage
- Tests: while On stage plays, `#win` has class `spot` (removed when it stops); `#book .page h3` or the page title uses Limelight; `#stkPop>div` background is cream `#fbeedd` with a gold border and a `.burst` element; My recordings tiles and `.bub` have a gold border; `#grown h2.t` uses Limelight.
- Implement in CSS (+ `classList.toggle('spot',…)` in `stageMe`/`stageStop`).

### Task 3: leftovers
- Tests: My notes and My recordings show **Take a bow** instead of Home; at 1024×768 and 768×1024 the Spotlight card's buttons all sit inside the visible card (`winbox.scrollHeight <= clientHeight+1`); singing far above the range keeps `__bird.y - r*1.62 >= 0`.
- Implement: rename the two Home buttons; a wider card on landscape screens so its buttons fit in two rows, and tighter spacing when the screen is short; the bird's top clamp is `br*1.7` when it wears its hat.
- Docs: CLAUDE.md (Screens, Testing), PROJECT_BRIEF roadmap. Full `python3 tests/run_all.py`.
