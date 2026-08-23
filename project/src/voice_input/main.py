# src/voice_input/main.py

import logging
import os
import json
from collections import deque
from .tray_menu import setup_tray_icon
from .hotkey_manager import HotkeyManager
from .audio_recorder_simple import AudioRecorder
from .speech_recognizer import SpeechRecognizer
from .typing_manager_clipboard import type_text_via_clipboard
from .logging_manager import setup_logging
from .config import load_config, save_config

def main():
    """Main function to run the application."""
    setup_logging(debug=False)
    
    config = load_config()
    logging.info(f"Loaded config: hotkey={config.hot_key}")

    app_state = {
        'config': config,
        'save_config': save_config,
        'recent_texts': deque(maxlen=10),
        'recorder': AudioRecorder(),
        'recognizer': SpeechRecognizer(),
        'hotkey_manager': None,
        'icon': None
    }

    def recognition_callback(text, error=None):
        if error: 
            logging.error(f"Recognition Error: {error}")
        elif text:
            logging.info(f"Recognition callback called with text: '{text}'")
            app_state['recent_texts'].appendleft(text)
            if 'update_menu' in app_state:
                app_state['update_menu']()
            logging.info(f"About to call type_text_via_clipboard for: '{text}'")
            type_text_via_clipboard(text)
            logging.info(f"Finished calling type_text_via_clipboard for: '{text}'")

    app_state['recognizer'].language = "ru-RU"
    
    # Check microphone availability
    mic_available = app_state['recorder'].check_microphone_availability()
    if not mic_available:
        logging.error("No microphone detected - recording will not work")
        try:
            from plyer import notification
            notification.notify(
                title="SpeakType - Ошибка",
                message="❌ Микрофон не обнаружен\nПодключите микрофон и перезапустите программу",
                timeout=10
            )
        except Exception as e:
            logging.error(f"Could not show microphone error notification: {e}")
    else:
        logging.info("Microphone detected - preparing for recording")
    
    # Prepare recorder for instant recording
    app_state['recorder'].prepare_for_instant_recording()
    
    app_state['hotkey_manager'] = HotkeyManager(
        app_state['recorder'], 
        app_state['recognizer'], 
        recognition_callback,
        config.hot_key
    )

    app_state['hotkey_manager'].start()
    
    # This call is blocking and will run until on_exit calls icon.stop()
    setup_tray_icon(app_state)

    # --- Cleanup after the icon has been stopped ---
    logging.info("Stopping background services...")
    app_state['hotkey_manager'].stop()
    app_state['recognizer'].stop()
    app_state['recorder'].close()
    logging.info("Application has been shut down.")

if __name__ == "__main__":
    import sys
    
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    root.addHandler(handler)
    
    logging.info("--- ЗАПУСК SPEAKTYPE ---")
    
    try:
        main()
    except Exception as e:
        logging.error(f"Произошла ошибка внутри функции main: {e}", exc_info=True)