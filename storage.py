"""Small SQLite persistence layer for Novograd RP Developer Tools."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS factions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT NOT NULL,
                    UNIQUE(guild_id, name)
                );
                CREATE TABLE IF NOT EXISTS applications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    position TEXT NOT NULL,
                    answers TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    reviewed_by INTEGER,
                    review_note TEXT DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS warnings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    moderator_id INTEGER NOT NULL,
                    reason TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    async def add_faction(self, guild_id: int, name: str, description: str) -> int:
        name = name.strip()
        description = description.strip()
        if not name or len(name) > 80:
            raise ValueError("Faction name must contain 1–80 characters.")
        if not description or len(description) > 300:
            raise ValueError("Description must contain 1–300 characters.")
        try:
            with self._connect() as db:
                cursor = db.execute(
                    "INSERT INTO factions (guild_id, name, description) VALUES (?, ?, ?)",
                    (guild_id, name, description),
                )
                return int(cursor.lastrowid)
        except sqlite3.IntegrityError as exc:
            raise ValueError("A faction with that name already exists.") from exc

    async def list_factions(self, guild_id: int) -> list[tuple[Any, ...]]:
        with self._connect() as db:
            return db.execute(
                "SELECT id, name, description FROM factions WHERE guild_id = ? ORDER BY name",
                (guild_id,),
            ).fetchall()

    async def remove_faction(self, guild_id: int, faction_id: int) -> bool:
        with self._connect() as db:
            cursor = db.execute(
                "DELETE FROM factions WHERE guild_id = ? AND id = ?", (guild_id, faction_id)
            )
            return cursor.rowcount > 0

    async def create_application(self, guild_id: int, user_id: int, position: str, answers: str) -> int:
        position = position.strip()
        if not position or len(position) > 80:
            raise ValueError("Position must contain 1–80 characters.")
        with self._connect() as db:
            cursor = db.execute(
                "INSERT INTO applications (guild_id, user_id, position, answers) VALUES (?, ?, ?, ?)",
                (guild_id, user_id, position, answers.strip()),
            )
            return int(cursor.lastrowid)

    async def review_application(
        self, guild_id: int, application_id: int, reviewer_id: int, decision: str, note: str
    ) -> bool:
        if decision not in {"approved", "rejected"}:
            raise ValueError("Decision must be approved or rejected.")
        with self._connect() as db:
            cursor = db.execute(
                """UPDATE applications
                   SET status = ?, reviewed_by = ?, review_note = ?
                   WHERE guild_id = ? AND id = ? AND status = 'pending'""",
                (decision, reviewer_id, note, guild_id, application_id),
            )
            return cursor.rowcount > 0

    async def add_warning(self, guild_id: int, user_id: int, moderator_id: int, reason: str) -> int:
        with self._connect() as db:
            cursor = db.execute(
                "INSERT INTO warnings (guild_id, user_id, moderator_id, reason) VALUES (?, ?, ?, ?)",
                (guild_id, user_id, moderator_id, reason),
            )
            return int(cursor.lastrowid)

    async def list_warnings(self, guild_id: int, user_id: int) -> list[tuple[Any, ...]]:
        with self._connect() as db:
            return db.execute(
                """SELECT id, reason, moderator_id FROM warnings
                   WHERE guild_id = ? AND user_id = ? ORDER BY id DESC LIMIT 20""",
                (guild_id, user_id),
            ).fetchall()
