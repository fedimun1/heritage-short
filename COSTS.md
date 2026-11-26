# Costs and latency

Generated from `runs.jsonl` with `python3 -m pipeline.costs`. **These numbers are from the offline fallback run**
(local stand-ins, mode `fallback`), so they measure the FFmpeg/Pillow stages only. They are NOT model latencies.
Re-run with live keys and Kaggle and replace this table.

| stage | generated | cache hits | total latency (s) | mean (s) | cost (USD) | mode | model |
|---|---|---|---|---|---|---|---|
| narration | 9 | 7 | 0.7 | 0.07 | 0.00 | fallback | silence-fallback |
| keyframes | 8 | 8 | 2.4 | 0.30 | 0.00 | fallback | pillow-placeholder |
| shots | 18 | 14 | 33.0 | 1.83 | 0.00 | fallback | ffmpeg-kenburns |
| music | 1 | 1 | 0.4 | 0.44 | 0.00 | fallback | ffmpeg-synth-pad |
| assemble-narration | 2 | 0 | 0.3 | 0.16 | 0.00 | fallback | ffmpeg |
| assemble-mix | 2 | 0 | 4.0 | 1.99 | 0.00 | fallback | ffmpeg |
| assemble-vertical | 2 | 0 | 5.5 | 2.76 | 0.00 | fallback | ffmpeg |
| assemble-horizontal | 2 | 0 | 5.5 | 2.73 | 0.00 | fallback | ffmpeg |

(Table computed from the first 74 lines of `runs.jsonl`, the build session that includes EXP-01. The log is append-only, so later runs add lines. The two runs include EXP-01's re-run, hence "generated" counts above one per item.)

Full clean run (8 shots, both aspects): about 45 s wall time on the build machine.

## TODO (measure yourself)

- Kaggle GPU minutes per Wan 2.2 clip, 480p vs 720p, on T4; weekly quota actually granted.
- Cloudflare free allowance actually observed (images/day).
- Gemini TTS free-tier limits actually observed.
- List-price equivalent: price the same calls at the providers' public per-image / per-second / per-character rates and
  write the arithmetic here.
- Frontier comparison, only if you had access.
