// Fill out your copyright notice in the Description page of Project Settings.

#include "ISLLessonPlayer.h"

#include "ISLController.h"
#include "ISLSubtitles.h"
#include "ISL_UE5_7.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "HAL/FileManager.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

#include <algorithm>
#include <cmath>
#include <string>

namespace ISLLessonPlayerDetail
{
	using FValues = TArray<TSharedPtr<FJsonValue>>;

	const FJsonObject* AsObject(const TSharedPtr<FJsonValue>& Value)
	{
		return Value.IsValid() && Value->Type == EJson::Object ? Value->AsObject().Get() : nullptr;
	}

	/** Whole milliseconds within a day. */
	bool ReadMillis(const FJsonObject& Object, const TCHAR* Field, double& Value)
	{
		return Object.TryGetNumberField(Field, Value) && Value >= 0 && Value <= 86400000 && Value == FMath::RoundToDouble(Value);
	}

	/** Every clip's marks from Content/SignData/sign_index.json, by package. Read per open, never cached on failure. */
	bool LoadIndexMarks(TMap<FString, ISLTimeline::FMarks>& Marks)
	{
		FString Text;
		TSharedPtr<FJsonObject> Root;
		if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("SignData/sign_index.json")))
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
		{
			return false;
		}
		for (const TPair<FString, TSharedPtr<FJsonValue>>& Sign : Root->Values)
		{
			const FJsonObject* Entry = AsObject(Sign.Value);
			const TSharedPtr<FJsonObject>* Clips = nullptr;
			if (!Entry || !Entry->TryGetObjectField(TEXT("clips"), Clips))
			{
				continue;
			}
			for (const TPair<FString, TSharedPtr<FJsonValue>>& Clip : (*Clips)->Values)
			{
				const FJsonObject* M = AsObject(Clip.Value);
				FString Path;
				ISLTimeline::FMarks Value;
				if (M && M->TryGetStringField(TEXT("path"), Path) && M->TryGetNumberField(TEXT("m0"), Value.M0)
					&& M->TryGetNumberField(TEXT("s0"), Value.S0) && M->TryGetNumberField(TEXT("c0"), Value.C0)
					&& M->TryGetNumberField(TEXT("c1"), Value.C1) && M->TryGetNumberField(TEXT("d0"), Value.D0)
					&& M->TryGetNumberField(TEXT("m1"), Value.M1) && M->TryGetNumberField(TEXT("length"), Value.Length))
				{
					Marks.Add(Path, Value);
				}
			}
		}
		return Marks.Num() > 0;
	}

	/** A montage the session can address in clip seconds: one slot, one segment of a whole clip, unscaled. */
	const UAnimSequenceBase* PlainClip(const UAnimMontage& Montage)
	{
		if (Montage.SlotAnimTracks.Num() != 1 || Montage.SlotAnimTracks[0].AnimTrack.AnimSegments.Num() != 1
			|| !FMath::IsNearlyEqual(Montage.RateScale, 1.f))
		{
			return nullptr;
		}
		const FAnimSegment& Segment = Montage.SlotAnimTracks[0].AnimTrack.AnimSegments[0];
		if (!FMath::IsNearlyZero(Segment.StartPos) || !FMath::IsNearlyZero(Segment.AnimStartTime)
			|| !FMath::IsNearlyEqual(Segment.AnimPlayRate, 1.f) || Segment.LoopingCount != 1)
		{
			return nullptr;
		}
		return Segment.GetAnimReference();
	}

	const TCHAR* TraceName(ISLLessonSession::ETraceKind Kind)
	{
		using ISLLessonSession::ETraceKind;
		switch (Kind)
		{
		case ETraceKind::Open: return TEXT("open");
		case ETraceKind::Dispatch: return TEXT("dispatch");
		case ETraceKind::CoreVisible: return TEXT("core-visible");
		case ETraceKind::Pause: return TEXT("pause");
		case ETraceKind::Resume: return TEXT("resume");
		case ETraceKind::Seek: return TEXT("seek");
		case ETraceKind::Replay: return TEXT("replay");
		case ETraceKind::Skip: return TEXT("skip");
		case ETraceKind::Stale: return TEXT("stale");
		case ETraceKind::Finishing: return TEXT("finishing");
		case ETraceKind::Complete: return TEXT("complete");
		case ETraceKind::Stop: return TEXT("stop");
		}
		return TEXT("?");
	}

	const TCHAR* StateName(ISLLessonSession::EState State)
	{
		using ISLLessonSession::EState;
		switch (State)
		{
		case EState::Idle: return TEXT("Idle");
		case EState::Ready: return TEXT("Ready");
		case EState::Playing: return TEXT("Playing");
		case EState::Paused: return TEXT("Paused");
		case EState::Buffering: return TEXT("Buffering");
		case EState::Finishing: return TEXT("Finishing previous phrase");
		case EState::Complete: return TEXT("Complete");
		case EState::Stopped: return TEXT("Stopped");
		}
		return TEXT("?");
	}

	double Percentile(TArray<double> Values, double Fraction)
	{
		if (Values.IsEmpty())
		{
			return 0.0;
		}
		Values.Sort();
		return Values[FMath::Clamp(FMath::CeilToInt(Fraction * Values.Num()) - 1, 0, Values.Num() - 1)];
	}

	const uint64 LessonTextKey = 0x15C1E55011ull;
}

