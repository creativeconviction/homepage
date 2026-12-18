"""Render the episode video in the CC style (the Thais episode, Dec 2026, is the master): full-screen
karaoke words on paper grain (hosts pink, guest ink), title card over the theme, end card
over the outro. No footage, ever.
Usage: video.py WORK episode.(mp3|wav) out.mp4 [--from SECONDS --to SECONDS]   (a range renders a preview)

Reads WORK/plan.json ("video" block), words_out.json (edit.py), mix_marks.json (mix.py) and,
if present, intro_words.json (the hosts' intro, transcribed: [{"w","s","e","spk"}], times in
the intro file). "video": {"guest", "title", "cover_photo", "grain",
  "text_fixes": {"Colleen": "Kelin", "Libby": "Libbie", "Tender World": "tenderworld"},
  "hide": ["yeah", "mm-hmm", ...]   # one/two-word backchannel turns that aren't shown}"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frames as F

W, audio, out_mp4 = sys.argv[1], os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
arg = lambda k, d=None: float(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
T0, T1 = arg("--from", 0.0), arg("--to")
os.chdir(W)
plan = json.load(open("plan.json")); V = plan["video"]; G = V["grain"]
F.EDGE_STRIPE = V.get("edge_stripe", True)
F.SIDE_BAR = V.get("side_bar", True)        # the cover image's bar on every frame (her note, Dec 17)
F.set_bar(V.get("guest_color", [239, 91, 62]))
F.GRAIN_STRENGTH = V.get("grain_strength", 0.22)   # 1.0 for the site's baked paper tile (assets/home/paper.png)   # the About page's colour stripe on the right of every words screen (her note, Dec 17)
wm = json.load(open("words_out.json")); mm = json.load(open("mix_marks.json"))
PAUSE = plan.get("video", {}).get("pause_new_screen", 1.6)   # a pause this long starts a new screen
HOSTS = set(plan.get("hosts", ["Libbie", "Rayouf"])) | {"Hosts"}
HIDE = set(V.get("hide", ["yeah", "yes", "mhm", "mmhmm", "mm-hmm", "right", "totally", "wow", "okay",
                          "ok", "cool", "nice", "amazing", "love", "that", "it", "oh", "yeah yeah", "i love that"]))

# ---- words on the final timeline, with fixes ----
for w in wm:
    off = 0 if w["role"] == "cold_open" else mm["body_offset"]
    w["S"], w["E"] = w["s"] + off, w["e"] + off
if os.path.exists("intro_words.json") and not mm.get("intro_is_slot"):
    for w in json.load(open("intro_words.json")):
        wm.append({"w": w["w"], "S": w["s"] + mm["intro"][0], "E": w["e"] + mm["intro"][0], "spk": w["spk"], "role": "intro"})
# the hosts' welcome (every episode, Dec 17) has no words on screen: it plays over the wordmark, and the guest
# card comes in on "Each episode..." (her note, Dec 17, 5:08 PM). Its words file gives that moment.
WEL = mm.get("welcome")
t_each = None
if WEL and mm.get("welcome_words") and os.path.exists(mm["welcome_words"]):
    ww = json.load(open(mm["welcome_words"]))
    t_each = next((w["s"] for w in ww if w.get("piece", 0) == 1), None)
wm.sort(key=lambda w: w["S"])
# a turn the transcript gave the wrong speaker: plan video.speaker_fixes [[raw_t_from, raw_t_to, "Hosts"], ...]
for t0, t1, who in V.get("speaker_fixes", []):
    for w in wm:
        if "t" in w and t0 - 0.005 <= w["t"] <= t1 + 0.005: w["spk"] = who
# Her rule (Dec 14): a filler can stay in the audio when cutting it would sound worse, but it is never written
# on screen. A dropped word hands any sentence-ending mark to the word before it.
# Her rule (Dec 15): every caption on screen is a correct sentence. captions.json in the work folder holds the
# edited caption text, by source word index: {"146": "It's", "192": ""} ("" keeps the word off the screen).
# Those words are written exactly as given; nothing passes their punctuation on.
CAP = json.load(open("captions.json")) if os.path.exists("captions.json") else {}
# keys are the word's start time in the raw recording ("t:1017.23"), so a change to the cut or the cold open
# can never move a fix onto another word (Dec 15: index keys did, and a caption read "It's you consider yourself an app layer")
# two words can share one start time in the transcript; the second is "t:1079.44#2", the third "#3"
_seen = {}
for w in wm:
    if "t" in w:
        k = f"t:{w['t']:.2f}"; r = (w.get("role"), k); _seen[r] = _seen.get(r, 0) + 1   # a cold-open quote reuses
        w["key"] = k if _seen[r] == 1 else f"{k}#{_seen[r]}"                          # body words: same key, same fix
for w in wm:
    k = w.get("key")
    if k in CAP:
        if CAP[k] == "": w["hide"] = True; w["cap"] = True
        else: w["w"] = " " + CAP[k]; w["hide"] = False; w["cap"] = True
kept = []
for w in wm:
    if w.get("hide"):
        if w.get("cap"): continue
        end = re.search(r"[.?!]+$", w["w"].strip())
        # a word set in captions.json keeps exactly the text given there
        if end and kept and kept[-1].get("role") == w.get("role") and not kept[-1].get("cap") and not re.search(r"[.?!]$", kept[-1]["w"]):
            kept[-1] = dict(kept[-1], w=re.sub(r"[,;:]$", "", kept[-1]["w"].strip()) + end.group(0))
        continue
    kept.append(w)
wm = kept
# a hidden filler can leave a sentence's first word without its capital ("world. like, we're" -> "world. We're")
END = r"[.?!…][”\"’]?$"
for a, b in zip(wm, wm[1:]):
    if a.get("role") == b.get("role") and re.search(END, a["w"].strip()):
        s_ = b["w"]; j = len(s_) - len(s_.lstrip()); b["w"] = s_[:j] + s_[j:j + 1].upper() + s_[j + 1:]
fixes = V.get("text_fixes", {})
def fix_words(ws):
    out, i = [], 0
    while i < len(ws):
        a = ws[i]["w"].strip()
        two = (a + " " + ws[i + 1]["w"].strip()) if i + 1 < len(ws) else None
        k2 = next((k for k in fixes if " " in k and two and re.sub(r"[^\w ]", "", two).lower() == k.lower()), None)
        if k2:
            tail = re.sub(r"^[\w ]+", "", two.split()[-1].lstrip("".join(c for c in two.split()[-1] if c.isalnum())) or "")
            out.append(dict(ws[i], w=fixes[k2] + re.sub(r"[\w]", "", ws[i + 1]["w"].strip()), E=ws[i + 1]["E"])); i += 2; continue
        core = re.sub(r"[^\w']", "", a)
        if core in fixes: a = a.replace(core, fixes[core])
        out.append(dict(ws[i], w=a.replace("'", "’"))); i += 1
    return out
wm = fix_words(wm)
for w in wm:                                   # one-off fixes by word index: {"5030": "thing"}
    if str(w.get("i")) in V.get("word_fixes", {}): w["w"] = V["word_fixes"][str(w["i"])] + re.sub(r"[\w’']", "", w["w"])
seen = set()
for w in wm:                                   # each cold-open quote starts with a capital
    if w["role"] == "cold_open" and w.get("piece") not in seen:
        seen.add(w.get("piece")); w["w"] = w["w"][:1].upper() + w["w"][1:]

for a, b in zip(wm, wm[1:]):                  # a sentence starts with a capital, even after a cut
    if re.search(END, a["w"]) and a.get("role") == b.get("role"):
        j = 1 if b["w"][:1] in "“\"" else 0; b["w"] = b["w"][:j] + b["w"][j:j + 1].upper() + b["w"][j + 1:]
# ---- turns -> pages ----
BREAKS = {round(x, 2) for x in V.get("cold_open_breaks", [])}
turns = []
def same_turn(prev, w):
    if prev[0]["spk"] != w["spk"] or prev[0]["role"] != w["role"]: return False
    if w["role"] == "cold_open":   # one screen per quote, plus any break she asked for (plan video.cold_open_breaks: raw word times)
        return prev[0].get("piece") == w.get("piece") and round(w["t"], 2) not in BREAKS
    gap = w["S"] - prev[-1]["E"]
    # a pause mid-sentence (a filler hidden there, a breath) keeps the sentence on its screen
    return gap < PAUSE or (gap < 4.0 and not re.search(END, prev[-1]["w"].strip()))
for w in wm:
    if turns and same_turn(turns[-1], w): turns[-1].append(w)
    else: turns.append([w])
def hidden(t):
    txt = re.sub(r"[^\w' ]", "", " ".join(x["w"] for x in t)).lower().replace("’", "'").strip()
    return len(t) <= 3 and (txt in HIDE or all(x in HIDE for x in txt.split()))
pages = []
for t in turns:
    if hidden(t) and t[0]["role"] != "cold_open": continue
    cur = []
    for k, w in enumerate(t):
        if cur and not F.fits([x["w"] for x in cur] + [w["w"]]):
            ends = [j for j, x in enumerate(cur) if re.search(END, x["w"])]
            commas = [j for j, x in enumerate(cur) if re.search(r"[,;:][”\"’]?$", x["w"])]
            if ends and F.layout([x["w"] for x in cur[:ends[-1] + 1]])[1] >= 3: cut = ends[-1] + 1
            # no sentence end to break at: break after a comma, so a screen never opens on a stray "in."
            elif commas and F.layout([x["w"] for x in cur[:commas[-1] + 1]])[1] >= 3: cut = commas[-1] + 1
            else: cut = len(cur)
            pages.append(cur[:cut]); cur = cur[cut:]
        cur.append(w)
    if cur: pages.append(cur)
# a new screen starts with a capital only where a sentence or a turn starts (her note, Dec 15:
# "being very... / Creative" is one sentence across two screens, so "creative" stays lower case)
pos = {id(w): k for k, w in enumerate(wm)}
for p in pages:
    k = pos[id(p[0])]; prev = wm[k - 1] if k else None
    if prev is None or prev.get("spk") != p[0].get("spk") or prev.get("role") != p[0].get("role") or re.search(END, prev["w"].strip()):
        j = 1 if p[0]["w"][:1] in "“\"" else 0
        p[0]["w"] = p[0]["w"][:j] + p[0]["w"][j:j + 1].upper() + p[0]["w"][j + 1:]
# every screen's text, for a read-through before anyone watches
json.dump([[[w.get("key"), w["w"].strip()] for w in p] for p in pages], open("pages_keys.json", "w"))
open("pages.txt", "w").write("\n".join(f'{p[0]["S"]:7.1f} {p[0]["spk"][:6]:6} | ' + " ".join(w["w"].strip() for w in p) for p in pages))

# ---- timeline of frames ----
os.makedirs("frames", exist_ok=True)
segs, n = [], [0]
def save(im):
    p = f"frames/{n[0]:06d}.jpg"; im.save(p, quality=90); n[0] += 1; return p
def add(t0, t1, path):
    t0, t1 = max(t0, T0), min(t1, T1 if T1 else 1e9)
    if t1 - t0 > 0.005: segs.append((t0, t1, path))
total = mm["total"]
title = None
starts = [max(p[0]["S"] - 0.25, 0) for p in pages]
# section cards: title over the theme (and the hosts' intro when it has no transcript), end card over the outro
has_intro = any(p[0]["role"] == "intro" for p in pages)
# over the theme: the animated intro (anim.py); with no hosts' intro recorded yet, a quiet placeholder marks its slot
import anim
_args = (V["cover_photo"], V["guest"], V["title"], G, tuple(V.get("guest_color", [239, 91, 62])),
         tuple(V.get("guest_color_edge", [180, 55, 35])))
if V.get("card", "news") == "news":   # the newspaper guest card (Thais, Dec 15): the default; "card": "classic" for the Kelin card
    INTRO = anim.NewsIntro(*_args, speed=V.get("intro_speed", 1.5), role=V.get("role", ""), recorded=V.get("recorded", ""),
                           card_seconds=V.get("card_seconds", 6.0), highlight=V.get("title_highlight", False),
                           wordmark=V.get("wordmark", "header"),
                           wm_seconds=(t_each - 0.15) if t_each else None,
                           folder=V.get("folder", "stripes"))
else:
    INTRO = anim.Intro(*_args, speed=V.get("intro_speed", 1.0))
# the animation starts as the music swells after the last quote and ends with the theme's final note
# the folder comes after the hosts' intro and opens onto the first question (her pick, Dec 14);
# with no hosts' intro it opens over the theme's last note, so the animation ends where the folder starts
t_folder = mm["interview_start"] - 0.25 - INTRO.folder_length
anim_start = max(mm.get("music_up", mm["theme"][0]), min(mm["theme"][1], t_folder) - INTRO.length)
if WEL and t_each: anim_start = WEL[0]           # the wordmark starts with the welcome
cards = [(anim_start, "anim"), (t_folder, "folder"), (mm["speech_end"] + 0.8, "end")]
if mm.get("intro_is_slot") and not has_intro: cards.append((max(anim_start + INTRO.length, mm["intro"][0]), "slot"))
events = sorted([(s, "page", i) for i, s in enumerate(starts)] + [(a, c, None) for a, c in cards])
card_img = {}
def card(c):
    if c not in card_img:
        card_img[c] = save({"title": lambda: F.title_card(V["cover_photo"], V["guest"], V["title"], G),
                            "wordmark": lambda: F.wordmark_card(G), "end": lambda: F.end_card(G),
                            "slot": lambda: F.slot_card(G), "paper": lambda: F.finish(F.Image.new("RGB", (F.W, F.H), F.PAPER), G)}[c]())
    return card_img[c]
for k, (t, kind, i) in enumerate(events):
    t_next = events[k + 1][0] if k + 1 < len(events) else total
    if T1 and t > T1 or t_next < T0: continue
    if kind == "anim":                          # 30 frames a second for the animation
        a_end = min(t + INTRO.length, t_next); k_ = 0
        while t + k_ / 30 < a_end:
            a, b = t + k_ / 30, min(t + (k_ + 1) / 30, a_end)
            if b >= T0 and not (T1 and a > T1): add(a, b, save(INTRO.frame(k_ / 30)))
            k_ += 1
        if a_end < t_next: add(a_end, t_next, save(INTRO.frame(INTRO.length)))   # the title holds
        continue
    if kind == "folder":
        base = F.Image.open(segs[-1][2]) if segs else F.Image.new("RGB", (F.W, F.H), F.PAPER)
        f_end = min(t + INTRO.folder_length, t_next); k_ = 0
        while t + k_ / 30 < f_end:
            a, b = t + k_ / 30, min(t + (k_ + 1) / 30, f_end)
            if b >= T0 and not (T1 and a > T1): add(a, b, save(INTRO.folder_frame(k_ / 30, base)))
            k_ += 1
        if f_end < t_next: add(f_end, t_next, card("paper"))
        continue
    if kind != "page":
        add(t, t_next, card(kind)); continue
    p = pages[i]
    color = F.PINK if p[0]["spk"] in HOSTS else F.INK
    co = p[0]["role"] == "cold_open"
    cop = plan["cold_open"][p[0]["piece"]] if co else {}
    photo = cop.get("photo")
    pg = F.Page([w["w"] for w in p], color, G, photo=photo, trim=cop.get("photo_trim", 0))
    marks = [t] + [w["S"] for w in p] + [t_next]
    if pg.anim:   # an animated photo: a new frame at every word and every GIF frame
        cuts = sorted(set([m for m in marks if t <= m <= t_next] + [t + x for x in pg.gif_changes(0, t_next - t)]))
        memo = {}
        for a, b in zip(cuts, cuts[1:]):
            if b - a <= 0.005 or (T1 and a > T1) or b < T0: continue
            j = sum(1 for w in p if w["S"] <= a + 1e-6); gi = pg.gif_index(a - t)
            if (j, gi) not in memo: memo[(j, gi)] = save(pg.frame(j, gi))
            add(a, b, memo[(j, gi)])
        continue
    for j in range(len(p) + 1):
        a, b = marks[j], min(marks[j + 1], t_next)
        if b - a > 0.005 and not (T1 and a > T1) and b >= T0: add(a, b, save(pg.frame(j)))

# ---- YouTube chapters ----
def at_time(phrase):
    if str(phrase).startswith("#"):
        n = int(str(phrase)[1:])
        hit = [w["S"] for w in wm if w.get("role") == "body" and w.get("i", -1) >= n]
        return min(hit) if hit else None
    t = "".join(re.sub(r"[^a-z0-9']", "", x.lower()) for x in phrase.split())
    for k, w in enumerate(wm):
        if w["role"] != "body": continue
        s_ = ""; j = k
        while j < len(wm) and len(s_) < len(t): s_ += re.sub(r"[^a-z0-9']", "", wm[j]["w"].lower().replace("’", "'")); j += 1
        if s_ == t: return w["S"]
    print(f"chapter phrase not found: {phrase!r}"); return None
# the intro chapter starts with the hosts' welcome where the episode has one (every episode from Dec 17)
ch = [(0, "Cold open"), (max(mm["welcome"][0] - 0.3, 0) if mm.get("welcome") else
                         mm["intro"][0] if has_intro or mm.get("intro_is_slot") else mm["interview_start"], "Intro")]
for c in plan.get("chapters", []):
    t = at_time(c["at"])
    if t is not None: ch.append((max(t - 0.3, 0), c["title"]))
fmt = lambda t: f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{int(t % 60):02d}" if t >= 3600 else f"{int(t // 60)}:{int(t % 60):02d}"
open("chapters.txt", "w").write("\n".join(f"{fmt(t)} {n}" for t, n in sorted(ch)) + "\n")

with open("concat.txt", "w") as f:
    for a, b, p in segs: f.write(f"file '{os.path.abspath(p)}'\nduration {b - a:.3f}\n")
    f.write(f"file '{os.path.abspath(segs[-1][2])}'\n")
dur = (T1 or total) - T0
cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "concat.txt", "-ss", str(T0), "-t", str(dur), "-i", audio,
       "-map", "0:v", "-map", "1:a", "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
       "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", str(dur), out_mp4]
subprocess.run(cmd, check=True)
print(f"{out_mp4}: {len(pages)} pages, {n[0]} frames, {dur / 60:.1f} min")
