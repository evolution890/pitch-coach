# Theater look: design

Date: 2026-12-07 · Asked for by Justin · Status: approved by Justin 2026-12-07

## Why

Justin finds the app looks basic: primary colours and simple shapes. Piper (8) loves musical theater. The app should look more polished and feel like her own stage, so that practising feels like putting on a show. The app already has ✨ On stage! with reverb and applause, which this builds on.

## What Justin decided

- **Option B, kept light:** restyle every kid screen as a theater, and use theater names where they are clearer or more fun. Game logic, scoring, thresholds and flows do not change.
- **Style: Classic Broadway.** Red velvet curtains, gold trim, a marquee sign with bulbs, and gold-framed cards on deep burgundy. Mockups are in the project files under `theater/`: `home_a.png` is the chosen home screen and `showtime.png` is a singing screen. `home_b.png`, the modern jewel style, was not chosen.
- **Sound: yes.** A curtain swoosh when a song or show starts, a short fanfare when a sticker unlocks, and applause at the curtain call.
- **Build in three steps, one PR each,** so Piper sees step 1 and her reaction steers steps 2 and 3. Approaches considered: one big PR (hard to review and try, and parts get tangled), three steps (chosen), and a theme switch (two looks to maintain forever). Undoing a step means reverting its PR, so there is no switch.

## Goals

- Every kid screen reads at a glance as "a stage", with a consistent red, gold and cream palette, deco framing and a display typeface for titles.
- Piper still finds each game fast: each home card keeps a small colour accent (rose, amber, gold, teal, violet, red) on its icon or frame.
- The singing screens put the bird in the spotlight on a stage, with the green "you're on it" glow from PR 17 kept and readable on the dark background.
- Sounds add to the stage feel without ever confusing the pitch detector.

## Non-goals

- No change to how any game plays, scores or decides when to move on.
- No new games and no new stored data. The only new setting is the optional Sounds on/off toggle below.
- No rework of the grown-ups' room layout or numbers. It only gets the new colours and fonts.
- No theme switch and no light mode for kid screens.

## Anti-goals (a failure even if it works)

- Text or bubbles that are harder to read than today. Contrast must stay high, and words under notes must stay legible on the dark stage.
- Sounds that play while she is meant to sing, or that get picked up as her voice.
- Anything that breaks the design rules: no digits, cents or charts on kid screens, buttons 60 to 72 px, encouraging words.
- Copyrighted material: no show names, logos, songs or sound clips from real musicals. All sounds are synthesized in the app.
- A slower app. Effects must stay cheap on an iPad: no per-frame blur filters on the canvas, and pre-render gradients where possible.

## Constraints

- One file, `index.html`, inline CSS and JS, no build step. Fonts come from Google Fonts like Fredoka today (`Limelight` for display titles, Fredoka for everything else); Nunito stays for small text. Each font must fall back gracefully (`Limelight, Georgia, serif`).
- The app has light and dark modes today (`light-dark()`, `C.dark`). **My call:** kid screens become one dark theater look in both modes, because a stage is dark. The grown-ups' room keeps light/dark and only takes the accent colours and the title font.
- Tests click `data-go`, `data-w` and ids, and check some message texts ("Your turn!", win headings such as "Superstar!"). Renames change only visible labels. Message texts the tests read stay unchanged unless the test is updated in the same PR.
- Canvas draw functions: `drawSky` (Sing Along, Catch the Star, Voice Rocket, Echo Songs), `drawKara`, `drawPrac`, `drawWarm`, `drawReplay`. Several take a `light` flag; on the stage it is always false.
- Sounds must respect `muteUntil`, the detector mute that `tone()` and `piano()` already use. Applause uses the existing synthesized `applause()`.

## Names (first pass, Justin can change any)

