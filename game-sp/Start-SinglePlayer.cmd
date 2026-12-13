@echo off
setlocal
pushd "%~dp0"
rem Display and renderer choices are saved in profile\main\wolfconfig.cfg.
start "" /D "%~dp0." "%~dp0ioWolfSP.x64.exe" +set fs_basepath "%~dp0." +set fs_homepath "%~dp0profile" +set com_recommendedSet 1 +set logfile 1
popd
endlocal
