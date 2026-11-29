# src/voice_input/tray_menu.py

import pystray
from PIL import Image, ImageDraw
import pyperclip
import logging
import sys
import os

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller."""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def create_normal_icon(width=64, height=64):
    """Create normal system tray icon using SpeakType orange icon."""
    try:
        size_map = {16: "16", 24: "32", 32: "32", 48: "48", 64: "64", 128: "128", 256: "256"}
        size_suffix = size_map.get(width, "32")
        icon_path = resource_path(f"assets/icons/mic_orange_{size_suffix}.png")
        
        try:
            image = Image.open(icon_path)
            if image.size != (width, height):
                image = image.resize((width, height), Image.Resampling.LANCZOS)
            return image
        except FileNotFoundError:
            if size_suffix != "32":
                fallback_path = resource_path("assets/icons/mic_orange_32.png")
                image = Image.open(fallback_path)
                image = image.resize((width, height), Image.Resampling.LANCZOS)
                return image
            raise
            
    except Exception as e:
        logging.warning(f"Could not load SpeakType icon: {e}, using fallback")
        image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        dc = ImageDraw.Draw(image)
        dc.rounded_rectangle([width//4, height//6, 3*width//4, 2*height//3], 
                            radius=width//8, fill=(255, 140, 0, 255), outline=(255, 100, 0, 255), width=2)
        dc.rectangle([width//2-2, 2*height//3, width//2+2, 5*height//6], fill=(255, 140, 0, 255))
        dc.ellipse([width//3, 5*height//6-4, 2*width//3, 5*height//6+4], fill=(255, 140, 0, 255))
        return image

# --- Menu Actions ---
def on_exit(icon, item, app_state):
    """Robust exit function to clean up all resources."""
    logging.info("Exit selected. Stopping all services...")
    if app_state.get('hotkey_manager'):
        app_state['hotkey_manager'].stop()
    if app_state.get('recognizer'):
        app_state['recognizer'].stop()
    if app_state.get('recorder'):
        app_state['recorder'].close()
    if app_state.get('icon'):
        app_state['icon'].stop()

def on_copy_text(icon, item, text):
    """Копирует текст из истории в буфер обмена."""
    pyperclip.copy(text)
    logging.info(f"Copied to clipboard: {text}")
    try:
        from plyer import notification
        display_text = text if len(text) < 30 else text[:27] + "..."
        notification.notify(
            title="SpeakType",
            message=f"Скопировано: {display_text}",
            timeout=2
        )
    except Exception as e:
        logging.warning(f"Could not show copy notification: {e}")

def on_open_dictionary(icon, item):
    """Открывает dictionary.json в блокноте для редактирования (надежная автономная версия)."""
    try:
        import shutil
        import subprocess

        # Базовая директория: там, где лежит .exe (при сборке) или скрипт (при разработке)
        base_dir = os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__))
        if getattr(sys, 'frozen', False):
            # Если frozen (PyInstaller), то exe лежит в dist\SpeakType, значит и словарь должен быть там же
            target_path = os.path.join(base_dir, "dictionary.json")
        else:
            # При разработке — в корне проекта (на два уровня выше src/voice_input)
            project_root = os.path.dirname(os.path.dirname(base_dir))
            target_path = os.path.join(project_root, "dictionary.json")

        # Если файла рядом с исполняемым файлом нет, пробуем достать из ресурсов (sys._MEIPASS или resource_path)
        if not os.path.exists(target_path):
            bundled_res = resource_path("dictionary.json")
            if os.path.exists(bundled_res) and bundled_res != target_path:
                shutil.copy2(bundled_res, target_path)
                logging.info(f"Copied bundled dictionary from {bundled_res} to {target_path}")

        # Если файла всё еще нет нигде, создадим базовый пустой словарь
        if not os.path.exists(target_path):
            import json
            with open(target_path, "w", encoding="utf-8") as f:
                json.dump({"пример": "слово"}, f, ensure_ascii=False, indent=4)
            logging.info(f"Created default dictionary at {target_path}")

        # Открываем через Блокнот явно, гарантированно работая на любом ПК
        subprocess.Popen(["notepad.exe", target_path])
        logging.info(f"Opened dictionary in Notepad: {target_path}")

    except Exception as e:
        logging.error(f"Error opening dictionary: {e}")

# --- Menu Generation ---
def create_menu_items(app_state):
    """Генератор пунктов меню системного трея."""
    
    # Подменю истории
    def create_history_submenu():
        for text in list(app_state.get('recent_texts', [])):
            display_text = text if len(text) < 40 else text[:37] + "..."
            def make_copy_callback(original_text):
                return lambda icon, item: on_copy_text(icon, item, original_text)
            yield pystray.MenuItem(display_text, make_copy_callback(text))
        if not app_state['recent_texts']:
            yield pystray.MenuItem("История пуста", None, enabled=False)

    yield pystray.MenuItem("📜 История ввода", pystray.Menu(lambda: create_history_submenu()))
    yield pystray.MenuItem("📖 Словарь терминов", on_open_dictionary)
    yield pystray.Menu.SEPARATOR
    yield pystray.MenuItem("❌ Выход", lambda icon, item: on_exit(icon, item, app_state))

def update_menu(app_state):
    """Updates the tray icon menu."""
    if app_state.get('icon'):
        app_state['icon'].menu = pystray.Menu(lambda: create_menu_items(app_state))
        app_state['icon'].update_menu()

def setup_tray_icon(app_state):
    """Creates and runs the system tray icon."""
    icon_image = create_normal_icon()
    
    icon = pystray.Icon(
        "speaktype",
        icon=icon_image,
        title="SpeakType — Голосовой ввод (GigaAM ONNX)",
        menu=pystray.Menu(lambda: create_menu_items(app_state))
    )
    
    app_state['icon'] = icon
    app_state['update_menu'] = lambda: update_menu(app_state)
    
    logging.info("Tray icon started.")
    icon.run()
