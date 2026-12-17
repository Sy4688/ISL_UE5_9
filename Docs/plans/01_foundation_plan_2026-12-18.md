# 01 · Make the project reproducible

**Owner** — repository maintainer with the animation owner. **Entry** — current checkout and read access to editor and Git. **Exit G1** — the same small approved lesson resolves in the working checkout and a clean clone. Both can run on the development PC. Covers A1, A3, A9 and A17. [Sequence and gates](00_master_plan_2026-12-18.md).

## F1 · Reconcile before changing content

- [ ] Save the starting branch, base, staged and unstaged paths, Git LFS version and filtered inventory from [the audit](../Audit.md#repeat-the-audit). Read the open map and controller, avoid modifying it. Establish whether the pending shared workflow has landed. Review `Tools/Setup-Clone.ps1`, local JSON precedence, lockable attributes and ignore rules together. Do not absorb a collaborator's changes into a product commit.
- [ ] Create a read-only doctor with separate results for **authoring**, **player source**, **selected lesson** and **release**. Give each result a stable finding ID, severity, scope, item ID, next action and exit code. A missing trainer directory can block reimport while leaving playback usable. Include `--json` for automation and a plain checklist for Saranya.
- [ ] Check engine association and target versions, project root, free working space, LFS pointers and missing objects, active map, rest pose, correct Body animation class, slot, skeleton compatibility, expected camera and lighting, required packages, source IDs, index digest, resolved paths and FFmpeg/ffprobe for export. Report local file presence without exposing personal paths in a shared report. Never rewrite config during a check.
- [ ] Establish who owns the 518 candidates. Produce a proposed list with size and dependencies, storage budget and usage approval. Include the rest pose and verified dependencies. Separate authoring rigs and accepted examples from required runtime files. Exclude reruns, raw takes, private videos, generated frames and personal JSON. Inspect references before assuming an excluded folder is optional.
- [ ] Coordinate a reviewed LFS change or versioned private pack with checksums and documented retrieval. Record the pack revision in Git. A small release may still require all hard-referenced montages in the current map. Measure the cook before claiming that a smaller dictionary reduces download size. Only the owner can decide what to share.

## F2 · Give each playable variant one identity

Build a generated player manifest from `sign_index.json` plus an explicit review ledger. Keep the full research index intact. Use package names for authoring and stable IDs in the lesson. Generate normalized runtime lookup keys once. Reject collisions unless the alias is explicitly approved. Treat `vowel` and `vowels` as a review case. Profiles of the same word for different meanings need separate IDs.

| Record | Minimum fields and validation |
|---|---|
| Pack | Schema major/minor, content revision, supported player range, language, policy version, package digest and review ledger revision. Digest the canonical payload excluding its digest field. |
| Entry | Stable sign ID, written forms, normalized key, chosen variant ID, asset reference, actual montage target and skeleton, source hash, approval state and supported presentation modes. |
| Motion | Sample rate as numerator/denominator, length, m0/s0/c0/c1/d0/m1 in source seconds, effective rate scale, hand use, transition margins, reviewer overrides with reasons. |
| Alias or fallback | Source form, target ID or explicit spelling plan, reviewer, scope and reason. No unknown fallback pose. |
| Review | Separate source consent, translation approval, captured motion review and packaged presentation review. A revision invalidates dependent approvals only. Private identity details stay outside the public pack. |

- [ ] Validate finite ordered marks `0 ≤ m0 ≤ s0 ≤ c0 < c1 ≤ d0 ≤ m1 ≤ length`, compare actual length within one source frame, and flag suspiciously short cores or near-empty movement for human review. Accept a stationary handshape if reviewed. Detect inconsistent rows sharing a path. Reject unsupported multi-segment or rate-scaled montages until remapping is implemented. Test with duplicate normalized names and two different selections for the same key.
- [ ] Produce a diff with statuses missing file, unresolved pointer, missing key, target mismatch, stale marks, unreviewed, ready. Resolve the seven variant conflicts and the `my` case first. Quarantine suspect entries. Approve a complete subset and report its size separately from the research dictionary.
- [ ] Generate in a temporary directory, compare bytes across two runs, validate dependencies in the editor and in a staged build, then promote atomically. Retain the last good pack. A wrong major version, missing dependency or altered pack must produce a recoverable error before playback. A plain checksum detects drift. Use a trusted signature for externally updated packs.
- [ ] Have runtime and authoring select the same approved entries. Avoid an all-at-once `make_montages` rebuild. Generate only reviewed changes into scratch packages, compare referencers, lock touched shared binaries, then update the map under review. Test cache invalidation after a manifest change and a failed read.

## F3 · Shared working loop

1. On the next offline setup window, close the editor before switching branches, pulling or replacing assets. Check the effective remote and team agreement. Run LFS setup with native exit-code checks. Verify the local override is ignored and loaded in this revision. For an older checkout without the override, use local environment paths or wait for the workflow change. Never rewrite the shared config for one machine.
2. Open a clean clone with the approved pack on the development PC. Check a neutral stance and a known sign visibly before batch processing. Check the live map against the doctor. Record results including any compiler warnings with project impact. Intentionally withhold a required clip in a disposable copy and verify the exact finding. Repeat on other hardware during the later pilot.
3. Give each job a run ID, inputs and dependency hashes. Cache on SRT, media identity, planner, policy, manifest, rig, avatar, bake settings, engine version and output integrity. A changed caption or updated glove take must invalidate its downstream plans and renders. Reuse validated outputs only.
4. CI on every text change runs the stock Python check, documentation links, schema/fixture validation and detection of machine paths or leaked local files. A designated Windows runner performs editor validation and clean cook on demand. Pin prerequisites, avoid printing private inputs and scope LFS downloads to the job.

**Accept** when all entries in the chosen release resolve identically in both clones and in the cook, no unsupported dependency silently falls back, and every known missing item has an owner or explicit exclusion. Capture the doctor result, pack hash and cold-start clip check. **Rollback** by reverting the generated reference and reinstalling the previous verified pack with the editor closed. Do not reset an unrelated workspace.
