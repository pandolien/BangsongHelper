@echo off
setlocal
cd /d "%~dp0"

rem ==========================================================================
rem  BangsongHelper updater
rem    - Downloads the newest program files, KEEPING your settings
rem      (data\init.json, your game pairs in data\game_map.txt, records, Log folder).
rem    - Uses git when it is installed and this folder was made with "git clone".
rem      Otherwise update_zip.ps1 downloads the newest zip from GitHub instead,
rem      so git is NOT required.
rem    - run.bat calls this automatically on every start:  update.bat /nopause /quiet
rem      (create an empty file named no_update.txt next to run.bat to turn that off)
rem  NOTE: keep this file ASCII only. Korean text breaks cmd.exe parsing.
rem ==========================================================================

set "NOPAUSE="
set "QUIET="
if /i "%~1"=="/nopause" set "NOPAUSE=1"
if /i "%~2"=="/nopause" set "NOPAUSE=1"
if /i "%~1"=="/quiet" set "QUIET=1"
if /i "%~2"=="/quiet" set "QUIET=1"
set "RESULT=0"

if not defined QUIET (
    echo ============================================
    echo   BangsongHelper update
    echo ============================================
    echo.
)

where git >nul 2>nul
if errorlevel 1 goto :ZipUpdate
if not exist ".git" goto :ZipUpdate

for /f %%H in ('git rev-parse --short HEAD 2^>nul') do set "OLD_HEAD=%%H"

rem 1) Save a copy of your settings and game pairs first (the backups are never uploaded)
if exist "data\init.json" copy /y "data\init.json" "data\init.backup.json" >nul
if exist "data\game_map.txt" copy /y "data\game_map.txt" "data\game_map.backup.txt" >nul

rem 2) Put the tracked originals back so the update cannot collide with your edits
git checkout -- data/init.json >nul 2>nul
git checkout -- data/game_map.txt >nul 2>nul

rem 3) Download (gives up if the network stalls)
rem    .update_version means update_zip.ps1 updated the files while git was missing.
rem    The files then match a newer version than git knows, so line git up with it once.
if exist ".update_version" goto :GitResync
git -c http.lowSpeedLimit=1000 -c http.lowSpeedTime=20 pull --ff-only
set "RESULT=%errorlevel%"
goto :Restore

:GitResync
git -c http.lowSpeedLimit=1000 -c http.lowSpeedTime=20 fetch origin main
set "RESULT=%errorlevel%"
if not "%RESULT%"=="0" goto :Restore
git reset --hard FETCH_HEAD >nul
set "RESULT=%errorlevel%"
if "%RESULT%"=="0" del ".update_version" >nul 2>nul

:Restore

rem 4) Always put YOUR settings back (even when the update failed)
if exist "data\init.backup.json" copy /y "data\init.backup.json" "data\init.json" >nul

rem    Game pairs: new pairs from the update + the ones you made (yours win)
if exist "data\game_map.backup.txt" (
    set "MERGED="
    if exist ".venv\Scripts\python.exe" (
        ".venv\Scripts\python.exe" update_helper.py merge-game-map "data\game_map.backup.txt" "data\game_map.txt" && set "MERGED=1"
    ) else (
        py -3 update_helper.py merge-game-map "data\game_map.backup.txt" "data\game_map.txt" >nul 2>nul && set "MERGED=1"
    )
    if not defined MERGED copy /y "data\game_map.backup.txt" "data\game_map.txt" >nul
)

for /f %%H in ('git rev-parse --short HEAD 2^>nul') do set "NEW_HEAD=%%H"
if not "%RESULT%"=="0" (
    echo [update] The update failed - the program will keep working as before. Your settings are safe.
) else if not "%OLD_HEAD%"=="%NEW_HEAD%" (
    echo [update] Updated: %OLD_HEAD% to %NEW_HEAD%
) else (
    echo [update] Already up to date.
)

:End
if not defined NOPAUSE (
    echo.
    pause
)
exit /b %RESULT%


rem --------------------------------------------------------------------------
rem  No git (or a zip download): update_zip.ps1 downloads the newest zip from
rem  GitHub and copies it over this folder, keeping your settings.
rem  It may replace this very file, so the rest is one block that cmd.exe
rem  reads all at once. Do not put round brackets inside the block.
rem --------------------------------------------------------------------------
:ZipUpdate
(
    powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0update_zip.ps1"
    call set "RESULT=%%errorlevel%%"
    if not defined NOPAUSE echo.
    if not defined NOPAUSE pause
    call exit /b %%RESULT%%
)
