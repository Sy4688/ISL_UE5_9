// Fill out your copyright notice in the Description page of Project Settings.

#include "ISLTimeline.h"

#include <algorithm>
#include <cmath>

namespace ISLTimeline
{
	namespace TimelineDetail
	{
		bool Finite(double Value)
		{
			return std::isfinite(Value);
		}

		/** One sign of a cue with its trimmed core, as isl_schedule.Sign. */
		struct FWork
		{
			const FSignInput* Input = nullptr;
			double C0 = 0.0;
			double C1 = 0.0;

			double Core() const { return C1 - C0; }
		};

		FWork MakeWork(const FSignInput& Sign, const FPolicy& Policy)
		{
			FWork Work;
			Work.Input = &Sign;
			Work.C0 = Sign.Marks.C0;
			Work.C1 = std::max(Sign.Marks.C0 + Policy.MinCore, Sign.Marks.C1 - Policy.HoldTrim);
			if (Sign.Kind == ESignKind::Letter)
			{
				// Fingerspelling flows from handshape to handshape: only the formed shape is shown.
				const double Formed = std::max(Work.C0, Work.C1 - Policy.LetterFormed);
				Work.C0 = std::max(Sign.Marks.S0, Formed - Policy.LetterShow / 2.0);
				Work.C1 = Formed + Policy.LetterShow / 2.0;
			}
			return Work;
		}

		/** Wall seconds the cue's signs take at Rate, readable holds included. */
		double Duration(const std::vector<FWork>& Signs, double Rate, const FPolicy& Policy)
		{
			double Total = 0.0;
			for (std::size_t I = 0; I < Signs.size(); ++I)
			{
				if (I)
				{
					Total += Policy.Travel / Rate;
				}
				Total += std::max(Signs[I].Core() / Rate, Policy.MinReadable);
			}
			return Total;
		}

		/** The reference's rate choice, or the lowest feasible rate when cores have a readable minimum. */
		double ChooseRate(const std::vector<FWork>& Signs, double Room, const FPolicy& Policy, double& Requested)
		{
			if (Policy.MinReadable <= 0.0)
			{
				double Cores = 0.0;
				for (const FWork& Sign : Signs)
				{
					Cores += Sign.Core();
				}
				double Travel = 0.0;
				for (std::size_t I = 1; I < Signs.size(); ++I)
				{
					Travel += Policy.Travel;
				}
				const double Need = Cores + Travel;
				Requested = Room > 0.0 ? Need / Room : Policy.MaxRate;
				return std::min(Policy.MaxRate, std::max(Policy.MinRate, Requested));
			}
			if (Room <= 0.0 || Duration(Signs, Policy.MaxRate, Policy) > Room)
			{
				Requested = Room > 0.0 ? Policy.MaxRate * Duration(Signs, Policy.MaxRate, Policy) / Room : Policy.MaxRate;
				return Policy.MaxRate;
			}
			if (Duration(Signs, Policy.MinRate, Policy) <= Room)
			{
				Requested = Policy.MinRate * Duration(Signs, Policy.MinRate, Policy) / Room;
				return Policy.MinRate;
			}
			// Duration falls as the rate rises; find the slowest rate that fits.
			double Low = Policy.MinRate;
			double High = Policy.MaxRate;
			for (int Step = 0; Step < 60; ++Step)
			{
				const double Mid = 0.5 * (Low + High);
				(Duration(Signs, Mid, Policy) <= Room ? High : Low) = Mid;
			}
			Requested = High;
			return High;
		}