UISLLessonPlayerComponent::UISLLessonPlayerComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = true;
}

AISLController* UISLLessonPlayerComponent::GetController() const
{
	return Cast<AISLController>(GetOwner());
}

UAnimInstance* UISLLessonPlayerComponent::GetAnimInstance() const
{
	const AISLController* Controller = GetController();
	USkeletalMeshComponent* Mesh = Controller ? Controller->GetAvatarMesh() : nullptr;
	return Mesh ? Mesh->GetAnimInstance() : nullptr;
}

bool UISLLessonPlayerComponent::OpenDraft(const FString& DraftPath, float StartSeconds)
{
#if UE_BUILD_SHIPPING
	// Drafts are unreviewed (Docs/plans/02_language_plan_2026-12-18.md), like ISLSubtitles::ReadDraft.
	UE_LOG(LogISL, Warning, TEXT("%s: review drafts cannot be opened in Shipping builds (%s, %.1f s)."), *GetName(),
		*FPaths::GetCleanFilename(DraftPath), StartSeconds);
	return false;
#else
	using namespace ISLLessonPlayerDetail;
	AISLController* Controller = GetController();
	const auto Reject = [this, &DraftPath](const FString& Why)
	{
		UE_LOG(LogISL, Warning, TEXT("%s: cannot open lesson draft %s: %s"), *GetName(), *FPaths::GetCleanFilename(DraftPath), *Why);
		return false;
	};
	if (!Controller || !GetAnimInstance())
	{
		return Reject(TEXT("no controller or avatar"));
	}
	const int64 Size = IFileManager::Get().FileSize(*DraftPath);
	FString Text;
	TSharedPtr<FJsonObject> Root;
	if (Size <= 0 || Size > 32 * 1024 * 1024 || !FFileHelper::LoadFileToString(Text, *DraftPath)
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
	{
		return Reject(TEXT("missing, oversized or not JSON"));
	}

	FString Schema, Status, Origin;
	bool bChecked = false;
	double Offset = 0, Count = 0;
	const FValues* Cues = nullptr;
	const TSharedPtr<FJsonObject>* Targets = nullptr;
	if (!Root->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("signsaathi.lesson.v1")
		|| !Root->TryGetStringField(TEXT("status"), Status) || Status != TEXT("draft")
		|| !Root->TryGetStringField(TEXT("glossOrigin"), Origin) || Origin != TEXT("interpreter_manual")
		|| !Root->TryGetBoolField(TEXT("editorChecked"), bChecked) || !bChecked
		|| !Root->TryGetObjectField(TEXT("targets"), Targets) || !Targets->IsValid()
		|| !Root->TryGetArrayField(TEXT("cues"), Cues) || Cues->IsEmpty() || Cues->Num() > 10000
		|| !ReadMillis(*Root, TEXT("offsetMs"), Offset)
		|| !Root->TryGetNumberField(TEXT("eventCount"), Count) || Count <= 0 || Count > 50000)
	{
		return Reject(TEXT("not a complete interpreter-gloss draft checked against this editor (status draft, editorChecked)"));
	}
	TMap<FString, ISLTimeline::FMarks> IndexMarks;
	if (!LoadIndexMarks(IndexMarks))
	{
		return Reject(TEXT("cannot read Content/SignData/sign_index.json"));
	}

	// Validate everything before touching the running lesson.
	std::vector<ISLTimeline::FCueInput> Inputs;
	TArray<TObjectPtr<UAnimMontage>> Montages;
	TArray<FString> Gloss;
	TArray<TPair<double, double>> PythonTimes;	// the draft's own planned core, ms
	double LastCueEnd = Offset;
	for (const TSharedPtr<FJsonValue>& CueValue : *Cues)
	{
		const FJsonObject* Cue = AsObject(CueValue);
		const FValues *Units = nullptr, *Issues = nullptr;
		double Start = 0, End = 0;
		FString CueGlossText;
		if (!Cue || !ReadMillis(*Cue, TEXT("startMs"), Start) || !ReadMillis(*Cue, TEXT("endMs"), End) || Start < LastCueEnd
			|| End <= Start || !Cue->TryGetStringField(TEXT("glossText"), CueGlossText) || CueGlossText.IsEmpty()
			|| !Cue->TryGetArrayField(TEXT("issues"), Issues) || !Issues->IsEmpty()
			|| !Cue->TryGetArrayField(TEXT("units"), Units) || Units->Num() > 4096)
		{
			return Reject(FString::Printf(TEXT("cue %d is invalid or has open issues"), Gloss.Num() + 1));
		}
		LastCueEnd = End;
		ISLTimeline::FCueInput& Input = Inputs.emplace_back();
		Input.Start = (Start - Offset) / 1000.0;
		Input.End = (End - Offset) / 1000.0;
		Gloss.Add(CueGlossText);
		for (int32 UnitIndex = 0; UnitIndex < Units->Num(); ++UnitIndex)
		{
			const FJsonObject* Unit = AsObject((*Units)[UnitIndex]);
			const FValues *Events = nullptr, *Keys = nullptr;
			FString Kind;
			if (!Unit || !Unit->TryGetStringField(TEXT("kind"), Kind) || Kind == TEXT("unresolved")
				|| !Unit->TryGetArrayField(TEXT("keys"), Keys) || !Unit->TryGetArrayField(TEXT("events"), Events)
				|| Keys->Num() != Events->Num() || Keys->Num() > 99 || Keys->IsEmpty() != (Kind == TEXT("exempt")))
			{
				return Reject(FString::Printf(TEXT("cue %d unit %d is unresolved or malformed"), Gloss.Num(), UnitIndex + 1));
			}
			const bool bSpelled = Kind == TEXT("spell") || Kind == TEXT("initial") || Kind == TEXT("mixed");
			for (int32 I = 0; I < Keys->Num(); ++I)
			{
				const FJsonObject* Event = AsObject((*Events)[I]);
				FString Label, Key, Target;
				double At = 0, Finish = 0;
				if (!(*Keys)[I]->TryGetString(Label) || !Event || !Event->TryGetStringField(TEXT("key"), Key)
					|| Key != ISLSubtitles::ToSignName(Label) || Key.IsEmpty() || !(*Targets)->TryGetStringField(Key, Target)
					|| !ReadMillis(*Event, TEXT("atMs"), At) || !ReadMillis(*Event, TEXT("endMs"), Finish))
				{
					return Reject(FString::Printf(TEXT("cue %d has a malformed sign event"), Gloss.Num()));
				}
				UAnimMontage* Montage = Controller->FindSignMontage(Key);
				const UAnimSequenceBase* Clip = Montage ? PlainClip(*Montage) : nullptr;
				const ISLTimeline::FMarks* Marks = IndexMarks.Find(Target);
				if (!Clip || Clip->GetPackage()->GetName() != Target || !Marks || !ISLTimeline::ValidMarks(*Marks)
					|| FMath::Abs(Clip->GetPlayLength() - Marks->Length) > 0.05)
				{
					return Reject(FString::Printf(TEXT("sign '%s' has no matching single-clip montage or valid marks for %s"), *Key, *Target));
				}
				ISLTimeline::FSignInput& Sign = Input.Signs.emplace_back();
				Sign.Key = std::string(TCHAR_TO_UTF8(*Key));
				Sign.Kind = bSpelled && Label.Len() == 1 && FChar::IsAlpha(Label[0]) ? ISLTimeline::ESignKind::Letter : ISLTimeline::ESignKind::Sign;
				Sign.Marks = *Marks;
				Sign.Unit = UnitIndex;
				Montages.Add(Montage);
				PythonTimes.Emplace(At, Finish);
			}
		}
	}
	if (Montages.Num() != static_cast<int32>(Count))
	{
		return Reject(TEXT("event count does not match the draft"));
	}

	ISLTimeline::FPolicy Policy;
	Policy.MinReadable = MinReadableSeconds;
	ISLTimeline::FPlan Plan = ISLTimeline::Build(Inputs, Policy);
	if (!Plan.bOk || static_cast<int32>(Plan.Events.size()) != Montages.Num())
	{
		return Reject(FString::Printf(TEXT("the timeline rejected it: %hs"), Plan.Error.c_str()));
	}

	// S1: report how far the C++ timeline is from the draft's Python plan (the drafts round to whole ms).
	double MaxDifference = 0.0;
	for (int32 I = 0; I < Montages.Num(); ++I)
	{
		const ISLTimeline::FEvent& Event = Plan.Events[static_cast<size_t>(I)];
		MaxDifference = FMath::Max3(MaxDifference, FMath::Abs(Event.CoreStart * 1000.0 - PythonTimes[I].Key),
			FMath::Abs(Event.CoreEnd * 1000.0 - PythonTimes[I].Value));
	}

	// Commit: stop the legacy queue and test and the previous lesson, then start a fresh session.
	Controller->StopSubtitleFile();
	if (Session)
	{
		std::vector<ISLLessonSession::FCommand> Old;
		Session->Stop(Clock, Old);
		Apply(Old);
	}
	Session = MakeUnique<ISLLessonSession::FSession>();
	Compared = Montages.Num();
	EventMontages = MoveTemp(Montages);
	CueGloss = MoveTemp(Gloss);
	Source = FPaths::GetBaseFilename(DraftPath);
	MediaDuration = Inputs.back().End + MediaTailSeconds;
	MediaPosition = FMath::Clamp<double>(StartSeconds, 0.0, MediaDuration);
	MediaRate = 1.0;
	MediaState = ISLLessonSession::EMediaState::Playing;
	bSeekPending = true;
	ActiveEvent = INDEX_NONE;
	bSummaryLogged = false;
	MaxDifferenceMs = MaxDifference;
	std::vector<ISLLessonSession::FCommand> Commands;
	Session->Open(Plan, Clock, Commands);
	Apply(Commands);

	UE_LOG(LogISL, Log, TEXT("%s: lesson %s: %d cues, %d signs, C++ timeline vs draft max %.2f ms, planned tail after last cue %.2f s, from %.1f s."),
		*GetName(), *Source, CueGloss.Num(), EventMontages.Num(), MaxDifferenceMs, Plan.LastCoreEnd - Inputs.back().End, MediaPosition);
	return true;
#endif
}

void UISLLessonPlayerComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!Session || Session->GetState() == ISLLessonSession::EState::Stopped)
	{
		return;
	}

	// The simulated media clock and the session share one time base.
	Clock += DeltaTime;
	if (MediaState == ISLLessonSession::EMediaState::Playing)
	{
		MediaPosition += DeltaTime * MediaRate;
		if (MediaPosition >= MediaDuration)
		{
			MediaPosition = MediaDuration;
			MediaState = ISLLessonSession::EMediaState::Ended;
		}
	}
	ISLLessonSession::FMediaSample Sample;
	Sample.ObservedAt = Clock;
	Sample.Position = MediaPosition;
	Sample.Rate = MediaRate;
	Sample.State = MediaState;
	Sample.bSeekCompleted = bSeekPending;
	bSeekPending = false;

	std::vector<ISLLessonSession::FCommand> Commands;
	Session->OnSample(Sample, Commands);
	Session->Tick(Clock, Commands);
	Apply(Commands);
	UpdateActive();

	if (Session->GetState() == ISLLessonSession::EState::Complete && !bSummaryLogged)
	{
		Finish();
	}
	const AISLController* Controller = GetController();
	if (GEngine && Controller && Controller->bPrintDebugMessages)
	{
		GEngine->AddOnScreenDebugMessage(ISLLessonPlayerDetail::LessonTextKey, 0.5f, FColor(255, 200, 80), Describe());
	}
}

