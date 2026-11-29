# src/voice_input/recording_indicator.py

import tkinter as tk
import threading
import logging

class RecordingIndicator:
    """
    Visual recording indicator that shows a red dot in the bottom-right corner
    when recording is active. Uses same-process tkinter approach like the example.
    """
    
    def __init__(self):
        self.root = None
        self.window = None
        self.indicator_thread = None
        self.is_showing = False
        self._lock = threading.Lock()
    
    def show(self):
        """Show the recording indicator (red dot)."""
        with self._lock:
            if self.is_showing:
                logging.debug("Recording indicator already showing")
                return  # Already showing
            
            self.is_showing = True
        
        try:
            # Start indicator window in separate thread (like example)
            self.indicator_thread = threading.Thread(target=self._create_indicator_window)
            self.indicator_thread.daemon = True
            self.indicator_thread.start()
            
            logging.info("Recording indicator show() called - thread started")
            
        except Exception as e:
            logging.error(f"Failed to show recording indicator: {e}")
            with self._lock:
                self.is_showing = False
    
    def _create_indicator_window(self):
        """Create the indicator window (runs in separate thread)."""
        try:
            logging.info("Creating indicator window...")
            # Create window (similar to example approach)
            self.root = tk.Tk()
            self.root.withdraw()  # Hide root window
            logging.debug("Root window created and hidden")
            
            self.window = tk.Toplevel(self.root)
            self.window.overrideredirect(True)  # No window decorations
            self.window.attributes('-topmost', True)  # Always on top
            logging.debug("Toplevel window created")
            
            # Position in bottom-right corner
            screen_width = self.root.winfo_screenwidth()
            screen_height = self.root.winfo_screenheight()
            x = screen_width - 100
            y = screen_height - 100
            self.window.geometry(f"80x80+{x}+{y}")
            logging.debug(f"Window positioned at {x},{y}")
            
            # Set transparency
            try:
                self.window.attributes('-alpha', 0.8)  # 80% opacity
                self.window.attributes('-transparentcolor', 'gray')  # Make gray transparent
                logging.debug("Transparency attributes set")
            except Exception as te:
                logging.warning(f"Transparency not supported: {te}")
            
            # Create canvas with red dot
            canvas = tk.Canvas(self.window, width=80, height=80, bg='gray', highlightthickness=0)
            canvas.pack()
            
            # Draw red circle with gradient effect
            canvas.create_oval(10, 10, 70, 70, fill='#FF0000', outline='#AA0000', width=3)
            canvas.create_oval(20, 20, 35, 35, fill='#FF4444', outline='')
            logging.info("Red dot window created and should be visible")
            
            # Run the main loop (this blocks until window is destroyed)
            self.root.mainloop()
            logging.debug("Indicator window mainloop ended")
            
        except Exception as e:
            logging.error(f"Error in indicator window: {e}")
            import traceback
            logging.error(f"Traceback: {traceback.format_exc()}")
    
    def hide(self):
        """Hide the recording indicator."""
        with self._lock:
            if not self.is_showing:
                return  # Already hidden
            
            self.is_showing = False
        
        try:
            if self.window:
                # Schedule window destruction in the main thread
                self.window.after(0, self._destroy_window)
                
            logging.info("Recording indicator stopped")
            
        except Exception as e:
            logging.error(f"Failed to hide recording indicator: {e}")
    
    def _destroy_window(self):
        """Destroy the window (called from tkinter main thread)."""
        try:
            if self.window:
                self.window.destroy()
                self.window = None
                
            if self.root:
                self.root.quit()  # Exit mainloop
                self.root = None
                
        except Exception as e:
            logging.error(f"Error destroying window: {e}")
    
    def cleanup(self):
        """Clean up all resources."""
        logging.info("Cleaning up recording indicator resources...")
        
        # Force hide first
        self.hide()
        
        # Force destroy any remaining windows
        try:
            if self.window:
                self.window.after(0, self._force_destroy_window)
        except:
            pass
        
        # Wait for indicator thread to finish
        if self.indicator_thread and self.indicator_thread.is_alive():
            self.indicator_thread.join(timeout=2.0)
            if self.indicator_thread.is_alive():
                logging.warning("Recording indicator thread did not terminate cleanly")
        
        with self._lock:
            self.is_showing = False
    
    def _force_destroy_window(self):
        """Force destroy window - called during cleanup."""
        try:
            if self.window:
                self.window.destroy()
                self.window = None
            if self.root:
                self.root.quit()
                self.root.destroy()
                self.root = None
        except Exception as e:
            logging.debug(f"Error in force destroy: {e}")
