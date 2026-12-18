// Engine-free tests for ISLTimeline (03 S2/S4 edge cases) and ISLLessonSession (03 S3/S4 fake clock).
// Build and run: Tools\cpp\build.cmd run. Exit code 0 means every check passed.

#include "ISLLessonSession.h"
#include "ISLTimeline.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <functional>
#include <string>
#include <vector>

using namespace ISLTimeline;
using namespace ISLLessonSession;

static int GFailures = 0;
static int GChecks = 0;
static const char* GTest = "";

#define EXPECT(Condition) Expect((Condition), #Condition, __LINE__)

static void Expect(bool bOk, const char* What, int Line)
{
	++GChecks;
	if (!bOk)
	{
		++GFailures;
		std::printf("FAIL %s (line %d): %s\n", GTest, Line, What);
	}
}

static FMarks Marks(double Core = 0.8, double Lift = 0.4, double Settle = 0.2)
{
	// m0, s0 = m0 + lift, c0 = s0 + settle, c1 = c0 + core (+ hold trim), d0 = c1 + 0.6, m1 = d0 + 0.5.
	// Most word clips in sign_index.json have s0 == c0 (settle 0): the core starts on reaching signing space.
	FMarks M;
	M.M0 = 0.1;
	M.S0 = M.M0 + Lift;
	M.C0 = M.S0 + Settle;
	M.C1 = M.C0 + Core + 0.1;
	M.D0 = M.C1 + 0.6;
	M.M1 = M.D0 + 0.5;
	M.Length = M.M1 + 0.2;
	return M;
}

static FCueInput Cue(double Start, double End, int Signs, double Core = 0.8, ESignKind Kind = ESignKind::Sign)
{
	FCueInput C;
	C.Start = Start;
	C.End = End;
	for (int I = 0; I < Signs; ++I)
	{
		FSignInput S;
		S.Key = (Kind == ESignKind::Letter ? "l" : "s") + std::to_string(I);
		S.Kind = Kind;
		S.Marks = Marks(Core);
		C.Signs.push_back(S);
	}
	return C;
}

/** Invariants every plan must keep (03 S4): ordered positive cores, unique IDs, bounded rate, sane envelope. */
static void CheckInvariants(const FPlan& Plan, const FPolicy& Policy = FPolicy())
{
	EXPECT(Plan.bOk);
	for (std::size_t I = 0; I < Plan.Events.size(); ++I)
	{
		const FEvent& E = Plan.Events[I];
		EXPECT(E.Index == static_cast<int>(I));
		EXPECT(E.CoreStart < E.CoreEnd && E.CoreEnd <= E.SlotEnd);
		EXPECT(E.Rate >= Policy.MinRate - 1e-12 && E.Rate <= Policy.MaxRate + 1e-12);
		EXPECT(E.PlayStart <= E.CoreStart + 1e-9 && E.PlayEnd >= E.CoreEnd - 1e-9);
		EXPECT(E.ClipStart <= E.ClipCoreStart + 1e-9 && E.ClipEnd >= E.ClipCoreEnd - 1e-9);
		if (!E.bFromRest)
		{
			EXPECT(E.ClipStart >= E.Marks.S0 - 1e-9);
		}
		if (I)
		{
			const FEvent& P = Plan.Events[I - 1];
			EXPECT(E.CoreStart > P.SlotEnd);
			EXPECT(E.Cue >= P.Cue);
			EXPECT(E.bFromRest == P.bToRest);
			if (!E.bFromRest)
			{
				// The crossfade fits the overlap of the two plays (or the shortest blend), never longer than planned.
				const double Overlap = P.PlayEnd - E.PlayStart;
				const double Planned = E.Kind == ESignKind::Letter && P.Kind == ESignKind::Letter ? Policy.LetterBlend : Policy.Blend;
				EXPECT(E.BlendIn > 0.0 && E.BlendIn <= Planned + 1e-12);
				EXPECT(E.BlendIn <= std::max(Overlap, Policy.MinBlend) + 1e-9);
			}
		}
	}
}

