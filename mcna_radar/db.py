
"""Legacy SQLite database helpers.

The current MCNA review workflow uses ReviewQueue as its source of truth.
This module remains compatible with the legacy leads/activities schema.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL UNIQUE,
    company TEXT NOT NULL,
    domain TEXT NOT NULL,
    title TEXT NOT NULL,
    snippet TEXT NOT NULL,
    quote TEXT NOT NULL DEFAULT '',
    topic TEXT NOT NULL,
    score INTEGER NOT NULL DEFAULT 0,
    contact_email TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending_review',
    telegram_message_id INTEGER,
    created_at TEXT NOT NULL,
    approved_at TEXT,
    sent_at TEXT,
    email_error TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_leads_status
ON leads(status);

CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lead_id INTEGER NOT NULL REFERENCES leads(id),
    kind TEXT NOT NULL,
    detail TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()



def lead_url_key(url: str) -> str:
    """Normalize a public HTTP(S) URL for source-level deduplication.

    Removes fragments and common tracking parameters.
    Preserves meaningful query parameter order and duplicates.
    """
    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL không hợp lệ.")

    raw = url.strip()

    try:
        parts = urlsplit(raw)

        scheme = parts.scheme.lower()
        hostname = parts.hostname

        if scheme not in ("http", "https") or not hostname:
            raise ValueError("Chỉ chấp nhận URL HTTP hoặc HTTPS.")

        # Credentials are not valid for public source URLs.
        if parts.username is not None or parts.password is not None:
            raise ValueError("URL không được chứa thông tin đăng nhập.")

        port = parts.port

    except ValueError:
        raise ValueError("URL không hợp lệ.") from None

    hostname = hostname.lower()

    # Preserve IPv6 brackets.
    if ":" in hostname and not hostname.startswith("["):
        hostname = f"[{hostname}]"

    # Remove only the default port.
    if port is not None and not (
        (scheme == "http" and port == 80)
        or (scheme == "https" and port == 443)
    ):
        netloc = f"{hostname}:{port}"
    else:
        netloc = hostname

    # Remove common tracking parameters without reordering
    # meaningful parameters or duplicate keys.
    query_items = [
        (key, value)
        for key, value in parse_qsl(
            parts.query,
            keep_blank_values=True,
        )
        if not key.lower().startswith("utm_")
        and key.lower() not in ("gclid", "fbclid")
    ]

    path = parts.path or "/"

    return urlunsplit(
        (
            scheme,
            netloc,
            path,
            urlencode(query_items, doseq=True),
            "",
        )
    )



class Database:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

        with self.connection() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(
            self.path,
            timeout=30,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=30000")

        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def add_lead(self, lead: dict):
        """Insert a pending legacy lead.

        Returns its ID, or None if the normalized URL already exists.
        """
        key = lead_url_key(lead["url"])

        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")

            # Check normalized URLs, including legacy rows that may
            # have been stored before URL normalization was introduced.
            existing = conn.execute(
                "SELECT url FROM leads"
            ).fetchall()

            if any(lead_url_key(row["url"]) == key for row in existing):
                return None

            cur = conn.execute(
                """
                INSERT OR IGNORE INTO leads (
                    url,
                    company,
                    domain,
                    title,
                    snippet,
                    quote,
                    topic,
                    score,
                    contact_email,
                    status,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_review', ?)
                """,
                (
                    key,
                    lead["company"],
                    lead["domain"],
                    lead["title"],
                    lead["snippet"],
                    lead.get("quote", ""),
                    lead["topic"],
                    int(lead.get("score", 0)),
                    lead.get("contact_email", lead.get("email", "")),
                    now(),
                ),
            )

            if cur.rowcount != 1:
                return None

            lead_id = cur.lastrowid

            conn.execute(
                """
                INSERT INTO activities (
                    lead_id,
                    kind,
                    detail,
                    created_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    lead_id,
                    "detected",
                    "Phát hiện từ tìm kiếm công khai",
                    now(),
                ),
            )

            return lead_id

    def get(self, lead_id: int):
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM leads WHERE id=?",
                (lead_id,),
            ).fetchone()

            return dict(row) if row else None

    def pending(self):
        with self.connection() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM leads
                WHERE status='pending_review'
                ORDER BY score DESC, id DESC
                """
            ).fetchall()

            return [dict(row) for row in rows]

    def set_email(self, lead_id: int, email: str):
        with self.connection() as conn:
            cur = conn.execute(
                """
                UPDATE leads
                SET contact_email=?
                WHERE id=? AND status='pending_review'
                """,
                (email.strip(), lead_id),
            )
            return cur.rowcount == 1

    def set_message(self, lead_id: int, message_id: int):
        with self.connection() as conn:
            cur = conn.execute(
                """
                UPDATE leads
                SET telegram_message_id=?
                WHERE id=? AND status='pending_review'
                """,
                (message_id, lead_id),
            )
            return cur.rowcount == 1

    def reject(self, lead_id: int):
        with self.connection() as conn:
            cur = conn.execute(
                """
                UPDATE leads
                SET status='rejected'
                WHERE id=? AND status='pending_review'
                """,
                (lead_id,),
            )

            if cur.rowcount != 1:
                return False

            conn.execute(
                """
                INSERT INTO activities (
                    lead_id,
                    kind,
                    detail,
                    created_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    lead_id,
                    "rejected",
                    "Admin từ chối qua Telegram",
                    now(),
                ),
            )

            return True

    def claim_approval(self, lead_id: int):
        """Legacy approval claim.

        No company-wide or email-wide deduplication is performed:
        each source URL is an independent review item.
        """
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")

            cur = conn.execute(
                """
                UPDATE leads
                SET status='sending',
                    approved_at=?
                WHERE id=?
                  AND status='pending_review'
                  AND trim(contact_email)<>''
                """,
                (now(), lead_id),
            )

            if cur.rowcount != 1:
                return False

            conn.execute(
                """
                INSERT INTO activities (
                    lead_id,
                    kind,
                    detail,
                    created_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    lead_id,
                    "approved",
                    "Admin duyệt; bắt đầu gửi email",
                    now(),
                ),
            )

            return True

    def mark_sent(self, lead_id: int):
        with self.connection() as conn:
            cur = conn.execute(
                """
                UPDATE leads
                SET status='sent',
                    sent_at=?,
                    email_error=''
                WHERE id=? AND status='sending'
                """,
                (now(), lead_id),
            )

            if cur.rowcount != 1:
                return False

            conn.execute(
                """
                INSERT INTO activities (
                    lead_id,
                    kind,
                    detail,
                    created_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    lead_id,
                    "email_sent",
                    "Đã gửi email giới thiệu và portfolio",
                    now(),
                ),
            )

            return True

    def mark_failed(self, lead_id: int, error: str):
        safe_error = str(error)[:1000]

        with self.connection() as conn:
            cur = conn.execute(
                """
                UPDATE leads
                SET status='send_failed',
                    email_error=?
                WHERE id=? AND status='sending'
                """,
                (safe_error, lead_id),
            )

            if cur.rowcount != 1:
                return False

            conn.execute(
                """
                INSERT INTO activities (
                    lead_id,
                    kind,
                    detail,
                    created_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    lead_id,
                    "email_failed",
                    safe_error,
                    now(),
                ),
            )

            return True
