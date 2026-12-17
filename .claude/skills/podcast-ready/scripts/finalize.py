"""Final loudness (-16 LUFS, -1.5 dBTP, two-pass) and MP3 export with tags, plus a 2-minute
opening preview for a quick listen. Also writes WORK/episode.mp3, the file cc-video-build reads.
Usage: finalize.py WORK "Episode title" [out_dir]"""
import json, os, subprocess, sys
W, title = sys.argv[1], sys.argv[2]; out_dir = sys.argv[3] if len(sys.argv) > 3 else W
plan = json.load(open(f"{W}/plan.json")); credit = plan.get("music", {}).get("credit", "")
LN = "loudnorm=I=-16:TP=-1.5:LRA=11"
def ff(args): return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y"] + args, capture_output=True, text=True, check=True)
err = ff(["-i", f"{W}/episode_mix.wav", "-af", f"{LN}:print_format=json", "-f", "null", "-"]).stderr
m = json.loads(err[err.rindex("{"):err.rindex("}") + 1])
af = (f"{LN}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
      f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
slug = plan.get("slug") or "".join(c if c.isalnum() else "_" for c in title).strip("_")
mp3 = os.path.join(out_dir, f"{slug}.mp3")
ff(["-i", f"{W}/episode_mix.wav", "-af", af, "-ar", "44100", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "128k",
    "-metadata", f"title={title}", "-metadata", f"artist={plan.get('show', 'Creative Conviction')}",
    "-metadata", f"comment={credit}", mp3])
if os.path.abspath(mp3) != os.path.abspath(f"{W}/episode.mp3"):
    import shutil; shutil.copyfile(mp3, f"{W}/episode.mp3")   # the name cc-video-build reads
ff(["-i", mp3, "-t", "120", "-c", "copy", os.path.join(out_dir, f"{slug}_opening_preview.mp3")])
print(mp3)
