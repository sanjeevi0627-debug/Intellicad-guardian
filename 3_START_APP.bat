@echo off
title IntelliCAD Guardian - App
cd /d "%~dp0"
set PY=%USERPROFILE%\anaconda3\envs\guardian\python.exe
echo Starting app... your browser will open. Keep this black window open.
"%PY%" -m streamlit run app.py
pause
