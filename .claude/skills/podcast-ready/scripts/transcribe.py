"""Word-timestamped transcript of a 16 kHz mono WAV.
Usage: transcribe.py work/mono16k.wav work/transcript.json
Writes transcript.json (segments with words) and transcript.txt (one line per segment:
'#<first word index> [mm:ss] text'), which is what you read to write plan.json."""
import json, sys, wave
import numpy as np
from faster_whisper import WhisperModel

src, out = sys.argv[1], sys.argv[2]
model = WhisperModel("small.en", device="cpu", compute_type="int8", cpu_threads=4)
wf = wave.open(src)
assert wf.getframerate() == 16000 and wf.getnchannels() == 1, "expects 16 kHz mono WAV"
audio = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
# The prompt keeps fillers in the transcript so they can be cut.
segs, _ = model.transcribe(audio, word_timestamps=True, vad_filter=False, beam_size=5,
                           initial_prompt="Um, uh, like, you know, so, I mean. Podcast conversation.")
data, n = [], 0
with open(out.replace(".json", ".txt"), "w") as txt:
    for s in segs:
        words = [{"s": w.start, "e": w.end, "w": w.word, "p": w.probability} for w in s.words]
        data.append({"start": s.start, "end": s.end, "text": s.text, "words": words})
        line = f"#{n} [{int(s.start // 60):02d}:{s.start % 60:04.1f}] {s.text.strip()}"
        print(line, flush=True); txt.write(line + "\n"); n += len(words)
json.dump(data, open(out, "w"))
