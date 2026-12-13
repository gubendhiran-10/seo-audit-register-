"""Database initialization and parameterized SQLite operations for SEO Audit Register."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from typing import Any

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "seo_audit.db")

ALLOWED_CATEGORIES = (
    "Missing Meta Description",
    "Missing Page Title",
    "Broken Links",
    "Missing Image Alt Text",
    "Duplicate Content",
    "Slow Page Loading",
    "Mobile Responsiveness",
    "Heading Structure Issues",
)

ALLOWED_PRIORITIES = ("Low", "Medium", "High", "Critical")
ALLOWED_STATUSES = ("Pending", "In Progress", "Fixed")

SAMPLE_ISSUES = [
    {
        "page_url": "https://shop-horizon.example.com/products/wireless-headphones",
        "issue_title": "Product page missing meta description tag",
        "description": (
            "The wireless headphones product page has no <meta name='description'> tag, "
            "causing search engines to pull random footer snippets."
        ),
        "category": "Missing Meta Description",
        "priority": "High",
        "status": "Pending",
        "created_at": "2026-12-08 09:15:00",
        "updated_at": "2026-12-08 09:15:00",
    },
    {
        "page_url": "https://shop-horizon.example.com/blog/winter-buying-guide",
        "issue_title": "Broken outbound links to manufacturer specs",
        "description": (
            "Three reference links inside the winter buying guide return HTTP 404 errors "
            "and degrade crawl quality."
        ),
        "category": "Broken Links",
        "priority": "Critical",
        "status": "In Progress",
        "created_at": "2026-12-09 11:30:00",
        "updated_at": "2026-12-10 14:20:00",
    },
    {
        "page_url": "https://shop-horizon.example.com/categories/smart-watches",
        "issue_title": "Hero carousel images missing descriptive alt attributes",
        "description": (
            "Six promotional product images in the smart watches banner lack alt text, "
            "hurting image search indexing and screen-reader accessibility."
        ),
        "category": "Missing Image Alt Text",
        "priority": "Medium",
        "status": "Pending",
        "created_at": "2026-12-10 10:05:00",
        "updated_at": "2026-12-10 10:05:00",
    },
    {
        "page_url": "https://shop-horizon.example.com/landing/holiday-sale",
        "issue_title": "Large uncompressed hero images slow LCP past 4.2s",
        "description": (
            "Unoptimized 3.8 MB PNG hero assets cause Largest Contentful Paint to exceed "
            "Core Web Vitals thresholds on mobile connections."
        ),
        "category": "Slow Page Loading",
        "priority": "Critical",
        "status": "Pending",
        "created_at": "2026-12-11 08:45:00",
        "updated_at": "2026-12-11 08:45:00",
    },
    {
        "page_url": "https://shop-horizon.example.com/about-us",
        "issue_title": "Missing unique page title on company overview",
        "description": (
            "The About Us page fell back to the default brand title instead of a targeted "
            "descriptive <title> element."
        ),
        "category": "Missing Page Title",
        "priority": "High",
        "status": "Fixed",
        "created_at": "2026-12-05 16:00:00",
        "updated_at": "2026-12-11 17:10:00",
    },
    {
        "page_url": "https://shop-horizon.example.com/products/ergonomic-chair?sort=price",
        "issue_title": "Duplicate content indexed across sort query parameters",
        "description": (
            "Filtered and sorted category variants are indexed without canonical tags pointing "
            "to the primary category URL."
        ),
        "category": "Duplicate Content",
        "priority": "Medium",
        "status": "In Progress",
        "created_at": "2026-12-11 13:20:00",
        "updated_at": "2026-12-12 09:40:00",
    },
    {
        "page_url": "https://shop-horizon.example.com/support/warranty-policy",
        "issue_title": "Comparison table overflows viewport on 360px mobile screens",
        "description": (
            "Horizontal overflow triggers mobile usability warnings in search console due to "
            "fixed pixel table column widths."
        ),
        "category": "Mobile Responsiveness",
        "priority": "Low",
        "status": "Fixed",
        "created_at": "2026-12-06 12:10:00",
        "updated_at": "2026-12-12 11:00:00",
    },
    {
        "page_url": "https://shop-horizon.example.com/faq",
        "issue_title": "Multiple H1 headings and skipped H2 hierarchy on FAQ",
        "description": (
            "FAQ section headers use H1 tags instead of H2, creating an unclear document "
            "outline for search crawlers."
        ),
        "category": "Heading Structure Issues",
        "priority": "Low",
        "status": "Pending",
        "created_at": "2026-12-12 15:30:00",
        "updated_at": "2026-12-12 15:30:00",
    },
]


def utc_now_str() -> str:
    """Return current UTC timestamp formatted cleanly for SQLite storage."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Create and return a configured SQLite connection."""
    target = db_path or DEFAULT_DB_PATH
    conn = sqlite3.connect(target)
    conn.row_factory = sqlite3.Row
    return conn


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a sqlite3.Row into a plain dictionary."""
    return {
        "id": row["id"],
        "page_url": row["page_url"],
        "issue_title": row["issue_title"],
        "description": row["description"],
        "category": row["category"],
        "priority": row["priority"],
        "status": row["status"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def init_db(db_path: str | None = None, seed: bool = True) -> None:
    """Create database tables and seed initial fictional SEO issues once."""
    target = db_path or DEFAULT_DB_PATH
    db_dir = os.path.dirname(os.path.abspath(target))
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)

    with get_connection(target) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS seo_issues (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_url TEXT NOT NULL,
                issue_title TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                priority TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS app_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )

        if seed:
            seeded_row = conn.execute(
                "SELECT value FROM app_meta WHERE key = ?",
                ("seeded",),
            ).fetchone()
            count_row = conn.execute("SELECT COUNT(*) AS cnt FROM seo_issues").fetchone()
            if seeded_row is None and count_row["cnt"] == 0:
                conn.executemany(
                    """
                    INSERT INTO seo_issues (
                        page_url, issue_title, description, category,
                        priority, status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            item["page_url"],
                            item["issue_title"],
                            item["description"],
                            item["category"],
                            item["priority"],
                            item["status"],
                            item["created_at"],
                            item["updated_at"],
                        )
                        for item in SAMPLE_ISSUES
                    ],
                )
                conn.execute(
                    "INSERT INTO app_meta (key, value) VALUES (?, ?)",
                    ("seeded", "1"),
                )
        conn.commit()


