# 02 · From timed text to reviewed ISL

**Owner** — language engineer paired with a Deaf ISL reviewer and a lesson author. **Entry** — synthetic fixtures immediately, approved inventory from [01](01_foundation_plan_2026-12-18.md) for signing. **Exit G2a** — every cue and meaning-bearing span is accounted for, and source text, gloss and playback are distinguishable. Covers A2, A3 and A8.

**Confirmed input** — The interpreter manually produced the ISL gloss. There is no automated conversion logic. For G2a, use the supplied material, L1/L2 and the relevant L4 checks. L3 is a future design. Matching words to animations cannot by itself convey ISL grammar, spatial references and facial cues.

## First lesson intake

1. Pair one permitted local video with the interpreter's original gloss and its English cue times. Accept existing bilingual subtitles or separate files. For untimed gloss, have the author align phrases against the video and confirm boundaries. Preserve the original text and ordering. Never assume two files line up by row number.
2. Store a private source copy and record `glossOrigin = interpreter_manual`, source revision, media identity and cue IDs. Keep any normalized lookup forms separate. A word that lacks a clip still exists in the original gloss.
3. Produce a side-by-side preview with English, exact interpreter gloss, resolved signs, spellings and unresolved units. Compare the complete output with the supplied gloss before accepting it. Record corrections as new revisions. Review avatar clarity separately from the interpreter's translation.
4. Ship the verified local cue data with the video and matching sign pack. No translation service or model is required. English-only input stays captions-only until a gloss is provided.

## L1 · Parse with explicit input modes

- [ ] Offer prepared bilingual SRT (English lines plus final gloss), gloss-only, English SRT, English WebVTT and a versioned reviewed lesson file. Show a three-cue preview and ask the author to confirm ambiguous roles. Never infer a translation from the last line of ordinary captions. Preserve the original bytes or a private source hash, text, line breaks and cue IDs for correction.
- [ ] Implement one normalized cue model in the runtime. Extend `ISLSubtitles` behind an adapter so legacy callers keep their behavior for comparison. Normalize line endings, BOM, milliseconds and metadata. Interpret VTT identifiers, timing settings, NOTE/STYLE/REGION and inline spans deliberately. Use plain displayed text, never execute markup. Bound file size, cue count, nesting, timestamps and expansion. Use a structured error with cue number and recovery.
- [ ] Handle overlapping speakers as separate cues and flag unresolved signed order. Deduplicate rolling caption windows only by an explicit reviewed edit. Preserve repeated instructional words and numbers. Do not drop a numeric-only line as a counter without structural evidence. Reject end ≤ start and negative or invalid timestamps, report empty inputs, missing translation and media mismatch. Keep a valid session running on failed replacement.
- [ ] Use integer milliseconds at file boundaries and double precision seconds internally. A cue includes `id, startMs, endMs, sourceText, sourceLanguage, glossUnits[], status, provenance, revision`. Each unit links one or more source spans to a concept, display label, lexical ID or spelling, and optional non-manual and spatial markers. Support many-to-many alignment and an explicit explanation for an unexpressed span.

## L2 · Resolve against what ships

1. Normalize for lookup without losing display text or punctuation intent. Use NFC, case handling and an approved form table. Preserve unsupported scripts and flag them for review. Use longest approved phrases first, separate name/number handling, then vetted aliases. Test unambiguous key joins such as `i m` and preserve literal teaching splits `it s` and `we re`. Audit broad aliases, plural stripping and `don t → not` with reviewers. A match can change the grammar under instruction.
2. Distinguish lesson topic, proper noun, date, quantity, abbreviation and ordinary vocabulary. Resolve digits and mixed strings without erasing a suffix. For a missing specific Latin word, plan every available letter with a visible word label and linked source span. If any required letter is missing, offer an unresolved cue for review. Bound expansion and explain failure. Never assign a generic gesture.
3. Preserve the existing reviewed lesson policy for explicit general-word exemptions and long words spelled fully twice, then by initial. Track counts over the entire lesson, including after a seek. Detect conflicting initials and surface them to the author. For new subject matter require review of these conventions. Seek approval before changing omission, abbreviation, joining or speed rules. Do not automatically apply teaching-specific exemptions to unrestricted English.
4. Produce one disposition per span or span group with its source indices, direct sign, reviewed alias, spelling, approved abbreviation, documented exemption or unresolved reason. Also report the number of generated animation events separately. A ten-letter spelling is one resolved group. Use weighted counts by lesson to rank new recording requests by total time spent spelling and instances blocked.

## L3 · Future assisted conversion after the offline pilot

- [ ] Treat this as new development. Start by confirming which interpreter-authored material is permitted for evaluation or training. Permission to play a lesson does not establish permission to train on it. Define a replaceable `DraftGloss(cues, context, domain, lexiconRevision)` interface with provenance and uncertainty reasons. Keep machine drafts separate from the original manual gloss.
- [ ] Start offline with reviewed sentence and phrase memory scoped to the teaching domain. Retrieve exact approved matches with provenance. Let a reviewer define templates with typed slots for names and numbers. Require explicit review when a slot changes meaning, when context changes or if non-manual cues are unsupported. Unknown sentences stay English with an editable draft or a clear unsupported state.
- [ ] Build a local review surface with English, editable gloss units, timing, playable preview, unknowns, alternative variants, and source anchors. Support split and merge with undo, compare against the previous version, replay around a correction, and export a versioned lesson. A source edit invalidates affected translations. Lock approved units and keep a diff for reviewer decisions.
- [ ] Later evaluate a local translator or separately supplied service behind the same interface on held-out lessons split by lesson and speaker. Compare with phrase memory on the same examples. Include context for negation, questions, referents, direction, topic and number. Preserve names, quantities and grammatical teaching targets. Validate structured output against known IDs and flag unsupported facial, role or spatial requirements. Allow a reviewed continuous take when isolated clips cannot convey meaning. Do not send captions to a remote provider by default.
- [ ] Label outcomes **Reviewed**, **Draft**, **Partial** or **Captions only**. In learner mode default to reviewed material. A draft preview can be enabled by a reviewer with a persistent label. Do not sell a token coverage score as translation quality.

## L4 · Evaluation and stop conditions

| Fixture | Required outcome |
|---|---|
| Wrapped English, VTT with settings, BOM, no blank separator, number-only dialogue, empty file | Preserve the complete source or show a precise unsupported-format error. No invented gloss. |
| `they re my friend`, `it s`, `we re`, `elder sister` | Approved joins only, no loss of `my`. Verify spelling against a pack without the selected variant. |
| `2026`, `unit42`, apostrophes, accented names, non-Latin text, very long unknown | Preserve every source character, explain unrepresentable units. No silent skip or partial spelling. |
| Repeated term across a seek, two terms sharing an initial, new lesson | Deterministic approved abbreviations, ambiguity warning, fresh lesson counters. |
| Same sentence with and without negation, different actor or number | Separate reviewer decisions and contrastive comprehension questions. Unsupported distinctions block the reviewed label. |

Report exact source coverage, direct-sign rate, spelling burden in seconds, unresolved groups, reviewed minutes per author-hour, corrections per 100 groups and critical meaning errors. Have fluent reviewers watch without the English first, then compare intended meaning and rate naturalness, handshape, transition and facial clarity. Resolve disagreements with a second reviewer. Gate the demo on zero unresolved required spans and no open critical meaning errors for that lesson. **Rollback** to the last approved lesson and phrase memory. Keep new drafts editable.
