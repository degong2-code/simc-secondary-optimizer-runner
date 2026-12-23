@echo off
setlocal EnableExtensions DisableDelayedExpansion
chcp 65001 >nul
pushd "%~dp0" >nul 2>&1
if errorlevel 1 goto :folder_error

if not exist "runner\v113_local_web_api.py" (
  echo [ERROR] This file must be next to START_SIMC_OPTIMIZER_WEB_WINDOWS.cmd
  echo and the runner folder. Please extract the ZIP first.
  goto :failed
)
if not exist "requirements-web.txt" (
  echo [ERROR] Missing requirements-web.txt. Extract the complete ZIP.
  goto :failed
)
set "APP_ENTRY=runner\v113_local_web_api.py"
rem One user entry: a bundled Addon A is automatically mounted in the same app.
if exist "addons\ssfindout_addon_a_web.py" set "APP_ENTRY=addons\ssfindout_addon_a_web.py"
if exist "addons\ssfindout_addon_b_web.py" set "APP_ENTRY=addons\ssfindout_addon_b_web.py"
if /I "%~1"=="--addon-a" (
  if not exist "addons\ssfindout_addon_a_web.py" (
    echo [ERROR] This package does not include the optional Addon A runtime.
    goto :failed
  )
  set "APP_ENTRY=addons\ssfindout_addon_a_web.py"
)

echo ================================================
echo  SIMC SECONDARY OPTIMIZER - EASY START
echo ================================================
echo  This helper checks Python, installs required
echo  web libraries only with your permission,
echo  and starts the LOCAL app on 127.0.0.1.
echo  No SimC calculation or season update is run.
echo.

rem PERF67: prefer the verified, app-owned runtime without changing PATH.
set "SSFO_MANAGED_VERSION=3.15.3"
set "SSFO_MANAGED_ROOT=%LOCALAPPDATA%\SIMC_Secondary_Optimizer\managed-python\%SSFO_MANAGED_VERSION%-amd64"
set "SSFO_MANAGED_BASE=%SSFO_MANAGED_ROOT%\runtime"
set "MANAGED_PY=%SSFO_MANAGED_ROOT%\venv\Scripts\python.exe"
if exist "%SSFO_MANAGED_ROOT%\ready.sha256" if exist "%MANAGED_PY%" (
  "%MANAGED_PY%" -I -c "import sys,sysconfig,os,pathlib,fastapi,uvicorn,py7zr; root=pathlib.Path(os.environ['SSFO_MANAGED_ROOT']); assert sys.implementation.name=='cpython' and sys.version.split()[0]==os.environ['SSFO_MANAGED_VERSION'] and sysconfig.get_platform()=='win-amd64' and not sysconfig.get_config_var('Py_GIL_DISABLED'); assert pathlib.Path(sys.base_prefix).resolve()==pathlib.Path(os.environ['SSFO_MANAGED_BASE']).resolve() and sys.prefix!=sys.base_prefix; assert (root/'ready.sha256').read_text().strip()==(root/'runtime'/'.ssfindout-runtime-sha256').read_text().strip()" >nul 2>&1
  if not errorlevel 1 goto :managed_start
)
rem Existing --check is non-interactive when the old working runtime is present.
if /I "%~1"=="--check" goto :legacy_runtime
if /I "%~2"=="--check" goto :legacy_runtime
if not exist "SETUP_SSfindout_PYTHON.ps1" goto :legacy_runtime
if /I "%PROCESSOR_ARCHITECTURE%"=="AMD64" goto :managed_setup
if /I "%PROCESSOR_ARCHITEW6432%"=="AMD64" goto :managed_setup
goto :legacy_runtime

:managed_setup
echo [SETUP] Recommended SSfindout Python %SSFO_MANAGED_VERSION% has not been set up.
echo         The official runtime and web libraries go into an app-only folder.
echo         Your other Python installations, PATH, SimC, results and caches stay unchanged.
choice /C YN /N /M "Set up recommended Python now? [Y/N]: "
if errorlevel 2 goto :legacy_runtime
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "%~dp0SETUP_SSfindout_PYTHON.ps1"
if errorlevel 1 goto :legacy_runtime

