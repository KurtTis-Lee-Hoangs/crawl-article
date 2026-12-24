import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Application settings loaded from environment variables."""

    APP_ENV: str = os.getenv("APP_ENV", "development")
    APP_NAME: str = os.getenv("APP_NAME", "Knowledge Pipeline")

    MONGODB_URI: str = os.getenv("MONGODB_URI", "")
    MONGODB_DATABASE: str = os.getenv("MONGODB_DATABASE", "mini-ai-bot")

    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_VECTOR_STORE_ID: str = os.getenv("OPENAI_VECTOR_STORE_ID", "")
    OPENAI_VECTOR_STORE_NAME: str = os.getenv("OPENAI_VECTOR_STORE_NAME", "optibot-support-knowledge")

    ZENDESK_BASE_URL: str = os.getenv("ZENDESK_BASE_URL", "https://support.optisigns.com")
    ZENDESK_LOCALE: str = os.getenv("ZENDESK_LOCALE", "en-us")
    MIN_ARTICLES: int = int(os.getenv("MIN_ARTICLES", "30"))


settings = Settings()
