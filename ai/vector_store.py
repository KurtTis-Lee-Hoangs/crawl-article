from pathlib import Path
from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

from backend.app.config import settings


def get_openai_client() -> OpenAI:
    """Initialize OpenAI client."""
    if not settings.OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY is missing")
    return OpenAI(api_key=settings.OPENAI_API_KEY)


def get_or_create_vector_store(client: OpenAI | None = None) -> str:
    """Return configured Vector Store ID or create a new OpenAI Vector Store."""
    if settings.OPENAI_VECTOR_STORE_ID:
        return settings.OPENAI_VECTOR_STORE_ID
    client = client or get_openai_client()
    for store in client.vector_stores.list():
        if getattr(store, "name", None) == settings.OPENAI_VECTOR_STORE_NAME:
            return store.id
    created = client.vector_stores.create(name=settings.OPENAI_VECTOR_STORE_NAME)
    return created.id


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def upload_markdown_file(
    file_path: Path,
    client: OpenAI | None = None,
    vector_store_id: str | None = None,
) -> str:
    """Upload a Markdown file to OpenAI Vector Store and wait for indexing."""
    client = client or get_openai_client()
    target_store_id = vector_store_id or get_or_create_vector_store(client)
    with file_path.open("rb") as f:
        result = client.vector_stores.files.upload_and_poll(
            vector_store_id=target_store_id,
            file=f,
        )
    return result.id


def delete_remote_file(
    file_id: str,
    client: OpenAI | None = None,
    vector_store_id: str | None = None,
) -> None:
    """Safely remove a file from OpenAI Vector Store."""
    if not file_id:
        return
    client = client or get_openai_client()
    target_store_id = vector_store_id or get_or_create_vector_store(client)
    try:
        client.vector_stores.files.delete(
            vector_store_id=target_store_id,
            file_id=file_id,
        )
    except Exception:
        pass
