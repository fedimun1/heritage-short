# Architecture

## The contract

`storyboard.json` is the only thing stages share. It is validated against `schema/storyboard.schema.json`
(JSON Schema 2020-12, `additionalProperties: false`) before every run by `pipeline/validate.py`. Each shot carries
its `id`, a one-sentence `reason`, `shot_size`, `min_duration_s`, `image_prompt`, `motion_prompt`, `camera`,
`narration {text, text_en, style}` and a `seed`. Prompts and seeds live in the file, not in code, so a run is
reproducible and explainable.

## Stages

| Stage | Reads | Writes | Live model | Fallback |
|---|---|---|---|---|
| validate | storyboard, schema, ETHICS.md | exit code | none | n/a |
| narration | `narration.text/style` | `outputs/narration/<id>.wav` | Gemini TTS | silence, length ~ word count |
| keyframes | image prompt + style block + character, seed | `outputs/keyframes/<id>.jpg` | FLUX.1 schnell (Workers AI) | labelled placeholder card |
| shots | keyframe, narration length, camera, optional `outputs/wan/<id>.mp4` | `outputs/shots/<id>_<aspect>.mp4` | Wan 2.2 (Kaggle) | Ken Burns (FFmpeg zoompan) |
| music | caption, chosen candidate | `outputs/music/score.wav` | ACE-Step 1.5 (Kaggle) | synthesised D-minor pad |
| assemble | all of the above | `outputs/final/film_{vertical,horizontal}.mp4`, SRT | none (FFmpeg) | n/a |

Shot length is `max(min_duration_s, narration_length + 0.6 s)`: the voice sets the pacing.
Keyframes are square with the subject centred, so one image feeds both 9:16 and 16:9 crops.
Subtitles (max 2 lines, ~40 characters, lower safe area) are drawn with Pillow into transparent PNGs and overlaid
per shot; this avoids a dependency on libass and handles any script for which a font is supplied (`FONT`).

## Caching

`run_cached` (`pipeline/common.py`) hashes every input that can change an output (prompt text, seed, model id,
mode, upstream file contents, durations). The hash sits in `<output>.hash`. If the file exists and the hash matches,
the stage is skipped and logged `"cache": "hit"`. Because upstream *file contents* are in the key, changing one
narration line invalidates that shot's clips and the final assembly but not the other shots.

## Failure handling

- **Retries:** provider calls go through `retry()` (3 attempts, exponential backoff 2 s, 4 s, 8 s).
- **Fallbacks:** missing key or `OFFLINE=1` selects a local stand-in per stage; the log records `mode: fallback`, so
  a degraded run can never be mistaken for a live one.
- **Quota/GPU loss:** GPU work happens outside the pipeline (Kaggle). Clips that exist are used; the rest use Ken Burns.
  Re-running after more clips arrive regenerates only the shots whose source changed.
- **Fail loudly:** a stage whose `produce()` creates no file raises; schema errors stop the run before any model call.
- **Gates:** `validate` refuses to run if `consent.real_person_appears` is true and `ETHICS.md` lacks `[x] consent recorded`,
  and fails if an API-key pattern is found in the repo.

## Logging

One JSON line per model call or cache hit in `runs.jsonl`: timestamp, stage, shot, model, mode, params, seed,
latency, cost, cache, ok, note. `python3 -m pipeline.costs` aggregates it.

## Known limits

- One-pass `loudnorm` (a two-pass run would be more accurate).
- Ken Burns is not video generation; it is the guaranteed floor.
- Sequential execution; no parallel provider calls.
- Cache keys use content hashes of upstream files but not the FFmpeg version.