static void TimelineTests()
{
	GTest = "timeline";
	{
		const FPlan Plan = Build({});
		EXPECT(Plan.bOk && Plan.Events.empty());
	}
	{
		// Cues without signs are reported, not errors.
		const FPlan Plan = Build({Cue(0, 1, 0), Cue(2, 3, 0)});
		EXPECT(Plan.bOk && Plan.Events.empty() && Plan.Cues.size() == 2);
	}
	{
		// A 16.7 ms core is lengthened to the minimum, never negative.
		FCueInput C = Cue(0, 1, 2);
		C.Signs[0].Marks.C1 = C.Signs[0].Marks.C0 + 0.0167;
		const FPlan Plan = Build({C});
		CheckInvariants(Plan);
		EXPECT(std::abs((Plan.Events[0].ClipCoreEnd - Plan.Events[0].ClipCoreStart) - 0.3) < 1e-12);
	}
	{
		// Negative budget: the next cue starts almost at once. Capped at 1.5, nothing removed, flagged.
		const FPlan Plan = Build({Cue(0, 0.05, 4), Cue(0.05, 1, 2)});
		CheckInvariants(Plan);
		EXPECT(Plan.Events.size() == 6);
		EXPECT(Plan.Cues[0].Reasons & ReasonNoRoom);
		EXPECT(Plan.Events[0].Rate == 1.5);
		EXPECT(Plan.Cues[1].Reasons & ReasonDelayed);
	}
	{
		// Equal timestamps and no gaps.
		const FPlan Plan = Build({Cue(1, 2, 2), Cue(1, 2, 2), Cue(2, 3, 2), Cue(3, 4, 2)});
		CheckInvariants(Plan);
		EXPECT(Plan.Events.size() == 8);
	}
	{
		// Trailing silence: spare time plays at 1x.
		const FPlan Plan = Build({Cue(0, 1, 1), Cue(30, 31, 1)});
		CheckInvariants(Plan);
		EXPECT(Plan.Cues[1].Reasons & ReasonRateFloor);
		EXPECT(Plan.Events[1].Rate == 1.0 && Plan.Events[1].bFromRest);
	}
	{
		// Ten-minute continuous burst: 600 one-second cues of three 0.8 s signs. Bounded rate, lag carried, all kept.
		std::vector<FCueInput> Cues;
		for (int I = 0; I < 600; ++I)
		{
			Cues.push_back(Cue(I, I + 1.0, 3));
		}
		const FPlan Plan = Build(Cues);
		CheckInvariants(Plan);
		EXPECT(Plan.Events.size() == 1800);
		EXPECT(Plan.Cues.back().Lag > 60.0);
	}
	{
		// The same montage repeated gives distinct, ordered events.
		FCueInput C = Cue(0, 3, 3);
		for (FSignInput& S : C.Signs)
		{
			S.Key = "hello";
		}
		const FPlan Plan = Build({C});
		CheckInvariants(Plan);
		EXPECT(Plan.Events.size() == 3 && Plan.Events[2].Index == 2);
	}
	{
		// Final word longer than the video: flagged, the tail is reported, signing is kept.
		FPolicy Policy;
		Policy.MediaDuration = 1.0;
		const FPlan Plan = Build({Cue(0.5, 1.0, 1, 3.0)}, Policy);
		CheckInvariants(Plan, Policy);
		EXPECT(Plan.Events[0].Reasons & ReasonAfterMedia);
		EXPECT(Plan.Tail > 1.0);
	}
	{
		// Known media end replaces the 60 s allowance for the last cue.
		FPolicy Policy;
		Policy.MediaDuration = 3.0;
		const FPlan Plan = Build({Cue(0, 1, 4)}, Policy);
		EXPECT(Plan.Events[0].Rate > 1.0);
		const FPlan Reference = Build({Cue(0, 1, 4)});
		EXPECT(Reference.Events[0].Rate == 1.0);
	}
	{
		// Invalid input yields no partial plan.
		FCueInput Bad = Cue(0, 1, 1);
		Bad.Signs[0].Marks.C1 = Bad.Signs[0].Marks.C0;
		EXPECT(!Build({Cue(0, 1, 1), Bad}).bOk);
		EXPECT(Build({Cue(0, 1, 1), Bad}).Events.empty());
		FCueInput Nan = Cue(0, 1, 1);
		Nan.Signs[0].Marks.S0 = std::nan("");
		EXPECT(!Build({Nan}).bOk);
		EXPECT(!Build({Cue(2, 1, 1)}).bOk);
		FCueInput Empty = Cue(0, 1, 1);
		Empty.Signs[0].Key.clear();
		EXPECT(!Build({Empty}).bOk);
		FPolicy Wild;
		Wild.MaxRate = 9.0;
		EXPECT(!Build({Cue(0, 1, 1)}, Wild).bOk);
	}
	{
		// Readable minimum: a short core is held, and the rate is the lowest that fits.
		FPolicy Policy;
		Policy.MinReadable = 0.6;
		const FPlan Plan = Build({Cue(0, 2, 3, 0.2), Cue(3, 4, 1)}, Policy);
		CheckInvariants(Plan, Policy);
		for (std::size_t I = 0; I < 3; ++I)
		{
			EXPECT(Plan.Events[I].SlotEnd - Plan.Events[I].CoreStart >= 0.6 - 1e-9);
			EXPECT(Plan.Events[I].Reasons & ReasonHoldExtended);
		}
	}
	{
		// Letters show only the formed handshape, with the shorter letter crossfade.
		const FPlan Plan = Build({Cue(0, 2, 4, 0.8, ESignKind::Letter)});
		CheckInvariants(Plan);
		EXPECT(std::abs((Plan.Events[0].ClipCoreEnd - Plan.Events[0].ClipCoreStart) - 0.25) < 1e-12);
		EXPECT(std::abs(Plan.Events[1].BlendIn - 0.18) < 1e-12);
	}
	{
		// Rate eases by at most 0.15 between contiguous cues.
		const FPlan Plan = Build({Cue(0, 0.5, 4), Cue(3.2, 9, 1), Cue(3.3, 9, 1)});
		CheckInvariants(Plan);
		for (std::size_t I = 1; I < Plan.Cues.size(); ++I)
		{
			if (Plan.Cues[I].Signs && Plan.Cues[I - 1].Signs && (Plan.Cues[I].Reasons & ReasonEased))
			{
				EXPECT(std::abs(Plan.Cues[I].Rate - Plan.Cues[I - 1].Rate) <= 0.15 + 1e-12);
			}
		}
	}
	{
		// Deterministic.
		std::vector<FCueInput> Cues = {Cue(0, 1, 3), Cue(1.2, 2, 2), Cue(5, 6, 4, 0.5, ESignKind::Letter)};
		const FPlan A = Build(Cues);
		const FPlan B = Build(Cues);
		EXPECT(A.Events.size() == B.Events.size());
		for (std::size_t I = 0; I < A.Events.size(); ++I)
		{
			EXPECT(A.Events[I].CoreStart == B.Events[I].CoreStart && A.Events[I].PlayStart == B.Events[I].PlayStart);
		}
		EXPECT(FirstUnfinished(A.Events, -1.0) == 0);
		EXPECT(FirstUnfinished(A.Events, A.Events[2].CoreEnd) == 3);
		EXPECT(FirstUnfinished(A.Events, 1e9) == A.Events.size());
	}
}

