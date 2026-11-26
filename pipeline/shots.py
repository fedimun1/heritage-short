"""Stage 3: one clip per shot per aspect ratio, subtitles burned in.

Source of motion, in order of preference:
  1. outputs/wan/<shot>.mp4 : a Wan 2.2 image-to-video clip made on Kaggle (see kaggle/wan_i2v.py)
  2. Ken Burns pan/zoom over the keyframe (FFmpeg zoompan): the documented fallback, a real shot in its own right.
Shot length = max(min_duration_s, narration length + 0.6s), so the voice sets the pacing.
"""
import os
import textwrap

from PIL import Image, ImageDraw, ImageFont

from .common import ASPECTS, FPS, OUT, ff, load_storyboard, probe_duration, run_cached, sha

FONT_CANDIDATES = [os.environ.get("FONT", ""), "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                   "/usr/share/fonts/truetype/noto/NotoSansEthiopic-Regular.ttf"]


def font(size):
    for p in FONT_CANDIDATES:
        if p and os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def shot_duration(shot) -> float:
    narr = OUT / "narration" / f'{shot["id"]}.wav'
    n = probe_duration(narr) if narr.exists() else 0.0
    return round(max(shot["min_duration_s"], n + 0.6), 2)


def subtitle_png(text, w, h, path):
    """Transparent overlay with up to 2 lines of ~40 chars, inside the safe area."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    max_w = w * 0.84
    size = 52 if h > w else 44
    while True:  # shrink until the text fits in at most 2 lines inside the safe width
        f = font(size)
        lines, cur = [], ""
        for word in text.split():
            trial = f"{cur} {word}".strip()
            if d.textlength(trial, font=f) <= max_w:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
        if len(lines) <= 2 or size <= 24:
            break
        size -= 2
    lh = int(size * 1.35)
    box_h = lh * len(lines) + 40
    y0 = int(h * (0.70 if h > w else 0.80))  # clear of vertical-platform UI at the bottom
    widest = max(d.textlength(l, font=f) for l in lines)
    x0 = int((w - widest) / 2) - 28
    d.rounded_rectangle([x0, y0, x0 + widest + 56, y0 + box_h], 18, fill=(0, 0, 0, 150))
    for i, l in enumerate(lines):
        d.text(((w - d.textlength(l, font=f)) / 2, y0 + 20 + i * lh), l, font=f, fill=(255, 255, 255, 255))
    img.save(path)


def zoom_expr(camera, frames):
    n = max(frames - 1, 1)
    cx, cy = "x='iw/2-(iw/zoom/2)'", "y='ih/2-(ih/zoom/2)'"
    return {
        "push-in": f"z='1+0.15*on/{n}':{cx}:{cy}",
        "pull-out": f"z='1.15-0.15*on/{n}':{cx}:{cy}",
        "pan-right": f"z=1.12:x='(iw-iw/zoom)*on/{n}':{cy}",
        "pan-left": f"z=1.12:x='(iw-iw/zoom)*(1-on/{n})':{cy}",
        "static": f"z=1:{cx}:{cy}",
    }[camera]


def main():
    sb = load_storyboard()
    for s in sb["shots"]:
        dur = shot_duration(s)
        frames = int(round(dur * FPS))
        key = OUT / "keyframes" / f'{s["id"]}.jpg'
        wan = OUT / "wan" / f'{s["id"]}.mp4'
        use_wan = wan.exists()
        narr_dur = probe_duration(OUT / "narration" / f'{s["id"]}.wav')
        for aspect, (w, h) in ASPECTS.items():
            out = OUT / "shots" / f'{s["id"]}_{aspect}.mp4'
            sub = OUT / "shots" / f'{s["id"]}_{aspect}_sub.png'

            def produce(w=w, h=h, out=out, sub=sub, s=s, dur=dur, frames=frames, key=key, wan=wan,
                        use_wan=use_wan, narr_dur=narr_dur):
                out.parent.mkdir(parents=True, exist_ok=True)
                subtitle_png(s["narration"]["text_en"], w, h, sub)
                end = f"{narr_dur + 0.4:.2f}"
                if use_wan:
                    vf = (f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={FPS},"
                          f"tpad=stop_mode=clone:stop_duration={dur},trim=duration={dur},setpts=PTS-STARTPTS[v];")
                    inp = ["-i", wan]
                else:
                    vf = (f"[0:v]scale={2*w}:{2*h}:force_original_aspect_ratio=increase,crop={2*w}:{2*h},"
                          f"zoompan={zoom_expr(s.get('camera', 'push-in'), frames)}:d={frames}:s={w}x{h}:fps={FPS}[v];")
                    inp = ["-i", key]
                vf += f"[v][1:v]overlay=0:0:enable='between(t,0.2,{end})',format=yuv420p[o]"
                ff(*inp, "-i", sub, "-filter_complex", vf, "-map", "[o]", "-t", dur, "-r", FPS,
                   "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-g", "48", "-an", out,
                   what=f"shot {s['id']} {aspect}")

            run_cached("shots", "wan2.2-ti2v-5b" if use_wan else "ffmpeg-kenburns", out,
                       [sha(key), sha(wan) if use_wan else "kb", s["motion_prompt"], s.get("camera", "push-in"),
                        s["narration"]["text_en"], dur, w, h, FPS],
                       produce, shot=s["id"], params={"aspect": aspect, "duration_s": dur,
                                                      "camera": s.get("camera", "push-in")},
                       seed=s["seed"], mode="live" if use_wan else "fallback",
                       note="wan clip from outputs/wan" if use_wan else "ken burns over keyframe")


if __name__ == "__main__":
    main()
