# 01 · Make the project reproducible

> **Video 7 (Vivian)** - Follow the [approved lesson workflow](video7_vivian.md) for the gloss clock, new alphabet, A and HE/SHE contacts, [REMEMBER and partial renders](video7_vivian.md#approved-remember-correction-and-selective-rendering), mouth cues, board, bubbles, preview and final render. Apply these exceptions only to this lesson.

**Owner** — repository maintainer with the animation owner. **Entry** — current checkout and read access to editor and Git. **Exit G1** — the same small approved lesson resolves in the working checkout and a clean clone. Both can run on the development PC. Covers A1, A3, A9 and A17. [Sequence and gates](00_master_plan_2026-12-18.md).

## F1 · Reconcile before changing content

- [x] Recorded the initial checkout and reviewed the local path, LFS and setup changes. See the F1 record below.
- [x] Implemented [the read-only doctor](../../Tools/signsaathi_doctor.py) with separate scopes, actionable finding IDs, a checklist and JSON. See [commands](../../README.md#check-the-offline-lesson).
- [x] Checked engine and build settings, storage, package headers, LFS cache, studio actor presence, Body animation binding, montage segments, slot and skeleton, index digest, source pairing, local tools and media metadata. Studio presence does not validate framing or illumination.
- [ ] Establish who owns the 518 candidates. Produce a proposed list with size and dependencies, storage budget and usage approval. Include the rest pose and verified dependencies. Separate authoring rigs and accepted examples from required runtime files. Exclude reruns, raw takes, private videos, generated frames and personal JSON. Inspect references before assuming an excluded folder is optional.
- [ ] Coordinate a reviewed LFS change or versioned private pack with checksums and documented retrieval. Record the pack revision in Git. A small release may still require all hard-referenced montages in the current map. Measure the cook before claiming that a smaller dictionary reduces download size. Only the owner can decide what to share.

### F1 implementation record · 18 December 2026

Baseline `shared-workflow` at `dc3adae` with Git LFS 3.3.0. No staged changes at entry. Existing local work in `.gitattributes`, `.gitignore`, `CLAUDE.md`, `Content/Python/signsaathi_paths.py` and `PIPELINE_UE5_9.md`, plus untracked setup script, plan index and sign assets, remains separate. The local loader honors per-PC paths, the effective filters mark shared assets lockable, and no cached locks were available. No remote lock state was inferred.

Ran the CLI with a freshly exported UE 5.9 snapshot and the existing local index (SHA-256 begins `acf00e416f0b`). The hard dependency walk from Main found 835 project packages including the map. 511 sign dependencies were absent from HEAD, covering rest, 255 clips and 255 montages. The worktree has 518 untracked candidates totalling 846,578,798 bytes. Use JSON for individual sizes and roles. The remaining seven are two rig packages, two trainer packages and three example packages. This is an inventory, not approval to publish.

The standalone Video7 excerpt produced 73 scheduled events, 16 mapped keys, zero skips or drops and 4.885 s of simulated tail. Full lessons failed the conservative preflight in all 24 cases. 23 have at least one unavailable or suspect required sign. Lesson 17 stops at the invalid cue check. The trainer source folder is also missing. The existing timing fixture and 14 unit tests passed. No asset changes or approval decisions were made.

**Next** — review inventory ownership and retrieval with the team. The selected demo can proceed to the L1/L2 cue ledger independently. G1 remains open until a second checkout with approved assets is verified. Rollback of the diagnostic consists of removing its added CLI and tests, restoring the prior snapshot helper, and reverting its documentation and the SRT file-handle cleanup. No content migration is required.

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
