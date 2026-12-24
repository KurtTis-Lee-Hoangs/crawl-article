from datetime import datetime, timezone
import logging
import uuid

from ai.vector_store import delete_remote_file, get_openai_client, upload_markdown_file
from backend.app.database import database
from scraper.zendesk import fetch_articles, save_markdown, slugify

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def run_sync(
    fetcher=fetch_articles,
    uploader=upload_markdown_file,
    deleter=delete_remote_file,
    client_factory=get_openai_client,
    output_dir: str = "storage/articles",
) -> dict[str, int]:
    """Run incremental delta sync from Zendesk to Gemini and MongoDB."""
    db = database.connect()
    client = client_factory()
    run_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc)

    db.sync_runs.insert_one({
        "run_id": run_id,
        "started_at": started_at,
        "finished_at": None,
        "status": "running",
        "statistics": {},
        "error_message": None,
    })
    print(f"SYNC_STARTED run_id={run_id}")

    stats = {
        "total_fetched": 0,
        "added": 0,
        "updated": 0,
        "skipped": 0,
        "failed": 0,
    }

    try:
        logger.info("Fetching articles from Zendesk...")
        articles = fetcher()
        stats["total_fetched"] = len(articles)
        logger.info("Fetched %d articles. Starting sync...", len(articles))

        for idx, article in enumerate(articles, start=1):
            try:
                path, new_hash = save_markdown(article, output_dir=output_dir)
                old = db.articles.find_one({"article_id": article["id"]})

                if old and old.get("content_hash") == new_hash:
                    stats["skipped"] += 1
                    continue

                new_remote_name = uploader(path, client=client)

                if old:
                    deleter(old.get("remote_file_name", ""), client=client)
                    stats["updated"] += 1
                else:
                    stats["added"] += 1

                db.articles.update_one(
                    {"article_id": article["id"]},
                    {
                        "$set": {
                            "article_id": article["id"],
                            "title": article.get("title", ""),
                            "slug": slugify(article.get("title", "")),
                            "url": article.get("html_url", ""),
                            "content_hash": new_hash,
                            "remote_file_name": new_remote_name,
                            "url_accessible": article.get("url_accessible", True),
                            "status": "synced",
                            "last_updated": article.get("updated_at", ""),
                            "last_synced_at": datetime.now(timezone.utc),
                        }
                    },
                    upsert=True,
                )
            except Exception:
                stats["failed"] += 1
                logger.exception("Article processing failed for id=%s", article.get("id"))

        db.sync_runs.update_one(
            {"run_id": run_id},
            {
                "$set": {
                    "finished_at": datetime.now(timezone.utc),
                    "status": "success",
                    "statistics": stats,
                }
            },
        )
        uploaded_count = stats["added"] + stats["updated"]
        print(f"TOTAL_FETCHED={stats['total_fetched']}")
        print(f"ADDED={stats['added']}")
        print(f"UPDATED={stats['updated']}")
        print(f"SKIPPED={stats['skipped']}")
        print(f"FAILED={stats['failed']}")
        print(f"VECTOR_FILES_UPLOADED={uploaded_count}")
        print("SYNC_STATUS=success")
        print(f"SYNC_FINISHED run_id={run_id}")
        return stats
    except Exception as exc:
        db.sync_runs.update_one(
            {"run_id": run_id},
            {
                "$set": {
                    "finished_at": datetime.now(timezone.utc),
                    "status": "failed",
                    "statistics": stats,
                    "error_message": str(exc),
                }
            },
        )
        print("SYNC_STATUS=failed")
        raise
    finally:
        database.close()


if __name__ == "__main__":
    run_sync()
