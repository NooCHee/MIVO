
@echo off
title MIVO Launcher

set "ROOT=C:\Users\Acer\MIVO"
set "PYTHON=D:\MIVO-ComputerVision\venv\Scripts\python.exe"

echo Starting MIVO...

REM Start local AAC website
start "MIVO Website" cmd /k "cd /d %ROOT% && %PYTHON% -m http.server 5500 --bind 127.0.0.1"

timeout /t 2 /nobreak >nul

REM Start gesture server
start "MIVO Gesture Server" cmd /k "cd /d %ROOT%\ComputerVision && %PYTHON% gesture_server.py"

timeout /t 2 /nobreak >nul

REM Start facial recognition
start "MIVO Computer Vision" cmd /k "cd /d %ROOT%\ComputerVision && %PYTHON% Experiments\V1_BlendShapeAnalysis.py"

timeout /t 3 /nobreak >nul

REM Open AAC
start "" "http://127.0.0.1:5500/AAC/"

echo MIVO started!
