"""비동기 SQLite 데이터베이스 스키마 관리."""

import aiosqlite

# 테이블 생성 SQL
_CREATE_TABLES_SQL = [
    """
    CREATE TABLE IF NOT EXISTS sessions (
        id TEXT PRIMARY KEY,
        created_at TEXT NOT NULL,
        expires_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS consultation_history (
        id TEXT PRIMARY KEY,
        session_id TEXT NOT NULL,
        question TEXT NOT NULL,
        answer TEXT NOT NULL,
        sources TEXT,
        created_at TEXT NOT NULL,
        rating INTEGER,
        FOREIGN KEY (session_id) REFERENCES sessions(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS generated_documents (
        id TEXT PRIMARY KEY,
        session_id TEXT NOT NULL,
        doc_type TEXT NOT NULL,
        input_data TEXT NOT NULL,
        output_markdown TEXT,
        output_file_url TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY (session_id) REFERENCES sessions(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS watched_laws (
        id TEXT PRIMARY KEY,
        session_id TEXT NOT NULL,
        law_name TEXT NOT NULL,
        law_id TEXT NOT NULL,
        notification_email TEXT,
        notification_slack_webhook TEXT,
        last_checked_at TEXT,
        last_revision TEXT,
        FOREIGN KEY (session_id) REFERENCES sessions(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS law_check_results (
        id TEXT PRIMARY KEY,
        session_id TEXT NOT NULL,
        service_description TEXT NOT NULL,
        checklist TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (session_id) REFERENCES sessions(id)
    )
    """,
]


class Database:
    """비동기 SQLite 데이터베이스 관리.

    aiosqlite를 사용하여 비동기로 SQLite에 접근한다.
    애플리케이션 시작 시 init()을 호출하여 테이블을 생성한다.
    """

    def __init__(self, db_path: str) -> None:
        """Database 인스턴스를 초기화한다.

        Args:
            db_path: SQLite 데이터베이스 파일 경로
        """
        self._db_path = db_path
        self._conn: aiosqlite.Connection | None = None

    async def init(self) -> None:
        """데이터베이스 연결을 열고 테이블을 생성한다."""
        self._conn = await aiosqlite.connect(self._db_path)
        # 외래 키 제약 조건 활성화
        await self._conn.execute("PRAGMA foreign_keys = ON")
        for sql in _CREATE_TABLES_SQL:
            await self._conn.execute(sql)
        await self._conn.commit()

    async def close(self) -> None:
        """데이터베이스 연결을 닫는다."""
        if self._conn:
            await self._conn.close()
            self._conn = None

    @property
    def connection(self) -> aiosqlite.Connection:
        """현재 데이터베이스 연결을 반환한다.

        Returns:
            활성 aiosqlite 연결 객체

        Raises:
            RuntimeError: init()이 호출되지 않은 경우
        """
        if self._conn is None:
            raise RuntimeError("Database가 초기화되지 않았습니다. init()을 먼저 호출하세요.")
        return self._conn
