# src/voice_input/layout_helper.py

import ctypes
import logging

user32 = ctypes.windll.user32
WM_INPUTLANGCHANGEREQUEST = 0x0050
KLF_ACTIVATE = 1
HKL_RUSSIAN = "00000419"

def switch_to_russian_layout():
    """
    Принудительно переключает раскладку клавиатуры активного окна Windows на русскую.
    Срабатывает мгновенно при нажатии горячей клавиши или перед вставкой текста.
    """
    try:
        # Загружаем и активируем русскую раскладку (00000419)
        hkl = user32.LoadKeyboardLayoutW(HKL_RUSSIAN, KLF_ACTIVATE)
        user32.ActivateKeyboardLayout(hkl, KLF_ACTIVATE)
        
        # Отправляем сообщение WM_INPUTLANGCHANGEREQUEST текущему активному окну
        hwnd = user32.GetForegroundWindow()
        if hwnd:
            user32.PostMessageW(hwnd, WM_INPUTLANGCHANGEREQUEST, 0, hkl)
            user32.PostMessageW(hwnd, WM_INPUTLANGCHANGEREQUEST, 2, hkl)
        logging.debug("Раскладка переключена на русскую (RU).")
    except Exception as e:
        logging.warning(f"Не удалось переключить раскладку на русскую: {e}")
