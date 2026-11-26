# The Heritage Short

A pipeline that turns one file, `storyboard.json`, into a 60–90 s narrated, scored, subtitled short film in
9:16 and 16:9, with an AI end card. Change one shot in the storyboard, re-run, and only that shot regenerates.

> **Status, stated honestly.** The pipeline runs end to end from a clean clone (verified offline, see
> `runs.jsonl`). The story in `storyboard.json` is a placeholder until replaced. Stages run **live** when API keys
> are present and fall back to local stand-ins otherwise; every log line says which (`"mode": "live"|"fallback"`).
> Anything marked UNTESTED has not been run.

## Run it

```bash
pip install -r requirements.txt     # jsonschema, Pillow. FFmpeg must be on PATH.
make film                           # live where keys exist, fallback elsewhere
make offline                        # force no network calls at all
python3 -m pipeline.costs           # per-stage latency/cost table from runs.jsonl
```

Outputs: `outputs/final/film_vertical.mp4`, `film_horizontal.mp4`, `subtitles_en.srt`.

## Keys (all free tiers, no card; see `.env.example`)

| Variable | Used by | Without it |
|---|---|---|
| `GEMINI_API_KEY` | narration (Gemini TTS) | silent placeholder narration |
| `CF_ACCOUNT_ID`, `CF_API_TOKEN` | keyframes (FLUX.1 schnell on Workers AI) | labelled placeholder cards |
| none | shots: Ken Burns by default; Wan 2.2 clips if present in `outputs/wan/` | |
| none | music: ACE-Step candidate if chosen in storyboard, else synth pad | |

Secrets are read from the environment only; `.env` is git-ignored and `validate` scans the repo for key patterns.

## Stages

`validate → narration → keyframes → shots → music → assemble`. Each reads `storyboard.json` and writes to
`outputs/<stage>/`. Details, contracts, caching and failure handling: `ARCHITECTURE.md`.

## Regenerate one shot (the live demo)

Edit one `image_prompt` or `narration.text` in `storyboard.json`, run `make film`. Only that shot's narration,
keyframe and clips, plus the final assembly, are regenerated; everything else logs `"cache": "hit"`.
Measured example in `EXPERIMENTS.md` (EXP-01).

## Wan 2.2 clips and ACE-Step music (GPU, Kaggle/Colab)

`kaggle/wan_i2v.py` and `kaggle/ace_step_candidates.py` are **UNTESTED** starting points. They read the storyboard,
write `outputs/wan/<shot>.mp4` and `outputs/music/candidates/*.wav`; copy those back into the repo and `make film`
picks them up. Shots without a Wan clip use Ken Burns, so the film is always complete.

## Docs

`DESIGN.md` audience and user tests · `ARCHITECTURE.md` · `EXPERIMENTS.md` · `FAILURES.md` · `COSTS.md` ·
`ETHICS.md` · `REPORT.md`
# heritage-short
