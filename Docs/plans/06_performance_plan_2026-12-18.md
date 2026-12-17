# 06 · Make the smallest supported PC a measured decision

**Owner** — rendering and packaging engineer. **Entry** — after the first offline lesson works on the development PC, repeat it with [the real player](04_desktop_plan_2026-12-18.md) and [reviewed signs](05_motion_plan_2026-12-18.md) on representative devices. Hardware access is deferred. **Exit G4b** — publish only tested capabilities. Covers A11, A12 and A14.

## P1 · Test matrix and proposed budgets

No minimum PC has been established. Start with the least capable device available. Request CPU and GPU model, RAM, driver, OS, power mode, display scale and whether GPU memory is shared. Never infer an integrated GPU's capacity from desktop editor FPS.

| Candidate | First experiment | If it misses |
|---|---|---|
| 8 GB integrated GPU, Windows laptop | Cold launch, 720p local video with live signer on Economy. Test DX12 and the existing `-dx11` fallback if supported. | Run prepared playback first. If Unreal startup itself is too expensive, test a separate lightweight Windows viewer for prepared lessons. |
| 16 GB integrated GPU | Economy vs Balanced with the same 10-minute sequence, AC and battery. | Separate CPU animation, texture pressure and decode bottlenecks. |
| Discrete GPU reference | Balanced vs Studio at equal framing. Save review captures and steady frame timings. | Fix any incorrect posing or color before performance comparisons. |

Proposed trial budgets, to be revised from measurements. At 1280×720 aim for 30 fps with ≥95% steady frames within 33.3 ms and p99 ≤50 ms. Report counts above 100 ms, decoder stalls, CPU/GPU timings, working set and system memory pressure separately. Target first controllable screen within 15 s cold and local first frame within 3 s after selection. Aim for no OOM, persistent paging, thermal collapse or unexplained growth over 30 minutes. Do not hide startup stalls by averaging them into playback. Record download, installed and optional pack sizes before fixing a public budget.

## P2 · Establish cost

1. Use an instrumented standalone Development cook on a designated runner. Repeat on Shipping using frame capture/timestamps that work there. Keep editor and other GPU work out of the baseline. Record revision, pack, RHI, profile, power, driver, screen percentage and window size. Run cold and warm trials, three repeats each. Report range and median per hardware condition.
2. Compare shell only, studio idle, dense two-hand clip, captions and decoder alone, combined lesson, and optional online view. Include a seek storm, repeated opener, rapid letters and a long pause. Inspect game, render, GPU and decode time, texture pool, shader hitches, I/O, per-component animation cost, groom and face. Use Unreal Insights traces and an asset size/reference report where available. Keep traces local.
3. Check existing 2K Windows texture group caps versus 16K editor ceilings. Check actual LODSync choices, finger bones and face fidelity on the target, first-run benchmark and saved profile. Inspect `UpdateFillLight` with GI enabled, disabled and after changes. Check first-run rendering with the benchmark active. Compare DX11 material support, exposure, hair and skin rather than assuming equivalent output.
4. Measure what `MontageMap` and actor class references pull into memory and the cook. A before/after dependency list and peak working set should justify converting to asynchronous soft references. Retain explicit cook rules and warm the next phrase. A miss pauses or defers safely without skipping a sign.

## P3 · Run experiments in order

| Change | Intended gain | Guardrail |
|---|---|---|
| Bound frame rate, avoid duplicate scene views, invalidate text on change, throttle hidden UI | Reduce repeated rendering and CPU overhead | Continuous clock and accurate accessible labels. |
| Simplify background, remove unnecessary effects, reduce reflections, GI and shadow cost, use the existing fallback fill | Lower GPU time on Economy | Preserve skin/clothing contrast and hands against face and torso. Check underexposure. |
| Hair cards or simpler groom, remove invisible geometry work, reduce nonessential material and texture cost | Lower GPU and shared memory | No missing hair, silhouette changes or new sleeve gaps. Verify the actual MetaHuman assets support the selected path. |
| Test fixed LOD pairs for camera distance, animation compression and curated preload window | Reduce CPU, VRAM and launch time | No finger bone loss, skipped facial markers, temporal smearing or late first sign. |
| Adjust 3D resolution with hysteresis after sustained pressure | Maintain frame delivery | Keep caption UI native, validate hand pixel size and legibility at the lowest supported scale, never oscillate mid-phrase. |
| Audit nDisplay, virtual production, XR, remote tools, Pixel Streaming and optional codecs | Reduce unnecessary boot/cook footprint and network surface | Verify target-specific dependencies first. Windows engine and viewport overrides refer to DisplayCluster. Keep authoring, retargeting, Sequencer and MRQ intact. |

Change one variable per benchmark. Separate runtime toggles from settings requiring shader recook. Check actual GPU passes before claiming savings. Preserve a manual override and safe startup option. Store a versioned known-good profile per device. Do not rerun an expensive benchmark on every launch.

## P4 · Prepared playback on limited hardware

Create a reviewed single-stream side-by-side MP4 using existing `isl_demo_video.py` with last-frame hold, audio padding and a cue sidecar for seeking and replay. Keep 720p30. Package only with permission for every included component. Validate frame count, A/V alignment, tail, hand detail and readable captions. Burned captions cannot adapt to every learner. Prefer a clean render with optional text tracks when feasible. A composite cannot change signer size independently. Describe that limit.

First test a minimal map without a loaded MetaHuman. If the shared executable still fails the trial, benchmark a small native Windows media shell against the same pack and transport tests before funding a second app. A prepared pack covers just its authored lessons. It cannot interpret a newly opened URL. If neither path passes, report unsupported hardware and document the lowest passing device.

**Accept** with per-device results, learner/readability sign-off on worst frames, stable combined playback, verified return from a failed quality override and explicit profile labels. Save a comparison table with the best and rejected experiments. **Rollback** by restoring the last verified device profile, shader cook and matching pack. Never lower hand fidelity to hit the average FPS.
