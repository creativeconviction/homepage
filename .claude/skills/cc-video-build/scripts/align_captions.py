"""Caption text from the article (the source of truth), aligned to the words actually kept in the edit.
Writes captions_auto.json keyed by raw start time, and captions_review.txt: every on-screen run in order,
with runs the article doesn't have marked [NOT IN ARTICLE] for a hand check."""
import json, re, difflib, sys
W = sys.argv[1]
art = open(f"{W}/article.txt").read()
toks = []
for t in art.split():
    if re.fullmatch(r"[,.;:?!…)\]”’]+", t) and toks: toks[-1] += t
    else: toks.append(t)
n = lambda t: re.sub(r"[^a-z0-9]", "", t.lower().replace("’", "'"))
A = [t for t in toks if n(t)]
wo = json.load(open(f"{W}/words_out.json"))
body = [w for w in wo if w["role"] == "body" and not w["hide"]]
T = [n(w["w"]) for w in body]
sm = difflib.SequenceMatcher(None, T, [n(t) for t in A], autojunk=False)
cap, flags = {}, {}
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == "equal":
        for k in range(i2 - i1): cap[i1 + k] = A[j1 + k]
    elif op == "delete":
        for k in range(i1, i2): flags[k] = "extra" if i2 - i1 >= 4 else "short"
    else:   # replace
        for k in range(i1, i2): flags[k] = "differs"
        if i2 - i1 == j2 - j1:
            for k in range(i2 - i1): cap[i1 + k] = A[j1 + k] if n(A[j1 + k]) == T[i1 + k] else None
out, lines, cur, curflag = {}, [], [], None
for k, w in enumerate(body):
    key = f"t:{w['t']:.2f}"
    f = flags.get(k)
    if f == "short": out[key] = ""; tok = None
    elif k in cap and cap[k]: out[key] = cap[k]; tok = cap[k]
    else: tok = w["w"].strip()
    if tok is None: continue
    tag = "" if not f or f == "short" else f.upper()
    if tag != curflag and cur:
        lines.append(("[" + curflag + "] " if curflag else "") + f"{body[start]['s']:.1f}s " + " ".join(cur)); cur = []
    if not cur: start = k
    cur.append(tok); curflag = tag
if cur: lines.append(("[" + curflag + "] " if curflag else "") + f"{body[start]['s']:.1f}s " + " ".join(cur))
json.dump(out, open(f"{W}/captions_auto.json", "w"), indent=0, ensure_ascii=False)
open(f"{W}/captions_review.txt", "w").write("\n".join(lines))
print(len(body), "words;", sum(1 for v in out.values() if v), "from article;", sum(1 for v in out.values() if v == ""), "hidden;",
      sum(1 for f in flags.values() if f in ("extra", "differs")), "to check by hand")
