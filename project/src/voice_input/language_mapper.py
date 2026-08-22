# src/voice_input/language_mapper.py
# Language mapping utility for Windows locale to Google Speech API conversion

import json
import logging
import os
from typing import Optional

class LanguageMapper:
    """Maps Windows locale codes to Google Speech-to-Text language codes."""
    
    def __init__(self, mapping_file_path: str = None):
        """
        Initialize language mapper.
        
        Args:
            mapping_file_path: Path to language mapping JSON file
        """
        if mapping_file_path is None:
            # Default to mapping file in same directory
            current_dir = os.path.dirname(os.path.abspath(__file__))
            mapping_file_path = os.path.join(current_dir, "language_mapping_clean.json")
        
        self.mapping_file_path = mapping_file_path
        self.mapping_data = None
        self._load_mapping_data()
    
    def _load_mapping_data(self):
        """Load language mapping data from JSON file."""
        try:
            with open(self.mapping_file_path, 'r', encoding='utf-8') as f:
                self.mapping_data = json.load(f)
            logging.info(f"Language mapping loaded from: {self.mapping_file_path}")
        except FileNotFoundError:
            logging.error(f"Language mapping file not found: {self.mapping_file_path}")
            self.mapping_data = None
        except json.JSONDecodeError as e:
            logging.error(f"Invalid JSON in language mapping file: {e}")
            self.mapping_data = None
        except Exception as e:
            logging.error(f"Error loading language mapping: {e}")
            self.mapping_data = None
    
    def map_windows_to_google(self, windows_locale: str) -> str:
        """
        Map Windows locale code to Google Speech API language code.
        
        Args:
            windows_locale: Windows locale code (e.g., 'zh-TW', 'en-US')
            
        Returns:
            str: Google language code or 'en-US' as fallback
        """
        # Return fallback if mapping data not loaded
        if not self.mapping_data:
            logging.warning("Language mapping data not available, using fallback")
            return "en-US"
        
        # Clean input
        if not windows_locale or not isinstance(windows_locale, str):
            logging.warning(f"Invalid Windows locale input: {windows_locale}")
            return "en-US"
        
        windows_locale = windows_locale.strip()
        
        # Direct mapping lookup
        windows_to_google = self.mapping_data.get("windows_to_google", {})
        if windows_locale in windows_to_google:
            mapped = windows_to_google[windows_locale]
            logging.info(f"Direct mapping: {windows_locale} → {mapped}")
            return mapped
        
        # Try fallback rules (language without region)
        fallback_rules = self.mapping_data.get("fallback_rules", {})
        if "-" in windows_locale:
            # Extract language part from locale like "zh-TW" -> "zh"
            language_only = windows_locale.split("-")[0]
            if language_only in fallback_rules:
                mapped = fallback_rules[language_only]
                logging.info(f"Fallback mapping: {windows_locale} ({language_only}) → {mapped}")
                return mapped
        else:
            # Direct language code lookup like "zh" -> "cmn-Hant-TW"
            if windows_locale in fallback_rules:
                mapped = fallback_rules[windows_locale]
                logging.info(f"Language-only mapping: {windows_locale} → {mapped}")
                return mapped
        
        # No mapping found - use fallback
        logging.warning(f"No mapping found for Windows locale: {windows_locale}, using en-US")
        return "en-US"
    
    def get_supported_windows_locales(self) -> list:
        """
        Get list of all supported Windows locale codes.
        
        Returns:
            list: List of supported Windows locale codes
        """
        if not self.mapping_data:
            return []
        
        return list(self.mapping_data.get("windows_to_google", {}).keys())
    
    def get_mapping_info(self) -> dict:
        """
        Get mapping metadata information.
        
        Returns:
            dict: Mapping metadata or empty dict if not available
        """
        if not self.mapping_data:
            return {}
        
        return self.mapping_data.get("metadata", {})

# Global instance for easy access
_language_mapper = None

def get_language_mapper() -> LanguageMapper:
    """Get global language mapper instance (singleton pattern)."""
    global _language_mapper
    if _language_mapper is None:
        _language_mapper = LanguageMapper()
    return _language_mapper

def map_windows_to_google_language(windows_locale: str) -> str:
    """
    Convenience function to map Windows locale to Google language code.
    
    Args:
        windows_locale: Windows locale code
        
    Returns:
        str: Google Speech API language code
    """
    mapper = get_language_mapper()
    return mapper.map_windows_to_google(windows_locale)