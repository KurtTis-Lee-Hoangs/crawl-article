from scraper.zendesk import (
    build_markdown,
    html_to_markdown,
    save_markdown,
    sha256_text,
    slugify,
)


def test_html_to_markdown_removes_non_content():
    html = (
        "<nav>Menu</nav>"
        "<h1>Sample Feature Guide</h1>"
        "<p>Step 1: Open settings.</p>"
        "<script>alert(1)</script>"
        "<div class='ads'>Promotional banner</div>"
    )
    md = html_to_markdown(html)
    assert "# Sample Feature Guide" in md
    assert "Step 1: Open settings." in md
    assert "Menu" not in md
    assert "alert(1)" not in md
    assert "Promotional banner" not in md


def test_slugify_and_hash():
    assert slugify("Sample Feature Guide?") == "sample-feature-guide"
    assert slugify("!!!") == "article"
    assert sha256_text("hello") == sha256_text("hello")
    assert sha256_text("hello") != sha256_text("world")


def test_build_markdown_marks_unavailable_url():
    article = {
        "id": 12345,
        "title": "Sample Article",
        "html_url": "https://support.optisigns.com/hc/en-us/articles/12345",
        "updated_at": "2026-01-01T00:00:00Z",
        "url_accessible": False,
        "body": "<p>Body text</p>",
    }
    md = build_markdown(article)
    assert "url_accessible: false" in md
    assert "WARNING: Source URL is unavailable or deleted" in md


def test_save_markdown_creates_file(tmp_path):
    article = {
        "id": 12345,
        "title": "Sample Article",
        "html_url": "https://support.optisigns.com/hc/en-us/articles/12345",
        "updated_at": "2026-01-01T00:00:00Z",
        "url_accessible": True,
        "body": "<h2>Heading</h2><p>Body text</p>",
    }
    path, content_hash = save_markdown(article, output_dir=str(tmp_path))
    assert path.exists()
    text = path.read_text(encoding="utf-8")
    assert "article_id: 12345" in text
    assert "url_accessible: true" in text
    assert "## Heading" in text
    assert len(content_hash) == 64
