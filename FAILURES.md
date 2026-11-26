# Failures

> Only real blockers belong here. The first section is what happened building the offline pipeline. Add your own
> (quota, GPU out-of-memory, identity drift, TTS pronunciation) as they happen, with what you tried and what fixed it.

## F-01 (real) Free environment had no package installs

- **Symptom:** network access for `pip`/`npm` was refused in the build environment.
- **Tried:** checked what was already installed (`ffmpeg`, `jsonschema`, `Pillow`).
- **Resolution:** designed the pipeline around those three only; no new dependencies. Subtitles use Pillow overlays,
  not libass; the offline music fallback uses FFmpeg synthesis, not a model.
- **Lesson:** every stage needs a local fallback so a dead network or quota does not mean no film.

## F-02 (real) Model access could not be tested here

- **Symptom:** the live paths (Gemini TTS, Cloudflare FLUX, Wan 2.2, ACE-Step) were written but not executed against
  the real APIs. Only the fallback paths ran.
- **Risk:** model ids move (the brief itself says tools were retired); `GEMINI_TTS_MODEL` defaults to the brief's
  "Gemini 3.8 Flash TTS" name, which may need correcting to the current id in AI Studio.
- **Next step:** run each live stage once; record the real latency and any error here.

## TODO (yours)

Kaggle quota/queue, Wan OOM at 720p on T4, character drift, TTS errors on names, anything else that really broke.
