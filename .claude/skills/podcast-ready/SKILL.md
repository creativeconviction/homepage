---
name: podcast-ready
description: Turn a raw Creative Conviction interview recording (audio, or video whose audio is used) into the podcast-ready episode MP3, using the published article as the cut guide and CC's own music (Postcast Intro + Postcast Loop). Cuts on the audio so no word is ever clipped, removes fillers and long pauses, follows the article's order, builds the cold open from the guest's single strongest line (with 10 alternates offered), blends the music into one song, and masters to -16 LUFS. Stops for Libbie's sign-off on a timestamped cut list before touching audio. Use when someone shares a raw interview/podcast recording and wants it edited, cleaned up, "made podcast ready", or turned into an episode. For the YouTube video, run cc-video-build on the same work folder afterwards.
---

# Podcast-ready episode from a raw recording

You are the editor. The article on creativeconviction.ai is what the conversation became, so it
decides what stays, in what order, and how names are spelled. The scripts do the audio work; your
job is the editorial judgment, and it has to be perfect: there is no room for error. Never change
what the guest means.

**The Thais Castello Branco episode (Dec 2026) is the master.** Where anything here or in older
notes (the Kelin episode) disagrees with how Thais was made, Thais wins.

Scripts live in `.claude/skills/podcast-ready/scripts/` (`$S`). Work in a scratch folder (`$W`),
never in the repo, and never commit an episode's plan, audio, transcripts or the music (the repo
is public). The one audio file in the skill is the hosts' welcome, which is already public. The video is a second skill, `cc-video-build`, that reads this skill's outputs.

## Her rules for the audio
- **Never clip a word.** Not at a cut, not at a quote's end. `edit.py` prints "words cut short",
  which must be empty before anyone hears it.
- **Each cold-open quote ends exactly where she picks.**
- **One cold-open quote, then the hosts' welcome, every episode** (her calls, Dec 17): the quote,
  the swell, then "Welcome to Creative Conviction. I'm Libbie. And I'm Rayouf. Each episode, we
  sit down with someone exceptional at their craft across creativity and technology." in their
  own voices (`assets/cc-welcome.mp3`, from the Kelin episode) over the theme, with the music
  lowered under it (`welcome_duck_db`, -9). The video shows the wordmark, then the guest card from
  "Each episode". The theme ends after the welcome, then the first question. `mix.py` does this by
  default; `"welcome": false` in `plan.json` leaves it out.
- **The music feels like one song.** The hand-over from the loop to the theme must not jolt.
- **Wait for all her notes before re-running.** When she says more notes are coming, hold.
- Never publish, upload or send anything; that is hers.

## What you need

| Input | Where it comes from |
|---|---|
| Raw recording (audio or iPhone video) | Her. Uploads over 30 MB fail in chat: ask her to split it in two in QuickTime (Cmd+T, halves that overlap a little), then line the halves up on the audio (cross-correlate the overlap) and join them. Only the audio is used. |
| Word-timed transcript of the **raw** audio | `$S/transcribe.py` where huggingface.co is reachable. Otherwise faster-whisper (large-v3, word timestamps) run in a claude.ai chat and dropped in as a JSON file. An edited transcript can't time cuts on its own (`align.py` + `refine.py` map one back onto the raw file if that's all there is). |
| The article | `interviews/<slug>/index.html` in this repo: order, quotes, names. Save its text, one paragraph a line, as `$W/article.txt`. |
| Her Granola notes | Speaker labels and what was really said where Whisper is unsure. |
| Music | "Postcast Intro.wav" and "Postcast Loop.wav" in the "Podcast recordings" Drive folder, copied to `$W/in/music_intro.wav` and `$W/in/music_loop.wav`. Never commit them. |

Ask only for what you can't get yourself.

## Steps

### 1. Prep
```bash
bash $S/setup.sh $W/venv                          # ffmpeg + faster-whisper (once per machine)
ffmpeg -v error -y -i $W/in/raw.m4a -vn -ac 1 -ar 48000 $W/full48k.wav
ffmpeg -v error -y -i $W/in/raw.m4a -vn -ac 1 -ar 16000 $W/mono16k.wav
$W/venv/bin/python $S/transcribe.py $W/mono16k.wav $W/transcript_raw.json
```
`transcript_raw.json` is a list of segments, each with `words: [{"w", "s", "e", "spk"}]`. Label
speakers (`spk`) from the Granola notes.

### 2. Plan: read the article against the transcript
Write `$W/timeplan.json` (all times in the raw recording):
```json
{
  "cold_open": [{"t0": 1017.2, "t1": 1021.3, "photo": ".../photos/guest-red.jpg"}],
  "body": [[282.2, 520.5], [821.8, 928.8]],
  "cuts": [[289.7, 291.8, "why, in a few words"]],
  "max_gap": 0.5, "turn_gap": 0.6
}
```
- **Cold open: one guest line.** Libbie wants a single quote, never a montage (Dec 2026), so put
  exactly one entry in `cold_open`. It starts and ends on a whole sentence, makes sense with zero
  context and is surprising, quotable or vivid; a belief or a vivid image usually wins, and the
  article's title line is a strong default. Avoid anything sensitive or off the record, and pick a
  line that is still in the edited interview. Render with your pick, and in the hand-off list 10
  other strong options, each with its timestamp, so she can swap one in without another
  listen-through. Vary them: funny, concrete, big-picture, about the company.
