import sqlite3
import json
import hashlib

from pathlib import Path
from datetime import datetime

from modules.company_research import fetch_page
from modules.website_analyzer import validate_website_url


BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "database" / "app.db"


def initialize_database():
    """Create competitor monitoring database table."""

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS competitor_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                checked_at TEXT NOT NULL,
                title TEXT,
                description TEXT,
                headings TEXT,
                content_hash TEXT
            )
        """)

        connection.commit()


def extract_website_data(url):
    """Extract important information from a competitor website."""

    url = validate_website_url(url)
    soup = fetch_page(url)

    if soup is None:
        raise ValueError("Could not read website.")

    title = (
        soup.title.get_text(" ", strip=True)
        if soup.title else ""
    )

    description_tag = soup.find(
        "meta",
        attrs={
            "name": lambda value:
            value and value.lower() == "description"
        }
    )

    description = (
        description_tag.get("content", "").strip()
        if description_tag else ""
    )

    headings = [
        heading.get_text(" ", strip=True)
        for heading in soup.find_all(["h1", "h2"])
    ]

    for element in soup(["script", "style", "noscript", "svg"]):
        element.decompose()

    content = soup.get_text(" ", strip=True)

    content_hash = hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()

    return {
        "url": url,
        "title": title,
        "description": description,
        "headings": headings[:30],
        "content_hash": content_hash
    }


def save_snapshot(data):
    """Save a new website snapshot and compare it with the previous one."""

    initialize_database()

    with sqlite3.connect(DATABASE_PATH) as connection:

        connection.row_factory = sqlite3.Row

        previous = connection.execute("""
            SELECT *
            FROM competitor_snapshots
            WHERE url = ?
            ORDER BY id DESC
            LIMIT 1
        """, (data["url"],)).fetchone()

        changes = []

        if previous is None:
            status = "First monitoring"
        else:
            status = "No changes detected"

            if previous["title"] != data["title"]:
                changes.append("Page title changed.")

            if previous["description"] != data["description"]:
                changes.append("Meta description changed.")

            old_headings = json.loads(previous["headings"])

            if old_headings != data["headings"]:
                changes.append("Page headings changed.")

            if previous["content_hash"] != data["content_hash"]:
                changes.append("Website content changed.")

            if changes:
                status = "Changes detected"

        checked_at = datetime.now().astimezone().isoformat(
            timespec="seconds"
        )

        connection.execute("""
            INSERT INTO competitor_snapshots (
                url,
                checked_at,
                title,
                description,
                headings,
                content_hash
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            data["url"],
            checked_at,
            data["title"],
            data["description"],
            json.dumps(data["headings"], ensure_ascii=False),
            data["content_hash"]
        ))

        connection.commit()

    return {
        **data,
        "checked_at": checked_at,
        "status": status,
        "changes": changes
    }


def monitor_competitors(urls):
    """Monitor multiple competitor websites."""

    results = []

    # Remove empty lines and duplicate URLs
    urls = list(dict.fromkeys(
        url.strip()
        for url in urls
        if url.strip()
    ))

    if not urls:
        raise ValueError("Please enter at least one website URL.")

    if len(urls) > 5:
        raise ValueError("You can monitor a maximum of 5 websites at once.")

    for url in urls:

        try:
            data = extract_website_data(url)
            result = save_snapshot(data)

            results.append({
                "success": True,
                **result
            })

        except Exception as exc:

            results.append({
                "success": False,
                "url": url,
                "error": str(exc)
            })

    return results
