import streamlit as st
import os
import tempfile
from processor import extract_audio, transcribe_audio
from summarizer import generate_summary
from dotenv import load_dotenv

# Загружаем ключи из .env
load_dotenv()

st.set_page_config(page_title="AI Конспект Встречи", page_icon="🎥")

st.title("🎥 AI-Ассистент: Конспект встречи")
st.markdown("Загрузите запись встречи (WebM или MP4), и я сделаю её текстовую расшифровку и конспект.")

uploaded_file = st.file_uploader("Выберите видеофайл", type=["mp4", "webm"])

if uploaded_file is not None:
    if st.button("Начать обработку", type="primary"):
        
        # Сохраняем загруженный файл во временную папку
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{uploaded_file.name.split('.')[-1]}") as tmp_video:
            tmp_video.write(uploaded_file.read())
            video_path = tmp_video.name
        
        # Путь для временного аудио
        audio_path = video_path + ".wav"

        try:
            # 1. Извлечение аудио
            with st.status("Шаг 1: Извлечение аудио из видео...", expanded=True) as status:
                success = extract_audio(video_path, audio_path)
                if not success:
                    st.error("Не удалось извлечь аудио. Проверьте файл.")
                    st.stop()
                status.update(label="Аудио извлечено!", state="complete", expanded=False)

            # 2. Транскрибация
            with st.status("Шаг 2: Распознавание речи (это может занять пару минут)...", expanded=True) as status:
                text = transcribe_audio(audio_path)
                if not text:
                    st.error("Не удалось распознать речь.")
                    st.stop()
                status.update(label="Речь распознана!", state="complete", expanded=False)
                
            # 3. Суммаризация
            with st.status("Шаг 3: Генерация конспекта через ИИ...", expanded=True) as status:
                summary = generate_summary(text)
                status.update(label="Конспект готов!", state="complete", expanded=False)

            # Вывод результатов
            st.success("Обработка завершена!")
            
            tab1, tab2 = st.tabs(["📝 Конспект", "📄 Полный текст"])
            
            with tab1:
                st.markdown(summary)
            with tab2:
                st.text_area("Расшифровка", text, height=400)

        finally:
            # Очистка временных файлов
            if os.path.exists(video_path):
                os.remove(video_path)
            if os.path.exists(audio_path):
                os.remove(audio_path)