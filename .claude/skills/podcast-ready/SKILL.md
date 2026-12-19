---
name: podcast-ready
description: Turn a raw Creative Conviction interview recording into a podcast-ready episode. Builds a cold open from the guest's single strongest line (with 10 alternates offered), a calm music bed that rises and then sits under the hosts' (Libbie & Rayouf) intro, cuts behind-the-scenes talk, ums and long pauses, reorders sections so the conversation follows the written interview, and masters to -16 LUFS MP3. Use when the user shares a raw interview/podcast audio or video file and wants it edited, cleaned up, "made podcast ready", or turned into an episode.
---

# Podcast-ready episode from a raw recording

You are the editor. The scripts do the audio work; your job is the editorial judgment:
which lines open the show, what is behind-the-scenes talk, and what order the
conversation should run in. Never change what the guest means.

Scripts live in `.claude/skills/podcast-ready/scripts/` (call it `$S`). Do all work in a
scratch folder (call it `$W`), never in the repo.

## What you need from the user

| Input | Required | Notes |
|---|---|---|
| Raw interview (audio or video, any format) | yes | |
| Hosts' recorded intro | usually | If missing, offer a script (template below) and build the episode without it in the meantime |
| Guest name + slug | yes | slug like `kelin-carolyn-zhang` |
| Alternate recording of a host's intro lines (e.g. a phone memo) | optional | Use when one host sounds worse or louder on the main intro file |
| Music track | optional | Default: a calm, jazzy royalty-free track (see Music) |

Uploaded files usually land in the session's uploads folder; copy them into `$W/in/`.
If there is a written version of the interview (`interviews/<slug>/index.html` in this
repo, or a Google Doc), read it: its order is the order the episode should follow.

## Steps

### 1. Setup and prep
```bash
bash $S/setup.sh $W/venv          # ffmpeg + faster-whisper, one time per machine
PY=$W/venv/bin/python
ffmpeg -v error -y -i $W/in/raw.m4a -ac 1 -ar 48000 $W/full48k.wav
ffmpeg -v error -y -i $W/in/raw.m4a -ac 1 -ar 16000 $W/mono16k.wav
```

### 2. Transcribe (word timestamps)
```bash
$PY $S/transcribe.py $W/mono16k.wav $W/transcript.json      # ~1× real time on CPU; run in background
```
Read `$W/transcript.txt`. Each line starts with `#<word index> [mm:ss]`.

### 3. Write `$W/plan.json` (the editorial pass)

```json
{
  "show": "Creative Conviction",
  "slug": "Kelin_Carolyn_Zhang",
  "cold_open": [
    {"from": "when a machine can make anything", "to": "time or effort to do"}
  ],
  "body": [
    {"from": "who are you", "to": "what's your story", "after": 400},
    {"from": "who am I", "until": "You wrote about letting go"},
    {"from": "I saw your syllabus for RISD", "to": "approach to teaching software"},
    {"from": "that class is really such a creative act", "to": "so fascinating"},
    {"from": "You wrote about letting go", "until": "Okay, so I'm so excited to like share"},
    {"from": "Thank you so so much", "to": "wait to meet y'all in person"}
  ],
  "cut": [
    {"from": "And I'm gonna pause real quick", "to": "I'm personally super interested"},
    {"from": "do you want to do the next question", "to": "Oh, I forgot to touch"}
  ],
  "max_gap": 0.7,
  "intro": {
    "file": "in/intro.mp3",
    "speakers": {"Libbie": [[0, 2.98], [9.86, 25.95]], "Rayouf": [[2.98, 9.86], [25.95, 27.5]]},
    "gains_db": {"Rayouf": -1},
    "replace": {"Rayouf": "in/rayouf_memo.m4a"}
  },
  "music": {"file": "in/track.mp3", "start": 0, "bed_db": -22, "clear_db": -7, "under_db": -24,
            "alone": 3.5, "fade": 5,
            "credit": "Music: \"Smooth Lovin\" by Kevin MacLeod (incompetech.com). Licensed under Creative Commons: By Attribution 4.0."}
}
```

How the fields work:
- `from` / `to`: a phrase copied from the transcript (case and punctuation ignored), or a
  word index like `"#2210"`. `from` is the first word kept; `to` is the last word kept
  (inclusive). Use `until` instead of `to` to stop just before a phrase. `"START"` and `"END"` work too. `after` (a word index) makes the search
  start later, for phrases that appear more than once.
- `cold_open`, then `body`, play in the order listed. This is how you reorder.
- `cut` removes words from `from` up to, **not including**, `to`, wherever that range falls inside a piece.
- Paths in `intro` and `music` are relative to `$W` (run the scripts from `$W`).
- `intro.speakers`: who talks when (seconds) in the intro file. Find the boundaries by
  transcribing the intro the same way (step 2) and looking at word times.
- `replace`: the script finds each line in the alternate recording by itself and prints a
  match score; below ~0.6, listen to check it.
- `gains_db`: each host relative to the first listed host after level-matching. Rayouf has
  preferred sitting about 1 dB under Libbie so she never sounds louder.

Editorial rules (this is the part that matters):

**Cold open: one guest line**
- Libbie wants a single quote, never a montage of 2–3 (Dec 2026). Put exactly one entry
  in `cold_open`.