| Today | Theater name | Card subtitle |
| --- | --- | --- |
| Voice Rocket | Audition | Find your key and range |
| Warm-ups | Vocal Warm-up | In the dressing room |
| Sing Along | Spotlight | Sing anything you like |
| Catch the Star | Catch the Star | Hear a note, sing it back |
| Echo Songs | Rehearsal | Learn a song line by line |
| Karaoke | Showtime! | Sing the whole song |
| Stickers / Sticker book | Playbill | (book title: "My Playbill") |
| Grown-ups: press and hold | Backstage · grown-ups press and hold | |
| Home title "Hi Piper!" / "What do you want to sing?" | marquee "PIPER'S STAGE" / "What's on tonight?" | |
| Win card buttons Again / Home | Encore! / Take a bow | |

**Rename every visible mention** (my call), including buttons and messages that name another game (for example "Echo Songs" on the Warm-up and Audition result cards, "Sing more" on the Practise it card, "Now every song is in your key!" stays as it is because it names no game). Two names for one game would confuse her. Tests that read a renamed label are updated in the same PR.

Docs (`CLAUDE.md`, the brief) keep the code names and add the new names in brackets, so earlier specs still make sense.

## Step 1 (PR 1): home, shell, curtain call, sounds

- **Palette** as CSS variables: velvet `#8e1328` / `#a3172f`, deep `#2a0812` → `#14040a`, gold `#d9a441` / glow `#ffd77a`, cream `#fbeedd`, rose text `#e8a99a`, plus the six card accents.
- **Home** as in `home_a.png`: valance and curtains at the edges (SVG, CSS), marquee with bulbs (the bulbs twinkle slowly, off under reduced motion), Playbill and star pills either side of it, 3×2 gold double-framed cards with new line-art icons in gold plus that card's accent, the "Start here!" badge as a gold tag, and the Backstage gate. Portrait (2×3) and phone (stacked) layouts keep working. On a phone the curtains shrink to thin edges.
- **Top bar of every kid screen** (home button, title, star pill): gold outline buttons on burgundy, with the title in Limelight.
- **All kid controls and pickers in step 1** (my call, so step 1 looks whole rather than half-themed): the Rehearsal and Showtime song pickers, Catch the Star's difficulty buttons, the big control buttons (`b-red`, `b-sky`, `b-white` become cream-and-gold primary and gold-outline secondary, as the mockup's Stop button), the key ▼/▲ buttons, the `say()` message area, the report-card rows, and the My recordings tiles.
- **Canvases in step 1:** forced to the dark look (`light=false`) and the backdrop colours swapped to the burgundy palette, so nothing light-blue sits under the new top bar. The full stage (curtains, footlights, spotlight, top hat) comes in step 2.
- **Colour accents:** the chosen mockup shows every card in plain gold. Step 1 adds the six accents as each card's icon colour, with the gold frame kept.
- **Curtain call** (`winCard`): the card sits like a playbill: stars in gold, heading in Limelight, report-card rows on cream. My calls on which cards and when:
  - **Curtains close and applause plays** only when a card first opens at the end of a game or a take: Sing Along's report card after Stop, Showtime, Rehearsal, Catch the Star, Audition, Vocal Warm-up and Practise it. The curtains slide closed from the sides behind the card (about 0.6 s).
  - **No curtains and no applause** when a card is reopened: from My recordings, from My notes → Back, after Watch me, after Practise it's ✕, or after a sticker pop-up delays it.
  - **Applause is short (about 1.5 s) and stops at once** when she taps any button on the card (▶ Hear me!, ✨ On stage!, 👀 Watch me!), so it never clashes with her playback.
  - **Curtains reopen** as soon as she taps any card button, before Watch me, My notes or Practise it draw on the canvas, and when the card closes.
  - **Buttons:** Encore! replaces every Again, and Take a bow replaces every Home on these cards. Other buttons (Songs, Back, 🎙️ More, Next ➜) keep their jobs, with game names in them renamed.
