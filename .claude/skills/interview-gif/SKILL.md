---
name: interview-gif
description: Make the Creative Conviction interview GIF, the square photo flip posted with each interview (first made for Kelin Carolyn Zhang). The guest's photos flip about every half second on the site's grainy paper background, borderless. The website's colored index tabs run down the right edge, with the current photo's tab sticking out, and a small gray caption under each photo says what is being shown. Use when the user asks for an interview GIF, a photo reel or flip for a guest, a GIF "like Kelin's" or "like Diego's", or something to post with an interview on X or Instagram.
---

# Interview GIF (Kelin style)

The look is fixed. Don't restyle it unless the user asks:
- **Size:** 800×800 square, 15 fps, each photo held 8 frames (about 0.5 s), looping.
- **Background:** the site's paper `#F1EFEA` with the site's own grain (`assets/grain.png`,
  multiplied at 22%, like `assets/topline.css`) over the whole frame, photos included.
- **Photos:** no border, no frame and no drop shadow. Each is fitted inside 560×610 and centered.
- **Tabs:** the website's index tabs run down the right edge of each photo, as tall as the
  photo, with the same colors and dark dividers as the site. The tab for the current photo
  pokes out, so the tabs step down as the photos flip.
- **Captions:** one small gray line under each photo (Inter, `#6E6A63`).

`scripts/make_gif.py` does all of this; you choose the photos, the order and the captions.

## Steps

### 1. Gather the photos
In order of preference:
1. **Our film photos** from the shoot: the uploaded files, or `interviews/<slug>/images/` in this repo.
2. **Things the guest made, and their process:** products, prototypes, the studio, the
   factory. Use the guest's own published images (their site, Substack, press kit). Images
   already on the interview page are the safest.
3. Never stock photos, and never photos of other people the guest didn't publish themselves.

Aim for **10–14 photos** (about 5–7 seconds). Fewer than 8 feels thin. More than 16 drags and
makes the GIF heavy.

### 2. Order them
- Open on our best portrait of the guest; close on another film photo of them.
- Alternate between our film photos and what they made or how they made it, so it reads as
  person → work → person → process.
- Put clean product shots on plain backgrounds between busier photos. They float on the paper
  because there's no border, which works well as a breather.
- Don't put two near-identical shots next to each other.

### 3. Write the captions
The caption says what the viewer is looking at, plainly:
- **Format:** sentence case, no full stop, under about 55 characters. Longer captions are cut with "…".
- **Film photos:** reuse the figcaptions from the interview page
  (`interviews/<slug>/index.html`, the `cc-figure-label` text) so the GIF and the article agree.
- **Specifics:** name the thing or place instead of describing it vaguely:
  - "Cables at Huaqiangbei, Shenzhen", not "Cables at a market".
  - "Poetry Camera, cardboard prototype vs. v4.1", not "Prototypes".
- **Only what's visible.** If you're not sure what something is, ask the user rather than guess.
- **No credits in the caption.** Source credits belong in the post text.

### 4. Make it
Write `photos.json` in a scratch folder. Image paths are relative to the JSON file.
```json
[
  {"image": "film/kelin_5.jpg", "caption": "Kelin in her studio with Poetry Camera and the stacking lamps"},
  {"image": "web/camera-studio.webp", "caption": "Poetry Camera"},
  {"image": "film/kelin_2.jpg", "caption": "Kelin in her Williamsburg studio"}
]
```
```bash
python3 .claude/skills/interview-gif/scripts/make_gif.py photos.json OUT_DIR guest-name_gif
```
Needs Python 3 with Pillow and numpy, plus ffmpeg. It writes:
- `guest-name_gif.gif`, about 4 MB for 13 photos. It works on X, which converts GIFs to video.
- `guest-name_gif.mp4`, for Instagram, LinkedIn and anywhere else that prefers video.
- `guest-name_gif_sheet.png`, a contact sheet of every frame.

Options:
- `--hold 10` slows it down; 6 speeds it up.
- `--size 1080` makes a larger version; the layout scales with it.

### 5. Check, then send
Look at the contact sheet before sending:
- **Captions:** each matches its photo, and none is cut off.
- **Neighbours:** no near-duplicates sit next to each other.
- **Portraits:** faces aren't cropped. Nothing is ever cropped, but check that no photo is
  tiny because of an extreme aspect ratio. Crop that image yourself first if it is.

Then send the GIF and MP4 with SendUserFile. List the photo order and captions so the user
can swap any of them quickly.

### 6. Posting notes for the user
- If any images came from the guest's own channels, mention it so the user can let the guest
  know before posting.
- The interview post on X goes: GIF, a 2–3 sentence intro, and "Read the full interview in
  the thread", cc'ing the co-host. See the Diego Segura post.

## History
- **Diego Segura:** the first version. 800×800, a black border around each photo, and a
  lavender tab on the left with the caption set vertically.
- **Kelin Carolyn Zhang:** the current style, which this skill makes. Grainy site paper, no
  border, the website's colored index tabs on the right, and captions under the photos.