void UISLLessonPlayerComponent::Apply(const std::vector<ISLLessonSession::FCommand>& Commands)
{
	UAnimInstance* AnimInstance = GetAnimInstance();
	const AISLController* Controller = GetController();
	if (!AnimInstance || !Controller)
	{
		return;
	}
	for (const ISLLessonSession::FCommand& Command : Commands)
	{
		UAnimMontage* Montage = EventMontages.IsValidIndex(Command.Event) ? EventMontages[Command.Event].Get() : nullptr;
		if (!Montage)
		{
			continue;
		}
		switch (Command.Type)
		{
		case ISLLessonSession::ECommandType::Play:
		{
			FMontageBlendSettings Blend(static_cast<float>(Command.BlendIn));
			Blend.BlendMode = Controller->BlendMode;
			if (Blend.BlendMode == EMontageBlendMode::Standard)
			{
				Blend.Blend.BlendOption = EAlphaBlendOption::HermiteCubic;
			}
			if (AnimInstance->Montage_PlayWithBlendSettings(Montage, Blend, static_cast<float>(Command.Rate),
				EMontagePlayReturnType::MontageLength, static_cast<float>(Command.ClipStart), true) <= 0.f)
			{
				UE_LOG(LogISL, Warning, TEXT("%s: could not play %s."), *GetName(), *Montage->GetName());
				ActiveEvent = INDEX_NONE;
				break;
			}
			if (FAnimMontageInstance* Instance = AnimInstance->GetActiveInstanceForMontage(Montage))
			{
				Instance->bEnableAutoBlendOut = false;	// the last sign holds its rest pose
			}
			ActiveEvent = Command.Event;
			ActiveGeneration = Command.Generation;
			bActiveHeld = false;
			const ISLTimeline::FEvent& Event = Session->GetPlan().Events[static_cast<size_t>(Command.Event)];
			// A seek into an ongoing core has no new onset. A play starting exactly at
			// the mark still needs a sample after the montage advances.
			bActiveReported = Command.ClipStart > Event.ClipCoreStart + 1e-9;
			break;
		}
		case ISLLessonSession::ECommandType::Pause:
			AnimInstance->Montage_Pause(Montage);
			break;
		case ISLLessonSession::ECommandType::Resume:
			if (!(Command.Event == ActiveEvent && bActiveHeld))
			{
				AnimInstance->Montage_Resume(Montage);
			}
			break;
		case ISLLessonSession::ECommandType::Stop:
			AnimInstance->Montage_Stop(StopBlendSeconds, Montage);
			if (Command.Event == ActiveEvent)
			{
				ActiveEvent = INDEX_NONE;
			}
			break;
		}
	}
}

