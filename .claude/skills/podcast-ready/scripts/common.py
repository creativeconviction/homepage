import subprocess, wave
import numpy as np
SR = 48000
def load(path, sr=SR):
    """Any audio/video file -> float32 mono at sr (via ffmpeg)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768
def save(path, x, sr=SR):
    w = wave.open(path, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
def active_rms(x, rel=0.02):
    """RMS of the parts that are actually speech (ignores silence between words)."""
    x = x[np.abs(x) > rel * (np.max(np.abs(x)) + 1e-9)]
    return float(np.sqrt(np.mean(x ** 2) + 1e-12))
def db(x): return 20 * np.log10(max(x, 1e-9))
