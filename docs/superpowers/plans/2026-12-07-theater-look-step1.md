# Theater look, step 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restyle the home screen, every kid control and the win cards as a Classic Broadway theater (red velvet, gold, marquee), rename the games, add the curtain call and three synthesized sounds.

**Architecture:** All in `index.html`. Theme colours become CSS variables (`--velvet`, `--gold` …) applied to kid screens regardless of light/dark; the canvases keep their drawing but get the dark burgundy backdrop. A `curtainCall(...)` wrapper around `winCard` adds curtains and applause only at the end of a game. A small `sfx` object makes the sounds with Web Audio and respects `muteUntil`.

**Tech Stack:** HTML/CSS/vanilla JS in one file; Google Fonts (Limelight + Fredoka); Playwright Python tests with a simulated singer.

**Spec:** `docs/superpowers/specs/2026-12-07-theater-look-design.md` (step 1 section, names table, testing). Mockup: `/mnt/project-files/theater/home_a.png`; the throwaway mockup HTML and icons are in `/tmp/mock/` of the thread that wrote this plan and may be gone, so redraw icons from the PNG.

## Global Constraints

- Kid screens: no digits except the star count, buttons 60–72 px tall, encouraging words, no copyrighted names or sounds.
- Palette: velvet `#8e1328`/`#a3172f`, deep `#2a0812`→`#14040a`, gold `#d9a441`, glow `#ffd77a`, cream `#fbeedd`, rose text `#e8a99a`. Card accents: Audition rose `#ff6f91`, Vocal Warm-up amber `#ffb86b`, Spotlight gold `#ffd77a`, Catch the Star teal `#43d3c4`, Rehearsal violet `#a99bff`, Showtime! red `#ff5a6e`.
- Fonts: titles `Limelight, Georgia, serif`; everything else Fredoka/Nunito as today.
- Kid screens are dark in both system modes; the grown-ups' room (Backstage) keeps light/dark and only takes the title font and accent colours.
- Names: Voice Rocket→Audition, Warm-ups→Vocal Warm-up, Sing Along→Spotlight, Catch the Star (same), Echo Songs→Rehearsal, Karaoke→Showtime!, Stickers→Playbill ("My Playbill"), gate "Backstage · grown-ups press and hold", home "PIPER'S STAGE" / "What's on tonight?", Again→Encore!, Home (on win cards)→Take a bow. History entries (`logHist` `a`) and grown-ups' room text keep the code names.
- Sounds only when no singing step is active; each sets `muteUntil` to its end + 300 ms; off when `pc.sfx` is `false` (default on).
- Game logic, thresholds, `data-go`/`data-w` ids and the message texts tests read stay unchanged.
- `prefers-reduced-motion`: no bulb twinkle, curtains appear without sliding.

## Review Focus

1. **Sticker pop-up while a game ends:** `winCard` is re-called after 2.7 s; the curtain call must still happen once (curtains + applause after the pop-up, not twice and not lost). Test in Task 3.
2. **Reopened cards:** My recordings tile, My notes → Back, Watch me end, Practise it ✕ must show the card with no curtains and no applause. Test in Task 3.
3. **Tapping Hear me / On stage while applause plays:** applause stops at once and the mute is released so playback is not delayed. Test in Task 4.
4. **Phone width (390 px) and iPad portrait:** curtains shrink to thin edges and never cover cards or buttons; marquee text fits. Test in Task 1 (bounding boxes).
5. **Light system mode:** kid screens still render dark (no light-blue canvas under the new bar). Test in Task 2 with `color_scheme='light'`.

---

### Task 1: Palette, fonts and the home screen

**Files:**
- Modify: `index.html` (font link line 14, `:root` line 21, home styles lines ~23–60, home markup lines 61–101)
- Create: `tests/theater_test.py`

**Interfaces:**
- Produces: CSS variables `--velvet --velvet2 --deep --deep2 --gold --glow --cream --rose` and `--acc` per card; classes `.marq` (marquee), `.curtain.l/.r` and `.valance` (reusable by Task 3); helper `async def open_page(p, w, h, scheme='dark')` and `check(name, ok, detail)` in `tests/theater_test.py`.