void UISLLessonPlayerComponent::UpdateActive()
{
	UAnimInstance* AnimInstance = GetAnimInstance();
	if (!AnimInstance || !EventMontages.IsValidIndex(ActiveEvent))
	{
		return;
	}
	UAnimMontage* Montage = EventMontages[ActiveEvent];
	FAnimMontageInstance* Instance = AnimInstance->GetActiveInstanceForMontage(Montage);
	if (!Instance)
	{
		return;
	}
	const ISLTimeline::FEvent& Event = Session->GetPlan().Events[static_cast<size_t>(ActiveEvent)];
	const double Position = Instance->GetPosition();
	// Compare at montage precision so rounding the initial position to float
	// cannot count the dispatch itself as a visible core.
	if (!bActiveReported && Position > static_cast<float>(Event.ClipCoreStart))
	{
		// Measured from the montage, not from when it was started (S4: starting a montage does not prove a visible core).
		bActiveReported = true;
		const double Seen = Session->ClockPosition(Clock) - (Position - Event.ClipCoreStart) / FMath::Max(Event.Rate, 0.01);
		Session->ReportCoreVisible(ActiveGeneration, ActiveEvent, Seen, Clock);
	}
	if (!Event.bToRest && !bActiveHeld && Position >= Event.ClipEnd)
	{
		// On into the hold, never into the drop: hold the pose until the next sign takes over.
		Instance->SetPosition(static_cast<float>(Event.ClipEnd));
		AnimInstance->Montage_Pause(Montage);
		bActiveHeld = true;
	}
}

