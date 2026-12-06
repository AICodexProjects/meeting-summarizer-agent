import os
from openai import OpenAI

def generate_summary(text: str) -> str:
    """Отправляет текст в GLM-5.2 через TatNet для создания конспекта"""
    
    api_key = os.getenv("TATNET_API_KEY")
    base_url = os.getenv("TATNET_BASE_URL", "https://ai.tatnet.ru/v1")

    client = OpenAI(
        api_key=api_key,
        base_url=base_url
    )

    prompt = f"""
    Ты — профессиональный ассистент. Ниже представлена расшифровка видеовстречи.
    Сделай подробный, но структурированный конспект.
    
    Обязательно выдели:
    1. Главную тему встречи.
    2. Ключевые обсуждаемые вопросы.
    3. Принятые решения.
    4. Список задач (To-Do), если они были озвучены.

    Текст расшифровки:
    {text}
    """

    try:
        response = client.chat.completions.create(
            model="glm-5.2", # Если TatNet ругнется, что модели нет, мы поменяем на ту, что у него есть
            messages=[
                {"role": "system", "content": "Ты — полезный ассистент, который делает выжимку из встреч."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Ошибка при обращении к LLM: {e}"