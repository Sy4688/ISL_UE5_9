# 07 · Bring YouTube into the desktop app

**Owner** — media integration engineer with a content owner. **Entry** — small feasibility test after the media clock contract is defined. Production integration follows [local playback](04_desktop_plan_2026-12-18.md). **Exit G5** — one explicitly supported online flow or a documented no-go. Covers A16. Keep the browser extension and Pixel Streaming out of this milestone.

## Y1 · Split the problem

| Input | Application promise |
|---|---|
| Embeddable URL + reviewed sidecar keyed to that video and revision | Play the official embedded player next to the signer. Verify alignment at start and two later landmarks. |
| Embeddable URL + user-supplied timed text | Validate the association and language. Use [the review path](02_language_plan_2026-12-18.md). English alone is not a reviewed sign lesson. |
| Owner-authorized caption access | Optional later import for content owners. Authenticate separately, list tracks, let the owner select a language and download only with authorization. Handle revocation and quota limits. |
| Public URL without usable timed text | Explain that no matching sign track is available. Offer attach subtitles, choose a supported lesson or watch the original. Never imply that captions visible in the player are available to the app. |
| Disabled embed, unavailable content or blocked client | Explain the issue and offer the original link or a local lesson. Opening the browser does not keep external playback synchronized. |

Google's [caption listing documentation](https://developers.google.com/youtube/v3/docs/captions/list) describes track metadata. [Downloading a track](https://developers.google.com/youtube/v3/docs/captions/download) requires permission to edit the video's captions. Design the initial pilot around publisher-provided lessons. Do not rely on scraping, extracting a stream, recording the player or capturing ad content. Verify the current requirements and permissions again at release.

## Y2 · Feasibility test before building a full feature

- [ ] Use a publisher-approved embeddable test video with supplied timecodes. In a **packaged Windows test**, compare the available Unreal web view with a Windows WebView2 integration if the first cannot satisfy playback, input or identity requirements. Evaluate deployable dependencies, hardware decode, audio focus, resize/DPI behavior, memory and installer cost. Do not commit to a browser framework based only on an editor preview.
- [ ] Load a trusted wrapper that embeds the official [IFrame Player API](https://developers.google.com/youtube/iframe_api_reference). Follow [client identification and embedded player requirements](https://developers.google.com/youtube/terms/required-minimum-functionality). Establish a legitimate application identity and supported Referer handling in the chosen web view. Test error 153 explicitly. Keep the player unobscured, its own controls available and the signing panel beside it. Provide at least 200×200 for the player and room for full controls. Prefer 480×270 or larger for 16:9. Use a deliberate play action.
- [ ] Parse allowlisted HTTPS watch, short and embed URL forms into a validated video identifier. Display which item was matched. Reject unexpected schemes, invalid hosts, arbitrary HTML and unrelated navigation. Validate returned player identity. Only the trusted wrapper may send typed, bounded events with generation, sequence number, sample time, current position, reported rate, state and media ID. Validate sender and message shape. No remote file access, script execution or console bridge.
- [ ] Read `getCurrentTime()` on a measured cadence (begin at 10 Hz) plus state/rate callbacks. Measure round-trip variation and skew versus visible frames. Re-anchor after the player confirms actual time. Detect discontinuities and seeks from successive observations rather than assuming all controls go through the app. Ignore duplicates, stale generations and unconfirmed rate requests. Use the same [session](03_sync_plan_2026-12-18.md) as local playback.
- [ ] Exercise autoplay blocking, user pause, scrubbing, playback changes, native fullscreen, buffering, offline transitions, end screens, restrictions and ads. Do not attempt to suppress player functionality. When the content clock is ambiguous suspend signing with status until the correct video and clock are confirmed. Do not promise precise ad detection. If the web view cannot isolate content timing reliably, restrict the supported catalog or stop the feature.
- [ ] On close, remove handlers, stop background audio and release resources. Disclose online behavior before opening the embed. Do not initialize online components for local-only sessions. If adding account access, use supported desktop authorization, minimal scope, protected credential storage, disconnect and deletion, and a separate policy review. Never ship a client secret.

## Y3 · Proof and decision

Test at beginning, middle and end against an authored cue sheet. Repeat 20 seeks including backward seeks, pause for 30 seconds, simulate network loss, change rate twice and swap videos during load. Include an unavailable URL, wrong sidecar, caption denial and app identity error. Require zero wrong-video or stale signs, no orphaned audio, no overlay intrusion and visible failure states. Target p95 clock disagreement below 250 ms in steady play as a trial budget. Record the observation method and confidence separately from intentional signing lag.

Deliver a go/no-go note with supported combinations, per-device measurements, dependency size, verified permissions, known limits and presentation fallback. **Rollback** by disabling the source adapter and keeping local playback functional. A successful embed is independent of any claim of automatic translation.
