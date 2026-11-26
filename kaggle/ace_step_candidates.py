"""UNTESTED placeholder. ACE-Step 1.5 setup and API change often: follow https://github.com/ACE-Step/ACE-Step-1.5
(clone, install, use its documented CLI or Python entry point) in a Kaggle/Colab GPU notebook.

Contract with this repo:
  - Generate ~3 candidates from storyboard.json -> music.caption, bpm, key, duration_s, instrumental.
    Put tempo and key in the metadata fields, not the caption.
  - Save them as outputs/music/candidates/cand1.wav, cand2.wav, cand3.wav and copy them into the repo.
  - Listen under the narration, then set storyboard.json music.chosen_candidate and music.chosen_because.
  - `make film` then uses the chosen candidate; log the experiment in EXPERIMENTS.md (EXP-07).
"""
print(__doc__)