- [ ] **Step 1: Write the failing tests** in `tests/theater_test.py` (same skeleton as `tests/bird_test.py`: launch, simulated mic INIT, `bad` list, PASS/FAIL line, exit 1):
  - `home_names`: the six `.card b` texts equal `['Audition','Vocal Warm-up','Spotlight','Catch the Star','Rehearsal','Showtime!']` in DOM order of `data-go` `rocket, warm, sing, game, song, kara`; `#bookBtn` text contains `Playbill`; `.marq` text is `PIPER'S STAGE`; the gate contains `Backstage`.
  - `home_no_digits`: `#home` innerText without `.starN` has no digit.
  - `home_layout` at 1024×768, 768×1024, 390×844: every `.card` and `#bookBtn` bounding box lies fully inside the viewport horizontally and does not intersect `.curtain` boxes; `.marq` is not wider than the viewport.
  - `home_colours`: computed `background-color` of `#home` is not light (luminance < 0.1) in both `color_scheme='light'` and `'dark'`; the `.card b` text colour vs card background contrast ≥ 4.5 (compute WCAG ratio in Python from `getComputedStyle`).
  - `card_accent`: each card's icon `svg` computed `color` differs from the others (six distinct accents).

- [ ] **Step 2: Run** `python3 tests/theater_test.py` — Expected: FAIL listing `home_names`, `home_layout`, `home_colours`, `card_accent`.

- [ ] **Step 3: Implement.** Add `Limelight` to the Google Fonts link. Add the palette variables. Rebuild `#home` as in `home_a.png`: burgundy radial backdrop, `.valance` (scalloped SVG band with gold rule) on top, `.curtain.l/.r` SVG drapes (92 px wide on iPad, 18 px on ≤700 px, gold tie-back), `.marq` with bulb dots (CSS radial-gradient dots on a pseudo-element, slow twinkle animation off under reduced motion), Playbill pill left / star pill right on wide screens (wrap under the marquee on a phone), 3×2 cards (2×3 portrait, stacked phone as today) with gold double frame (`box-shadow: inset`), new line-art SVG icons (mic+star, bulb mirror, spotlight, star, music sheet, curtains) drawn in `currentColor` with `color: var(--acc)`, title in Limelight cream, subtitle rose; "Start here!" as a gold tag. Keep every `data-go`, `#bookBtn`, `#newDot`, `#startHere`, `.starN`, `#gate` id.

- [ ] **Step 4: Run** `python3 tests/theater_test.py` — Expected: the Task 1 checks PASS. Run `python3 tests/run_all.py activities karaoke warmup` (they screenshot the home cards) — Expected: all ok.

- [ ] **Step 5: Commit** `git commit -am "Theater look: palette, fonts and home screen"` (add the new test file).

### Task 2: Kid controls, names and the dark canvas

**Files:**
- Modify: `index.html` (`#stage` styles 105–140, `.big`/`.b-*` line 119–121, `#msg/#sub` 113–115, `.keyb` 117, `.songb` 141, `#book` 160–195, titles map line 506, `singBack` 654, `say(...)` calls at 516/745/849, `winCard` button labels 545/645/684/796/926/1028/1123, `drawSky` backdrop ~1158–1162, `drawKara`/`drawPrac`/`drawWarm`/`drawReplay` callers passing `light`)
- Modify: `tests/theater_test.py`, `tests/practise_test.py:115` (`'Sing Along'` → `'Spotlight'`)

**Interfaces:**
- Consumes: Task 1 variables.
- Produces: `const NAMES={rocket:'Audition',warm:'Vocal Warm-up',sing:'Spotlight',game:'Catch the Star',song:'Rehearsal',kara:'Showtime!'}` used for titles, `say()` headings and buttons that name a game.

- [ ] **Step 1: Write the failing tests** (add to `tests/theater_test.py`):
  - `titles`: entering each `data-go` sets `#title` to `NAMES[mode]`; the Rehearsal and Showtime pickers' `#msg` show `Rehearsal` / `Showtime!`.
  - `button_heights`: on each kid screen (stage in all six modes, both pickers, sticker book, a win card from a Sing Along take via `simTake` as in `practise_test.py`), every visible `button` except `.round`/`.keyb` (64 px) is ≥ 60 px tall.
  - `no_light_canvas`: with `color_scheme='light'`, a screenshot pixel at the canvas centre in Spotlight mode has luminance < 0.15.
  - `buttons_renamed`: the Warm-up end card (use `window.__warm` and Next ➜ as `warmup_test.py` does) shows a `Rehearsal` button, not `Echo Songs`.
  - Update `practise_test.py:115` to expect `'Spotlight'`.

- [ ] **Step 2: Run** `python3 tests/theater_test.py` — Expected: FAIL on `titles`, `no_light_canvas`, `buttons_renamed`.

