@echo off
rem Double-click this to refresh the activity page with today's real data.
cd /d "%~dp0"
python scripts\sync_activity.py %*
if errorlevel 1 (
  echo.
  echo Sync did not write anything. Is ActivityWatch running?
) else (
  echo.
  echo Done. Refresh http://127.0.0.1:5000/activity
)
echo.
pause
