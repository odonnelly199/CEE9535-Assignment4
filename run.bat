@echo off
cd /d %~dp0
python src\analysis.py || exit /b 1
