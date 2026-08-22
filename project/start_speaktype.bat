@echo off
chcp 65001 > nul
title SpeakType Runner
cls

echo ===================================================
echo   SpeakType (GigaAM ONNX Voice Input)
echo ===================================================
echo.

:: Переходим в директорию скрипта
cd /d "%~dp0"

:: Указываем локальный оффлайн-кэш для моделей HuggingFace
if exist "%~dp0.cache\huggingface" (
    set "HF_HOME=%~dp0.cache\huggingface"
)

:: 1. Проверяем работоспособность локального venv
if exist "%~dp0venv\Scripts\python.exe" (
    "%~dp0venv\Scripts\python.exe" -c "import onnx_asr" 2>nul
    if %errorlevel% equ 0 (
        echo [OK] Локальное окружение venv готово к работе.
        echo Запуск SpeakType...
        "%~dp0venv\Scripts\python.exe" -m src.voice_input.main
        goto :END
    )
)

:: 2. Если перенесли на другой ПК и venv поврежден или отсутствует:
echo [!] Локальное окружение не найдено или требует настройки на новом ПК.
echo [!] Запускается автоматическая инициализация зависимостей...
echo.

:: Ищем глобальный Python
set "PY_CMD="
where python >nul 2>nul && set "PY_CMD=python"
if not defined PY_CMD (
    where py >nul 2>nul && set "PY_CMD=py -3.11"
)
if not defined PY_CMD (
    where py >nul 2>nul && set "PY_CMD=py"
)

if not defined PY_CMD (
    echo ===================================================
    echo ОШИБКА: Python не обнаружен в системе!
    echo Пожалуйста, установите Python 3.10 или 3.11 с сайта:
    echo https://www.python.org/downloads/
    echo (Не забудьте поставить галочку "Add python.exe to PATH")
    echo ===================================================
    pause
    exit /b 1
)

echo Создание виртуального окружения через %PY_CMD%...
%PY_CMD% -m venv "%~dp0venv"
if %errorlevel% neq 0 (
    echo Ошибка при создании venv.
    pause
    exit /b 1
)

echo Установка необходимых библиотек из requirements.txt...
"%~dp0venv\Scripts\python.exe" -m pip install --upgrade pip
"%~dp0venv\Scripts\pip.exe" install -r "%~dp0requirements.txt"

echo.
echo [OK] Окружение успешно настроено! Запуск SpeakType...
"%~dp0venv\Scripts\python.exe" -m src.voice_input.main

:END
echo.
echo Приложение завершило работу.
pause