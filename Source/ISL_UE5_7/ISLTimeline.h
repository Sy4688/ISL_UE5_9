// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

// Pure planner for the desktop lesson path (Docs/plans/03_sync_plan_2026-12-18.md, S1/S2).
// Standard C++ only: no engine types, file access or ticking, so Tools/cpp builds and tests it outside Unreal.
// With the default policy it reproduces Content/Python/isl_schedule.py plan() (the reference), checked by
// Tools/test_timeline_oracle.py. All times are seconds on the lesson's media clock unless named otherwise.

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace ISLTimeline
{
	enum class ESignKind : std::uint8_t
	{
		Sign,
		Letter,		// a fingerspelled letter: only the formed handshape is shown
	};

	/** A clip's marks in clip seconds, as in Content/SignData/sign_index.json. */
	struct FMarks
	{
		double M0 = 0.0;		// hands leave rest
		double S0 = 0.0;		// hands reach signing space
		double C0 = 0.0;		// sign core starts
		double C1 = 0.0;		// sign core ends (0.3 s into the final hold)
		double D0 = 0.0;		// hold ends, hands start down
		double M1 = 0.0;		// back at rest
		double Length = 0.0;
	};

	struct FSignInput
	{
		std::string Key;
		ESignKind Kind = ESignKind::Sign;
		FMarks Marks;
		int Unit = -1;			// caller's source unit, carried into the event for tracing
	};

	struct FCueInput
	{
		double Start = 0.0;
		double End = 0.0;
		std::vector<FSignInput> Signs;
	};

	struct FPolicy
	{
		double TargetLag = 0.25;		// a cue's first core starts this long after the cue (isl_schedule.LAG)
		double MinRate = 1.0;			// never slower than recorded
		double MaxRate = 1.5;			// never faster; lag is preferred over rushing
		double RateEase = 0.15;			// largest rate change between contiguous cues
		double ContiguousGap = 1.0;		// a cue starting less than this after the previous core end is contiguous
		double Travel = 0.12;			// recorded seconds between two cores, counted once at a boundary
		double HoldTrim = 0.10;			// seconds taken off the kept hold
		double MinCore = 0.30;			// a core is at least this long in clip seconds after trimming
		double LetterShow = 0.25;		// clip seconds of a letter shown around its formed handshape
		double LetterFormed = 0.20;		// the letter is formed this long before its core end
		double MinReadable = 0.0;		// wall seconds each core stays visible at least; 0 = reference behaviour
		double MediaDuration = -1.0;	// known media length; below 0 uses the reference's 60 s allowance
		double FinalAllowance = 60.0;	// reference: the last cue may run on this long after it wants to start
		// Playback envelope (isl_schedule.segments for one montage play per sign).
		double Blend = 0.30;
		double LetterBlend = 0.18;
		double MinBlend = 0.06;			// shortest crossfade when a play cannot start earlier
		double RestGap = 1.6;
		double RestBlend = 0.35;
		double RestMargin = 0.3;
		int MaxCues = 10000;
		int MaxEvents = 50000;
	};

	/** Why an event or cue was timed as it was. Bit flags. */
	enum EReason : std::uint32_t
	{
		ReasonNone = 0,
		ReasonDelayed = 1u << 0,		// the cue's first core starts after it wanted to (previous signing ran on)
		ReasonRateCapped = 1u << 1,		// the cue needed more than MaxRate
		ReasonRateFloor = 1u << 2,		// the cue had spare time; played at MinRate
		ReasonEased = 1u << 3,			// the rate was limited by RateEase
		ReasonNoRoom = 1u << 4,			// no time before the next cue at all
		ReasonHoldExtended = 1u << 5,	// the core was held to MinReadable
		ReasonFromRest = 1u << 6,
		ReasonToRest = 1u << 7,
		ReasonPrerollBeforeZero = 1u << 8,	// the lift would start before media time 0
		ReasonAfterMedia = 1u << 9,		// the core ends after the known media end
		ReasonOutOfOrder = 1u << 10,	// the cue starts before the previous cue
	};

	struct FEvent
	{
		int Index = 0;					// unique and ordered within a plan
		int Cue = 0;
		int Unit = -1;
		std::string Key;
		ESignKind Kind = ESignKind::Sign;
		FMarks Marks;					// original clip marks
		double ClipCoreStart = 0.0;		// core in clip seconds after trimming (and letter centring)
		double ClipCoreEnd = 0.0;
		double Rate = 1.0;				// effective sign speed, MinRate..MaxRate
		double CoreStart = 0.0;			// planned visible core on the media clock
		double CoreEnd = 0.0;
		double SlotEnd = 0.0;			// CoreEnd, or later when the hold is extended to MinReadable
		bool bFromRest = true;
		bool bToRest = true;
		double PlayStart = 0.0;			// one montage play: media time it starts...
		double PlayEnd = 0.0;			// ...and ends (hand-over midpoint or back at rest)
		double ClipStart = 0.0;			// clip seconds at PlayStart
		double ClipEnd = 0.0;			// clip seconds the play is held at, at most
		double BlendIn = 0.0;			// crossfade seconds into this play
		std::uint32_t Reasons = ReasonNone;
	};

	struct FCueReport
	{
		int Cue = 0;
		int Signs = 0;
		double Start = 0.0;				// the cue's own start
		double Want = 0.0;				// Start + TargetLag
		double FirstCore = 0.0;
		double Lag = 0.0;				// FirstCore - Want (0 when on time)
		double Requested = 0.0;			// rate the cue needed before clamping and easing
		double Rate = 0.0;
		std::uint32_t Reasons = ReasonNone;
	};

	struct FPlan
	{
		bool bOk = false;
		std::string Error;				// set when bOk is false; no events are returned then
		std::vector<FEvent> Events;
		std::vector<FCueReport> Cues;	// one per input cue, also for cues without signs
		double LastCoreEnd = 0.0;
		double End = 0.0;				// last PlayEnd: the avatar is back at rest
		double Tail = 0.0;				// LastCoreEnd - MediaDuration when the media length is known, else 0
	};

	/** True if the marks are finite and ordered 0 <= M0 <= S0 <= C0 < C1 <= D0 <= M1 <= Length. */
	bool ValidMarks(const FMarks& Marks);

	/** Builds the complete, immutable plan. Deterministic: the same input gives the same output. */
	FPlan Build(const std::vector<FCueInput>& Cues, const FPolicy& Policy = FPolicy());

	/** Index of the first event whose core has not ended at Position (binary search), or Events.size(). */
	std::size_t FirstUnfinished(const std::vector<FEvent>& Events, double Position);
}
