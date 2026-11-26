"""Stage 5: assembly, all FFmpeg, all from the storyboard. Deterministic.

narration track (each line padded to its shot) -> duck the score under it (sidechaincompress)
-> loudnorm to -14 LUFS / -1 dBTP -> concat shot clips + AI end card -> film_vertical.mp4, film_horizontal.mp4
"""
import re
import subprocess

from PIL import Image, ImageDraw

from .common import ASPECTS, END_CARD_S, FPS, OUT, ff, load_storyboard, probe_duration, run_cached, sha
from .shots import font, shot_duration

FINAL = OUT / "final"


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_srt(sb, durs):
    t, lines = 0.0, []
    for i, s in enumerate(sb["shots"], 1):
        nd = probe_duration(OUT / "narration" / f'{s["id"]}.wav')
        lines += [str(i), f"{srt_time(t + 0.2)} --> {srt_time(t + 0.2 + nd)}", s["narration"]["text_en"], ""]
        t += durs[s["id"]]
    FINAL.mkdir(parents=True, exist_ok=True)
    (FINAL / "subtitles_en.srt").write_text("\n".join(lines), encoding="utf-8")


def end_card_png(sb, w, h, path):
    img = Image.new("RGB", (w, h), (18, 16, 14))
    d = ImageDraw.Draw(img)
    big, small = font(72 if h > w else 64), font(40 if h > w else 36)
    d.text(((w - d.textlength("Made with AI", font=big)) / 2, h * 0.40), "Made with AI", font=big, fill="white")
    import textwrap
    y = h * 0.40 + 120
    for line in textwrap.wrap(sb["end_card"], 34):
        d.text(((w - d.textlength(line, font=small)) / 2, y), line, font=small, fill=(210, 200, 185))
        y += 56
    img.save(path)


def measure_loudness(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True)
    tail = r.stderr[-700:]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", tail)
    tp = re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail)
    return (float(i.group(1)) if i else None), (float(tp.group(1)) if tp else None)


def main():
    sb = load_storyboard()
    durs = {s["id"]: shot_duration(s) for s in sb["shots"]}
    total = round(sum(durs.values()) + END_CARD_S, 2)
    print(f"assemble: {len(durs)} shots, total {total}s")
    if not 60 <= total <= 90:
        print(f"  WARNING: total {total}s is outside the required 60-90s. Raise min_duration_s or add narration.")
    write_srt(sb, durs)

    # 1. narration track, each line padded to its shot's length, plus silence under the end card
    narr = OUT / "audio" / "narration_track.wav"

    def make_narr():
        ins, fc = [], ""
        for i, s in enumerate(sb["shots"]):
            ins += ["-i", OUT / "narration" / f'{s["id"]}.wav']
            fc += f"[{i}:a]aformat=sample_rates=48000:channel_layouts=mono,apad=whole_dur={durs[s['id']]}[a{i}];"
        n = len(sb["shots"])
        fc += "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1,apad=whole_dur={total}[out]"
        ff(*ins, "-filter_complex", fc, "-map", "[out]", narr, what="narration track")

    run_cached("assemble-narration", "ffmpeg", narr,
               [sha(OUT / "narration" / f'{s["id"]}.wav') for s in sb["shots"]] + [durs, total], make_narr,
               mode="fallback", note="concat+pad")

    # 2. duck score under narration, loudness-normalise
    mix = OUT / "audio" / "mix.wav"

    def make_mix():
        fc = (f"[1:a]apad,atrim=0:{total},afade=t=out:st={total - 3}:d=3,volume=0.6[m];"
              f"[0:a]aformat=channel_layouts=stereo,asplit=2[n1][n2];"
              f"[m][n1]sidechaincompress=threshold=0.02:ratio=6:attack=300:release=1500[d];"
              f"[d][n2]amix=inputs=2:normalize=0:duration=first[mx];"
              f"[mx]loudnorm=I=-14:TP=-1:LRA=11[out]")
        ff("-i", narr, "-i", OUT / "music" / "score.wav", "-filter_complex", fc, "-map", "[out]", "-ar", 48000, mix,
           what="mix")

    run_cached("assemble-mix", "ffmpeg", mix, [sha(narr), sha(OUT / "music" / "score.wav"), total], make_mix,
               params={"duck": "thr0.02 ratio6 att300 rel1500", "target": "-14 LUFS / -1 dBTP"}, mode="fallback")
    lufs, peak = measure_loudness(mix)
    print(f"  mix loudness: {lufs} LUFS, peak {peak} dBFS")

    # 3. both aspect ratios
    for aspect, (w, h) in ASPECTS.items():
        card_png = OUT / "shots" / f"endcard_{aspect}.png"
        card_mp4 = OUT / "shots" / f"endcard_{aspect}.mp4"
        end_card_png(sb, w, h, card_png)
        ff("-loop", 1, "-framerate", FPS, "-i", card_png, "-t", END_CARD_S, "-r", FPS, "-vf", "format=yuv420p",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-g", "48", card_mp4, what="end card")
        listing = OUT / "shots" / f"concat_{aspect}.txt"
        listing.write_text("".join(f"file '{(OUT / 'shots' / f'{s['id']}_{aspect}.mp4').resolve()}'\n"
                                   for s in sb["shots"]) + f"file '{card_mp4.resolve()}'\n")
        final = FINAL / f"film_{aspect}.mp4"

        def make_final(listing=listing, final=final):
            ff("-f", "concat", "-safe", 0, "-i", listing, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
               "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final, what=f"final {aspect}")

        run_cached(f"assemble-{aspect}", "ffmpeg", final,
                   [sha(OUT / "shots" / f'{s["id"]}_{aspect}.mp4') for s in sb["shots"]] + [sha(mix), sha(card_png)],
                   make_final, params={"codec": "h264+aac", "w": w, "h": h}, mode="fallback")
        print(f"  {final.name}: {probe_duration(final):.1f}s")


if __name__ == "__main__":
    main()
