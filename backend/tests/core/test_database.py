"""Database 스키마 모듈 테스트."""

import os
import tempfile
import uuid
from datetime import datetime

import pytest
import pytest_asyncio

from app.core.database import Database


@pytest_asyncio.fixture
async def db() -> Database:
    """임시 DB로 Database 인스턴스를 생성."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    database = Database(db_path=path)
    await database.init()
    yield database  # type: ignore[misc]
    await database.close()
    os.unlink(path)


@pytest.mark.asyncio
async def test_tables_created(db: Database) -> None:
    """모든 테이블이 정상적으로 생성되는지 확인."""
    conn = db.connection
    cursor = await conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
    rows = await cursor.fetchall()
    table_names = sorted(row[0] for row in rows)

    expected = sorted([
        "consultation_history",
        "generated_documents",
        "law_check_results",
        "sessions",
        "watched_laws",
    ])
    assert table_names == expected


@pytest.mark.asyncio
async def test_init_idempotent(db: Database) -> None:
    """init()을 여러 번 호출해도 오류가 발생하지 않는지 확인."""
    # 이미 init() 된 상태에서 다시 호출
    await db.init()
    conn = db.connection
    cursor = await conn.execute(
        "SELECT count(*) FROM sqlite_master WHERE type='table'"
    )
    row = await cursor.fetchone()
    assert row is not None
    assert row[0] == 5


@pytest.mark.asyncio
async def test_connection_property_before_init() -> None:
    """init() 호출 전 connection 접근 시 RuntimeError 발생."""
    database = Database(db_path=":memory:")
    with pytest.raises(RuntimeError, match="초기화되지 않았습니다"):
        _ = database.connection


@pytest.mark.asyncio
async def test_close(db: Database) -> None:
    """close() 후 connection이 None이 되는지 확인."""
    await db.close()
    assert db._conn is None


@pytest.mark.asyncio
async def test_crud_sessions(db: Database) -> None:
    """sessions 테이블 CRUD 테스트."""
    conn = db.connection
    session_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()

    # 생성
    await conn.execute(
        "INSERT INTO sessions (id, created_at, expires_at) VALUES (?, ?, ?)",
        (session_id, now, now),
    )
    await conn.commit()

    # 조회
    cursor = await conn.execute("SELECT id FROM sessions WHERE id = ?", (session_id,))
    row = await cursor.fetchone()
    assert row is not None
    assert row[0] == session_id

    # 삭제
    await conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    await conn.commit()
    cursor = await conn.execute("SELECT id FROM sessions WHERE id = ?", (session_id,))
    assert await cursor.fetchone() is None


@pytest.mark.asyncio
async def test_crud_consultation_history(db: Database) -> None:
    """consultation_history 테이블 CRUD 테스트."""
    conn = db.connection
    session_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()

    # 세션 먼저 생성 (외래 키)
    await conn.execute(
        "INSERT INTO sessions (id, created_at, expires_at) VALUES (?, ?, ?)",
        (session_id, now, now),
    )

    record_id = str(uuid.uuid4())
    await conn.execute(
        "INSERT INTO consultation_history "
        "(id, session_id, question, answer, sources, created_at, rating) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (record_id, session_id, "임대차 보호 관련 질문", "답변 내용", "[]", now, 5),
    )
    await conn.commit()

    cursor = await conn.execute(
        "SELECT question, rating FROM consultation_history WHERE id = ?", (record_id,)
    )
    row = await cursor.fetchone()
    assert row is not None
    assert row[0] == "임대차 보호 관련 질문"
    assert row[1] == 5


@pytest.mark.asyncio
async def test_crud_generated_documents(db: Database) -> None:
    """generated_documents 테이블 CRUD 테스트."""
    conn = db.connection
    session_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()

    await conn.execute(
        "INSERT INTO sessions (id, created_at, expires_at) VALUES (?, ?, ?)",
        (session_id, now, now),
    )

    doc_id = str(uuid.uuid4())
    await conn.execute(
        "INSERT INTO generated_documents "
        "(id, session_id, doc_type, input_data, output_markdown, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (doc_id, session_id, "lease_contract", "{}", "# 계약서", now),
    )
    await conn.commit()

    cursor = await conn.execute(
        "SELECT doc_type, output_markdown FROM generated_documents WHERE id = ?",
        (doc_id,),
    )
    row = await cursor.fetchone()
    assert row is not None
    assert row[0] == "lease_contract"
    assert row[1] == "# 계약서"


@pytest.mark.asyncio
async def test_crud_watched_laws(db: Database) -> None:
    """watched_laws 테이블 CRUD 테스트."""
    conn = db.connection
    session_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()

    await conn.execute(
        "INSERT INTO sessions (id, created_at, expires_at) VALUES (?, ?, ?)",
        (session_id, now, now),
    )

    law_id = str(uuid.uuid4())
    await conn.execute(
        "INSERT INTO watched_laws "
        "(id, session_id, law_name, law_id, notification_email) "
        "VALUES (?, ?, ?, ?, ?)",
        (law_id, session_id, "주택임대차보호법", "LAW-001", "test@example.com"),
    )
    await conn.commit()

    cursor = await conn.execute(
        "SELECT law_name, notification_email FROM watched_laws WHERE id = ?",
        (law_id,),
    )
    row = await cursor.fetchone()
    assert row is not None
    assert row[0] == "주택임대차보호법"
    assert row[1] == "test@example.com"


@pytest.mark.asyncio
async def test_crud_law_check_results(db: Database) -> None:
    """law_check_results 테이블 CRUD 테스트."""
    conn = db.connection
    session_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()

    await conn.execute(
        "INSERT INTO sessions (id, created_at, expires_at) VALUES (?, ?, ?)",
        (session_id, now, now),
    )

    check_id = str(uuid.uuid4())
    await conn.execute(
        "INSERT INTO law_check_results "
        "(id, session_id, service_description, checklist, created_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (check_id, session_id, "온라인 쇼핑몰 서비스", "[]", now),
    )
    await conn.commit()

    cursor = await conn.execute(
        "SELECT service_description FROM law_check_results WHERE id = ?",
        (check_id,),
    )
    row = await cursor.fetchone()
    assert row is not None
    assert row[0] == "온라인 쇼핑몰 서비스"
