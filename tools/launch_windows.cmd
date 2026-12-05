@echo off
rem Starts the newest PYX: rebuilds whatever changed since the last build (quick when nothing did), then runs it.
rem If the build fails, the last good PYX.exe still starts. Used by the desktop shortcut.
cd /d "%~dp0.."
cmake --build build -j >build\last_launch_build.log 2>&1
if errorlevel 1 echo Build failed, starting the last good build. See build\last_launch_build.log
start "" "build\PYX.exe"
