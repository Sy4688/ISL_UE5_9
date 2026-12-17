# 04 · Build the Windows lesson player

**Owner** — desktop and UX engineer with learner feedback. **Entry** — mock session now, [03](03_sync_plan_2026-12-18.md) for playback. **Exit G3** — a learner opens a reviewed lesson, follows it, replays a difficult phrase and returns to the same place without a console. Covers A5, A7, A12 and A13.

## D1 · Product boundary

Start with the existing Win64 Unreal project, C++ session and UMG. Keep Vivian, the studio and current packaged demo as a regression path. A desktop user needs a Windows build and approved content. Editor Python, FBX tools and FFmpeg stay on the authoring machine. Use a distinct player surface and a development toggle until the new route passes. Avoid an engine/module rename during this work.

```text
Home → Open sample / Local video + captions / Reviewed lesson
       → Validate source, timing, coverage and required pack
       → Watch ↔ Study a phrase → Resume
       → End summary / Continue later / Report an issue
       → Optional online source only after the embed gate
```

- [ ] Add a session owner whose lifetime survives a widget rebuild and ends on explicit close. Bind a player view model to state changes. Keep `AISLController` responsible for validated montage actions and observed animation position. Extract legacy network bindings into an optional adapter after dependency tests. Do not use `OnMessageReceived` as a local method bus.
- [ ] Prove one approved local media format in a cooked build first. Try MP4 with H.264 video and AAC audio. Add MediaAssets dependencies only as required. Test the selected Unreal media backend on both GPUs for play, audio, position, frame presentation, rate, seek precision, buffering and end behavior. Log unsupported formats and give a useful conversion suggestion to authors. Do not make viewers install a codec bundle.
- [ ] Prototype UMG video via a media texture on the left. Preserve the avatar's effective pixel size and camera framing on the right by constraining the scene view or using a dedicated composition. Verify projection and post-process at every layout. Avoid a second full-scene capture unless profiled. One audio path, no double decode for thumbnails.
- [ ] Offer a packaged-build-compatible file picker with accessible typed path alternative. Avoid editor-only dependencies. Import read-only files into a temporary candidate, cancel previous opens, resolve relative bundle media within the selected root and reject unsafe path traversal or oversized input. Verify media identity, duration, language, pack and lesson revision before playback. Support long paths, spaces, Unicode, missing drives and read-only folders.

## D2 · Screen and interaction design

| Screen | What the learner sees and can do |
|---|---|
| Home | One primary “Play sample lesson” action, “Open video and captions”, recent lessons with clear-history control, settings. Show “Works offline” only for verified local bundles. Hide unfinished features. |
| Preview | Duration, language, caption type, reviewed status, missing items with cue numbers and how to fix them. Offer captions-only when a gloss is unavailable. Clearly label any prepared fallback video. |
| Watch | At 1280×720, start with a 60/40 split above a dedicated caption/transport band. Video fits without stretching. Avatar framed above the head and below lowest active hand. Toggle side, sign emphasis or video emphasis. Keep controls and text outside both signing space and online player. |
| Reading strip | English follows the source. Optional gloss and the highlighted **current sign** follow actual signing. Distinguish with labels and shape, not color alone. Show the whole fingerspelled word with letter progress. When lag grows, use “Finishing previous phrase” instead of a flashing warning. |
| Study | Select the active signed phrase, replay in context, loop a difficult section, bookmark, or see an approved vocabulary entry with an example. Save the original cursor and return to it. Clearly separate practice from continuous playback. |
| Finish | Wait for the final sign. Offer replay, saved phrases and one optional issue report tied to cue, clip and build. Let the learner preview and remove report fields before export. |

- [ ] Implement **P0** sample, local open, preview, play/pause, seek, replay signed phrase, stop, volume/mute, fullscreen/windowed, caption controls, quality, keyboard focus and errors. Make the first session usable offline without sign-in.
- [ ] Implement **P1** transcript search, click-to-seek, A–B loops aligned to phrase boundaries, optional pause between phrases, bookmarks and resume keyed by media+lesson revision. Store locally with a private-session option. If the file moved, offer relink after identity verification.
- [ ] Implement **P2** practice deck from bookmarks, teacher-authored comprehension checks, searchable sign dictionary, lesson collections, opt-in offline packs, local progress summary and teacher correction export. Prioritize by learner observations. Do not score signing proficiency using unvalidated pose metrics.

## D3 · Input, access and failure handling

Use Space for play/pause, arrows for navigation when transport owns focus, R for replay, B for bookmark, C for captions and F for fullscreen. Escape closes a dialog or exits fullscreen before offering exit. Disable conflicting legacy hotkeys during editing, inside the online view or when unsupported. Offer a shortcut guide and visible equivalents. No keyboard trap. Update the old unconditional Escape binding and remove test avatar switching from the normal user path.

Use clear accessible names, visible focus, logical Tab order, high contrast themes, adjustable text size and spacing, reduced UI motion and independent caption/background contrast. Keep the signer visible throughout. Test actual Windows screen reader behavior for buttons, status changes and dialogs without announcing every frame. Test with audio muted and without a mouse. At narrow widths stack or prioritize the signer. Test at 100/150/200% scale, long text and window resizing. Avoid mirrored signs when moving the panel.

| Failure | Recovery |
|---|---|
| Corrupt, stale or mismatched lesson | Keep prior session, show offending item and offer replace/relink. |
| Device lost, severe frame stalls | Pause at a safe point, offer a tested lighter profile or available prepared lesson, restore the cue after confirmation. |
| Missing gloss or unsupported content | Show source captions with status and a route to import reviewed text. Never show a frozen signer as active interpretation. |
| Sleep, minimize, audio-device change | Suspend local playback by default, reacquire position on restore and expose resume. Suppress obsolete callbacks. |

**Accept** — a fresh user can complete sample → pause → seek → repeat signed phrase → resume → finish on keyboard alone with no setup. Run 20 reopen/stop cycles, verify no overlapping audio, unseen stale phrase or growing delegate count, and no debug text. Capture 720p30 review evidence plus an issue log. **Rollback** by switching the default entry route back to the existing demo and keeping local user data versioned.
