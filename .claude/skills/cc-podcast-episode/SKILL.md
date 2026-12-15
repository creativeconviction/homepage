---
name: cc-podcast-episode
description: Turn a raw Creative Conviction interview (audio, or video whose audio is used) into the finished episode, with the published article as the cut guide. Produces an edited MP3 with CC's own music (Postcast Intro + Postcast Loop), a captions-and-photos YouTube video in the CC style with the animated intro, chapters and a thumbnail. Stops twice for Libbie's sign-off, once on a timestamped cut list and once on a preview. Use when she shares a raw interview recording and wants the podcast episode or YouTube video made, or names this skill. Replaces Descript, and builds on podcast-ready, cutting more fillers and pauses.
---

# CC podcast episode, from the raw recording to the finished video

You are the editor. The article on creativeconviction.ai is what the conversation became,
so it decides what stays, in what order, and how names are spelled. The scripts do the
audio and the video. Your job is the editing, and it has to be perfect: Libbie listens
closely and the bar is "100% perfect".

Scripts are in `.claude/skills/cc-podcast-episode/scripts/` (`$S`). Rayouf's
`podcast-ready` skill supplies setup, transcription and mastering (`$R` =
`.claude/skills/podcast-ready/scripts/`). Work in a scratch folder (`$W`), never in the repo,
and never commit an episode's plan, audio or transcripts (the repo is public).

## What you need

| Input | Where it comes from |
|---|---|
| Raw recording (audio or iPhone video) | Libbie. A big video can come through Google Drive (pull it with the Drive connector). Only the audio is used. |
| Word-timed transcript of the **raw** audio | `$R/transcribe.py` where huggingface.co is reachable. Otherwise, Whisper `small.en` with word timestamps run in a claude.ai chat, saved as JSON. An edited or cleaned transcript can't time cuts on its own. |
| The article | `interviews/<slug>/index.html` in this repo: order, highlighted quotes (cold open), photos, spelling of names. |
| Music | "Postcast Intro.wav" and "Postcast Loop.wav" in the "Podcast recordings" Drive folder. Never commit them. |
| Hosts' intro | Recorded each episode. Until it exists, leave a 20 s slot (`"intro_slot": 20`). |
| Guest photo and colour | The article's cover photo (`interviews/images/<slug>.jpg`), already in its colour filter. Its main colour is the folder colour in the intro. |

Ask her only for what you can't get yourself: the recording, the music if it isn't in
`$W/in/` yet, the hosts' intro, and the raw-audio transcript when transcription is blocked.

## Steps

### 1. Prep
```bash
bash $R/setup.sh $W/venv                          # ffmpeg + faster-whisper (once per machine)
ffmpeg -v error -y -i $W/in/raw.mov -vn -ac 1 -ar 48000 $W/full48k.wav
ffmpeg -v error -y -i $W/in/raw.mov -vn -ac 1 -ar 16000 $W/mono16k.wav
$W/venv/bin/python $R/transcribe.py $W/mono16k.wav $W/transcript_raw.json
```
`transcript_raw.json` is a list of segments, each with `words: [{"w", "s", "e", "spk"}]`. Label
speakers (`spk`) from the Granola transcript or by ear. Hosts' words are shown in pink.

### 2. Plan: read the article against the transcript
Write `$W/timeplan.json`. All times are in the raw recording:
```json
{
  "cold_open": [{"t0": 256.0, "t1": 266.9, "photo": ".../interviews/<slug>/images/<file>.jpg"}],
  "body": [[183.9, 369.2], [59.0, 63.9]],
  "cuts": [[646.5, 674.9, "why, in a few words"]],
  "max_gap": 0.5, "turn_gap": 0.6,
  "flags": ["anything sensitive she should decide on"]
}
```
- **Cold open:** the article's highlighted quotes, 3 or 4 of them, each with the article photo that
  sits nearest it. Each quote must start and end on a whole sentence.
- **Body:** the conversation in the article's order. Leave out the small talk before and after,
  and anything the article left out. When a reordered piece starts, the listener must not
  hear a jump in the question.
