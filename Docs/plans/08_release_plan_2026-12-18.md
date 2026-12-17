# 08 · Test, package and hand over a Windows release

**Owner** — release engineer and Saranya as acceptance coordinator. **Entry** — tests start with [01](01_foundation_plan_2026-12-18.md). Release follows [04](04_desktop_plan_2026-12-18.md), [05](05_motion_plan_2026-12-18.md) and [06](06_performance_plan_2026-12-18.md). [07](07_youtube_plan_2026-12-18.md) is optional for an offline milestone. **Exit G6** — installable, tested, recoverable build with truthful release notes. Covers A13–A15 and A17.

## R1 · Make failures cheap to catch

| Stage | Run | Block on |
|---|---|---|
| Every change | Stock Python probe and text/schema checks. Add pure C++ automation tests for cue parsing, matching, event accounting, planner, clock and cancellation. Validate contracts against common fixtures. | Silent loss, inconsistent units, wrong order, missing provenance, unexpected fixture differences. |
| Content change | Manifest validator, source consent and hash, references, variant review, affected lesson rebuild and collision report. Exercise an intentionally incomplete scratch pack. | Missing cooked dependency, unsupported montage layout, invisible signing, broken fallback or unreviewed substitution. |
| Windows development build | Automated local open, seek, pause, rate, end, stop, reopen, quality switch, keyboard navigation. Inject decode failure, long captions, stale callbacks, malformed bundles and a missing sign. | Crash, hang, stale sign, wrong audio, hidden failure or user data lost. |
| Release candidate | Clean Shipping cook, clean Windows install under standard user, no editor or authoring tools, no network for offline path, both supported GPU tiers, 30-minute loop and rollback. | Inaccessible controls, missing content, startup failure, misleading mode labels or an unresolved critical review issue. |
| Optional online release | Provider identity, permitted video, unauthorized captions, blocked embedding, pause/ad/network tests and privacy review. | Online regression or inability to fail closed. Disable online feature if it cannot qualify. |

Use synthetic fixtures in Git and permissioned examples on controlled test machines. Include no speech, rapid dialogue, silence, intentional repeated words, one-hand and two-hand contact, missing signs, letter bursts, numbers, questions, negation and a final phrase past media end. Compare semantic events and sampled frames. Avoid brittle pixel-exact tests across GPUs.

## R2 · Build the distributable

1. Keep `Tools/PackageDemo.ps1` as the old demo reference. Its current archive path is replaced, so do not use it as release storage. Build into a validated, fresh versioned directory on a Windows runner with the editor closed. Resolve the correct engine, record toolchain, commit, pack, config and cook hashes. Stop on native failures. Do a full build/cook for release. Reject stale `-SkipCook` output.
2. First produce a Development diagnostic build, then clean Win64 Shipping. Check `Config/DefaultGame.ini` map allowlist, required player map, staged SignData, media permissions, texture limits, dependency exclusions, fonts, optional language packs and content manifests. Remove debug inputs, absolute source paths, credentials and raw FBXs from release output. Inspect loose files and verify signatures or integrity before loading. Verify no dependency on a developer drive.
3. Test the launcher name, DX11 fallback where qualified, prerequisite installer location and clean boot offline. Verify actual processes, listening ports and network requests. Check Pixel Streaming, remote control, Live Link, nDisplay, bundled browser and error reporting. Never infer network behavior just because no web server is visible. Confirm the app handles missing media components gracefully.
4. Provide an internal versioned ZIP with checksums, build ID, quick start, known limitations, supported machines and matching sample. After internal QA add a signed Windows installer with user-writable settings, optional content location, repair and uninstall. Test non-admin installs, paths containing spaces and Unicode, low disk space, cancellation, older settings migration and repeated launches.
5. Keep a last-known-good build and matching pack. Verify signed update metadata and package integrity before switching versions. Stage side by side, run smoke checks, and restore the previous pair on failure. Allow manual offline update first. Ask before removing learner data. Review runtime, asset, actor likeness, recording, font, codec, video, subtitle and distribution permissions with the responsible owner before external release. No external upload from this plan.

## R3 · Accessible evaluation with people

Start with one engineering rehearsal and a small formative pilot. Invite fluent Deaf ISL users and an educator through the owner. Offer an accessible briefing and feedback method, consent and a way to stop. Do not require camera recordings or identifying information. Test unaided understanding first, then show captions to separate sign quality from caption support. Use equivalent alternate prompts to reduce memorization. Compare the same content at matched rates and record order.

| Participant | Tasks | Evidence |
|---|---|---|
| Saranya / new operator | Set up from the current README, run the doctor, inspect a candidate FBX, explain a missing variant and recover a previous pack. | Time to first sign, manual steps, unclear instructions and any missing files. |
| Learner / fluent signer | Follow the sample muted, identify who did what, answer a negation and number question, replay the last signed phrase and find a bookmarked word. | Per-cue correctness, unclear transitions, effort, preference and independent completion. |
| Reviewer / teacher | Identify a mistranslation in a draft, edit, preview, approve, export and reopen. | Correction time, missed ambiguities, preservation of approval history. |
| Laptop tester | Cold start, continuous playback, seek both ways, power-mode change, resize, fallback and relaunch. | Hardware, versions, actual profile, frame and clock measurements, legibility and recovery. |

Do not report a small pilot as population-level accuracy. Record sample size and uncertainty. Treat reversed meaning, missing negation or quantity, unreadable fingers, wrong active clip, broken consent boundary, lost data and crashes as blockers. Track less severe issues with owner, workaround and target release.

## R4 · Evidence for release

- [ ] Attach a concise dashboard with measured values, denominators, device and run IDs. Include source-group dispositions, visible onset lag, dispatch error, final tail, observed speed, frame times, cold start, installation sizes, reviewer findings and open defects. Put projections in a separate column. Report missing tests explicitly.
- [ ] Store private traces, footage and raw logs outside Git. Export only opt-in, redacted diagnostics with build, pack, anonymized cue ID, status codes, timing and profile. Omit URLs, tokens, raw text, filenames and user paths by default. Test with unique canary text. Provide clear/reset controls.
- [ ] Rehearse the [manager walkthrough](../Brief.html) with a local backup, state which parts are prepared, and demonstrate a failed input with recovery. Verify new-user docs against the actual installer. Obtain recorded reviewer and release-owner decisions.
- [ ] Update README, issue list, release notes, plan gates and the next-agent handoff in the same change. A build is releasable only for the capabilities that passed. **Rollback drill** — break a disposable update, verify the old build and lesson still open, then confirm bookmarks and settings survived.
