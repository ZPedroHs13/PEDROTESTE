"""Camada de acesso a dados para lembretes de follow up."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import sqlite3
from typing import Iterable, List, Optional

ISO_FORMAT = "%Y-%m-%dT%H:%M:%S"


@dataclass
class FollowUp:
    """Representa um lembrete de acompanhamento."""

    id: int
    client_name: str
    phone_number: str
    reminder_at: datetime
    notes: Optional[str]
    status: str
    created_at: datetime

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "FollowUp":
        return cls(
            id=row["id"],
            client_name=row["client_name"],
            phone_number=row["phone_number"],
            reminder_at=datetime.fromisoformat(row["reminder_at"]),
            notes=row["notes"],
            status=row["status"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )


class FollowUpDatabase:
    """Gerencia o banco de dados de lembretes."""

    def __init__(self, db_path: Path | str = "followups.db") -> None:
        self.db_path = Path(db_path)
        self._ensure_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS followups (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    client_name TEXT NOT NULL,
                    phone_number TEXT NOT NULL,
                    reminder_at TEXT NOT NULL,
                    notes TEXT,
                    status TEXT NOT NULL CHECK(status IN ('pending', 'completed')),
                    created_at TEXT NOT NULL
                )
                """
            )

    def add_followup(
        self,
        client_name: str,
        phone_number: str,
        reminder_at: datetime,
        notes: Optional[str] = None,
    ) -> FollowUp:
        reminder_at = reminder_at.replace(microsecond=0)
        now = datetime.utcnow().replace(microsecond=0)
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO followups (client_name, phone_number, reminder_at, notes, status, created_at)
                VALUES (?, ?, ?, ?, 'pending', ?)
                """,
                (
                    client_name,
                    phone_number,
                    reminder_at.strftime(ISO_FORMAT),
                    notes,
                    now.strftime(ISO_FORMAT),
                ),
            )
            followup_id = cursor.lastrowid
            conn.commit()

        return FollowUp(
            id=followup_id,
            client_name=client_name,
            phone_number=phone_number,
            reminder_at=reminder_at,
            notes=notes,
            status="pending",
            created_at=now,
        )

    def list_followups(self, status: Optional[str] = None) -> List[FollowUp]:
        query = "SELECT * FROM followups"
        params: Iterable[object] = ()
        if status:
            query += " WHERE status = ?"
            params = (status,)
        query += " ORDER BY reminder_at"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        return [FollowUp.from_row(row) for row in rows]

    def due_followups(self, until: datetime) -> List[FollowUp]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM followups
                WHERE status = 'pending' AND reminder_at <= ?
                ORDER BY reminder_at
                """,
                (until.strftime(ISO_FORMAT),),
            ).fetchall()
        return [FollowUp.from_row(row) for row in rows]

    def complete_followup(self, followup_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute(
                """
                UPDATE followups
                SET status = 'completed'
                WHERE id = ? AND status = 'pending'
                """,
                (followup_id,),
            )
            conn.commit()
        return cursor.rowcount > 0

    def reschedule_followup(self, followup_id: int, new_datetime: datetime) -> bool:
        new_datetime = new_datetime.replace(microsecond=0)
        with self._connect() as conn:
            cursor = conn.execute(
                """
                UPDATE followups
                SET reminder_at = ?, status = 'pending'
                WHERE id = ?
                """,
                (new_datetime.strftime(ISO_FORMAT), followup_id),
            )
            conn.commit()
        return cursor.rowcount > 0

