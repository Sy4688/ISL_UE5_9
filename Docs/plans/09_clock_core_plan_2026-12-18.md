# 09 · Clock core: S1/S2 timeline, S3 session, PIE lesson player

**Job** — the next step in the [master plan](00_master_plan_2026-12-18.md) after F1 and the L1/L2 reviewer: the pure timeline (S1/S2), the transport session (S3), and a development lesson player that drives Vivian from them in Play In Editor. Implements parts of [03](03_sync_plan_2026-12-18.md) and the session boundary of [04](04_desktop_plan_2026-12-18.md). The local video player (04 D1) is the next job.

**Inputs** — review drafts from `Tools/review_lesson.py` (`signsaathi.lesson.v1`, units with keys), `Content/SignData/sign_index.json` marks, `isl_schedule.plan` as the reference (oracle), the [clock fixture](../diagnostics/clock.srt) and its [expected output](../diagnostics/clock.expected.json).

**Outputs**

| File | What |
|---|---|
| `Source/ISL_UE5_7/ISLTimeline.h/.cpp` | Pure standard C++ planner. No engine, file or tick dependency, so it builds and tests outside Unreal. Python-compatible by default. Adds reason codes, playback envelopes (clip in/out, crossfade, from/to rest), optional readable-hold minimum and known media duration. |
| `Source/ISL_UE5_7/ISLLessonSession.h/.cpp` | Pure session: generation, state, extrapolated media clock, one dispatch per tick, avatar clock that freezes on pause, seek/replay, stale samples, finishing tail, stop. Emits typed commands and a trace. |
| `Source/ISL_UE5_7/ISLLessonPlayer.h/.cpp` | `UISLLessonPlayerComponent`: reads a draft, builds the C++ timeline, compares it with the draft's Python times, runs a simulated media clock and plays montages through the session. Development only. The legacy queue and demo stay unchanged. |
| `ISLConsoleCommands.cpp` | `ISL.Lesson <draft.json> [start]`, `ISL.Lesson.Pause/Resume/Seek/Rate/Replay/Stop/Trace`. |
| `Tools/cpp/` | Standalone tests (`test_clock_core.cpp`), a CLI for oracle comparison (`timeline_cli.cpp`) and `build.cmd`. |
| `Tools/test_timeline_oracle.py` | Builds the CLI, compares it with `isl_schedule.plan` on the fixture, every local dataset lesson and random inputs. |

**Steps and checks**

