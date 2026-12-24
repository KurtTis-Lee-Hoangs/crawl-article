from unittest.mock import MagicMock
from pipeline.main import run_sync


def test_delta_sync_added_skipped_updated_and_title_change(tmp_path, monkeypatch):
    fake_articles = [
        {
            "id": 999001,
            "title": "Sample A",
            "html_url": "https://support.optisigns.com/hc/en-us/articles/999001",
            "updated_at": "2026-01-01T00:00:00Z",
            "url_accessible": True,
            "body": "<p>Hello A</p>",
        }
    ]

    store = {}

    class FakeCollection:
        def find_one(self, query):
            return store.get(query["article_id"])

        def update_one(self, query, update, upsert=False):
            store[query["article_id"]] = update["$set"]

    class FakeRuns:
        def insert_one(self, doc):
            pass

        def update_one(self, query, update):
            pass

    class FakeDB:
        articles = FakeCollection()
        sync_runs = FakeRuns()

    monkeypatch.setattr("pipeline.main.database.connect", lambda: FakeDB())
    monkeypatch.setattr("pipeline.main.database.close", lambda: None)

    uploader = MagicMock(side_effect=["file-1", "file-2"])
    deleter = MagicMock()

    # Run 1: added=1
    stats1 = run_sync(
        fetcher=lambda: fake_articles,
        uploader=uploader,
        deleter=deleter,
        client_factory=lambda: None,
        output_dir=str(tmp_path),
    )
    assert stats1 == {"total_fetched": 1, "added": 1, "updated": 0, "skipped": 0, "failed": 0}

    # Run 2: skipped=1
    stats2 = run_sync(
        fetcher=lambda: fake_articles,
        uploader=uploader,
        deleter=deleter,
        client_factory=lambda: None,
        output_dir=str(tmp_path),
    )
    assert stats2 == {"total_fetched": 1, "added": 0, "updated": 0, "skipped": 1, "failed": 0}

    # Run 3: title changed -> updated=1 and old file deleted
    fake_articles[0]["title"] = "Sample A Renamed"
    stats3 = run_sync(
        fetcher=lambda: fake_articles,
        uploader=uploader,
        deleter=deleter,
        client_factory=lambda: None,
        output_dir=str(tmp_path),
    )
    assert stats3 == {"total_fetched": 1, "added": 0, "updated": 1, "skipped": 0, "failed": 0}
    deleter.assert_called_once_with("file-1", client=None)
