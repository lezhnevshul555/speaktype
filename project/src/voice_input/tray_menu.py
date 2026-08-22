# src/voice_input/tray_menu.py

import pystray
from PIL import Image, ImageDraw
import pyperclip
import logging
import sys
import os
from functools import partial
# Toast notifications are now handled via plyer in other modules

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller."""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# --- Icon Creation ---
def create_image(width, height, color1, color2):
    image = Image.new("RGB", (width, height), color1)
    dc = ImageDraw.Draw(image)
    dc.rectangle((width // 2, 0, width, height // 2), fill=color2)
    dc.rectangle((0, height // 2, width // 2, height), fill=color2)
    return image

def create_normal_icon(width=64, height=64):
    """Create normal system tray icon using SpeakType orange icon."""
    try:
        # Map width to available icon sizes
        size_map = {16: "16", 24: "32", 32: "32", 48: "48", 64: "64", 128: "128", 256: "256"}
        size_suffix = size_map.get(width, "32")
        icon_path = resource_path(f"assets/icons/mic_orange_{size_suffix}.png")
        
        try:
            image = Image.open(icon_path)
            logging.debug(f"Successfully loaded icon: {icon_path}")
            # Resize if needed (should match exactly but just in case)
            if image.size != (width, height):
                image = image.resize((width, height), Image.Resampling.LANCZOS)
            return image
        except FileNotFoundError:
            # Try 32px as fallback
            if size_suffix != "32":
                fallback_path = resource_path("assets/icons/mic_orange_32.png")
                logging.warning(f"Icon {icon_path} not found, trying fallback {fallback_path}")
                image = Image.open(fallback_path)
                image = image.resize((width, height), Image.Resampling.LANCZOS)
                return image
            raise
            
    except Exception as e:
        logging.warning(f"Could not load SpeakType icon: {e}, using fallback")
        # Fallback to orange drawn icon
        image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        dc = ImageDraw.Draw(image)
        
        # Draw microphone symbol in orange
        # Microphone body
        dc.rounded_rectangle([width//4, height//6, 3*width//4, 2*height//3], 
                            radius=width//8, fill=(255, 140, 0, 255), outline=(255, 100, 0, 255), width=2)
        
        # Microphone stand
        dc.rectangle([width//2-2, 2*height//3, width//2+2, 5*height//6], fill=(255, 140, 0, 255))
        
        # Base
        dc.ellipse([width//3, 5*height//6-4, 2*width//3, 5*height//6+4], fill=(255, 140, 0, 255))
        
        return image

def create_offline_icon(width=64, height=64):
    """Create offline system tray icon (microphone with red exclamation)."""
    # Start with normal icon
    image = create_normal_icon(width, height)
    dc = ImageDraw.Draw(image)
    
    # Add red exclamation mark overlay
    # Background circle for exclamation
    exc_size = width//3
    exc_x = width - exc_size + 4
    exc_y = 4
    
    dc.ellipse([exc_x-2, exc_y-2, exc_x+exc_size+2, exc_y+exc_size+2], 
              fill=(255, 255, 255, 255))  # White background
    dc.ellipse([exc_x, exc_y, exc_x+exc_size, exc_y+exc_size], 
              fill=(220, 20, 20, 255))    # Red circle
    
    # White exclamation mark
    exc_center_x = exc_x + exc_size//2
    exc_center_y = exc_y + exc_size//2
    
    # Exclamation line
    dc.rectangle([exc_center_x-2, exc_center_y-exc_size//3, 
                 exc_center_x+2, exc_center_y], fill=(255, 255, 255, 255))
    
    # Exclamation dot
    dc.ellipse([exc_center_x-2, exc_center_y+2, 
               exc_center_x+2, exc_center_y+6], fill=(255, 255, 255, 255))
    
    return image

# --- Network Status Management ---
def update_tray_icon_status(app_state, is_online):
    """Update tray icon based on network status."""
    try:
        icon = app_state.get('icon')
        if icon:
            if is_online:
                icon.icon = create_normal_icon()
                logging.info("Tray icon updated: Online")
            else:
                icon.icon = create_offline_icon()
                logging.info("Tray icon updated: Offline")
    except Exception as e:
        logging.error(f"Error updating tray icon: {e}")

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
    if app_state.get('network_monitor'):
        app_state['network_monitor'].stop()
    if app_state.get('icon'):
        app_state['icon'].stop()

def on_copy_text(icon, item, text):
    pyperclip.copy(text)
    logging.info(f"Copied to clipboard: {text}")
    
    # Show toast notification using plyer
    try:
        from plyer import notification
        display_text = text if len(text) < 30 else text[:27] + "..."
        notification.notify(
            title="SpeakType",
            message=f"Copied to clipboard: {display_text}",
            timeout=3
        )
    except Exception as e:
        logging.warning(f"Could not show copy notification: {e}")

def on_language_select(icon, item, lang_code, app_state):
    logging.info(f"Language selected: {lang_code}")
    app_state['recognizer'].language = lang_code
    app_state['config'].language = lang_code
    app_state['save_config'](app_state['config'])
    # Update menu to reflect new selection
    update_menu(app_state)
    

# --- Menu Generation ---
def create_menu_items(app_state):
    """Generator for the menu items."""
    
    # History Submenu Generator
    def create_history_submenu():
        for text in list(app_state['recent_texts']):
            display_text = text if len(text) < 40 else text[:37] + "..."
            def make_copy_callback(original_text):
                return lambda icon, item: on_copy_text(icon, item, original_text)
            yield pystray.MenuItem(display_text, make_copy_callback(text))
        if not app_state['recent_texts']:
            yield pystray.MenuItem("No recent texts", None, enabled=False)

    # Language Submenu Generator
    def create_language_submenu():
        # Helper functions for callbacks
        def make_callback(lang_code):
            return lambda icon, item: on_language_select(icon, item, lang_code, app_state)
        def make_checker(lang_code):
            return lambda item: app_state['recognizer'].language == lang_code
        def make_group_checker(lang_codes):
            """Check if any language in the group is selected"""
            return lambda item: app_state['recognizer'].language in lang_codes
        
        # Top level languages (no submenu)
        yield pystray.MenuItem(
            "United States (en-US)",
            make_callback("en-US"),
            radio=True,
            checked=make_checker("en-US")
        )
        yield pystray.MenuItem(
            "United Kingdom (en-GB)", 
            make_callback("en-GB"),
            radio=True,
            checked=make_checker("en-GB")
        )
        
        yield pystray.Menu.SEPARATOR
        
        # Chinese submenu
        def create_chinese_submenu():
            chinese_langs = [
                ("香港粵語繁體 (yue-Hant-HK)", "yue-Hant-HK"),
                ("台灣國語繁體 (cmn-Hant-TW)", "cmn-Hant-TW"),
                ("中国普通话简体 (cmn-Hans-CN)", "cmn-Hans-CN"),
                ("香港普通话简体 (cmn-Hans-HK)", "cmn-Hans-HK")
            ]
            for name, code in chinese_langs:
                yield pystray.MenuItem(
                    name,
                    make_callback(code),
                    radio=True,
                    checked=make_checker(code)
                )
        
        # Chinese language codes for group checking
        chinese_codes = ["yue-Hant-HK", "cmn-Hant-TW", "cmn-Hans-CN", "cmn-Hans-HK"]
        yield pystray.MenuItem(
            "中文", 
            pystray.Menu(lambda: create_chinese_submenu()),
            checked=make_group_checker(chinese_codes)
        )
        
        # English Regional submenu
        def create_english_regional_submenu():
            english_langs = [
                ("Australia (en-AU)", "en-AU"),
                ("Canada (en-CA)", "en-CA"),
                ("Ghana (en-GH)", "en-GH"),
                ("Hong Kong (en-HK)", "en-HK"),
                ("India (en-IN)", "en-IN"),
                ("Ireland (en-IE)", "en-IE"),
                ("Kenya (en-KE)", "en-KE"),
                ("New Zealand (en-NZ)", "en-NZ"),
                ("Nigeria (en-NG)", "en-NG"),
                ("Pakistan (en-PK)", "en-PK"),
                ("Philippines (en-PH)", "en-PH"),
                ("Singapore (en-SG)", "en-SG"),
                ("South Africa (en-ZA)", "en-ZA"),
                ("Tanzania (en-TZ)", "en-TZ")
            ]
            for name, code in english_langs:
                yield pystray.MenuItem(
                    name,
                    make_callback(code),
                    radio=True,
                    checked=make_checker(code)
                )
        
        # English Regional language codes for group checking
        english_regional_codes = ["en-AU", "en-CA", "en-GH", "en-HK", "en-IN", "en-IE", "en-KE", "en-NZ", "en-NG", "en-PK", "en-PH", "en-SG", "en-ZA", "en-TZ"]
        yield pystray.MenuItem(
            "English (Regional)", 
            pystray.Menu(lambda: create_english_regional_submenu()),
            checked=make_group_checker(english_regional_codes)
        )
        
        # Spanish submenu
        def create_spanish_submenu():
            spanish_langs = [
                ("Argentina (es-AR)", "es-AR"),
                ("Bolivia (es-BO)", "es-BO"),
                ("Chile (es-CL)", "es-CL"),
                ("Colombia (es-CO)", "es-CO"),
                ("Costa Rica (es-CR)", "es-CR"),
                ("Dominican Republic (es-DO)", "es-DO"),
                ("Ecuador (es-EC)", "es-EC"),
                ("El Salvador (es-SV)", "es-SV"),
                ("Guatemala (es-GT)", "es-GT"),
                ("Honduras (es-HN)", "es-HN"),
                ("Mexico (es-MX)", "es-MX"),
                ("Nicaragua (es-NI)", "es-NI"),
                ("Panama (es-PA)", "es-PA"),
                ("Paraguay (es-PY)", "es-PY"),
                ("Peru (es-PE)", "es-PE"),
                ("Puerto Rico (es-PR)", "es-PR"),
                ("Spain (es-ES)", "es-ES"),
                ("United States (es-US)", "es-US"),
                ("Uruguay (es-UY)", "es-UY"),
                ("Venezuela (es-VE)", "es-VE")
            ]
            for name, code in spanish_langs:
                yield pystray.MenuItem(
                    name,
                    make_callback(code),
                    radio=True,
                    checked=make_checker(code)
                )
        
        # Spanish language codes for group checking
        spanish_codes = ["es-AR", "es-BO", "es-CL", "es-CO", "es-CR", "es-DO", "es-EC", "es-SV", "es-GT", "es-HN", "es-MX", "es-NI", "es-PA", "es-PY", "es-PE", "es-PR", "es-ES", "es-US", "es-UY", "es-VE"]
        yield pystray.MenuItem(
            "Spanish", 
            pystray.Menu(lambda: create_spanish_submenu()),
            checked=make_group_checker(spanish_codes)
        )
        
        # French submenu
        def create_french_submenu():
            french_langs = [
                ("Belgium (fr-BE)", "fr-BE"),
                ("Canada (fr-CA)", "fr-CA"),
                ("France (fr-FR)", "fr-FR"),
                ("Switzerland (fr-CH)", "fr-CH")
            ]
            for name, code in french_langs:
                yield pystray.MenuItem(
                    name,
                    make_callback(code),
                    radio=True,
                    checked=make_checker(code)
                )
        
        # French language codes for group checking
        french_codes = ["fr-BE", "fr-CA", "fr-FR", "fr-CH"]
        yield pystray.MenuItem(
            "French", 
            pystray.Menu(lambda: create_french_submenu()),
            checked=make_group_checker(french_codes)
        )
        
        # German submenu
        def create_german_submenu():
            german_langs = [
                ("Austria (de-AT)", "de-AT"),
                ("Germany (de-DE)", "de-DE"),
                ("Switzerland (de-CH)", "de-CH")
            ]
            for name, code in german_langs:
                yield pystray.MenuItem(
                    name,
                    make_callback(code),
                    radio=True,
                    checked=make_checker(code)
                )
        
        # German language codes for group checking
        german_codes = ["de-AT", "de-DE", "de-CH"]
        yield pystray.MenuItem(
            "German", 
            pystray.Menu(lambda: create_german_submenu()),
            checked=make_group_checker(german_codes)
        )
        
        # Arabic submenu
        def create_arabic_submenu():
            arabic_langs = [
                ("Algeria (ar-DZ)", "ar-DZ"),
                ("Bahrain (ar-BH)", "ar-BH"),
                ("Egypt (ar-EG)", "ar-EG"),
                ("Iraq (ar-IQ)", "ar-IQ"),
                ("Israel (ar-IL)", "ar-IL"),
                ("Jordan (ar-JO)", "ar-JO"),
                ("Kuwait (ar-KW)", "ar-KW"),
                ("Lebanon (ar-LB)", "ar-LB"),
                ("Mauritania (ar-MR)", "ar-MR"),
                ("Morocco (ar-MA)", "ar-MA"),
                ("Oman (ar-OM)", "ar-OM"),
                ("Qatar (ar-QA)", "ar-QA"),
                ("Saudi Arabia (ar-SA)", "ar-SA"),
                ("Palestine (ar-PS)", "ar-PS"),
                ("Syria (ar-SY)", "ar-SY"),
                ("Tunisia (ar-TN)", "ar-TN"),
                ("UAE (ar-AE)", "ar-AE"),
                ("Yemen (ar-YE)", "ar-YE")
            ]
            for name, code in arabic_langs:
                yield pystray.MenuItem(
                    name,
                    make_callback(code),
                    radio=True,
                    checked=make_checker(code)
                )
        
        # Arabic language codes for group checking
        arabic_codes = ["ar-DZ", "ar-BH", "ar-EG", "ar-IQ", "ar-IL", "ar-JO", "ar-KW", "ar-LB", "ar-MR", "ar-MA", "ar-OM", "ar-QA", "ar-SA", "ar-PS", "ar-SY", "ar-TN", "ar-AE", "ar-YE"]
        yield pystray.MenuItem(
            "Arabic", 
            pystray.Menu(lambda: create_arabic_submenu()),
            checked=make_group_checker(arabic_codes)
        )
        
        # Others A-M submenu
        def create_others_am_submenu():
            others_am_langs = [
                ("Afrikaans - South Africa (af-ZA)", "af-ZA"),
                ("Albanian - Albania (sq-AL)", "sq-AL"),
                ("Amharic - Ethiopia (am-ET)", "am-ET"),
                ("Armenian - Armenia (hy-AM)", "hy-AM"),
                ("Azerbaijani - Azerbaijan (az-AZ)", "az-AZ"),
                ("Basque - Spain (eu-ES)", "eu-ES"),
                ("Bengali - Bangladesh (bn-BD)", "bn-BD"),
                ("Bengali - India (bn-IN)", "bn-IN"),
                ("Bosnian - Bosnia and Herzegovina (bs-BA)", "bs-BA"),
                ("Bulgarian - Bulgaria (bg-BG)", "bg-BG"),
                ("Burmese - Myanmar (my-MM)", "my-MM"),
                ("Catalan - Spain (ca-ES)", "ca-ES"),
                ("Croatian - Croatia (hr-HR)", "hr-HR"),
                ("Czech - Czech Republic (cs-CZ)", "cs-CZ"),
                ("Danish - Denmark (da-DK)", "da-DK"),
                ("Dutch - Belgium (nl-BE)", "nl-BE"),
                ("Dutch - Netherlands (nl-NL)", "nl-NL"),
                ("Estonian - Estonia (et-EE)", "et-EE"),
                ("Filipino - Philippines (fil-PH)", "fil-PH"),
                ("Finnish - Finland (fi-FI)", "fi-FI"),
                ("Galician - Spain (gl-ES)", "gl-ES"),
                ("Georgian - Georgia (ka-GE)", "ka-GE"),
                ("Greek - Greece (el-GR)", "el-GR"),
                ("Gujarati - India (gu-IN)", "gu-IN"),
                ("Hebrew - Israel (iw-IL)", "iw-IL"),
                ("Hindi - India (hi-IN)", "hi-IN"),
                ("Hungarian - Hungary (hu-HU)", "hu-HU"),
                ("Icelandic - Iceland (is-IS)", "is-IS"),
                ("Indonesian - Indonesia (id-ID)", "id-ID"),
                ("Italian - Italy (it-IT)", "it-IT"),
                ("Italian - Switzerland (it-CH)", "it-CH"),
                ("Japanese - Japan (ja-JP)", "ja-JP"),
                ("Javanese - Indonesia (jv-ID)", "jv-ID"),
                ("Kannada - India (kn-IN)", "kn-IN"),
                ("Kazakh - Kazakhstan (kk-KZ)", "kk-KZ"),
                ("Khmer - Cambodia (km-KH)", "km-KH"),
                ("Kinyarwanda - Rwanda (rw-RW)", "rw-RW"),
                ("Korean - South Korea (ko-KR)", "ko-KR"),
                ("Lao - Laos (lo-LA)", "lo-LA"),
                ("Latvian - Latvia (lv-LV)", "lv-LV"),
                ("Lithuanian - Lithuania (lt-LT)", "lt-LT"),
                ("Macedonian - North Macedonia (mk-MK)", "mk-MK"),
                ("Malay - Malaysia (ms-MY)", "ms-MY"),
                ("Malayalam - India (ml-IN)", "ml-IN"),
                ("Marathi - India (mr-IN)", "mr-IN"),
                ("Mongolian - Mongolia (mn-MN)", "mn-MN")
            ]
            for name, code in others_am_langs:
                yield pystray.MenuItem(
                    name,
                    make_callback(code),
                    radio=True,
                    checked=make_checker(code)
                )
        
        # Others A-M language codes for group checking  
        others_am_codes = ["af-ZA", "sq-AL", "am-ET", "hy-AM", "az-AZ", "eu-ES", "bn-BD", "bn-IN", "bs-BA", "bg-BG", "my-MM", "ca-ES", "hr-HR", "cs-CZ", "da-DK", "nl-BE", "nl-NL", "et-EE", "fil-PH", "fi-FI", "gl-ES", "ka-GE", "el-GR", "gu-IN", "iw-IL", "hi-IN", "hu-HU", "is-IS", "id-ID", "it-IT", "it-CH", "ja-JP", "jv-ID", "kn-IN", "kk-KZ", "km-KH", "rw-RW", "ko-KR", "lo-LA", "lv-LV", "lt-LT", "mk-MK", "ms-MY", "ml-IN", "mr-IN", "mn-MN"]
        yield pystray.MenuItem(
            "Others A-M", 
            pystray.Menu(lambda: create_others_am_submenu()),
            checked=make_group_checker(others_am_codes)
        )
        
        # Others N-Z submenu
        def create_others_nz_submenu():
            others_nz_langs = [
                ("Nepali - Nepal (ne-NP)", "ne-NP"),
                ("Norwegian - Norway (no-NO)", "no-NO"),
                ("Persian - Iran (fa-IR)", "fa-IR"),
                ("Polish - Poland (pl-PL)", "pl-PL"),
                ("Portuguese - Brazil (pt-BR)", "pt-BR"),
                ("Portuguese - Portugal (pt-PT)", "pt-PT"),
                ("Punjabi - India (pa-Guru-IN)", "pa-Guru-IN"),
                ("Romanian - Romania (ro-RO)", "ro-RO"),
                ("Russian - Russia (ru-RU)", "ru-RU"),
                ("Serbian - Serbia (sr-RS)", "sr-RS"),
                ("Sinhala - Sri Lanka (si-LK)", "si-LK"),
                ("Slovak - Slovakia (sk-SK)", "sk-SK"),
                ("Slovenian - Slovenia (sl-SI)", "sl-SI"),
                ("Southern Sotho - South Africa (st-ZA)", "st-ZA"),
                ("Sundanese - Indonesia (su-ID)", "su-ID"),
                ("Swahili - Kenya (sw-KE)", "sw-KE"),
                ("Swahili - Tanzania (sw-TZ)", "sw-TZ"),
                ("Swati - South Africa (ss-Latn-ZA)", "ss-Latn-ZA"),
                ("Swedish - Sweden (sv-SE)", "sv-SE"),
                ("Tamil - India (ta-IN)", "ta-IN"),
                ("Tamil - Malaysia (ta-MY)", "ta-MY"),
                ("Tamil - Singapore (ta-SG)", "ta-SG"),
                ("Tamil - Sri Lanka (ta-LK)", "ta-LK"),
                ("Telugu - India (te-IN)", "te-IN"),
                ("Thai - Thailand (th-TH)", "th-TH"),
                ("Tsonga - South Africa (ts-ZA)", "ts-ZA"),
                ("Tswana - South Africa (tn-Latn-ZA)", "tn-Latn-ZA"),
                ("Turkish - Turkey (tr-TR)", "tr-TR"),
                ("Ukrainian - Ukraine (uk-UA)", "uk-UA"),
                ("Urdu - India (ur-IN)", "ur-IN"),
                ("Urdu - Pakistan (ur-PK)", "ur-PK"),
                ("Uzbek - Uzbekistan (uz-UZ)", "uz-UZ"),
                ("Venda - South Africa (ve-ZA)", "ve-ZA"),
                ("Vietnamese - Vietnam (vi-VN)", "vi-VN"),
                ("Xhosa - South Africa (xh-ZA)", "xh-ZA"),
                ("Zulu - South Africa (zu-ZA)", "zu-ZA")
            ]
            for name, code in others_nz_langs:
                yield pystray.MenuItem(
                    name,
                    make_callback(code),
                    radio=True,
                    checked=make_checker(code)
                )
        
        # Others N-Z language codes for group checking
        others_nz_codes = ["ne-NP", "no-NO", "fa-IR", "pl-PL", "pt-BR", "pt-PT", "pa-Guru-IN", "ro-RO", "ru-RU", "sr-RS", "si-LK", "sk-SK", "sl-SI", "st-ZA", "su-ID", "sw-KE", "sw-TZ", "ss-Latn-ZA", "sv-SE", "ta-IN", "ta-MY", "ta-SG", "ta-LK", "te-IN", "th-TH", "ts-ZA", "tn-Latn-ZA", "tr-TR", "uk-UA", "ur-IN", "ur-PK", "uz-UZ", "ve-ZA", "vi-VN", "xh-ZA", "zu-ZA"]
        yield pystray.MenuItem(
            "Others N-Z", 
            pystray.Menu(lambda: create_others_nz_submenu()),
            checked=make_group_checker(others_nz_codes)
        )

    # Main Menu Structure with dynamic submenus
    yield pystray.MenuItem("📜 Recent Texts", pystray.Menu(lambda: create_history_submenu()))
    yield pystray.MenuItem("🌐 Language", pystray.Menu(lambda: create_language_submenu()))
    yield pystray.Menu.SEPARATOR
    yield pystray.MenuItem("❌ Exit", lambda icon, item: on_exit(icon, item, app_state))

def update_menu(app_state):
    """Updates the tray icon menu."""
    if app_state.get('icon'):
        app_state['icon'].menu = pystray.Menu(lambda: create_menu_items(app_state))
        app_state['icon'].update_menu()

def setup_tray_icon(app_state):
    """Creates and runs the system tray icon."""
    # Start with normal icon (assume online initially)
    icon_image = create_normal_icon()
    
    icon = pystray.Icon(
        "speaktype",
        icon=icon_image,
        title="SpeakType",
        menu=pystray.Menu(lambda: create_menu_items(app_state))
    )
    
    app_state['icon'] = icon
    app_state['update_menu'] = lambda: update_menu(app_state)
    
    logging.info("Tray icon started.")
    icon.run()