1. [x] Timeline port. Check: fixture matches `clock.expected.json` "lesson" to 1 ms; every local lesson and 500 random inputs match the Python planner (times 1e-6 s, rates, order). **Result:** fixture identical; 24 local lessons, 14,554 events, equal to 1e-9 s; 500 random inputs equal (`test_timeline_oracle.py`, 3 tests OK).
2. [x] Edge tests (03 S4): no signs, 16.7 ms mark, negative budget, equal timestamps, no gaps, trailing silence, ten-minute burst, repeated montage, final word longer than the video, invalid marks rejected. All cores positive and ordered, unique IDs, rate within [1, 1.5]. **Result:** passes, with invariants checked on every plan.
3. [x] Session fake-clock tests (03 S4) cover 15/30/60 Hz, a 500 ms hitch, a 5 s stall, rapid seeks, a backward loop, rates 0.75/1.25, replacement, stop during tail, stale samples, words without lift and seeks either side of an onset. No dispatch while paused or buffering, no stale generation, every event exactly once unless skipped by explicit navigation, montage rate never above 1.5. Steps 2 and 3 together passed 20,884 checks (`Tools\cpp\build.cmd run`, MSVC `/W4 /WX`).
4. [x] The rebuilt editor loaded the component. Video7 55–73 completed in PIE after pause, resume, backward and forward seek, and phrase replay. See [PIE verification](#pie-verification) for both corrections and the final trace review.
5. [x] Updated the 03 checkboxes and G2b ledger. S2 items 1, 2 and 5 and S4 items 1–3 are complete. S2 items 3 and 4 remain partial. Packaged measurements are still pending.

**Not in this job** — video decoding and UMG (04 D1/D2), reviewer approval (02), asset publication (01), motion fixes (05), hardware (06), YouTube (07), packaging (08). Policy values (1.5×, 0.25 s lag, 0.15 easing, no word dropping) are unchanged.

**Risks** — the envelope is a simplification of `isl_schedule.segments` for single montage plays (no hold skip inside one play). Live Coding cannot add a new `UCLASS`, so the component needs a full editor build. Rollback: remove the three new source pairs, the console commands and `Tools/cpp`; the legacy path is untouched.

## Initial handoff before the PIE test · 2026-12-18

- **Who / task:** Paul with Claude; plan 09 steps 1–5.
- **Revision tested:** `9acac57` (branch `shared-workflow`) plus the uncommitted files below. Fixture: `Docs/diagnostics/clock.srt` with `clock.expected.json`. Draft: `Saved/LessonReview/Video7-55-73.json` (dataset 06, cues 55–73, local only).
- **Files:** new `ISLTimeline`, `ISLLessonSession`, `ISLLessonPlayer` (`.h/.cpp`), `Tools/cpp/`, `Tools/test_timeline_oracle.py`; changed `ISLConsoleCommands.cpp` (the `ISL.Lesson*` commands), `ISLSubtitles.cpp` (three locals initialised to silence C4701), README, plans 00 and 03.
- **Tests:** 20,468 C++ checks, 0 failed; 33 Python tests OK (oracle included); `probe.py --check` OK; game target Development and Shipping build with no warnings.
- **Regressions observed:** none. The legacy queue, `ISL.Srt` and the demo menu are untouched.
- **Unresolved:** editor build and PIE trace (step 4); pre-roll and neutral-to-formed comparison need Saranya (03 S2 item 3); video speed list for release (04 D1). The core uses `std::vector`/`std::string` so it builds outside Unreal; the module therefore links the MSVC C++ runtime, which the packaged prerequisites already install.
- **Rollback:** delete the three new source pairs, `Tools/cpp`, `Tools/test_timeline_oracle.py` and the `ISL.Lesson*` block in `ISLConsoleCommands.cpp`.
- **Follow-up.** The editor build and step 4 are covered below.

## PIE verification

**18 December 2026 · Codex · step 4.** UE 5.9.0-61469031 on Windows, Main, `shared-workflow` at `9acac57` plus the local clock work. Confirmed the loaded native class `/Script/ISL_UE5_7.ISLLessonPlayerComponent` and the controller's live component. The 09:34 editor DLL predates the 10:54 changes to `ISLLessonSession.cpp` and `test_clock_core.cpp`. Those changes include a correction for accumulating frame delays. The initial PIE numbers below describe the loaded DLL.

- **Input.** Dataset 06, Video7 cues 55–73, 19 cues, 73 events, 16 live montage targets, simulated media at 1×. Local draft SHA-256 prefix `350e21903679`, index `acf00e416f0b`. Lesson doctor exited 0. The in-memory reviewer matched the existing draft apart from the disk-only check flag. Verified the draft's targets against the PIE controller. No changes to the draft, gloss, assets or rate policy.
- **Reproduce.** Run `ISL.Lesson <absolute path to Saved/LessonReview/Video7-55-73.json>`. Around 5.35 s issue `ISL.Lesson.Pause`, wait about 1.8 s, then `ISL.Lesson.Resume`. Around 6.9 s use `ISL.Lesson.Seek 2`, around 3.9 s use `ISL.Lesson.Seek 24`, then at about 26.1 s use `ISL.Lesson.Replay`. Let signing finish. Check the LogISL summary against the matching CSV in `Saved/LessonTrace`.
- **Initial trace** `Video7-55-73-20261218-111640.csv` (local). The paused montage held at 1.7716 s across two samples. No dispatch during pause. Seeks landed at 2.0125 and 24.0120 s. Replay returned to excerpt cue 9 at 21.8958 s and dispatched events 27–72 in order. The forward seek skipped events 5–25. No stale reports. Counts include repeats across generations.
- **Initial result.** 61 dispatches, 7 recorded core onsets, 21 skips by navigation. Only 6 of 46 post-replay dispatches had samples. The log reported absolute error p50/p95/max **255/302/302 ms** on those six, latest send 0.34 s, tail **6.62 s** (56.2610 → 62.8836 s including return). The planned last core was 4.89 s beyond the cue, with at most 0.45 ms difference from the draft. Missing onset rows prevent a reliable timing verdict. They do not establish that the corresponding animations were absent.
- **First Live Coding patch.** The player treated a start exactly at the core mark as already reported. Updated `ISLLessonPlayer.cpp` to require montage progress past the float mark and exclude starts inside the core after navigation. Applied the existing session timing correction too. The repeat run (`111849.csv` suffix) recorded 59 of 61 onsets, including all 46 after replay. The control (`111958.csv` suffix) recorded all 73.
- **Second Live Coding patch.** Event 26 exposed a seek into a gap at 24.0133 s. The next tick to cross 24.0497 s dispatched at 24.0613 s and incorrectly trimmed the onset. Added a test in `Tools/cpp/test_clock_core.cpp` for seeks 10 ms before and after a word. It failed before changing `ISLLessonSession.cpp` to reconstruct only plays already started at the seek destination. For rollback, restore the unconditional reconstruction flag in `Seek` and the two prior adapter comparisons. Keep the regression to detect recurrence.
- **Checks.** `python -B Docs/diagnostics/probe.py --check` passed. All 20,884 standalone C++ checks and 33 Python tests passed. The log aggregates counts across the session but takes nearest-rank percentiles of absolute `media − planned` only for `core-visible` rows in the final generation. Compare `complete.media − finishing.media` for the tail. Montage positions are a proxy for onset. Frame review, real media and packaged playback remain separate.

### Final trace review

Both Live Coding builds succeeded. Source SHA-256 prefixes on this checkout were `1ddaa814b286` for the player and `5c746e931f3d` for the session. Traces stay local under `Saved/LessonTrace`.

| Final PIE run and local CSV | Dispatched | Seen | Navigation skips | Stale | Onsets timed | Absolute error p50 / p95 / max | Tail |
|---|---:|---:|---:|---:|---:|---|---:|
| Transport · `Video7-55-73-20261218-112124.csv` | 61 | 60 | 21 | 0 | 46 after replay | 5 / 12 / 14 ms | 6.2918 s |
| Uninterrupted · `Video7-55-73-20261218-112228.csv` | 73 | 73 | 0 | 0 | 73 | 5 / 13 / 14 ms | 6.2857 s |

**Transport.** The montage held at 1.8067 s during pause with no dispatch. Seeking back to 2.0110 s resumed event 2 inside its 1.610–2.454 s core. Its original onset had already been recorded, so this dispatch correctly added no onset. Seeking forward to 24.0135 s skipped events 5–25 and preserved event 26. Replay returned to excerpt cue 9 at 21.8947 s. All 46 events from 27 through 72 had one onset each after replay. The 61 dispatches covered 56 distinct events and every one of those 56 had a measured onset. The last montage reached its 3.9833 s end mark. The tail includes the return after the final core.

**Verdict.** G2b passed for the simulated clock. Reopening the same draft without navigation produced events 0–72 exactly once in order. In both traces the keys and cue numbers matched the draft, each recorded onset followed its dispatch, and completion came after event 72. The log and CSV agreed within rounding. Next, [04 D1](04_desktop_plan_2026-12-18.md) should test real media timing and hold the final video frame through the return. The draft remains unapproved.
