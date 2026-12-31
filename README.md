# SignSaathi

> **Approved WITH** — Use the [cupped-hand reference and contact checks](VIVIAN_APPROVED.md#approved-with) whenever WITH is signed. The lesson timing and patch coordinates are specific to Video 7.

> **Video 7 (Vivian)** - Follow the [approved lesson workflow](Docs/plans/video7_vivian.md) for the gloss clock, new alphabet, A and HE/SHE contacts, [REMEMBER and partial renders](Docs/plans/video7_vivian.md#approved-remember-correction-and-selective-rendering), mouth cues, board, bubbles, preview and final render. Apply these exceptions only to this lesson.

A Windows desktop project for learning from video lessons with an Indian Sign Language (ISL) avatar. Paul Andrew S and Tarun R started the work at SSN College of Engineering. Saranya and collaborators are continuing it on Unreal Engine 5.9.

**Start here** · [Master plan and next task](Docs/plans/00_master_plan_2026-12-18.md) · [Manager brief](Docs/Brief.html) · [Project audit](Docs/Audit.md) · [Agent handoff](AGENTS.md)

**First milestone** — Make one offline Windows lesson reliable using the interpreter's manually prepared ISL gloss. No English-to-gloss conversion logic exists yet. The software matches the supplied gloss to signs and plans their timing. Lower-end PC testing follows the working lesson.

Download or open `Docs/Brief.html` locally in a browser for the interactive timing comparison. It is self-contained. This repository currently contains the Unreal project, editor tools, a demo and the implementation plan. A general desktop video player, automatic English-to-ISL translation and tested minimum PC specifications are future deliverables.

## What exists

| Area | Current behavior |
|---|---|
| Runtime demo | Vivian signs queued montages through the C++ controller. The existing demo menu plays test sentences and changes quality. The live subtitle test simulates time and expects prepared gloss. |
| Word lessons | The Python planner matches a **prepared** ISL gloss to clips, fingerspells some gaps, adjusts rate and schedules gaps. Editor tools bake and render it. |
| External lesson library | [Dataset follow-up and first test](Docs/Audit.md#first-offline-playback-test) covers the 24 matched pairs and the selected excerpt from dataset 06 (Video7). Configure the data root on each PC. |
| Full takes | A separate Rokoko path retargets continuous signed performances. A full take and a word-by-word reconstruction of the same lesson are different outputs. |
| Desktop direction | First ship a reviewed offline lesson with a real media clock, replay, captions and tested quality profiles. Evaluate an embedded YouTube source separately. Extension and Pixel Streaming work is deferred. |

## Safe checks on any checkout

Run in PowerShell at the repository root with Git, Git LFS and Python 3.10 or similar.

```powershell
git status -sb
git log -1 --oneline
git ls-files Content/Signs
git lfs ls-files
python -B Docs/diagnostics/probe.py --check
```

The probe prints local clip availability and exercises both Python schedules with an artificial 11-second fixture. Its exit check covers the schedules only. It can pass without binaries. At the December 2026 audit the local editor had 255 mapped montages while **zero** files in `Content/Signs` were tracked. Confirm the current status before trusting a fresh clone. LFS pull cannot recover an uncommitted asset. Ask the asset owner for the matching approved pack if coverage is incomplete. Do not regenerate or overwrite the dictionary to silence a diagnostic.

## Check the offline lesson

Run [the doctor](Tools/signsaathi_doctor.py) in PowerShell from the project root. It inspects local files and Git without changing content. The default simulation uses dataset 06, cues 55–73. An explicit `--lesson 6` checks the full lesson. Use `--dataset 'data root here'` for a temporary override on a machine without local path support.

```powershell
python -B Tools/signsaathi_doctor.py --scope lesson
python -B Tools/signsaathi_doctor.py --lesson 6 --cues 55 73 --json
python -B Tools/signsaathi_doctor.py --all-lessons
python -B -m unittest discover -s Tools -p test_signsaathi_doctor.py
```

To include live montage targets and level dependencies, open Main and run the following in the **Unreal Python console**. Only this explicit export writes a local snapshot under `Saved/Doctor`. Refresh it after changes. The CLI rejects a snapshot older than one hour or from a different index.

```python
import os, runpy, unreal
project = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
runpy.run_path(os.path.join(project, "Docs", "diagnostics", "editor_snapshot.py"))["export_for_doctor"]()
```

Then run from PowerShell again.

```powershell
python -B Tools/signsaathi_doctor.py --editor Saved/Doctor/editor.json --scope lesson
python -B Tools/signsaathi_doctor.py --editor Saved/Doctor/editor.json --all-lessons --json
```

- Exit 0 means no blocking finding in the evaluated scopes. Review warnings remain. Exit 1 means a blocking finding. Exit 2 means invalid arguments or unusable project inputs. With no `--scope`, any scope can block. `lesson` also checks `player`. `release` includes both. `authoring` is independent so a missing reimport folder does not prevent a playback check.
- `--json` includes finding IDs, affected packages or cue positions, the next action, HEAD coverage, candidate sizes and simulated timing. It excludes raw subtitles and machine paths. The output includes internal sign names and asset names. Keep it local. To save it, pipe to `Set-Content -Encoding utf8 Saved/Doctor/report.json` after creating the output folder.
- Required sign errors compare the intended full-index lookup with the available selected clips. A proposed spelling or alternate take still needs review. A simulation with a warning about the final sign is a prompt to test the last-frame hold. It cannot certify meaning, clipping or actual playback.
- Disk checks use package headers and expected montage filenames. A fresh editor snapshot adds actual target, skeleton, slot and segment checks plus hard game dependencies under the project mount. Without it the dependency list is provisional. Git compares those files with the local HEAD tree and checks the local LFS cache. It cannot verify remote objects, external packs, author permission or a cook.

## Review a lesson

Use [the local reviewer](Tools/review_lesson.py) after exporting the editor snapshot above. It reads the configured dataset and writes disposable HTML and JSON to `Saved/LessonReview`. These files include private subtitle text and clip names. Open them locally and keep them out of version control. Repeating the same command replaces that draft. Keep corrections in a separate source revision.

```powershell
python -B Tools/review_lesson.py --editor Saved/Doctor/editor.json
python -B Tools/review_lesson.py --editor Saved/Doctor/editor.json --all-lessons
python -B Tools/review_lesson.py --editor Saved/Doctor/editor.json --lesson 13
python -B Tools/review_lesson.py --file Docs/diagnostics/clock.srt --mode bilingual
python -B -m unittest discover -s Tools -p 'test_*.py'
```

- Open `Video7-55-73.html` for the pilot or `index.html` for the library. Search by term or cue number. **Flagged only** includes warnings for ambiguous initials and potentially meaning-changing aliases. The library highlights spelling time by word to help prioritize new recordings. Spelling time sums planned sign cores and excludes transitions.
- The default is a fresh standalone excerpt. `--lesson 6` uses the full lesson. `--cues 55 73` selects inclusive positions and resets the spelling history for that excerpt. Seeking a generated schedule retains its original decisions. `--protect that` prevents an exemption or abbreviation of that word. Repeat the option for additional words.
- Custom files require `--file` and an explicit `--mode`. Choose `bilingual` only for English followed by one final interpreter gloss line, or `gloss` for supplied gloss alone. `english` and `vtt` produce captions only unless paired with an exactly timed manual SRT via `--gloss-file`. Check the first three cues and the flagged rows against the original. No translation is performed.
- **Draft** needs human review. **Blocked** requires correction before preview. **Captions only** has no signing. Exit 1 means at least one blocked input, including in a completed batch. Exit 2 means a configuration or command error. The earlier doctor compares against the full dictionary. The reviewer instead proposes spellings with available clips, so a draft can still fail that conservative check.
- Without `--editor`, the report uses filenames only. Only snapshot-based signing drafts can be opened in development builds. In Play In Editor, use `ISL.Srt <absolute path to Video7-55-73.json>` in the Unreal console, then `ISL.Stop` to stop early. This runs the avatar against a simulated clock. The matching local video is not opened. The legacy raw SRT command still assumes prepared gloss and must never receive ordinary captions.
- Authoring scripts can call `isl_signs.plan_lesson(bounds=(55, 73))` for a read-only preview. Custom `isl_signs.plan_srt` calls now require `mode=`. Bakes use installed selected source clips, while runtime review also checks montage bindings. Consult [Plan 02](Docs/plans/02_language_plan_2026-12-18.md) before approving either output.

## Play a lesson on the C++ clock (development)

The desktop path plans signing in C++ ([plan 09](Docs/plans/09_clock_core_plan_2026-12-18.md)). `ISLTimeline` is the planner. `ISLLessonSession` follows play, pause, seek, replay and the finishing tail. Both are plain C++ with no engine dependency, so they are tested outside Unreal. The Python planner `isl_schedule.plan` remains the reference. Run from PowerShell at the project root. The tests need Visual Studio's C++ tools, not Unreal.

```powershell
Tools\cpp\build.cmd run
python -B -m unittest discover -s Tools -p test_timeline_oracle.py
```

- `build.cmd run` builds `Saved/Tools/cpp/test_clock_core.exe` and runs the edge and fake-clock tests. The oracle test compares the C++ timeline with the Python planner on [the fixture](Docs/diagnostics/clock.srt), every local dataset lesson and 500 random inputs.
- In Play In Editor, after building the editor target, use `ISL.Lesson <absolute path to Video7-55-73.json> [start seconds]` in the Unreal console. It opens a review draft from the section above, checks every montage against the draft and the sign index, and logs the largest difference from the draft's Python times. Then use `ISL.Lesson.Pause`, `.Resume`, `.Seek <s>`, `.Rate <0.25-2>`, `.Replay`, `.Status`, `.Trace [path]` and `.Stop`.
- The video is simulated. When the lesson finishes, the log lists dispatched, seen and skipped signs, visible-core error p50/p95/max and the tail. The trace CSV goes to `Saved/LessonTrace`. It holds sign keys and timings, not caption text. The legacy `ISL.Srt` and demo queue are unchanged. Drafts cannot be opened in Shipping builds.

## Lesson clock setup on another PC

Use a terminal outside Unreal. Read [AGENTS.md](AGENTS.md) and keep Unreal closed during the update and full build. Use Git LFS, Python 3.10+, MSVC with the Unreal C++ workload and UE 5.9.

1. In the existing project root, check `git remote -v`, `git status -sb`, `git diff --cached --name-only`, `git lfs locks` and `git fetch origin`. Confirm the repository is `Sy4688/ISL_UE5_9`. Check for local sign assets, including ignored files, that could collide with incoming files in `Content/Signs`. Preserve local changes and stop for coordination on conflicts. Never reset or clean the checkout to make the pull work.
2. On a clean `main`, run `git pull --ff-only origin main`. If working elsewhere, use a clean worktree on `origin/main` or coordinate the switch. Confirm `git rev-parse HEAD` agrees with `git rev-parse origin/main` and the [clock plan](Docs/plans/09_clock_core_plan_2026-12-18.md) is present.
3. Run `powershell -ExecutionPolicy Bypass -File Tools\Setup-Clone.ps1` and check the output of each Git command. Verify `git lfs pull` and `git lfs fsck` succeed. The clock handoff includes 518 tracked files under `Content/Signs`. Confirm that real assets are available before opening the editor.
4. Keep this PC's paths in the ignored `Config/SignSaathiPaths.local.json`. Preserve existing keys. Set `dataset` to the authorized local folder containing `Video Links.txt`, `SRT Files` and `Videos`. Lesson media, drafts and traces are private and separate from Git. If the dataset is missing, run the build and fixture checks anyway and report the missing input.
5. Build the full **Development Editor / Win64** target because the clock adds a native component. In PowerShell, set `$UE59` to the local UE 5.9 installation directory containing `Engine`. Run from the project root and check each exit code.

```powershell
$project = (Resolve-Path -LiteralPath .\ISL_UE5_7.uproject).Path
& (Join-Path $UE59 'Engine\Build\BatchFiles\Build.bat') ISL_UE5_7Editor Win64 Development "-Project=$project" -WaitMutex
if ($LASTEXITCODE) { throw 'Editor build failed' }
python -B Docs/diagnostics/probe.py --check
if ($LASTEXITCODE) { throw 'Fixture check failed' }
.\Tools\cpp\build.cmd run
if ($LASTEXITCODE) { throw 'Clock checks failed' }
python -B -m unittest discover -s Tools -p 'test_*.py' -v
if ($LASTEXITCODE) { throw 'Python checks failed' }
```

6. Open the project in UE 5.9, load Main and confirm `unreal.ISLLessonPlayerComponent.static_class()` in the editor Python console. [Export a fresh snapshot and run the lesson doctor](#check-the-offline-lesson). With the local dataset, [generate the pilot draft](#review-a-lesson) using that snapshot. Keep any existing private review edits separate before regenerating.
7. [Run the C++ clock](#play-a-lesson-on-the-c-clock-development) in PIE. Check an uninterrupted run for 73 dispatches, 73 measured onsets, zero skips and zero stale reports. Repeat the [plan 09 transport sequence](Docs/plans/09_clock_core_plan_2026-12-18.md#pie-verification). Report the revision, build result, test skips, lesson doctor findings, onset errors and tail. This verifies a simulated clock. Real video playback is the next workstream.

## Set up an authoring machine

1. Use Unreal **5.9** and a compatible Windows C++ toolchain. Keep `ISL_UE5_7.uproject` and `Source/ISL_UE5_7` named as they are. Never open a launcher-created duplicate by accident.
2. With the editor closed, inspect the current branch and pending work before any pull, switch or asset transfer. If the team's reviewed `Tools/Setup-Clone.ps1` is present, inspect it and use it once per clone. Otherwise use `git lfs install --local` and `git lfs pull` on the intended branch. Check native command results, LFS objects, locks and required pack files before opening. Do not pull under an open editor.
3. The dataset, raw FBXs, rendered videos, external extension and per-PC tools are separate inputs. For authoring, check `Config/SignSaathiPaths.json` and `Content/Python/signsaathi_paths.py`. If the loader supports `SignSaathiPaths.local.json` and Git ignores it, put this PC's values there. Otherwise coordinate the shared setup change first. Keep personal paths out of shared commits. For renders verify FFmpeg and ffprobe. A viewer should not need either tool.
4. Open the project with the correct engine and load Main. Verify the Body animation class, rest pose, sign map, studio camera and a visible neutral pose. EngineWire is disabled on this revision. Use the built-in Unreal MCP tools. Run [the editor snapshot](Docs/diagnostics/editor_snapshot.py) as source through the editor Python tool after reviewing it. See [how to interpret the results](Docs/Audit.md#repeat-the-audit).
5. When assets pass inspection, test a known sign in Play In Editor with `ISL.Sign hello`, then `ISL.TestAnimations` and `ISL.Stop`. The packaged demo menu can be hidden in PIE. Check actual signing, timing and logs before drawing conclusions. These commands do not open a video.

## Where to work

| Need | Read first |
|---|---|
| New developer or agent | [Agent notes](AGENTS.md), [master plan](Docs/plans/00_master_plan_2026-12-18.md) and [reproducible inventory](Docs/plans/01_foundation_plan_2026-12-18.md) |
| Subtitles or conversion | [Language plan](Docs/plans/02_language_plan_2026-12-18.md), [review workflow](#review-a-lesson), `Content/Python/isl_lesson.py` and `ISLSubtitles.cpp` |
| Sync, player or study features | [Clock](Docs/plans/03_sync_plan_2026-12-18.md), [clock core](Docs/plans/09_clock_core_plan_2026-12-18.md), [player](Docs/plans/04_desktop_plan_2026-12-18.md), `ISLTimeline.cpp`, `ISLLessonSession.cpp`, `ISLLessonPlayer.cpp`, `ISLController.cpp` and `ISLDemoMenuWidget.cpp` |
| Next FBX or clipping | [Motion intake](Docs/plans/05_motion_plan_2026-12-18.md) and [single-clip recipe](PIPELINE_UE5_9.md). Only one trainer clip was historically verified on 5.9. Check current paths and avoid reusing an existing take ID. |
| Lower-end PC or packaging | [Performance](Docs/plans/06_performance_plan_2026-12-18.md), [release](Docs/plans/08_release_plan_2026-12-18.md) and `Tools/PackageDemo.ps1`. The script replaces its output. It needs a separate editor-closed build window. |
| YouTube | [Supported online flow](Docs/plans/07_youtube_plan_2026-12-18.md). Video access and authorized timed text are separate dependencies. |
| Prior research | [Historical handover](CLAUDE.md) and [project history](CLAUDE_paul_history.md). Older machine paths, versions, plugin setup, branch names, counts and job lists are historical. |

For the first demo, use a permitted local video and the interpreter's matching gloss, with English caption times where available. The [language plan](Docs/plans/02_language_plan_2026-12-18.md) covers alignment and approval. Machine specifications and broader [acceptance tests](Docs/plans/08_release_plan_2026-12-18.md) can wait until the laptop pilot. Keep private materials outside Git.
