// Fill out your copyright notice in the Description page of Project Settings.


#include "ISLSubtitles.h"

#include "Internationalization/Regex.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace ISLSubtitles
{
	namespace
	{
		/** "HH:MM:SS,mmm" to seconds; 0 if Text holds no timestamp. */
		double ParseTimestamp(const FString& Text)
		{
			static const FRegexPattern Pattern(TEXT("(\\d{2}):(\\d{2}):(\\d{2}),(\\d{3})"));
			FRegexMatcher Matcher(Pattern, Text);
			if (!Matcher.FindNext())
			{
				return 0.0;
			}
			return FCString::Atoi(*Matcher.GetCaptureGroup(1)) * 3600.0
				+ FCString::Atoi(*Matcher.GetCaptureGroup(2)) * 60.0
				+ FCString::Atoi(*Matcher.GetCaptureGroup(3))
				+ FCString::Atoi(*Matcher.GetCaptureGroup(4)) / 1000.0;
		}
	}

	TArray<FISLSubtitle> ParseSrt(const FString& Content)
	{
		// Blocks are found by their timestamp lines, so a missing blank line between two blocks does no harm.
		TArray<FString> Lines;
		Content.Replace(TEXT("\r\n"), TEXT("\n")).ParseIntoArray(Lines, TEXT("\n"), false);
		TArray<int32> Stamps;
		for (int32 Index = 0; Index < Lines.Num(); ++Index)
		{
			if (Lines[Index].Contains(TEXT("-->")))
			{
				Stamps.Add(Index);
			}
		}

		TArray<FISLSubtitle> Subtitles;
		for (int32 Block = 0; Block < Stamps.Num(); ++Block)
		{
			const int32 Stop = Stamps.IsValidIndex(Block + 1) ? Stamps[Block + 1] : Lines.Num();
			TArray<FString> Body;
			for (int32 Index = Stamps[Block] + 1; Index < Stop; ++Index)
			{
				FString Line = Lines[Index].TrimStartAndEnd();
				if (!Line.IsEmpty())
				{
					Body.Add(MoveTemp(Line));
				}
			}
			// A numeric line separated from the next timestamp by a blank is dialogue.
			if (Stamps.IsValidIndex(Block + 1) && Body.Num() > 1 && Body.Last().IsNumeric()
				&& !Lines[Stop - 1].TrimStartAndEnd().IsEmpty())
			{
				Body.Pop();		// the next block's number
			}
			if (Body.IsEmpty())
			{
				continue;
			}

			FString Start;
			FString End;
			Lines[Stamps[Block]].Split(TEXT("-->"), &Start, &End);

			// Blocks are: timestamp, English line(s), ISL gloss. The gloss, always the last line, is what is signed.
			FISLSubtitle& Subtitle = Subtitles.AddDefaulted_GetRef();
			Subtitle.Start = ParseTimestamp(Start);
			Subtitle.End = ParseTimestamp(End);
			Subtitle.Text = Body.Last();
			Subtitle.Text.ParseIntoArrayWS(Subtitle.Words);
		}
		return Subtitles;
	}

#if !UE_BUILD_SHIPPING
	namespace
	{
		using FValues = TArray<TSharedPtr<FJsonValue>>;

		const FJsonObject* AsObject(const TSharedPtr<FJsonValue>& Value)
		{
			return Value.IsValid() && Value->Type == EJson::Object ? Value->AsObject().Get() : nullptr;
		}

		bool ReadMillis(const FJsonObject& Object, const TCHAR* Field, double& Value)
		{
			return Object.TryGetNumberField(Field, Value) && Value >= 0 && Value <= 86400000
				&& Value == static_cast<int32>(Value);
		}
	}

	// Local author preview only. Consume the prepared keys without a second word-matching pass.
	bool ReadDraft(const FString& Content, TFunctionRef<bool(const FString&, const FString&)> MatchesClip,
		TArray<FISLSubtitle>& Subtitles, TArray<FISLScheduledSign>& Signs)
	{
		TSharedPtr<FJsonObject> Root;
		const FValues* Cues = nullptr;
		const TSharedPtr<FJsonObject>* Targets = nullptr;
		FString Schema, Status, Origin;
		double Offset = 0, Count = 0;
		bool bChecked = false;
		if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Content), Root) || !Root.IsValid()
			|| !Root->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("signsaathi.lesson.v1")
			|| !Root->TryGetStringField(TEXT("status"), Status) || Status != TEXT("draft")
			|| !Root->TryGetStringField(TEXT("glossOrigin"), Origin) || Origin != TEXT("interpreter_manual")
			|| !Root->TryGetBoolField(TEXT("editorChecked"), bChecked) || !bChecked
			|| !Root->TryGetObjectField(TEXT("targets"), Targets) || !Targets->IsValid()
			|| !Root->TryGetArrayField(TEXT("cues"), Cues) || Cues->IsEmpty() || Cues->Num() > 10000
			|| !ReadMillis(*Root, TEXT("offsetMs"), Offset)
			|| !Root->TryGetNumberField(TEXT("eventCount"), Count) || Count <= 0 || Count > 50000)
		{
			return false;
		}

		TSet<FString> Validated;
		double LastCueEnd = Offset, LastEventEnd = 0;
		for (const auto& CueValue : *Cues)
		{
			const FJsonObject* Cue = AsObject(CueValue);
			const FValues *Units = nullptr, *Issues = nullptr;
			double Start = 0, End = 0;
			FString Gloss;
			if (!Cue || !ReadMillis(*Cue, TEXT("startMs"), Start) || !ReadMillis(*Cue, TEXT("endMs"), End)
				|| Start < LastCueEnd || End <= Start || !Cue->TryGetStringField(TEXT("glossText"), Gloss)
				|| Gloss.IsEmpty() || Gloss.Len() > 4096
				|| !Cue->TryGetArrayField(TEXT("issues"), Issues) || !Issues->IsEmpty()
				|| !Cue->TryGetArrayField(TEXT("units"), Units) || Units->IsEmpty() || Units->Num() > 4096)
			{
				return false;
			}
			FISLSubtitle& Subtitle = Subtitles.AddDefaulted_GetRef();
			Subtitle.Start = (Start - Offset) / 1000.0;
			Subtitle.End = (End - Offset) / 1000.0;
			Subtitle.Text = TEXT("[Draft] ") + Gloss;
			LastCueEnd = End;
			for (const auto& UnitValue : *Units)
			{
				const FJsonObject* Unit = AsObject(UnitValue);
				const FValues *Events = nullptr, *Keys = nullptr;
				FString Kind;
				if (!Unit || !Unit->TryGetStringField(TEXT("kind"), Kind) || Kind == TEXT("unresolved")
					|| !Unit->TryGetArrayField(TEXT("events"), Events) || !Unit->TryGetArrayField(TEXT("keys"), Keys)
					|| Events->Num() != Keys->Num() || Events->Num() > 99 || Events->IsEmpty() != (Kind == TEXT("exempt")))
				{
					return false;
				}
				for (int32 I = 0; I < Events->Num(); ++I)
				{
					const FJsonObject* Event = AsObject((*Events)[I]);
					double At = 0, Finish = 0, Rate = 0;
					FString Key, Label, Target;
					if (Signs.Num() >= Count || !Event || !ReadMillis(*Event, TEXT("atMs"), At)
						|| !ReadMillis(*Event, TEXT("endMs"), Finish) || At < LastEventEnd || At < Start - Offset || Finish <= At
						|| !Event->TryGetNumberField(TEXT("rate"), Rate) || !(Rate >= 1 && Rate <= 1.5)
						|| !Event->TryGetStringField(TEXT("key"), Key) || Key.IsEmpty() || Key.Len() > 128
						|| !(*Keys)[I]->TryGetString(Label) || Key != ToSignName(Label)
						|| !(*Targets)->TryGetStringField(Key, Target))
					{
						return false;
					}
					if (!Validated.Contains(Key))
					{
						if (!MatchesClip(Key, Target))
						{
							return false;
						}
						Validated.Add(Key);
					}
					Signs.Add({Key, At / 1000.0, static_cast<float>(Rate), Subtitles.Num() - 1, true});
					LastEventEnd = Finish;
				}
			}
		}
		return Signs.Num() == Count;
	}
