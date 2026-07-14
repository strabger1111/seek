@echo off
chcp 65001 >nul
title ?????????

echo ============================================================
echo         ????????? - ????
echo ============================================================
echo.

:: Check Python
where python >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo [??] ???? Python????? Python 3.9+
    echo        ????: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

:: Check Python version
python -c "import sys; ver=sys.version_info; exit(0 if ver.major==3 and ver.minor>=9 else 1)"
if %ERRORLEVEL% neq 0 (
    echo [??] ?? Python 3.9 ?????
    python --version
    pause
    exit /b 1
)

echo [1/3] Python ??????

:: Install dependencies
echo [2/3] ?????????...
python -c "import flask, requests, bs4, docx, apscheduler, jieba, lxml, waitress" 2>nul
if %ERRORLEVEL% neq 0 (
    echo        ???? Python ???...
    pip install -r requirements.txt -q
    pip install waitress -q
    if %ERRORLEVEL% neq 0 (
        echo [??] ??????????????
        pause
        exit /b 1
    )
    echo        ??????
) else (
    echo        ?????
)

:: Start server
echo [3/3] ???????...
echo.
echo ============================================================
echo   Web ??: http://127.0.0.1:5000
echo   API ??: http://127.0.0.1:5000/api
echo.
echo   ? Ctrl+C ?????
echo ============================================================
echo.

start http://127.0.0.1:5000
python serve.py

pause
