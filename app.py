import streamlit as st
import os
import tempfile
import requests
from urllib.parse import urlparse
from processor import extract_audio, transcribe_audio
from summarizer import generate_summary
from storage import save_meeting, get_meeting_by_url, list_meetings, init_db
from dotenv import load_dotenv

# Загружаем ключи из .env
load_dotenv()

# Инициализируем базу данных при старте
init_db()

st.set_page_config(page_title="AI Конспект Встречи", page_icon="🎥", layout="wide")
st.title("🎥 AI-Ассистент: Конспект встречи")

ALLOWED_EXT = {"mp4", "webm"}
MAX_SIZE_MB = 500


def convert_gdrive_url(url: str) -> str:
    """Превращает ссылку Google Drive 'view' в прямую ссылку скачивания."""
    url = url.strip()
    if "drive.google.com" not in url:
        return url
    # Ищем ID файла между /d/ и /
    if "/d/" in url:
        file_id = url.split("/d/")[1].split("/")[0]
        return f"https://drive.google.com/uc?export=download&id={file_id}"
    return url


def download_video(url: str, dest_path: str) -> bool:
    """Скачивает файл по ссылке с проверкой размера и формата."""
    try:
        with requests.get(url, stream=True, timeout=60) as r:
            r.raise_for_status()
            ctype = r.headers.get("Content-Type", "")
            
            if "html" in ctype.lower():
                st.error("Ссылка ведёт на страницу, а не на файл (возможно, нет доступа «по ссылке»).")
                return False
            if "video" not in ctype.lower() and "octet-stream" not in ctype.lower():
                st.error(f"Файл не похож на видео (Content-Type: {ctype}).")
                return False
                
            total = 0
            with open(dest_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    total += len(chunk)
                    if total > MAX_SIZE_MB * 1024 * 1024:
                        st.error(f"Файл больше {MAX_SIZE_MB} МБ.")
                        return False
                    f.write(chunk)
        return True
    except Exception as e:
        st.error(f"Не удалось скачать файл: {e}")
        return False


def run_pipeline(video_path: str, source: str, source_url: str = ""):
    """Общий пайплайн: аудио → текст → конспект. Используется и Lite, и PRO."""
    audio_path = video_path + ".wav"

    try:
        # Шаг 1: извлечение аудио
        with st.status("Шаг 1: Извлечение аудио...", expanded=True) as status:
            if not extract_audio(video_path, audio_path):
                status.update(label="Ошибка извлечения аудио", state="error")
                save_meeting(source_url, source, "Ошибка", transcript="", summary="")
                st.stop()
            status.update(label="Аудио извлечено", state="complete", expanded=False)

        # Шаг 2: транскрибация
        with st.status("Шаг 2: Распознавание речи (это может занять пару минут)...", expanded=True) as status:
            text = transcribe_audio(audio_path)
            if not text:
                status.update(label="Ошибка распознавания", state="error")
                save_meeting(source_url, source, "Ошибка")
                st.stop()
            save_meeting(source_url, source, "AI-анализ", transcript=text)
            status.update(label="Речь распознана", state="complete", expanded=False)

        # Шаг 3: суммаризация
        with st.status("Шаг 3: Генерация конспекта...", expanded=True) as status:
            summary = generate_summary(text)
            save_meeting(source_url, source, "Готово", summary=summary, transcript=text)
            status.update(label="Конспект готов", state="complete", expanded=False)

        st.success("✅ Обработка завершена! Перейдите на вкладку «Панель управления», чтобы увидеть результат.")
        st.balloons()

    finally:
        if os.path.exists(video_path):
            os.remove(video_path)
        if os.path.exists(audio_path):
            os.remove(audio_path)


# ---------- UI ----------
tab_upload, tab_cloud, tab_dashboard = st.tabs(
    ["📤 Загрузить файл (Lite)", "☁️ Добавить из облака (PRO)", "📊 Панель управления"]
)

with tab_upload:
    uploaded_file = st.file_uploader("Выберите видеофайл", type=["mp4", "webm"])
    if uploaded_file is not None:
        if st.button("Начать обработку", type="primary"):
            suffix = uploaded_file.name.split(".")[-1]
            with tempfile.NamedTemporaryFile(delete=False, suffix=f".{suffix}") as tmp:
                tmp.write(uploaded_file.read())
                video_path = tmp.name
            # Для ручной загрузки используем уникальный ключ, чтобы не конфликтовать с облаком
            run_pipeline(video_path, "Загружено вручную", source_url=f"manual://{uploaded_file.name}")

with tab_cloud:
    st.markdown("Вставьте ссылку на файл в Google Drive (доступ «по ссылке»).")
    cloud_url = st.text_input("Ссылка на видеозапись", placeholder="https://drive.google.com/file/d/.../view")
    
    if st.button("Добавить из облака", type="primary"):
        if not cloud_url.strip():
            st.warning("Сначала вставьте ссылку на видеофайл.")
        else:
            direct_url = convert_gdrive_url(cloud_url)

            # Проверка дубликата
            existing = get_meeting_by_url(cloud_url)
            if existing and existing.get("status") == "Готово":
                st.info(f"Эта запись уже обработана: «{existing['title']}». Открываю результат.")
                st.markdown(existing["summary"])
                st.stop()

            with st.spinner("Получение файла из облака..."):
                save_meeting(cloud_url, "Из облака", "Получение файла")
                
                # Для Google Drive временно ставим расширение mp4, проверка будет по Content-Type при скачивании
                with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
                    video_path = tmp.name
                    
                if not download_video(direct_url, video_path):
                    save_meeting(cloud_url, "Из облака", "Ошибка")
                    st.info("Попробуйте скачать файл вручную и загрузить его во вкладке «Загрузить файл».")
                    st.stop()

            run_pipeline(video_path, "Из облака", source_url=cloud_url)

with tab_dashboard:
    st.subheader("История встреч")
    meetings = list_meetings()
    if not meetings:
        st.caption("Пока нет обработанных встреч.")
    for m in meetings:
        with st.expander(f"📌 {m['title']} — {m['status']}"):
            st.write(f"**Источник:** {m['source']}")
            st.write(f"**Добавлено:** {m['created_at']}")
            if m.get("summary"):
                st.markdown(m["summary"])
            if m.get("transcript"):
                with st.expander("📄 Полный текст"):
                    st.text_area("Расшифровка", m["transcript"], height=300, key=f"tr_{m['id']}")