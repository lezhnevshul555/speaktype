import os
import re
import logging
import queue
import threading
import time

# Настраиваем локальный оффлайн-кэш моделей внутри папки проекта для портативности
_base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_local_cache = os.path.join(_base_dir, ".cache", "huggingface")
if os.path.exists(_local_cache):
    os.environ["HF_HOME"] = _local_cache

import numpy as np
import onnx_asr

def preprocess_audio(audio_np: np.ndarray, sample_rate: int = 16000) -> np.ndarray:
    """
    1. Energy Gate: обрезка краевой тишины и щелчков клавиш в начале и конце.
    2. RMS & Peak Normalization: выравнивание уровня громкости тихого голоса.
    """
    if len(audio_np) == 0:
        return audio_np

    # 1. Поиск границ речи (Energy Gate)
    frame_len = int(sample_rate * 0.02)  # 20 мс
    hop_len = int(sample_rate * 0.01)    # 10 мс
    
    num_frames = max(1, (len(audio_np) - frame_len) // hop_len + 1)
    frame_rms = np.zeros(num_frames, dtype=np.float32)
    
    for i in range(num_frames):
        start = i * hop_len
        frame = audio_np[start:start + frame_len]
        frame_rms[i] = np.sqrt(np.mean(frame**2))
        
    peak_rms = np.max(frame_rms) if len(frame_rms) > 0 else 0.0
    
    if peak_rms > 0.005:
        # Порог тишины: 8% от пиковой энергии фрейма, минимум 0.008
        energy_threshold = max(0.008, peak_rms * 0.08)
        speech_indices = np.where(frame_rms > energy_threshold)[0]
        
        if len(speech_indices) > 0:
            start_frame = speech_indices[0]
            end_frame = speech_indices[-1]
            
            # Запас (padding) 120 мс по краям для сохранения согласных
            pad_samples = int(sample_rate * 0.12)
            start_sample = max(0, start_frame * hop_len - pad_samples)
            end_sample = min(len(audio_np), end_frame * hop_len + frame_len + pad_samples)
            
            orig_len = len(audio_np)
            audio_np = audio_np[start_sample:end_sample]
            trimmed_ms = (orig_len - len(audio_np)) / sample_rate * 1000
            if trimmed_ms > 50:
                logging.debug(f"[Energy Gate] Обрезано {trimmed_ms:.0f} мс тишины/шума.")

    # 2. Нормализация громкости (RMS & Peak Normalization)
    peak_val = np.max(np.abs(audio_np))
    if peak_val > 1e-4:
        current_rms = np.sqrt(np.mean(audio_np**2))
        target_rms = 0.12
        # Усиливаем тихий звук без клиппинга (максимум пика 0.95)
        gain = min(target_rms / (current_rms + 1e-6), 0.95 / peak_val)
        # Ограничение усиления максимум в 6 раз (+15.5 дБ)
        gain = min(gain, 6.0)
        audio_np = audio_np * gain

    return audio_np

def load_dictionary() -> dict:
    """
    Загрузка пользовательского словаря терминов из dictionary.json.
    """
    try:
        # Ищем dictionary.json в корне проекта
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        dict_path = os.path.join(base_dir, "dictionary.json")
        if not os.path.exists(dict_path):
            dict_path = "dictionary.json"
        
        if os.path.exists(dict_path):
            import json
            with open(dict_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                cleaned = {k.lower(): v for k, v in data.items() if not k.startswith("_")}
                logging.info(f"Загружен словарь терминов: {len(cleaned)} правил из {dict_path}")
                return cleaned
    except Exception as e:
        logging.warning(f"Не удалось прочитать dictionary.json: {e}")
    return {}

def apply_dictionary(text: str, custom_dict: dict) -> str:
    """
    Замена бытовых и технических терминов по словарю (с учетом границ слов).
    """
    if not custom_dict or not text:
        return text

    # Сортируем фразы по длине убывания, чтобы многословные ("сим карта") заменялись первыми
    sorted_keys = sorted(custom_dict.keys(), key=len, reverse=True)
    for key in sorted_keys:
        val = custom_dict[key]
        # Границы слов с поддержкой кириллицы
        pattern = r'(?<!\w)' + re.escape(key) + r'(?!\w)'
        text = re.sub(pattern, val, text, flags=re.IGNORECASE)

    return text

def format_speech_text(text: str, custom_dict: dict = None) -> str:
    """
    Преобразует иностранные/технические термины по словарю,
    голосовые команды пунктуации и форматирует регистр текста.
    """
    if not text:
        return ""

    # 1. Замена технических и бытовых терминов по словарю
    if custom_dict:
        text = apply_dictionary(text, custom_dict)

    t = " " + text.strip() + " "

    # 2. Замена голосовых команд пунктуации (сначала многословные)
    replacements = [
        (r'\b(с\s+новой\s+строки|новая\s+строка)\b', '\n'),
        (r'\b(вопросительный\s+знак|знак\s+вопроса)\b', '? '),
        (r'\b(восклицательный\s+знак|знак\s+восклицания)\b', '! '),
        (r'\b(двоеточие)\b', ': '),
        (r'\b(многоточие)\b', '... '),
        (r'\b(открыть\s+скобку|открывающая\s+скобка)\b', ' ('),
        (r'\b(закрыть\s+скобку|закрывающая\s+скобка)\b', ') '),
        (r'\b(точка)\b', '. '),
        (r'\b(запятая)\b', ', '),
        (r'\b(тире)\b', ' — '),
        (r'\b(дефис)\b', '-'),
    ]

    for pattern, repl in replacements:
        t = re.sub(pattern, repl, t, flags=re.IGNORECASE)

    # Исправление пробелов перед знаками препинания: "слово , " -> "слово, "
    t = re.sub(r'\s+([,\.!\?:;\)])', r'\1', t)
    # Исправление пробелов после открывающей скобки: "( слово" -> "(слово"
    t = re.sub(r'([\(\[])\s+', r'\1', t)
    # Удаление лишних пробелов подряд
    t = re.sub(r'[ \t]+', ' ', t)
    # Удаление пробелов вокруг переноса строки
    t = re.sub(r'[ \t]*\n[ \t]*', '\n', t)
    t = t.strip()

    if not t:
        return ""

    # 3. Авто-капитализация (первая буква строки и после знаков . ! ? \n)
    def capitalize_match(m):
        return m.group(1) + m.group(2).upper()

    t = t[0].upper() + t[1:] if len(t) > 0 else t
    t = re.sub(r'([\.\?!]\s+|\n+)([a-zа-яё])', capitalize_match, t, flags=re.IGNORECASE)

    return t

class SpeechRecognizer:
    def __init__(self):
        logging.info("Инициализация ONNX-ASR движка для GigaAM...")
        
        self.dictionary = load_dictionary()

        try:
            # Загружаем модель стандартным путем
            self.model = onnx_asr.load_model("gigaam-v2-rnnt")
            logging.info("ONNX-модель GigaAM успешно загружена.")
            
            # --- БЕЗОПАСНЫЙ ФОНОВЫЙ ПРОГРЕВ ---
            warmup_thread = threading.Thread(target=self._warmup_model, daemon=True)
            warmup_thread.start()
            
        except Exception as e:
            logging.error(f"Ошибка при старте модели: {e}")
            raise e

        self.task_queue = queue.Queue()
        self.running = True

        # Главный воркер для обработки реального аудио
        self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
        self.worker_thread.start()

    def _warmup_model(self):
        """
        Фоновый прогрев. Выполняется параллельно, 
        не ломая тайминги рекордера и интерфейса.
        """
        try:
            time.sleep(1.5)
            logging.info("[Warmup] Старт фонового прогрева модели...")
            warmup_signal = np.zeros(16000, dtype=np.float32)
            _ = self.model.recognize(warmup_signal, sample_rate=16000)
            logging.info("[Warmup] Фоновый прогрев успешно завершен. Модель готова.")
        except Exception as e:
            logging.warning(f"[Warmup] Не удалось выполнить фоновый прогрев: {e}")

    def _worker_loop(self):
        while self.running:
            try:
                task = self.task_queue.get()
                if task is None:
                    continue

                audio_data, callback = task
                text = self.recognize_audio(audio_data)

                if text:
                    callback(text)
                    
                self.task_queue.task_done()
            except Exception as e:
                logging.error(f"Ошибка в цикле воркера: {e}")

    def recognize_audio(self, audio_data):
        try:
            if not audio_data or len(audio_data) < 3200:  # Игнорируем микро-клики менее 0.1с
                return None

            start_t = time.time()
            
            # Преобразуем байты в массив float32
            audio_np = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0

            # 1. Легковесная предобработка: Energy Gate + RMS нормализация
            processed_audio = preprocess_audio(audio_np, sample_rate=16000)
            if len(processed_audio) < 1600:  # Если после гейта не осталось речи
                return None

            # 2. Распознавание через ONNX
            raw_text = self.model.recognize(processed_audio, sample_rate=16000)
            
            if raw_text and raw_text.strip():
                # 3. Словарь терминов, голосовая пунктуация и авто-капитализация
                formatted_text = format_speech_text(raw_text, self.dictionary)
                elapsed = time.time() - start_t
                logging.info(f"Распознано за {elapsed:.2f}с: '{formatted_text}'")
                return formatted_text
            
            return None

        except Exception as e:
            logging.error(f"Ошибка инференса ONNX-ASR: {e}")
            return None

    def add_to_queue(self, audio_data, callback):
        if self.task_queue.qsize() > 0:
            logging.warning("Пропуск пакета: предыдущий текст еще обрабатывается.")
            return
        self.task_queue.put((audio_data, callback))

    def stop(self):
        self.running = False
        try:
            self.task_queue.put(None)
        except:
            pass
        logging.info("SpeechRecognizer остановлен.")
