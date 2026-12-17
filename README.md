# SignSaathi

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
| Subtitles or conversion | [Language plan](Docs/plans/02_language_plan_2026-12-18.md), `ISLSubtitles.cpp` and `Content/Python/isl_schedule.py` |
| Sync, player or study features | [Clock](Docs/plans/03_sync_plan_2026-12-18.md), [player](Docs/plans/04_desktop_plan_2026-12-18.md), `ISLController.cpp` and `ISLDemoMenuWidget.cpp` |
| Next FBX or clipping | [Motion intake](Docs/plans/05_motion_plan_2026-12-18.md) and [single-clip recipe](PIPELINE_UE5_9.md). Only one trainer clip was historically verified on 5.9. Check current paths and avoid reusing an existing take ID. |
| Lower-end PC or packaging | [Performance](Docs/plans/06_performance_plan_2026-12-18.md), [release](Docs/plans/08_release_plan_2026-12-18.md) and `Tools/PackageDemo.ps1`. The script replaces its output. It needs a separate editor-closed build window. |
| YouTube | [Supported online flow](Docs/plans/07_youtube_plan_2026-12-18.md). Video access and authorized timed text are separate dependencies. |
| Prior research | [Historical handover](CLAUDE.md) and [project history](CLAUDE_paul_history.md). Older machine paths, versions, plugin setup, branch names, counts and job lists are historical. |

For the first demo, use a permitted local video and the interpreter's matching gloss, with English caption times where available. The [language plan](Docs/plans/02_language_plan_2026-12-18.md) covers alignment and approval. Machine specifications and broader [acceptance tests](Docs/plans/08_release_plan_2026-12-18.md) can wait until the laptop pilot. Keep private materials outside Git.