- [ ] **Step 3: Implement.** `#stage` background `var(--deep)`; top `.bar` with gold-outline round home button and Limelight title in `--glow`; `.big.b-red`/`.b-sun` → cream-gold primary (`--glow` bg, `#3b0d18` text, `0 6px 0 #a8761f` shadow), `.b-sky`/`.b-white` → gold-outline secondary on `rgba(30,6,12,.85)`; `#msg` cream with dark shadow, `#sub` rose; `.keyb` gold outline; `.songb` pickers framed like home cards; report-card rows: `.rc-good` deep green-on-burgundy `#1f3328`, `.rc-try` `#3a3118` with gold border (the dark variants, always); recordings tiles gold-framed; sticker book `#book` bar in the theme, title "My Playbill", page cream `#fbeedd` with gold border. Use `NAMES` everywhere a kid sees a game name (titles map, `singBack`, `say('Voice Rocket',…)`, `say('Echo Songs','')`, `say('Karaoke','')`, win-card buttons "Echo Songs"/"Catch the Star"/"🐦 Sing more" → "🐦 Spotlight"). Canvas: in `drawSky` use the burgundy gradient (`#3d0d1a`→`#14040a`) for every mode except rocket (rocket: `#1a0716`→`#3a0d22` with its stars), and pass `light=false` to every draw function.

- [ ] **Step 4: Run** `python3 tests/theater_test.py && python3 tests/run_all.py practise songs karaoke take recordings warmup bird` — Expected: PASS / all ok.

- [ ] **Step 5: Commit** `git commit -am "Theater look: kid controls, game names, dark stage backdrop"`.

### Task 3: Curtain call

**Files:**
- Modify: `index.html` (`#win` markup line 156 and styles ~125–140, `winCard` 471, `winClick` 473, end-of-game callers 545, 684, 796, 926, 1028, 1123)
- Modify: `tests/theater_test.py`

**Interfaces:**
- Consumes: Task 1 `.curtain` artwork.
- Produces: `curtainCall(n,h,p,btns,x='')` (same arguments as `winCard`; sets `CC.pending=true` then calls `winCard`); `CC={pending:false,closed:false,count:0}` exposed as `window.__cc`; `curtainsOpen()`; `winCard` fires `onCurtainCall()` hook (used by Task 4) exactly once per pending call.

