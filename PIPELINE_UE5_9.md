# SignSaathi on Unreal Engine 5.9: one-FBX sign render pipeline (for Claude)

> **Approved WITH** — Use the [cupped-hand reference and contact checks](VIVIAN_APPROVED.md#approved-with) whenever WITH is signed. The lesson timing and patch coordinates are specific to Video 7.

> **Video 7 (Vivian)** - Follow the [approved lesson workflow](Docs/plans/video7_vivian.md) for the gloss clock, new alphabet, A and HE/SHE contacts, [REMEMBER and partial renders](Docs/plans/video7_vivian.md#approved-remember-correction-and-selective-rendering), mouth cues, board, bubbles, preview and final render. Apply these exceptions only to this lesson.

> **To the Claude reading this.** This file was written on 2026-12-17 from the session that rendered the letter **A**
> (`A_mixamo.fbx` → `A_mixamo_Vivian_render.mp4`) on **UE 5.9** on 2026-12-15. It tells you how to set up the same
> pipeline and run it for any new trainer FBX. It is a companion to Paul's handover, **`CLAUDE.md`** (in this same
> folder), not a replacement: `CLAUDE.md` explains the whole project, the scene, every fix and the lesson pipelines.
> This file covers **what is different on 5.9** and the **exact recipe** that produced the accepted A video.
>
> Do this:
> 1. Read `CLAUDE.md` sections 2 (working rules), 4 (fixes), 5.2 (word-clip pipeline) and 8 (gotchas). They still apply.
> 2. Create memory files for the working rules in section 1 below if they are not already in memory.
> 3. Work through section 2 (setup checks) with the user, then section 3 (the recipe) for their FBX.
> 4. Report what passed, what you fixed and what is missing. Ask before anything hard to undo.

---

## Contents

1. Owner and working rules
2. Setup on 5.9 (checklist)
3. The recipe: one trainer FBX → finished 720p30 video
4. What is different on 5.9 (and the fixes already in the code)
5. Checks before the final render
6. Mistakes made on the first A attempt (don't repeat them)
7. Files and folders
- Appendix A: `mcp.py` (drive the editor's Python from the shell)
- Appendix B: driver template `Saved/Temp/<take>_bake.py`
- Appendix C: ffmpeg commands (preview sheets, final encode)

---

## 1. Owner and working rules

**Owner: Saranya** (took over from Paul on 2026-12-01). She is new to Unreal: pick the Unreal approach yourself and
explain it in plain terms. She asked for careful, good-quality work.

Rules (all from `CLAUDE.md` section 2 plus her own decisions; make each a memory file):

1. **Hands first.** Hands and fingers must never be inside her body (neck included). Reduce arm clipping with the
   **elbow swing only**, never by moving the hands. Report clipping per hand and per arm and how far the wrists moved in
   signing frames.
2. **Every video export is 1280×720 at 30 fps.** Renders, ffmpeg encodes, screen captures. Don't offer 1080p or 60 fps.
3. **Neutral stance** (Saranya, 2026-12-05). When Vivian is not signing (start, pauses, end) she stands in the neutral
   pose (arms straight down, hands by her thighs) and blends directly into and out of the formed sign. Do **not** play
   the clip's own lift and drop: it looked "like she's gonna throw a punch".
4. **One constant height and smooth motion** (Saranya, 2026-12-06 and 2026-12-15). Bake with `steady_height=True`;
   keep `HEAD_KEEP = 0.4` of the head movement (0 made her look stiff).
5. **Work in `C:\Users\saran\Unreal Projects\ISL_UE5_9`.** Never in a `… 5.9` copy made by the launcher (see 4.1).
6. **Plan big jobs to a file first** (`Docs/plans/<job>_plan_<date>.md`, tracked in git), then execute. Review at checkpoints.
7. **Ask before every git commit and push.** Commit only files you changed (Unreal edits `.vsconfig` by itself; leave it).
8. Sign gloss literally (only matters for lessons, see `CLAUDE.md` 2.3).

---

## 2. Setup on 5.9 (checklist)

| # | Check | Expected |
|---|---|---|
| 1 | Engine | **UE 5.9.0** at `C:\Program Files\Epic Games\UE_5.9` |
| 2 | Project folder | `C:\Users\saran\Unreal Projects\ISL_UE5_9` (the `.uproject` is still named **`ISL_UE5_7.uproject`**; the C++ module is still `ISL_UE5_7`; don't rename them) |
| 3 | `ISL_UE5_7.uproject` | `"EngineAssociation": "5.9"`. If it holds a GUID, the launcher offers **"Open a Copy"** and makes a second folder. Set it to `"5.9"` instead |
| 4 | Git | branch `ue5-9-upgrade`; remote `ue59` = `github.com/Sy4688/ISL_UE5_9` (`main` there = this branch). Also `mine` = Sy4688/ISL_UE5_7, `origin` = Paul's PaulAndrew7/ISL_UE5_7. Latest 5.9 commit: `906d3ed` "Make the word-clip pipeline work on UE 5.9; add sign_one_clip" |
| 5 | Build settings | both `Source/*.Target.cs` use `BuildSettingsVersion.V8` and `EngineIncludeOrderVersion.Unreal5_9` |
| 6 | EngineWire | **disabled** (`Plugins/EngineWire/EngineWire.uplugin.disabled`): it doesn't compile on 5.9. Use the engine's built-in MCP |
| 7 | Python packages | numpy and scipy are in `Intermediate/PipInstall` (installed on first open). Don't add sys.path hacks |
| 8 | `Config/SignSaathiPaths.json` + `.local.json` | shared: `dataset` = `Dataset`. Your PC's `ffmpeg` (ffprobe next to it) goes in `Config/SignSaathiPaths.local.json` (ignored by git; `Tools/Setup-Clone.ps1` writes it). Saranya's: `C:/Users/saran/AppData/Local/Microsoft/WinGet/Links/ffmpeg.exe` |
| 9 | Level | **Main** must be the open level (Vivian, StudioCam, studio lights). `build_sign_sequence` fails without it |
| 10 | MCP | see 2.1 |

### 2.1 The built-in Unreal MCP (5.9)

- In the editor: **Edit → Editor Preferences → Model Context Protocol → Start Server** (tick **Auto Start Server**).
  Server: `http://127.0.0.1:8000/mcp`. `.mcp.json` in the project root names it `unreal-mcp`.
- It has 4 top-level tools: `list_toolsets`, `describe_toolsets`, `describe_tools`, `call_tool`. The Python runner is:
  - `toolset_name`: `editor_toolset.toolsets.python_scripting.PythonScriptingTools`
  - `tool_name`: `execute_python`
  - `arguments`: `{"script": {"content": "<python source>", "language": "Python"}}`
  - The value of the script's **last expression** is returned (end scripts with e.g. `'started'`).
- If your Claude Code session doesn't have the MCP tools loaded (started before the editor, or the editor restarted),
  use **`mcp.py` (Appendix A)** from the shell. It opens its own session each call, so it survives editor restarts:
  `python -I mcp.py execute_python '{}' script.py`
- `describe_tools` first if anything fails: the EngineWire tool names in older notes (`system_control.execute_python`
  etc.) do not exist on 5.9.
- Calls over ~60 s can lose their output. Long jobs write their own log file (the driver in Appendix B does).

---

## 3. The recipe: one trainer FBX → finished 720p30 video

This is what produced `C:\Users\saran\OneDrive\Desktop\MoCap Internship\A_mixamo_Vivian_render.mp4`
(take name `MocapA`). Replace `MocapA` / the FBX path with yours. Take names: letters and digits, CamelCase.

### Step 0. Plan file

Write `Docs/plans/<take>_plan_<date>.md` (goal, input, output, steps, checks). Tick steps off with results as you go.

### Step 1. Inspect the FBX

- Must be a **trainer clip with a Mixamo skeleton** (`mixamorig:*` bones), fingers + 52 ARKit face curves, as exported
  from Rokoko. (Full Rokoko takes on the UE5-mannequin skeleton use `rokoko_take.run`, not this recipe; not yet
  verified on 5.9.)
- Note its **frame rate**. New FBXs from the internship folder can be **30 fps** (`A_mixamo.fbx`: 207 keys / 6.87 s;
  `All_mixamo.fbx` 30 fps) while the 300 dictionary clips and `Balance_*_mixamo.fbx` are 60 fps. The code now handles
  either, but check the log line `... keys at N fps` matches.

### Step 2. Open the right project

Open `ISL_UE5_9/ISL_UE5_7.uproject` in UE 5.9 (never "Open a Copy"). Wait for shaders, open level **Main**,
make sure the MCP server is running. If another editor (e.g. a copy) is open with unsaved packages, ask the user
before closing it.

### Step 3. Bake: `isl_signs.sign_one_clip(take, fbx)`

Save the driver (Appendix B) as `Saved/Temp/<take>_bake.py`, then run through the MCP:

```python
exec(open(r'C:/Users/saran/Unreal Projects/ISL_UE5_9/Saved/Temp/mocapA_bake.py', encoding='utf-8').read())
'started'
```

It takes ~15 s for a short clip. Output goes to `Saved/Temp/<take>_bake_log.txt`. What `sign_one_clip` does
(code: `Content/Python/isl_signs.py`, "One new trainer recording as its own short video"):

1. **`import_one`**: legacy FBX import onto `SK_Trainer`'s skeleton → `/Game/Signs/Source/A_<take>_Src`; retarget
   with **`RTG_Trainer_to_Vivian` (FK only)** via `rt.duplicate_and_retarget` → `/Game/Signs/<take>/A_<take>`;
   **`fix_clip_root`** (legs/pelvis to the rest pose, spine/neck/head one constant correction, yaw to camera);
   **`fix_hand_contacts`** (two-handed contacts). `/Game/Signs/Clips` and `sign_index.json` are **not** touched.
2. **`analyse`** → marks `m0, s0, c0, c1, d0, s1, m1` (seconds), fps, hands (`l`, `r`, `lr`).
3. **`formed_window`** → the clip seconds where the sign is formed (every signing wrist within `ONE_NEAR` 8 cm of
   its highest point inside signing space). For A: 2.17–5.47 s. Pass `window=(a, b)` to override.
4. **`bake(..., steady_height=True)`** → `/Game/Signs/<take>/A_<take>_Signs` at the **clip's own frame rate**:
   neutral stance `ONE_START` 1.5 s → blend in `ONE_IN` 0.9 s → sign at recorded speed → hold `ONE_HOLD` 0.6 s →
   blend out `ONE_OUT` 0.9 s → neutral `ONE_END` 1.5 s. Quintic crossfades, `HEAD_KEEP` 0.4, face clean-up
   (gaze recentred, blinks closed **and symmetric**, brows neutral, jaw ×2).
5. **Clipping fix** (`rt._fix`: rest, hand and elbow passes against the 1 cm body SDF incl. neck skin) + report.
6. **`_neutral_stance`**: in the neutral stretches the arms ease (`NEUTRAL_EASE` 0.6 s) back to the untouched
   `A_ISL_Rest` pose (the rest pass swings hanging arms out 16–18°, the "boxer" look). Then `rt.measure_clipping`.
7. **`build_sign_sequence`** → `/Game/Signs/<take>/LS_<take>_Signs` (Body plays the bake, StudioCam camera cut,
   restore state, 60 fps display rate, no audio for a single clip).

Expected log for A (compare yours):

```
/Game/Signs/MocapA/A_MocapA_Signs: 262 keys at 30 fps, 342 bones, 54 curves, 3 segments
hand before/after: >1 cm 0.0% both hands; wrists moved in signing frames max 0.7 cm
elbow swing p95 left 25, right 35 deg; upper arm (elbow half) >1 cm 42%, deepest 2.4 cm (rest pose, accepted)
/Game/Signs/MocapA/LS_MocapA_Signs: 8.7 s
window 2.17-5.47 s, length 8.70 s ... DONE 12 s
```

If the log ends in `FAILED`, read the traceback in the log; don't rerun blindly. A `RuntimeError` about key count means
the frame-rate issue in 4.3 came back.

### Step 4. Preview render (2 samples) and check

```python
import isl_signs
isl_signs.render_many(['MocapA'], temporal_samples=2)
'queued'
```

- Movie Render Queue with the PIE executor, 1280×720, 30 fps, PNG frames into
  `Saved/MovieRenders/<take>_signs/<take>_signs_0000.png …` (numbering starts at 0000).
  Warm-up: 60 engine + 30 render frames.
- The call returns at once; the render runs in the editor. **Don't press Play or Stop** while it runs (that cancels it).
- Wait for it: each finished job adds a line `MoviePipelineLinearExecutorBase finished` to
  `Saved/Logs/ISL_UE5_7.log`. Count the lines before starting and wait for one more (background shell loop, see
  Appendix C), then count the PNGs (A: 261).
- Make contact sheets (Appendix C) and do the checks in section 5. Compare against the older accepted renders
  (`ISL_UE5_7/Saved/MovieRenders/Alphabet_sync_signs`, `LessonClip1_signs`): same framing, same standing height.
  `Video2_sync_signs` shows her **lower**: it predates `steady_height`, so don't treat its height as the target.

### Step 5. Final render (8 samples)

Delete the preview PNGs first (MRQ overwrites by name, but leftovers from a longer run would be encoded), then:

```python
import isl_signs
isl_signs.render_many(['MocapA'], temporal_samples=8)
'queued'
```

8 temporal samples are what made the face and hair clear (2 samples looked soft and noisy).

### Step 6. Encode (trim the first 8 frames)

The first ~8 frames show the hair groom simulation settling. Start the encode at frame 8:

```bash
FF=/c/Users/saran/AppData/Local/Microsoft/WinGet/Links/ffmpeg.exe
D="/c/Users/saran/Unreal Projects/ISL_UE5_9/Saved/MovieRenders/MocapA_signs"
O="/c/Users/saran/OneDrive/Desktop/MoCap Internship/A_mixamo_Vivian_render.mp4"
"$FF" -v error -y -framerate 30 -start_number 8 -i "$D/MocapA_signs_%04d.png" \
  -vf "scale=1280:720" -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p -r 30 -an "$O"
```

Verify with ffprobe: 1280×720, `30/1`, frame count = PNGs − 8 (A: 253 frames, 8.43 s). Make a final contact sheet
and look at it before telling the user it's done.

### Step 7. Clean up and report

- Ask, then delete the PNG frames (`Saved/MovieRenders/<take>_signs/*.png`) and scratch videos/images. Keep the
  final MP4 and the assets in `/Game/Signs/<take>/`.
- Report: output path, length/frames/size, formed window, clipping per hand and arm, wrist movement, elbow swing.
- Update the plan file with DONE + results. Ask before committing any code change.

---

## 4. What is different on 5.9 (fixes already in the code, commit `906d3ed`)

### 4.1 "Open a Copy" / two project folders
The project's `.uproject` had an engine GUID 5.9 didn't know, so the launcher offered **Open a Copy** and created
`ISL_UE5_9 5.9` (29 GB). Work in that copy went to waste and was deleted. Fix: `"EngineAssociation": "5.9"`.
If you ever see a `… 5.9` folder, stop and ask the user.

### 4.2 `IKRetargetBatchOperation.duplicate_and_retarget` gained `target_path`
5.9 inserted a `target_path` parameter, so Paul's positional call passed `False` as a path and failed with a
`TypeError`. Use the wrapper **`rokoko_take.duplicate_and_retarget(assets, source_mesh, target_mesh, rtg, search)`**
(keyword arguments; falls back to the 5.7 signature). Never call the engine function positionally.

### 4.3 Bake frame rate
`bake()` duplicates a template clip and rewrites it. On 5.9 the duplicate **keeps the template's own frame rate**
whatever `set_frame_rate` asks. A 60 fps bake of the 30 fps A clip came out **twice as long** (slow motion).
Now `bake(fps=None)` uses the template's rate and **raises** if the key count is wrong. Don't pass `fps=60` for a
30 fps source.

### 4.4 Symmetric blinks
The trainer's phone face capture closed the eyes unevenly, which read as a wink. The bake now uses the smaller of
the two blink curves for both eyes.

### 4.5 MCP
EngineWire is gone; the engine's own MCP (2.1) runs Python with `execute_python` and `script={content, language}`.

### 4.6 Still not verified on 5.9
`rokoko_take` full takes, lesson-length bakes (`sign_lesson`, `sync_*` scripts), Rokoko and MetaHuman plugin
versions, the packaged demo (`Tools/PackageDemo.ps1`), the live Pixel Streaming path. Test before relying on them.
Notes in `CLAUDE.md` that say "5.7" describe Paul's 5.7.4.

---

## 5. Checks before the final render

| Check | How | Pass |
|---|---|---|
| Frame rate | log `keys at N fps` vs FBX rate; asset length vs `length` in the log | equal |
| Hands inside body | clipping report, "hand after" | 0% > 1 cm, both hands |
| Wrists moved by the fix | "wrist moved in signing frames" | max ≤ ~1 cm |
| Arms | "arm after", elbow swing p95 | small; upper-arm residual at rest is acceptable |
| Two-handed shape | "two-handed frames" line | contacts kept |
| Height | contact sheet: head and pelvis level across all frames | one height |
| Neutral stance | first/last second of the sheet | arms straight down, hands by thighs, no outward swing |
| Smoothness | sheet every 15 frames through the sign | no jumps, no punch-like lift |
| Head | sheet | moves a little (HEAD_KEEP 0.4), not frozen, not staring down |
| Framing | sheet next to Alphabet_sync / LessonClip1 frame | same crop and size |

---

## 6. Mistakes made on the first A attempt (don't repeat them)

1. **Worked in the launcher's copy** (`ISL_UE5_9 5.9`) instead of `ISL_UE5_9`. → 4.1.
2. **Rendered the raw retargeted clip** (`A_MocapA`) with `build_sign_sequence` directly, skipping the bake and the
   clipping fix. Result: hand through her body, her own lift/drop "punch", stiff head. Always go through
   `sign_one_clip` (bake + clipping fix + neutral stance).
3. **Baked at 60 fps** a 30 fps clip → 2× slow. → 4.3.
4. **`HEAD_KEEP` 0** → head frozen, looked stiff. Keep 0.4.
5. **Final render with 2 temporal samples** → soft, unclear face. Final = 8.
6. **Kept the first frames** → hair visibly settling. Trim 8 frames.
7. Compared height against `Video2_sync_signs`, which predates `steady_height`. Compare with Alphabet/LessonClip renders.

---

## 7. Files and folders

| Path | What |
|---|---|
| `CLAUDE.md` | Paul's full handover (project, scene values, fixes, lesson pipelines, Appendix A scene verifier) |
| `CLAUDE_paul_history.md` | Paul's day-by-day log |
| `PIPELINE_UE5_9.md` | this file |
| `Content/Python/isl_signs.py` | word-clip pipeline; `sign_one_clip`, `import_one`, `formed_window`, `bake`, `render_many`, `build_sign_sequence` |
| `Content/Python/rokoko_take.py` | clipping fix (`_fix`, `_report`, `measure_clipping`), `duplicate_and_retarget` wrapper, full-take pipeline |
| `Content/Python/signsaathi_paths.py` + `Config/SignSaathiPaths.json` | machine-specific paths |
| `Saved/Temp/mocapA_plan_2026-12-15.md` | the A job's plan with results |
| `Saved/Temp/mocapA_bake.py`, `mocapA_bake_log.txt` | the A driver and its log |
| `Saved/MovieRenders/<take>_signs/` | MRQ PNG frames (delete after encoding) |
| `Saved/Logs/ISL_UE5_7.log` | editor log (render-finished lines) |
| `/Game/Signs/Source/A_<take>_Src` | raw imported FBX |
| `/Game/Signs/<take>/A_<take>` | retargeted + calibrated clip |
| `/Game/Signs/<take>/A_<take>_Signs`, `LS_<take>_Signs` | the bake and its sequence |
| `/Game/Signs/Rig/RTG_Trainer_to_Vivian` | FK-only retargeter (Mixamo trainer → Vivian) |
| `/Game/Signs/A_ISL_Rest` | neutral stance / rest pose |
| `C:\Users\saran\OneDrive\Desktop\MoCap Internship\` | input FBXs (`A_mixamo.fbx`, `All_mixamo.fbx`, `Balance_1/2_mixamo.fbx`) and the output MP4s |

---

## Appendix A: `mcp.py`

Save anywhere outside the project (the scratchpad is fine). Usage:
`python -I mcp.py execute_python '{}' path/to/script.py` (prints the script's last expression or the error).

```python
import sys, json, urllib.request
U = 'http://127.0.0.1:8000/mcp'

def post(body, sid=None):
    h = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'}
    if sid:
        h['Mcp-Session-Id'] = sid
    r = urllib.request.urlopen(urllib.request.Request(U, json.dumps(body).encode(), h), timeout=600)
    return r.headers.get('Mcp-Session-Id'), r.read().decode()

sid, _ = post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
               "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "cli", "version": "1"}}})
post({"jsonrpc": "2.0", "method": "notifications/initialized"}, sid)
tool = sys.argv[1]
args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
if len(sys.argv) > 3:
    args['script'] = {'content': open(sys.argv[3], encoding='utf8').read(), 'language': 'Python'}
_, t = post({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "call_tool", "arguments": {
                 "toolset_name": "editor_toolset.toolsets.python_scripting.PythonScriptingTools",
                 "tool_name": tool, "arguments": args}}}, sid)
try:
    print(json.loads(t)['result']['content'][0]['text'])
except Exception:
    print(t)
```

## Appendix B: driver template `Saved/Temp/<take>_bake.py`

Change `TAKE`, `FBX` and the log name. Output goes to the log, not the MCP reply (`CLAUDE.md` 8: long calls lose output).

```python
"""<Take>: <fbx name> as its own video (plan: Docs/plans/<take>_plan_<date>.md).
Paul's word-clip workflow (CLAUDE.md 5.2) through isl_signs.sign_one_clip."""
import importlib, io, os, sys, time, traceback
import unreal

TAKE = 'MocapA'
FBX = 'C:/Users/saran/OneDrive/Desktop/MoCap Internship/A_mixamo.fbx'
PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
LOG = os.path.join(PROJ, 'Saved', 'Temp', '%s_bake_log.txt' % TAKE.lower())


class _Log(io.TextIOBase):
    def __init__(self):
        self.f = open(LOG, 'w', encoding='utf-8')

    def write(self, s):
        self.f.write(s)
        self.f.flush()
        return len(s)


old = sys.stdout
sys.stdout = _Log()
try:
    import rokoko_take as rt
    import isl_signs as I
    importlib.reload(rt)
    importlib.reload(I)
    t = time.time()
    anim, info = I.sign_one_clip(TAKE, FBX)
    print('window %.2f-%.2f s, length %.2f s' % (info['window'] + (info['length'],)))
    print('segments %s' % (info['segments'],))
    print('asset %.2f s, %d keys' % (anim.get_play_length(), unreal.AnimationLibrary.get_num_frames(anim) + 1))
    print('DONE %.0f s' % (time.time() - t))
except Exception:
    print(traceback.format_exc())
    print('FAILED')
finally:
    sys.stdout.f.close()
    sys.stdout = old
```

## Appendix C: shell commands

Wait for a render (run in the background; `N0` = the count before you queued the render):

```bash
L="/c/Users/saran/Unreal Projects/ISL_UE5_9/Saved/Logs/ISL_UE5_7.log"
N0=$(grep -c "MoviePipelineLinearExecutorBase finished" "$L")
# ... queue render_many here ...
until [ "$(grep -c 'MoviePipelineLinearExecutorBase finished' "$L")" -gt "$N0" ]; do sleep 3; done
ls "/c/Users/saran/Unreal Projects/ISL_UE5_9/Saved/MovieRenders/MocapA_signs" | wc -l
```

Contact sheet of the upper body every 15 frames (ffmpeg 7+: use `-fps_mode passthrough`, `-vsync` is gone):

```bash
FF=/c/Users/saran/AppData/Local/Microsoft/WinGet/Links/ffmpeg.exe
D="/c/Users/saran/Unreal Projects/ISL_UE5_9/Saved/MovieRenders/MocapA_signs"
"$FF" -v error -y -framerate 30 -i "$D/MocapA_signs_%04d.png" \
  -vf "select='not(mod(n\,15))',crop=440:480:420:200,scale=220:240,tile=9x2" \
  -frames:v 1 -fps_mode passthrough sheet.png
```

Side-by-side rest frame against an older accepted render:

```bash
R="/c/Users/saran/Unreal Projects/ISL_UE5_7/Saved/MovieRenders"
"$FF" -v error -y -ss 0.5 -i "$R/Alphabet_sync_signs/Alphabet_sync_signs.mp4" -frames:v 1 -vf scale=640:360 ref.png
"$FF" -v error -y -i "$D/MocapA_signs_0015.png" -vf scale=640:360 mine.png
"$FF" -v error -y -i ref.png -i mine.png -filter_complex hstack=2 compare.png
```

Final encode: see step 6. Probe:

```bash
/c/Users/saran/AppData/Local/Microsoft/WinGet/Links/ffprobe.exe -v error -count_frames \
  -show_entries stream=width,height,r_frame_rate,nb_read_frames:format=duration -of csv=p=0 "$O"
```
