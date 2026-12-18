# 10 · Alphabet A–Z video: 1 s gaps, speech bubble, no finger overlap (2026-12-18)

**Owner request (Saranya, 2026-12-18):** render the trainer FBXs in
`C:\Users\saran\AppData\LocalLow\Rokoko Electronics\Rokoko Studio\Exports` (configured as `trainer_fbx_dir` in
`Config/SignSaathiPaths.local.json`) with a one-second gap between letters; a speech bubble floating above Vivian's
head says which letter she is signing; smooth and clear; fingers must not overlap.

**Builds on** `Saved/Temp/newalphabets_plan_2026-12-18.md` (A–H done today: `isl_signs.sign_clips`, gap 1.0 s,
idle arm weight 0.7, hands 0% > 1 cm inside the body, captions by `Saved/Temp/newalphabets_encode.py`).
Leave `/Game/Signs/NewAlphabets` untouched. New take: **`AlphabetAZ`** -> `/Game/Signs/AlphabetAZ/`.

## Inputs
35 Mixamo FBXs (30 fps expected; check each). One clip per letter is needed; letters with variants:

| Letter | Files | Choice |
|---|---|---|
| I | `I_normal`, `I_rokoko` | **owner to choose** |
| K | `K_normal`, `K_rokoko` | **owner to choose** |
| N | `N`, `N_modified` | **owner to choose** |
| P | `P_normal`, `P_rokoko` | **owner to choose** |
| T | `T_normal`, `T_rokoko` | **owner to choose** |
| W | `W_another`, `W_normal`, `W_rokoko` | **owner to choose** |
| Z | `Z`, `Z_another_normal`, `Z_another_rokoko` | **owner to choose** |

Never run `import_all()` / `import_clips(list_fbx())` on this folder: it would overwrite the shared letter clips in
`/Game/Signs/Clips` (tracked, lockable). Import only through `sign_clips` (own folder).

## Timeline (same as A–H unless the owner changes it)
neutral 1.5 s -> per letter: blend in 0.9 s -> formed sign at recorded speed -> hold 0.6 s -> blend out 0.9 s ->
**1.0 s in the neutral stance (arms down)** -> next letter; 1.5 s neutral at the end. Expected length ~2.5 min.
No speed-up, no dropped letters.

## Steps and checks
1. **Pull first** (owner runs `Saved/Setup/Pull-Main-And-Build_2026-12-18.ps1` with the editor closed); reopen
   editor. `sign_clips` survives the pull (local edit, merge checked clean).
2. **Bake** `isl_signs.sign_clips('AlphabetAZ', items, gap=1.0, idle_weight=0.7)` from a driver
   `Saved/Temp/alphabetaz_bake.py` (copy of `newalphabets_bake.py`), log to `alphabetaz_bake_log.txt`, letter times to
   `alphabetaz_signs.json`. Check per letter: fps, formed window, one- or two-handed. Memory: one 26-letter bake;
   restart the editor before the render if it grows past ~20 GB.
3. **Body clipping report** (rule 1): per hand and arm >1 cm / >3 cm / deepest; wrist movement in signing frames;
   two-handed letters keep their shape. Target: hands 0%.
4. **Finger overlap — measure first (new tool, `isl_signs.finger_overlap(anim)`).** Capsules per finger phalanx
   (radius from Vivian's hand mesh), palm as a box; depth of every capsule pair: fingers of one hand against each
   other, and against the other hand's fingers and palm. Touching (≤ 0.3 cm) is a contact, not an overlap: ISL
   two-handed letters touch on purpose and keep those contacts. Report per letter: worst depth, frames > 0.3 cm,
   and whether the trainer's source clip already overlaps (glove capture) or the retarget made it (Vivian's hands
   are smaller, `hand_ratio` 0.875). Contact sheet of each formed letter, close-up of the hands.
5. **Finger overlap — fix (only after the owner sees step 4).** Smallest change that separates the capsules:
   first move the two hands apart along their contact normal (like `fix_hand_contacts`, wrists only, shape kept);
   if fingers of one hand still pass through each other, adjust spread/curl at the knuckle joints by the least
   angle, eased over 0.1 s, never more than ~10° per joint. Report every changed joint and angle per letter.
   Two-handed letters: contacts stay within 0.5 cm of the source's. Owner approves handshape changes.
6. **Preview render** (2 temporal samples, 720p30) -> contact sheets of every letter's formed frame; check height,
   neutral gaps, head, smooth blends, hands.
7. **Final render** 8 temporal samples, 1280×720, 30 fps (`rokoko_take.render(sequence=..., name=...)`).
8. **Speech bubble (composited after rendering, plain Python + Pillow, `Saved/Temp/alphabetaz_encode.py`).**
   White rounded bubble with a soft shadow and a tail pointing down at her head, dark bold letter (Segoe UI Bold,
   ~110 px). Position: above her head, from the head bone projected through StudioCam per frame and smoothed (she
   stays steady, so it barely moves) plus a gentle 4 px float. Appears with fade + small scale-up (0.25 s) as she
   starts blending into the letter, stays through the hold, fades out when she is back in the neutral stance, so
   the bubble is empty during each 1 s gap. Encode H.264 CRF 16, 1280×720, 30 fps, trim hair-settle frames.
9. ffprobe 1280×720 30/1, final contact sheet, report. Output:
   `C:\Users\saran\OneDrive\Desktop\MoCap Internship\ALPHABET_A-Z_Vivian_render.mp4`.
   Ask before deleting PNG frames or committing anything.

## Open questions for the owner
1. Which variant for I, K, N, P, T, W, Z (or render every variant one after another, labelled)?
2. Gap = 1 s with arms down in the neutral stance (as A–H), or 1 s with hands held up in signing space?
3. Finger fix: OK to change finger joints slightly where the measure shows overlap (step 5), after seeing step 4?

## Results
(fill in as steps complete)