void UISLLessonPlayerComponent::SetPaused(bool bPaused)
{
	if (!Session)
	{
		return;
	}
	if (Session->GetState() == ISLLessonSession::EState::Finishing)
	{
		std::vector<ISLLessonSession::FCommand> Commands;
		Session->SetTailPaused(bPaused, Clock, Commands);
		Apply(Commands);
		return;
	}
	if (MediaState != ISLLessonSession::EMediaState::Ended)
	{
		MediaState = bPaused ? ISLLessonSession::EMediaState::Paused : ISLLessonSession::EMediaState::Playing;
	}
}

void UISLLessonPlayerComponent::SeekTo(float Seconds)
{
	if (!Session || !FMath::IsFinite(Seconds))
	{
		return;
	}
	MediaPosition = FMath::Clamp<double>(Seconds, 0.0, MediaDuration);
	if (MediaState == ISLLessonSession::EMediaState::Ended && MediaPosition < MediaDuration)
	{
		MediaState = ISLLessonSession::EMediaState::Playing;
	}
	bSeekPending = true;
	bSummaryLogged = false;
}

void UISLLessonPlayerComponent::SetMediaRate(float Rate)
{
	if (FMath::IsFinite(Rate))
	{
		MediaRate = FMath::Clamp<double>(Rate, 0.25, 2.0);
	}
}

