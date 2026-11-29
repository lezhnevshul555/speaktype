# src/voice_input/logging_manager.py

import logging
import os
import sys
from datetime import datetime

def setup_logging(debug=False):
    """Sets up logging for the application."""
    log_level = logging.DEBUG if debug else logging.WARNING  # Production: only WARNING and above

    # Remove any existing handlers to avoid duplicate logs
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)

    handlers = []
    
    # Only create file logging in debug mode
    if debug:
        log_dir = "logs"
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        log_filename = datetime.now().strftime("app_%Y%m%d%H%M%S.log")
        log_filepath = os.path.join(log_dir, log_filename)
        
        # Create file handler with UTF-8 encoding  
        file_handler = logging.FileHandler(log_filepath, encoding='utf-8')
        file_handler.setLevel(log_level)
        handlers.append(file_handler)
    
    # Console handler (optional in production, only for warnings/errors)
    if debug:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        handlers.append(console_handler)
    
    # Create formatter only if we have handlers
    if handlers:
        formatter = logging.Formatter("%(asctime)s [%(levelname)s] (%(threadName)s) - %(message)s")
        for handler in handlers:
            handler.setFormatter(formatter)
    
    # Set up basic config
    logging.basicConfig(
        level=log_level,
        handlers=handlers if handlers else [logging.NullHandler()]  # No output in production
    )

    if debug:
        logging.info(f"Logging initialized with level: DEBUG")
