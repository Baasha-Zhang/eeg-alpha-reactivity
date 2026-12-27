@echo off
setlocal
cd /d "%~dp0"

set "GITBIN=D:\WorkBuddy\versions\5.13.2\resources\vendor\PortableGit\mingw64\bin"
if not exist "%GITBIN%\git.exe" set "GITBIN=D:\WorkBuddy\versions\5.13.2\resources\vendor\PortableGit\cmd"
if not exist "%GITBIN%\git.exe" set "GITBIN=C:\Users\45192\.workbuddy\binaries\PortableGit\versions\1.3.0\bin"
if not exist "%GITBIN%\git.exe" (
  echo [ERROR] git.exe not found. Send this message back to me.
  pause
  exit /b 1
)
set "PATH=%GITBIN%;%PATH%"
set "GIT=%GITBIN%\git.exe"

echo ============================================
echo  Push eeg-alpha-reactivity to GitHub
echo ============================================
echo.
echo [1/3] Remote:
"%GIT%" remote -v > push_log.txt 2>&1
type push_log.txt
echo.
echo [2/3] Pushing ... a browser window may open. Sign in as Baasha-Zhang and click Authorize.
"%GIT%" -c http.sslBackend=schannel -c http.schannelCheckRevoke=false push -u origin main >> push_log.txt 2>&1
set "RC=%ERRORLEVEL%"
echo.
echo [3/3] Exit code %RC%
echo --------------------------------------------
type push_log.txt
echo --------------------------------------------
if "%RC%"=="0" goto ok
echo.
echo FAILED. Copy the text above and send it back to me.
goto end
:ok
echo.
echo SUCCESS. Open https://github.com/Baasha-Zhang/eeg-alpha-reactivity
:end
echo.
echo Log saved to push_log.txt
pause
