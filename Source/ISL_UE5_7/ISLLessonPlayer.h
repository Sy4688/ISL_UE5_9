// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Templates/UniquePtr.h"
#include "ISLLessonSession.h"
#include "ISLLessonPlayer.generated.h"

class AISLController;
class UAnimInstance;
class UAnimMontage;

/**
 * Development lesson player for the desktop path (Docs/plans/09_clock_core_plan_2026-12-18.md).
 * Plays a review draft (Tools/review_lesson.py, signsaathi.lesson.v1) with the C++ timeline (ISLTimeline) and
 * transport session (ISLLessonSession) on Vivian, against a simulated media clock until the local video player
 * (plan 04, D1) exists. Separate from AISLController's legacy queue, which stays unchanged for comparison.
 *
 * In Blueprint terms: a component added to BP_ISLController1 at runtime by the ISL.Lesson console commands.
 * Not for shipping builds: drafts are unreviewed.
 */
UCLASS(ClassGroup = (ISL), meta = (BlueprintSpawnableComponent))
class ISL_UE5_7_API UISLLessonPlayerComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UISLLessonPlayerComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/** Opens a review draft and starts it at StartSeconds on the excerpt's clock. Keeps the current lesson on failure. */
	UFUNCTION(BlueprintCallable, Category = "ISL|Lesson")
	bool OpenDraft(const FString& DraftPath, float StartSeconds = 0.f);

	UFUNCTION(BlueprintCallable, Category = "ISL|Lesson")
	void SetPaused(bool bPaused);

	/** Moves the simulated media clock, as a learner scrubbing the video. */
	UFUNCTION(BlueprintCallable, Category = "ISL|Lesson")
	void SeekTo(float Seconds);

	/** Simulated video speed. Signing never goes above the plan's capped rate. */
	UFUNCTION(BlueprintCallable, Category = "ISL|Lesson")
	void SetMediaRate(float Rate);

	/** Restarts the phrase of the sign seen last, from its first sign. */
	UFUNCTION(BlueprintCallable, Category = "ISL|Lesson")
	bool ReplayPhrase();

	UFUNCTION(BlueprintCallable, Category = "ISL|Lesson")
	void StopLesson();

	/** Writes the event trace as CSV (sign keys and timings, no caption text). Empty path: Saved/LessonTrace. */
	UFUNCTION(BlueprintCallable, Category = "ISL|Lesson")
	bool WriteTrace(const FString& Path = TEXT(""));

	/** One line: clock, state, current sign, timing statistics. */
	UFUNCTION(BlueprintPure, Category = "ISL|Lesson")
	FString Describe() const;

	/** Each core stays visible at least this long (0: the reference planner's behaviour). */
	UPROPERTY(EditAnywhere, Category = "ISL|Lesson", meta = (ClampMin = "0", Units = "s"))
	float MinReadableSeconds = 0.f;

	/** Seconds of simulated video after the last cue ends. */
	UPROPERTY(EditAnywhere, Category = "ISL|Lesson", meta = (ClampMin = "0", Units = "s"))
	float MediaTailSeconds = 0.f;

	/** Blend back to the rest pose when a sign is stopped by a seek, replay or stop. */
	UPROPERTY(EditAnywhere, Category = "ISL|Lesson", meta = (ClampMin = "0", Units = "s"))
	float StopBlendSeconds = 0.35f;

private:
	AISLController* GetController() const;
	UAnimInstance* GetAnimInstance() const;
	void Apply(const std::vector<ISLLessonSession::FCommand>& Commands);
	void UpdateActive();
	void Finish();

	TUniquePtr<ISLLessonSession::FSession> Session;

	/** One montage per plan event, kept referenced while the lesson plays. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UAnimMontage>> EventMontages;

	TArray<FString> CueGloss;
	FString Source;

	// Simulated media clock. Clock is the monotonic time base for samples and ticks.
	double Clock = 0.0;
	double MediaPosition = 0.0;
	double MediaRate = 1.0;
	double MediaDuration = 0.0;
	ISLLessonSession::EMediaState MediaState = ISLLessonSession::EMediaState::Paused;
	bool bSeekPending = false;

	// The montage play the session started last.
	int32 ActiveEvent = INDEX_NONE;
	uint32 ActiveGeneration = 0;
	bool bActiveReported = false;
	bool bActiveHeld = false;

	// C++ timeline against the draft's Python times.
	int32 Compared = 0;
	double MaxDifferenceMs = 0.0;
	bool bSummaryLogged = false;
};
