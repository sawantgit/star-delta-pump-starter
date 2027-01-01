@echo off
rem Opens the pump project in CODESYS, logs in to the simulation and starts it.
setlocal
tasklist /fi "imagename eq CODESYS.exe" | find /i "CODESYS.exe" >nul
if not errorlevel 1 (
  echo CODESYS is already open. Close it first, then start this file again.
  pause
  exit /b 1
)
for /d %%D in ("%ProgramFiles%\CODESYS 3.5*") do set "CDS=%%D\CODESYS"
if not defined CDS (
  echo CODESYS V3.5 was not found in "%ProgramFiles%".
  pause
  exit /b 1
)
for %%P in ("%CDS%\Profiles\*.profile.xml") do set "PROFILE=%%~nP"
set "PROFILE=%PROFILE:.profile=%"
echo Opening the pump project. This takes about half a minute.
start "" "%CDS%\Common\CODESYS.exe" --profile="%PROFILE%" --runscript="%~dp0codesys\open_pump.py"