:managed_start
set "VENV_PY=%MANAGED_PY%"
rem Do not inherit an unrelated Python installation's import environment.
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
echo [READY] SSfindout managed Python %SSFO_MANAGED_VERSION%.
goto :start_app

:legacy_runtime
echo [COMPAT] Using the existing compatible Python path, not the recommended runtime.

rem v859: an existing working user runtime is sufficient even if a
rem newer shell cannot discover the system Python used to create it.
rem Check it before PATH, winget or any dependency repair prompt.
set "VENV_DIR=%LOCALAPPDATA%\SIMC_Secondary_Optimizer\web-python"
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
if exist "%VENV_PY%" (
  "%VENV_PY%" -c "import sys,fastapi,uvicorn,py7zr; sys.exit(0 if sys.version_info.major == 3 and sys.version_info.minor >= 12 else 1)" >nul 2>&1
  if not errorlevel 1 goto :start_app
)

:check_python
set "SYS_PY="
set "SYS_PY_EXE="
where py >nul 2>&1
if not errorlevel 1 (
  py -3 -c "import sys; sys.exit(0 if sys.version_info.major == 3 and sys.version_info.minor >= 12 else 1)" >nul 2>&1
  if not errorlevel 1 set "SYS_PY=py -3"
)
if not defined SYS_PY (
  where python >nul 2>&1
  if not errorlevel 1 (
    python -c "import sys; sys.exit(0 if sys.version_info.major == 3 and sys.version_info.minor >= 12 else 1)" >nul 2>&1
    if not errorlevel 1 set "SYS_PY=python"
  )
)
rem v575: winget Python.Python.3.12 may be installed while this CMD's
rem PATH remains stale. Verify standard per-user/machine paths directly.
rem No download, registry write, PATH change, or Native call is performed.
if not defined SYS_PY (
  if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" -c "import sys; sys.exit(0 if sys.version_info.major == 3 and sys.version_info.minor >= 12 else 1)" >nul 2>&1
    if not errorlevel 1 set "SYS_PY_EXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
  )
)
if not defined SYS_PY if not defined SYS_PY_EXE (
  if exist "%ProgramFiles%\Python312\python.exe" (
    "%ProgramFiles%\Python312\python.exe" -c "import sys; sys.exit(0 if sys.version_info.major == 3 and sys.version_info.minor >= 12 else 1)" >nul 2>&1
    if not errorlevel 1 set "SYS_PY_EXE=%ProgramFiles%\Python312\python.exe"
  )
)
if not defined SYS_PY if not defined SYS_PY_EXE goto :python_missing

:setup_venv
echo [SETUP] Python 3.12+ found. Web libraries need setup.
echo         Libraries will go into your local app environment:
echo         %VENV_DIR%
echo         Existing SimC files, settings, and results stay unchanged.
choice /C YN /N /M "Install or repair web libraries now? [Y/N]: "
if errorlevel 2 goto :cancelled
echo.
if not exist "%VENV_PY%" (
  if defined SYS_PY_EXE (
    "%SYS_PY_EXE%" -m venv "%VENV_DIR%"
    if errorlevel 1 goto :venv_failed
  ) else (
    %SYS_PY% -m venv "%VENV_DIR%"
    if errorlevel 1 goto :venv_failed
  )
)
"%VENV_PY%" -m pip install --disable-pip-version-check --no-input -r "requirements-web.txt"
if errorlevel 1 goto :pip_failed
"%VENV_PY%" -c "import sys,fastapi,uvicorn,py7zr; sys.exit(0 if sys.version_info.major == 3 and sys.version_info.minor >= 12 else 1)" >nul 2>&1
if errorlevel 1 goto :pip_failed
echo [READY] Web libraries installed.
echo.

