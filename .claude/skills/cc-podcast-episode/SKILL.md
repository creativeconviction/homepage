---
name: cc-podcast-episode
description: Turn a raw Creative Conviction interview (audio, or video whose audio is used) into the finished episode, with the published article as the cut guide. Produces an edited MP3 with CC's own music (Postcast Intro + Postcast Loop) and a captions-and-photos YouTube video in the CC style (the Thais episode, Dec 2026, is the master reference), with the animated intro, chapters and a thumbnail. Stops twice for Libbie's sign-off, once on a timestamped cut list and once on a preview. Use when someone shares a raw interview recording and wants the podcast episode or YouTube video made, or names this skill. Replaces Descript, and builds on podcast-ready, cutting more fillers and pauses.
---

# CC podcast episode, from the raw recording to the finished video

You are the editor. The article on creativeconviction.ai is what the conversation became, so it
decides what stays, in what order, and how names are spelled. The scripts do the audio and the
video. Your job is the editing, and it has to be perfect: the bar is "100% perfect", and there is
no room for error.

**The Thais Castello Branco episode (Dec 2026) is the master.** Where anything here or in older
notes (the Kelin episode) disagrees with how Thais was made, Thais wins.

Scripts are in `.claude/skills/cc-podcast-episode/scripts/` (`$S`). Rayouf's `podcast-ready`
skill supplies setup, transcription and mastering (`$R` = `.claude/skills/podcast-ready/scripts/`).
Work in a scratch folder (`$W`), never in the repo, and never commit an episode's plan, audio,
transcripts or the music (the repo is public).

## Her rules (each one is a note she gave; they apply to every episode)
- **Captions:** every sentence on screen is grammatically correct with perfect punctuation, and
  matches what is said. The article and her Granola notes are the source of truth for what each
  sentence says. No filler is ever written on screen ("I don't know", a leading "so" / "and so",
  "yeah", "like", repeats such as "we're, we're", stray starts such as "It's I'm"). No capital
  letter mid-sentence when a sentence carries over to the next screen.
