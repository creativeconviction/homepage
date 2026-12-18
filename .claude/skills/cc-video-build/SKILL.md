---
name: cc-video-build
description: Build the YouTube video for a Creative Conviction episode in the CC style (the Thais episode, Dec 2026, is the master): spoken words on paper grain with captions checked against the article, cold-open photos, the animated intro with the newspaper guest card, the guest's colour, chapters and a thumbnail. Runs on a work folder that podcast-ready has already edited and mixed. Stops for Libbie's sign-off on a 5-minute preview before the full render. Use when someone wants the episode's video, preview, guest card, captions or thumbnail made or changed.
---

# CC episode video

You are the editor of what's on screen. Every word shown reads as CC's own writing, so the bar is
the same as the article's: there is no room for error.

**The Thais Castello Branco episode (Dec 2026) is the master.** Where anything here or in older
notes (the Kelin episode) disagrees with how Thais was made, Thais wins.

Scripts are in `.claude/skills/cc-video-build/scripts/` (`$V`), fonts in `../fonts`. Run it on the
work folder (`$W`) that `podcast-ready` produced: it reads `plan.json`, `words_out.json`,
`mix_marks.json` and the episode audio. Never commit an episode's plan, audio, photos or
transcripts (the repo is public).

## Her rules (each one is a note she gave; they apply to every episode)
- **Captions:** every sentence on screen is grammatically correct with perfect punctuation, and
  matches what is said. The article and her Granola notes are the source of truth for what each
  sentence says. No filler is ever written on screen ("I don't know", a leading "so" / "and so",
  "yeah", "like", repeats such as "we're, we're", stray starts such as "It's I'm"). No capital
  letter mid-sentence when a sentence carries over to the next screen.
