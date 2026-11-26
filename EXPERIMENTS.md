# Experiments

Format: hypothesis → change → result. Only entries with a result were actually run. Fill the TODO entries
from your own runs; do not write results you did not measure.

## EXP-01 (RUN, offline) Content-hash caching regenerates only the changed shot

- **Hypothesis:** keying each output on a hash of its inputs means editing one narration line regenerates that shot
  only, not the film.
- **Change:** edited `shots[3].narration.text` and `text_en` (s04), re-ran `OFFLINE=1 make film`.
- **Result (from `runs.jsonl`):** 30 cache hits; 7 regenerations: narration s04, shots s04 (vertical and horizontal),
  assemble-narration, assemble-mix, assemble-vertical, assemble-horizontal. All 7 other shots, all keyframes and the music
  were untouched.
- **Caveat:** fallback mode, so latencies are those of local stand-ins, not model calls.
- **Decision:** keep the design; final assembly always re-runs after any shot change, by design.

## EXP-02 (RUN, offline) Mix loudness after ducking + loudnorm

- **Hypothesis:** the sidechain-ducked mix followed by `loudnorm=I=-14:TP=-1` lands near -14 LUFS.
- **Result:** measured -13.6 LUFS integrated, sample peak -4.6 dBFS on the placeholder mix (silent narration + synth pad,
  so this says little about speech). Re-measure with real narration.

## TODO (run these and record real results)

- EXP-03 Keyframes: same prompt, fixed seed, with vs without the character description in the prompt. Does identity drift?
- EXP-04 Keyframes: reference sheet first vs none. Count shots where the character is recognisably the same.
- EXP-05 Wan 2.2 TI2V-5B: 480p vs 720p, latency and quality on Kaggle T4.
- EXP-06 Wan prompt: motion-only vs full re-description of the subject.
- EXP-07 ACE-Step: 3 candidates, same caption, different seeds; which sits best under the voice, and why.
- EXP-08 TTS: language quality; ask a native speaker to rate names and places.
- EXP-09 Ducking: threshold/ratio variants by ear on a phone speaker.
- EXP-10 Ken Burns vs Wan on the same shot, shown to your audience.