// --- Session with a fake media clock and a fake avatar -------------------------------------------------------------

struct FAvatarPlay
{
	std::uint32_t Generation = 0;
	int Event = -1;
	double Clip = 0.0;
	double Rate = 1.0;
	bool bPaused = false;
	bool bReported = false;
};

struct FSim
{
	FPlan Plan;
	FSession Session;
	double Wall = 100.0;
	double Hz = 60.0;
	double Position = 0.0;
	double Rate = 1.0;
	EMediaState Media = EMediaState::Playing;
	double Duration = 0.0;
	bool bSendSamples = true;
	bool bSeekFlag = false;
	bool bLoop = false;
	FAvatarPlay Avatar;
	bool bHaveAvatar = false;
	std::vector<FCommand> Log;			// every command
	std::vector<double> LogMedia;		// media position when each command was issued
	std::vector<EMediaState> LogState;	// media state when each command was issued
	std::vector<std::pair<int, double>> Visible;	// event, media position when its core became visible
	int CutCores = 0;	// next sign took over before the previous core (or its planned crossfade point) was shown

	explicit FSim(const FPlan& InPlan, double InDuration) : Plan(InPlan), Duration(InDuration)
	{
		std::vector<FCommand> Out;
		Session.Open(Plan, Wall, Out);
		Apply(Out);
	}

