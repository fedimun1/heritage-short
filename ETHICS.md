# Ethics, consent, licences, labelling

> TEMPLATE. Complete before generating anything of a real person. If a real person's face, likeness or voice appears,
> the film scores zero without a consent record here.

## Consent

- Does a real person's face, likeness or voice appear in the film? **TODO (yes/no).** The default storyboard uses an
  illustrated character that is not a likeness of a real person: `consent.real_person_appears: false`.
- If yes, for each person: name, relationship, how consent was given (recorded message, signed note), date, and the
  exact words they approved. Then tick:

`[ ] consent recorded`  (change to `[x] consent recorded` only when true; `validate` checks for this exact string)

- Private family details kept out of free endpoints that may train on inputs: TODO

## Licences (verify each; do not trust this table blindly)

| Component | Role | Licence / terms | Checked on |
|---|---|---|---|
| Wan 2.2 TI2V-5B | video | Apache 2.0 (per the brief) | TODO |
| ACE-Step 1.5 | music | MIT code; outputs usable commercially (per the brief) | TODO |
| FLUX.1 schnell | keyframes | TODO: confirm on the model card | TODO |
| Gemini TTS | narration | Google API terms | TODO |
| FFmpeg | assembly | LGPL/GPL depending on build | TODO |
| This repository | code | TODO choose a licence | TODO |

## Labelling plan

- End card in every export: "Made with AI" (`pipeline/assemble.py`).
- Switch on the platform's AI-content disclosure when posting.
- Leave SynthID/C2PA metadata intact where the provider adds it; do not strip it.
- Style prompts describe qualities, not living artists.
