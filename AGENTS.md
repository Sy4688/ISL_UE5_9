# SignSaathi handoff for Saranya and implementation agents

> **Approved WITH** — Use the [cupped-hand reference and contact checks](VIVIAN_APPROVED.md#approved-with) whenever WITH is signed. The lesson timing and patch coordinates are specific to Video 7.

> **Video 7 (Vivian)** - Follow the [approved lesson workflow](Docs/plans/video7_vivian.md) for the gloss clock, new alphabet, A and HE/SHE contacts, [REMEMBER and partial renders](Docs/plans/video7_vivian.md#approved-remember-correction-and-selective-rendering), mouth cues, board, bubbles, preview and final render. Apply these exceptions only to this lesson.

Read [README](README.md), [master plan](Docs/plans/00_master_plan_2026-12-18.md), [audit](Docs/Audit.md) and the selected workstream before editing. The master gate ledger is the current queue. Run the [F1 checker](README.md#check-the-offline-lesson) and [L1/L2 reviewer](README.md#review-a-lesson) before content changes. Drafts are private and unapproved. Preserve the four-cue fixture and the M-Y regression test. Recheck the actual branch, files and completed gates before choosing work.

**Owner clarification, 18 December 2026** — Build one reliable offline lesson first. The interpreter wrote the ISL gloss manually. Preserve that source and its order. There is no converter to locate or integrate. Keep automatic conversion, YouTube and lower-end hardware trials out of the first demonstration.

## Operating agreement

- Follow the current owner's task and approvals. Work from the active project root. Never copy a historical user's paths, recreate an old clone, rename the 5_7 module or reactivate EngineWire merely because older notes describe it. Use UE 5.9 and built-in MCP here.
- Check `git status -sb`, staged paths, shared asset locks, setup overrides and current editor state. Keep changes local to the task. Coordinate explicit approval for commits and pushes. Never sweep pending content into a commit. Close the editor before pulling, switching or replacing binary assets. An embedded assistant must leave editor restart to the user.
- Shared Unreal binaries require coordination and Git LFS locks before edits. Do not rebuild a shared montage map, reuse an accepted take ID, clear the render queue, replace a rig or publish raw content without checking all affected work. Isolate experiments. Keep reports, media, caches, private paths and recordings out of Git. Use `Saved/` for transient local artifacts.
- Prefer small implementation changes reviewed at checkpoints. Update a tracked job plan in `Docs/plans/` with inputs, outputs, tests, risks and the next action. Attach reproducible evidence, not only conversation memory. Never mark a gate passed from a plan or historical screenshot.
- Keep a strict distinction between ordinary English captions, written ISL gloss, a computed schedule and verified signed output. Do not promise arbitrary automatic translation. Preserve the meaning of specific words, fingerspelling rules and approved exceptions. Ask before changing speed, omission, joining or abbreviation policy. The proposed desktop default caps actual sign speed at 1.5× and allows lag to recover in pauses. Legacy modes differ.
- Protect signing hands, fingers, neck clearance, two-hand relationships and facial cues. Use elbow swing for sleeve-only issues. Report each hand and arm separately, including signing-wrist displacement. Preserve the accepted single-clip neutral stance and steady height. Review exports are 1280×720 at 30 fps. Do not force source FBX sample rates to the export rate.
- Verify with `python -B Docs/diagnostics/probe.py --check`, then the relevant editor, cook, hardware or reviewer test from the selected plan. The probe only compares two existing Python schedules. Use Live Coding for supported C++ iterations in this editor. Coordinate closed-editor builds separately when required.
- The browser extension and Pixel Streaming are deferred. Do not remove shared dependencies without a measured migration and fallback. No external uploading, publishing or messaging unless authorized.

Use [the legacy handover](CLAUDE.md) for domain history and [the UE 5.9 recipe](PIPELINE_UE5_9.md) for trainer recordings. If these conflict with current evidence, document what you observed and preserve unrelated work.