- **Design:** never italic EB Garamond. If a second style is needed, use Inter. Change one element
  at a time (size or colour), not several. Highlights are always the full stripe (a solid block
  behind the text, touching the top and bottom of the letters like the site's titles), never a
  thin marker stripe. Use only CC's own colours and the site's paper grain.
- **Guest colour:** each guest gets the next colour in the site's cover colour cycle
  (`assets/topline.js`): Kelin blue, Thais red (#EF5B3E). Use it for every asset of that guest:
  the portrait filter, the folder, the site page.
- **Re-renders:** when she says she has more notes coming, wait for all of them before rendering.
- Never publish, upload or send anything; that is hers.

## What you need
- `$W` after `podcast-ready`: `words_out.json`, `mix_marks.json` and `episode.mp3` (written by its `finalize.py`).
- `$W/article.txt`: the article's text, one paragraph a line.
- The article page (`interviews/<slug>/index.html`): title, role, recorded date, cover photo
  (`interviews/images/<slug>.jpg`, already in the guest's colour filter), photos for the quotes.
- The site paper: `assets/home/paper.png` in this repo (the tile the site itself uses), at `"grain_strength": 1.0`.
- Her Granola notes, for the caption check.

## The plan
Add a `video` block to `$W/plan.json`. The cold open is one quote, words only (her call, Dec 17). Thais's values are the
defaults in the code, so write what differs per guest:
```json
{
  "cold_open": [{}],
  "chapters": [{"at": "first words of the section, as they are in the edit", "title": "Short title"}],
  "video": {"guest": "Full Name", "title": "Article title", "cover_photo": ".../guest-red.jpg",
            "grain": ".../assets/home/paper.png", "grain_strength": 1.0, "guest_color": [239, 91, 62], "guest_color_edge": [180, 55, 35],
            "intro_speed": 1.5, "card": "news", "card_seconds": 6.0, "wordmark": "header",
            "title_highlight": false, "edge_stripe": true, "cold_open_breaks": [362.30],
            "role": "Founder and CEO of Company", "recorded": "Recorded November 2026",
            "text_fixes": {"Libby": "Libbie"}}
}
```
- `role` and `recorded` come from the article's header. Check the recorded month with her if the
  page's date was a guess.
- `cold_open_breaks`: raw word times where the quote moves to a second screen (Thais: "And I was
  like..." opens screen two, with "We're creating...").
- `text_fixes` corrects how Whisper heard names and brands, with the article's spelling. Two-word
  fixes are applied before one-word ones.
- `speaker_fixes`: `[[start, end, "Hosts"], ...]` in raw times, for runs where the transcript gave a
  line to the wrong speaker (Thais: two host questions read as hers). Check every speaker change on
  screen against the audio and the article.

## Steps

### 1. Captions, checked by hand
```bash
python3 $V/align_captions.py $W     # captions_auto.json + captions_review.txt
```
`captions_review.txt` lists the on-screen text in order and marks every run the article doesn't
have word for word. The article is condensed, so many spoken lines won't be in it: read each of
those against the audio and her Granola notes. Write the result to `$W/captions.json`:
```json
{"t:314.81": "here.", "t:307.31": "space,", "t:494.65": "generation-defining", "t:495.30": ""}
```
A key is `t:` and the word's raw start time from `words_out.json` (2 decimals), never a word
index: an index shifts when a cut changes and puts fixes on the wrong words. A value is shown
exactly as written; `""` keeps a word off screen. When two words in one part (cold open or body)
share a start time, the second is `t:<time>#2`; the cold open and the body share keys, so one fix
covers the quote in both. `video.py` writes `pages_keys.json` with each screen's keys, so a screen
can be rewritten whole: line its corrected words up against those keys. Before any render, print the full on-screen
text and read it sentence by sentence: grammar, punctuation, capitals, names, no filler, and the
meaning matches what was said.

### 2. Preview (checkpoint)
```bash
rm -rf $W/frames && python3 $V/video.py $W $W/episode.mp3 $W/preview.mp4 --to 300
```
Look at still frames through the cold open, the intro and the first screens before you send it.
Fix each note she gives, turn it into a rule for the rest of the episode, and wait for all her
notes before the next render.

### 3. Full episode, after her yes
Re-run `podcast-ready` with no `--limit`, check the captions for the whole episode (step 1), then:
```bash
python3 $V/video.py $W $W/episode.mp3 $W/episode.mp4         # also writes chapters.txt
python3 $V/thumbnail.py <cover photo> <grain.png> $W/thumbnail.jpg --scale 1.5 --bar <guest R,G,B>
```
Chapter phrases must be the words as they are in the edit; fix any the run reports as not found.

## The video
- **Page:** 1920x1080, CC paper #F1EFEA with the site's own paper texture (never a stand-in grain).
  Spoken words fill the screen in EB Garamond regular and reveal as they're said. Hosts in pink
  #F37DB6, the guest in ink. No name labels. The About page's colour stripe runs down the right
  edge of every words screen (`edge_stripe`). A pause over 1.6 s starts a new screen, but a
  sentence never splits mid-clause across a pause; long screens break after a comma.
- **Cold open:** one quote, words only, no picture. It starts where the article's sentence starts
  (Thais: "At Exa," not "I think at Exa").
- **Hosts' welcome (every episode):** their own recording from the Kelin episode plays over the
  intro, with no words on screen (her note, Dec 17). `mix.py` places it and `video.py` times the
  intro from `podcast-ready/assets/cc-welcome-words.json`.
- **Intro, over the theme (`anim.py`, `intro_speed` 1.5):**
  1. The wordmark as the site header sets it: EB Garamond 400, "Creative" upright in ink #161514
     stacked over "Conviction" in the header's pink italic, both centred, at the size of the
     guest's name on the card. It types in letter by letter as "Welcome to Creative Conviction. I'm
     Libbie. And I'm Rayouf." plays, stays put, and fades as the card comes in. No growing, no
     flying letters.
  2. The guest card, 6 s (`card: "news"`, `card_seconds: 6`), coming in on the welcome's "Each
     episode...": the article title types in at its
     final small size across the top, with no highlight. Then the full name types out with the
     guest's photo fading in, then the role (bottom left) and "Recorded <Month Year>" (bottom
     right). All EB Garamond regular, black, sizes only. No lines, no logo on the card.
  3. The binder pull (her notes, Dec 17): only the guest's block on the side bar (second from the top)
     pops out as a tab; then every block of the bar runs across the screen, the guest's first and the
     rest close behind, overlaps and all, until the bands cover it. Then it fades back to paper and the
     first question starts. `folder: "classic"` brings back the single-colour folder.
  `card: "classic"` brings back the Kelin card (photo slides left, name typed, title handwritten).
- **Side bar (her note, Dec 17):** the podcast cover image's bar, thinner (18 px), down the right edge
  of every frame of the video. Eight print colour blocks, each an eighth of the height; each pair of
  neighbours overlaps by 24/886 of the height in the two colours multiplied (the cover's darker bands).
  Cover order, top to bottom: light blue, pink, yellow, blue, orange, green, purple, red, with the
  guest's colour swapped into pink's place. It replaces the old thin About-page stripe. `side_bar: false`
  turns it off.
- **End card:** the wordmark alone, no URL line.
- **Thumbnail:** the cover photo as a centred square on the site paper, with the side bar at the
  right edge, 1920x1080 (`--scale 1.5`; `--bar` puts the guest colour in pink's place).

The wordmark matches the site header, italic "Conviction" included (her note, Dec 17: "the same
colors + thickness as my logo as it appears on the header on my website"). Take exact values from
this repo's CSS, never by eye.

## Hand-off
Copy the deliverables (`episode.mp4`, `episode.mp3`, `chapters.txt`, `thumbnail.jpg`) to the project files and
attach them to your message. Publishing to YouTube and Substack is hers.
