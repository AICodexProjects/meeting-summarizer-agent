import os
import sqlite3
from datetime import datetime
from urllib.parse import urlparse, urlunparse

# Пытаемся использовать Supabase, если заданы ключи; иначе — SQLite
USE_SUPABASE = bool(os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_KEY"))

if USE_SUPABASE:
    from supabase import create_client
    _supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))
else:
    DB_PATH = os.getenv("SQLITE_PATH", "meetings.db")


def _normalize_url(url: str) -> str:
    """Убираем query-параметры и фрагменты, приводим домен к нижнему регистру."""
    p = urlparse(url.strip())
    return urlunparse((p.scheme.lower(), p.netloc.lower(), p.path, "", "", ""))


def _extract_title(url: str) -> str:
    """Имя файла из ссылки → читаемое название."""
    path = urlparse(url).path
    name = os.path.basename(path) or "Встреча"
    name = name.rsplit(".", 1)[0]  # убираем расширение
    return name.replace("_", " ").replace("-", " ").strip().capitalize()


def init_db():
    """Создаёт таблицу, если её нет."""
    if USE_SUPABASE:
        return  # В Supabase таблицу создаём через SQL Editor
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS meetings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                normalized_url TEXT UNIQUE,
                title TEXT,
                source TEXT,
                status TEXT,
                summary TEXT,
                transcript TEXT,
                created_at TEXT,
                updated_at TEXT
            )
        """)


def get_meeting_by_url(url: str):
    """Возвращает запись по нормализованной ссылке или None."""
    init_db()
    norm = _normalize_url(url)
    if USE_SUPABASE:
        res = _supabase.table("meetings").select("*").eq("normalized_url", norm).execute()
        return res.data[0] if res.data else None
    else:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM meetings WHERE normalized_url = ?", (norm,)
            ).fetchone()
            return dict(row) if row else None


def save_meeting(url: str, source: str, status: str, summary: str = "", transcript: str = ""):
    """Создаёт или обновляет запись встречи."""
    init_db()
    norm = _normalize_url(url)
    title = _extract_title(url)
    now = datetime.utcnow().isoformat()

    if USE_SUPABASE:
        existing = get_meeting_by_url(url)
        payload = {
            "normalized_url": norm,
            "title": title,
            "source": source,
            "status": status,
            "summary": summary,
            "transcript": transcript,
            "updated_at": now,
        }
        if existing:
            _supabase.table("meetings").update(payload).eq("id", existing["id"]).execute()
        else:
            payload["created_at"] = now
            _supabase.table("meetings").insert(payload).execute()
    else:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                INSERT INTO meetings (normalized_url, title, source, status, summary, transcript, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(normalized_url) DO UPDATE SET
                    status=excluded.status,
                    summary=excluded.summary,
                    transcript=excluded.transcript,
                    updated_at=excluded.updated_at
            """, (norm, title, source, status, summary, transcript, now, now))


def list_meetings():
    """Все встречи, новые сверху."""
    init_db()
    if USE_SUPABASE:
        res = _supabase.table("meetings").select("*").order("created_at", desc=True).execute()
        return res.data
    else:
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM meetings ORDER BY created_at DESC").fetchall()
            return [dict(r) for r in rows]