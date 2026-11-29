import time
import logging
import numpy as np
from src.voice_input.speech_recognizer import SpeechRecognizer

# Настраиваем вывод логов в консоль
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def test_callback(text):
    print("\n" + "="*40)
    print(f" РЕЗУЛЬТАТ РАСПОЗНАВАНИЯ: {text}")
    print("="*40 + "\n")

def run_test():
    print("Инициализация распознавателя (при первом запуске начнется скачивание модели)...")
    try:
        recognizer = SpeechRecognizer()
    except Exception as e:
        print(f"Ошибка инициализации: {e}")
        return

    print("\nМодель готова. Генерируем 3 секунды искусственной тишины для теста...")
    # Создаем фейковые аудиоданные (тишина): 16000 Гц * 2 байта (int16) * 3 секунды
    fake_audio_bytes = bytes(16000 * 2 * 3)

    print("Отправляем тестовое аудио в очередь...")
    recognizer.add_to_queue(fake_audio_bytes, test_callback)

    # Даем воркеру время обработать задачу
    time.sleep(3)
    
    print("Останавливаем распознаватель...")
    recognizer.stop()

if __name__ == "__main__":
    run_test()