#endif

	TArray<FString> ToSignNames(TConstArrayView<FString> Words, TFunctionRef<float(const FString&)> GetDuration)
	{
		static const TMap<FString, FString> NumberWords = {
			{ TEXT("zero"), TEXT("0") }, { TEXT("one"), TEXT("1") }, { TEXT("two"), TEXT("2") }, { TEXT("three"), TEXT("3") },
			{ TEXT("four"), TEXT("4") }, { TEXT("five"), TEXT("5") }, { TEXT("six"), TEXT("6") }, { TEXT("seven"), TEXT("7") },
			{ TEXT("eight"), TEXT("8") }, { TEXT("nine"), TEXT("9") }, { TEXT("ten"), TEXT("10") }, { TEXT("hundred"), TEXT("100") },
			{ TEXT("thousand"), TEXT("1000") } };

		// Do not strip a non-Latin letter or a numeric separator to produce a different word.
		for (const FString& Word : Words)
		{
			if (Word.Len() > 128)
			{
				return {};
			}
			for (int32 I = 0; I < Word.Len(); ++I)
			{
				const TCHAR Ch = Word[I];
				if ((Ch > 127 && Ch != 0x2019) || (I + 1 < Word.Len() && FChar::IsDigit(Word[I + 1])
					&& !FChar::IsAlnum(Ch)))
				{
					return {};
				}
			}
		}
		TArray<FString> Names;
		for (int32 Index = 0; Index < Words.Num(); ++Index)
		{
			FString Name = ToSignName(Words[Index]);
			// The gloss splits contractions ("i m", "they re"); the sign is one clip (im, theyre).
			if (Words.IsValidIndex(Index + 1))
			{
				static const TSet<FString> ContractionTails = { TEXT("s"), TEXT("m"), TEXT("re"), TEXT("ve"), TEXT("ll"), TEXT("t"), TEXT("d") };
				const FString Next = ToSignName(Words[Index + 1]);
				const FString Joined = Name + Next;
				const bool bTeachingSplit = (Name == TEXT("it") && Next == TEXT("s"))
					|| (Name == TEXT("we") && Next == TEXT("re"));
				if (!bTeachingSplit && ContractionTails.Contains(Next) && GetDuration(Joined) > 0.f)
				{
					Names.Add(Joined);
					++Index;
					continue;
				}
			}
			if (const FString* Digit = NumberWords.Find(Name); Digit && GetDuration(Name) <= 0.f && GetDuration(*Digit) > 0.f)
			{
				Name = *Digit;
			}
			if (Name.IsEmpty())
			{
				return {};
			}
			if (GetDuration(Name) > 0.f)
			{
				Names.Add(MoveTemp(Name));
			}
			else
			{
				if (Name.Len() > 99)
				{
					return {};
				}
				for (const TCHAR Ch : Name)
				{
					const FString Letter = FString::Chr(Ch);
					if (!(GetDuration(Letter) > 0.f))
					{
						return {};
					}
					Names.Add(Letter);
				}
			}
		}
		return Names;
	}

	FString ToSignName(const FString& Word)
	{
		FString SignName;
		for (const TCHAR Char : Word.ToLower())
		{
			if ((Char >= TEXT('a') && Char <= TEXT('z')) || (Char >= TEXT('0') && Char <= TEXT('9')))
			{
				SignName.AppendChar(Char);
			}
		}
		return SignName;
	}

	TArray<FISLScheduledSign> Schedule(TConstArrayView<FISLSubtitle> Subtitles, TFunctionRef<float(const FString&)> GetDuration)
	{
		TArray<FISLScheduledSign> Signs;
		for (int32 Index = 0; Index < Subtitles.Num(); ++Index)
		{
			const FISLSubtitle& Subtitle = Subtitles[Index];
			const TArray<FString> Names = ToSignNames(Subtitle.Words, GetDuration);
			const int32 NumWords = Names.Num();
			if (NumWords == 0)
			{
				if (!Subtitle.Words.IsEmpty())
				{
					return {};
				}
				continue;
			}

			// A block may run on into the gap before the next one.
			const double BlockEnd = Subtitles.IsValidIndex(Index + 1) ? Subtitles[Index + 1].Start : Subtitle.End;
			const double Available = BlockEnd - Subtitle.Start;

			TArray<float> Durations;
			float TotalDuration = 0.f;
			for (const FString& Name : Names)
			{
				const float Duration = GetDuration(Name);
				if (!(Duration > 0.f))
				{
					return {};
				}
				Durations.Add(Duration);
				TotalDuration += Durations.Last();
			}

			const float EffectiveDuration = TotalDuration - (NumWords - 1) * BlendTime;
			const float Speed = (EffectiveDuration <= 0.f || Available <= 0.0)
				? 1.f
				: FMath::Clamp(static_cast<float>(EffectiveDuration / Available), MinSpeed, MaxSpeed);

			double SendTime = Subtitle.Start;
			for (int32 Word = 0; Word < NumWords; ++Word)
			{
				Signs.Add({ Names[Word], SendTime, Speed, Index });
				SendTime += Durations[Word] / Speed - BlendTime;
			}
		}
		return Signs;
	}
}
