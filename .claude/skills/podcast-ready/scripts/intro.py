"""Prepare the hosts' recorded intro: level-match the hosts, optionally swap one host's lines
for a better/alternate recording of the same take, trim silence, master.
Usage: intro.py WORK      (reads the "intro" block of WORK/plan.json; writes WORK/intro_master.wav)

"intro": {
  "file": "in/intro.mp3",
  "speakers": {"Libbie": [[0, 2.98], [9.86, 25.95]], "Rayouf": [[2.98, 9.86], [25.95, 27.5]]},
  "gains_db": {"Rayouf": -1},                 # relative to the first speaker after matching
  "replace":  {"Rayouf": "in/rayouf_memo.m4a"} # optional: same take on another device
}
With no "speakers", the intro is only trimmed and mastered."""
import json, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from common import load, save, active_rms, db, SR
W = sys.argv[1]; cfg = json.load(open(f"{W}/plan.json"))["intro"]
x = load(cfg["file"]); spk = cfg.get("speakers", {})

def env(sig, hop=480):           # 100 Hz loudness envelope for alignment
    n = len(sig) // hop; return np.sqrt((sig[:n * hop].reshape(n, hop) ** 2).mean(1))
def find_lag(main_seg, alt):
    """Seconds into `alt` where main_seg's audio starts: normalized cross-correlation of
    loudness envelopes, scored per window so loud passages elsewhere can't win."""
    a, b = env(main_seg), env(alt); n = len(a)
    a = (a - a.mean()) / (a.std() + 1e-9)
    cs, cs2 = np.concatenate([[0], np.cumsum(b)]), np.concatenate([[0], np.cumsum(b * b)])
    best, lag = -2.0, 0
    for k in range(0, len(b) - n + 1):
        m = (cs[k + n] - cs[k]) / n; sd = np.sqrt(max((cs2[k + n] - cs2[k]) / n - m * m, 1e-12))
        c = float(np.dot(a, b[k:k + n] - m)) / (n * sd)
        if c > best: best, lag = c, k
    return lag / 100, best

out = x.copy()
names = list(spk)
for name, alt_path in cfg.get("replace", {}).items():
    alt = load(alt_path); X = int(0.06 * SR); ramp = np.sin(np.linspace(0, np.pi / 2, X)) ** 2
    for s, e in spk[name]:
        seg = x[int(s * SR):int(e * SR)]
        t0, score = find_lag(seg, alt)
        print(f"{name} {s:.2f}-{e:.2f}s found in {os.path.basename(alt_path)} at {t0:.2f}s (match {score:.2f}; below ~0.6 means check it by ear)")
        rep = alt[int(t0 * SR):int(t0 * SR) + len(seg)]
        rep = rep * active_rms(seg) / active_rms(rep)             # rough level before matching
        m = np.ones(len(rep)); m[:X] = ramp; m[-X:] = ramp[::-1]
        i = int(s * SR); out[i:i + len(rep)] = out[i:i + len(rep)] * (1 - m) + rep * m

if len(names) > 1:               # match every host to the first one, then apply gains_db
    ref = active_rms(np.concatenate([out[int(s * SR):int(e * SR)] for s, e in spk[names[0]]]))
    for name in names[1:]:
        lvl = active_rms(np.concatenate([out[int(s * SR):int(e * SR)] for s, e in spk[name]]))
        g = ref / lvl * 10 ** (cfg.get("gains_db", {}).get(name, 0) / 20)
        for s, e in spk[name]:
            out[int(s * SR):int(e * SR)] *= g
        print(f"{name}: {db(lvl) - db(ref):+.1f} dB vs {names[0]} -> set to {cfg.get('gains_db', {}).get(name, 0):+.1f} dB")

nz = np.nonzero(np.abs(out) > 0.01)[0]
out = out[max(nz[0] - int(0.05 * SR), 0):nz[-1] + int(0.3 * SR)]
save(f"{W}/intro_balanced.wav", out)
subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "master.py"),
                f"{W}/intro_balanced.wav", f"{W}/intro_master.wav", "--light"], check=True)
