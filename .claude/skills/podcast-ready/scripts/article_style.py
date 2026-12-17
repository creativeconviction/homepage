"""Give the raw transcript the article's casing and punctuation, and mark which words the
article kept. Whisper sometimes returns long stretches in lower case with no punctuation; the
captions then read badly, and the filler rules in edit.py, which lean on punctuation, miss
fillers. Where a transcript word matches a word of the article (in order, per body piece), it
takes the article's spelling, casing and trailing punctuation; "art" is set True or False on
every body word, and edit.py treats an unmatched "like" or "you know" as a filler.
Usage: article_style.py W article.txt   (rewrites W/transcript_raw.json in place, keeps a .bak)"""
import json, re, shutil, sys
from difflib import SequenceMatcher

W, art_path = sys.argv[1], sys.argv[2]
tp = json.load(open(f"{W}/timeplan.json"))
path = f"{W}/transcript_raw.json"
shutil.copy(path, path + ".bak")
segs = json.load(open(path))
words = [w for s in segs for w in s["words"]]

norm = lambda t: re.sub(r"[^a-z0-9]", "", t.lower().replace("’", "'"))
art, first = [], set()    # first: indexes of words that open a line (a heading or a paragraph)
for line in open(art_path, encoding="utf-8"):
    if line.strip().startswith("[IMG"): continue
    n0 = len(art)
    for tok in line.split():
        if not re.search(r"\w", tok):
            if art and len(art) > n0 and re.fullmatch(r"[,.?!;:…]+", tok): art[-1] += tok
            continue
        art.append(tok.strip("“”\"()"))
    if len(art) > n0: first.add(n0)
A = [norm(t) for t in art]
# words the article capitalises mid-sentence are names; any other capital there only starts a sentence
NAMES = {A[j] for j in range(1, len(art)) if art[j][:1].isupper() and j not in first and not re.search(r"[.?!:…]$", art[j - 1])}
SIMPLE = {"um", "uh", "umm", "uhh", "uhm", "erm", "mm", "hmm"}

def ends(w): return bool(re.search(r"[.?!]$", w.strip()))
matched = 0
for a, b in tp["body"] + [[q["t0"], q["t1"]] for q in tp.get("cold_open", [])]:
    idx = [i for i, w in enumerate(words) if a - 0.02 <= (w["s"] + w["e"]) / 2 <= b + 0.02]
    T = [norm(words[i]["w"]) for i in idx]
    sm = SequenceMatcher(None, T, A, autojunk=False)
    hit = {}
    for blk in sm.get_matching_blocks():
        if blk.size < 3: continue     # one- and two-word matches are too often chance
        for d in range(blk.size): hit[idx[blk.a + d]] = blk.b + d
    for i in idx:
        words[i].setdefault("art", False)
        if i in hit:
            words[i]["art"] = True; matched += 1
            lead = re.match(r"^\s*", words[i]["w"]).group(0)
            word = art[hit[i]].replace("’", "'")
            j = hit[i]
            starts = j in first or re.search(r"[.?!:…]$", art[j - 1])
            prev = next((words[p]["w"] for p in range(i - 1, -1, -1) if norm(words[p]["w"]) not in SIMPLE), "")
            # the article starts a sentence here but the speaker ran on: no capital mid-sentence
            if starts and word[:1].isupper() and A[j] not in NAMES and A[j] != "i" and prev and not re.search(r"[.?!]$", prev.strip()):
                word = word[:1].lower() + word[1:]
            words[i]["w"] = lead + word
    # a sentence start the article didn't cover still gets its capital
    for k, i in enumerate(idx):
        if norm(words[i]["w"]) in SIMPLE: continue
        p = next((idx[m] for m in range(k - 1, -1, -1) if norm(words[idx[m]]["w"]) not in SIMPLE), None)
        if p is not None and ends(words[p]["w"]) and not words[i]["art"]:
            s = words[i]["w"]; j = len(s) - len(s.lstrip())
            words[i]["w"] = s[:j] + s[j:j + 1].upper() + s[j + 1:]
# a lone lower-case "i" or "ai" is never right on screen
for w in words:
    w["w"] = re.sub(r"(?<![\w'])i(?=$|'|\W)", "I", w["w"])
    w["w"] = re.sub(r"(?<![\w.])ai(?![\w])", "AI", w["w"])
json.dump(segs, open(path, "w"))
body = sum(1 for w in words if "art" in w)
print(f"{matched} of {body} body words matched the article ({matched / max(body, 1):.0%})")
