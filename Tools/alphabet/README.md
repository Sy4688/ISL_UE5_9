# Alphabet videos: several trainer FBXs in one take, with letter captions (2026-12-18)

Pipeline code in `Content/Python/isl_signs.py`:

- `sign_clips(take, items, gap=1.0, idle_weight=0.7, reimport=True)`: each FBX in `items` ([(label, path)], signing
  order) is imported as `<take><label>` into `/Game/Signs/<take>/` and signed one after another, like `sign_one_clip`:
  neutral stance -> blend in 0.9 s -> formed sign at recorded speed -> hold 0.6 s -> blend out 0.9 s -> `gap` s of
  neutral stance (arms down) -> next sign. One bake (steady height, HEAD_KEEP 0.4), clipping fix, neutral stance
  in every gap, `LS_<take>_Signs`. Returns per-sign times for the captions.
- `idle_weight`: in a one-handed sign (C, I, O ...) the unused arm goes this far towards the neutral stance. Without
  it the clipping fix's rest pass swings that arm out (the "boxer" look); 1.0 put C's idle hand 6.3 cm into her hip
  because her torso leans in C; 0.7 keeps it clear (hands 0% > 1 cm inside the body).
- `import_one(..., folder=)` and `_neutral_stance(..., idle=)` support the above.

## Scripts

Run from `Saved/Temp/` (they write logs and JSON there); edit the paths at the top for your PC.

| Script | Where | What |
|---|---|---|
| `newalphabets_bake.py` | editor (MCP `execute_python`: `exec(open(r'<path>').read())`) | A–H bake -> `newalphabets_bake_log.txt`, `newalphabets_signs.json`. Optional globals `IDLE_W` (default 1.0; use 0.7), `REIMPORT` |
| render | editor | `isl_signs.render_many(['<take>'], temporal_samples=8)` (2 for a quick preview, ~1/4 of the time) |
| `alphabet_encode.py` | plain Python | `python -I alphabet_encode.py <signs.json> <png dir> <out.mp4> [trim=8]`: 1280x720 30 fps MP4, big letter caption left of Vivian (variant name underneath for labels like `I_rokoko`), fading in as she starts the sign and out when she is back in the neutral stance |
| `newalphabets_encode.py` | plain Python | first A–H version of the encoder (letters only) |

The A–H job is written up in `Docs/plans/10a_new_alphabets_ah_plan_2026-12-18.md`. The 35-letter A–Z video
(`ALPHABET_A-Z_Vivian_render.mp4`, 2 temporal samples) was encoded with `alphabet_encode.py`; its bake was made by a
separate session's driver on top of `sign_clips` and is not part of this branch.

Every bake and render blocks the editor until it finishes (Unreal's Python can't be interrupted): run one job at a
time and don't drive the editor from two sessions at once.
