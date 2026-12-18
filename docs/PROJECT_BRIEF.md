# Pitch Coach: Project Brief

Why this app exists, the decisions behind it, what's built, and where it could go. `CLAUDE.md` covers how each feature works. This document covers the reasoning, so future sessions don't undo choices that were deliberate.

**Live app:** https://evolution890.github.io/pitch-coach/
**Repo:** github.com/evolution890/pitch-coach (public, so the free GitHub Pages plan can host it)
**User:** Piper, age 8, singing on an iPad in Safari, added to the Home Screen
**Owner:** Justin (her dad). He reviews and directs the work, and Claude writes the code.

---

## 1. The basis: why this exists

The request started as "My daughter is getting into singing. Can you teach her voice lessons?" Then: "I need you to hear her and help correct her."

Claude can coach, but it can't listen live in a chat. Each limit we hit along the way shaped the product:

| Step | What we tried | What we learned | Decision |
|---|---|---|---|
| 1 | Coaching in chat | Good for plans and tips, but no ears | Need audio analysis |
| 2 | Upload a recording and analyze its pitch | Works and is accurate, but slow (record, then upload) | Build an app |
| 3 | App hosted as a Claude artifact | Claude-hosted pages are **blocked from the microphone** | Host it elsewhere |
| 4 | GitHub Pages | HTTPS allows the mic, it's free and versioned, and Claude can push updates | **The current home** |
| 5 | First live version (needles, cents, piano roll) | It "kind of works," but it's built for adults | Kid-first redesign |
| 6 | Range finder using a siren slide | **Hard for an 8-year-old to do on cue** | Guided echo ladder |
| 7 | Testing on the iPad | Notes sounded off, and she had to sing "significantly higher" | Fixed an iOS audio bug |

**The core idea:** a patient practice partner that **hears her**, gives instant, kind, visual feedback on pitch, and quietly gathers data that a grown-up (and Claude) can use to plan real lessons.

### What it is not
- **Not a replacement for a voice teacher.** It measures pitch, steadiness, range and key. It **can't** judge tone quality, breathiness or strain. Grown-ups watch for a tight neck or jaw, and stop if her voice feels scratchy.
- **Not a pair of ears for the coach either.** The Vocal Coach can't hear her voice. It only sees the notes the app measured, and it says so honestly instead of pretending to judge her sound.
- **Not a performance tool.** There's no judging of rhythm or timing, on purpose. The focus is matching pitch.

---

## 2. Guiding principles

1. **Kid screens are for Piper; detail is for grown-ups.** Pictures over words, big Fredoka text, 60–72 px buttons, and no numbers, cents or charts on her screens. Everything analytical sits behind the Grown-ups' room (press and hold for 1.5 s).
2. **Always encouraging.** "Good try!" instead of failure messages, and stars for effort as well as accuracy (every completed activity earns at least 1 star). A "Too hard!" button lets her skip without frustration.
3. **Protect a young voice.** Songs move into *her* key automatically, notes stay inside her measured range, and there's no pushing for high notes.
4. **Private by design.** Her singing audio never leaves the device. Progress is kept in the browser's local storage. There are no accounts and no server. The one exception is the Vocal Coach: what she *says* to it goes, as text, through Apple's speech recognition and then to Anthropic, using Justin's own API key and spending limit. Her voice recordings are never sent, and the key stays in this browser, outside the backup.
5. **Simple to change.** One `index.html` file, no build step, and a push to `main` deploys in about a minute.
6. **Copyright-safe.** Built-in songs are public domain only. Copyrighted songs (e.g. "Castle on a Cloud") are entered by a grown-up in Make a song and **stay on the device only**, never in the public repo.
7. **Test with a simulated singer, then confirm on the real iPad.** Headless Chromium can't reproduce iOS Safari's audio quirks.

---

## 3. What's built (Dec 6, 2026)

