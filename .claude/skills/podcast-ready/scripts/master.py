"""Voice mastering: cleanup chain, then two-pass loudnorm to -16 LUFS / -1.5 dBTP.
Usage: master.py in.(wav|mp3|m4a…) out.wav [--light] [--no-loudnorm]
--light: gentler chain for audio that is already clean (e.g. a studio-recorded intro).
--no-loudnorm: chain only (used for the final mix, which runs loudnorm in finalize.py)."""
import json, subprocess, sys
src, dst = sys.argv[1], sys.argv[2]
LIGHT = "--light" in sys.argv
chain = ("highpass=f=70,lowpass=f=15000,afftdn=nr=6:nf=-50,deesser=i=0.3,"
         "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=180:makeup=2") if LIGHT else \
        ("highpass=f=80,lowpass=f=14000,afftdn=nr=6:nf=-50,deesser=i=0.4,"
         "equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.2:g=2,"
         "acompressor=threshold=-20dB:ratio=3:attack=8:release=180:makeup=2")
LN = "loudnorm=I=-16:TP=-1.5:LRA=11"
def run(args): return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-y"] + args,
                                     capture_output=True, text=True, check=True)
if "--no-loudnorm" in sys.argv:
    run(["-i", src, "-af", chain, "-ac", "1", "-ar", "48000", dst]); sys.exit()
err = run(["-i", src, "-af", f"{chain},{LN}:print_format=json", "-f", "null", "-"]).stderr
m = json.loads(err[err.rindex("{"):err.rindex("}") + 1])
run(["-i", src, "-af", f"{chain},{LN}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
     f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true",
     "-ac", "1", "-ar", "48000", dst])
print(f"{dst}: in {m['input_i']} LUFS -> -16 LUFS")