- [ ] **Step 1: Write the failing tests:**
  - `curtain_end`: after a Sing Along take ends (`simTake` + Stop flow from `practise_test.py`), `window.__cc.closed` is true, `#win .curtain.l` is visible and its box touches the left viewport edge after 0.8 s; buttons include `Encore!` and `Take a bow`, and no button reads `Again`/`Home`.
  - `curtain_reopen`: My notes → Back, and a My recordings tile (as `recordings_test.py` opens it) show the card with `__cc.closed` false.
  - `curtain_after_sticker`: set stars to 2 (`pc.stars`), finish a Rehearsal song perfectly (as `songs_test.py`'s perfect Cuckoo) so a sticker unlocks; the curtain call happens once, after the pop-up (`__cc.count` increments by exactly 1).
  - `curtain_opens_on_tap`: tapping 👀 Watch me! sets `__cc.closed` false before the replay draws.
  - `encore`: tapping Encore! on the Rehearsal card restarts the same song (`window.__song` phrase 0), Take a bow goes home.

- [ ] **Step 2: Run** `python3 tests/theater_test.py` — Expected: FAIL on the five checks.

- [ ] **Step 3: Implement.** Add two `.curtain` drapes inside `#win` behind `.winbox`; `.closed` slides them from `translateX(-100%)`/`100%` to 0 in 0.6 s (instant under reduced motion). Card styled as a playbill: cream `#fbeedd` panel, gold border, heading in Limelight `#3b0d18`, stars gold. Replace the end-of-game `winCard(` calls at the six lines listed with `curtainCall(`; relabel their `again`/`pagain` buttons `Encore!` and `home` buttons `Take a bow` (ids unchanged). In `winCard`, when the sticker pop-up defers the card keep `CC.pending`; when it shows, if `CC.pending` then close curtains, `CC.count++`, `onCurtainCall()`, clear pending. In `winClick`, call `curtainsOpen()` first for every button. `goHome` opens them.

- [ ] **Step 4: Run** `python3 tests/theater_test.py && python3 tests/run_all.py songs karaoke practise recordings warmup activities` — Expected: PASS / all ok.

- [ ] **Step 5: Commit** `git commit -am "Theater look: curtain call with Encore! and Take a bow"`.

### Task 4: Sounds

**Files:**
- Modify: `index.html` (near `tone()` line 373 and `applause()` 587; sticker pop code that shows `#stkPop`; `songStart` 764 and `karaStart` 853; Backstage settings around line 273; `winClick`)
- Modify: `tests/theater_test.py`

**Interfaces:**
- Consumes: Task 3 `onCurtainCall()` hook; existing `ac()`, `applause(c,t0,dur,dest)`, `muteUntil`.
- Produces: `const sfx={on(), swoosh(), fanfare(), clap(), stop()}`; `window.__sfx` = array of `{n, t, until}` entries; setting `pc.sfx` (boolean, default true) with a Backstage toggle `#sfxOn`.

- [ ] **Step 1: Write the failing tests:**
  - `sfx_curtain`: the curtain call logs one `clap` with `until - t` between 1.5 and 2.2 s (1.5 s plus 300 ms margin).
  - `sfx_sticker`: the sticker pop-up logs one `fanfare`.
  - `sfx_swoosh`: starting a Rehearsal song and a Showtime song each log one `swoosh` before the first phrase plays (its `t` earlier than the first `tone`); no `swoosh` between phrases.
  - `sfx_not_while_singing`: during a Rehearsal "Your turn!" step and during Showtime playback no sfx entry is logged.
  - `sfx_stop`: tapping ▶ Hear me! during applause calls `sfx.stop()`; `muteUntil` (read via `window.__mute`, as practise tests do) is not later than now + 50 ms afterwards.
  - `sfx_off`: with `pc.sfx=false`, the curtain call logs nothing; the Backstage toggle flips `pc.sfx`.

- [ ] **Step 2: Run** `python3 tests/theater_test.py` — Expected: FAIL on the six checks.

- [ ] **Step 3: Implement** `sfx` with Web Audio through `ac()`: `swoosh()` 0.7 s white noise through a bandpass sweeping 400→3000 Hz with a gain envelope, volume about 0.15; `fanfare()` 4 triangle notes (C5 E5 G5 C6, an original arpeggio, 0.12 s apart, last held 0.5 s), volume 0.2; `clap()` `applause(c, now, 1.5, dest)` at about 0.5 of On stage's level. Each pushes `{n,t:performance.now(),until}` to `window.__sfx`, sets `muteUntil=max(muteUntil, until)` with `until = end + 300 ms`, and returns early when `store.get('sfx',true)===false` or a singing step is active (`SG.state==='sing'`, `KB.state==='play'`, `G.state==='sing'`, `PR` sing step, `WU` active). `sfx.stop()` stops live nodes and sets `muteUntil=performance.now()`. Hook: `onCurtainCall=()=>sfx.clap()`; sticker pop → `sfx.fanfare()`; `songStart`/`karaStart` → `sfx.swoosh()` then delay the first phrase / count-in by 0.7 s; `winClick` → `sfx.stop()` first. Backstage: a "Theater sounds" On/Off button pair next to the difficulty setting.

- [ ] **Step 4: Run** `python3 tests/theater_test.py && python3 tests/run_all.py songs karaoke repeat mysong bird` — Expected: PASS / all ok (song and karaoke tests wait for "Your turn!" / `__kara`, so the 0.7 s delay must not break them).

- [ ] **Step 5: Commit** `git commit -am "Theater look: curtain swoosh, sticker fanfare, curtain-call applause"`.

### Task 5: Docs, full suite, screenshots, PR

**Files:**
- Modify: `CLAUDE.md` (Screens: new names in brackets after code names, curtain call, sounds, `pc.sfx`; Testing: `theater_test.py`), `docs/PROJECT_BRIEF.md` (roadmap: step 1 shipped, steps 2–3 next, iPad checks)

- [ ] **Step 1:** Update the docs as listed.
- [ ] **Step 2: Run** `python3 tests/run_all.py` — Expected: `15/15 suites passed`.
- [ ] **Step 3:** Screenshot home (1024×768, 768×1024, 390×844), a Rehearsal screen and a curtain-call card at deviceScaleFactor 2 into `/mnt/project-files/theater/step1/`.
- [ ] **Step 4:** Request code review (superpowers:requesting-code-review), fix findings, re-run failing suites.
- [ ] **Step 5:** Commit, push `claude/project-thread-6d1uuv`, open the PR with the template, iPad checks: sounds level and never heard as her voice, curtain timing, marquee legibility, Piper's reaction.
