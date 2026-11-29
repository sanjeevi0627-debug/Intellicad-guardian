@echo off
title IntelliCAD Guardian - Demo
cd /d "%~dp0"
set PY=%USERPROFILE%\anaconda3\envs\guardian\python.exe

echo ===== Creating test CAD models =====
"%PY%" make_test_models.py

echo.
echo ===== Cleansing one model as an example =====
"%PY%" main.py samples\defect_unsewn_faces.step --approve all

echo.
echo ===== Running full evaluation on all test models =====
"%PY%" evaluate.py

echo.
echo Done. Results are in the "output" folder.
pause
