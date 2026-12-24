import hashlib
import re
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup
from markdownify import markdownify as to_markdown

from backend.app.config import settings


def is_url_accessible(url: str, session: requests.Session | None = None) -> bool:
    """Return True if the article URL is reachable and not a 404/deleted page."""
    if not url:
        return False
    sess = session or requests.Session()
    try:
        resp = sess.head(url, timeout=5, allow_redirects=True)
        if resp.status_code == 405:
            resp = sess.get(url, timeout=5, allow_redirects=True)
            if "doesn't exist" in resp.text.lower() and "oops" in resp.text.lower():
                return False
        return resp.status_code == 200
    except requests.RequestException:
        return False


def fetch_articles(
    min_count: int = settings.MIN_ARTICLES,
    base_url: str = settings.ZENDESK_BASE_URL,
    locale: str = settings.ZENDESK_LOCALE,
    verify_urls: bool = True,
) -> list[dict[str, Any]]:
    """Fetch published, accessible articles from Zendesk Help Center API."""
    session = requests.Session()
    session.headers.update({"User-Agent": "KnowledgePipeline/1.0"})
    url: str | None = f"{base_url.rstrip('/')}/api/v2/help_center/{locale}/articles.json"
    collected: list[dict[str, Any]] = []
    seen: set[int] = set()

    while url:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        payload = response.json()

        for item in payload.get("articles", []):
            article_id = item.get("id")
            if not article_id or article_id in seen:
                continue
            item["url_accessible"] = (
                is_url_accessible(item.get("html_url", ""), session=session)
                if verify_urls
                else True
            )
            seen.add(article_id)
            collected.append(item)

        url = payload.get("next_page") or payload.get("links", {}).get("next")

    if len(collected) < min_count:
        raise RuntimeError(
            f"Only fetched {len(collected)} articles; need {min_count}"
        )
    return collected


def html_to_markdown(html: str) -> str:
    """Convert article HTML to clean Markdown, removing nav/ads/scripts."""
    soup = BeautifulSoup(html or "", "html.parser")
    for node in soup.select(
        "script, style, nav, footer, .advertisement, .ads, .breadcrumbs"
    ):
        node.decompose()

    md = to_markdown(
        str(soup),
        heading_style="ATX",
        bullets="-",
    )
    return re.sub(r"\n{3,}", "\n\n", md).strip()


def slugify(value: str) -> str:
    """Create a filesystem-safe slug from an article title."""
    value = (value or "").lower().strip()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-")[:90] or "article"


def sha256_text(text: str) -> str:
    """Return SHA-256 hex digest of UTF-8 text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_markdown(article: dict[str, Any]) -> str:
    """Build full Markdown document with YAML frontmatter for an article."""
    markdown_body = html_to_markdown(article.get("body", ""))
    title = (article.get("title") or "").replace('"', '\\"')
    source_url = article.get("html_url", "")
    updated_at = article.get("updated_at", "")
    url_accessible = article.get("url_accessible", True)
    availability_note = (
        "OK"
        if url_accessible
        else "WARNING: Source URL is unavailable or deleted. Content may be outdated."
    )
    return (
        f"---\n"
        f"article_id: {article['id']}\n"
        f'title: "{title}"\n'
        f'source_url: "{source_url}"\n'
        f'updated_at: "{updated_at}"\n'
        f"url_accessible: {str(url_accessible).lower()}\n"
        f'availability_note: "{availability_note}"\n'
        f"---\n\n"
        f"{markdown_body}\n"
    )


def save_markdown(
    article: dict[str, Any],
    output_dir: str = "storage/articles",
) -> tuple[Path, str]:
    """Save article Markdown to disk and return (path, sha256_hash)."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    slug = slugify(article.get("title", ""))
    content = build_markdown(article)
    path = Path(output_dir) / f"{article['id']}-{slug}.md"
    path.write_text(content, encoding="utf-8")
    return path, sha256_text(content)
