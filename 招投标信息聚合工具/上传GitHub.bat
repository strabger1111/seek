@echo off
chcp 65001 >nul
title ??? GitHub

echo ============================================================
echo   ??????? GitHub...
echo   ??: strabger1111/seek
echo ============================================================
echo.

cd /d D:\codexdwendan\?????????

:: Check git
where git >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo [??] ???? git?????: https://git-scm.com/downloads
    pause
    exit /b 1
)

echo [1/4] ?????...
if exist .git (
    echo   ??? git ??
) else (
    git init
)

echo [2/4] ????...
git add .

echo [3/4] ????...
git commit -m "Initial commit: bid aggregator tool"

echo [4/4] ??? GitHub...
git remote add origin https://github.com/strabger1111/seek.git 2>nul
git push -u origin main

echo.
echo ============================================================
echo  ??????: https://github.com/strabger1111/seek
echo ============================================================
pause
