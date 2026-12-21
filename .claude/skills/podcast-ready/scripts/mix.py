"""Assemble the episode with CC's own music:
  cold open (dry) -> theme, with the hosts' welcome over it (assets/cc-welcome.mp3, every episode) -> theme ("Postcast Intro", trimmed from the FRONT so it always ends on its
  own final note) -> hosts' intro -> interview -> outro ("Postcast Loop" fades in under the
  goodbye, rises after the last word, then fades out).
Usage: mix.py WORK   (uses speech_master.wav, marks.json, optional intro_master.wav, plan.json "music")

"music": {"theme": "in/music_intro.wav",   # Postcast Intro: trimmed from the FRONT, always ends on its last note
          "intro_music_seconds": 12.1,             # how long the theme plays (the intro animation fits inside it)
          "loop": "in/music_loop.wav",             # Postcast Loop: repeated seamlessly (its own fade-out is skipped)
          "under_cold_open_db": -13,               # the loop softly under the cold-open quotes, vs the voice
          "swell": 3.0,                            # seconds the loop rises after the last quote
          "theme_crossfade": 4.9,                  # equal-power hand-over loop -> theme, theme enters on the loop's beat
          "theme_db": -6, "intro_overlap": 0,
          "outro_lead": 5, "outro_bed_db": -24, "outro_db": -8, "outro_alone": 7, "outro_fade": 5}
With no intro_master.wav and "intro_slot" > 0, a silent slot of that many seconds is left and
marked in mix_marks.json (the video shows a card there)."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from common import load, save, active_rms, SR

W = sys.argv[1]; plan = json.load(open(f"{W}/plan.json")); M = plan.get("music", {})
os.chdir(W)
sp = load("speech_master.wav"); marks = json.load(open("marks.json"))
TQ = marks["cold_open_end"]; v = active_rms(sp[:int(max(TQ, 30) * SR)])
Z = lambda s: np.zeros(int(s * SR), np.float32)
def g(db): return 10 ** (db / 20)

# ---- the hosts' welcome (her notes, Dec 17: "we will use this in every audio + video") ----
# "Welcome to Creative Conviction. I'm Libbie. And I'm Rayouf. Each episode, we sit down with someone
# exceptional at their craft across creativity and technology." Their own recording (assets/cc-welcome.mp3,
# from the Kelin episode). It plays over the intro music, where the video shows the wordmark and then the
# guest card ("each episode..." brings the card in), with the music lowered under it. The theme runs on past it
# to its own final note. Plan "welcome": false leaves it out; "welcome": "path.mp3" uses another take.
WEL = plan.get("welcome", True)
WEL_FILE = WEL if isinstance(WEL, str) else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "cc-welcome.mp3")
WEL_WORDS = os.path.splitext(os.path.abspath(WEL_FILE))[0] + "-words.json"
welcome = Z(0)
if WEL:
    welcome = load(WEL_FILE)
    welcome *= v * g(M.get("welcome_db", 0)) / active_rms(welcome)
    n = int(0.02 * SR); welcome[:n] *= np.linspace(0, 1, n); welcome[-n:] *= np.linspace(1, 0, n)
T = TQ
# the welcome starts as the swell after the last quote peaks (about where the theme comes in)
t_wel = T + 0.2 + M.get("swell", 3.0) + M.get("welcome_delay", 0.0)

intro = load("intro_master.wav") if os.path.exists("intro_master.wav") else None
slot = None
if intro is not None:
    intro *= v / active_rms(intro)
    n = int(0.02 * SR); intro[:n] *= np.linspace(0, 1, n); intro[-n:] *= np.linspace(1, 0, n)
elif plan.get("intro_slot", 0):
    intro = Z(plan["intro_slot"]); slot = True
else:
    intro = Z(0)

def onset_snap(x, t, win=1.0):
    hop = 512; e = np.sqrt(np.convolve(x ** 2, np.ones(hop) / hop, "same")[::hop] + 1e-12)
    on = np.maximum(np.diff(np.log(e)), 0); fps = SR / hop
    a, b = int(max(t - win, 0) * fps), int(min(t + win, len(x) / SR) * fps)
    return (a + int(np.argmax(on[a:b]))) / fps if b > a else t

# ---- music under and after the cold open (her notes, Dec 14) ----
# The loop plays softly under the quotes, swells when the last quote ends, then hands over to the theme
# ("Postcast Intro", trimmed from the FRONT so it ends on its own final note). Both are at the same tempo, so
# the theme comes in lined up with the loop's beat (the lag that best matches their beats) and the hand-over
# is a slow crossfade at equal loudness: no skip or jump in the beat.
def seamless(x, need):
    """Repeat the loop file without its silent start or its fade-out: find where the music comes round to
    the same spot (best waveform match) and join there with a short crossfade, so the beat never skips."""
    a = 1.0; ref = x[int(a * SR):int((a + 3) * SR)]
    lo, hi = int((a + 12) * SR), int(max(len(x) / SR - 4.5, a + 13) * SR)
    seg = x[lo:hi + len(ref)]; n = 1 << int(np.ceil(np.log2(len(seg) + len(ref))))
    c = np.fft.irfft(np.fft.rfft(seg, n) * np.conj(np.fft.rfft(ref, n)), n)[:hi - lo]
    e = np.sqrt(np.convolve(seg ** 2, np.ones(len(ref)), "valid")[:hi - lo]) * np.linalg.norm(ref)
    L = (lo + int(np.argmax(c / (e + 1e-9)))) / SR - a           # one trip round, in seconds
    body = x[int(a * SR):int((a + L) * SR)]; f = int(0.06 * SR)
    out = x[int(0.45 * SR):int(a * SR)].copy()
    while len(out) < int(need * SR):
        b = body.copy()
        if len(out) >= f: out[-f:] = out[-f:] * np.linspace(1, 0, f) + b[:f] * np.linspace(0, 1, f); b = b[f:]
        out = np.concatenate([out, b])
    return out

def onsets(x):
    hop = SR // 200; e = np.sqrt(np.convolve(x ** 2, np.ones(hop) / hop, "same")[::hop] + 1e-12)
    o = np.maximum(np.diff(np.log(e)), 0); return o - o.mean()
theme = load(M["theme"]) if M.get("theme") else Z(0)
lp = load(M["loop"]) if M.get("loop") else Z(0)
if len(lp): lp = lp / (active_rms(lp[:30 * SR]) + 1e-9) * v
TH_DB = M.get("theme_db", -6); XF = M.get("theme_crossfade", 4.9); SWELL = M.get("swell", 3.0)
t0 = T + 0.2 + SWELL                                   # the theme comes in about here
music_end = T + 0.2 + M.get("intro_music_seconds", 12.1)   # the theme's final note, after the animation
if WEL: music_end = max(music_end, t_wel + len(welcome) / SR + M.get("welcome_tail", 1.5))   # the theme outlasts the welcome
bed = None
if len(theme):
    want = max(music_end - t0, 4.0)
    if len(lp) and M.get("under_cold_open_db") is not None:
        # her note, Dec 15: the hand-over from the loop to the theme must feel like one song. The theme is
        # built on the loop's groove, so look for the spot in the theme that sounds most like what the loop
        # is playing at that moment (spectra matched over the whole crossfade), line the two up to the
        # sample, and cross over there. Theme start and entry time both move a little to find it.
        lp = seamless(lp, t0 + 20)
        hop, n = SR // 40, 4096
        def spec(x):
            idx = range(0, max(len(x) - n, 0), hop)
            m = np.array([np.log1p(np.abs(np.fft.rfft(x[i:i + n] * np.hanning(n)))[:1400]) for i in idx])
            return m / (np.linalg.norm(m, axis=1, keepdims=True) + 1e-9)
        Sb, St = spec(lp), spec(theme)
        Lf = int(XF * 40); L_th = len(theme) / SR
        best = (-1, 0, 0)
        si_hi = int((L_th - want + 2.0) * 40)
        if WEL:   # the theme's last note comes after the welcome, so the folder never cuts the hosts off
            si_hi = min(si_hi, int((L_th - (t_wel + len(welcome) / SR + M.get("welcome_tail", 1.5) - (t0 - 1.2))) * 40))
        for si in range(max(int((L_th - want - 2.0) * 40), 0), min(si_hi, len(St) - Lf)):
            for ti in range(max(int((t0 - 1.2) * 40), 0), min(int((t0 + 1.5) * 40), len(Sb) - Lf)):
                sc = float(np.einsum("ij,ij->", Sb[ti:ti + Lf], St[si:si + Lf])) / Lf
                if sc > best[0]: best = (sc, si, ti)
        sc, si, ti = best
        # fine alignment to the sample: waveform cross-correlation within half a frame
        a0, b0 = int(ti / 40 * SR), int(si / 40 * SR); w = int(1.5 * SR); r = hop
        ref = theme[b0:b0 + w]
        seg = lp[max(a0 - r, 0):a0 + w + r]
        c = np.correlate(seg, ref, "valid"); k = int(np.argmax(c)) - (a0 - max(a0 - r, 0))
        start, t_theme = si / 40, (a0 + k) / SR
        print(f"theme enters at {t_theme:.2f}s from {start:.2f}s into the theme (match {sc:.3f})")
        theme = theme[int(start * SR):]
        theme = theme / (active_rms(theme) + 1e-9) * v * g(TH_DB)
    else:
        start = onset_snap(theme, max(len(theme) / SR - want, 0))
        theme = theme[int(start * SR):]
        theme = theme / (active_rms(theme) + 1e-9) * v * g(TH_DB)
        t_theme = t0
    if len(lp) and M.get("under_cold_open_db") is not None:
        dur = t_theme + XF
        bed = lp[:int(dur * SR)].copy()
        t = np.arange(len(bed)) / SR
        # match loudness where the two meet, not across the whole song, so nothing swells then dips
        a, f_ = int(t_theme * SR), int(XF * SR)
        rl = np.sqrt(np.mean(lp[a:a + f_] ** 2)) + 1e-9; rt = np.sqrt(np.mean(theme[:f_] ** 2)) + 1e-9
        lo, hi = g(M["under_cold_open_db"]), float(np.clip(rt / rl, g(TH_DB - 6), g(TH_DB + 6)))
        up = np.clip((t - (T + 0.2)) / max(t_theme - T - 0.2, 0.1), 0, 1)
        env = np.clip(t / 1.0, 0, 1) * (lo + (hi - lo) * np.sin(np.pi / 2 * up) ** 2)
        env *= np.cos(np.pi / 2 * np.clip((t - t_theme) / XF, 0, 1))
        # equal-power (cos and sin, not squared): the two pieces are different recordings, so their power
        # adds, and cos^2 + sin^2 = 1 keeps the loudness level all the way through the hand-over
        bed *= env.astype(np.float32)
        f = int(XF * SR); theme[:f] *= np.sin(np.linspace(0, np.pi / 2, f))
    else:
        f = int(0.25 * SR); theme[:f] *= np.linspace(0, 1, f) ** 2
else:
    t_theme = T + 0.6
ov = min(M.get("intro_overlap", 0), len(intro) / SR, len(theme) / SR)

t_intro = t_theme + len(theme) / SR - ov + (0.5 if not ov and len(intro) else 0)
# with no hosts' intro, the folder opens over the theme's last note and the first question follows it
t_body = t_intro + len(intro) / SR + plan.get("folder_gap", 1.0)   # room for the folder before the first question
total_speech_after = len(sp) / SR - TQ
end_speech = t_body + total_speech_after
outro_alone, outro_fade = M.get("outro_alone", 7), M.get("outro_fade", 5)
out = np.zeros(int((end_speech + outro_alone + 0.5) * SR), np.float32)

def put(sig, t, gain=1.0):
    i = int(t * SR); j = min(i + len(sig), len(out)); out[i:j] += sig[:j - i] * gain

put(sp[:int(TQ * SR)], 0)
music = np.zeros_like(out); _out = out; out = music        # music on its own track, so it can be lowered under the welcome
if bed is not None: put(bed, 0)
if len(theme):
    env = np.ones(len(theme), np.float32)
    if ov:                                                      # duck the theme under the hosts
        k = int((len(theme) / SR - ov) * SR); r = int(0.6 * SR)
        env[k:] = g(M.get("under_db", -18) - M.get("theme_db", -6))
        env[max(k - r, 0):k] = np.linspace(1, env[-1], k - max(k - r, 0))
    put(theme * env, t_theme)
out = _out
if WEL:
    a_, b_ = t_wel, t_wel + len(welcome) / SR
    t = np.arange(len(music)) / SR; r = 0.5; lo = g(M.get("welcome_duck_db", -9))
    dk = np.ones(len(music), np.float32)
    dn = (t > a_ - r) & (t < b_ + r)
    dk[dn] = lo + (1 - lo) * np.clip(np.maximum((a_ - t[dn]) / r, (t[dn] - b_) / r), 0, 1)
    music *= dk
    put(welcome, t_wel)
out += music
put(intro, t_intro)
put(sp[int(TQ * SR):], t_body)

# ---- outro loop ----
if M.get("loop"):
    lp = load(M["loop"]); lp = lp / (active_rms(lp[:30 * SR]) + 1e-9) * v
    lead = M.get("outro_lead", 5); t0 = end_speech - lead
    dur = lead + outro_alone; lp = lp[:int(dur * SR)]
    if len(lp) < int(dur * SR): lp = np.concatenate([lp, Z(dur - len(lp) / SR)])
    t = np.arange(len(lp)) / SR
    BED, UP = g(M.get("outro_bed_db", -24)), g(M.get("outro_db", -8))
    env = np.full(len(lp), BED, np.float32)
    env[t < 2.0] = BED * t[t < 2.0] / 2.0
    r = (t >= lead + 0.2) & (t < lead + 1.6); env[r] = BED + (UP - BED) * np.sin(np.pi / 2 * (t[r] - lead - 0.2) / 1.4) ** 2
    env[t >= lead + 1.6] = UP
    f = t >= dur - outro_fade; env[f] = UP * np.clip((dur - t[f]) / outro_fade, 0, 1) ** 1.5
    put(lp * env, t0)

save("episode_mix.wav", out)
mm = {"cold_open_end": TQ, "welcome": [t_wel, t_wel + len(welcome) / SR] if WEL else None, "welcome_words": WEL_WORDS if WEL and os.path.exists(WEL_WORDS) else None,
      "music_up": T + 0.2, "theme": [t_theme, t_theme + len(theme) / SR], "intro": [t_intro, t_intro + len(intro) / SR],
      "intro_is_slot": bool(slot), "music_alone": [T + 0.2, t_intro if len(intro) else t_body], "interview_start": t_body, "speech_end": end_speech,
      "outro": [end_speech - M.get("outro_lead", 5), len(out) / SR], "total": len(out) / SR,
      "body_offset": t_body - TQ}
json.dump(mm, open("mix_marks.json", "w"), indent=1)
print(json.dumps(mm, indent=1))
