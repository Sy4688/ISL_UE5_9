@echo off
rem Builds the engine-free clock core tests into Saved\Tools\cpp with MSVC, using Unreal-like flags
rem (C++20, no exceptions, no RTTI, warnings as errors). Usage: Tools\cpp\build.cmd [run]
setlocal
set "ROOT=%~dp0..\.."
set "SRC=%ROOT%\Source\ISL_UE5_7"
set "OUT=%ROOT%\Saved\Tools\cpp"
if not exist "%OUT%" mkdir "%OUT%"

rem Keep the (x86) program folder out of any parenthesised block: its ")" would end the block.
set "VSINSTALLER=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer"
where cl >nul 2>nul
if not errorlevel 1 goto :compile
if not exist "%VSINSTALLER%\vswhere.exe" goto :nocl
rem cmd here may not run programs from the current folder by bare name, hence .\vswhere.exe.
pushd "%VSINSTALLER%"
for /f "usebackq tokens=*" %%I in (`.\vswhere.exe -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VSDIR=%%I"
popd
if not defined VSDIR goto :nocl
call "%VSDIR%\VC\Auxiliary\Build\vcvars64.bat" >nul 2>nul
where cl >nul 2>nul
if errorlevel 1 goto :nocl

:compile
set FLAGS=/nologo /std:c++20 /W4 /WX /permissive- /EHs-c- /D_HAS_EXCEPTIONS=0 /GR- /O2 /utf-8 /I "%SRC%"
set CORE="%SRC%\ISLTimeline.cpp" "%SRC%\ISLLessonSession.cpp"
cl %FLAGS% "%~dp0test_clock_core.cpp" %CORE% /Fo"%OUT%\\" /Fe"%OUT%\test_clock_core.exe" >"%OUT%\build.log" || goto :failed
cl %FLAGS% "%~dp0timeline_cli.cpp" %CORE% /Fo"%OUT%\\" /Fe"%OUT%\timeline_cli.exe" >>"%OUT%\build.log" || goto :failed
echo Built %OUT%\test_clock_core.exe and timeline_cli.exe
if /i "%~1"=="run" "%OUT%\test_clock_core.exe"
exit /b %errorlevel%

:failed
type "%OUT%\build.log"
exit /b 1

:nocl
echo MSVC cl.exe not found. Install Visual Studio with the C++ workload. 1>&2
exit /b 2
