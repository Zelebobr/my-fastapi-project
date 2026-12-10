import os
import secrets
import sqlite3
from contextlib import contextmanager
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse, JSONResponse
from pydantic import BaseModel, Field

DATA_DIR = os.getenv("DATA_DIR", "/app/data")
DB_PATH = os.path.join(DATA_DIR, "shorturl.db")
BASE_URL = os.getenv("BASE_URL", "").rstrip("/")
os.makedirs(DATA_DIR, exist_ok=True)

app = FastAPI(title="Short URL Service", version="1.0.0",
              description="Сервис создания и просмотра коротких ссылок.")

@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

@app.on_event("startup")
def startup():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS urls (
                short_id TEXT PRIMARY KEY,
                full_url TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

class URLCreate(BaseModel):
    url: str = Field(min_length=1, max_length=2048)

def valid_http_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)

@app.post("/shorten", status_code=201)
def shorten(payload: URLCreate):
    full_url = payload.url.strip()
    if not valid_http_url(full_url):
        raise HTTPException(status_code=422, detail="Укажите корректный URL с http:// или https://")
    with get_db() as conn:
        # Повторная генерация на случай крайне маловероятной коллизии.
        for _ in range(10):
            short_id = secrets.token_urlsafe(6).replace("-", "").replace("_", "")[:8]
            try:
                conn.execute(
                    "INSERT INTO urls (short_id, full_url) VALUES (?, ?)",
                    (short_id, full_url)
                )
                break
            except sqlite3.IntegrityError:
                continue
        else:
            raise HTTPException(status_code=500, detail="Не удалось создать уникальный идентификатор")
    short_url = f"{BASE_URL}/{short_id}" if BASE_URL else f"/{short_id}"
    return {"short_id": short_id, "short_url": short_url, "full_url": full_url}

@app.get("/stats/{short_id}")
def get_stats(short_id: str):
    with get_db() as conn:
        row = conn.execute(
            "SELECT short_id, full_url, created_at FROM urls WHERE short_id = ?",
            (short_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Короткая ссылка не найдена")
    return JSONResponse(content=dict(row),
                        headers={"Content-Disposition": f'attachment; filename="{short_id}.json"'})

@app.get("/{short_id}")
def redirect_short_url(short_id: str):
    with get_db() as conn:
        row = conn.execute("SELECT full_url FROM urls WHERE short_id = ?", (short_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Короткая ссылка не найдена")
    return RedirectResponse(url=row["full_url"], status_code=307)
