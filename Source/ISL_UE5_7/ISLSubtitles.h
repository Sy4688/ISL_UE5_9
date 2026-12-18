// Fill out your copyright notice in the Description page of Project Settings.

#pragma once

#include "CoreMinimal.h"

/** One block of a gloss .srt file. */
struct FISLSubtitle
{
	double Start = 0.0;
	double End = 0.0;
	FString Text;
	TArray<FString> Words;
};

/** A sign as the Chrome extension sends it: at SendTime seconds into the video, at Speed. */
struct FISLScheduledSign
{
	FString SignName;
	double SendTime = 0.0;
	float Speed = 1.f;
	int32 SubtitleIndex = INDEX_NONE;
	/** The offline planner already applied the catch-up rate. */
	bool bPrepared = false;
};

/**
 * The Chrome extension's subtitle timing, ported so the extension can be simulated inside Unreal.
 * Mirrors parseSRT in content.js and processSubtitles in speed-calculator.js (thesis Algorithm 1);
 * keep them in step when either side changes.
 */
namespace ISLSubtitles
{
	/** Overlap between consecutive signs assumed by speed-calculator.js (BLEND_TIME). */
	inline constexpr float BlendTime = 0.25f;
	inline constexpr float MinSpeed = 1.f;
	inline constexpr float MaxSpeed = 3.f;

	/** Parses .srt text into blocks that have text. A block is a timestamp, the English line(s) and the ISL gloss;
	 *  Text and Words are the gloss (the last line), which is what is signed. */
	ISL_UE5_7_API TArray<FISLSubtitle> ParseSrt(const FString& Content);

	/** The sign name the extension sends for a subtitle word: lower case, letters and digits only. */
	ISL_UE5_7_API FString ToSignName(const FString& Word);

	/** Resolve demo gloss to available names. A missing word needs all of its letters or digits. */
	ISL_UE5_7_API TArray<FString> ToSignNames(TConstArrayView<FString> Words, TFunctionRef<float(const FString&)> GetDuration);

#if !UE_BUILD_SHIPPING
	/** Read a local review draft into temporary arrays. Discard both on failure. */
	bool ReadDraft(const FString& Content, TFunctionRef<bool(const FString&, const FString&)> MatchesClip,
		TArray<FISLSubtitle>& Subtitles, TArray<FISLScheduledSign>& Signs);
#endif

	/**
	 * Computes each sign's send time and speed: each block's signs are sped up to fit between its start and
	 * the next block's start. Unresolved words invalidate the entire test schedule.
	 */
	ISL_UE5_7_API TArray<FISLScheduledSign> Schedule(TConstArrayView<FISLSubtitle> Subtitles, TFunctionRef<float(const FString&)> GetDuration);
}
