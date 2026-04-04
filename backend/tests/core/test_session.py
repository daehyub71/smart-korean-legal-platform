"""Session Manager 테스트."""

import os
import tempfile

import pytest

from app.core.session import SessionManager


@pytest.fixture
def session_manager() -> SessionManager:
    """임시 DB로 세션 매니저를 생성."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    manager = SessionManager(db_path=path)
    yield manager  # type: ignore[misc]
    os.unlink(path)


def test_create_session(session_manager: SessionManager) -> None:
    """세션 생성 확인."""
    session_id = session_manager.create_session()
    assert session_id is not None
    assert len(session_id) == 36  # UUID 길이


def test_validate_session(session_manager: SessionManager) -> None:
    """세션 유효성 검증."""
    session_id = session_manager.create_session()
    assert session_manager.validate_session(session_id) is True


def test_validate_invalid_session(session_manager: SessionManager) -> None:
    """존재하지 않는 세션 검증."""
    assert session_manager.validate_session("invalid-id") is False


def test_validate_expired_session(session_manager: SessionManager) -> None:
    """만료된 세션 검증."""
    session_id = session_manager.create_session(ttl_hours=0)
    assert session_manager.validate_session(session_id) is False


def test_cleanup_expired(session_manager: SessionManager) -> None:
    """만료 세션 정리."""
    session_manager.create_session(ttl_hours=0)
    session_manager.create_session(ttl_hours=0)
    session_manager.create_session(ttl_hours=24)

    deleted = session_manager.cleanup_expired()
    assert deleted == 2
