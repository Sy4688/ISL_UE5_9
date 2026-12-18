# Alphabet videos: several trainer FBXs in one take (2026-12-18)

Drivers and encoders used to make two videos on Saranya's PC (UE 5.9):

- **A–H** (`NewAlphabets`): `MoCap Internship\NEW_ALPHABETS` FBXs. Plan: `Docs/plans/10a_new_alphabets_ah_plan_2026-12-18.md`.
- **A–Z, 35 FBXs incl. variants** (`AlphabetAZ`): Rokoko Studio exports. Plan: `Docs/plans/10_alphabet_az_plan_2026-12-18.md`.
  Output `ALPHABET_A-Z_Vivian_render.mp4` (193.5 s, 1280x720, 30 fps) was rendered at 2 temporal samples from the
  bake after the first hand-overlap round (hands 0% inside the body; hand-through-hand 1.9% of frames > 0.3 cm,
  deepest 0.9 cm).

The pipeline code is in `Content/Python/isl_signs.py`:

- `sign_clips(take, items, gap=1.0, idle_weight=0.7, ...)`: each FBX imported as `<take><label>` into
  `/Game/Signs/<take>/`, signed one after another like `sign_one_clip` (neutral -> blend in 0.9 s -> formed sign at
  recorded speed -> hold 0.6 s -> blend out 0.9 s), `gap` s of neutral stance between signs, one bake, clipping fix,
  neutral stance in every gap, `LS_<take>_Signs`. Returns per-sign times for captions.
- `idle_weight`: in a one-handed sign the unused arm goes this far towards the neutral stance (1.0 put C's idle hand
  6.3 cm into her hip because her torso leans; 0.7 is clear; the rest pass alone swung it out like a boxer).
- `hand_overlap(anim, fix=True, signs=None)`: one hand passing through the other (finger/palm capsules), fixed by
  moving the wrists apart; `OVERLAP_ROUNDS` rounds at most. One round over 35 letters takes ~9-10 min.
- `_neutral_stance(..., idle=)`: per-arm neutral stretches with an optional weight.

## Running them

These scripts were run from `Saved/Temp/` (they read and write their logs and JSON next to themselves or in
`Saved/Temp`). Copy them there and edit the paths at the top (FBX folder, ffmpeg, output MP4) for your PC.

| Script | Where | What |
|---|---|---|
| `newalphabets_bake.py` | editor (MCP `execute_python`: `exec(open(r'<path>').read())`) | A–H bake -> `newalphabets_bake_log.txt`, `newalphabets_signs.json`. Optional globals `IDLE_W`, `REIMPORT` |
| `alphabetaz_bake.py` | editor | A–Z bake (all FBXs in the folder, variants after each letter) |
| `alphabetaz_rounds.py` | editor | extra hand-overlap rounds on the saved A–Z bake |
| `alphabetaz_head.py` | editor | head position per frame through StudioCam -> `alphabetaz_head.json` (for the speech bubble) |
| render | editor | `isl_signs.render_many(['<take>'], temporal_samples=8)` (2 for a preview) |
| `alphabet_encode.py` | plain Python | `python -I alphabet_encode.py <signs.json> <png dir> <out.mp4> [trim=8]`: big letter caption left of Vivian, variant name underneath |
| `newalphabets_encode.py` | plain Python | first A–H version of the encoder (letters only) |
| `alphabetaz_compose.py` | plain Python + Pillow | alternative: speech bubble above her head (needs `alphabetaz_head.json`) |

Every bake, render and long hand-overlap round blocks the editor until it finishes (Unreal's Python can't be
interrupted): run one job at a time and don't drive the editor from two sessions at once.
