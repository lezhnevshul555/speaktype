# AGENTS.md — SpeakType Project Guidelines

## 🚨 С чего начинать работу (Алгоритм для агентов)
Перед тем как вносить любые изменения, запускать скрипты или собирать проект, агент **обязан**:
1. **Изучить структуру папок**: понять, где лежат исходники (`src/voice_input/`), модели (`model/`), конфиги (`config.json`, `dictionary.json`) и готовый дистрибутив (`dist/SpeakType/`).
2. **Проверить окружение**: использовать Python 3.11 из виртуального окружения (`venv/Scripts/python.exe`), а не системный Python наугад.
3. **Проверить логику путей**: при добавлении новых файлов или работе с ресурсами всегда учитывать, что программа может запускаться как из исходников, так и из скомпилированного портативного `.exe` (через `sys._MEIPASS` и рядом с исполняемым файлом).

## ⚠️ Типичные ошибки (Чего делать НЕЛЬЗЯ)
- **Относительные импорты**: Не ломать импорты внутри `src/voice_input/`. Все модули (`tray_menu`, `hotkey_manager`, `speech_recognizer`, `config`, `audio_recorder_simple`) должны корректно импортироваться как при запуске через `main.py`, так и при упаковке в PyInstaller.
- **Потеря конфигурации и словаря**: Нельзя жестко зашивать пути к файлам конфигурации или словарю на диск (`C:\...`). `dictionary.json` и `config.json` должны всегда находиться и редактироваться **строго рядом с `SpeakType.exe`** в портативной папке, с автоматическим резервным копированием из бандла при первом запуске.
- **Засорение корня проекта**: Не оставлять артефакты сборки, временные логи или копии `.exe` в корне `C:\SpeakType`. Все сборки идут строго в `dist\SpeakType\`.
- **Энергетический гейт и тайминги**: Не возвращать агрессивную обрезку тишины (Energy Gate) или задержки на отпускание клавиши без крайней необходимости — это приводит к проглатыванию последних слов и окончаний фраз.

## Core Architecture & Execution
- **Language**: Python 3.11 (matches original PyInstaller freeze and dependencies).
- **Engine**: GigaAM v2 RNNT (ONNX quantization int8) located in model/.
- **Configuration**: config.json (hotkey settings, indicator color) and dictionary.json (340+ fast single-pass regex replacement rules).
- **Source Layout**: Python source files reside in src/voice_input/.

## Build & PyInstaller Rules
- When building SpeakType.exe via PyInstaller (`build_exe.py`), use `--paths=src/voice_input` and collect required packages (`onnx_asr`, `onnxruntime`, `pystray`, `PIL`, `pynput`, `plyer`).
- The portable package requires SpeakType.exe, _internal/, model/, config.json, and dictionary.json to reside together in the output folder (dist/SpeakType/).