- **Sticker pop-up:** a gold spotlight burst with a short fanfare.
- **Sounds** in one small module (`sfx`): `swoosh()` (filtered noise sweep, about 0.7 s), `fanfare()` (3 to 4 bright triangle or brass-like notes, about 1 s), and the curtain-call applause (the existing `applause()`, about 2.5 s, quieter than On stage). Each sets `muteUntil` for its length plus 300 ms and plays only when no singing step is active. Volume is modest. A **Sounds on/off** setting in Backstage, saved as `pc.sfx` and on by default, is my call, so they can be silenced during quiet time.
- **Where the swoosh plays:** when a Rehearsal song or a Showtime song starts, before the first note or the count-in, never between phrases.

## Step 2 (PR 2): the stage on singing screens

- Shared `stage(g, now)` background painter used by `drawSky` and `drawKara`: dark burgundy backdrop, faint staff lines in cream at low opacity, curtains at the sides (narrow, so notes are not hidden; the playing area stays where it is today), a wooden floor strip with footlights at the bottom, and a soft spotlight cone from the top onto the bird's column. Pre-render the static parts to an offscreen canvas on resize.
- **Bird:** same body, plus a small black top hat with a red band and a red bow tie. The PR 17 glow stays green and is made a little stronger so it reads on dark red.
- **Notes:** upcoming bubbles and bars in cream, the current one outlined in gold, caught ones solid gold with a white star (as today's gold). Trail colours (ok, near, off) are re-tuned for contrast on the dark background.
- **Words** (my call: keep what works, restyle it): in **Rehearsal** each syllable stays under its own bubble (`lyrLayout`, `drawLyrics`, two staggered rows on a phone), on a soft translucent strip, cream, with caught syllables gold and the current one white and underlined. In **Showtime** the current line and the small next line stay as today, inside a surtitle panel (dark translucent box) with the same colours. Positions don't change.
- **Rocket (Audition):** keeps its own night-sky feel but with the theater colours (curtains at the edges, gold stars). **My call:** Audition is "the stage before the show" and needs no spotlight.

## Step 3 (PR 3): the rest

- **Vocal Warm-up** (`drawWarm`): the dressing room, with a mirror ringed by bulbs behind the flower, candle, bee, boat and hill, in the same palette.
- **Practise it** (`drawPrac`) and **My notes** bubbles: on the stage; gold, wiggly and arrow bubbles keep their meaning with cream and gold styling.
- **Watch me** (`drawReplay`) on the stage. **On stage** keeps its sound and gets a spotlight flash.
- **Playbill** (sticker book): pages look like a playbill, with a cream page, a gold border and a title in Limelight. Stickers stay emoji.
- **My recordings** shelf tiles: gold frames like the home cards.
- **Backstage** (grown-ups' room): title font and accent colours only.

## Testing (every step)

- Tests first, per project rules. New `tests/theater_test.py`:
  - home cards show the new names and no digits (except the star count);
  - every kid screen's buttons are at least 60 px tall;
  - contrast of the main text colours against their backgrounds is at least 4.5:1 (computed in the test from CSS variables);
  - the curtain call shows Encore!/Take a bow, and Encore! still replays;
  - each sound sets the detector mute for its length (`window.__sfx` log: name, start, mute-until), never fires while a singing step is active, and is silent when `pc.sfx` is false;
  - screenshots at three sizes (iPad landscape, iPad portrait, phone) written to /tmp for the PR.
- Existing suites keep passing. Where a test reads a renamed label, update it in the same PR.
- Step 2 adds checks that the bird, note bubbles and words still sit where they did (positions unchanged), and that the glow (`window.__bird.on`) still works.
- Real iPad checks for Justin after each step: performance (smooth bird), whether the sounds feel right and are never heard as her voice, and Piper's reaction.

## Left to the builder

- Exact icon artwork, bulb and twinkle details, curtain shapes, and animation timings, within the mockups' look.
- How to structure the CSS (variables and classes) and the `sfx` module.
- Tuning trail and glow colours for contrast on the dark stage.
