@echo off
cd /d "%~dp0"

powershell -NoProfile -Command "$timer = [System.Diagnostics.Stopwatch]::StartNew(); python src\analysis.py; $code = $LASTEXITCODE; $timer.Stop(); Write-Host ('Total execution time: {0:F2} seconds' -f $timer.Elapsed.TotalSeconds); exit $code"

exit /b %ERRORLEVEL%