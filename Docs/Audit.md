# SignSaathi project audit · 18 December 2026

**Decision for the first build** — demonstrate one reviewed lesson on a clean Windows laptop. Preserve meaning during a burst of speech, recover in the pause, then let the learner replay one phrase. Making that repeatable would resolve bigger risks than adding another avatar or another transport.

[Master plan](plans/00_master_plan_2026-12-18.md) · [Interactive brief](Brief.html) · [How to reproduce](#repeat-the-audit)

## What I verified

Base `8a419aa` on `shared-workflow` plus existing local work, UE `5.9.0-61469031`, Windows. I inspected the active editor through MCP, the controller's actual bindings and duration function, the asset registry, source, project settings, tools, history and local path availability. I ran both standalone Python schedulers against four invented bilingual blocks. The editor inventory describes this working tree. Git availability describes this commit. Neither is a cooked-build inventory.

I did **not** run a cook, PIE playback, GPU benchmark, visual clipping evaluation, translation evaluation or learner study. The external extension, lesson corpus, source recordings and a deployable English-to-gloss service were not part of the inspected tracked tree. This report cannot establish their quality or whether a separate service still exists. The screen and timing examples are engineering fixtures, not ISL recommendations.

| Layer | Evidence and implications |
|---|---|
| Scene | Main loaded with 13 actors. Vivian's Body uses ABP_ISL and is the mesh the controller selects. The placed instance points to the demo widget and defines six sentences. The C++ defaults define five. Inspect the instance when debugging. |
| Registry | 1,241 assets under the project mount, one world, two widget Blueprints, 255 montages and three Level Sequences. Those sequences are the full Video7 take and two single-letter runs including a local check. No baked Video2–25 word lesson series here. No MediaPlayer or FileMediaSource found in that inventory. |
| Inputs | The configured dataset, trainer folder and controller test SRT were absent. FFmpeg and its adjacent ffprobe were present. No SRT, VTT or MP4 test lesson was tracked before this review. The project name still says 5_7 by design. EngineWire's descriptor is disabled. |
| Git | Zero files under `Content/Signs` tracked at inspection. 522 local assets there including 4 local checks excluded via `.git/info/exclude`. 518 untracked candidates include 255 clips (~793 MiB), 255 montages, rest, two rigs, two trainer assets and three MocapA assets. Git LFS tracking rules alone do not publish these. No binary or user change included with this review. |
| Existing work | Attribute and ignore rules, path overrides, two handoff documents, setup script and plans index had pending changes. Check whether that work has landed before following instructions that require it. One older log contains an animation Blueprint compiler error. The current binding is encouraging but cannot prove a cold boot or visible signing. |

## Reconciliation of the dictionary

Join `Content/SignData/sign_index.json` to the UE registry by the selected clip package, then compare the placed controller map by `isl_signs.montage_name` normalization, then inspect the animation referenced by each montage. A word, a variant, a clip, and a playable mapping are different units.

| Mutually exclusive outcome | Keys | What to do |
|---|---:|---|
| Same selected package and active montage target | 248 | Validate timing, meaning and motion before marking approved. |
| Selected package missing, different local variant mapped | 7 | Review about, cat, difficult, people, shoe, talk and word individually. Do not silently replace a chosen redo. |
| Selected package present, no corresponding runtime key | 1 | `vowel` shares the `vowels` package. Decide and test an explicit alias. |
| Selected package and runtime key both missing | 62 | Prioritize by reviewed lesson usage. Retrieve, rerecord or use approved fallback. |
| **Total** | **318** | 385 variant rows. 249 selected paths resolve by key, including a shared path. 69 selections fail. 63 normalized keys lack a direct mapping. |

All 255 active montages were non-null with one full segment, unit rates and distinct clip targets. All had index rows for the actual package and length within 34 ms. All 26 letters and 10 digits were mapped. **This does not confirm accurate signs.** In this snapshot the controller reports only 16.7 ms of core each for `read` and `talk`, and 216.7 ms for `about`. Each is shorter than the 250 ms blend. The full `clip` recording lasts 533 ms. Check the captured hold and source visually. `MIN_CLIP` is a ranking penalty, not a rejection. One unused Baby variant also has motion start after sign start.

A concrete failure is the fifth demo line `they re my friend`. The C++ join produces `theyre`, but `my` returns zero and there is no default montage. The existing runtime can omit the possessive. Python planning against the full index selects a missing file. Planning against the locally present selection subset produces M-Y. Make this the first end-to-end regression.

## Risks ranked by impact

P0 blocks a truthful signing demo. P1 blocks a dependable pilot. P2 improves maintainability or raises the ceiling. Unless marked observed, consequences here follow from source inspection and need tests.

| ID | Priority and evidence | Likely failure and required change | Plan |
|---|---|---|---|
| A1 | P0 · local Git and registry counts above | A new clone can open without essential rest and sign assets. Publish a reviewed, reproducible subset and verify from scratch. | 01 |
| A2 | P0 · `ISLSubtitles.cpp::ParseSrt` and `isl_schedule.read_srt` both take the last text line. `ToSignNames` resolves clips. The old handoff describes a retired translator. | Ordinary wrapped English can lose text or be presented as ISL. Require an explicit format, retain source and review gloss. | 02 |
| A3 | P0 · `ISLController.cpp::QueueSign`, `GetSignIndexMarks`, `isl_signs.marks` | Index membership can promise an absent variant. C++ trusts marks, caches once even on read failure, and examines the first segment. Make a versioned release manifest and reject invalid inputs. | 01, 02 |
| A4 | P0 · `ISLSubtitles.h`, `StartNextSign` and two Python planners | Three policies. The controller allows 3× and adds 10% per waiting sign. Its cap uses the larger of requested and configured rate. A caller can request above 3×. Preserve one bounded policy through actual playback. | 03 |
| A5 | P0 · `GetTestVideoTime`, `UpdateSubtitleTest`, `StopSigning` | Elapsed world time cannot follow buffering, pause, rate or seek. Stop clears pending entries only. Completion checks an empty queue without checking the active sign. Replace with an explicit session and final hold. | 03, 04 |
| A6 | P0 · `ISLSubtitles::Schedule` subtracts blend before dividing to choose speed but after dividing when advancing | Short cores can yield negative steps. At 1× a 16.7 ms sign advances −233 ms. Blocks restart independently. Due entries behind a future entry can be withheld. Plan ordered cores, allocate transitions separately. | 03 |
| A7 | P1 · `PlayTestSentences` budgets raw words before contraction matching. `StartSubtitleTest` replaces arrays before validating. `MaxQueuedSigns=0` in scene, positive limits drop oldest. | Demo pacing misrepresents lessons. A failed replacement can leave stale playback state. Validate first, bound the look-ahead and never evict required signs. | 03, 04 |
| A8 | P1 · SRT timestamp regex in C++ accepts only comma milliseconds and falls back to zero. Both readers can mistake numeric dialogue for a counter. `isl_schedule.match` drops `2026` and loses digits in `unit42` in the probe. | Lost numbers and misordered cues. Report parse errors, preserve source spans, explicitly handle mixed-script and digit runs. | 02 |
| A9 | P1 · `isl_schedule.plan` scans remaining groups by slicing. `plan_srt` assumes nonempty blocks and segments. `sign_all` freshness uses planner/index timestamps. | Long transcripts cost avoidable work. All-skipped input may crash. Edited SRT or altered rig may reuse stale output. Test empty input, reverse prepass and content-based build keys. | 01, 03, 05 |
| A10 | P1 · `import_one` can delete an existing destination and contact backup. `make_montages` deletes before rebuilding. `render_many` clears queued jobs. | One rerun can destroy good work. Isolate candidates, check shared resources before writes and promote individually. | 05 |
| A11 | P1 · `sign_one_clip` uses steady height, neutral restoration and a post-check. `sign_lesson` calls bake with its default false. `StartNextSign` can start at motion start. | The accepted A render cannot guarantee the same pose, clipping or timing live. Compare source, bake, montage, transitions and packaged LODs separately. | 05, 06 |
| A12 | P1 · `ISLDemoMenuWidget.cpp` updates text every frame. The first-run benchmark runs inside `ShowDemoMenu` before `BeginPlay` calls `UpdateFillLight`. `MontageMap` holds hard references. | Measure allocations, cold load and first-run lighting. Use change events and measured asset loading. Preserve existing imagery. | 04, 06 |
| A13 | P1 · `ISL_UE5_7.Build.cs` and controller constructor directly require Pixel Streaming. Debug keys can request an excluded avatar. `OnMessageReceived` strips backslashes and logs payloads. | Quarantine the transport and debug inputs from desktop delivery. Test with network unavailable and with private text in diagnostics. | 04, 08 |
| A14 | P1 · `DefaultEngine.ini` includes DX12 SM6, SM5 fallback, GI/reflections, ray tracing and virtual shadows. `Windows/WindowsEngine.ini` overrides three engine classes with DisplayCluster. | Project support flags do not quantify actual GPU cost. Blind plugin removal can break boot. Benchmark cooked profiles and pair plugin/config changes. | 06 |
| A15 | P1 · `Tools/PackageDemo.ps1` guards editor presence, removes previous archive, supports stale-cook reuse. Game stages SignData loose. | Use versioned clean output, verify integrity and cook contents, test prerequisite paths, signing and rollback. | 08 |
| A16 | P1 · no desktop YouTube time adapter found. Caption availability is independent of embed playback. | Prove a permitted embedded player and separately sourced timed transcript. Fail clearly if either is unavailable. | 07 |
| A17 | P2 · defaults refer to a different machine and old montage directory. No dedicated project tests or CI seen outside bundled plugins. | Replace machine paths at boundaries, automate fixture and package smoke tests, track review decisions. | 01, 08 |

## Timing experiment

Synthetic 11-second input. Each number is **first planned core start minus caption start**, including the intentional delay. The normal planner's own `lag` field excludes that delay. Different start offsets and easing mean this is a comparison of policies, not an isolated speed experiment.

| Planner | Peak rate | 0 s | 1 s | 2 s | 9 s | Sign cores |
|---|---:|---:|---:|---:|---:|---:|
| `isl_schedule` | 1.5× | 0.250 s | 1.250 s | 3.066 s | 0.250 s | 9 |
| `sync_schedule` | 2.5× | 0 s | 0.248 s | 0.985 s | 0 s | 9 |

Both keep all nine planned signs here. The slower policy catches up across the gap. The faster script is an existing timing experiment, not the recommended default. No evidence here establishes user comprehension, visual quality or realtime frame delivery. Historical 47-sign pose scores, DeepMotion wait times and old archive sizes in `CLAUDE.md` are separate baselines. Do not present any of them as current accuracy or hardware support.

## Repeat the audit

1. From the repo root run `python -B Docs/diagnostics/probe.py --check`. Stock Python and Git suffice. It prints disk availability, example input handling and both schedules. Check compares only the rounded synthetic schedules against [expected output](diagnostics/clock.expected.json). Per sign the fields are key, start seconds, end seconds, rate and zero-based block. File existence cannot detect a bad retarget. A clone with no binaries can pass the timing test.
2. With Main open, send the full [editor snapshot script](diagnostics/editor_snapshot.py) to the editor's Python tool as source. It returns current targets, unsupported configurations, short cores, missing keys and variant differences. It reads properties and calls the duration getter, which can warm transient caches. It does not save packages. Reopen after external asset changes before comparing results.
3. Compare `git ls-files Content/Signs`, `git ls-files --others --exclude-standard Content/Signs`, `git lfs ls-files` and the same checks in a separate clean clone. Record the commit, registry counts and selected differences, not personal paths. Treat the dated fixture as evidence. Review output changes before updating expectations.
