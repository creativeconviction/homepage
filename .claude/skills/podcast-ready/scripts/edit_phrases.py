"""Cut and reorder the raw interview from plan.json, remove fillers, cap long pauses.
Usage: edit_phrases.py WORK   (reads WORK/full48k.wav, WORK/transcript.json, WORK/plan.json)
Writes WORK/edited_speech.wav, WORK/marks.json and WORK/edit_log.txt.

Phrases are matched on normalized words (case and punctuation ignored). A phrase can also be
a word index from transcript.txt ("#1234"). A piece ends at "to" (inclusive) or just
before "until". See SKILL.md for the plan.json format."""
import json, re, sys, wave
import numpy as np

W = sys.argv[1]
plan = json.load(open(f"{W}/plan.json"))
words = [w for s in json.load(open(f"{W}/transcript.json")) for w in s["words"]]
norm = lambda t: re.sub(r"[^a-z0-9']", "", t.lower().replace("’", "'"))
toks = [norm(w["w"]) for w in words]
N = len(toks)

def match(phrase, after=0):
    """(first, last) word index of phrase, searching from word `after`. Matching ignores case,
    punctuation and how Whisper split the words ("y 'all" = "y'all", "87R .net" = "87R.net")."""
    target = "".join(norm(x) for x in phrase.split())
    for i in range(after, N):
        if not toks[i] or not target.startswith(toks[i]): continue
        s, j = "", i
        while j < N and len(s) < len(target):
            s += toks[j]; j += 1
        if s == target: return i, j - 1
    sys.exit(f"phrase not found: {phrase!r} (searching from word {after}). "
             f"Check transcript.txt for how Whisper spelled it, or use a #word index.")

def find(phrase, after=0):
    """Index of the first word of phrase."""
    if isinstance(phrase, int) or str(phrase).startswith("#"): return int(str(phrase).lstrip("#"))
    if phrase == "START": return 0
    return match(phrase, after)[0]

def find_end(phrase, after):
    """Index of the last word of phrase."""
    if phrase == "END": return N - 1
    if isinstance(phrase, int) or str(phrase).startswith("#"): return int(str(phrase).lstrip("#"))
    return match(phrase, after)[1]

def piece_range(p):
    s = find(p["from"], p.get("after", 0))
    if "until" in p: return s, find(p["until"], s + 1) - 1      # stop just before a phrase
    return s, find_end(p["to"], s)

FILLERS = set(plan.get("fillers", ["um", "uh", "umm", "uhh", "uhm", "erm", "mm", "hmm"]))
MAX_GAP, PAD = plan.get("max_gap", 0.7), 0.06
removed, log = set(), []
for c in plan.get("cut", []):
    i = find(c["from"], c.get("after", 0)); j = find(c["to"], i + 1) if c.get("to") != "END" else N
    removed.update(range(i, j))
    log.append(f"CUT  {words[i]['s']:7.1f}s  {' '.join(w['w'].strip() for w in words[i:j])[:160]}…")

pieces = []   # (start word, end word, gap after, tail, role)
for role in ("cold_open", "body"):
    for k, p in enumerate(plan.get(role, [])):
        s, e = piece_range(p)
        last = role == "cold_open" and k == len(plan["cold_open"]) - 1
        pieces.append((s, e, p.get("gap", 0.0 if last else 0.6 if role == "cold_open" else 0.45),
                       p.get("tail", 0.3 if role == "cold_open" else 0.15), role))

n_fill = 0
for s, e, *_ in pieces:
    for i in range(s, e + 1):
        if toks[i] in FILLERS and words[i]["e"] - words[i]["s"] < 1.2 and i not in removed:
            removed.add(i); n_fill += 1

def spans_for(s_i, e_i, tail):
    spans, prev_end, prev_i = [], None, None
    for i in range(s_i, e_i + 1):
        if i in removed: continue
        s, e = words[i]["s"], words[i]["e"]
        if prev_end is None:
            spans.append([max(s - 0.03, 0), e + PAD])
        else:
            gap, contiguous = s - prev_end, i == prev_i + 1
            if gap <= MAX_GAP and contiguous:
                spans[-1][1] = e + PAD
            elif gap <= MAX_GAP:                      # a word was removed: butt-join
                spans[-1][1] = min(spans[-1][1], prev_end + PAD)
                spans.append([max(s - PAD, spans[-1][1]), e + PAD])
            else:                                     # long pause: keep MAX_GAP of it
                k = MAX_GAP / 2
                spans[-1][1] = prev_end + k
                spans.append([max(s - k, spans[-1][1]), e + PAD])
        prev_end, prev_i = e, i
    if spans: spans[-1][1] = prev_end + tail
    return spans

wf = wave.open(f"{W}/full48k.wav"); sr = wf.getframerate()
audio = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
XF = int(0.02 * sr); fin = np.sin(np.linspace(0, np.pi / 2, XF)) ** 2; fout = fin[::-1]
def append(out, seg):
    if len(out) >= XF and len(seg) >= XF:
        out[-XF:] = out[-XF:] * fout + seg[:XF] * fin
        return np.concatenate([out, seg[XF:]])
    return np.concatenate([out, seg])

out, starts, ends, roles = np.zeros(0, np.float32), [], [], []
for s_i, e_i, gap, tail, role in pieces:
    piece = np.zeros(0, np.float32)
    for a, b in spans_for(s_i, e_i, tail):
        piece = append(piece, audio[int(a * sr):int(b * sr)].copy())
    n = min(int(0.03 * sr), len(piece)); piece[:n] *= np.linspace(0, 1, n); piece[-n:] *= np.linspace(1, 0, n)
    starts.append(len(out) / sr); out = np.concatenate([out, piece]); ends.append(len(out) / sr); roles.append(role)
    out = np.concatenate([out, np.zeros(int(gap * sr), np.float32)])
    log.append(f"{role.upper():9s} {words[s_i]['s']:7.1f}s -> {starts[-1]:7.1f}s  "
               f"'{' '.join(w['w'].strip() for w in words[s_i:s_i + 8])}…' … "
               f"'{' '.join(w['w'].strip() for w in words[max(e_i - 5, s_i):e_i + 1])}'")

w = wave.open(f"{W}/edited_speech.wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
w.writeframes((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
co = [i for i, r in enumerate(roles) if r == "cold_open"]
body0 = roles.index("body")
json.dump({"starts": starts, "ends": ends, "roles": roles,
           "cold_open_end": ends[co[-1]] if co else 0.0, "body_start": starts[body0],
           "first_answer_start": starts[body0 + 1] if body0 + 1 < len(starts) else starts[body0]},
          open(f"{W}/marks.json", "w"), indent=1)
log.append(f"fillers removed: {n_fill}; raw {len(audio) / sr / 60:.1f} min -> edited {len(out) / sr / 60:.1f} min")
open(f"{W}/edit_log.txt", "w").write("\n".join(log) + "\n"); print("\n".join(log))
