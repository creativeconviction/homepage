"""Edit v2: cut on the audio, not on the transcript.
- Keeps audio regions: each body piece (episode order) minus plan cuts, minus earlier edits ("micro"),
  minus filler words.
- Every cut edge snaps to the quietest 10 ms frame nearby. A filler whose edges have no quiet
  point (it runs straight into the next word) is put back and listed: a cut there sounds clipped.
- Pauses are measured on the audio, not the transcript (transcript times drift by up to a second),
  and capped at MAX_GAP (TURN_GAP between speakers). Breaths are sound, so they stay.
- 25 ms equal-power crossfade at every join, always inside silence.
usage: edit.py WORKDIR [--limit SECONDS]
Writes speech_edit.wav, words_out.json, marks.json, cuts_review.md."""
import json, re, sys, wave
import numpy as np

W = sys.argv[1]
LIMIT = float(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
tp = json.load(open(f"{W}/timeplan.json"))
MAX_GAP, TURN_GAP = tp.get("max_gap", 0.5), tp.get("turn_gap", 0.6)
SIL = -50.0      # below this a 10 ms frame counts as silence
QUIET = -42.0    # a cut edge must be at least this quiet
XF_S = 0.025

w = wave.open(f"{W}/full48k.wav"); sr = w.getframerate(); assert w.getnchannels() == 1
x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
HOP = sr // 100; nf = len(x) // HOP
db = 10 * np.log10(np.mean(x[:nf * HOP].reshape(nf, HOP) ** 2, axis=1) + 1e-10)
dbs = np.convolve(db, np.ones(3) / 3, "same")
# Silence is judged against this recording's own room tone: a phone in a room sits higher than
# a quiet studio, and fixed thresholds then find no pauses and keep every filler. Times in the
# recording that the plan uses set the floor (10th percentile of 10 ms frames).
_floor = float(np.percentile(dbs[dbs > -95], 10))
SIL = tp.get("sil_db", max(SIL, _floor + 3.0))
QUIET = tp.get("quiet_db", max(QUIET, _floor + 11.0))
print(f"room tone {_floor:.1f} dB -> silence below {SIL:.1f} dB, cut edges below {QUIET:.1f} dB")
F = lambda t: int(round(t * 100))
def valley(a, b):
    i0, i1 = max(F(a), 0), min(max(F(b), F(a) + 1), nf)
    k = i0 + int(np.argmin(dbs[i0:i1])); return k / 100 + 0.005, float(dbs[k])

def edge(t, lo, hi, minrun=2, side=None):
    """Best cut point near t (a transcript edge, which can be off by a few hundred ms): the quiet
    stretch inside [lo, hi] nearest to t, at its quietest frame. Falls back to the quietest point."""
    i0, i1 = max(F(lo), 0), min(max(F(hi), F(lo) + 1), nf)
    q = dbs[i0:i1] < QUIET; best = None; k = 0
    while k < len(q):
        if q[k]:
            j = k
            while j < len(q) and q[j]: j += 1
            if j - k >= minrun:
                c = i0 + k + int(np.argmin(dbs[i0 + k:i0 + j]))
                d = abs(c / 100 - t)
                # never cut into the word we keep: an end cut must not stop before the word's sound,
                # a start cut must not begin after it (beyond the transcript's slack)
                if side == "end" and (i0 + j) / 100 < t - 0.15: d += 10
                if side == "start" and (i0 + k) / 100 > t + 0.15: d += 10
                # her note (Dec 15, "good" cut off the end of a quote): never leave speech on the wrong side
                # of a cut. An end cut before t, or a start cut after t, must have no speech between it and t.
                lo_, hi_ = (c, F(t)) if side == "end" else (F(t), c)
                if hi_ > lo_ and dbs[lo_:hi_].max() > QUIET + 8: d += 5
                if best is None or d < best[0]: best = (d, c)
            k = j
        else: k += 1
    if best: return best[1] / 100 + 0.005, float(dbs[best[1]])
    return valley(lo, hi)

rawW = [dict(wd) for s in json.load(open(f"{W}/transcript_raw.json")) for wd in s["words"]]
def tighten(wd):
    """Clamp a word to where there is sound inside its transcript times (they can include silence)."""
    a, b = F(wd["s"]), max(F(wd["e"]), F(wd["s"]) + 1)
    loud = np.where(dbs[a:b] > SIL + 6)[0]
    wd["ts"], wd["te"] = ((a + loud[0]) / 100, (a + loud[-1] + 1) / 100) if len(loud) else (wd["s"], wd["e"])
    wd["m"] = (wd["ts"] + wd["te"]) / 2
    return wd
for wd in rawW: tighten(wd)
norm = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
# a second transcript of an earlier edit, mapped onto the raw audio (optional): its wording is used
# where the two transcripts disagree, and raw words it doesn't have are taken as cut in that edit
ref = []
if tp.get("ref_transcript"):
    ref = [tighten(dict(wd)) for s in json.load(open(f"{W}/{tp['ref_transcript']}")) for wd in s["words"]][tp.get("ref_skip", 0):]
import difflib
words = []
for key, (a, b) in [(("cold_open", k), (q["t0"], q["t1"])) for k, q in enumerate(tp.get("cold_open", []))] + \
                   [(("body", k), tuple(ab)) for k, ab in enumerate(tp["body"])]:
    R = [dict(w_, src="raw") for w_ in rawW if a - 0.02 <= w_["m"] <= b + 0.02]
    if ref:
        V = sorted([w_ for w_ in ref if a - 0.02 <= w_["m"] <= b + 0.02], key=lambda w_: w_["s"])
        sm = difflib.SequenceMatcher(None, [norm(w_["w"]) for w_ in R], [norm(w_["w"]) for w_ in V], autojunk=False)
        U = []
        ops = sm.get_opcodes()
        cap = lambda ws: any(re.match(r"[A-Z]", w_["w"]) and norm(w_["w"]) != "i" for w_ in ws)
        for k, (op, i1, i2, j1, j2) in enumerate(ops):
            if not V or op == "equal": U += R[i1:i2]
            elif op == "delete":
                # a short run the earlier edit doesn't have was cut there (a false start, a filler);
                # a long run is content we chose to put back
                # only trust it where it looks like an edit: fillers, a restart of the next words, or a
                # short phrase; a lone content word is more likely the two transcripts disagreeing
                seg = [norm(w_["w"]) for w_ in R[i1:i2]]
                nxt = [norm(w_["w"]) for w_ in R[i2:i2 + len(seg)]]
                fillerish = all(t in {"um", "uh", "umm", "uhm", "like", "you", "know", "i", "mean", "so", "and", "but", "oh"} for t in seg)
                restart = seg == nxt or (len(seg) >= 2 and seg[:2] == nxt[:2])
                trust = 0 < k < len(ops) - 1 and (i2 - i1) <= 6 and (fillerish or restart or (i2 - i1) >= 3)
                U += [dict(w_, ref_cut=trust) for w_ in R[i1:i2]]
            elif op == "insert":
                if 0 < k < len(ops) - 1 and j2 - j1 <= 2:      # words only the earlier transcript heard
                    U += [dict(w_, src="ref", spk=R[min(i1, len(R) - 1)].get("spk", "")) for w_ in V[j1:j2]]
            else:   # heard differently: keep the raw wording, unless only the earlier one caught a name
                if cap(V[j1:j2]) and not cap(R[i1:i2]):
                    spk = R[i1].get("spk", ""); U += [dict(w_, src="ref", spk=spk) for w_ in V[j1:j2]]
                else: U += R[i1:i2]
        U.sort(key=lambda w_: w_["m"])
    else: U = R
    for w_ in U: w_["key"] = key
    words += U
for k, wd in enumerate(words): wd["i"] = k
for i, s_ in tp.get("retime", {}).items():
    pass
N = len(words); raw = [wd["w"] for wd in words]
toks = [re.sub(r"[^a-z0-9']", "", t.lower()) for t in raw]
mid = [wd["m"] for wd in words]
def inside(t, spans): return any(a <= t <= b for a, b, *_ in spans)

# ---- fillers ----
# With article_style.py run first, "art" says whether the article kept a word: a "like" or
# "you know" the article dropped counts as a filler even where Whisper left out the commas.
P = lambda i: raw[i] if 0 <= i < N else ""
def ends_clause(i): return bool(re.search(r"[,.?!;:—–-]$", P(i)))
KEEP_BEFORE_LIKE = {"i", "you", "we", "they", "he", "she", "would", "i'd", "you'd", "we'd", "they'd",
                    "don't", "didn't", "doesn't", "feel", "feels", "felt", "feeling", "look", "looks", "looked",
                    "sound", "sounds", "sounded", "seem", "seems", "seemed", "something", "anything",
                    "nothing", "things", "stuff", "more", "less", "really", "people", "also", "kids",
                    "most", "lot", "much", "not", "what", "exactly", "just", "kind", "sort"}
SIMPLE = {"um", "uh", "umm", "uhh", "uhm", "erm", "mm", "hmm", "mhm"}
def fillers(run):
    S = set(run); out = []; k = 0
    while k < len(run):
        i = run[k]; t = toks[i]
        nx = lambda d: toks[i + d] if i + d in S else ""
        if t in SIMPLE: out.append(([i], "um/uh")); k += 1; continue
        if t == "like":
            prev = toks[i - 1] if i - 1 in S else ""; nxt = nx(1); pp = toks[i - 2] if i - 2 in S else ""
            f = (ends_clause(i) or ends_clause(i - 1) or words[i].get("art") is False
                 or prev in {"and", "but", "so", "or", "it's", "its", "was", "is", "were", "are", "just", "know",
                             "mean", "be", "been", "the", "a", "um", "uh", "like", ""}
                 or nxt in {"the", "a", "an", "um", "uh", "like", "i", "you", "we", "they", "it", "this", "that",
                            "so", "literally", "really", "very", "super", "such", "maybe", "kind", "when", "easy"})
            if prev in KEEP_BEFORE_LIKE and not ends_clause(i - 1): f = False
            if prev in {"i'm", "we're", "they're", "he's", "she's", "you're", "everyone's"} or \
               (prev in {"was", "were", "am", "is", "be", "are"} and pp in {"i", "we", "they", "he", "she", "you", "everyone", "people", "and"}):
                f = False
            if nxt == "to" or (nxt == "that" and prev in {"something", "anything"}): f = False
            if f: out.append(([i], "like"))
            k += 1; continue
        if t == "you" and nx(1) == "know":
            n2 = nx(2)
            if (ends_clause(i + 1) or ends_clause(i - 1) or n2 in {"i", "it", "the", "and", "so", "like", "we", "they", "um", "uh"}
                or (words[i].get("art") is False and words[i + 1].get("art") is False)) \
               and (toks[i - 1] if i - 1 in S else "") not in {"do", "did", "don't", "if", "you", "would", "i", "what"} \
               and n2 not in {"what", "how", "that", "who", "where", "when", "why"}:
                out.append(([i, i + 1], "you know")); k += 2; continue
        if t == "i" and nx(1) == "mean" and (ends_clause(i + 1) or ends_clause(i - 1)):
            out.append(([i, i + 1], "I mean")); k += 2; continue
        hit = False
        for n in (2, 1):
            if all(i + d in S for d in range(2 * n)) and toks[i:i + n] == toks[i + n:i + 2 * n] \
               and not re.search(r"[.?!]$", raw[i + n - 1]) and toks[i] not in {"very", "really", "so", "no", "bye", "yeah", "ha", "haha"}:
                out.append((list(range(i, i + n)), "repeat")); k += n; hit = True; break
        if not hit: k += 1
    return out

keep_forced = set(tp.get("keep_words", [])); drop_forced = set(tp.get("drop_words", []))
log = []          # (raw time, kind, text, ok/restored, level)
cut_ids = set()   # words removed on purpose
restored = []
# A filler kept in the audio (cutting it would clip) is never written on screen: her rule
hide_ids = set()
FILLER_TOKS = {"um", "uh", "umm", "uhh", "hmm", "mm", "like", "you", "know"}

def regions_for(a, b, role, piece):
    """Kept audio regions for one piece, edges snapped to silence."""
    cuts = [c[:2] for c in tp.get("cuts", [])] + [c[:2] for c in tp.get("micro", [])]
    run = [i for i in range(N) if words[i]["key"] == (role, piece) and not inside(words[i]["m"], cuts) and not words[i].get("ref_cut")]
    holes = []    # [ha, hb, kind, ids]
    # words the earlier edit cut: consecutive groups, cut only where clean
    grp = [i for i in range(N) if words[i]["key"] == (role, piece) and words[i].get("ref_cut")]
    groups = []
    for i in grp:
        if groups and i == groups[-1][-1] + 1: groups[-1].append(i)
        else: groups.append([i])
    for g in groups:
        i, j = g[0], g[-1]
        lo = words[i - 1]["te"] if i and words[i - 1]["key"] == (role, piece) else words[i]["ts"] - 0.3
        hi = words[j + 1]["ts"] if j + 1 < N and words[j + 1]["key"] == (role, piece) else words[j]["te"] + 0.3
        ha, la = edge(words[i]["ts"], max(lo - 0.1, words[i]["ts"] - 0.3), words[i]["ts"] + 0.08, 2, "end")
        hb, lb = edge(words[j]["te"], words[j]["te"] - 0.08, min(hi + 0.1, words[j]["te"] + 0.3), 2, "start")
        if hb - ha < 0.06: la = lb = 0.0
        if max(la, lb) > QUIET:
            restored.append((i, "earlier", " ".join(raw[i:j + 1]), max(la, lb)))
            if all(toks[k] in FILLER_TOKS for k in g): hide_ids.update(g)
            run = sorted(run + g)
        else: holes.append([ha, hb, "cut in the earlier edit", g])
    for ids, kind in fillers(run):
        if any(i in keep_forced for i in ids): continue
        i, j = ids[0], ids[-1]
        lo = words[i - 1]["te"] if i else words[i]["ts"] - 0.3
        hi = words[j + 1]["ts"] if j + 1 < N else words[j]["te"] + 0.3
        ha, la = edge(words[i]["ts"], max(lo - 0.1, words[i]["ts"] - 0.3), words[i]["ts"] + 0.08, 2, "end")
        hb, lb = edge(words[j]["te"], words[j]["te"] - 0.08, min(hi + 0.1, words[j]["te"] + 0.3), 2, "start")
        if hb - ha < 0.06: la = lb = 0.0
        if max(la, lb) > QUIET and i not in drop_forced:
            restored.append((i, kind, " ".join(raw[i:j + 1]), max(la, lb))); hide_ids.update(ids); continue
        holes.append([ha, hb, kind, ids])
    for i in drop_forced:
        if i in run: holes.append([*valley(words[i]["ts"] - 0.15, words[i]["ts"] + 0.03)[:1],
                                   valley(words[i]["te"] - 0.03, words[i]["te"] + 0.15)[0], "drop", [i]])
    micro = [m[:2] for m in tp.get("micro", [])]
    for c in cuts:                         # plan cuts and earlier edits that fall inside this piece
        if c[0] > a and c[1] < b:
            ha, la = valley(c[0] - 0.2, c[0] + 0.08); hb, lb = valley(c[1] - 0.08, c[1] + 0.2)
            ids = [i for i in range(N) if ha <= words[i]["m"] <= hb]
            kind = "earlier edit" if c in micro else "cut"
            # an earlier edit that holds words is left to the filler rules (its mapping can be off by a word);
            # one with no words is a sound the transcript missed (an "um"), cut only where it's clean
            if kind == "earlier edit":
                if any(words[i]["key"] == (role, piece) for i in ids) or max(la, lb) > QUIET: continue
                kind = "um (not in transcript)"
            holes.append([ha, hb, kind, ids])
    holes.sort()
    # piece edges: the quietest point between the edge word and its raw neighbour
    first = min((w_ for w_ in rawW if w_["m"] >= a - 0.02), key=lambda w_: w_["m"], default=None)
    last = max((w_ for w_ in rawW if w_["m"] <= b + 0.02), key=lambda w_: w_["m"], default=None)
    before = max((w_ for w_ in rawW if w_["m"] < (first["m"] if first else a) - 0.01), key=lambda w_: w_["m"], default=None)
    after = min((w_ for w_ in rawW if w_["m"] > (last["m"] if last else b) + 0.01), key=lambda w_: w_["m"], default=None)
    lo = max(before["te"] - 0.02, (first["ts"] if first else a) - 0.4) if before else a - 0.3
    hi = min(after["ts"] + 0.02, (last["te"] if last else b) + 0.4) if after else b + 0.3
    A, _ = edge(first["ts"] if first else a, lo - 0.15, (first["ts"] if first else a) + 0.08, 3, "start")
    B, _ = edge(last["te"] if last else b, (last["te"] if last else b) - 0.3, hi + 0.15, 3, "end")
    regs, cur, pend = [], A, []
    for ha, hb, kind, ids in holes:
        if hb <= cur or ha >= B: continue
        if ha - cur > 0.03: regs.append([cur, ha, pend]); pend = []
        pend = pend + [(kind, " ".join(raw[i] for i in ids))]
        cut_ids.update(ids)
        cur = max(cur, hb)
    if B - cur > 0.03: regs.append([cur, B, pend])
    return [dict(a=r[0], b=r[1], role=role, piece=piece, cut_before=r[2]) for r in regs]

def trim_pauses(regs):
    """Shorten silences inside and between regions to the cap. Breaths are not silence."""
    out = []
    def spk_at(t):
        best = min(range(N), key=lambda i: abs(words[i]["m"] - t)) if N else 0
        return words[best].get("spk", "")
    # inside each region
    for r in regs:
        sil = dbs[F(r["a"]):F(r["b"])] < SIL
        k, cur = 0, r["a"]; pieces = []
        while k < len(sil):
            if sil[k]:
                j = k
                while j < len(sil) and sil[j]: j += 1
                s0, s1 = r["a"] + k / 100, r["a"] + j / 100
                if k > 0 and j < len(sil):          # a pause between two sounds
                    cap = TURN_GAP if spk_at(s0 - 0.1) != spk_at(s1 + 0.1) else MAX_GAP
                    if s1 - s0 > cap + 0.08:
                        head = min(0.18, cap / 2)
                        pieces.append([cur, s0 + head]); cur = s1 - (cap - head)
                        log.append((s0, "pause", f"{s1 - s0:.1f}s → {cap:.1f}s"))
                k = j
            else: k += 1
        pieces.append([cur, r["b"]])
        out += [dict(r, a=p[0], b=p[1], cut_before=r["cut_before"] if k == 0 else []) for k, p in enumerate(pieces) if p[1] - p[0] > 0.02]
    # between regions: silence at the end of one plus the start of the next
    for k in range(len(out) - 1):
        r, q = out[k], out[k + 1]
        if r["role"] != q["role"] or r.get("piece") != q.get("piece") and r["role"] == "cold_open": continue
        te = r["b"]
        while te - r["a"] > 0.05 and dbs[F(te) - 1] < SIL: te -= 0.01
        ts = q["a"]
        while q["b"] - ts > 0.05 and dbs[F(ts)] < SIL: ts += 0.01
        tail, head = r["b"] - te, ts - q["a"]
        cap = TURN_GAP if spk_at(te - 0.1) != spk_at(ts + 0.1) else MAX_GAP
        if tail + head > cap:
            keep_tail = min(tail, 0.18); keep_head = min(head, max(cap - keep_tail, 0.05))
            r["b"] = te + keep_tail; q["a"] = ts - keep_head
    return out

# ---- assemble ----
regs = []
for k, q in enumerate(tp.get("cold_open", [])):
    regs += regions_for(q["t0"], q["t1"], "cold_open", k)
co_n = len(regs)
for k, (a, b) in enumerate(tp["body"]):
    regs += regions_for(a, b, "body", k)
regs = trim_pauses(regs)

# her note, Dec 15: never clip a word. A kept word whose sound falls partly in a gap between two kept
# regions (transcript times drift, and a dip inside a word can pass for silence) pulls the region edge
# out to the next real silence; if there is none before the next region, the two regions join and
# whatever was cut between them stays in the audio (a filler, shown nowhere on screen).
def _rescue(regs):
    fixed = []
    for _ in range(400):
        changed = False
        for i, wd in enumerate(words):
            if i in cut_ids or wd["te"] - wd["ts"] < 0.06: continue
            for k in range(len(regs) - 1):
                r, q = regs[k], regs[k + 1]
                if (r["role"], r["piece"]) != wd["key"] or (q["role"], q["piece"]) != wd["key"]: continue
                g0, g1 = F(r["b"]), F(q["a"])
                lost = [f for f in range(max(F(wd["ts"]), g0), min(F(wd["te"]), g1)) if dbs[f] > QUIET + 5]
                if len(lost) < 3: continue
                if lost[0] - g0 <= g1 - lost[-1]:        # the word runs on past r's end
                    f = lost[-1] + 1
                    while f < g1 and not (dbs[f] < QUIET and f + 1 < g1 and dbs[f + 1] < QUIET): f += 1
                    if f < g1: r["b"] = f / 100 + 0.01
                    else: r["b"] = q["b"]; r["join"] = True; regs.pop(k + 1)
                else:                                    # the word starts before q's start
                    f = lost[0] - 1
                    while f > g0 and not (dbs[f] < QUIET and dbs[f - 1] < QUIET): f -= 1
                    if f > g0: q["a"] = f / 100
                    else: r["b"] = q["b"]; regs.pop(k + 1)
                fixed.append((round(wd["ts"], 2), raw[i])); changed = True
                break
            else: continue
            break
        if not changed: break
    # piece ends: a kept word that runs past the piece's last region (or starts before its first)
    for k, r in enumerate(regs):
        key = (r["role"], r["piece"])
        last = k + 1 == len(regs) or (regs[k + 1]["role"], regs[k + 1]["piece"]) != key
        first = k == 0 or (regs[k - 1]["role"], regs[k - 1]["piece"]) != key
        for i, wd in enumerate(words):
            if i in cut_ids or wd["key"] != key: continue
            if last and wd["ts"] < r["b"] + 0.3 and wd["te"] > r["b"] + 0.03:
                lost = [f for f in range(F(r["b"]), F(wd["te"])) if dbs[f] > QUIET + 5]
                if len(lost) >= 3:
                    f = lost[-1] + 1
                    while f < nf - 1 and not (dbs[f] < QUIET and dbs[f + 1] < QUIET): f += 1
                    r["b"] = f / 100 + 0.01; fixed.append((round(wd["ts"], 2), raw[i]))
            if first and wd["te"] > r["a"] - 0.3 and wd["ts"] < r["a"] - 0.03:
                lost = [f for f in range(F(wd["ts"]), F(r["a"])) if dbs[f] > QUIET + 5]
                if len(lost) >= 3:
                    f = lost[0] - 1
                    while f > 1 and not (dbs[f] < QUIET and dbs[f - 1] < QUIET): f -= 1
                    r["a"] = f / 100; fixed.append((round(wd["ts"], 2), raw[i]))
    # anything cut that is now heard again stays off the screen
    for i in list(cut_ids):
        wd = words[i]; rs = [r for r in regs if (r["role"], r["piece"]) == wd["key"]]
        fr = [f for f in range(F(wd["ts"]), F(wd["te"])) if dbs[f] > QUIET]
        if fr and sum(any(F(r["a"]) <= f < F(r["b"]) for r in rs) for f in fr) >= 0.5 * len(fr):
            cut_ids.discard(i); hide_ids.add(i)
    return regs, fixed
regs, rescued = _rescue(regs)
print("words pulled back in whole (src t, word):", rescued)

# each word is shown with the kept region it overlaps most (transcript times drift, so a midpoint
# can fall in a pause we removed); a word mostly inside a cut is not shown
owner = {}
for i, wd in enumerate(words):
    span = max(wd["te"] - wd["ts"], 0.05); best = (0, None)
    for r in regs:
        if (r["role"], r["piece"]) != wd["key"]: continue
        ov = min(r["b"], wd["te"]) - max(r["a"], wd["ts"])
        if ov > best[0]: best = (ov, r)
    if i in cut_ids: continue      # cut on purpose: its sound is gone, whatever its drifted times overlap
    if best[1] is not None and (best[0] >= 0.4 * span or best[0] >= 0.12): owner[i] = id(best[1])
    elif i not in cut_ids:
        # not cut on purpose, so it is heard: transcript times put it in a pause we shortened;
        # show it with the nearest kept region
        near = [r for r in regs if (r["role"], r["piece"]) == wd["key"]]
        if near:
            r = min(near, key=lambda r: max(r["a"] - wd["te"], wd["ts"] - r["b"], 0))
            if max(r["a"] - wd["te"], wd["ts"] - r["b"], 0) < 1.5: owner[i] = id(r)
XF = int(XF_S * sr); fin = np.sin(np.linspace(0, np.pi / 2, XF)) ** 2; fout = fin[::-1]
out = np.zeros(0, np.float32); wmap = []; marks = {"starts": [], "ends": [], "roles": []}
prev = None; edge_levels = []; rows = []; loud_joins = []
for r in regs:
    if prev and prev["role"] == "cold_open" and (r["role"] != "cold_open" or r["piece"] != prev["piece"]):
        n = int(0.04 * sr); out[-n:] *= np.linspace(1, 0, n) ** 2      # soft end on every quote
        marks["ends"].append(len(out) / sr)
        out = np.concatenate([out, np.zeros(int(0.7 * sr), np.float32)])
    if not prev or prev["role"] != r["role"] or (r["role"] == "cold_open" and r["piece"] != prev["piece"]):
        marks["starts"].append(len(out) / sr); marks["roles"].append(r["role"])
        if r["role"] == "body" and (not prev or prev["role"] != "body"): marks["cold_open_end"] = marks["body_start"] = len(out) / sr
    seg = x[int(r["a"] * sr):int(r["b"] * sr)].copy()
    joined = len(out) >= XF and len(seg) >= XF and prev and not (prev["role"] == "cold_open" and r["piece"] != prev["piece"]) \
             and not (prev["role"] != r["role"])
    if joined:
        base = len(out) - XF
        out[-XF:] = out[-XF:] * fout + seg[:XF] * fin; out = np.concatenate([out, seg[XF:]])
        edge_levels.append(max(dbs[F(prev["b"]) - 1], dbs[F(r["a"])]))
        if edge_levels[-1] > QUIET: loud_joins.append((round(base / sr, 2), round(prev["b"], 2), round(r["a"], 2), round(edge_levels[-1])))
    else:
        n = int(0.01 * sr); seg[:n] *= np.linspace(0, 1, n)
        base = len(out); out = np.concatenate([out, seg])
    for kind, txt in r.get("cut_before", []):
        rows.append((base / sr + (XF_S if joined else 0), kind, txt, len(wmap)))
    for i in range(N):
        if words[i]["key"] == (r["role"], r["piece"]) and owner.get(i) == id(r):
            wmap.append(dict(i=i, t=round(float(words[i]["s"]), 2), w=raw[i], spk=words[i].get("spk", ""), role=r["role"], piece=r["piece"], hide=i in hide_ids or toks[i] in SIMPLE,
                             s=round((base + (min(max(words[i]["ts"], r["a"]), r["b"] - 0.05) - r["a"]) * sr) / sr, 3),
                             e=round((base + (max(min(words[i]["te"], r["b"]), min(max(words[i]["ts"], r["a"]), r["b"] - 0.05) + 0.05) - r["a"]) * sr) / sr, 3)))
    prev = r
    if LIMIT and r["role"] == "body" and len(out) / sr - marks.get("body_start", 0) > LIMIT: break
marks["ends"].append(len(out) / sr)
n = int(0.02 * sr); out[-n:] *= np.linspace(1, 0, n)

o = wave.open(f"{W}/speech_edit.wav", "wb"); o.setnchannels(1); o.setsampwidth(2); o.setframerate(sr)
o.writeframes((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes()); o.close()
# her note, Dec 15: never clip the end (or start) of a word. List every kept region edge that
# falls inside a word that was not cut on purpose while the audio there is still speech.
clipped = []
for i, wd in enumerate(words):
    if i in cut_ids or wd["te"] - wd["ts"] < 0.06: continue
    rs = [r for r in regs if (r["role"], r["piece"]) == wd["key"]]
    if not rs or wd["ts"] > max(r["b"] for r in rs) or wd["te"] < min(r["a"] for r in rs): continue
    # frames of this word that carry speech and fall outside every kept region
    fr = [k for k in range(F(wd["ts"]), F(wd["te"])) if dbs[k] > QUIET + 5]
    lost = [k for k in fr if not any(F(r["a"]) <= k < F(r["b"]) for r in rs)]
    if fr and len(lost) >= max(4, 0.35 * len(fr)): clipped.append((round(wd["ts"], 2), raw[i], len(lost), len(fr)))
print("words heard in the source but cut short in the edit (src t, word, lost frames, speech frames):", clipped)
json.dump(wmap, open(f"{W}/words_out.json", "w")); print("loud joins (edit t, src end, src start, dB):", loud_joins); json.dump(marks, open(f"{W}/marks.json", "w"))

# ---- review list ----
def mmss(t): return f"{int(t // 60)}:{t % 60:04.1f}"
def to_ep(t):    # raw time -> edit time (nearest kept word)
    best = min(wmap, key=lambda m: abs(words[m["i"]]["ts"] - t)); return best["s"]
B0 = marks.get("body_start", 0)
rows2 = []
for t, kind, txt, k in rows:
    if kind == "pause": continue
    before = " ".join(q["w"] for q in wmap[max(k - 4, 0):k]); after = " ".join(q["w"] for q in wmap[k:k + 4])
    if len(txt) > 60: txt = txt[:30] + " … " + txt[-20:]
    rows2.append((t, f"[{txt or '(no words: a sound or breath)'}] ({kind}) …{before} ▸ {after}…"))
rows = rows2
rows.sort()
with open(f"{W}/cuts_review.md", "w") as f:
    f.write(f"Times are from the start of the interview (after the cold open).\n\n")
    for k, (t, r) in enumerate(rows, 1):
        lab = mmss(t - B0) if t >= B0 else "cold open " + mmss(t)
        f.write(f"{k}. {lab} cut {r}\n")
    f.write(f"\nPauses longer than {MAX_GAP}s ({TURN_GAP}s between speakers) were shortened: {sum(1 for l in log if l[1]=='pause')}.\n")
    at = {m["i"]: m["s"] for m in wmap}
    lab = lambda t: mmss(t - B0) if t >= B0 else "cold open " + mmss(t)
    rr = sorted({(at[i], txt) for i, kind, txt, l in restored if i in at and kind != "earlier"})
    if rr:
        f.write("\nFillers left in, because the word runs straight into the next one and any cut would clip:\n")
        for t, txt in rr: f.write(f"- {lab(t)} [{txt}]\n")
    re_ = sorted({(at[i], txt) for i, kind, txt, l in restored if i in at and kind == "earlier"})
    if re_:
        f.write("\nWords the earlier edit cut that I kept, for the same reason:\n")
        for t, txt in re_: f.write(f"- {lab(t)} [{txt}]\n")
print(f"{len(out)/sr:.1f}s; body starts {B0:.1f}; {len(rows)} cuts listed; {len(rr)} fillers kept, {len(re_)} earlier cuts kept; "
      f"joins {len(edge_levels)}, loudest join edge {max(edge_levels):.1f} dB, joins above -42 dB: {sum(l > -42 for l in edge_levels)}")
