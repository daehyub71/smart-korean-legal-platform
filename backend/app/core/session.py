"""UUID 기반 세션 관리."""

import sqlite3
import uuid
from datetime import datetime, timedelta
from pathlib import Path


class SessionManager:
    """SQLite 기반 세션 관리.

    비회원 사용자를 세션 ID로 식별한다.
    """

    def __init__(self, db_path: str = "sklp.db") -> None:
        self._db_path = db_path
        self._ensure_table()

    def _ensure_table(self) -> None:
        """세션 테이블을 생성한다."""
        Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self._db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            )
        """)
        conn.commit()
        conn.close()

    def create_session(self, ttl_hours: int = 24) -> str:
        """새 세션을 생성한다.

        Args:
            ttl_hours: 세션 유효 시간 (기본 24시간)

        Returns:
            세션 ID (UUID)
        """
        session_id = str(uuid.uuid4())
        now = datetime.utcnow()
        expires_at = now + timedelta(hours=ttl_hours)

        conn = sqlite3.connect(self._db_path)
        conn.execute(
            "INSERT INTO sessions (id, created_at, expires_at) VALUES (?, ?, ?)",
            (session_id, now.isoformat(), expires_at.isoformat()),
        )
        conn.commit()
        conn.close()

        return session_id

    def validate_session(self, session_id: str) -> bool:
        """세션이 유효한지 확인한다.

        Args:
            session_id: 확인할 세션 ID

        Returns:
            유효 여부
        """
        conn = sqlite3.connect(self._db_path)
        cursor = conn.execute(
            "SELECT expires_at FROM sessions WHERE id = ?",
            (session_id,),
        )
        row = cursor.fetchone()
        conn.close()

        if not row:
            return False

        expires_at = datetime.fromisoformat(row[0])
        return datetime.utcnow() < expires_at

    def cleanup_expired(self) -> int:
        """만료된 세션을 삭제한다.

        Returns:
            삭제된 세션 수
        """
        conn = sqlite3.connect(self._db_path)
        cursor = conn.execute(
            "DELETE FROM sessions WHERE expires_at < ?",
            (datetime.utcnow().isoformat(),),
        )
        deleted = cursor.rowcount
        conn.commit()
        conn.close()
        return deleted
