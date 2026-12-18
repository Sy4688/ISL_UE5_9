// Fill out your copyright notice in the Description page of Project Settings.

#include "ISLLessonSession.h"

#include <algorithm>
#include <cmath>

namespace ISLLessonSession
{
	FSession::FSession(const FSettings& InSettings)
		: Settings(InSettings)
	{
	}

	void FSession::Record(ETraceKind Kind, int Event, double Wall, double Media, double Planned)
	{
		if (Trace.size() < Settings.MaxTrace)
		{
			Trace.push_back({Kind, Generation, Event, Wall, Media, Planned});
		}
	}

	std::uint32_t FSession::Open(const ISLTimeline::FPlan& InPlan, double Now, std::vector<FCommand>& Out)
	{
		++Generation;
		++Stats.Generations;
		StopActive(Out);
		Plan = InPlan;
		State = EState::Ready;
		bHaveSample = false;
		bStaleRecorded = false;
		Next = 0;
		Active = -1;
		HandoverAt = Avatar;
		bReconstruct = true;
		bTailPaused = false;
		MediaEnd = 0.0;
		ReplayCue = -1;
		bReplayNext = false;
		LastSeen = -1;
		Record(ETraceKind::Open, -1, Now, 0.0, 0.0);
		return Generation;
	}

	bool FSession::IsFresh(double Now) const
	{
		return !bHaveSample || Last.State != EMediaState::Playing || Now - Last.ObservedAt <= Settings.StaleAfter;
	}

	double FSession::MediaPosition(double Now) const
	{
		if (!bHaveSample)
		{
			return 0.0;
		}
		if (Last.State == EMediaState::Playing && IsFresh(Now))
		{
			return Last.Position + std::max(0.0, Now - Last.ObservedAt) * Last.Rate;
		}
		return Last.Position;
	}

	double FSession::ClockPosition(double Now) const
	{
		if (State == EState::Finishing || State == EState::Complete)
		{
			return MediaEnd + (Avatar - TailAnchor);
		}
		return MediaPosition(Now);
	}

	void FSession::StopActive(std::vector<FCommand>& Out)
	{
		if (Active >= 0)
		{
			FCommand Command;
			Command.Type = ECommandType::Stop;
			Command.Generation = Generation;
			Command.Event = Active;
			Out.push_back(Command);
			Active = -1;
		}
	}

	void FSession::Seek(double Position, double Now, bool bPlaying, std::vector<FCommand>& Out)
	{
		++Generation;
		++Stats.Generations;
		StopActive(Out);
		Record(ETraceKind::Seek, -1, Now, Position, 0.0);
		const std::vector<ISLTimeline::FEvent>& Events = Plan.Events;
		if (ReplayCue >= 0)
		{
			// An explicitly requested replay restarts the whole phrase, even if the seek landed inside it.
			const auto First = std::find_if(Events.begin(), Events.end(),
				[this](const ISLTimeline::FEvent& Event) { return Event.Cue >= ReplayCue; });
			Next = static_cast<std::size_t>(First - Events.begin());
			bReconstruct = false;
			bReplayNext = true;
			Record(ETraceKind::Replay, static_cast<int>(Next), Now, Position, Next < Events.size() ? Events[Next].PlayStart : 0.0);
			ReplayCue = -1;
		}
		else
		{
			const std::size_t Target = ISLTimeline::FirstUnfinished(Events, Position);
			for (std::size_t Index = Next; Index < Target; ++Index)
			{
				++Stats.Skipped;
				Record(ETraceKind::Skip, static_cast<int>(Index), Now, Position, Events[Index].CoreStart);
			}
			Next = Target;
			// A seek into a gap must not trim the next sign if a later frame
			// crosses its onset. Reconstruct only an already-started play.
			bReconstruct = Target < Events.size() && Position > Events[Target].PlayStart;
			bReplayNext = false;
		}
		HandoverAt = Avatar;
		bTailPaused = false;
		if (State == EState::Finishing || State == EState::Complete)
		{
			State = bPlaying ? EState::Playing : EState::Paused;
		}
	}