def list_issues(
    db_path: str | None = None,
    search: str = "",
    status: str = "",
    priority: str = "",
    category: str = "",
) -> list[dict[str, Any]]:
    """Retrieve issues optionally filtered by title search, status, priority, and category."""
    clauses: list[str] = []
    params: list[Any] = []

    if search:
        clauses.append("(LOWER(issue_title) LIKE ? OR LOWER(page_url) LIKE ?)")
        like_term = f"%{search.lower()}%"
        params.extend([like_term, like_term])

    if status:
        clauses.append("status = ?")
        params.append(status)

    if priority:
        clauses.append("priority = ?")
        params.append(priority)

    if category:
        clauses.append("category = ?")
        params.append(category)

    query = "SELECT * FROM seo_issues"
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY id DESC"

    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_dict(row) for row in rows]


def get_issue_by_id(issue_id: int, db_path: str | None = None) -> dict[str, Any] | None:
    """Retrieve a single SEO issue by its primary key ID."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM seo_issues WHERE id = ?",
            (issue_id,),
        ).fetchone()
    return _row_to_dict(row) if row else None


def create_issue(data: dict[str, str], db_path: str | None = None) -> dict[str, Any]:
    """Insert a new SEO issue and return the created record."""
    now = utc_now_str()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO seo_issues (
                page_url, issue_title, description, category,
                priority, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["page_url"],
                data["issue_title"],
                data["description"],
                data["category"],
                data["priority"],
                data["status"],
                now,
                now,
            ),
        )
        conn.commit()
        new_id = cursor.lastrowid
    created = get_issue_by_id(new_id, db_path=db_path)
    assert created is not None
    return created


def update_issue(
    issue_id: int,
    data: dict[str, str],
    db_path: str | None = None,
) -> dict[str, Any] | None:
    """Update an existing SEO issue by ID and return the updated record."""
    now = utc_now_str()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE seo_issues
            SET page_url = ?,
                issue_title = ?,
                description = ?,
                category = ?,
                priority = ?,
                status = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                data["page_url"],
                data["issue_title"],
                data["description"],
                data["category"],
                data["priority"],
                data["status"],
                now,
                issue_id,
            ),
        )
        conn.commit()
        if cursor.rowcount == 0:
            return None
    return get_issue_by_id(issue_id, db_path=db_path)


def mark_issue_fixed(issue_id: int, db_path: str | None = None) -> dict[str, Any] | None:
    """Update an issue status to Fixed and refresh updated_at."""
    now = utc_now_str()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE seo_issues
            SET status = ?, updated_at = ?
            WHERE id = ?
            """,
            ("Fixed", now, issue_id),
        )
        conn.commit()
        if cursor.rowcount == 0:
            return None
    return get_issue_by_id(issue_id, db_path=db_path)