- **Cuts:** cuts inside a body piece, each with its reason.
- **Optional:** with a transcript of an earlier edit mapped onto the raw file (`align.py`,
  then `refine.py`), set `ref_transcript` to reuse that edit's small cuts.

Then write `$W/plan.json`. The edit reads `timeplan.json`, and the mix and video read this file:
```json
{
  "guest": "Full Name", "hosts": ["Libbie", "Rayouf"], "intro_slot": 20,
  "cold_open": [{"photo": "..."}],
  "chapters": [{"at": "first words of the section", "title": "Short title"}],
  "music": {"theme": "in/music_intro.wav", "loop": "in/music_loop.wav", "intro_music_seconds": 17.6,
            "under_cold_open_db": -13, "swell": 3.0, "theme_crossfade": 2.5},
  "video": {"guest": "Full Name", "title": "Article title", "cover_photo": ".../interviews/images/<slug>.jpg",
            "grain": ".../assets/grain.png", "guest_color": [94, 158, 231], "guest_color_edge": [50, 95, 170],
            "text_fixes": {"Libby": "Libbie"}}
}
```
`text_fixes` corrects how Whisper heard names and brands. Use the article's spelling.

Then give the transcript the article's casing and punctuation, so captions read right and the
filler rules catch a "like" or "you know" that Whisper left without commas:
```bash
python3 $S/article_style.py $W $W/article.txt   # article.txt: the article's text, one paragraph a line
```

### 3. Checkpoint 1: the cut list
```bash
python3 $S/cutlist.py $W
```
Send her `cutlist.md`: the cold-open quotes, the pieces in order with times, every cut with its
reason, and any flags. **Touch no audio until she says yes.**

### 4. Edit, master, mix
```bash
python3 $S/edit.py $W --limit 300       # first 5 minutes only, until she likes how it sounds
$W/venv/bin/python $R/master.py $W/speech_edit.wav $W/speech_master.wav
python3 $S/mix.py $W
ffmpeg -v error -y -i $W/episode_mix.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 48000 -c:a libmp3lame -b:a 160k $W/episode.mp3
```
How `edit.py` cuts, and why (each rule is a note from her):
- **Cut in the audio, not the transcript:** Whisper's times drift by up to a second. Every cut
  edge snaps to the quietest point nearby, so no word is clipped.
- **Fillers:** um, uh, a filler "like", "you know", stutters and restarts are removed.
  - When a filler runs straight into the next word with no quiet point, it stays, because a cut there sounds clipped.
  - A "like" that sounds natural can stay in the audio.
- **Pauses:** measured on the audio and capped at `max_gap`, or `turn_gap` between speakers.
  Breaths stay. Silence is judged against the recording's own room tone, so a phone recording in
  a room works as well as a quiet studio (override with `sil_db` / `quiet_db` in timeplan.json).
- **A word cut on purpose is never on screen,** even when Whisper's times overlap the audio kept next to it.
- **Joins:** a 25 ms crossfade inside silence at every join.
- **Review:** `cuts_review.md` lists every cut and every filler put back, with episode times.

How `mix.py` uses the music:
- **Cold open:** the loop plays softly under the quotes, loud enough to hear.
- **After the last quote:** the loop swells over 3 s. Then the theme takes over with an equal-power crossfade, entering on the loop's beat. The loop repeats seamlessly, so there is never a jump or skip in the beat.
- **Theme:** trimmed from the front, so it always ends on its own last note.
- **Hosts' intro:** comes in after the theme (or the slot does).
- **End:** the loop comes in under the goodbye and rises after the last word.

### 5. Checkpoint 2: preview, then the full video
```bash
python3 $S/video.py $W $W/episode.mp3 $W/preview.mp4 --to 300
```
Send her the preview. Fix each note she gives, turn each one into a rule for the rest of the
episode, and send it again. Only after her yes, run `edit.py` with no `--limit`, then master,
mix and render the whole episode:
```bash
python3 $S/video.py $W $W/episode.mp3 $W/episode.mp4         # also writes chapters.txt
python3 $S/thumbnail.py <cover photo> <grain.png> $W/thumbnail.png --scale 2
```

