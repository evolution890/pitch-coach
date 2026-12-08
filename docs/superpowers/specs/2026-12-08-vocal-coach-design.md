# Vocal Coach: a voice conversation about her singing (design)

Date: 2026-12-08. Status: draft for Justin's approval.

## Why

Justin wants AI feedback on Piper's recordings that is professional, constructive and actually helps her voice improve. The app already measures a lot (key, drift, pitchiness, scoops, wobble, a practice note), but it reports it as a fixed card with one tip. Justin wants Piper to be able to **talk** with a coach: hear feedback on her singing explained out loud, ask "why?", and learn the ideas around singing (what a key is, why breath matters, how high notes work), not only get a verdict.

## What Justin decided

- **A spoken conversation**, not a written report.
- **Piper alone** with the coach. No grown-up needs to be there. Because a child talks to the model directly, Anthropic's usage policy asks for extra safeguards for products used by minors; the topic limits, voice-care and worry rules, time limits and transcripts below are those safeguards, and Justin should read that policy page once.
- **Two ways in:** a "Talk to my coach" button on the report card after a take (the chat is about that take), and a coach button on Home to ask anything at any time, using her recent singing as background.
- **Talk and show:** the coach can play notes and short phrases to demonstrate, play back a bit of her own take, and start Practise it! or open a song, after she agrees. When she finishes, she comes back to the coach, which knows how it went.
- **Uses everything the app knows** about her singing, and also explains related concepts.
- **Approach A:** Justin's own Anthropic API key, pasted into Backstage and saved only on the iPad, with a monthly spending limit set in the Anthropic Console. No server.

## Facts that shape it

- **Claude's API does not accept audio** (Dec 2026: text, images and PDFs only). The coach reads what the app measured. It never hears her voice. It must be honest about that ("I can't hear how your voice sounds, but I can see your notes").
- Audio-capable models from other companies would mean uploading Piper's singing. Rejected: the brief's "audio never leaves the device" stays true for her **singing**.
- **Her spoken words do leave the iPad:** Safari's speech recognition sends speech to Apple, and the text goes to Anthropic. Justin confirmed this trade-off is OK (2026-12-08). Saved takes and recordings stay local.
- The site is public, static and one file. The key must never be in the repo or the backup file.
- **Speech recognition in Home Screen web apps on iOS has a history of failing** (WebKit bugs and Apple forum reports for `webkitSpeechRecognition` in standalone web apps). The design must work without it (see Fallback), and the first iPad check is whether it works there.

## Goals

- Piper can hold a short spoken conversation with a warm, expert vocal coach about her singing and about singing in general.
- Feedback is specific to her data, constructive, and always encouraging: what went well, one thing to work on, why it matters, how to practise it.
- The coach demonstrates with sound (notes, phrases, her own clip) and can send her into the app's existing drills.
- Justin can see everything that was said and controls cost and time.

## Non-goals

