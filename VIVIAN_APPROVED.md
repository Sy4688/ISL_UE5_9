# Vivian's approved ISL signs and lesson defaults

Updated 30 December 2026 for the UE 5.9 project on Saran's PC. Use these decisions on every new lesson unless the user changes them. Earlier setup notes describe the original recordings. A raw FBX or the first A–Z render can lack the corrections below.

## Before baking or rendering

- Read this page, PIPELINE_UE5_9.md, and CLAUDE.md sections 2, 4, 5.2 and 8. Use the existing project, Main, Vivian and StudioCam. Confirm exclusive editor use and run one driver at a time. Use fresh take names, logs and output paths. Leave existing takes, frames and uncommitted work intact.
- Start from the lesson SRT. Dataset 06 is Video 7 and 01 is Video 2. The first line is the teacher's English and the second line is the ISL gloss Vivian signs and mouths. Check the lesson ID and source video. Match trainer clips by meaning and gloss order, never by folder order.
- Use the trainer FBXs in OneDrive/Desktop/MoCap Internship/NEW ALPHABETS for letters, including letters inside words. Verify mixamorig bones and actual rates. Preserve head motion with HEAD_KEEP = 0.4, standing height and neutral arms between signs. Use sign_clips with gap=1.0 and idle_weight=0.7 for standalone multi-sign studies. Preserve the lesson clock for lesson bakes.
- Use the approved Unreal references below after the base bake. Run the reusable pass before building the final sequence. Do not ask the user to restate these placements. If a reference is missing, identify the missing asset and recover it from the project or use the named study driver in a fresh take. Do not silently fall back to the uncorrected gesture.

## Alphabet contact checklist

| Letter | Required appearance |
| --- | --- |
| A | Both thumbs meet, hands level. Preserve the approved hand shapes. |
| I | Right index points at the eye from just below it, safely clear of the eyeball. Use the one-handed I_normal pose. I_fixed_ver2 was the wrong gesture. Keep the separate first-person pronoun sign. |
| M | Three fingertips meet the palm-side bases of the index–middle, middle–ring and ring–little gaps. |
| N | Two fingertips meet the palm-side bases of index–middle and middle–ring. The earlier centre-of-palm version was superseded. |
| P | Curved right hand meets the upright left index to close the P. Check both ends of the curve. |
| R | Opposite index rests on the open palm, above the wrist. |
| W | Thumbs touch in the middle, both index fingers raised to form W. |
| X | Index fingers cross visibly with one in front of the other. Preserve depth separation. |

Approved six-letter asset is /Game/Signs/AlphabetSix/A_AlphabetSix_SignsContact. Use the final Contact version. The earlier Study, Ready, Clear, Review and Polished takes were trials. N uses LetterNPalm / SignsGapReady. A uses the approved held pose on SevenApproved / SignsClearClear. Keep the other letters as approved. For the source animation of the six-letter study see Saved/Temp/NewVideo7Rendered_sixBake.py, sixStudy, sixFit, sixClear, sixMix, sixPolish and sixContact with the same prefix. I uses the AlphabetAZ I_normal hand in that study.

## Words and expression