	void FSession::OnSample(const FMediaSample& Sample, std::vector<FCommand>& Out)
	{
		if (State == EState::Idle || State == EState::Stopped || !std::isfinite(Sample.Position)
			|| !std::isfinite(Sample.ObservedAt) || !std::isfinite(Sample.Rate) || Sample.Position < 0.0)
		{
			return;
		}
		const bool bFirst = !bHaveSample;
		bool bJump = Sample.bSeekCompleted;
		if (!bFirst && !bJump)
		{
			// A clock that disagrees with its own extrapolation was moved without telling us.
			const double Predicted = Last.State == EMediaState::Playing
				? Last.Position + std::max(0.0, Sample.ObservedAt - Last.ObservedAt) * Last.Rate
				: Last.Position;
			bJump = std::abs(Sample.Position - Predicted) > Settings.Discontinuity;
		}
		Last = Sample;
		bHaveSample = true;
		bStaleRecorded = false;

		const bool bPlaying = Sample.State == EMediaState::Playing;
		if (bFirst || bJump)
		{
			Seek(Sample.Position, Sample.ObservedAt, bPlaying, Out);
		}

		const auto SendToActive = [this, &Out](ECommandType Type)
		{
			if (Active >= 0)
			{
				FCommand Command;
				Command.Type = Type;
				Command.Generation = Generation;
				Command.Event = Active;
				Out.push_back(Command);
			}
		};
		switch (Sample.State)
		{
		case EMediaState::Playing:
			if (State == EState::Paused || State == EState::Buffering)
			{
				SendToActive(ECommandType::Resume);
				Record(ETraceKind::Resume, Active, Sample.ObservedAt, Sample.Position, 0.0);
				State = EState::Playing;
			}
			else if (State == EState::Ready)
			{
				State = EState::Playing;
			}
			break;
		case EMediaState::Paused:
		case EMediaState::Buffering:
		{
			const EState Held = Sample.State == EMediaState::Paused ? EState::Paused : EState::Buffering;
			if (State == EState::Playing)
			{
				SendToActive(ECommandType::Pause);
				Record(ETraceKind::Pause, Active, Sample.ObservedAt, Sample.Position, 0.0);
				State = Held;
			}
			else if (State == EState::Ready || State == EState::Paused || State == EState::Buffering)
			{
				State = Held;
			}
			break;
		}
		case EMediaState::Ended:
			if (State == EState::Playing || State == EState::Paused || State == EState::Buffering || State == EState::Ready)
			{
				if (State == EState::Paused || State == EState::Buffering)
				{
					SendToActive(ECommandType::Resume);
				}
				MediaEnd = Sample.Position;
				TailAnchor = Avatar;
				bTailPaused = false;
				State = EState::Finishing;
				Record(ETraceKind::Finishing, Active, Sample.ObservedAt, Sample.Position, 0.0);
			}
			break;
		}
	}

	void FSession::Tick(double Now, std::vector<FCommand>& Out)
	{
		const double Delta = bTicked ? std::max(0.0, Now - LastTick) : 0.0;
		LastTick = Now;
		bTicked = true;
		const bool bAvatarRuns = State == EState::Playing || (State == EState::Finishing && !bTailPaused);
		if (bAvatarRuns)
		{
			Avatar += Delta;
		}

		if (State == EState::Playing)
		{
			if (!IsFresh(Now))
			{
				// Do not guess where a silent clock is. The active sign keeps playing; nothing new starts.
				if (!bStaleRecorded)
				{
					Record(ETraceKind::Stale, -1, Now, Last.Position, 0.0);
					bStaleRecorded = true;
				}
				return;
			}
			TryDispatch(MediaPosition(Now), Now, Out);
		}
		else if (State == EState::Finishing && !bTailPaused)
		{
			TryDispatch(MediaEnd + (Avatar - TailAnchor), Now, Out);
			if (Next >= Plan.Events.size() && (Active < 0 || Avatar >= ActiveEnd))
			{
				Stats.TailSeconds = std::max(0.0, Avatar - TailAnchor);
				State = EState::Complete;
				Record(ETraceKind::Complete, Active, Now, MediaEnd + Stats.TailSeconds, 0.0);
			}
		}
	}

