'''SQLite journal for applied and previewed rename batches.'''

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

SCHEMA = '''
CREATE TABLE IF NOT EXISTS batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    directory TEXT NOT NULL,
    prefix TEXT NOT NULL,
    start INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    applied INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS operations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id INTEGER NOT NULL REFERENCES batches(id) ON DELETE CASCADE,
    source TEXT NOT NULL,
    target TEXT NOT NULL
);
'''


def connect(db_path: str | Path) -> sqlite3.Connection:
    path = Path(db_path)
    if str(path.parent) not in ('', '.'):
        path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def init_db(connection: sqlite3.Connection) -> None:
    connection.executescript(SCHEMA)
    connection.commit()


def record_batch(
    db_path: str | Path,
    directory: str | Path,
    prefix: str,
    start: int,
    plan: Iterable[Any],
    applied: bool,
) -> int:
    connection = connect(db_path)
    try:
        init_db(connection)
        created_at = datetime.now(timezone.utc).isoformat(timespec='seconds')
        cursor = connection.execute(
            'INSERT INTO batches (directory, prefix, start, created_at, applied) VALUES (?, ?, ?, ?, ?)',
            (str(directory), prefix, start, created_at, int(applied)),
        )
        batch_id = int(cursor.lastrowid)
        connection.executemany(
            'INSERT INTO operations (batch_id, source, target) VALUES (?, ?, ?)',
            [(batch_id, str(item.source), str(item.target)) for item in plan],
        )
        connection.commit()
        return batch_id
    finally:
        connection.close()


def list_batches(db_path: str | Path, limit: int = 10) -> list[dict[str, Any]]:
    connection = connect(db_path)
    try:
        init_db(connection)
        rows = connection.execute(
            '''
            SELECT b.id, b.directory, b.prefix, b.start, b.created_at, b.applied,
                   (SELECT COUNT(*) FROM operations o WHERE o.batch_id = b.id) AS operation_count
            FROM batches b
            ORDER BY b.id DESC
            LIMIT ?
            ''',
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()
