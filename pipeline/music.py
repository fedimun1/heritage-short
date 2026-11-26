"""Stage 4: the score -> outputs/music/score.wav (48 kHz stereo).

Preferred: an ACE-Step 1.5 candidate generated on Kaggle/Colab (see kaggle/ace_step_candidates.py) dropped into
outputs/music/candidates/ and named in storyboard.music.chosen_candidate (with chosen_because).
Fallback: a quiet synthesised D-minor drone, a placeholder temp track, logged as mode=fallback.
"""
import shutil

from .common import OUT, ff, load_storyboard, run_cached

# D minor pad: D3, F3, A3, D4
PAD_HZ = [146.83, 174.61, 220.00, 293.66]


def main():
    sb = load_storyboard()
    m = sb["music"]
    dur = m["duration_s"]
    out = OUT / "music" / "score.wav"
    chosen = m.get("chosen_candidate", "")
    cand = OUT / "music" / "candidates" / chosen if chosen else None
    use_cand = bool(cand and cand.exists())
    if chosen and not use_cand:
        print(f"  WARNING: chosen_candidate {chosen} not found, using offline synth")

    def produce():
        if use_cand:
            ff("-i", cand, "-ar", 48000, "-ac", 2, out, what="convert candidate")
        else:
            ins = []
            for f in PAD_HZ:
                ins += ["-f", "lavfi", "-i", f"sine=frequency={f}:duration={dur}:sample_rate=48000"]
            fc = (f"[0][1][2][3]amix=inputs=4:normalize=0,tremolo=f=0.15:d=0.4,lowpass=f=900,volume=0.5,"
                  f"aformat=sample_rates=48000:channel_layouts=stereo,afade=t=in:d=3")
            ff(*ins, "-filter_complex", fc, out, what="synth pad")

    run_cached("music", "ace-step-1.5" if use_cand else "ffmpeg-synth-pad", out,
               [m["caption"], m.get("bpm"), m.get("key"), dur, chosen, str(cand.stat().st_mtime) if use_cand else "synth"],
               produce, params={"caption": m["caption"], "bpm": m.get("bpm"), "key": m.get("key"), "duration_s": dur},
               mode="live" if use_cand else "fallback",
               note=m.get("chosen_because", "") if use_cand else "offline placeholder pad")


if __name__ == "__main__":
    main()
