<#
.SYNOPSIS
  One-time setup for a SignSaathi clone, so every PC works the same way. Safe to run again.

.DESCRIPTION
  Run from anywhere, with the Unreal editor closed:
      powershell -ExecutionPolicy Bypass -File Tools\Setup-Clone.ps1
      powershell -ExecutionPolicy Bypass -File Tools\Setup-Clone.ps1 -FFmpeg "C:\ffmpeg\ffmpeg.exe"

  1. Git LFS hooks for this clone (git lfs install --local).
  2. Lock settings: a push that changes a file someone else has locked is refused (lfs.locksverify true),
     but locked-by-nobody files stay writable (lfs.setlockablereadonly false), because the editor and
     the Python pipeline save assets themselves and read-only files would make those saves fail.
  3. Config/SignSaathiPaths.local.json (ignored by git) with this PC's ffmpeg, if it doesn't exist yet.
  4. Downloads the LFS files of the current branch (git lfs pull).
#>
param(
    [string]$FFmpeg = ''
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path (Join-Path $root 'ISL_UE5_7.uproject'))) { throw "Not a SignSaathi project folder: $root" }
if (Get-Process UnrealEditor -ErrorAction SilentlyContinue) {
    Write-Warning 'An Unreal editor is running. Close it before pulling files, or assets can load half-updated.'
}

Write-Host '1. Git LFS hooks'
git lfs install --local | Out-Host

Write-Host '2. Lock settings'
git config lfs.locksverify true
git config lfs.setlockablereadonly false

Write-Host '3. Per-PC paths file'
$local = Join-Path $root 'Config\SignSaathiPaths.local.json'
if (Test-Path $local) {
    Write-Host "   kept existing $local"
} else {
    if (-not $FFmpeg) {
        $cmd = Get-Command ffmpeg -ErrorAction SilentlyContinue
        if ($cmd) { $FFmpeg = $cmd.Source } elseif (Test-Path 'C:\ffmpeg\ffmpeg.exe') { $FFmpeg = 'C:\ffmpeg\ffmpeg.exe' }
    }
    $cfg = [ordered]@{ '_comment' = 'This PC only (ignored by git). Overrides Config/SignSaathiPaths.json. Read by Content/Python/signsaathi_paths.py.' }
    if ($FFmpeg) { $cfg['ffmpeg'] = $FFmpeg.Replace('\', '/') } else { Write-Warning 'ffmpeg not found: install it, then set "ffmpeg" in the local paths file.' }
    $json = $cfg | ConvertTo-Json
    [System.IO.File]::WriteAllText($local, $json + "`n", (New-Object System.Text.UTF8Encoding $false))
    Write-Host "   wrote $local"
}

Write-Host '4. LFS files for this branch'
git lfs pull | Out-Host

Write-Host ''
Write-Host 'Done. Working rules: see "Working together" in CLAUDE.md.'
Write-Host '  - Close the editor before git pull / switch; pull before you open it.'
Write-Host '  - Lock an asset before you edit it:  git lfs lock "Content/Main.umap"   (git lfs locks lists them)'
Write-Host '  - Work on a branch and open a pull request into main.'