- **Body:** the conversation in the article's order, from the first real question. Leave out mic
  checks, small talk, consent, format preambles and anything the article left out. Move whole
  question-and-answer units only; a reordered piece must not make the question sound like it
  jumps, and never splice two thoughts into a new claim.
- **Cuts:** cuts inside a body piece, each with its reason. Cut hosts coordinating ("do you want
  to take the next one"), logistics, tech problems and restarts (keep the clean take), anything
  off the record (always tell her), and everything after the goodbye. Keep the warm goodbye.

Then the `plan.json` blocks this skill uses. The Thais values are the defaults in the code, so
only `guest`, the paths and anything that differs need writing:
```json
{
  "guest": "Full Name", "hosts": ["Libbie", "Rayouf"], "folder_gap": 1.0,
  "music": {"theme": "in/music_intro.wav", "loop": "in/music_loop.wav", "intro_music_seconds": 12.1,
            "under_cold_open_db": -13, "swell": 3.0, "theme_crossfade": 4.9}
}
```
`music.welcome_db` (0) is the welcome's level against the voices and `welcome_tail` (1.5) how
long the theme runs on after it. `folder_gap` is the gap after the theme's last note where the video's folder transition plays.
Leave `intro_slot` out. If she asks for a longer hosts' intro after the theme, run `$S/intro.py` on their recording
(it writes `intro_master.wav`, which `mix.py` then places after the theme).

Give the transcript the article's casing and punctuation (the filler rules lean on it):
```bash
python3 $S/article_style.py $W $W/article.txt
```

### 3. Checkpoint: the cut list
```bash
python3 $S/cutlist.py $W
```
Send her `cutlist.md`: the quotes, the pieces in order with raw times, every cut with its reason,
and any flags. **Touch no audio until she says yes.**

### 4. Edit, master, mix
```bash
python3 $S/edit.py $W --limit 300       # first 5 minutes only, until she likes it; no --limit for the full run
python3 $S/master.py $W/speech_edit.wav $W/speech_master.wav
python3 $S/mix.py $W
python3 $S/finalize.py $W "Guest Name" $OUT   # -16 LUFS <slug>.mp3 + opening preview, and $W/episode.mp3 for the video
```
How `edit.py` cuts:
- **In the audio, not the transcript:** silence is judged against this recording's own room tone,
  and every cut edge snaps to the quietest point nearby.
- **Never clip a word:** if part of a kept word's sound falls in a gap (or past a quote's end),
  the edge moves out to the next silence (the rescue pass). "words cut short" must be empty.
- **Fillers:** um, uh, a filler "like" or "you know" (one the article didn't keep), stutters and
  restarts are removed, unless the filler runs into the next word with no quiet point; then it
  stays in the audio and is hidden on screen. Laughter and breaths stay.
- **Pauses:** capped at `max_gap`, or `turn_gap` between speakers.
- **Joins:** a 25 ms crossfade inside silence. `cuts_review.md` lists every cut with episode times.
- **Word keys:** `words_out.json` gives each kept word `t`, its start in the raw recording, so
  caption fixes in the video survive any change to the cuts. Words cut from the audio never
  reach the screen.

How `mix.py` uses the music (it must feel like one song):
- The loop plays softly under the cold open, then swells over 3 s after the last quote.
- The theme takes over where it sounds most like what the loop is playing: lined up to the
  sample, about two bars of equal-power crossfade (`theme_crossfade` 4.9), loudness matched. Check
  the level in half-second steps through the hand-over: it should hold within about 2 dB.
- The theme is trimmed from the front, so it always ends on its own last note.
- The first question follows about a second (`folder_gap`) after that note.
- The loop comes back under the goodbye and rises after the last word.

### 5. QA before she hears it
```bash
python3 $S/qa.py $W $OUT/<slug>.mp3       # needs the venv's faster-whisper
```
- Section loudness: cold open and interview within ~2 LU; music alone a few LU quieter.
- Read every join's transcript in `qa.txt`; a join that ends mid-word is a bug to fix.
- "words cut short" from `edit.py` is empty, and each quote ends where she picked.

### 6. Hand-off
Send the MP3 and the opening preview. Summarize: length before and after, the cold-open line plus 10 numbered alternates (quote +
timestamp),
every cut (one line each), any reorders, and fillers removed. Then build the video with
`cc-video-build` from the same `$W`. Fix each note she gives, turn it into a rule for the rest of
the episode, and wait for all her notes before the next run.

## Music
- CC's own tracks: "Postcast Intro" (the theme) and "Postcast Loop". Same tracks every episode.
- Too loud under the quotes: lower `under_cold_open_db`. A jolt at the hand-over: raise
  `theme_crossfade` or check that the theme lands on the loop's beat.

## Older path (Kelin era, kept working)
`edit_phrases.py` (phrase-based `plan.json` with `cold_open`/`body`/`cut` by quoted phrases,
writes `edited_speech.wav`) and `mix_track.py` (one licensed track with a bed under a hosts'
intro, `music.credit` for the show notes) are the original podcast-ready path. Use them only if
someone asks for that style; the Thais path above is the default.

If a hosts' intro is ever recorded, keep it under 40 seconds, both hosts on one mic:
> **Libbie:** Hi, I'm Libbie.
> **Rayouf:** And I'm Rayouf. Welcome to Creative Conviction: conversations with people exceptional at their craft, across technology and culture.
> **Libbie:** Today we're joined by [guest], [one line: what they make].
> **Libbie:** Here's [guest first name].
