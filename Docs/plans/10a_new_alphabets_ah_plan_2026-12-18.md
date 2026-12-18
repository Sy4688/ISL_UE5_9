# NEW ALPHABETS A–H as one video (2026-12-18)

Owner's request: Vivian signs the 8 trainer FBXs in `OneDrive\Desktop\MoCap Internship\NEW ALPHABETS\`
(A_mixamo … H_mixamo) in order, a 1 s gap between letters, one combined video, a caption with each letter.
Smooth, clear, easy to follow. Recipe: PIPELINE_UE5_9.md (sign_one_clip) + CLAUDE.md 5.2.

Output: `C:\Users\saran\OneDrive\Desktop\MoCap Internship\NEW_ALPHABETS_A-H_Vivian_render.mp4` (1280x720, 30 fps).

## Approach
One bake, one sequence, one render (not 8 videos joined): continuous motion, one hair simulation, no cuts.
Timeline: neutral ONE_START 1.5 s -> for each letter: blend in ONE_IN 0.9 -> formed sign at recorded speed ->
hold ONE_HOLD 0.6 -> blend out ONE_OUT 0.9 -> neutral GAP 1.0 s (last letter: ONE_END 1.5 s).
"1 s gap" = 1 s in the full neutral stance (arms down) between one letter's blend-out and the next blend-in.

## Steps
1. Code (Content/Python/isl_signs.py, uncommitted until owner approves):
   - `import_one(take, fbx, folder=None)`: optional target folder.
   - `sign_clips(take, items, gap=1.0)`: items = [(label, fbx)]; import each letter as `NewAlpha<L>` into
     /Game/Signs/NewAlphabets/, formed_window each, multi-segment bake (steady_height, HEAD_KEEP 0.4),
     clipping fix, neutral stance in every neutral stretch, LS_NewAlphabets_Signs. Returns per-letter caption times.
     sign_one_clip unchanged.
2. Driver Saved/Temp/newalphabets_bake.py -> log newalphabets_bake_log.txt. Check per letter: fps, formed window.
3. Clipping report: hands 0% > 1 cm, wrists moved <= ~1 cm, elbow swing.
4. Preview render (2 samples) -> contact sheets: height constant, neutral stance in gaps, no punch, head natural,
   framing same as A render. Look at every letter.
5. Final render 8 samples; encode from frame 8 with drawtext captions (big letter left of Vivian, fade 0.25 s,
   shown from blend-in start to blend-out end, times shifted by the 8 trimmed frames).
6. ffprobe 1280x720 30/1; final contact sheet; report. Ask before deleting PNGs / committing.

## Results
- Step 1 done. Also: `_neutral_stance(..., idle=)` (per-arm stretches with an optional max weight) and
  `sign_clips(idle_weight=, reimport=)`.
- Step 2: all 8 FBXs 30 fps; bake 1452 keys / 48.37 s, 17 segments. Formed windows (bake s): A 2.40-5.20,
  B 8.00-11.40, C 14.20-17.20, D 20.00-23.03, E 25.83-28.87, F 31.67-35.17, G 37.97-40.40, H 43.20-45.97.
  C is one-handed (right); all others both hands. H's clip ends before the hands come down (bake handles it).
- Step 3: hands >1 cm inside: 0% both. Wrist pushes: right max 1.5 cm; left max 4.7 cm, mostly in blend-outs
  (H 9.4 cm while the hand crosses her body on the way down; H formed 3.2 cm, B 1.3, G 1.1, others 0).
  C's idle left arm was re-posed by the rest pass (16.8 cm, allowed: resting hand).
- Step 4 preview 1: C's idle left arm swung out (boxer look). Full neutral stance for it put the hand 6.3 cm
  into her hip (her torso leans in C). idle_weight sweep: 0.3/0.5/0.7 hand 0%, 0.85 2.7 cm, 1.0 6.3 cm.
  Chose 0.7. Preview 2: C arm hangs close and relaxed; all letters pass (height, neutral gaps, head, no punch).
- Known glitch: build_sign_sequence on an existing LS fails every other run ("Cannot find the requested movie
  scene binding" in b.remove()); rerun works. Not fixed (pre-existing).
