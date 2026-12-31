@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "C:\Program Files\Python310\python.exe" (
  start "" "C:\Program Files\Python310\python.exe" "scripts\tia_copilot_gui.py"
) else (
  start "" python "scripts\tia_copilot_gui.py"
)