bool UISLLessonPlayerComponent::ReplayPhrase()
{
	const double Target = Session ? Session->RequestReplay() : -1.0;
	if (Target < 0.0)
	{
		return false;
	}
	SeekTo(static_cast<float>(Target));
	return true;
}

void UISLLessonPlayerComponent::StopLesson()
{
	if (!Session)
	{
		return;
	}
	std::vector<ISLLessonSession::FCommand> Commands;
	Session->Stop(Clock, Commands);
	Apply(Commands);
	MediaState = ISLLessonSession::EMediaState::Paused;
}

void UISLLessonPlayerComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	StopLesson();
	Super::EndPlay(EndPlayReason);
}

void UISLLessonPlayerComponent::Finish()
{
	using namespace ISLLessonPlayerDetail;
	bSummaryLogged = true;
	const ISLLessonSession::FStats& Stats = Session->GetStats();
	TArray<double> Errors;
	for (const ISLLessonSession::FTrace& Row : Session->GetTrace())
	{
		if (Row.Kind == ISLLessonSession::ETraceKind::CoreVisible && Row.Generation == Session->GetGeneration())
		{
			Errors.Add(FMath::Abs(Row.Media - Row.Planned));
		}
	}
	UE_LOG(LogISL, Log, TEXT("%s: lesson %s complete. %d/%d signs sent, %d cores seen, %d skipped by navigation, %d stale reports. ")
		TEXT("Visible core vs plan: p50 %.0f ms, p95 %.0f ms, max %.0f ms. Latest send %.2f s. Signing after media end %.2f s."),
		*GetName(), *Source, Stats.Dispatched, static_cast<int32>(Session->GetPlan().Events.size()), Stats.CoreVisible, Stats.Skipped,
		Stats.StaleReports, Percentile(Errors, 0.5) * 1000.0, Percentile(Errors, 0.95) * 1000.0, Percentile(Errors, 1.0) * 1000.0,
		Stats.MaxDispatchLate, Stats.TailSeconds);
	WriteTrace();
}

