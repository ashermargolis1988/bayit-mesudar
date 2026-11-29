from ..database import connection


def start(session_id: str, user_id: int, expires_at: int) -> None:
    with connection() as db:
        db.execute(
            "INSERT INTO sessions (id, user_id, expires_at) VALUES (?, ?, ?)",
            (session_id, user_id, expires_at),
        )


def current_user(session_id: str, now: int):
    with connection() as db:
        row = db.execute(
            """
            SELECT users.id, users.name, users.email, users.created_at, users.disabled_at
            FROM sessions JOIN users ON users.id = sessions.user_id
            WHERE sessions.id = ? AND sessions.expires_at > ? AND users.disabled_at IS NULL
            """,
            (session_id, now),
        ).fetchone()
        return dict(row) if row is not None else None


def end(session_id: str) -> None:
    with connection() as db:
        db.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
