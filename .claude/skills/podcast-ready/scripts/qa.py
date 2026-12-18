"""Checks before you hand the episode over:
1. Loudness of each section (cold open, music alone, intro, interview): they should sit
   within ~2 LU of each other, music-alone a few LU quieter than speech.
2. Every edit join re-transcribed (2.5 s either side) so clipped words are easy to spot.
Usage: qa.py WORK path/to/episode.mp3      (writes WORK/qa.txt)"""
import json, os, re, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from common import load
W, mp3 = sys.argv[1], sys.argv[2]; mk = json.load(open(f"{W}/mix_marks.json")); em = json.load(open(f"{W}/marks.json"))
lines = []
def lufs(a, b):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", str(a), "-t", str(max(b - a, 0.5)), "-i", mp3,
                          "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1])
secs = [("cold open", 0, mk["cold_open_end"]), ("music alone", *mk["music_alone"]), ("hosts' intro", *mk.get("intro", [0, 0])),
        ("interview (first 5 min)", mk["interview_start"], mk["interview_start"] + 300)]
for name, a, b in secs:
    if b - a > 0.5: lines.append(f"{name:24s} {lufs(a, b):6.1f} LUFS")
from faster_whisper import WhisperModel
model = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=4)
sp = load(f"{W}/speech_edit.wav" if os.path.exists(f"{W}/speech_edit.wav") else f"{W}/edited_speech.wav", 16000)
lines.append("\nJoins between pieces (listen to any that look cut off):")
for k in range(1, len(em["starts"])):
    t = em["starts"][k]; a, b = int(max(t - 2.5, 0) * 16000), int((t + 2.5) * 16000)
    text = " ".join(s.text.strip() for s in model.transcribe(sp[a:b], beam_size=5)[0])
    lines.append(f"  join {k} @ {t:7.1f}s (edited speech): {text}")
open(f"{W}/qa.txt", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
