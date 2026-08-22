# src/voice_input/audio_recorder_simple.py
# Simplified version based on example file pattern

import pyaudio
import wave
from collections import deque
import threading
import logging
import sys
import time

class AudioRecorder:
    def __init__(self, chunk=2048, sample_format=pyaudio.paInt16, channels=1, fs=16000):
        """
        Initialize audio recorder with optimized settings for speech recognition.
        
        Args:
            chunk: Buffer size (2048 reduces system calls by 50%)
            sample_format: Audio bit depth (16-bit is optimal for speech)
            channels: Audio channels (1 for mono, required for speech recognition)
            fs: Sample rate (16kHz is Google recommended minimum, reduces data by 64%)
        """
        self.chunk = chunk
        self.sample_format = sample_format
        self.channels = channels
        self.fs = fs
        self.frames = deque()
        self._recording = False
        self._lock = threading.Lock()
        self._recording_start_time = None
        
        # Persistent stream components (like example)
        self.p = None
        self.persistent_stream = None
        self._running = False
        self._stream_thread = None
        self._initialize_pyaudio()

    @property
    def recording(self):
        with self._lock:
            return self._recording
    
    def _initialize_pyaudio(self):
        """Initialize PyAudio instance once."""
        try:
            self.p = pyaudio.PyAudio()
            logging.info("PyAudio initialized successfully.")
        except Exception as e:
            logging.error(f"Failed to initialize PyAudio: {e}")
            self.p = None
    
    def _create_persistent_stream(self):
        """Create persistent stream that stays open (like example)."""
        if self.p is None:
            self._initialize_pyaudio()
            if self.p is None:
                return False
        
        try:
            # Close existing stream if any
            if self.persistent_stream:
                try:
                    self.persistent_stream.stop_stream()
                    self.persistent_stream.close()
                except:
                    pass
            
            # Create persistent stream (always active like example)
            # Use system default microphone (no device_index specified)
            self.persistent_stream = self.p.open(
                format=self.sample_format,
                channels=self.channels,
                rate=self.fs,
                frames_per_buffer=self.chunk,
                input=True
            )
            logging.info("Persistent stream created using system default microphone")
            return True
            
        except Exception as e:
            logging.error(f"Failed to create persistent stream: {e}")
            self.persistent_stream = None
            return False
    
    def _continuous_recording_loop(self):
        """Continuous recording loop (like example pattern)."""
        while self._running:
            try:
                if self.persistent_stream and self._recording:
                    # Read audio data when recording is active
                    data = self.persistent_stream.read(self.chunk, exception_on_overflow=False)
                    self.frames.append(data)
                else:
                    # Sleep briefly when not recording to reduce CPU usage
                    threading.Event().wait(0.01)  # 10ms sleep like example
                    
            except Exception as e:
                logging.warning(f"Recording loop error: {e}")
                threading.Event().wait(0.1)  # Longer sleep on error


    def start_recording(self):
        """Start recording using persistent stream (instant like example)."""
        with self._lock:
            if self._recording:
                logging.warning("Already recording, ignoring start request")
                return
            
            # Simple toggle like example - instant response
            self._recording = True
            self._recording_start_time = time.time()
            self.frames.clear()
            logging.info("Recording started on device: system default")

    def stop_recording(self):
        """Stop recording and return audio data (simple like example)."""
        with self._lock:
            if not self._recording:
                return None
            self._recording = False
            recording_duration = time.time() - self._recording_start_time if self._recording_start_time else 0
        
        # Small delay like example to ensure last audio is captured
        threading.Event().wait(0.1)
        
        # Check minimum recording duration (0.5 seconds)
        if recording_duration < 0.5:
            logging.info(f"Recording too short ({recording_duration:.2f}s < 0.5s), skipping processing.")
            return None
        
        logging.info(f"Recording stopped after {recording_duration:.2f}s.")
        return b''.join(self.frames)

    def start_persistent_recording(self):
        """Start the persistent recording system."""
        if self._running:
            logging.warning("Persistent recording already running")
            return
            
        if not self._create_persistent_stream():
            logging.error("Failed to create persistent stream")
            return
            
        self._running = True
        self._stream_thread = threading.Thread(target=self._continuous_recording_loop)
        self._stream_thread.daemon = True
        self._stream_thread.start()
        logging.info("Persistent recording system started")
        
        # Show warmup completion notification
        self._show_ready_notification()

    def _show_ready_notification(self):
        """Show system ready notification after warmup completion, only if network is available."""
        try:
            # Check network status before showing notification
            from .network_monitor import NetworkMonitor
            
            # Create temporary network monitor for quick check
            temp_monitor = NetworkMonitor()
            network_available = temp_monitor._check_connectivity()
            
            if not network_available:
                logging.info("Network unavailable - skipping ready notification")
                return
            
            from plyer import notification
            notification.notify(
                title="SpeakType",
                message="🎤 SpeakType Ready - Hold Right Ctrl to record",
                timeout=5
            )
            logging.info("Ready notification sent (network available)")
        except Exception as e:
            logging.warning(f"Could not show notification: {e}")

    def stop_persistent_recording(self):
        """Stop the persistent recording system."""
        self._running = False
        
        if self._stream_thread:
            self._stream_thread.join(timeout=1.0)
            
        if self.persistent_stream:
            try:
                self.persistent_stream.stop_stream()
                self.persistent_stream.close()
            except:
                pass
            self.persistent_stream = None
                
        logging.info("Persistent recording system stopped")

    def check_microphone_availability(self):
        """Check if microphone is available for recording."""
        if self.p is None:
            self._initialize_pyaudio()
            if self.p is None:
                return False
        
        try:
            # Try to create a temporary stream to test microphone availability
            test_stream = self.p.open(
                format=self.sample_format,
                channels=self.channels,
                rate=self.fs,
                frames_per_buffer=self.chunk,
                input=True
            )
            test_stream.close()
            logging.info("Microphone availability check: OK")
            return True
        except Exception as e:
            logging.error(f"Microphone availability check failed: {e}")
            return False
    
    def prepare_for_instant_recording(self):
        """Call this when application starts to prepare for instant recording."""
        self.start_persistent_recording()

    def close(self):
        """Clean up all resources."""
        with self._lock:
            self._recording = False
            
        self.stop_persistent_recording()
                
        if self.p:
            try:
                self.p.terminate()
                logging.info("PyAudio terminated.")
            except:
                pass
            self.p = None