### For Piper
- **Voice Rocket** (start here). Step 1: she sings a song she knows (Happy Birthday or Twinkle) her own way, and the app finds her *home key* from it. Step 2: a guided echo ladder. The rocket plays a note, she copies it, and it climbs until she misses twice, then goes down. The result is her range.
- **Warm-ups.** About two minutes, nothing to pass or fail: smell the flower and blow the candle, buzz like a bee on her home note, motorboat lips over 1-2-3-4-5-4-3-2-1, and two rocket slides over a little hill. Every note stays in the middle of her range, never near the top. Added Dec 6, 2026.
- **Sing Along.** A bird flies with her voice and celebrates steady notes. Record a take to earn stars, then see a picture report card: what went well, one thing to try next, and "Hear me!" to play it back. Stars count the better of in tune with the piano and in tune with her own key, since singing without music usually drifts. When one note was shaky, the tip names it and a 🎯 Practise it! button starts a short no-fail drill on it (hear it, think it, sing it, then the notes around it); 🫧 My notes (Spotlight and Showtime, rebuilt Dec 2026) shows her take line by line: ▶ plays the whole line in her own voice with a picture per note lighting up as it sounds (⭐ clean, 🐸 slid in, ⬆/⬇ settled low/high, 〰️ wobbly middle, 🎈 sagged at the end), and each line gets praise or one tip on how to fix it.
- **My recordings** (Dec 7, 2026): her last 10 Sing Along and Karaoke takes stay on the iPad. From any report card she can tap 👀 Watch me! (the bird replays her song and her steady notes turn into gold stars) or ✨ On stage! (her voice with a concert-hall echo, then applause). Grown-ups can compare two takes side by side.
- **Catch the Star.** Hear a note, sing it back, and hold it inside the glowing band. Easy, Medium or Hard.
- **Echo Songs.** Six public-domain songs, plus any songs Justin makes, played phrase by phrase in *her* key, with the words under the note bubbles. She echoes each phrase without seeing her bird; when she goes quiet, the bird replays where her voice went and the notes she caught turn into stars (Dec 2026).
- **Karaoke.** Any Echo Song plays start to finish in *her* key while she sings along. The notes scroll by as bars, with the words underneath. At the end a score card judges her against the tune (notes hit, which phrase she nailed, high or low notes) and adds what the take analysis noticed, with one thing to try next and "Hear me!" to play it back. Added Dec 6, 2026.
- **Vocal Coach** (Dec 8, 2026, step 1). A talking owl she can ask things like "why do I go flat?" She holds a button to speak (or types, if speech recognition isn't available), and it answers out loud with captions, in short kind replies, can play example notes, and offers tap-replies. It knows her range, key and the take on her report card. Justin turns it on in Backstage with his own API key and sets minutes per day and turns per chat. If she mentions a worry or throat pain it stops, and stays asleep until Justin reads the transcript and taps Resume. Why a coach: she asks "why?" a lot and the report card can only show a picture; a patient voice can explain. **Step 2 (Dec 12, 2026): talk and show.** The coach can play a piece of one of her saved takes (her own voice, played on the iPad, never sent), and offer to take her to Practise it! on a saved Spotlight take, Rehearsal or Showtime! with a named song, Catch the Star or Vocal Warm-up. It asks in words first, and leaving always needs her tap on a big "Let's go!" (or "Not now"). When the activity ends she taps 🦉 Back to coach (or ✕ / the back button part way through) and returns to the same chat, and the coach hears how it went.
- **Sticker book.** Every 3 stars unlocks one of 48 stickers.

### For grown-ups (Grown-ups' room)
- Last take on a piano roll, with stars, % in tune, range, whether she tends flat or sharp, a list of held notes, and practice tips. Smarter take analysis (Dec 6, 2026) adds the key she sang in and where it sits to the cent, drift across the take, in tune with herself, notes outside her key (circled), and scoops.
- Progress history across activities.
- **Make a song:** tap a tune on a piano, or import letter-note tabs with words. Plays back with real grand-piano samples (Salamander, CC-BY 3.0).
- **Song keys:** nudge any song lower or higher to fit her voice.
- **Live tuner** plus **Play an A**, to check accuracy against a phone tuner app.
- **Copy report for Claude:** paste it into Claude to get a lesson plan.
- Settings: difficulty, reset range, reset stars, clear history.
- **Backup** (Dec 6, 2026): save everything (stars, stickers, range and key, best scores, song keys, made songs, settings, history) to one file, and restore it on this iPad or a new one.

### Under the hood
- YIN pitch detection on the live mic, smoothed by a median and an EMA. The noise gate adapts to the room's noise level.
- Audio starts **after** the mic is granted, at the mic's sample rate (the iOS fix).
- Playwright test suites with simulated singers (see `CLAUDE.md`, Testing).

---

## 4. Key lessons and gotchas (don't relearn these)

| Issue | Cause | Fix / rule |
|---|---|---|
| No mic in Claude artifacts | Claude-hosted pages run in a sandbox that blocks the microphone | Host on GitHub Pages |
| Notes sounded off; she had to sing higher | On iOS, an AudioContext created before getUserMedia runs at the wrong sample rate, which plays notes flat **and** reads her voice low | Create audio **after** the mic, at the track's rate. **Confirmed fixed on the iPad.** |
| The self-test "can't hear the test note" | iPad echo cancellation removes the iPad's own speaker sound from the mic | Never rely on the iPad hearing itself. Use a phone tuner as the referee. |
| Tuner showed only "…" on the iPad | With auto-gain off, iPad mics are quiet, below the old fixed volume gate | The gate adapts to room noise. A mic-level bar was added. |
| Reference note leaks into the mic | Speaker sound gets into the mic | Detection is muted while the app's own note plays. Headphones help. |
| Siren range test too hard for a child | Needs control she doesn't have yet | Echo ladder: one note at a time, copy and climb |
| Tabs copied as written play too fast | One beat is fixed at 0.5 s | Write ordinary notes as 2 beats for slow songs |
| GitHub connector can only create **private** repos | Connector limit | Justin made the repo public, and turned on Pages himself in Settings → Pages (main, root) |
| GitHub mobile app has no repo settings | Not built yet | Use Safari → Request Desktop Website |

---

## 5. Roadmap

These are ideas, not commitments. Justin decides priorities.

### Now: close open items
- [ ] **Have Piper retry Catch the Star** to confirm she no longer feels she must sing higher. This is the last open check on the iOS fix.
- [ ] Test the song-key finder (Voice Rocket step 1) with Piper on the iPad.
- [ ] Try Warm-ups with Piper: does the candle flame react to her "sss", does the detector follow her motorboat lips or should she hum, and are the slides comfortable?
- [ ] Check the new pitchiness measure on real takes (Dec 2026): Justin thinks she's pitchy. After a few Sing Along and Karaoke takes, see whether the grown-ups' room says Steady, A little pitchy or Pitchy, and whether the orange-dashed notes match what he hears. Thresholds (25¢ off centre per note; 15%/35% of notes or a 14¢/22¢ spread) may need tuning.
- [ ] Try My notes and Practise it! with Piper on the iPad (Sing Along, then 🫧 My notes and 🎯 Practise it!): does the picked note match what Justin hears as the shaky one, are the gold/wiggly/arrow bubbles clear to her, do the model clip, think-it pause and hint arrows feel kind rather than like a test, and does she want to do it again? Thresholds (wobble > 18 cents, shaky > 25 cents off centre) may need tuning on real takes. Built from voice-teacher and pitch-matching research: single note first then a short pattern, a voice model beats a piano, hear it in your head before singing, guide don't correct, short and often (see the design doc).
- [ ] Try My recordings with Piper on the iPad: is On stage loud enough with the mic on, does Watch me stay in time with her voice, and do takes survive closing the Home Screen app?
- [ ] Try the quicker bird with Piper (Dec 2026): she kept moving her voice up and down chasing the bird in Echo Songs and Karaoke. The bird now follows in about 0.11 s instead of 0.17 s and glows green when she's on the note. Does she settle on notes more, and does the bird look too jumpy with her real voice?
- [ ] Try the new My notes with Piper (Dec 2026, rebuilt because the bubbles gave no real feedback): after a Spotlight or Showtime take, open 🫧 My notes. Does ▶ play the right stretch of her singing? Do the pictures light in time? Do the 🐸/⬆/〰️/🎈 pictures match what Justin hears, and does the one tip per line make sense to her? Thresholds to tune on real takes: a pause of 0.35 s starts a new line, wobble > 20 cents in the middle of a note, sag = the end falls 35 cents. Next step (PR 2): 🔁 Sing it again on a line (hear yours, hear it in tune, think it, sing, before/after). Spec `docs/superpowers/specs/2026-12-15-my-notes-lines-design.md`.
- [ ] Try the new Rehearsal with Piper (Dec 2026): she kept sliding her voice to hunt for notes, and did best when she didn't watch the bird. Now nothing reacts to her pitch while she sings; the phrase ends when she goes quiet, then the bird replays where her voice went and caught notes become stars. Does she sing the phrase through without sliding? Does the phrase end at the right moment (not cut off by a breath, not waiting too long)? Is the replay clear to her?
- [ ] Watch a real session: what she ignores, where she gets stuck, what she replays. Adjust from that.

### Now: try the Vocal Coach (Dec 2026, step 1)
- [ ] Does speech recognition work in the Home Screen app on the iPad? If not, the typing fallback should show instead.
- [ ] Is the voice pleasant (an enhanced or premium English voice installed helps)?
- [ ] Is the reply speed OK, and does interrupting her feel natural?
- [ ] Do the transcripts in Backstage read well, and are the coach's answers correct and kind?
- [ ] Set a spending limit on the API key, and check the daily minutes and turns per chat suit her.
- [ ] Does she enjoy it, and does she ask about the right things?
- [x] Step 2: show actions: play her own clip, start Practise it on the note, open a song or game, and return to the same chat afterwards (shipped Dec 12, 2026).
- [ ] Try step 2 on the iPad: is her clip audible after the coach has been speaking? Does Let's go! start the activity's sound and the mic? After Back to coach, does the coach talk again (and is the mic still asked for only once)?

### Now: the theater look (Dec 2026)
Justin found the app basic-looking (primary colours, simple shapes), and Piper loves musical theater. He chose a Classic Broadway look (red velvet, gold, marquee), light theater names (Audition, Vocal Warm-up, Spotlight, Catch the Star, Rehearsal, Showtime!, Playbill, Backstage), curtain-call cards, and a few synthesized sounds, built in three steps. Spec: `docs/superpowers/specs/2026-12-07-theater-look-design.md`.
- [x] Step 1: home, every kid control, names, curtain call, sounds (PR 18, merged Dec 7).
- [ ] Try step 1 with Piper on the iPad: her reaction to the new look and names, whether the sounds are pleasant and never picked up as her voice, whether the curtains feel quick enough, and whether the marquee and cards read well.
- [x] Step 2: the stage on the singing screens (curtains, footlights, a spotlight on the bird in a top hat, words on a strip and in a surtitle panel). Try on the iPad: is the bird still smooth, and are the words easy to read?
- [x] Step 3: Vocal Warm-up dressing room, Practise it, Watch me, Playbill pages, the sticker pop-up, Backstage, plus the leftovers (Take a bow everywhere, the report card fits a landscape iPad, the hat stays on screen).
- [ ] Try steps 2 and 3 with Piper on the iPad: smooth bird, readable words, the dressing room, the stage still drawn after switching apps.

### Next: make practice a habit
- **Today's practice:** one big button for a guided 10-minute routine (warm-up → Catch the Star → an Echo Song), with a streak counter. This turns separate games into a lesson. Warm-ups is built and saves `pc.warm` (last day, count) for the streak.
- **Progress over time for grown-ups:** trend charts for % in tune, range growth and song stars by week.
- **Better Claude loop:** a structured report (JSON or Markdown) with recent sessions, so Claude can write a week-by-week lesson plan and suggest which songs and keys to add.
- [x] **Back up progress:** shipped Dec 6, 2026 (Backup in the grown-ups' room). Local storage lives in one browser on one device and is lost if Safari data is cleared.
- **Works offline:** a service worker so it opens without Wi-Fi (car rides, travel).

### Later: grow with her
- **More than one singer:** separate profiles, each with their own range, stars and stickers.
- **Optional rhythm mode:** judge timing in Echo Songs, once pitch is solid.
- **Harmony and rounds:** the app sings one part while she holds hers (Are You Sleeping as a round).
- **Song library growth:** more public-domain songs, chosen to stretch her range gradually.
- **Teacher handoff:** a printable one-page summary for a real voice teacher.
- **Family tie-in:** stars could feed the family Quest Board idea if that gets built.

### Ideas parked (and why)
- **Tone or strain detection:** it can't be judged reliably from pitch data. A grown-up watching is safer.
- **Cloud sync or accounts:** adds privacy risk and setup for a child's audio data. Use file export first.

---

## 6. How to work on it

- Start a Claude Code session on `evolution890/pitch-coach`. `CLAUDE.md` loads automatically, and this brief lives at `docs/PROJECT_BRIEF.md`.
- Work happens on `claude/...` branches merged to `main` through PRs, small fixes included, and Justin says yes before each merge. Every push to `main` redeploys the live app within about a minute.
- Claude works with the superpowers skills; `CLAUDE.md` ("How we work") says how they fit this project.
- Run `python3 tests/run_all.py` before opening a PR, then check on the real iPad. Fully close and reopen the Home Screen app to load updates.
- When something sounds off on the device, check the tuner against a phone tuner first. That separates mic-side problems from speaker-side ones.