	void Apply(const std::vector<FCommand>& Out)
	{
		for (const FCommand& C : Out)
		{
			Log.push_back(C);
			LogMedia.push_back(Position);
			LogState.push_back(Media);
			switch (C.Type)
			{
			case ECommandType::Play:
				if (bHaveAvatar && !Avatar.bPaused && C.Generation == Avatar.Generation && !C.bReplay && C.Event == Avatar.Event + 1)
				{
					const FEvent& Previous = Plan.Events[static_cast<std::size_t>(Avatar.Event)];
					const FEvent& Following = Plan.Events[static_cast<std::size_t>(C.Event)];
					const double PlannedClip = Previous.ClipStart + (Following.PlayStart - Previous.PlayStart) * Previous.Rate;
					if (Avatar.Clip < std::min(PlannedClip, Previous.ClipCoreEnd) - 1e-6)
					{
						++CutCores;
					}
				}
				Avatar = FAvatarPlay();
				Avatar.Generation = C.Generation;
				Avatar.Event = C.Event;
				Avatar.Clip = C.ClipStart;
				Avatar.Rate = C.Rate;
				// Only a play started past its core start (after navigation) has no onset to report. One that starts
				// exactly at the core (s0 == c0) reports once the avatar has shown it.
				Avatar.bReported = C.ClipStart > Plan.Events[static_cast<std::size_t>(C.Event)].ClipCoreStart + 1e-9;
				bHaveAvatar = true;
				break;
			case ECommandType::Pause:
				Avatar.bPaused = true;
				break;
			case ECommandType::Resume:
				Avatar.bPaused = false;
				break;
			case ECommandType::Stop:
				bHaveAvatar = false;
				break;
			}
		}
	}

	void Step(double Delta)
	{
		Wall += Delta;
		if (Media == EMediaState::Playing)
		{
			Position += Delta * Rate;
			if (Position >= Duration)
			{
				if (bLoop)
				{
					Position = 0.0;
					bLoop = false;
				}
				else
				{
					Position = Duration;
					Media = EMediaState::Ended;
				}
			}
		}
		// The avatar plays the frame that just passed, then reports.
		if (bHaveAvatar && !Avatar.bPaused)
		{
			Avatar.Clip += Delta * Avatar.Rate;
			const FEvent& E = Plan.Events[static_cast<std::size_t>(Avatar.Event)];
			if (!Avatar.bReported && Avatar.Clip >= E.ClipCoreStart)
			{
				Avatar.bReported = true;
				const double Seen = Session.GetState() == EState::Finishing || Session.GetState() == EState::Complete
					? Duration : Session.MediaPosition(Wall) - (Avatar.Clip - E.ClipCoreStart) / Avatar.Rate;
				Session.ReportCoreVisible(Avatar.Generation, Avatar.Event, Seen, Wall);
				Visible.emplace_back(Avatar.Event, Seen);
			}
		}
		std::vector<FCommand> Out;
		if (bSendSamples)
		{
			FMediaSample Sample;
			Sample.ObservedAt = Wall;
			Sample.Position = Position;
			Sample.Rate = Rate;
			Sample.State = Media;
			Sample.bSeekCompleted = bSeekFlag;
			bSeekFlag = false;
			Session.OnSample(Sample, Out);
		}
		Session.Tick(Wall, Out);
		Apply(Out);
	}