	void FSession::TryDispatch(double Position, double Now, std::vector<FCommand>& Out)
	{
		const std::vector<ISLTimeline::FEvent>& Events = Plan.Events;
		if (Next >= Events.size())
		{
			return;
		}
		const ISLTimeline::FEvent& Event = Events[Next];
		if (Position < Event.PlayStart || (Active >= 0 && Avatar < HandoverAt))
		{
			return;
		}

		// Right after a seek, start where the plan has this sign now. A frame late, still before the core, also
		// start where the plan is, so frame steps never accumulate. Otherwise a late sign plays whole.
		const double Late = Position - Event.PlayStart;
		double Offset = 0.0;
		double Credit = 0.0;	// planned media seconds of lateness the next handover takes back
		if (bReconstruct && Late > 0.0)
		{
			Offset = std::min(Position, Event.CoreEnd) - Event.PlayStart;
		}
		else
		{
			Stats.MaxDispatchLate = std::max(Stats.MaxDispatchLate, Late);
			if (Late > 0.0 && Late <= Settings.CatchUp && Event.ClipStart + Late * Event.Rate <= Event.ClipCoreStart)
			{
				Offset = Late;
			}
			else if (Late > 0.0)
			{
				// No lift to skip (most word clips start their core on reaching signing space). Play the sign whole
				// and take the lateness back at the next handover, so frame steps never accumulate along a run.
				Credit = std::min(Late, Settings.CatchUp);
			}
		}
		bReconstruct = false;

		const double Rate = std::min(Event.Rate, Settings.MaxSignRate);
		const double Scale = Event.Rate / Rate;		// avatar seconds per planned media second
		FCommand Command;
		Command.Type = ECommandType::Play;
		Command.Generation = Generation;
		Command.Event = Event.Index;
		Command.ClipStart = std::min(Event.ClipStart + Offset * Event.Rate, Event.ClipCoreEnd);
		Command.Rate = Rate;
		Command.BlendIn = Event.BlendIn;
		Command.bReplay = bReplayNext;
		bReplayNext = false;
		Out.push_back(Command);
		Record(ETraceKind::Dispatch, Event.Index, Now, Position, Event.PlayStart);
		++Stats.Dispatched;

		const double Started = Event.PlayStart + Offset;
		Active = Event.Index;
		ActiveAt = Avatar;
		ActiveEnd = ActiveAt + std::max(0.0, Event.PlayEnd - Started) * Scale;
		HandoverAt = ActiveAt;
		if (Next + 1 < Events.size())
		{
			// Keep the planned overlap into a coarticulated sign. Before a sign from rest, only the core (and any
			// readable hold) must finish, so debt is recovered in the gap instead of being carried on.
			const ISLTimeline::FEvent& Following = Events[Next + 1];
			// The credit only shortens the transition after the core; it never cuts into the core or a readable
			// hold that the plan itself lets finish.
			const double Planned = std::max(0.0, Following.PlayStart - Started);
			const double Shown = std::max(0.0, Event.SlotEnd - Started);
			const double Due = Following.bFromRest ? std::min(Planned, Shown) : Planned;
			HandoverAt += std::max(Due - Credit, std::min(Due, Shown)) * Scale;
		}
		LastSeen = Event.Index;
		++Next;
	}

	double FSession::RequestReplay()
	{
		if (LastSeen < 0 || State == EState::Stopped || State == EState::Idle)
		{
			return -1.0;
		}
		const int Cue = Plan.Events[static_cast<std::size_t>(LastSeen)].Cue;
		const auto First = std::find_if(Plan.Events.begin(), Plan.Events.end(),
			[Cue](const ISLTimeline::FEvent& Event) { return Event.Cue == Cue; });
		ReplayCue = Cue;
		return std::max(0.0, std::min(Plan.Cues[static_cast<std::size_t>(Cue)].Start, First->PlayStart));
	}

	void FSession::SetTailPaused(bool bPaused, double Now, std::vector<FCommand>& Out)
	{
		if (State != EState::Finishing || bPaused == bTailPaused)
		{
			return;
		}
		bTailPaused = bPaused;
		if (Active >= 0)
		{
			FCommand Command;
			Command.Type = bPaused ? ECommandType::Pause : ECommandType::Resume;
			Command.Generation = Generation;
			Command.Event = Active;
			Out.push_back(Command);
		}
		Record(bPaused ? ETraceKind::Pause : ETraceKind::Resume, Active, Now, MediaEnd + (Avatar - TailAnchor), 0.0);
	}

	void FSession::Stop(double Now, std::vector<FCommand>& Out)
	{
		if (State == EState::Stopped)
		{
			return;
		}
		++Generation;
		++Stats.Generations;
		StopActive(Out);
		State = EState::Stopped;
		Record(ETraceKind::Stop, -1, Now, MediaPosition(Now), 0.0);
	}

	void FSession::ReportCoreVisible(std::uint32_t ReportGeneration, int Event, double Position, double Now)
	{
		if (ReportGeneration != Generation || Event < 0 || Event >= static_cast<int>(Plan.Events.size()))
		{
			++Stats.StaleReports;
			Record(ETraceKind::Stale, Event, Now, Position, 0.0);
			return;
		}
		++Stats.CoreVisible;
		Record(ETraceKind::CoreVisible, Event, Now, Position, Plan.Events[static_cast<std::size_t>(Event)].CoreStart);
	}
}
