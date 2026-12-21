"""Map word times from an edited cut (v8) back onto the raw recording by matching
spectral features. Usage: align.py EDIT16k.wav RAW16k.wav words.json OUT.json"""
import sys, json, wave, numpy as np
FPS = 100; NB = 32

def load(p):
    w = wave.open(p); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return x

def feats(x):
    n = 512; hop = 160; win = np.hanning(n).astype(np.float32)
    m = (len(x) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(m)[:, None]
    out = []
    for a in range(0, m, 20000):
        S = np.abs(np.fft.rfft(x[idx[a:a + 20000]] * win, axis=1)) ** 2
        out.append(S)
    S = np.concatenate(out)
    edges = np.unique(np.round(np.geomspace(4, 200, NB + 1)).astype(int))  # ~125 Hz-6 kHz
    B = np.stack([S[:, edges[i]:edges[i + 1]].sum(1) for i in range(len(edges) - 1)], 1)
    L = np.log(B + 1e-7)
    L -= L.mean(0); L /= L.std(0) + 1e-6
    return L.astype(np.float32)

def ncc_search(w, R, lo, hi):
    """best offset (frame) of window w inside R[lo:hi]; returns (pos, score)."""
    lo = max(0, lo); hi = min(len(R), hi); n = len(w)
    seg = R[lo:hi]
    if len(seg) < n: return None, -1
    N = 1 << int(np.ceil(np.log2(len(seg) + n)))
    acc = np.zeros(N // 2 + 1, np.complex64)
    for b in range(w.shape[1]):
        acc += np.conj(np.fft.rfft(w[:, b], N)) * np.fft.rfft(seg[:, b], N)
    c = np.fft.irfft(acc, N)[:len(seg) - n + 1]
    e = np.concatenate([[0], np.cumsum((seg ** 2).sum(1))])
    loc = np.sqrt(e[n:] - e[:-n] + 1e-6)
    s = c / (loc * np.sqrt((w ** 2).sum()) + 1e-6)
    k = int(np.argmax(s)); return lo + k, float(s[k])

def main():
    E = feats(load(sys.argv[1])); R = feats(load(sys.argv[2]))
    print("frames", len(E), len(R), flush=True)
    # fine windows: 1.5 s every 0.25 s; global search for anchors, local otherwise
    W = 150; H = 25
    res = []  # (edit_center_frame, offset_frames, score)
    prev = None
    for a in range(0, len(E) - W, H):
        w = E[a:a + W]
        if w.std() < 0.3: continue
        best = None
        if prev is not None:
            p, s = ncc_search(w, R, a + prev - 300, a + prev + 300 + W)
            if s > 0.6: best = (p, s)
        if best is None:
            p, s = ncc_search(w, R, 0, len(R)); best = (p, s)
        res.append((a + W // 2, best[0] - a, best[1]))
        prev = best[0] - a if best[1] > 0.6 else prev
    res = np.array(res)
    np.save(sys.argv[4] + ".windows.npy", res)
    print("windows", len(res), "good", int((res[:, 2] > 0.6).sum()), flush=True)

    d = json.load(open(sys.argv[3]))
    good = res[res[:, 2] > 0.6]
    out = []; i = 0
    for sg in d["segments"]:
        for w in sg["words"]:
            mid = (w["start"] + w["end"]) / 2 * FPS
            # nearest good windows covering this word: take the offset of the best-scoring window within 0.75 s
            near = good[np.abs(good[:, 0] - mid) <= 75]
            if len(near):
                # majority offset among nearby windows (robust to edges of cuts)
                offs = near[:, 1]; vals, cnt = np.unique(np.round(offs / 3), return_counts=True)
                o = vals[np.argmax(cnt)] * 3; sc = float(near[:, 2].max())
            else:
                o = None; sc = 0.0
            out.append({"i": i, "w": w["word"], "spk": sg["speaker"],
                        "v8_s": w["start"], "v8_e": w["end"],
                        "s": None if o is None else round(w["start"] + o / FPS, 3),
                        "e": None if o is None else round(w["end"] + o / FPS, 3), "score": round(sc, 3)})
            i += 1
    json.dump(out, open(sys.argv[4], "w"))
    print("words", len(out), "mapped", sum(x["s"] is not None for x in out))


if __name__ == "__main__":
    main()
