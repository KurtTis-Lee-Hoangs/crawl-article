# Knowledge Pipeline

## Overview
A support-knowledge ingestion pipeline that scrapes Help Center articles into clean Markdown, tracks content hashes in MongoDB Atlas, and uploads only new/updated files to OpenAI Vector Store via API.

## Stack
Python 3.11, Zendesk Help Center API, OpenAI Vector Store / File Search (`openai`), MongoDB Atlas, Docker, GitHub Actions, Pytest.

## Setup
1. Copy `.env.sample` to `.env` and fill in your `OPENAI_API_KEY`, `OPENAI_VECTOR_STORE_ID`, and `MONGODB_URI`.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run locally:
   ```bash
   python -m pipeline.main
   ```
4. Run automated tests:
   ```bash
   python -m pytest -v
   ```

## Docker
```bash
docker build -t knowledge-pipeline .
docker run --rm --env-file .env knowledge-pipeline
```

## Daily Job
GitHub Actions workflow: https://github.com/KurtTis-Lee-Hoangs/crawl-article/actions/runs/51545328528  
*(Sign in to GitHub to view live step logs, or see the screenshot below.)*

![Daily Sync Logs](docs/screenshot-daily-sync.png)

## Sample Answer
Question: *How do I add a YouTube video?*  

![AI Assistant Answer](docs/screenshot-ai-bot-answer.png)

## Chunking Strategy
Each support article is saved as one clean Markdown file (`<article_id>-<slug>.md`) with YAML frontmatter (`article_id`, `title`, `source_url`, `updated_at`). Headings, lists, links, and code blocks are preserved while navigation/ads are stripped before upload to OpenAI Vector Store.