	void Run(double Seconds, const std::function<void(FSim&)>& Each = nullptr)
	{
		const int Steps = static_cast<int>(std::lround(Seconds * Hz));
		for (int I = 0; I < Steps; ++I)
		{
			Step(1.0 / Hz);
			if (Each)
			{
				Each(*this);
			}
		}
	}

	void SeekTo(double Target)
	{
		Position = Target;
		bSeekFlag = true;
		if (Media == EMediaState::Ended)
		{
			Media = EMediaState::Playing;
		}
	}

	std::vector<int> Dispatched(std::uint32_t MinGeneration = 0) const
	{
		std::vector<int> Events;
		for (const FCommand& C : Log)
		{
			if (C.Type == ECommandType::Play && C.Generation >= MinGeneration)
			{
				Events.push_back(C.Event);
			}
		}
		return Events;
	}

	bool PlaysOnlyWhileMediaRuns() const
	{
		for (std::size_t I = 0; I < Log.size(); ++I)
		{
			if (Log[I].Type == ECommandType::Play && (LogState[I] == EMediaState::Paused || LogState[I] == EMediaState::Buffering))
			{
				return false;
			}
		}
		return true;
	}

	double MaxPlayRate() const
	{
		double Max = 0.0;
		for (const FCommand& C : Log)
		{
			if (C.Type == ECommandType::Play)
			{
				Max = std::max(Max, C.Rate);
			}
		}
		return Max;
	}
};

static std::vector<int> Range(int First, int Last)
{
	std::vector<int> Out;
	for (int I = First; I < Last; ++I)
	{
		Out.push_back(I);
	}
	return Out;
}

static FPlan LessonPlan(double& Duration)
{
	// A burst, a pause for recovery, letters, a rest gap and a final cue longer than the video.
	std::vector<FCueInput> Cues = {
		Cue(0.5, 1.5, 2), Cue(1.6, 2.4, 3), Cue(2.5, 3.2, 3), Cue(9.0, 10.0, 2),
		Cue(10.2, 11.0, 5, 0.6, ESignKind::Letter), Cue(15.0, 16.0, 1), Cue(19.0, 19.6, 3, 1.2)};
	Duration = 20.0;
	FPolicy Policy;
	Policy.MediaDuration = Duration;
	return Build(Cues, Policy);
}

static bool Ordered(const std::vector<int>& Events)
{
	return std::is_sorted(Events.begin(), Events.end()) && std::adjacent_find(Events.begin(), Events.end()) == Events.end();
}

