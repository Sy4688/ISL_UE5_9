// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

// Transport session for the desktop lesson path (Docs/plans/03_sync_plan_2026-12-18.md, S3).
// Standard C++ only, like ISLTimeline: a media adapter feeds samples, the owner calls Tick, and the session answers
// with typed avatar commands. It never reads level time. Tools/cpp/test_clock_core.cpp drives it with a fake clock.
//
// Rules:
// - One clock: media samples (position, rate, state, observation time). Positions are extrapolated only between
//   fresh Playing samples; a stale clock suspends dispatch.
// - At most one sign starts per Tick, in plan order. A late sign plays whole and keeps its planned spacing to the
//   sign before it, so debt is carried and recovered in gaps, never by skipping or by playing faster than planned.
// - The avatar clock advances only while the montage plays (not while paused or buffering).
// - A seek, replay, replacement or stop bumps the generation. Reports from an older generation are ignored.
// - At media end the remaining signs finish on a tail clock that respects pause, then the session completes.

#include "ISLTimeline.h"

#include <cstdint>
#include <vector>

namespace ISLLessonSession
{
	enum class EMediaState : std::uint8_t
	{
		Playing,
		Paused,
		Buffering,
		Ended,
	};

	/** What the media adapter observed. ObservedAt is a monotonic wall clock in seconds. */
	struct FMediaSample
	{
		double ObservedAt = 0.0;
		double Position = 0.0;
		double Rate = 1.0;
		EMediaState State = EMediaState::Paused;
		bool bSeekCompleted = false;	// the adapter confirms a seek it performed
	};

	enum class EState : std::uint8_t
	{
		Idle,
		Ready,
		Playing,
		Paused,
		Buffering,
		Finishing,
		Complete,
		Stopped,
	};

	enum class ECommandType : std::uint8_t
	{
		Play,		// start Event from ClipStart at Rate, crossfading over BlendIn
		Pause,		// freeze the active montage
		Resume,
		Stop,		// blend the active montage out to the rest pose
	};

	struct FCommand
	{
		ECommandType Type = ECommandType::Stop;
		std::uint32_t Generation = 0;
		int Event = -1;
		double ClipStart = 0.0;
		double Rate = 1.0;
		double BlendIn = 0.0;
		bool bReplay = false;
	};

	enum class ETraceKind : std::uint8_t
	{
		Open,
		Dispatch,		// Media: clock when sent; Planned: the event's PlayStart
		CoreVisible,	// Media: clock when the adapter saw the core; Planned: CoreStart
		Pause,
		Resume,
		Seek,			// Media: destination
		Replay,			// Event: first event of the replayed phrase
		Skip,			// Event: passed over by explicit navigation
		Stale,			// a report from an older generation, or a stale media clock
		Finishing,
		Complete,
		Stop,
	};

	struct FTrace
	{
		ETraceKind Kind = ETraceKind::Open;
		std::uint32_t Generation = 0;
		int Event = -1;
		double Wall = 0.0;
		double Media = 0.0;
		double Planned = 0.0;
	};

	struct FSettings
	{
		double Discontinuity = 0.5;		// clock disagreement (s) treated as a seek the app did not perform
		double StaleAfter = 0.5;		// a Playing clock without samples for this long is not extrapolated
		double MaxSignRate = 1.5;		// hard cap on the montage rate, whatever the plan says
		double CatchUp = 0.1;			// a sign sent this late (one slow frame) starts where the plan is now, if still before its core
		std::size_t MaxTrace = 200000;
	};

	struct FStats
	{
		int Dispatched = 0;
		int CoreVisible = 0;
		int Skipped = 0;			// by explicit navigation only
		int StaleReports = 0;
		int Generations = 0;
		double MaxDispatchLate = 0.0;	// media seconds after PlayStart a sign was sent (debt), excluding seeks
		double TailSeconds = 0.0;		// signing after media end
	};

	class FSession
	{
	public:
		explicit FSession(const FSettings& InSettings = FSettings());

		/** Replaces the plan (already built and validated). Stops the previous generation's sign. */
		std::uint32_t Open(const ISLTimeline::FPlan& InPlan, double Now, std::vector<FCommand>& Out);

		/** Feeds the media clock. Detects pause, resume, buffering, seeks and the end. */
		void OnSample(const FMediaSample& Sample, std::vector<FCommand>& Out);

		/** Advances the avatar and tail clocks and starts at most one due sign. */
		void Tick(double Now, std::vector<FCommand>& Out);

		/** The phrase of the sign seen last starts again: returns the media position to seek to, or -1. */
		double RequestReplay();

		/** Pauses or resumes signing after media end (the media itself can no longer pause). */
		void SetTailPaused(bool bPaused, double Now, std::vector<FCommand>& Out);

		/** Ends the session. Safe to call twice. */
		void Stop(double Now, std::vector<FCommand>& Out);

		/** The adapter saw Event's core start. Ignored unless Generation is current. */
		void ReportCoreVisible(std::uint32_t ReportGeneration, int Event, double Position, double Now);

		/** Media position now, extrapolated from the last fresh sample. */
		double MediaPosition(double Now) const;

		/** The clock signs are timed against: the media position, or after media end the tail clock. */
		double ClockPosition(double Now) const;

		EState GetState() const { return State; }
		std::uint32_t GetGeneration() const { return Generation; }
		int GetActiveEvent() const { return Active; }
		int GetNextEvent() const { return static_cast<int>(Next); }
		const ISLTimeline::FPlan& GetPlan() const { return Plan; }
		const std::vector<FTrace>& GetTrace() const { return Trace; }
		const FStats& GetStats() const { return Stats; }

	private:
		void Record(ETraceKind Kind, int Event, double Wall, double Media, double Planned);
		void Seek(double Position, double Now, bool bPlaying, std::vector<FCommand>& Out);
		void StopActive(std::vector<FCommand>& Out);
		void TryDispatch(double Position, double Now, std::vector<FCommand>& Out);
		bool IsFresh(double Now) const;

		FSettings Settings;
		ISLTimeline::FPlan Plan;
		EState State = EState::Idle;
		std::uint32_t Generation = 0;

		FMediaSample Last;
		bool bHaveSample = false;
		bool bStaleRecorded = false;

		double LastTick = 0.0;
		bool bTicked = false;
		double Avatar = 0.0;			// seconds the avatar's montage has played in this session

		std::size_t Next = 0;
		int Active = -1;
		double ActiveAt = 0.0;			// avatar clock when Active started
		double ActiveEnd = 0.0;			// avatar clock when Active is back at rest or handed over
		double HandoverAt = 0.0;		// avatar clock before which the next sign may not start
		bool bReconstruct = true;		// the next dispatch may start mid-sign (after a seek)
		bool bTailPaused = false;
		bool bReplayNext = false;		// the next dispatch starts a requested replay

		double MediaEnd = 0.0;
		double TailAnchor = 0.0;		// avatar clock at media end
		int ReplayCue = -1;				// phrase to restart on the next confirmed seek
		int LastSeen = -1;				// last event whose core was dispatched

		std::vector<FTrace> Trace;
		FStats Stats;
	};
}
