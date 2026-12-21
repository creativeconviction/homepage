"""Assemble the episode: cold open with a quiet music bed -> music rises alone for a few
seconds -> hosts' intro with the music tucked under it, fading out before it ends -> interview.
Usage: mix_track.py WORK   (uses speech_master.wav, intro_master.wav, marks.json and plan.json "music")

"music": {"file": "in/track.mp3", "start": 0,      # seconds into the track to start from
          "bed_db": -22, "clear_db": -7, "under_db": -24, "alone": 3.5, "fade": 5}
Levels are relative to the voice. bed = under the guest's cold open, clear = music alone,
under = under the hosts' intro. Keep it calm: the voice must always be easy to follow."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from common import load, save, active_rms, SR
W = sys.argv[1]; plan = json.load(open(f"{W}/plan.json")); M = plan.get("music", {})
sp = load(f"{W}/speech_master.wav"); marks = json.load(open(f"{W}/marks.json"))
T = marks["cold_open_end"]; v = active_rms(sp[:int(max(T, 30) * SR)])
intro = load(f"{W}/intro_master.wav") if os.path.exists(f"{W}/intro_master.wav") else np.zeros(0, np.float32)
if len(intro):
    intro *= v / active_rms(intro)                                # hosts at the guest's level
    n = int(0.02 * SR); intro[:n] *= np.linspace(0, 1, n); intro[-n:] *= np.linspace(1, 0, n)
RISE, ALONE = T + 0.15, M.get("alone", 3.5)
out = np.concatenate([sp[:int(T * SR)], np.zeros(int((RISE + ALONE - T) * SR), np.float32),
                      intro, np.zeros(int(0.7 * SR), np.float32), sp[int(T * SR):]])
qs, ie = RISE + ALONE, RISE + ALONE + len(intro) / SR
if M.get("file"):
    mu = load(M["file"])[int(M.get("start", 0) * SR):]
    mu = mu / (np.sqrt(np.mean(mu[:30 * SR] ** 2)) + 1e-9) * v    # track RMS = voice level
    t = np.arange(len(mu)) / SR
    BED, CLEAR, UNDER = (10 ** (M.get(k, d) / 20) for k, d in (("bed_db", -22), ("clear_db", -7), ("under_db", -24)))
    FADE = M.get("fade", 5.0)
    env = np.full(len(mu), BED, np.float32)
    env[t < 2.5] = BED * t[t < 2.5] / 2.5
    r = (t >= RISE) & (t < RISE + 1.2); env[r] = BED + (CLEAR - BED) * np.sin(np.pi / 2 * (t[r] - RISE) / 1.2) ** 2
    env[(t >= RISE + 1.2) & (t < qs - 0.6)] = CLEAR
    d = (t >= qs - 0.6) & (t < qs); env[d] = CLEAR + (UNDER - CLEAR) * (t[d] - (qs - 0.6)) / 0.6
    env[t >= qs] = UNDER
    end = ie if len(intro) else qs + 2.0                         # no intro: fade after the swell
    f = t >= end - FADE; env[f] = UNDER * np.clip(1 - (t[f] - (end - FADE)) / FADE, 0, 1) ** 1.5
    L = min(len(mu), len(out)); out[:L] += (mu * env)[:L]
    if len(mu) / SR < end: print(f"WARNING: track is {len(mu)/SR:.0f}s but needs {end:.0f}s; pick a later end or longer track")
save(f"{W}/episode_mix.wav", out)
json.dump({"cold_open_end": T, "music_alone": [RISE, qs], "intro": [qs, ie], "interview_start": ie + 0.7,
           "total": len(out) / SR}, open(f"{W}/mix_marks.json", "w"), indent=1)
print(f"cold open 0-{T:.1f}s, music alone {RISE:.1f}-{qs:.1f}s, intro {qs:.1f}-{ie:.1f}s, total {len(out)/SR/60:.1f} min")
