@echo off
setlocal EnableExtensions DisableDelayedExpansion
rem Optional Addon A REVIEW. Reuse the ordinary setup, Python, port and workspace.
if /I "%~1"=="--check" (
  call "%~dp0START_HERE_AUTO_SETUP_AND_RUN.bat" --addon-a --check
) else (
  call "%~dp0START_HERE_AUTO_SETUP_AND_RUN.bat" --addon-a
)
endlocal & exit /b %ERRORLEVEL%
