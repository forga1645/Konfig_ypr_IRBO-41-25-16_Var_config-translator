@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0"
set PYTHONPATH=%CD%\src

set PYTHON_EXE=
if exist ".venv\Scripts\python.exe" set PYTHON_EXE=.venv\Scripts\python.exe
if not defined PYTHON_EXE if exist "venv\Scripts\python.exe" set PYTHON_EXE=venv\Scripts\python.exe

if not defined PYTHON_EXE (
    where py >nul 2>nul && set PYTHON_EXE=py -3
)
if not defined PYTHON_EXE (
    where python >nul 2>nul && set PYTHON_EXE=python
)
if not defined PYTHON_EXE (
    echo Ошибка: Python 3.11+ не найден в PATH.
    pause
    exit /b 1
)

if "%~1"=="" (
    if exist "examples\web_server.cfg" (
        echo Запуск демонстрации на примере examples\web_server.cfg ...
        %PYTHON_EXE% -m config_translator -o output.json < examples\web_server.cfg
        if !errorlevel!==0 (
            echo.
            echo Результат успешно записан в output.json:
            type output.json
        ) else (
            echo.
            echo Ошибка при выполнении транслятора.
        )
    ) else (
        %PYTHON_EXE% -m config_translator --help
    )
    echo.
    pause
    exit /b !errorlevel!
)

%PYTHON_EXE% -m config_translator %*
exit /b !errorlevel!