# src/voice_input/typing_manager_clipboard.py

import logging
import time
import pyperclip
import ctypes
from .layout_helper import switch_to_russian_layout

def type_text_via_clipboard(text):
    """
    Вставляет текст через буфер обмена (Clipboard + Ctrl+V).
    Гарантирует русскую раскладку и работает мгновенно в любых окнах.
    """
    if not text:
        logging.warning("type_text_via_clipboard called with empty text")
        return
        
    try:
        # Гарантируем русскую раскладку активного окна
        switch_to_russian_layout()
        
        # Гарантируем пробел на конце, если это не перевод строки
        insert_text = text if text.endswith('\n') else (text + ' ')
        
        logging.info(f"Вставка через буфер обмена: '{insert_text.strip()}'")
        
        # 1. Помещаем текст в буфер обмена
        pyperclip.copy(insert_text)
        
        # 2. Небольшая пауза (50 мс), чтобы клавиша Right Ctrl гарантированно отжалась в ОС
        time.sleep(0.05)
        
        # 3. Эмуляция нажатия Ctrl+V через Windows API
        VK_CONTROL = 0x11
        VK_V = 0x56
        KEYEVENTF_KEYUP = 0x0002
        
        user32 = ctypes.windll.user32
        
        # Нажимаем Ctrl, затем V
        user32.keybd_event(VK_CONTROL, 0, 0, 0)
        user32.keybd_event(VK_V, 0, 0, 0)
        time.sleep(0.02)
        # Отпускаем V, затем Ctrl
        user32.keybd_event(VK_V, 0, KEYEVENTF_KEYUP, 0)
        user32.keybd_event(VK_CONTROL, 0, KEYEVENTF_KEYUP, 0)
        
        logging.info(f"Текст успешно вставлен: '{insert_text.strip()}'")
            
    except Exception as e:
        logging.error(f"Ошибка при вставке через буфер обмена: {e}")

# Алиас для обратной совместимости
def type_text_via_direct_typing(text):
    type_text_via_clipboard(text)