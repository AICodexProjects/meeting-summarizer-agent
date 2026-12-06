import os
import time

# Стало (для новых версий moviepy):
from moviepy import VideoFileClip
from faster_whisper import WhisperModel

# Мы будем использовать модель 'base' — она весит ~150 МБ и быстро работает на CPU
MODEL_SIZE = "base" 

def extract_audio(video_path: str, output_audio_path: str):
    """Извлекает аудио из видеофайла и сохраняет как WAV"""
    try:
        video = VideoFileClip(video_path)
        # Извлекаем аудио, убираем видео (audio=True, fps=None)
        audio = video.audio
        # Сохраняем как wav (faster-whisper лучше всего работает с wav)
        audio.write_audiofile(output_audio_path, codec='pcm_s16le', logger=None)
        video.close()
        audio.close()
        return True
    except Exception as e:
        print(f"Ошибка при извлечении аудио: {e}")
        return False

def transcribe_audio(audio_path: str):
    """Распознает речь с помощью локального faster-whisper"""
    # Загружаем модель (при первом запуске она скачается)
    # device="cpu" и compute_type="int8" — чтобы работало быстро даже на обычном ноутбуке
    model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")
    
    # Запускаем распознавание, явно указываем русский язык
    segments, info = model.transcribe(audio_path, beam_size=5) # Убрали language="ru"
    
    
    # Собираем текст из кусочков
    full_text = " ".join([segment.text for segment in segments])
    return full_text.strip()