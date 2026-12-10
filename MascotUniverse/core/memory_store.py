"""Opt-in, local SQLite memory for mascot preferences and conversation summaries."""
from __future__ import annotations
import json
import sqlite3
import time
from pathlib import Path
from typing import Any


class MemoryConsentRequired(PermissionError):
    pass


class MascotMemoryStore:
    def __init__(self, database: str | Path, *, consent_enabled: bool = False,
                 retention_days: int = 90):
        self.path = str(database)
        self.consent_enabled = consent_enabled
        self.retention_days = max(1, retention_days)
        self._initialize()

    def _connect(self):
        db = sqlite3.connect(self.path)
        db.execute("PRAGMA journal_mode=WAL")
        return db

    def _initialize(self):
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS mascot_memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mascot_id TEXT NOT NULL,
                memory_type TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL
            )""")

    def set_consent(self, enabled: bool):
        self.consent_enabled = bool(enabled)
        if not enabled:
            self.clear()

    def remember(self, mascot_id: str, memory_type: str, content: str) -> int:
        if not self.consent_enabled:
            raise MemoryConsentRequired("User consent is required before saving companion memory.")
        if memory_type not in {"preference", "project_summary", "learning_progress"}:
            raise ValueError("Only approved non-secret memory types may be stored.")
        value = content.strip()
        if not value or len(value) > 4000:
            raise ValueError("Memory must contain 1–4000 characters.")
        now = int(time.time())
        with self._connect() as db:
            cursor = db.execute(
                "INSERT INTO mascot_memory(mascot_id,memory_type,content,created_at,expires_at) VALUES(?,?,?,?,?)",
                (mascot_id, memory_type, value, now, now + self.retention_days * 86400),
            )
            return int(cursor.lastrowid)

    def list_memories(self, mascot_id: str | None = None) -> list[dict[str, Any]]:
        now = int(time.time())
        with self._connect() as db:
            db.execute("DELETE FROM mascot_memory WHERE expires_at <= ?", (now,))
            if mascot_id:
                rows = db.execute("SELECT id,mascot_id,memory_type,content,created_at,expires_at FROM mascot_memory WHERE mascot_id=? ORDER BY id DESC", (mascot_id,)).fetchall()
            else:
                rows = db.execute("SELECT id,mascot_id,memory_type,content,created_at,expires_at FROM mascot_memory ORDER BY id DESC").fetchall()
        keys = ("id","mascot_id","memory_type","content","created_at","expires_at")
        return [dict(zip(keys, row)) for row in rows]

    def delete(self, memory_id: int) -> bool:
        with self._connect() as db:
            cursor = db.execute("DELETE FROM mascot_memory WHERE id=?", (memory_id,))
            return cursor.rowcount > 0

    def clear(self):
        with self._connect() as db:
            db.execute("DELETE FROM mascot_memory")

    def export_json(self) -> str:
        return json.dumps(self.list_memories(), ensure_ascii=False, indent=2)
