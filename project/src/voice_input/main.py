# src/voice_input/main.py

import logging
import os
import json
import locale
from collections import deque
import atexit
from .tray_menu import setup_tray_icon, update_tray_icon_status
from .hotkey_manager import HotkeyManager
from .audio_recorder_simple import AudioRecorder
from .speech_recognizer import SpeechRecognizer
from .typing_manager_clipboard import type_text_via_clipboard
from .logging_manager import setup_logging
from .config import load_config, save_config, AppConfig
from .network_monitor import NetworkMonitor
from .language_mapper import map_windows_to_google_language

def get_languages():
    # Use path relative to this main.py file
    languages_path = os.path.join(os.path.dirname(__file__), "languages.json")
    with open(languages_path, "r", encoding="utf-8") as f:
        return json.load(f)

def get_default_os_language():
    """
    Get default OS language and map to Google Speech language code.
    Uses language mapping table for accurate conversion.
    
    Returns:
        str: Google Speech API language code (fallback: en-US)
    """
    try:
        # Get Windows locale
        os_lang, _ = locale.getdefaultlocale()
        if not os_lang:
            logging.info("Could not detect OS language, using en-US")
            return "en-US"
        
        # Convert Windows format (zh_TW) to BCP-47 format (zh-TW)
        windows_locale = os_lang.replace('_', '-')
        
        # Use language mapper for conversion
        google_lang = map_windows_to_google_language(windows_locale)
        
        logging.info(f"OS language mapping: {os_lang} → {windows_locale} → {google_lang}")
        return google_lang
        
    except Exception as e:
        logging.error(f"Error determining OS language: {e}")
        return "en-US"

def write_pid_file():
    """Write process ID to file for safe termination."""
    pid_file = ".speaktype.pid"
    with open(pid_file, "w") as f:
        f.write(str(os.getpid()))
    logging.info(f"PID {os.getpid()} written to {pid_file}")

def cleanup_pid_file():
    """Clean up PID file on exit."""
    pid_file = ".speaktype.pid"
    try:
        if os.path.exists(pid_file):
            os.remove(pid_file)
            logging.info(f"PID file {pid_file} cleaned up")
    except Exception as e:
        logging.error(f"Could not clean up PID file: {e}")

def main():
    """Main function to run the application."""
    setup_logging(debug=False)  # Production mode - no debug logging
    
    # PID file management disabled for production
    # write_pid_file()
    # atexit.register(cleanup_pid_file)
    
    all_langs = get_languages()
    
    # Always use load_config() which handles file existence check internally
    config = load_config()
    logging.info(f"Loaded config with language: {config.language}")

    # Network status callback for tray icon updates
    def network_status_callback(is_online):
        """Called when network status changes."""
        update_tray_icon_status(app_state, is_online)
        if is_online:
            logging.info("Network connection restored - recording enabled")
            try:
                from plyer import notification
                notification.notify(
                    title="SpeakType",
                    message="✅ Network restored - Recording enabled",
                    timeout=3
                )
            except:
                pass
        else:
            logging.warning("Network connection lost - recording disabled")

    app_state = {
        'config': config,
        'save_config': save_config,
        'languages': all_langs,
        'recent_texts': deque(maxlen=10),
        'recorder': AudioRecorder(),
        'recognizer': SpeechRecognizer(),
        'network_monitor': NetworkMonitor(network_status_callback),
        'hotkey_manager': None,
        'icon': None
    }

    def recognition_callback(text, error=None):
        if error: 
            logging.error(f"Recognition Error: {error}")
        elif text:
            logging.info(f"Recognition callback called with text: '{text}'")
            app_state['recent_texts'].appendleft(text)
            # Update tray menu after adding new text
            if 'update_menu' in app_state:
                app_state['update_menu']()
            logging.info(f"About to call type_text_via_clipboard for: '{text}'")
            type_text_via_clipboard(text)
            logging.info(f"Finished calling type_text_via_clipboard for: '{text}'")

    app_state['recognizer'].language = "ru-RU"
    
    # Check microphone availability before preparing for recording
    mic_available = app_state['recorder'].check_microphone_availability()
    if not mic_available:
        logging.error("No microphone detected - recording will not work")
        try:
            from plyer import notification
            notification.notify(
                title="SpeakType - Error",
                message="❌ No microphone detected\nPlease connect a microphone and restart",
                timeout=10
            )
        except Exception as e:
            logging.error(f"Could not show microphone error notification: {e}")
    else:
        logging.info("Microphone detected - preparing for recording")
    
    # Prepare recorder for instant recording (uses system default microphone)
    app_state['recorder'].prepare_for_instant_recording()
    
    app_state['hotkey_manager'] = HotkeyManager(
        app_state['recorder'], 
        app_state['recognizer'], 
        recognition_callback,
        app_state['network_monitor'],
        config.hot_key
    )

    app_state['hotkey_manager'].start()
    
    # Start network monitoring
    app_state['network_monitor'].start()
    logging.info("Network monitor started")
    
    # This call is blocking and will run until on_exit calls icon.stop()
    setup_tray_icon(app_state)

    # --- Cleanup after the icon has been stopped ---
    logging.info("Stopping background services...")
    app_state['hotkey_manager'].stop()
    app_state['recognizer'].stop()
    app_state['recorder'].close()
    app_state['network_monitor'].stop()
    logging.info("Application has been shut down.")

if __name__ == "__main__":
    import sys
    import logging
    
    # Жестко включаем вывод логов со всего приложения, а не только из main
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    
    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    root.addHandler(handler)
    
    logging.info("--- КРИТИЧЕСКИЙ ТЕСТ ЗАПУСКА SPEAKTYPE ---")
    
    try:
        main()
    except Exception as e:
        logging.error(f"Произошла ошибка внутри функции main: {e}", exc_info=True)