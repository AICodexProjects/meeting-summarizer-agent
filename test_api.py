import os
from openai import OpenAI

# ВСТАВЬ СВОЙ КЛЮЧ СЮДА В КАВЫЧКИ
api_key = "tnai_live_K0oNr92R7-R0D0fJFwkG0tWCUXTEvakF0QG2PY1hifA" 

# Проверяем разные варианты путей
urls = [
    "https://ai.tatnet.ru/v1",
    "https://api.tatnet.ru/v1",
    "https://ai.tatnet.ru/api/v1"
]

for url in urls:
    print(f"Проверяем {url} ...")
    try:
        client = OpenAI(api_key=api_key, base_url=url)
        # Просто просим список моделей
        models = client.models.list()
        print(f"✅ РАБОТАЕТ! Модели: {[m.id for m in models.data[:3]]}")
        break
    except Exception as e:
        print(f"❌ Ошибка: {e}\n")