"""Stage 2: one square keyframe per shot, subject centred so 9:16 and 16:9 crops both work.

Live: FLUX.1 schnell on Cloudflare Workers AI (CF_ACCOUNT_ID + CF_API_TOKEN), seed from the storyboard.
Fallback (no keys or OFFLINE=1): a labelled PLACEHOLDER card drawn with Pillow. Never passes itself off as art.
"""
import base64
import json
import os
import textwrap
import urllib.request

from PIL import Image, ImageDraw, ImageFont

from .common import OUT, load_storyboard, offline, retry, run_cached, shot_prompt

MODEL = os.environ.get("CF_IMAGE_MODEL", "@cf/black-forest-labs/flux-1-schnell")
SIZE = 1024
FONT_CANDIDATES = [os.environ.get("FONT", ""), "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                   "/usr/share/fonts/truetype/noto/NotoSansEthiopic-Regular.ttf"]


def font(size):
    for p in FONT_CANDIDATES:
        if p and os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def cloudflare_image(prompt, seed, out):
    acct, tok = os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"]
    url = f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run/{MODEL}"
    body = {"prompt": prompt, "steps": 4, "seed": seed}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {tok}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.load(r)
    out.write_bytes(base64.b64decode(data["result"]["image"]))


def placeholder(sb, shot, out):
    hue = (shot["seed"] * 37) % 360
    img = Image.new("RGB", (SIZE, SIZE))
    px = img.load()
    for y in range(SIZE):
        for x in range(0, SIZE):
            t = y / SIZE
            px[x, y] = (int(60 + 120 * t + (hue % 60)), int(50 + 80 * t), int(70 + 60 * (1 - t)))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, SIZE, 90], fill=(0, 0, 0))
    # keep everything inside the central 9:16 crop (x 224..800) so vertical and horizontal both show it
    d.text((250, 28), f'PLACEHOLDER (offline) {shot["id"]}', font=font(30), fill="white")
    y = 330
    d.text((250, 250), shot["shot_size"].upper(), font=font(36), fill=(255, 230, 160))
    for line in textwrap.wrap(shot["image_prompt"].replace("{character}", sb["character"]["name"]), 20)[:9]:
        d.text((250, y), line, font=font(36), fill="white")
        y += 50
    img.save(out, "JPEG", quality=92)


def main():
    sb = load_storyboard()
    live = (not offline()) and bool(os.environ.get("CF_ACCOUNT_ID") and os.environ.get("CF_API_TOKEN"))
    mode = "live" if live else "fallback"
    print(f"keyframes: mode={mode} model={MODEL if live else 'pillow-placeholder'}")
    for s in sb["shots"]:
        out = OUT / "keyframes" / f'{s["id"]}.jpg'
        prompt = shot_prompt(sb, s)

        def produce(s=s, out=out, prompt=prompt):
            if live:
                retry(lambda: cloudflare_image(prompt, s["seed"], out), what=f"keyframe {s['id']}")
            else:
                placeholder(sb, s, out)

        run_cached("keyframes", MODEL if live else "pillow-placeholder", out,
                   [prompt, s["seed"], MODEL, mode], produce, shot=s["id"],
                   params={"steps": 4, "size": SIZE, "prompt_chars": len(prompt)}, seed=s["seed"], mode=mode)


if __name__ == "__main__":
    main()
