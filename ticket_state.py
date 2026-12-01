import sqlite3
from pathlib import Path


DATABASE_PATH = Path(__file__).with_name("ticket_counter.sqlite3")


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(DATABASE_PATH, timeout=10)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS ticket_runtime_state (
            channel_id INTEGER PRIMARY KEY,
            question_index INTEGER NOT NULL DEFAULT 0,
            help_message_id INTEGER,
            help_requested INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    connection.commit()
    return connection


def ensure_ticket_state(
    channel_id: int,
    question_index: int = 0,
    help_message_id: int | None = None,
    help_requested: bool = False,
) -> None:
    connection = _connect()
    try:
        with connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO ticket_runtime_state
                    (channel_id, question_index, help_message_id, help_requested)
                VALUES (?, ?, ?, ?)
                """,
                (channel_id, question_index, help_message_id, int(help_requested)),
            )
    finally:
        connection.close()


def get_question_index(channel_id: int, default: int = 0) -> int:
    connection = _connect()
    try:
        row = connection.execute(
            "SELECT question_index FROM ticket_runtime_state WHERE channel_id = ?",
            (channel_id,),
        ).fetchone()
        return int(row[0]) if row else default
    finally:
        connection.close()


def set_question_index(channel_id: int, question_index: int) -> None:
    ensure_ticket_state(channel_id)
    connection = _connect()
    try:
        with connection:
            connection.execute(
                "UPDATE ticket_runtime_state SET question_index = ? WHERE channel_id = ?",
                (question_index, channel_id),
            )
    finally:
        connection.close()


def take_human_help_state(channel_id: int) -> tuple[int | None, bool]:
    connection = _connect()
    try:
        with connection:
            row = connection.execute(
                """
                SELECT help_message_id, help_requested
                FROM ticket_runtime_state WHERE channel_id = ?
                """,
                (channel_id,),
            ).fetchone()
            connection.execute(
                """
                UPDATE ticket_runtime_state
                SET help_message_id = NULL, help_requested = 0
                WHERE channel_id = ?
                """,
                (channel_id,),
            )
        if row is None:
            return None, False
        message_id = int(row[0]) if row[0] is not None else None
        return message_id, bool(row[1])
    finally:
        connection.close()


def get_human_help_requested(channel_id: int) -> bool:
    connection = _connect()
    try:
        row = connection.execute(
            "SELECT help_requested FROM ticket_runtime_state WHERE channel_id = ?",
            (channel_id,),
        ).fetchone()
        return bool(row[0]) if row else False
    finally:
        connection.close()


def set_human_help_requested(channel_id: int, requested: bool) -> None:
    ensure_ticket_state(channel_id)
    connection = _connect()
    try:
        with connection:
            connection.execute(
                "UPDATE ticket_runtime_state SET help_requested = ? WHERE channel_id = ?",
                (int(requested), channel_id),
            )
    finally:
        connection.close()


def set_human_help_message(channel_id: int, message_id: int) -> None:
    ensure_ticket_state(channel_id)
    connection = _connect()
    try:
        with connection:
            connection.execute(
                "UPDATE ticket_runtime_state SET help_message_id = ? WHERE channel_id = ?",
                (message_id, channel_id),
            )
    finally:
        connection.close()


def delete_ticket_state(channel_id: int) -> None:
    connection = _connect()
    try:
        with connection:
            connection.execute(
                "DELETE FROM ticket_runtime_state WHERE channel_id = ?",
                (channel_id,),
            )
    finally:
        connection.close()
