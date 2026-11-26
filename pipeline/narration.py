"""Stage 1: narration, one WAV per shot (cheap re-takes, timing drives shot length).

Live: Gemini TTS via the Gemini API (GEMINI_API_KEY). Model id comes from GEMINI_TTS_MODEL because
model names move; check Google AI Studio for the current one.
Fallback (no key or OFFLINE=1): silence of estimated length, clearly logged as mode=fallback.
"""
import base64
import json
import os
import subprocess
import urllib.request

from .common import OUT, ff, load_storyboard, offline, retry, run_cached

MODEL = os.environ.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")
VOICE = os.environ.get("GEMINI_TTS_VOICE", "Kore")
SECONDS_PER_WORD = 0.45  # ~2.2 words/s; used only by the silent fallback


def gemini_tts(text, style, out_wav):
    key = os.environ["GEMINI_API_KEY"]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    prompt = f"Say this in a {style or 'calm, warm, unhurried'} voice: {text}"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICE}}},
        },
    }
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.load(r)
    b64 = data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
    pcm = out_wav.with_suffix(".pcm")
    pcm.write_bytes(base64.b64decode(b64))
    ff("-f", "s16le", "-ar", "24000", "-ac", "1", "-i", pcm, "-ar", "48000", "-ac", "1", out_wav, what="pcm->wav")
    pcm.unlink()


def silent_fallback(text, out_wav):
    dur = max(2.5, len(text.split()) * SECONDS_PER_WORD)
    ff("-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{dur:.2f}", out_wav, what="silence")


def main():
    sb = load_storyboard()
    live = (not offline()) and bool(os.environ.get("GEMINI_API_KEY"))
    mode = "live" if live else "fallback"
    print(f"narration: mode={mode} model={MODEL if live else 'silence'}")
    for s in sb["shots"]:
        n = s["narration"]
        out = OUT / "narration" / f'{s["id"]}.wav'

        def produce(n=n, out=out):
            if live:
                retry(lambda: gemini_tts(n["text"], n.get("style"), out), what=f"tts {out.name}")
            else:
                silent_fallback(n["text"], out)

        run_cached("narration", MODEL if live else "silence-fallback", out,
                   [n["text"], n.get("style", ""), sb["language"], MODEL, VOICE, mode], produce,
                   shot=s["id"], params={"voice": VOICE, "chars": len(n["text"]), "lang": sb["language"]},
                   mode=mode)


if __name__ == "__main__":
    main()
