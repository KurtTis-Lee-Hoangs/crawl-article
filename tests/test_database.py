import pytest
from backend.app.database import DatabaseManager


def test_database_manager_requires_connection():
    mgr = DatabaseManager()
    with pytest.raises(RuntimeError, match="Database is not connected"):
        mgr.get_database()


def test_database_connect_ping():
    mgr = DatabaseManager()
    db = mgr.connect()
    try:
        assert db is not None
        assert db.name == "mini-ai-bot"
        indexes = db.articles.index_information()
        assert any(
            idx.get("unique") and idx.get("key") == [("article_id", 1)]
            for idx in indexes.values()
        )
    finally:
        mgr.close()