def delete_issue(issue_id: int, db_path: str | None = None) -> bool:
    """Delete an SEO issue by ID. Returns True if a row was deleted."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM seo_issues WHERE id = ?",
            (issue_id,),
        )
        conn.commit()
        return cursor.rowcount > 0


def get_dashboard_stats(db_path: str | None = None) -> dict[str, Any]:
    """Compute summary counts, breakdowns, and recent activity for the dashboard."""
    with get_connection(db_path) as conn:
        counts_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending,
                SUM(CASE WHEN status = 'In Progress' THEN 1 ELSE 0 END) AS in_progress,
                SUM(CASE WHEN status = 'Fixed' THEN 1 ELSE 0 END) AS fixed
            FROM seo_issues
            """
        ).fetchone()

        category_rows = conn.execute(
            """
            SELECT category, COUNT(*) AS count
            FROM seo_issues
            GROUP BY category
            ORDER BY count DESC, category ASC
            """
        ).fetchall()

        priority_rows = conn.execute(
            """
            SELECT priority, COUNT(*) AS count
            FROM seo_issues
            GROUP BY priority
            """
        ).fetchall()

        recent_rows = conn.execute(
            """
            SELECT id, page_url, issue_title, description, category, priority, status, created_at, updated_at
            FROM seo_issues
            ORDER BY updated_at DESC, id DESC
            LIMIT 5
            """
        ).fetchall()

    priority_map = {p: 0 for p in ALLOWED_PRIORITIES}
    for row in priority_rows:
        if row["priority"] in priority_map:
            priority_map[row["priority"]] = row["count"]

    category_map = {c: 0 for c in ALLOWED_CATEGORIES}
    for row in category_rows:
        if row["category"] in category_map:
            category_map[row["category"]] = row["count"]

    total = counts_row["total"] or 0
    pending = counts_row["pending"] or 0
    in_progress = counts_row["in_progress"] or 0
    fixed = counts_row["fixed"] or 0
    fix_rate = round((fixed / total) * 100, 1) if total > 0 else 0.0

    return {
        "summary": {
            "total": total,
            "pending": pending,
            "in_progress": in_progress,
            "fixed": fixed,
            "fix_rate": fix_rate,
        },
        "by_category": [
            {"category": cat, "count": category_map[cat]} for cat in ALLOWED_CATEGORIES
        ],
        "by_priority": [
            {"priority": pri, "count": priority_map[pri]} for pri in ALLOWED_PRIORITIES
        ],
        "recent_activities": [_row_to_dict(row) for row in recent_rows],
    }


if __name__ == "__main__":
    init_db()
    print(f"Database initialized at {DEFAULT_DB_PATH}")