## The video (the Kelin v2 style, with her notes)
- **Background and type:** 1920x1080, CC paper #F1EFEA with the site grain. Spoken words are full screen in EB Garamond and reveal as they're said (karaoke). Hosts are in pink #F37DB6, the guest in ink. No name labels.
- **Captions:**
  - On-screen text matches what's heard, punctuated as spoken ("Now, what…" as one sentence).
  - **Filler words are never written on screen,** even when they stay in the audio.
  - A pause longer than 1.6 s starts a new screen.
- **Cold open:** each quote with its photo, which fills the left half of the screen edge to edge.
- **Animated intro (`anim.py`), over the theme while nobody talks:**
  - The CC wordmark assembles like the first load of creativeconviction.ai, a little slower, with no tagline.
  - The guest's square photo appears centred, then slides left.
  - The name is typed in, then the article title is handwritten in one stroke, in black.
  - The title holds until the theme ends. After the hosts' intro, right before the first question, a flat folder in the guest's colour (no outline, no shadow) is pulled in by its tab until it covers the screen, then the colour fades back to paper (`folder_gap`, 2.7 s, leaves room for it in the mix).
- **End card:** the Creative Conviction wordmark alone, with no URL line.
- **Thumbnail:** the cover photo as a centred square on paper with grain, 1280x720.

## Hand-off
Copy the deliverables (`episode.mp3`, `episode.mp4`, `chapters.txt`, `thumbnail.png`) to the
project files, and attach them to your message. Publishing to YouTube and Substack is hers.

## Never clip a word (her note, Dec 15)
edit.py checks every kept word: if part of its sound falls in a gap between kept regions (or past a
quote's end), the edge moves out to the next real silence, or the two regions join and the filler in
between stays in the audio, hidden on screen. The run prints "words pulled back in whole" and
"words ... cut short" (should be empty).

## Guest colour and pacing
- The guest's colour follows the site's cover colour cycle (assets/topline.js): Kelin sky/blue, Thais red
  (#EF5B3E). Set video.guest_color, the red/blue portrait as cover_photo, and the cold-open portrait to match.
- video.intro_speed (Thais: 1.5) plays the wordmark and guest card faster; cut music.intro_music_seconds by
  the time saved so the animation still ends on the theme's last note.
- A cold-open photo can be an animated GIF (cold_open[k].photo_trim trims a border); it loops in the left half.

## Captions are edited by hand (her rule, Dec 15)
Every sentence on screen must be grammatically correct with perfect punctuation, and no filler phrase is ever
written ("I don't know", a leading "so" / "and so", "yeah", repeats like "we're, we're", stray starts like "It's I'm").
After each render, read pages.txt (every screen's text) line by line and write captions.json in the work folder:
{"t:<word start in the raw recording, 2 decimals>": "Display text"} or "" to keep a word off screen (keys are raw times
from words_out.json `t`, never word indexes: an index moves when the cut changes and the fix lands on the wrong word).
The article and her Granola notes are the source of truth for what each sentence says; check every screen against them. Words in captions.json are shown exactly
as written. A screen starts with a capital only where a sentence or turn starts; a mid-sentence pause no longer
splits a screen, and long screens break after a comma before falling back to mid-clause.


## Music hand-over and no hosts' intro (her notes, Dec 15)
- The loop under the quotes and the theme must feel like one song. mix.py finds the spot in the theme that sounds most like what the loop is playing, lines them up to the sample, and crosses over about two bars (theme_crossfade 4.9 s) with an equal-power fade (cos/sin, not squared), matching loudness where the two meet. Check the mix level in half-second steps through the hand-over: it should hold within about 2 dB.
- When the hosts haven't recorded an intro, leave "intro_slot" out: the wordmark and guest card play over the theme, the folder opens over the theme's last note, and the first question follows about a second after it (folder_gap 1.0).
