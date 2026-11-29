@echo off
title IntelliCAD Guardian - One-time setup
set PY=%USERPROFILE%\anaconda3\envs\guardian\python.exe
set CONDA=%USERPROFILE%\anaconda3\Scripts\conda.exe

if not exist "%CONDA%" (
  echo Anaconda was not found at %USERPROFILE%\anaconda3
  echo Please install Anaconda or Miniconda first, then run this again.
  pause
  exit /b
)

if not exist "%PY%" (
  echo Creating environment...
  "%CONDA%" create -n guardian python=3.10 -y
)

"%PY%" -c "from OCC.Core.gp import gp_Pnt" 2>nul
if errorlevel 1 (
  echo Installing CAD engine, this takes several minutes. Please wait...
  "%CONDA%" install -n guardian -c conda-forge pythonocc-core=7.7.2 -y
)

echo Installing other packages...
"%PY%" -m pip install pyyaml streamlit pandas

"%PY%" -c "from OCC.Core.gp import gp_Pnt; print('SETUP OK - you can now run 2_RUN_DEMO.bat')"
pause
