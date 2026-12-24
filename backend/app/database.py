from pymongo import ASCENDING, DESCENDING, MongoClient
from .config import settings


class DatabaseManager:
    """Manages MongoDB Atlas connection and required indexes."""

    def __init__(self):
        self.client = None
        self.db = None

    def connect(self):
        if not settings.MONGODB_URI:
            raise ValueError("MONGODB_URI is missing")
        self.client = MongoClient(
            settings.MONGODB_URI,
            serverSelectionTimeoutMS=5000,
        )
        self.client.admin.command("ping")
        self.db = self.client[settings.MONGODB_DATABASE]
        self.db.articles.create_index(
            [("article_id", ASCENDING)], unique=True
        )
        self.db.sync_runs.create_index(
            [("started_at", DESCENDING)]
        )
        return self.db

    def close(self):
        if self.client:
            self.client.close()
            self.client = None
            self.db = None

    def get_database(self):
        if self.db is None:
            raise RuntimeError("Database is not connected")
        return self.db


database = DatabaseManager()
