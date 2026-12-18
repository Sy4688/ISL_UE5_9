// Reads a plain-text plan input on stdin and prints ISLTimeline::Build output, for Tools/test_timeline_oracle.py.
//   policy <TargetLag|MinRate|MaxRate|RateEase|Travel|MinReadable|MediaDuration> <value>
//   cue <start> <end>
//   sign <S|L> <key> <m0> <s0> <c0> <c1> <d0> <m1> <length>
// Output: "ok <events>", then "event ..." and "cue ..." lines, or "error <why>".

#define _CRT_SECURE_NO_WARNINGS

#include "ISLTimeline.h"

#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

int main()
{
	ISLTimeline::FPolicy Policy;
	std::vector<ISLTimeline::FCueInput> Cues;
	char Line[4096];
	while (std::fgets(Line, sizeof(Line), stdin))
	{
		char Word[64] = {};
		if (std::sscanf(Line, "%63s", Word) != 1)
		{
			continue;
		}
		if (!std::strcmp(Word, "policy"))
		{
			char Name[64] = {};
			double Value = 0.0;
			if (std::sscanf(Line, "%*s %63s %lf", Name, &Value) != 2)
			{
				std::printf("error bad policy line\n");
				return 2;
			}
			const std::string Key = Name;
			if (Key == "TargetLag") Policy.TargetLag = Value;
			else if (Key == "MinRate") Policy.MinRate = Value;
			else if (Key == "MaxRate") Policy.MaxRate = Value;
			else if (Key == "RateEase") Policy.RateEase = Value;
			else if (Key == "Travel") Policy.Travel = Value;
			else if (Key == "MinReadable") Policy.MinReadable = Value;
			else if (Key == "MediaDuration") Policy.MediaDuration = Value;
			else
			{
				std::printf("error unknown policy %s\n", Name);
				return 2;
			}
		}
		else if (!std::strcmp(Word, "cue"))
		{
			ISLTimeline::FCueInput& Cue = Cues.emplace_back();
			if (std::sscanf(Line, "%*s %lf %lf", &Cue.Start, &Cue.End) != 2)
			{
				std::printf("error bad cue line\n");
				return 2;
			}
		}
		else if (!std::strcmp(Word, "sign"))
		{
			char Kind[8] = {};
			char Key[256] = {};
			ISLTimeline::FSignInput Sign;
			ISLTimeline::FMarks& M = Sign.Marks;
			if (Cues.empty() || std::sscanf(Line, "%*s %7s %255s %lf %lf %lf %lf %lf %lf %lf", Kind, Key, &M.M0, &M.S0, &M.C0,
				&M.C1, &M.D0, &M.M1, &M.Length) != 9)
			{
				std::printf("error bad sign line\n");
				return 2;
			}
			Sign.Key = Key;
			Sign.Kind = Kind[0] == 'L' ? ISLTimeline::ESignKind::Letter : ISLTimeline::ESignKind::Sign;
			Cues.back().Signs.push_back(Sign);
		}
	}

	const ISLTimeline::FPlan Plan = ISLTimeline::Build(Cues, Policy);
	if (!Plan.bOk)
	{
		std::printf("error %s\n", Plan.Error.c_str());
		return 1;
	}
	std::printf("ok %zu\n", Plan.Events.size());
	for (const ISLTimeline::FEvent& E : Plan.Events)
	{
		std::printf("event %d %d %s %.17g %.17g %.17g %u %.17g %.17g %.17g %.17g %d %d %.17g\n", E.Index, E.Cue, E.Key.c_str(),
			E.CoreStart, E.CoreEnd, E.Rate, E.Reasons, E.PlayStart, E.PlayEnd, E.ClipStart, E.ClipEnd, E.bFromRest ? 1 : 0,
			E.bToRest ? 1 : 0, E.BlendIn);
	}
	for (const ISLTimeline::FCueReport& C : Plan.Cues)
	{
		std::printf("cue %d %d %.17g %.17g %u\n", C.Cue, C.Signs, C.Rate, C.Lag, C.Reasons);
	}
	return 0;
}
