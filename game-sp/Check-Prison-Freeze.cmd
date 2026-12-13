@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "base=%CD%"
for %%I in ("%base%\..\project") do set "project=%%~fI"
set "exe=%project%\freeze-check\bin\FreezeCheck.exe"
set "source=%project%\crash-logs\20261212-082953\repro"
set "home=%project%\crash-logs\prison-%RANDOM%-%RANDOM%"
if not exist "%exe%" goto failed
if exist "%home%" goto failed
mkdir "%home%\main\save" || goto failed
copy /y "%source%\wolfconfig.cfg" "%home%\main\wolfconfig.cfg" >nul || goto failed
copy /y "%source%\save\current.svg" "%home%\main\save\prison.svg" >nul || goto failed
set "options=+set r_surfacePacks 1"
set "commands="
if /i "%~1"=="--no-art" set "options=+set r_surfacePacks 0"
if /i "%~1"=="--smoke" (
  set "options=+set r_surfacePacks 1 +set r_fullscreen 0 +set r_mode -1 +set r_customwidth 1280 +set r_customheight 800 +set in_mouse 0 +set s_volume 0 +set s_musicvolume 0"
  set "commands=+exec smoke.cfg"
  copy /y "%project%\freeze-check\smoke.cfg" "%home%\main\smoke.cfg" >nul || goto failed
)
echo Test saves and logs stay in "%home%\main".
"%exe%" +set fs_basepath "%base%" +set fs_homepath "%home%" +set com_recommendedSet 1 +set logfile 2 %options% +spmap save/prison.svg %commands%
set "result=%errorlevel%"
popd
exit /b %result%

:failed
echo Could not start the prison check. Check the diagnostic build and the archived save.
popd
exit /b 1