- Judging tone, breathiness or strain (still parked; the coach can't hear her).
- Uploading recordings anywhere.
- A general chatbot. The coach only does singing, music, voices and performing.
- Replacing a real voice teacher, or accounts, sync or a server.

## Anti-goals (a failure even if it works)

- The coach feels like a test, nags, or makes her feel bad about her voice.
- Numbers, cents or charts reach Piper (spoken or on screen).
- She drifts into chatting about unrelated things, or shares personal details.
- A surprise bill, or the key leaking (repo, backup file, logs).
- Long lectures. An 8-year-old needs short turns.

## The experience

**Coach screen** (theater look, like the other kid screens): the coach is a character on the stage (my call: the owl that already appears in Practise it's "think it" step, in the theater style). Its words appear as big cream captions while it speaks. Below: a big **🎤 Hold to talk** button (72 px), and up to three **suggested reply** buttons the coach offers each turn ("Why do I go flat?", "Show me!", "What's a key?"). A ✕ / Take a bow button leaves.

**A turn:** she holds 🎤 and talks; her words show briefly; on release the app sends them. The coach answers in 1–3 short sentences, spoken by the iPad's voice (sentence by sentence, so it starts talking quickly), with captions. Hold-to-talk is my call: it stops the coach mistaking singing, or its own voice, for her talking.

**Which cards (my call):** "Talk to my coach" goes on the Spotlight (Sing Along) and Showtime! (Karaoke) report cards, the two kinds of saved take, including cards reopened from My recordings. Other games' cards don't get it in this version.

**From a report card:** the coach opens by talking about that take: one or two things that went well, then the one thing to work on, why, and an offer ("Want to hear the difference?" / "Want to practise that note?").

**From Home:** the coach greets her, mentions something from her recent singing, and asks what she'd like to know or work on.

**Show actions** (a fixed list; the coach can't do anything else in the app):
1. `play_notes`: play one note or a short phrase (up to 8 notes) by note name, with an optional small detune (up to ±50 cents) to demonstrate "a little flat/sharp". Notes stay F3–C6.
2. `play_my_take`: play a span (up to 6 s) of one of her saved takes, e.g. the shaky note.
3. `start_practise`: start Practise it! on a saved Sing Along take's practice note.
4. `open_activity`: open Rehearsal or Showtime! with a named song, Catch the Star, or Vocal Warm-up.

Actions 1–2 happen inside the coach screen. Actions 3–4 leave it, so the app shows a big **"Let's go!" / "Not now"** confirm (my call: she must tap, not just say yes). When the coach started an activity (my call), its ✕ returns to the coach instead of the usual place, and its end card gets a **Back to coach** button as the first button (Encore! and Take a bow still work as today). Back on the coach screen, the coach is told the result (card good rows, tip, stars) and responds. Activities she starts herself behave exactly as today.

## What the coach knows (sent as context, never shown to her)

- Her first name (set in Backstage; blank = "friend"), age 8, a beginner who loves musical theater.
- Range and home key (note names), song zone.
- The current take if opened from a card: its report card (good rows, tip), the analysis (key, drift, pitchiness level, scoops, wobble, notes outside the key, practice note and why), and the held-note list. Grown-up detail is fine for the model; the prompt forbids saying numbers.
- Recent saved takes (summaries), recent history, stars and stickers, best song stars, the song list (built-in and made, names only).
- A glossary of the app's own words (theater names, the report-card pictures and what each tip means) so the coach speaks the same language as the app.

## How the coach behaves (system prompt rules)

- A warm, expert children's vocal coach. Short turns (about 40 words), one idea at a time, simple words, a question or offer at the end.
- No numbers, cents or percentages. Use the app's images (balloon breath, frog hopping onto a lily pad, candle flame).
- Always encouraging: praise first, then one constructive point, framed as "next".
- Explains concepts on request at an 8-year-old's level, and connects them back to her singing.
- Stays on singing, music, voices, performing and theater. Gently steers back from anything else. Never asks for personal information.
- Honest about its limits: it sees her notes, not the sound of her voice.
- Voice care: if she says her throat hurts or feels scratchy, tell her to stop, rest, have water and tell a grown-up. No medical advice.
- If she says something worrying (sad, hurt, unsafe), respond kindly, suggest telling a grown-up she trusts, and flag the turn (Justin decided, 2026-12-08): the chat then ends with a gentle "Let's go find a grown-up to talk to" card, and the coach stays paused (sleeping owl) until a grown-up opens Backstage, where the flagged turn is shown at the top of the Vocal Coach section. Throat pain is handled the same way. No marker on Home.
- Song suggestions come from the app's song list; never quotes copyrighted lyrics.
- Uses show actions when sound would teach better than words, and asks before leaving the coach screen.

## Grown-up controls (Backstage → Vocal Coach)

- API key field (masked, with a Test button), saved outside the `pc.` prefix so Backup never includes it (my call: `pck.key`). A link and short steps for creating a key and setting a monthly spending limit in the Anthropic Console.
- Coach on/off (the coach buttons are hidden when off or when there's no key).
- Her first name.
- Daily time limit (default 15 minutes, counted while the coach screen is open) and turns per chat (default 20). At the turn cap the coach wraps up kindly and she can start a fresh chat later; at the daily limit it says goodbye and the coach buttons show a sleeping owl until tomorrow (my call).
- **When the coach can't reach Claude** (no network, bad key, spending limit reached): the coach screen shows the sleeping owl with "Your coach is resting. Ask a grown-up to check Backstage." (no error codes), and Backstage shows the actual error (my call).
- Model: Claude Opus 5.5 (default) or Claude Sonnet 5.5 (faster, cheaper).
- **Conversations:** the last 30 chats with date, where it started, and every line, flagged turns highlighted. Saved in localStorage (`pc.chats`, so they're in the backup), capped in size.
- The Claude report gets a short line on recent coach chats.

## Fallback when speech recognition isn't available

If `SpeechRecognition` is missing or fails (likely in some Home Screen setups), the 🎤 button is replaced by the suggested-reply buttons plus a "Type" button with a big text box. The coach still speaks. If speech synthesis is missing, captions alone carry it.

## Approaches considered

- **A. Key on the iPad, browser calls Claude directly (chosen).** No server, stays one file. Risk: the key is readable on the unlocked iPad; the Console spending limit caps the harm.
- **B. A Cloudflare Worker relay holding the key.** Key off the device, limits enforced server-side, but a second thing to host and maintain. Not chosen.
- **C. Hand off to the Claude app's voice mode.** No build, but it can't play notes or start drills in Pitch Coach, and Piper would be in a general chat app. Rejected.
- Audio-capable models from other providers: rejected for privacy (above).

## Builder notes (decided)

- Raw `fetch` to `https://api.anthropic.com/v1/messages` with `x-api-key`, `anthropic-version`, and `anthropic-dangerous-direct-browser-access: true`, streaming. The app is one file with no build step, so no SDK.
- Model `claude-opus-5-5` by default, adaptive thinking, low effort (voice needs quick replies). Client tools for the four show actions plus a `suggest_replies` field (or tool) for the reply buttons; turn flags via a tool or structured field.
- Handle `stop_reason: "refusal"` and network errors with a kind spoken line ("Let's try that another way!").
- Cache the system prompt and context with prompt caching.
- The pitch detector stays muted while the coach screen talks; tones from `play_notes` use the app's existing `tone()`.
- Ship in two PRs: (1) the coach talks: screen, voice in/out, fallback, context, prompt, `play_notes`, Backstage controls, limits, transcripts; (2) show actions that leave the screen: `play_my_take`, `start_practise`, `open_activity`, the confirm, and returning to the coach with the result.

## Left to the builder

- Exact visuals of the coach character and screen within the theater look.
- Exact context format and prompt wording (within the rules above).
- Storage caps, transcript layout, and how SSE parsing and sentence-by-sentence speech are done.
- Choice of iPad voice (prefer an enhanced English voice if present).

## Testing

Playwright, with the Anthropic API mocked by route interception (canned streaming replies with tool calls) and `SpeechRecognition` / `speechSynthesis` stubbed. Check: no coach without a key; the key is not in the backup file; the context includes the take's data and her range; no digits on the coach screen; captions and suggested replies; the typed fallback; `play_notes` plays tones; the confirm before leaving; Practise it and a song return to the coach with the result in the next request; daily limit and turn cap; transcripts and flags in Backstage; error and refusal lines.

On the iPad (Justin): does speech recognition work in the Home Screen app; is the coach's voice pleasant; is the reply speed OK for Piper; does she understand and enjoy it; check a few transcripts for tone and accuracy; confirm the spending limit is set.