- **Audio:** never clip a word. Each cold-open quote ends exactly where she picks.
- **Design:** never italic EB Garamond. If a second style is needed, use Inter. Change one element
  at a time (size or colour), not several. Highlights are always the full stripe (a solid block
  behind the text, touching the top and bottom of the letters like the site's titles), never a
  thin marker stripe. Use only CC's own colours and the site's paper grain.
- **Guest colour:** each guest gets the next colour in the site's cover colour cycle
  (`assets/topline.js`): Kelin blue, Thais red (#EF5B3E). Use it for every asset of that guest:
  the portrait filter, the folder, the site page.
- **Re-renders:** when she says she has more notes coming, wait for all of them before rendering.
  Never publish, upload or send anything; that is hers.

## What you need

| Input | Where it comes from |
|---|---|
| Raw recording (audio or iPhone video) | Her. Uploads over 30 MB fail in chat: ask her to split it in two in QuickTime (Cmd+T, halves that overlap a little), then line the halves up on the audio (cross-correlate the overlap) and join them. Only the audio is used. |
| Word-timed transcript of the **raw** audio | `$R/transcribe.py` where huggingface.co is reachable. Otherwise faster-whisper (large-v3, word timestamps) run in a claude.ai chat and dropped in as a JSON file. An edited transcript can't time cuts on its own. |
| The article | `interviews/<slug>/index.html` in this repo: order, quotes, photos, names, role, recorded date. |
| Her Granola notes | Speaker labels and what was really said where Whisper is unsure. |
| Music | "Postcast Intro.wav" and "Postcast Loop.wav" in the "Podcast recordings" Drive folder, copied to `$W/in/music_intro.wav` and `$W/in/music_loop.wav`. Never commit them. |
| Guest photo | The article's cover photo (`interviews/images/<slug>.jpg`) in the guest's colour filter. |

Ask only for what you can't get yourself.

## Steps

### 1. Prep
```bash
bash $R/setup.sh $W/venv                          # ffmpeg + faster-whisper (once per machine)
ffmpeg -v error -y -i $W/in/raw.m4a -vn -ac 1 -ar 48000 $W/full48k.wav
ffmpeg -v error -y -i $W/in/raw.m4a -vn -ac 1 -ar 16000 $W/mono16k.wav
$W/venv/bin/python $R/transcribe.py $W/mono16k.wav $W/transcript_raw.json
```
`transcript_raw.json` is a list of segments, each with `words: [{"w", "s", "e", "spk"}]`. Label
speakers (`spk`) from the Granola notes. Hosts' words show in pink, the guest's in ink.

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
- **Cold open:** 3 or 4 quotes she picks from the article (offer options; she chooses). Each starts
  and ends on a whole sentence, and ends exactly where she says.
- **Body:** the conversation in the article's order. Leave out small talk and anything the article
  left out. A reordered piece must not make the question sound like it jumps.
- **Cuts:** cuts inside a body piece, each with its reason.

Then write `$W/plan.json`. The Thais values are the defaults:
```json
{
  "guest": "Full Name", "hosts": ["Libbie", "Rayouf"], "folder_gap": 1.0,
  "cold_open": [{"photo": "..."}],
  "chapters": [{"at": "first words of the section, as they are in the edit", "title": "Short title"}],
  "music": {"theme": "in/music_intro.wav", "loop": "in/music_loop.wav", "intro_music_seconds": 12.1,
            "under_cold_open_db": -13, "swell": 3.0, "theme_crossfade": 4.9},
  "video": {"guest": "Full Name", "title": "Article title", "cover_photo": ".../guest-red.jpg",
            "grain": ".../assets/grain.png", "guest_color": [239, 91, 62], "guest_color_edge": [180, 55, 35],
            "intro_speed": 1.5, "card": "news", "card_seconds": 6.0,
            "role": "Founder and CEO of Company", "recorded": "Recorded November 2026",
            "text_fixes": {"Libby": "Libbie"}}
}
```
- `text_fixes` corrects how Whisper heard names and brands, with the article's spelling. Two-word
  fixes ("Tais Labs": "Taste Labs") are applied before one-word ones.
- `role` and `recorded` come from the article's header. Check the recorded month with her if the
  page's date was a guess.
- Leave `intro_slot` out: there is no hosts' intro (her call). Add `"intro_slot": 20` only if she
  asks for one.

Give the transcript the article's casing and punctuation:
```bash
python3 $S/article_style.py $W $W/article.txt   # article.txt: the article's text, one paragraph a line
```

### 3. Checkpoint 1: the cut list
```bash
python3 $S/cutlist.py $W
```
Send her `cutlist.md`: the quotes, the pieces in order with times, every cut with its reason, and
any flags. **Touch no audio until she says yes.**

### 4. Edit, master, mix
```bash
python3 $S/edit.py $W --limit 300       # first 5 minutes only, until she likes it
python3 $R/master.py $W/speech_edit.wav $W/speech_master.wav
python3 $S/mix.py $W
ffmpeg -v error -y -i $W/episode_mix.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 48000 -c:a libmp3lame -b:a 160k $W/episode.mp3
```
How `edit.py` cuts:
- **In the audio, not the transcript:** every cut edge snaps to the quietest point nearby.
- **Never clip a word:** if part of a kept word's sound falls in a gap (or past a quote's end), the
  edge moves out to the next silence. The run prints "words cut short", which must be empty.
- **Fillers:** um, uh, a filler "like", "you know", stutters and restarts are removed, unless the
  filler runs into the next word with no quiet point (it stays in the audio, hidden on screen).
- **Pauses:** capped at `max_gap`, or `turn_gap` between speakers, judged against the room tone.
- **Joins:** a 25 ms crossfade inside silence. `cuts_review.md` lists every cut with episode times.
- **Word keys:** `words_out.json` gives each word `t`, its start in the raw recording. Caption fixes
  are keyed by it, so they survive any change to the cuts.

How `mix.py` uses the music (it must feel like one song):
- The loop plays softly under the cold open, then swells over 3 s after the last quote.
- The theme takes over where it sounds most like what the loop is playing: lined up to the sample,
  about two bars of equal-power crossfade (`theme_crossfade` 4.9), loudness matched. Check the mix
  level in half-second steps through the hand-over: it should hold within about 2 dB.
- The theme is trimmed from the front, so it always ends on its own last note.
- The folder opens over that last note and the first question follows about a second later.
- The loop comes back under the goodbye and rises after the last word.

### 5. Captions, checked by hand
After the edit, align the kept words to the article and read every screen:
```bash
python3 $S/align_captions.py $W     # captions_auto.json + captions_review.txt
```
`captions_review.txt` lists the on-screen text in order and marks every run the article doesn't
have word for word (`[EXTRA]`, `[DIFFERS]`). The article is condensed, so many spoken lines won't be
in it: read each of those against the audio and her Granola notes. Write the result to
`$W/captions.json`:
```json
{"t:314.81": "here.", "t:307.31": "space,", "t:494.65": "generation-defining", "t:495.30": ""}
```
A key is `t:` and the word's raw start time from `words_out.json` (2 decimals), never a word
index. A value is shown exactly as written; `""` keeps a word off screen. Before any render, print
the full on-screen text and read it sentence by sentence: grammar, punctuation, capitals, names,
no filler, and the meaning matches what was said.

### 6. Checkpoint 2: preview, then the full episode
```bash
rm -rf $W/frames && python3 $S/video.py $W $W/episode.mp3 $W/preview.mp4 --to 300
```
Look at still frames through the cold open, the intro and the first screens before you send it.
Fix each note she gives, turn it into a rule for the rest of the episode, and wait for all her
notes before the next render. Only after her yes, run `edit.py` with no `--limit`, check the
captions for the whole episode, then master, mix and render:
```bash
python3 $S/video.py $W $W/episode.mp3 $W/episode.mp4         # also writes chapters.txt
python3 $S/thumbnail.py <cover photo> <grain.png> $W/thumbnail.png --scale 2
```
Chapter phrases must be the words as they are in the edit; fix any the run reports as not found.

## The video
- **Page:** 1920x1080, CC paper #F1EFEA with the site grain. Spoken words fill the screen in
  EB Garamond regular and reveal as they're said. Hosts in pink #F37DB6, the guest in ink. No name
  labels. A pause over 1.6 s starts a new screen, but a sentence never splits mid-clause across a
  pause; long screens break after a comma.
- **Cold open:** each quote with a picture in the left half. By default the picture fills the half
  edge to edge. A picture that must be seen whole (a logo, a circle, artwork) is shown on paper:
  `python3 $S/contain_photo.py in.png out.jpg` and use `out.jpg`. An animated GIF loops in the left
  half (`photo_trim` trims a border).
- **Intro, over the theme (`anim.py`, `intro_speed` 1.5):**
  1. The Creative Conviction wordmark assembles like the first load of creativeconviction.ai, with
     no tagline.
  2. The guest card, 6 s (`card: "news"`, `card_seconds: 6`): the article title is wiped on in a
     full highlight band, left to right like a highlighter, big, filling the top down to the name
     line, then shrinks into a band across the top. The guest's photo fades in as it shrinks. The
     full name types out across the width. Then the role (bottom left) and "Recorded <Month Year>"
     (bottom right), level with the bottom of the photo, type out at the same time. All EB Garamond
     regular, black, sizes only. No lines, no logo on the card.
  3. A flat folder in the guest's colour (no outline, no shadow) is pulled in by its tab until it
     covers the screen, then fades back to paper, and the first question starts.
  `card: "classic"` brings back the Kelin card (photo slides left, name typed, title handwritten).
- **End card:** the wordmark alone, no URL line.
- **Thumbnail:** the cover photo as a centred square on paper with grain, 1280x720.

Known gap: the wordmark (`frames.py`) still sets "Conviction" in italic EB Garamond, as the site
logo does. Her rule bans italic Garamond; ask her before changing the logo.

## Hand-off
Copy the deliverables (`episode.mp3`, `episode.mp4`, `chapters.txt`, `thumbnail.png`) to the
project files and attach them to your message. Publishing to YouTube and Substack is hers.
