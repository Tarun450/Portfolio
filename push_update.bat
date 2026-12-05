@echo off
:: push_update.bat
:: Runs the activity sync, commits the updated data/activity.json, and pushes to origin.
:: Intended to be run daily from the portfolio repo root.

cd /d "%~dp0"
echo [1/4] Running activity sync...
python scripts/sync_activity.py
if errorlevel 1 (
    echo Sync failed. See output above.
    pause
    exit /b 1
)

echo [2/4] Checking git status...
git status --porcelain data/activity.json | findstr /r "^" >nul
if errorlevel 1 (
    echo No changes to activity.json — nothing to commit.
    echo [3/4] Done.
    pause
    exit /b 0
)

echo [3/4] Committing changes...
set DATESTAMP=%DATE:~-4,4%-%DATE:~-10,2%-%DATE:~-7,2%
git add data/activity.json
git commit -m "chore: daily activity update %DATESTAMP%"
if errorlevel 1 (
    echo Commit failed.
    pause
    exit /b 1
)

echo [4/4] Pushing to origin...
git push
if errorlevel 1 (
    echo Push failed. Check your remote and credentials.
    pause
    exit /b 1
)

echo.
echo All done — your live site will show the updated activity within ~30s.
