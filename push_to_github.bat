@echo off
cd /d "%~dp0"
echo Pushing to GitHub...
echo If a browser window opens, sign in with your GitHub account and click Authorize.
git push -u origin main
echo.
echo If it says "remote: Repository not found", the repository does not exist yet on GitHub.
echo Create it first at https://github.com/new  (name: eeg-alpha-reactivity, Public, do NOT add README/.gitignore/license)
pause