:start_app
if /I "%~1"=="--check" (
  if /I "%APP_ENTRY%"=="addons\ssfindout_addon_b_web.py" (
    "%VENV_PY%" -c "import sys; sys.path.insert(0,'runner'); sys.path.insert(0,'addons'); import ssfindout_addon_b_web"
    if errorlevel 1 goto :app_failed
    echo [READY] Addon A and B included in the unified app.
  )
  if /I "%APP_ENTRY%"=="addons\ssfindout_addon_a_web.py" (
    "%VENV_PY%" -c "import sys; sys.path.insert(0,'runner'); sys.path.insert(0,'addons'); import ssfindout_addon_a_web"
    if errorlevel 1 goto :app_failed
    echo [READY] Addon A included in the unified app.
  )
  echo [READY] Local Python environment is working. No server started.
  goto :ok
)
if /I "%~1"=="--addon-a" if /I "%~2"=="--check" (
  "%VENV_PY%" -c "import sys; sys.path.insert(0,'runner'); sys.path.insert(0,'addons'); import ssfindout_addon_a_web"
  if errorlevel 1 goto :app_failed
  echo [READY] Optional Addon A and existing local Python environment. No server started.
  goto :ok
)
echo [START] Opening local app. Close this window or press Ctrl+C to stop it.
echo [START] http://127.0.0.1:8765/
echo.
set "BATCH_ROOT="
if exist "%~dp0..\v147_batch\" set "BATCH_ROOT=%~dp0..\v147_batch"
if not defined BATCH_ROOT if exist "%USERPROFILE%\SIMC_Secondary_Optimizer\v147_batch\" set "BATCH_ROOT=%USERPROFILE%\SIMC_Secondary_Optimizer\v147_batch"
if defined BATCH_ROOT (
  "%VENV_PY%" "%APP_ENTRY%" --open-browser --batch-root "%BATCH_ROOT%"
) else (
  "%VENV_PY%" "%APP_ENTRY%" --open-browser
)
set "APP_EXIT=%ERRORLEVEL%"
if not "%APP_EXIT%"=="0" goto :app_failed
goto :ok

:python_missing
if "%PYTHON_INSTALL_ATTEMPTED%"=="1" goto :manual_python
echo [PYTHON] Python 3.12 or newer was not found.
where winget >nul 2>&1
if errorlevel 1 goto :manual_python
choice /C YN /N /M "Install official Python 3.12 with Windows Package Manager? [Y/N]: "
if errorlevel 2 goto :manual_python
set "PYTHON_INSTALL_ATTEMPTED=1"
winget install --id Python.Python.3.12 --exact --source winget --accept-source-agreements --accept-package-agreements
if errorlevel 1 goto :manual_python
echo [PYTHON] Installation attempted. Rechecking...
goto :check_python

:manual_python
echo Please install Python 3.12+ from the official Python website,
echo then double-click this helper again.
echo https://www.python.org/downloads/windows/
choice /C YN /N /M "Open the official Python download page? [Y/N]: "
if not errorlevel 2 start "" "https://www.python.org/downloads/windows/"
goto :failed

:venv_failed
echo [ERROR] Could not make a user-local Python environment.
goto :failed
:pip_failed
echo [ERROR] Dependency install failed. Read the pip error above.
echo Check internet access and the requirements-web.txt file.
echo No optimizer or SimC run was started.
goto :failed
:app_failed
echo [ERROR] The local web server exited with an error.
echo Check the output above or whether port 8765 is already in use.
goto :failed
:cancelled
echo [CANCELLED] No package installation was requested.
goto :ok
:folder_error
echo [ERROR] Could not open the extracted folder.
goto :failed
:failed
echo.
echo Press any key to close this window.
pause >nul
popd >nul 2>&1
endlocal
exit /b 1
:ok
popd >nul 2>&1
endlocal
exit /b 0