- The line must make sense with zero context. It should be surprising, quotable, or
  vivid, not a setup for something later. A belief or a vivid image usually wins; the
  article's title line is a strong default.
- Render the first version with your pick, and in the hand-off list 10 other strong
  options, each with its word range or timestamp, so she can swap one in without
  another listen-through. Vary them: funny, concrete, big-picture, about the company.
- Avoid anything sensitive (health, family deaths, money troubles, gossip) and anything
  said off the record.
- Pick lines that are still in the edited interview, so listeners hear them again in context.
- Cut each line at a natural sentence end. Read the word times so the last word isn't
  clipped (the default tail is 0.3 s; raise `tail` on a piece if needed).

**Where the interview starts**
- Start at the first real question. Cut mic checks, "can you hear me", recording
  consent, small talk and format preambles ("feel free to interrupt me…").
- The guest's answer can start at the meat ("So, who am I? …").

**Behind-the-scenes talk to cut**
- Hosts coordinating: "do you want to take the next one", "let's jump to rapid fire",
  re-reading or clarifying a question to each other.
- Logistics: drafts, timelines, photo/asset requests, scheduling, "we'll send you…".
- Tech problems, interruptions, restarts. When the guest restarts a sentence, keep the
  clean take.
- Anything flagged off the record. Always cut it and tell the user.
- Everything after the goodbye: "did you record this?", "stop recording", note-taker apps.
- Keep the warm goodbye ("Thank you so much… can't wait to meet you") and the hosts' thanks.
  End the last piece on the goodbye with `to`, never `"END"`, because raw files almost always run on.

**Reorder so the logic flows**
- Match the written interview's order when one exists. If a question was asked late but
  belongs early (as the RISD syllabus question did for Kelin), move the question and its
  answer together.
- Move whole Q+A units only. Never splice inside an answer in a way that changes what the
  guest meant or joins two separate thoughts into a new claim.

**Leave alone**
- "like", "you know", "I mean", laughter and natural breaths. Removing them sounds choppy.
  `edit.py` only removes short um/uh/hmm.

### 4. Edit, master and assemble
```bash
cd $W
$PY $S/edit.py $W                                   # -> edited_speech.wav, marks.json, edit_log.txt
$PY $S/master.py $W/edited_speech.wav $W/speech_master.wav
$PY $S/intro.py $W                                  # -> intro_master.wav (skip if no intro yet)
$PY $S/mix.py $W                                    # -> episode_mix.wav, mix_marks.json
$PY $S/finalize.py $W "Kelin Carolyn Zhang" $OUT     # -> <slug>.mp3 + <slug>_opening_preview.mp3
$PY $S/qa.py $W $OUT/<slug>.mp3                      # -> qa.txt
```
If `edit.py` says a phrase was not found, check how Whisper spelled it in
`transcript.txt` (names are often wrong, e.g. "Colleen" for Kelin, and "you or I" came out as "URI") or use a `#index`.
Word splits don't matter ("y'all" matches "y 'all").

### 5. QA (do this before showing the user)
- `qa.txt` section loudness: cold open, intro and interview within ~2 LU of each other;
  music alone ~3–6 LU below speech. If the intro is louder than the guest, lower it.
- Read every join transcript in `qa.txt`. A join that ends mid-word means the piece needs
  a longer `tail` or a later `to`. Fix and rerun from step 4.
- Listen to (or transcribe) the opening preview: music fades in quietly under the cold
  open, rises after the last line, then tucks under the hosts and is gone by the time
  the guest speaks.

### 6. Hand-off
Send the MP3 and the opening preview with SendUserFile. Then summarize:
- Length before and after.
- The cold open line, plus 10 numbered alternates (quote + timestamp).
- Every BTS cut (one line each).
- Any reorders.
- Number of ums removed.
- The music credit line for the show notes (required for CC BY tracks).

Offer specific tweaks: a different cold-open line, music level, or the track.

## Music
- Calm and jazzy, not upbeat. Low under voices, and it should never compete.
  Rayouf rejected upbeat/funky tracks and a loud opening.
- Royalty-free sources:
  - Kevin MacLeod at incompetech.com (CC BY 4.0, credit required). Calm jazz picks: Smooth Lovin (used for Kelin), Sweeter Vermouth, Deuces, Lobby Time, Night on the Docks – Sax, Blue Feather.
  - Pixabay Music and the Free Music Archive. Check each track's license.
- Use the same track every episode unless the user asks otherwise, so the show has a sound.
- If you change track, render a short sampler (several 20 s excerpts with spoken
  separators or gaps) and let the user choose before mixing the full episode.
- `start` skips an intro on the track. Pick a calm, steady passage.
- Level knobs are in `plan.json` `music`:
  - Too loud at the start: lower `bed_db` (e.g. -26).
  - Swell too strong: lower `clear_db` (e.g. -10).

## Host intro template (if the hosts haven't recorded one)
> **Libbie:** Hi, I'm Libbie.
> **Rayouf:** And I'm Rayouf. Welcome to Creative Conviction, where we talk to people building with taste and conviction.
> **Libbie:** Today we're joined by [guest], [one line: what they make / why they matter].
> **Rayouf:** [one line: what this conversation gets into].
> **Libbie:** Here's [guest first name].

Keep it under 40 seconds. Recording both hosts on the same mic, in a quiet room, avoids level matching.