static void SessionTests()
{
	double Duration = 0.0;
	const FPlan Plan = LessonPlan(Duration);
	CheckInvariants(Plan);
	const int Count = static_cast<int>(Plan.Events.size());

	for (double Hz : {15.0, 30.0, 60.0})
	{
		GTest = Hz == 15.0 ? "steady 15 Hz" : Hz == 30.0 ? "steady 30 Hz" : "steady 60 Hz";
		FSim Sim(Plan, Duration);
		Sim.Hz = Hz;
		Sim.Run(Duration + 8.0);
		EXPECT(Sim.Dispatched() == Range(0, Count));
		EXPECT(Sim.Session.GetState() == EState::Complete);
		EXPECT(Sim.MaxPlayRate() <= 1.5);
		EXPECT(Sim.Session.GetStats().StaleReports == 0);
		EXPECT(Sim.Session.GetStats().CoreVisible == Count);
		EXPECT(Sim.Session.GetStats().Skipped == 0);
		EXPECT(Sim.Session.GetStats().TailSeconds > 0.0);
		// Cores appear on the plan: dispatch error within one frame plus the planned debt of the final burst.
		double WorstOnTime = 0.0;
		for (const auto& [Event, Seen] : Sim.Visible)
		{
			const FEvent& E = Plan.Events[static_cast<std::size_t>(Event)];
			if (E.CoreEnd <= Duration)
			{
				WorstOnTime = std::max(WorstOnTime, std::abs(Seen - E.CoreStart));
			}
		}
		EXPECT(WorstOnTime <= 1.0 / Hz + 1e-6);
		EXPECT(WorstOnTime <= 0.1);
	}

	{
		// Found in the first PIE run (2026-12-18): word clips start their core on reaching signing space, so a
		// coarticulated play has no lift to absorb a late frame. Every core must still be reported, and frame
		// lateness must not accumulate along a long back-to-back run.
		std::vector<FCueInput> Cues;
		for (int I = 0; I < 12; ++I)
		{
			FCueInput C = Cue(0.5 + I * 1.6, 0.5 + I * 1.6 + 1.5, 3);
			for (FSignInput& S : C.Signs)
			{
				S.Marks = Marks(0.5, 0.4, 0.0);
			}
			Cues.push_back(C);
		}
		const FPlan Words = Build(Cues, FPolicy());
		CheckInvariants(Words);
		const int WordCount = static_cast<int>(Words.Events.size());
		// Video7 event 26: the seek landed in the gap, then a frame crossed the
		// onset. Only a seek that actually lands inside a sign may enter it late.
		GTest = "seek just before or inside a word";
		const FEvent& Word = Words.Events[1];
		EXPECT(Word.PlayStart == Word.CoreStart);
		for (double Offset : {-0.01, 0.01})
		{
			FSim Sim(Words, Cues.back().End);
			Sim.SeekTo(Word.CoreStart + Offset);
			Sim.Step(0.0);
			Sim.Step(0.02);
			Sim.Step(0.02);
			EXPECT(Sim.Dispatched() == Range(1, 2));
			EXPECT(Sim.Session.GetStats().CoreVisible == (Offset < 0.0 ? 1 : 0));
		}
		for (double Hz : {15.0, 29.0, 30.0, 60.0})
		{
			GTest = "word signs, no settle";
			FSim Sim(Words, Cues.back().End);
			Sim.Hz = Hz;
			Sim.Run(Cues.back().End + 10.0);
			EXPECT(Sim.Dispatched() == Range(0, WordCount));
			EXPECT(Sim.Session.GetState() == EState::Complete);
			EXPECT(Sim.Session.GetStats().CoreVisible == WordCount);
			EXPECT(Sim.Session.GetStats().MaxDispatchLate <= 1.0 / Hz + 1e-6);
			double Worst = 0.0;
			for (const auto& [Event, Seen] : Sim.Visible)
			{
				Worst = std::max(Worst, std::abs(Seen - Words.Events[static_cast<std::size_t>(Event)].CoreStart));
			}
			EXPECT(Worst <= 1.0 / Hz + 1e-6);
		}
	}

	{
		GTest = "500 ms hitch";
		FSim Sim(Plan, Duration);
		Sim.Run(1.7);
		Sim.Step(0.5);
		Sim.Run(Duration + 8.0);
		EXPECT(Sim.Dispatched() == Range(0, Count));
		EXPECT(Sim.Session.GetState() == EState::Complete);
		EXPECT(Sim.Session.GetStats().MaxDispatchLate <= 0.6);
		// Recovered after the 9 s pause: later cores on time again.
		for (const auto& [Event, Seen] : Sim.Visible)
		{
			const FEvent& E = Plan.Events[static_cast<std::size_t>(Event)];
			if (E.Cue >= 3 && E.CoreEnd <= Duration)
			{
				EXPECT(std::abs(Seen - E.CoreStart) <= 1.0 / 60.0 + 1e-6);
			}
		}
	}

	{
		GTest = "5 s stall";
		FSim Sim(Plan, Duration);
		Sim.Run(2.0);
		Sim.Media = EMediaState::Buffering;
		Sim.Run(5.0);
		const std::size_t DuringStall = Sim.Dispatched().size();
		Sim.Media = EMediaState::Playing;
		Sim.Run(Duration + 8.0);
		EXPECT(Sim.PlaysOnlyWhileMediaRuns());
		EXPECT(DuringStall > 0);
		EXPECT(Sim.Dispatched() == Range(0, Count));
		bool bPaused = false;
		bool bResumed = false;
		for (const FCommand& C : Sim.Log)
		{
			bPaused |= C.Type == ECommandType::Pause;
			bResumed |= C.Type == ECommandType::Resume;
		}
		EXPECT(bPaused && bResumed);
	}

	{
		GTest = "user pause";
		FSim Sim(Plan, Duration);
		Sim.Run(1.2);
		Sim.Media = EMediaState::Paused;
		const std::size_t Before = Sim.Log.size();
		Sim.Run(3.0);
		EXPECT(Sim.Log.size() == Before + 1 && Sim.Log.back().Type == ECommandType::Pause);
		Sim.Media = EMediaState::Playing;
		Sim.Run(Duration + 8.0);
		EXPECT(Sim.Dispatched() == Range(0, Count));
		EXPECT(Sim.PlaysOnlyWhileMediaRuns());
	}

	{
		GTest = "two rapid seeks";
		FSim Sim(Plan, Duration);
		Sim.Run(2.0);
		Sim.SeekTo(12.0);
		Sim.Run(0.1);
		const std::uint32_t Generation = Sim.Session.GetGeneration();
		Sim.SeekTo(9.5);
		Sim.Run(0.05);
		EXPECT(Sim.Session.GetGeneration() > Generation);
		const std::uint32_t Final = Sim.Session.GetGeneration();
		Sim.Run(Duration + 8.0);
		const std::vector<int> Last = Sim.Dispatched(Final);
		EXPECT(Ordered(Last));
		EXPECT(!Last.empty() && Last.back() == Count - 1);
		EXPECT(static_cast<std::size_t>(Last.front()) == FirstUnfinished(Plan.Events, 9.5));
		EXPECT(Sim.Session.GetStats().Skipped > 0);
		// Commands never go back to an older generation.
		std::uint32_t Seen = 0;
		bool bMonotonic = true;
		for (const FCommand& C : Sim.Log)
		{
			bMonotonic &= C.Generation >= Seen;
			Seen = std::max(Seen, C.Generation);
		}
		EXPECT(bMonotonic);
	}

	{
		GTest = "backward loop";
		FSim Sim(Plan, Duration);
		Sim.bLoop = true;
		Sim.Run(Duration + 0.5);
		const std::uint32_t Loop = Sim.Session.GetGeneration();
		Sim.Run(Duration + 8.0);
		const std::vector<int> Second = Sim.Dispatched(Loop);
		EXPECT(Loop > 1);
		EXPECT(Ordered(Second) && !Second.empty() && Second.front() <= 1 && Second.back() == Count - 1);
		EXPECT(Sim.Session.GetState() == EState::Complete);
	}

	for (double Rate : {0.75, 1.25})
	{
		GTest = Rate < 1.0 ? "media rate 0.75" : "media rate 1.25";
		FSim Sim(Plan, Duration);
		Sim.Rate = Rate;
		Sim.Run(Duration / Rate + 10.0);
		EXPECT(Sim.Dispatched() == Range(0, Count));
		EXPECT(Sim.MaxPlayRate() <= 1.5);
		EXPECT(Sim.Session.GetState() == EState::Complete);
		EXPECT(Sim.Session.GetStats().Skipped == 0);
	}

	{
		GTest = "replacement";
		FSim Sim(Plan, Duration);
		Sim.Run(2.0);
		const std::uint32_t Old = Sim.Session.GetGeneration();
		std::vector<FCommand> Out;
		double Other = 0.0;
		const FPlan Replacement = LessonPlan(Other);
		Sim.Session.Open(Replacement, Sim.Wall, Out);
		Sim.Apply(Out);
		// A late report from the old generation is ignored.
		Sim.Session.ReportCoreVisible(Old, 0, Sim.Position, Sim.Wall);
		EXPECT(Sim.Session.GetStats().StaleReports >= 1);
		Sim.Run(Duration + 8.0);
		EXPECT(Sim.Session.GetState() == EState::Complete);
		EXPECT(Ordered(Sim.Dispatched(Old + 1)));
	}

	{
		GTest = "stale clock";
		FSim Sim(Plan, Duration);
		Sim.Run(8.5);
		Sim.bSendSamples = false;
		const std::size_t Before = Sim.Dispatched().size();
		Sim.Run(1.0);
		EXPECT(Sim.Dispatched().size() <= Before + 1);
		bool bStale = false;
		for (const FTrace& T : Sim.Session.GetTrace())
		{
			bStale |= T.Kind == ETraceKind::Stale;
		}
		EXPECT(bStale);
		Sim.bSendSamples = true;
		Sim.Run(Duration + 8.0);
		EXPECT(Sim.Session.GetStats().Skipped == 0);
		EXPECT(Sim.Dispatched().size() == static_cast<std::size_t>(Count));
	}

	{
		GTest = "replay phrase";
		FSim Sim(Plan, Duration);
		Sim.Run(11.0);
		const int Seen = Sim.Dispatched().back();
		const double Target = Sim.Session.RequestReplay();
		EXPECT(Target >= 0.0);
		Sim.SeekTo(Target);
		const std::uint32_t Before = Sim.Session.GetGeneration();
		Sim.Run(Duration + 8.0);
		std::vector<FCommand> Replayed;
		for (const FCommand& C : Sim.Log)
		{
			if (C.Type == ECommandType::Play && C.Generation > Before)
			{
				Replayed.push_back(C);
			}
		}
		const int Cue = Plan.Events[static_cast<std::size_t>(Seen)].Cue;
		EXPECT(!Replayed.empty() && Replayed.front().bReplay);
		EXPECT(!Replayed.empty() && Plan.Events[static_cast<std::size_t>(Replayed.front().Event)].Cue == Cue);
		// The whole phrase replays: at most one frame of lift is skipped to stay on the clock, never the core.
		if (!Replayed.empty())
		{
			const FEvent& First = Plan.Events[static_cast<std::size_t>(Replayed.front().Event)];
			EXPECT(Replayed.front().ClipStart >= First.ClipStart);
			EXPECT(Replayed.front().ClipStart - First.ClipStart <= (1.0 / 60.0 + 1e-9) * First.Rate);
			EXPECT(Replayed.front().ClipStart <= First.ClipCoreStart);
		}
		EXPECT(Sim.Session.GetState() == EState::Complete);
	}

	{
		GTest = "tail pause and stop";
		FSim Sim(Plan, Duration);
		Sim.Run(Duration + 0.1);
		EXPECT(Sim.Session.GetState() == EState::Finishing);
		std::vector<FCommand> Out;
		Sim.Session.SetTailPaused(true, Sim.Wall, Out);
		Sim.Apply(Out);
		const std::size_t Before = Sim.Dispatched().size();
		Sim.Run(2.0);
		EXPECT(Sim.Dispatched().size() == Before);
		Out.clear();
		Sim.Session.SetTailPaused(false, Sim.Wall, Out);
		Sim.Apply(Out);
		Sim.Run(0.3);
		Out.clear();
		Sim.Session.Stop(Sim.Wall, Out);
		Sim.Apply(Out);
		EXPECT(Sim.Session.GetState() == EState::Stopped);
		Out.clear();
		Sim.Session.Stop(Sim.Wall, Out);
		EXPECT(Out.empty());
		const std::size_t AtStop = Sim.Log.size();
		Sim.Run(3.0);
		EXPECT(Sim.Log.size() == AtStop);
	}

	{
		GTest = "open while paused";
		FSim Sim(Plan, Duration);
		Sim.Media = EMediaState::Paused;
		Sim.Run(3.0);
		EXPECT(Sim.Dispatched().empty());
		EXPECT(Sim.Session.GetState() == EState::Paused);
		Sim.Media = EMediaState::Playing;
		Sim.Run(Duration + 8.0);
		EXPECT(Sim.Dispatched() == Range(0, Count));
	}
}

int main()
{
	TimelineTests();
	SessionTests();
	std::printf("%d checks, %d failed\n", GChecks, GFailures);
	return GFailures ? 1 : 0;
}
