# Piper's Pitch Coach

A singing practice web app for Piper (age 8), built by her dad Justin. It's hosted on GitHub Pages at https://evolution890.github.io/pitch-coach/ and is used mainly on an iPad in Safari, added to the Home Screen.

## How it's built
- It's a single file, `index.html`, with inline CSS and JS and no build step. Pushing to `main` deploys it through GitHub Pages in about a minute.
- `icon.png` is the Home Screen icon.
- Pitch detection uses YIN on mic input. The live path uses `AnalyserNode` with fftSize 4096, downsamples to about 11 kHz, and uses a 512-sample window. A 5-frame median plus an EMA smooths the result into `cur`, a float MIDI value.
- Settings and progress are stored in localStorage under keys prefixed `pc.`: `stars`, `range` {lo,hi}, `hist`, `diff`, `songs` (best stars: built-in songs by index, made songs as `my<id>`), `seen` (stickers already viewed), `mysongs` (songs made in the grown-ups' room). Audio never leaves the device.

## Screens
- **Home:** four big picture cards (one row on a landscape iPad, 2×2 in portrait, stacked on a phone), plus a Stickers button and the star count. Voice Rocket shows a "Start here!" badge until a range has been saved. The Stickers button shows a yellow dot when there are unseen stickers.
- **Voice Rocket:** a guided echo ladder that finds her range. It plays a note, she copies it (within 60 cents for 0.7 s), and it steps up by 2 semitones from D4 until she misses twice, then goes down from C4. It saves `pc.range`.
- **Sing Along:** a bird follows her voice and celebrates steady notes. The Record button makes a take, scores it, and logs it.
- **Catch the Star:** listen to a note, sing it back, and hold it within tolerance. Difficulty Easy/Medium/Hard is 40/30/20 cents held for 1.5/2/2.5 s. Notes are picked inside her range.
- **Echo Songs:** she picks from 6 public-domain songs (`SONGS`: Cuckoo, Hot Cross Buns, Are You Sleeping, Mary's Lamb, Twinkle, Ode to Joy), each written as [semitones above home note, beats] and split into short phrases. Each song is moved into her range (`songKey`). The app plays a phrase (beat 0.5 s) with the notes shown as bubbles. She sings it back in order: each note must be held 300 ms within 50/40/30 cents (follows the Catch the Star difficulty), repeated same-pitch notes count as one, and timing isn't judged. After 7 s stuck it replays the phrase, and after 2 tries it says "Good try!" and moves on. A song earns 3 stars if every phrase was caught, 2 if half, otherwise 1. The picker shows her best.
- **Make a song** (grown-ups' room): Justin taps a tune out on an on-screen piano (F3–C6), phrase by phrase, choosing a note length for each note, and gives it a name and a picture. Songs are saved in `pc.mysongs` as absolute MIDI and appear after the built-in songs in Echo Songs. "Import from text" reads letter-note tabs: one phrase per line (or split by `|` or `/`), notes like `C`, `F#4` or `Bb`, with the octave optional (it uses the nearest note to the previous one), lengths like `G:2`, and a first `# Title` line used as the name. A line of words right above a note line becomes that phrase's words (stored per phrase in `w`, editable in the editor). That whole note line is then one phrase, with `|` and `/` treated as bar lines. Other lines of words are skipped. In Echo Songs the words are drawn under the bubbles, one syllable per note: syllables are guessed (`sylCount`), `cas-tle` splits a word by hand, and a mismatch is fixed by stretching the last word or squeezing long words (`lyrLayout`). Words light up red when current and gold when caught, and stagger onto two rows on a phone. It opens in the editor to check before saving. "Copy as text" exports the same format. Copyrighted songs (e.g. "Castle on a Cloud") go in here, on the device only, and never into `SONGS` in the public repo.
- **Sticker book:** every 3 stars unlocks the next of 48 emoji stickers (`STK`), 12 per page. Stickers come from the star count, so Reset stars also resets them. A "New sticker!" pop-up appears the moment one unlocks (a win card waits until it's done). The next empty spot fills with little stars to show progress.
- **Grown-ups' room** (press and hold the button on Home for 1.5 s): last take on a piano roll, stats, tips, held notes, progress, settings, a live tuner, and "Copy report for Claude".

## Design rules (audience: 8-year-old)
- Kid screens use pictures over words, short big text (Fredoka), 60–72 px buttons, and no numbers, cents or charts. Detail stays in the Grown-ups' room.
- Feedback is always encouraging.

## Known issues and history
- **Pitch offset on iPad (solved, confirmed on device Dec 2026).** Justin reported that the notes played sounded off and that she had to sing "significantly higher" to match. The suspected cause is a sample-rate mismatch on iOS, because the AudioContext was created before getUserMedia. The fix in commit f5d32c3 creates the context after the mic is granted, at the track's sample rate. Confirmed: Play an A reads A4 on a phone tuner, and the in-app tuner closely matches the phone tuner on the iPad.
- **The loopback self-test doesn't work on iPad:** iOS echo cancellation removes the iPad's own speaker output from the mic. It was replaced with a live tuner plus a "Play an A" button, checked against a phone tuner app.
- **Speaker side confirmed OK (Dec 2026):** "Play an A" read A4 on Justin's phone tuner after the fix.
- **Tuner showed only "…" on iPad, and flickered on iPhone (fixed, confirmed on iPad):** the live detector ignored any input under a fixed RMS of 0.01. With auto-gain off, iPad mics usually sit below that. The gate now tracks the room's noise floor (gate = max(0.0006, 2.5× floor)), and YIN falls back to its best dip under 0.3 for breathy voices. The tuner shows a green mic-level bar, and the report includes the loudest mic level and room noise in dB.
- Next step: have Piper retry Catch the Star to check that she no longer feels she must sing higher.

## Testing
- Run `python3 tests/activities_test.py`. Playwright overrides `getUserMedia` with a simulated singer that echoes the app's reference tone (range G♯3–D5). It checks the Voice Rocket result, stars from Catch the Star, and the grown-ups gate, and writes screenshots to /tmp.
- Run `python3 tests/tuner_test.py`. It feeds a fake mic with a 440 Hz file and expects the tuner to read `A4 ±few¢`.
- Run `python3 tests/songs_test.py`. A simulated singer records each phrase the app plays and sings it back. It checks a perfect Cuckoo, the sticker pop-up before the win card, the retry then "Good try!" flow when off-key, a full Twinkle sung 20 cents flat, the new-sticker dot, and the book.
- Run `python3 tests/mysong_test.py`. It makes a 2-phrase song with the editor (including Undo), sings it in Echo Songs, then edits and deletes it. It also imports a pasted tab with lyrics mixed in, checks the Copy as text round trip, and imports a words-above-notes tab (public-domain Twinkle) to check the syllable layout under the bubbles.
- Run `python3 tests/tuner_stress_test.py`. It feeds voice-like signals (harmonics, vibrato, breath) at levels from -54 to -20 dB, with and without room noise, and expects the right note at least 80% of the time and no note on room noise alone.
- The tests use the preinstalled Chromium at /opt/pw-browsers/chromium when it's there.
- Headless Chromium can't reproduce iOS Safari audio quirks, so real-device checks are still needed.