bool UISLLessonPlayerComponent::WriteTrace(const FString& Path)
{
	if (!Session)
	{
		return false;
	}
	const FString File = Path.IsEmpty()
		? FPaths::ProjectSavedDir() / TEXT("LessonTrace") / FString::Printf(TEXT("%s-%s.csv"), *Source, *FDateTime::Now().ToString(TEXT("%Y%m%d-%H%M%S")))
		: Path;
	FString Csv = TEXT("kind,generation,event,key,cue,wall,media,planned\n");
	const std::vector<ISLTimeline::FEvent>& Events = Session->GetPlan().Events;
	for (const ISLLessonSession::FTrace& Row : Session->GetTrace())
	{
		const bool bEvent = Row.Event >= 0 && Row.Event < static_cast<int>(Events.size());
		Csv += FString::Printf(TEXT("%s,%u,%d,%hs,%d,%.4f,%.4f,%.4f\n"), ISLLessonPlayerDetail::TraceName(Row.Kind), Row.Generation,
			Row.Event, bEvent ? Events[static_cast<size_t>(Row.Event)].Key.c_str() : "", bEvent ? Events[static_cast<size_t>(Row.Event)].Cue + 1 : 0,
			Row.Wall, Row.Media, Row.Planned);
	}
	const bool bSaved = FFileHelper::SaveStringToFile(Csv, *File, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	UE_LOG(LogISL, Log, TEXT("%s: %s trace %s"), *GetName(), bSaved ? TEXT("wrote") : TEXT("could not write"), *File);
	return bSaved;
}

FString UISLLessonPlayerComponent::Describe() const
{
	if (!Session)
	{
		return TEXT("No lesson");
	}
	const double Position = Session->ClockPosition(Clock);
	const std::vector<ISLTimeline::FEvent>& Events = Session->GetPlan().Events;
	const int32 Active = Session->GetActiveEvent();
	FString Sign = TEXT("-");
	FString Gloss;
	if (Active >= 0 && Active < static_cast<int32>(Events.size()))
	{
		const ISLTimeline::FEvent& Event = Events[static_cast<size_t>(Active)];
		Sign = FString::Printf(TEXT("%hs x%.2f"), Event.Key.c_str(), Event.Rate);
		Gloss = CueGloss.IsValidIndex(Event.Cue) ? CueGloss[Event.Cue] : FString();
	}
	return FString::Printf(TEXT("[Draft, unreviewed] %s  %.1f / %.1f s  video x%.2f  %s  sign %s  latest send %.2f s\n%s"),
		*Source, Position, MediaDuration, MediaRate, ISLLessonPlayerDetail::StateName(Session->GetState()), *Sign,
		Session->GetStats().MaxDispatchLate, *Gloss);
}