		void Envelope(std::vector<FEvent>& Events, const FPolicy& Policy)
		{
			const std::size_t Count = Events.size();
			std::vector<char> RestAfter(Count, 1);
			std::vector<double> Half(Count, 0.0);
			for (std::size_t I = 0; I + 1 < Count; ++I)
			{
				const FEvent& Sign = Events[I];
				const FEvent& Next = Events[I + 1];
				const double Gap = Next.CoreStart - Sign.SlotEnd;
				const double Full = (Sign.Marks.M1 - Sign.Marks.D0) / Sign.Rate + (Next.Marks.S0 - Next.Marks.M0) / Next.Rate
					+ 2.0 * Policy.RestBlend;
				RestAfter[I] = Gap >= std::max(Policy.RestGap, Full + Policy.RestMargin);
				if (!RestAfter[I])
				{
					const bool bLetters = Sign.Kind == ESignKind::Letter && Next.Kind == ESignKind::Letter;
					Half[I] = 0.5 * Gap + 0.5 * (bLetters ? Policy.LetterBlend : Policy.Blend);
				}
			}
			for (std::size_t I = 0; I < Count; ++I)
			{
				FEvent& Sign = Events[I];
				const double Rate = Sign.Rate;
				Sign.bFromRest = I == 0 || RestAfter[I - 1];
				Sign.bToRest = RestAfter[I] != 0;
				if (Sign.bFromRest)
				{
					// Lift from rest, then the pre-core hold, so the core lands on time.
					Sign.ClipStart = Sign.Marks.M0;
					Sign.PlayStart = Sign.CoreStart - (Sign.ClipCoreStart - Sign.ClipStart) / Rate;
					Sign.BlendIn = Policy.RestBlend;
					Sign.Reasons |= ReasonFromRest;
				}
				else
				{
					// Coarticulated: start in signing space, never further back (the hands would sag).
					Sign.ClipStart = std::max(Sign.Marks.S0, Sign.ClipCoreStart - Half[I - 1] * Rate);
					Sign.PlayStart = Sign.CoreStart - (Sign.ClipCoreStart - Sign.ClipStart) / Rate;
					const bool bLetters = Sign.Kind == ESignKind::Letter && Events[I - 1].Kind == ESignKind::Letter;
					Sign.BlendIn = bLetters ? Policy.LetterBlend : Policy.Blend;
				}
				if (Sign.bToRest)
				{
					Sign.ClipEnd = std::min(Sign.Marks.Length, std::max(Sign.Marks.M1, Sign.ClipCoreEnd));
					Sign.PlayEnd = Sign.SlotEnd + std::max(0.0, Sign.ClipEnd - Sign.ClipCoreEnd) / Rate;
					Sign.Reasons |= ReasonToRest;
				}
				else
				{
					// On into the hold, never into the drop: held at the end of the hold if the gap is longer.
					Sign.ClipEnd = std::min(Sign.ClipCoreEnd + Half[I] * Rate, std::max(Sign.ClipCoreEnd, Sign.Marks.D0));
					Sign.PlayEnd = Sign.SlotEnd + Half[I];
				}
				if (Sign.PlayStart < 0.0)
				{
					Sign.Reasons |= ReasonPrerollBeforeZero;
				}
			}
			// A play that cannot start before signing space overlaps the previous one for less than a full blend.
			// Crossfade only over that overlap, never into the core, with a short minimum.
			for (std::size_t I = 1; I < Count; ++I)
			{
				FEvent& Sign = Events[I];
				if (!Sign.bFromRest)
				{
					const double Overlap = Events[I - 1].PlayEnd - Sign.PlayStart;
					Sign.BlendIn = std::min(Sign.BlendIn, std::max(Overlap, Policy.MinBlend));
				}
			}
		}
	}

	bool ValidMarks(const FMarks& M)
	{
		using TimelineDetail::Finite;
		return Finite(M.M0) && Finite(M.S0) && Finite(M.C0) && Finite(M.C1) && Finite(M.D0) && Finite(M.M1)
			&& Finite(M.Length) && 0.0 <= M.M0 && M.M0 <= M.S0 && M.S0 <= M.C0 && M.C0 < M.C1 && M.C1 <= M.D0
			&& M.D0 <= M.M1 && M.M1 <= M.Length && M.Length < 3600.0;
	}