| Gloss or context | Required appearance |
| --- | --- |
| HE, BOY, BROTHER | Index along the upper lip below the nose, like a moustache. Follow head movement. |
| SHE, GIRL, SISTER | Index at the side of the nose like a nosepin. |
| STUDENT | S followed by CHILDREN. Mouth the whole word naturally. |
| REMEMBER | Gentle pat on the top of the head. Never enter the forehead or skull. |
| CHAIR | Small sit-like dip, knees forward, hips about 5.5 cm back and 5.8 cm down. Plant both feet and return smoothly to standing. |
| CAT | Right fingertips stay beside the cheek for the whole formed word. Left arm down. No whisker sweeps or second hand. |
| WITH | Left hand cups the upright right hand at chest height. See [Approved WITH](#approved-with). |
| FRIEND | Both hands clasp at chest level like a handshake. Check contact beyond the tips. See [ISL reference](https://usesignify.org/signs/friend). |
| YOU’RE | Direct point only, calm forward gaze. Remove the follow-up sweep. Maintain natural blinks. |
| Board references | Point toward the teacher's side of the composite. Verify the pointing direction in the final layout. |

Preserve plurals and meaningful grammatical markers. For the combined HE'S and SHE'S keys use the corresponding approved facial gesture as in Video 7. Keep the full caption and mouth timing. When the schedule includes an explicit separate S, keep that cue too. Keep mouth movement on the signed gloss, using the teacher as reference for matching words. Do not use the unstable recorded FBX face. Use the studentMouth and classBake studies for STUDENT mouth timing.

## Approved WITH

Use the [Talking Hands demonstration](https://talkinghands.co.in/dictionary/with) and the approved Vivian take. At chest height, the left hand cups the front and sides of the upright right hand. Let the left hand travel around the right on approach and release. Keep the trainer finger shapes. Check the hold from StudioCam and inspect both transitions for penetration. FRIEND uses a separate clasp.

Use /Game/Signs/WithCup/A_WithCup_SignsCupB from 2.83 to 3.74 seconds for the formed pose. The local study started from A_With (With_mixamo.fbx). Saved/Temp/NewVideo7Rendered_withCup.py and NewVideo7Rendered_withCupB.py show the source window, wrist paths and elbow pass. These assets and temporary drivers are local. If the reference is absent, recover it before applying the correction. Use the gloss to identify WITH and preserve omissions where only the teacher says it.

For the approved Video 7 delivery, NewVideo7Rendered_withApply.py duplicated SevenAllSP SignsClear into SevenWithCup. NewVideo7Rendered_withFinalRender.py rendered [323, 377) at 30 fps with eight temporal samples. The 60 Hz blend and hold keys were 693, 704, 722 and 733. The delivered 85% version replaced only Vivian’s region at output frames 397 through 423. Keep the original captions, audio and full bubbles for S and P at all three SUBJECTIVE PRONOUN(S) cues. Recalculate all ranges for another lesson.

## Pacing and composition

Use Paul's side-by-side composition, teacher and board on the left and Vivian on the right. Keep the teacher and audio at original speed. Allow Vivian to lag slightly and recover during pauses. Preserve every board example, repetition, negation and teaching point. Trim only redundant explanatory filler when needed to improve comprehension. Keep both sides the same length. Spell a word fully the first two times and use its first letter on later occurrences. Letters can run faster than whole signs but each contact must read. White bubbles sit close above the head, display the whole word, linger about 0.8 seconds and dissolve over about 0.24 seconds. Avoid covering the face. English captions follow the teacher. Move the highlighted gloss, letter labels and bubbles with Vivian.

## Required post-bake pass for 60 Hz Vivian lessons

The helper is Content/Python/vivian_approved.py. It uses Paul's existing isl_signs and rokoko_take functions. It is an explicit call in the lesson driver. Running the old bare sign_clips or reusing an old sequence does not run this pass. Use it once on a fresh base lesson that has the finished gloss, timing, face, gaze and board work. Never apply CHAIR twice. Leave the original isl_signs.py edits in place.

1. Inventory the ordered schedule. Each entry has key, kind, t0 and t1. Set kind to letter only for fingerspelling. Preserve words, plurals, repetitions and order. The word i must stay distinct from letter I. Times are seconds on the raw animation. If and only if input times already exclude eight hair frames, add 8/30 to both once. For a 30 Hz alphabet study use the existing standalone driver instead.
2. Use the actual local project and 5.9 editor through MCP on Main. In a new logged driver use the following template, replacing the names with fresh ones and the paths with this lesson's own paths. The input below is a raw-clock JSON with a signs array. After writing the first pose pass, refine_contacts re-evaluates actual clavicle transforms and aligns both wrists to the approved references. The helper reads the approved local /Game/Signs assets. The .uasset files are not embedded in this Markdown or the Python file.

```python
from pathlib import Path
import json, unreal
import vivian_approved as approved

root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
temp = root / "Saved" / "Temp"
source = "/Game/Signs/MyBase/A_MyBase_Signs"
take = "MyNewApprovedLesson"
cues = json.loads((temp / "MyBase_bake_clock.json").read_text(encoding="utf-8-sig"))["signs"]
matches = [approved.lookup(c) for c in cues]
print("Review inventory", matches)
if any(k in approved.SOURCES or k == "chair" for k in matches):
    anim, spans = approved.apply(source, take, cues, temp / (take + "_spans.json"))
    report = approved.audit(anim, spans)
    print(report)
```

3. With no matches, retain the normal lesson bake. With matches, use the returned animation, or a checked corrected duplicate, to build the sequence with isl_signs.build_sign_sequence. The helper assumes the 60 Hz Vivian rig, neutral lead-in and the local reference library. It includes forward-gaze YOU’RE, head-relative face placements, student mouthing when the source contains matching facial curves, and planted-foot CHAIR. It does not choose gloss wording, time bubbles, add missing face curves or automate every clipping fix. Check that those steps were completed in the base bake and final compositor. For a partial revision, pass only as a set of lookup keys, for example only={"I","M","P","R","W","X"}. Default is all matches.
4. Check every flagged transition on the 60 Hz clock. Preserve fingers, use elbow swing for arm clipping, and correct wrist placement only as needed for sign contact or clearance. Never run a generic separation pass blindly over intentional contact. The rounded finger proxies can overestimate overlap. For P, compare fingertip surfaces and the relative pose against AlphabetSix Contact before accepting any warning. Inspect the held pose AND approach/release. Never accept visible penetration. Verify I is directed at the eye without touching it. Check A, M, N, P, R, W and X at full size. For adjacent replacements such as P followed by R, blend directly between corrected holds. Check each leg and foot for CHAIR and all YOU’RE eye directions. Keep neutral expressions, blinks and natural movement.
5. Render preview with two temporal samples. After approval render changed windows with eight. Do not press Play or Stop during MRQ. Verify the independent log ends in DONE and separately verify the render executor has finished. Use 1280×720, 30 fps. Skip the initial eight hair frames once. Preserve all frames and prior videos until deletion is approved. Check actual decoded duration, frame count, audio and side-by-side contact sheets.

## Partial renders and Video 7 recovery

- The latest delivery is Saved/MovieRenders/VIDEO_7_FINAL_WITH_85pct.mp4 at 30 fps with 11,224 frames. The earlier base was Saved/MovieRenders/VIDEO_7_FINAL_APPROVED.mp4. Original teacher speed and audio, 318 seconds, 9,540 encoded frames. The signed base is NewVideo7Rendered_pacedSigns.json with post-trim timestamps. Its existing VideoSevenPaced.ass and side-by-side layout remain in use.
- The base for this final letter pass is /Game/Signs/SevenLettersFinal/A_SevenLettersFinal_SignsClearClear. Its sequence is LS_SevenLettersFinal_Signs. The last three P holds use /Game/Signs/SevenPointContact/A_SevenPointContact_Signs, sequence LS_SevenPointContact_Signs. Use that take for the final hand targets, keeping the checked outgoing transitions as described below. Do not use the incomplete SevenAlphabetFinal duplicate from before the adjacent-letter fix.
- The last pass replaced 10 letter I, 3 P and 13 R occurrences. M, W and X were absent. Both first-person I signs stayed intact. The earlier approved layer already contains 11 N, 6 BOY, 4 GIRL, 2 CHAIR, 2 CAT, 2 FRIEND and 7 YOU’RE signs. Layered source PNGs are still required for patch encoding.
- In Saved/Temp, the NewVideo7Rendered_ drivers finalBakeB, finalFix, finalDetail, finalRender, pExact, pExactRender and deliveryEncode are the working examples. Copy them with new paths and names. Never run them unchanged for another lesson. In particular finalDetail contains two Video 7 frame indices, finalFix has a P contact review mask, and pacedBake has a lesson-specific filler list. Recalculate from the new schedule and measured frames. The final pass is a subset example only.
- Spans are [blend start, hold start, hold end, blend end, key] in raw 60 Hz keys. Convert to 30 fps before selecting image frames. The example warms each window from floor(start/2) minus 19 frames, ends at floor(end/2) plus 8, clamps to the take, and merges short gaps. MRQ custom start and end for this sequence are twice those 30 fps indices. Use the project texture streaming setting to stay within GPU memory. Keep the original frame numbering. Copy only the changed span with small boundary handles into the encode list. Do not include warm-up images or remove another eight frames per window.
- deliveryEncode resolves patches newest first, SevenPointContact for the P approach and hold only, SevenLettersFinal, SevenApproved, VideoSevenBoyGirlClear, then VideoSevenPaced. For another revision layer the new windows on top. For a different video build its own manifest and preserve its teacher audio, captions and clock. Compare audio packet hashes before and after patching and inspect representative frames. No git commit, push or cleanup without user authorization.


## Contact verification on the delivered P

The first transfer showed small offsets caused by the lesson clavicles. The second pass matched the approved positions of the right index and thumb relative to the left index within 0.001 cm across the three holds. The rounded proxy still reported up to 0.5 cm overlap in the check of the P take. The mesh-based estimate at the contacting index surfaces was about 0.05 cm clearance. Inspect the rendered contact rather than automatically separating the fingers. The last P exit in the second pass also had a warning at raw key 15216. The delivery encoder ends the overlay at the last formed key and uses the already checked SevenLettersFinal exit for every P. Preserve this layer order for subsequent partial updates. VIDEO_7_FINAL_ALPHABET.mp4 was an intermediate encode.
