# src/voice_input/hotkey_manager.py

from pynput import keyboard
import threading
import logging
import time
from .recording_indicator import RecordingIndicator

class HotkeyManager:
    def __init__(self, recorder, recognizer, typing_callback, network_monitor=None, hot_key="ctrl_r"):
        self.recorder = recorder
        self.recognizer = recognizer
        self.typing_callback = typing_callback
        self.network_monitor = network_monitor
        self.hot_key = self._parse_hotkey(hot_key)
        self.recording_indicator = RecordingIndicator()
        self.listener = keyboard.Listener(
            on_press=self.on_press,
            on_release=self.on_release
        )
        self.delay_timer = None
        self.delay_lock = threading.Lock()
        self.offline_notification_shown = False  # Track if offline notification has been shown

    def _parse_hotkey(self, hot_key_str):
        """Parse hotkey string to keyboard key object."""
        # Handle special keys with Key.* constants
        key_mapping = {
            'ctrl_r': keyboard.Key.ctrl_r,
            'ctrl_l': keyboard.Key.ctrl_l, 
            'ctrl': keyboard.Key.ctrl,
            'alt_r': keyboard.Key.alt_r,
            'alt_l': keyboard.Key.alt_l,
            'alt': keyboard.Key.alt,
            'shift': keyboard.Key.shift,
            'shift_r': keyboard.Key.shift_r,
            'cmd': keyboard.Key.cmd,
            'cmd_r': keyboard.Key.cmd_r,
            'space': keyboard.Key.space,
            'enter': keyboard.Key.enter,
            'tab': keyboard.Key.tab,
            'esc': keyboard.Key.esc,
            'backspace': keyboard.Key.backspace,
            'delete': keyboard.Key.delete,
            'home': keyboard.Key.home,
            'end': keyboard.Key.end,
            'page_up': keyboard.Key.page_up,
            'page_down': keyboard.Key.page_down,
            'up': keyboard.Key.up,
            'down': keyboard.Key.down,
            'left': keyboard.Key.left,
            'right': keyboard.Key.right,
            'insert': keyboard.Key.insert,
            'caps_lock': keyboard.Key.caps_lock,
            'num_lock': keyboard.Key.num_lock,
            'scroll_lock': keyboard.Key.scroll_lock,
            'print_screen': keyboard.Key.print_screen,
            'pause': keyboard.Key.pause,
            'menu': keyboard.Key.menu,
        }
        
        # Add function keys F1-F24
        for i in range(1, 25):
            key_mapping[f'f{i}'] = getattr(keyboard.Key, f'f{i}')
        
        # Add media keys if available
        media_keys = ['media_play_pause', 'media_volume_mute', 'media_volume_down', 'media_volume_up',
                     'media_previous', 'media_next']
        for media_key in media_keys:
            if hasattr(keyboard.Key, media_key):
                key_mapping[media_key] = getattr(keyboard.Key, media_key)
        
        # Check if it's a mapped key
        if hot_key_str.lower() in key_mapping:
            return key_mapping[hot_key_str.lower()]
        
        # Handle single character keys
        if len(hot_key_str) == 1 and hot_key_str.isalnum():
            return keyboard.KeyCode.from_char(hot_key_str.lower())
        
        # Default to ctrl_r if parsing fails
        logging.warning(f"Unknown hotkey '{hot_key_str}', defaulting to ctrl_r")
        return keyboard.Key.ctrl_r

    def on_press(self, key):
        """Callback function for key press events."""
        if key == self.hot_key:
            # Check network status first
            if self.network_monitor and not self.network_monitor.get_status():
                logging.warning("Recording blocked: No network connection")
                # Only show notification once per key press session
                if not self.offline_notification_shown:
                    self._show_offline_notification()
                    self.offline_notification_shown = True
                return
            
            # Reset notification flag when network is available
            self.offline_notification_shown = False
            
            with self.delay_lock:
                # Cancel any pending delay timer
                if self.delay_timer:
                    self.delay_timer.cancel()
                    self.delay_timer = None
                    logging.info("Cancelled delay timer due to new key press")
                
                if not self.recorder.recording:
                    logging.info("Hotkey pressed, starting recording.")
                    # Simple instant start like example
                    self.recorder.start_recording()
                
                # Always show indicator when key is pressed, regardless of recording state
                if not self.recording_indicator.is_showing:
                    self.recording_indicator.show()

    def on_release(self, key):
        """Callback function for key release events."""
        if key == self.hot_key:
            # Reset offline notification flag when key is released
            self.offline_notification_shown = False
            
            if self.recorder.recording:
                logging.info("Hotkey released, starting 0.2s delay before stopping recording.")
                # Start delay timer
                with self.delay_lock:
                    self.delay_timer = threading.Timer(0.2, self._delayed_stop_recording)
                    self.delay_timer.start()
    
    def _delayed_stop_recording(self):
        """Stop recording after delay period."""
        with self.delay_lock:
            if self.recorder.recording:
                logging.info("Delay completed, stopping recording.")
                audio_data = self.recorder.stop_recording()
                # Always hide indicator after recording stops, regardless of audio_data
                self.recording_indicator.hide()
                if audio_data:
                    self.recognizer.add_to_queue(audio_data, self.typing_callback)
                else:
                    logging.info("No audio data to process (likely too short)")
            else:
                # Ensure indicator is hidden even if recording already stopped
                self.recording_indicator.hide()
            self.delay_timer = None
    
    def _show_offline_notification(self):
        """Show notification when recording is blocked due to network offline."""
        try:
            from plyer import notification
            notification.notify(
                title="SpeakType",
                message="❌ Network Error - Check internet connection",
                timeout=3
            )
            logging.info("Offline notification sent")
        except Exception as e:
            logging.warning(f"Could not show offline notification: {e}")

    def start(self):
        """Starts the hotkey listener."""
        self.listener.start()
        logging.info("Hotkey listener started.")

    def is_recording_active(self):
        """Check if recording is truly active."""
        return self.recorder.recording

    def force_cleanup_indicator(self):
        """Force cleanup recording indicator - use when app is shutting down."""
        try:
            logging.info("Force cleaning up recording indicator...")
            with self.delay_lock:
                if self.delay_timer:
                    self.delay_timer.cancel()
                    self.delay_timer = None
            # Force hide and cleanup indicator
            self.recording_indicator.hide()
            self.recording_indicator.cleanup()
        except Exception as e:
            logging.warning(f"Error during force cleanup: {e}")

    def stop(self):
        """Stops the hotkey listener."""
        self.listener.stop()
        # Clean up delay timer
        with self.delay_lock:
            if self.delay_timer:
                self.delay_timer.cancel()
                self.delay_timer = None
        # Force cleanup recording indicator to prevent lingering red dots
        self.force_cleanup_indicator()
        logging.info("Hotkey listener stopped.")