	FPlan Build(const std::vector<FCueInput>& Cues, const FPolicy& Policy)
	{
		using namespace TimelineDetail;
		FPlan Plan;
		const auto Fail = [&Plan](std::string Why)
		{
			Plan = FPlan();
			Plan.Error = std::move(Why);
			return Plan;
		};

		if (!(Finite(Policy.TargetLag) && Finite(Policy.Travel) && Finite(Policy.RateEase) && Finite(Policy.MinReadable)
			&& Policy.MinRate > 0.0 && Policy.MinRate <= Policy.MaxRate && Policy.MaxRate <= 4.0 && Policy.Travel >= 0.0
			&& Policy.RateEase >= 0.0 && Policy.MinReadable >= 0.0 && Policy.MinCore > 0.0 && Policy.LetterShow > 0.0))
		{
			return Fail("Invalid policy");
		}
		if (static_cast<int>(Cues.size()) > Policy.MaxCues)
		{
			return Fail("Too many cues");
		}

		// Validate first: an invalid input never yields a partial plan.
		std::size_t Total = 0;
		for (std::size_t CueIndex = 0; CueIndex < Cues.size(); ++CueIndex)
		{
			const FCueInput& Cue = Cues[CueIndex];
			if (!Finite(Cue.Start) || !Finite(Cue.End) || Cue.Start < 0.0 || Cue.End < Cue.Start)
			{
				return Fail("Cue " + std::to_string(CueIndex + 1) + ": invalid times");
			}
			for (const FSignInput& Sign : Cue.Signs)
			{
				if (Sign.Key.empty() || !ValidMarks(Sign.Marks))
				{
					return Fail("Cue " + std::to_string(CueIndex + 1) + ": invalid marks for '" + Sign.Key + "'");
				}
			}
			Total += Cue.Signs.size();
			if (Total > static_cast<std::size_t>(Policy.MaxEvents))
			{
				return Fail("Too many sign events");
			}
		}

		// The next cue with signs, found once in a reverse pass.
		std::vector<int> Following(Cues.size(), -1);
		for (int Next = -1, CueIndex = static_cast<int>(Cues.size()) - 1; CueIndex >= 0; --CueIndex)
		{
			Following[CueIndex] = Next;
			if (!Cues[CueIndex].Signs.empty())
			{
				Next = CueIndex;
			}
		}

		Plan.Events.reserve(Total);
		Plan.Cues.reserve(Cues.size());
		double Cursor = -1e9;			// earliest time the next core may start
		bool bHavePrevious = false;
		double PreviousRate = 1.0;
		for (std::size_t CueIndex = 0; CueIndex < Cues.size(); ++CueIndex)
		{
			const FCueInput& Cue = Cues[CueIndex];
			FCueReport& Report = Plan.Cues.emplace_back();
			Report.Cue = static_cast<int>(CueIndex);
			Report.Start = Cue.Start;
			Report.Want = Cue.Start + Policy.TargetLag;
			if (CueIndex && Cue.Start < Cues[CueIndex - 1].Start)
			{
				Report.Reasons |= ReasonOutOfOrder;
			}
			if (Cue.Signs.empty())
			{
				continue;
			}

			std::vector<FWork> Signs;
			Signs.reserve(Cue.Signs.size());
			for (const FSignInput& Sign : Cue.Signs)
			{
				Signs.push_back(MakeWork(Sign, Policy));
			}

			const double Want = Report.Want;
			const int NextCue = Following[CueIndex];
			double Until = 0.0;
			if (NextCue >= 0)
			{
				Until = Cues[NextCue].Start + Policy.TargetLag;
			}
			else if (Policy.MediaDuration >= 0.0)
			{
				Until = std::max(Cue.End, Policy.MediaDuration);
			}
			else
			{
				Until = std::max(Cue.End, Want + Policy.FinalAllowance);
			}
			double Time = bHavePrevious ? std::max(Want, Cursor + Policy.Travel) : Want;
			const double Tail = NextCue >= 0 ? Policy.Travel : 0.0;
			const double Room = Until - Time - Tail;

			double Requested = 0.0;
			double Rate = ChooseRate(Signs, Room, Policy, Requested);
			if (Room <= 0.0)
			{
				Report.Reasons |= ReasonNoRoom;
			}
			if (Requested > Policy.MaxRate)
			{
				Report.Reasons |= ReasonRateCapped;
			}
			else if (Requested < Policy.MinRate)
			{
				Report.Reasons |= ReasonRateFloor;
			}
			if (bHavePrevious && Time - Cursor < Policy.ContiguousGap)
			{
				// Straight on from the previous cue: change speed gradually, within the allowed range.
				const double Eased = std::min(std::max(Rate, PreviousRate - Policy.RateEase), PreviousRate + Policy.RateEase);
				if (Eased != Rate)
				{
					Report.Reasons |= ReasonEased;
				}
				Rate = std::min(Policy.MaxRate, std::max(Policy.MinRate, Eased));
			}
			if (Time > Want)
			{
				Report.Reasons |= ReasonDelayed;
			}

			for (std::size_t I = 0; I < Signs.size(); ++I)
			{
				if (I)
				{
					Time += Policy.Travel / Rate;
				}
				const FWork& Work = Signs[I];
				FEvent& Event = Plan.Events.emplace_back();
				Event.Index = static_cast<int>(Plan.Events.size()) - 1;
				Event.Cue = static_cast<int>(CueIndex);
				Event.Unit = Work.Input->Unit;
				Event.Key = Work.Input->Key;
				Event.Kind = Work.Input->Kind;
				Event.Marks = Work.Input->Marks;
				Event.ClipCoreStart = Work.C0;
				Event.ClipCoreEnd = Work.C1;
				Event.Rate = Rate;
				Event.CoreStart = Time;
				Time += Work.Core() / Rate;
				Event.CoreEnd = Time;
				if (Policy.MinReadable > Work.Core() / Rate)
				{
					Time = Event.CoreStart + Policy.MinReadable;
					Event.Reasons |= ReasonHoldExtended;
				}
				Event.SlotEnd = Time;
				Event.Reasons |= Report.Reasons & (ReasonDelayed | ReasonRateCapped | ReasonEased | ReasonNoRoom);
				if (Policy.MediaDuration >= 0.0 && Event.CoreEnd > Policy.MediaDuration)
				{
					Event.Reasons |= ReasonAfterMedia;
				}
			}
			const FEvent& First = Plan.Events[Plan.Events.size() - Signs.size()];
			Report.Signs = static_cast<int>(Signs.size());
			Report.FirstCore = First.CoreStart;
			Report.Lag = First.CoreStart - Want;
			Report.Requested = Requested;
			Report.Rate = Rate;
			Cursor = Time;
			bHavePrevious = true;
			PreviousRate = Rate;
		}

		Envelope(Plan.Events, Policy);
		Plan.bOk = true;
		if (!Plan.Events.empty())
		{
			Plan.LastCoreEnd = Plan.Events.back().CoreEnd;
			for (const FEvent& Event : Plan.Events)
			{
				Plan.End = std::max(Plan.End, Event.PlayEnd);
			}
			if (Policy.MediaDuration >= 0.0)
			{
				Plan.Tail = Plan.LastCoreEnd - Policy.MediaDuration;
			}
		}
		return Plan;
	}

	std::size_t FirstUnfinished(const std::vector<FEvent>& Events, double Position)
	{
		// Cores are ordered and disjoint, so CoreEnd increases with the index.
		const auto Found = std::upper_bound(Events.begin(), Events.end(), Position,
			[](double Value, const FEvent& Event) { return Value < Event.CoreEnd; });
		return static_cast<std::size_t>(Found - Events.begin());
	}
}
