# src/voice_input/config.py

import json
import logging
import os
import sys
from pydantic import BaseModel, Field

class AppConfig(BaseModel):
    """Defines the structure of the configuration file."""
    language: str = Field(default="ru-RU")
    hot_key: str = Field(default="ctrl_r")

def get_project_root():
    """Get the appropriate directory for config.json based on execution environment."""
    # Check if running as PyInstaller bundle
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        # PyInstaller environment: use directory where exe is located
        return os.path.dirname(sys.executable)
    else:
        # Development environment: use project root
        current_dir = os.path.dirname(os.path.abspath(__file__))
        # Go up two levels: src/voice_input -> src -> project_root
        project_root = os.path.dirname(os.path.dirname(current_dir))
        return project_root

def get_config_path():
    """Get the absolute path to config.json in project root."""
    return os.path.join(get_project_root(), "config.json")

def load_config() -> AppConfig:
    """Loads the configuration from config.json in project root."""
    config_path = get_config_path()
    try:
        with open(config_path, "r") as f:
            data = json.load(f)
            config = AppConfig(**data)
            logging.info(f"Configuration loaded from {config_path}")
            return config
    except (FileNotFoundError, json.JSONDecodeError, TypeError) as e:
        logging.warning(f"Config file not found or invalid ({e}). Creating new config with Russian language.")
        
        # Жёсткая привязка русского языка
        config = AppConfig(language="ru-RU")
        
        # Save the new config
        save_config(config)
        logging.info(f"Created new config with language: ru-RU")
        return config

def save_config(config: AppConfig):
    """Saves the configuration to config.json in project root."""
    config_path = get_config_path()
    with open(config_path, "w") as f:
        json.dump(config.model_dump(), f, indent=4)
    logging.info(f"Configuration saved to {config_path}")
