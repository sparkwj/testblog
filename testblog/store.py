from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


class BlogStore:
    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with closing(self._connect()) as connection:
            with connection:
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS posts (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT NOT NULL,
                        body TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )

    @staticmethod
    def _validate(title: str, body: str) -> tuple[str, str]:
        title = title.strip()
        body = body.strip()
        if not title:
            raise ValueError("标题不能为空")
        if not body:
            raise ValueError("正文不能为空")
        return title, body

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")

    def list_posts(self) -> list[sqlite3.Row]:
        with closing(self._connect()) as connection:
            return connection.execute(
                "SELECT id, title, body, created_at, updated_at FROM posts ORDER BY created_at DESC, id DESC"
            ).fetchall()

    def get_post(self, post_id: int) -> sqlite3.Row | None:
        with closing(self._connect()) as connection:
            return connection.execute(
                "SELECT id, title, body, created_at, updated_at FROM posts WHERE id = ?",
                (post_id,),
            ).fetchone()

    def create_post(self, title: str, body: str) -> int:
        title, body = self._validate(title, body)
        now = self._now()
        with closing(self._connect()) as connection:
            with connection:
                cursor = connection.execute(
                    "INSERT INTO posts (title, body, created_at, updated_at) VALUES (?, ?, ?, ?)",
                    (title, body, now, now),
                )
                return int(cursor.lastrowid)

    def update_post(self, post_id: int, title: str, body: str) -> bool:
        title, body = self._validate(title, body)
        with closing(self._connect()) as connection:
            with connection:
                cursor = connection.execute(
                    "UPDATE posts SET title = ?, body = ?, updated_at = ? WHERE id = ?",
                    (title, body, self._now(), post_id),
                )
                return cursor.rowcount > 0

    def delete_post(self, post_id: int) -> bool:
        with closing(self._connect()) as connection:
            with connection:
                cursor = connection.execute("DELETE FROM posts WHERE id = ?", (post_id,))
                return cursor.rowcount > 0
