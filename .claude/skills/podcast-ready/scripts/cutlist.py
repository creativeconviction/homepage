"""Checkpoint 1: turn timeplan.json into a cut list she can check before any audio is touched.
Usage: cutlist.py WORK   (reads WORK/timeplan.json and WORK/transcript_raw.json, writes WORK/cutlist.md)
Times are in the raw recording (m:ss), so she can scrub the raw file to hear any of them."""
import json, sys

W = sys.argv[1]
tp = json.load(open(f"{W}/timeplan.json"))
words = [w for s in json.load(open(f"{W}/transcript_raw.json")) for w in s["words"]]
mmss = lambda t: f"{int(t // 60)}:{t % 60:04.1f}"

def text(a, b, n=14):
    ws = [w["w"].strip() for w in words if a - 0.02 <= (w["s"] + w["e"]) / 2 <= b + 0.02]
    return " ".join(ws) if len(ws) <= 2 * n else " ".join(ws[:n]) + " … " + " ".join(ws[-n:])

L = [f"# Cut list: {tp.get('guest', '')}".rstrip(": "), ""]
co = tp.get("cold_open", [])
if co:
    L += ["## Cold open", ""]
    for k, q in enumerate(co, 1):
        L.append(f"{k}. {mmss(q['t0'])}–{mmss(q['t1'])}: “{text(q['t0'], q['t1'], 40)}”")
    L.append("")
L += ["## Interview, in episode order", ""]
total = sum(q["t1"] - q["t0"] for q in co)
for k, (a, b) in enumerate(tp["body"], 1):
    L.append(f"{k}. {mmss(a)}–{mmss(b)}: {text(a, b, 8)}"); total += b - a
cuts = tp.get("cuts", [])
if cuts:
    L += ["", "## Cut inside those parts", ""]
    for a, b, *why in cuts:
        L.append(f"- {mmss(a)}–{mmss(b)}: {why[0] if why else ''} (“{text(a, b, 6)}”)"); total -= b - a
L += ["", f"Before fillers and pauses are tightened: about {total / 60:.0f} minutes.",
      f"Pauses capped at {tp.get('max_gap', 0.5)} s ({tp.get('turn_gap', 0.6)} s between speakers)."]
for f in tp.get("flags", []): L.append(f"- Flag: {f}")
open(f"{W}/cutlist.md", "w").write("\n".join(L) + "\n")
print(f"{W}/cutlist.md")
