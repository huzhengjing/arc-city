@echo off
setlocal
pushd "%~dp0"
set "PY=python"
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 set "PY=py -3"
%PY% -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if errorlevel 1 (
 echo Install Python 3.10+ from python.org and retry.
 goto done
)
%PY% -X utf8 scripts\setup.py
if errorlevel 1 (
 echo Check FFmpeg, FFprobe and fonts. See references\install.md.
 choice /m "Install Python packages into .deps via pip and retry"
 if errorlevel 2 goto done
 %PY% -X utf8 scripts\setup.py --deps
 if errorlevel 1 goto done
)
choice /c CAX /m "C=Codex A=Claude Code X=exit"
if errorlevel 3 goto done
if errorlevel 2 (
 %PY% -X utf8 scripts\setup.py --install claude
) else (
 %PY% -X utf8 scripts\setup.py --install codex
)
:done
popd
pause
