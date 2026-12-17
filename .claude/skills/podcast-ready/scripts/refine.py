"""Second pass after align.py. Every v8 word gets the offset of one constant-offset run;
near a cut both neighbouring runs are tested on the word's own audio.
Usage: refine.py EDIT16k.wav RAW16k.wav v8_words.json windows.npy OUT_transcript.json"""
import sys, json, numpy as np
from align import feats, load
FPS = 100
E = feats(load(sys.argv[1])); R = feats(load(sys.argv[2]))
d = json.load(open(sys.argv[3])); win = np.load(sys.argv[4])

runs = []
for c, o, s in win:
    if s < 0.6: continue
    if runs and abs(o - runs[-1][2]) <= 3 and c - runs[-1][1] <= 50: runs[-1][1] = c; runs[-1][3].append(o)
    else: runs.append([c, c, o, [o]])
runs = [(a, b, float(np.median(os))) for a, b, o, os in runs if b - a >= 75]   # ≥0.75 s of agreeing windows

def score(f0, f1, off):
    f0, f1 = int(f0), int(f1)
    w = E[f0:f1]; r0 = f0 + int(round(off))
    if r0 < 0 or r0 + len(w) > len(R) or len(w) < 5: return -1
    r = R[r0:r0 + len(w)]
    wz = w - w.mean(); rz = r - r.mean()
    return float((wz * rz).sum() / (np.sqrt((wz ** 2).sum() * (rz ** 2).sum()) + 1e-6))

segs = []; flat = []
for sg in d["segments"]:
    ws = []
    for w in sg["words"]:
        mid = (w["start"] + w["end"]) / 2 * FPS
        cand = sorted(runs, key=lambda r: 0 if r[0] - 75 <= mid <= r[1] + 75 else min(abs(mid - r[0]), abs(mid - r[1])))[:2]
        f0 = max(w["start"] * FPS - 10, 0); f1 = max(w["end"] * FPS + 10, f0 + 30)
        best = max(cand, key=lambda r: score(f0, f1, r[2]) - (0 if r[0] - 75 <= mid <= r[1] + 75 else 0.3))
        sc = score(f0, f1, best[2]); off = best[2] / FPS
        x = {"w": w["word"], "s": round(w["start"] + off, 3), "e": round(w["end"] + off, 3),
             "v8s": w["start"], "v8e": w["end"], "off": round(off, 2), "score": round(sc, 2), "spk": sg["speaker"]}
        ws.append(x); flat.append(x)
    segs.append({"start": ws[0]["s"] if ws else 0, "end": ws[-1]["e"] if ws else 0,
                 "speaker": sg["speaker"], "text": sg["text"], "words": ws})
# joins: where the offset changes between neighbouring words, Rayouf cut audio there
for a, b in zip(flat, flat[1:]):
    if abs(b["off"] - a["off"]) > 0.04:
        b["join"] = True; b["vgap"] = round(b["v8s"] - a["v8e"], 3)
json.dump(segs, open(sys.argv[5], "w"))
sc = np.array([x["score"] for x in flat])
print("runs", len(runs), "words", len(flat), "joins", sum(1 for x in flat if x.get("join")),
      "score<0.5:", int((sc < 0.5).sum()), "median", float(np.median(sc)))
