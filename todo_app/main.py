import os
import sqlite3
from contextlib import contextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

DATA_DIR = os.getenv("DATA_DIR", "/app/data")
DB_PATH = os.path.join(DATA_DIR, "todo.db")
os.makedirs(DATA_DIR, exist_ok=True)

app = FastAPI(title="ToDo Service", version="1.0.0",
              description="CRUD API для управления задачами.")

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
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed INTEGER NOT NULL DEFAULT 0
            )
        """)

class ItemCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    completed: bool = False

class ItemUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    completed: Optional[bool] = None

def serialize(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "completed": bool(row["completed"])
    }

@app.post("/items", status_code=201)
def create_item(item: ItemCreate):
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
            (item.title, item.description, int(item.completed))
        )
        row = conn.execute("SELECT * FROM items WHERE id = ?", (cur.lastrowid,)).fetchone()
        return serialize(row)

@app.get("/items")
def list_items():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM items ORDER BY id").fetchall()
        return [serialize(row) for row in rows]

@app.get("/items/{item_id}")
def get_item(item_id: int):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Задача не найдена")
        return serialize(row)

@app.put("/items/{item_id}")
def update_item(item_id: int, item: ItemUpdate):
    changes = item.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="Не переданы поля для обновления")
    allowed = {"title", "description", "completed"}
    assignments, values = [], []
    for key, value in changes.items():
        assignments.append(f"{key} = ?")
        values.append(int(value) if key == "completed" else value)
    values.append(item_id)
    with get_db() as conn:
        cur = conn.execute(
            f"UPDATE items SET {', '.join(assignments)} WHERE id = ?", values
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Задача не найдена")
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        return serialize(row)

@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int):
    with get_db() as conn:
        cur = conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Задача не найдена")
    return Response(status_code=204)
