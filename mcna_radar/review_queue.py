
"""Persistent URL review markers and temporary pending evidence."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .db import lead_url_key, now


class ReviewQueue:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

        with self.connection() as c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS radar_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL
                        CHECK(status IN ('pending', 'approved', 'rejected')),
                    decision TEXT,
                    payload TEXT,
                    detected_at TEXT NOT NULL,
                    reviewed_at TEXT,
                    telegram_message_id INTEGER
                );

                CREATE TABLE IF NOT EXISTS radar_meta (
                    key TEXT PRIMARY KEY
                );

                CREATE INDEX IF NOT EXISTS idx_radar_reviews_status
                ON radar_reviews(status);
            """)

            c.execute("BEGIN IMMEDIATE")

            imported = c.execute(
                "SELECT 1 FROM radar_meta WHERE key='legacy_import'"
            ).fetchone()

            if not imported:
                self._import_legacy(c)

                c.execute(
                    "INSERT INTO radar_meta(key) VALUES ('legacy_import')"
                )

    @contextmanager
    def connection(self):
        c = sqlite3.connect(
            self.path,
            timeout=30,
        )
        c.row_factory = sqlite3.Row

        try:
            with c:
                yield c
        finally:
            c.close()

    def _import_legacy(self, c):
        """Import legacy Sellbird leads once, preserving URL markers."""
        exists = c.execute("""
            SELECT 1
            FROM sqlite_master
            WHERE type='table' AND name='leads'
        """).fetchone()

        if not exists:
            return

        rows = c.execute("""
            SELECT *
            FROM leads
            ORDER BY
                CASE WHEN status='rejected' THEN 0 ELSE 1 END,
                id
        """).fetchall()

        for row in rows:
            old_status = row["status"]

            if old_status == "pending_review":
                status = "pending"
            elif old_status == "rejected":
                status = "rejected"
            else:
                # Legacy records that were already processed must not
                # become pending again and trigger duplicate outreach.
                status = "approved"

            url = lead_url_key(row["url"])

            payload = None

            if status == "pending":
                payload = dict(row)
                payload["email"] = payload.pop("contact_email", "")
                payload["url"] = url

            reviewed_at = None

            if status != "pending":
                reviewed_at = (
                    row["approved_at"]
                    or row["sent_at"]
                    or row["created_at"]
                )

            c.execute("""
                INSERT OR IGNORE INTO radar_reviews (
                    id,
                    url,
                    status,
                    payload,
                    detected_at,
                    reviewed_at,
                    telegram_message_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                row["id"],
                url,
                status,
                (
                    json.dumps(payload, ensure_ascii=False)
                    if payload is not None
                    else None
                ),
                row["created_at"],
                reviewed_at,
                (
                    row["telegram_message_id"]
                    if status == "pending"
                    else None
                ),
            ))

        # Remove rejected article content from the legacy table too.
        c.execute("""
            UPDATE leads
            SET company='',
                domain='',
                title='',
                snippet='',
                quote='',
                topic='',
                score=0,
                contact_email='',
                email_error=''
            WHERE status='rejected'
        """)

    @staticmethod
    def unpack(row):
        if row is None:
            return None

        result = (
            json.loads(row["payload"])
            if row["payload"]
            else {}
        )

        result.update({
            key: row[key]
            for key in (
                "id",
                "url",
                "status",
                "detected_at",
                "reviewed_at",
                "telegram_message_id",
                "decision",
            )
        })

        if "email" in result:
            result["contact_email"] = result["email"]

        return result

    def add_lead(self, lead):
        url = lead_url_key(lead["url"])
        payload = dict(lead, url=url)

        with self.connection() as c:
            cur = c.execute("""
                INSERT OR IGNORE INTO radar_reviews (
                    url,
                    status,
                    payload,
                    detected_at
                )
                VALUES (?, 'pending', ?, ?)
            """, (
                url,
                json.dumps(payload, ensure_ascii=False),
                now(),
            ))

            return cur.lastrowid if cur.rowcount == 1 else None

    def get(self, ident):
        with self.connection() as c:
            row = c.execute(
                "SELECT * FROM radar_reviews WHERE id=?",
                (ident,),
            ).fetchone()

            return self.unpack(row)

    def seen(self, url):
        normalized = lead_url_key(url)

        with self.connection() as c:
            return c.execute(
                "SELECT 1 FROM radar_reviews WHERE url=?",
                (normalized,),
            ).fetchone() is not None

    def pending(self):
        with self.connection() as c:
            rows = c.execute("""
                SELECT *
                FROM radar_reviews
                WHERE status='pending'
                ORDER BY id DESC
            """).fetchall()

            return [self.unpack(row) for row in rows]

    def set_message(self, ident, message_id):
        """Save Telegram message ID; return True only if confirmed."""
        with self.connection() as c:
            row = c.execute("""
                SELECT telegram_message_id
                FROM radar_reviews
                WHERE id=? AND status='pending'
            """, (ident,)).fetchone()

            if not row:
                return False

            existing = row["telegram_message_id"]

            if existing is not None:
                return str(existing) == str(message_id)

            cur = c.execute("""
                UPDATE radar_reviews
                SET telegram_message_id=?
                WHERE id=?
                  AND status='pending'
                  AND telegram_message_id IS NULL
            """, (message_id, ident))

            return cur.rowcount == 1

    def set_email(self, ident, email):
        email = str(email).strip()

        with self.connection() as c:
            c.execute("BEGIN IMMEDIATE")

            row = c.execute("""
                SELECT payload
                FROM radar_reviews
                WHERE id=?
                  AND status='pending'
                  AND decision IS NULL
            """, (ident,)).fetchone()

            if not row or not row["payload"]:
                return False

            data = json.loads(row["payload"])
            data["email"] = email

            cur = c.execute("""
                UPDATE radar_reviews
                SET payload=?
                WHERE id=?
                  AND status='pending'
                  AND decision IS NULL
            """, (
                json.dumps(data, ensure_ascii=False),
                ident,
            ))

            return cur.rowcount == 1

    def reserve_approval(self, ident):
        """Reserve approval while allowing safe recovery after interruption."""
        with self.connection() as c:
            c.execute("BEGIN IMMEDIATE")

            row = c.execute("""
                SELECT *
                FROM radar_reviews
                WHERE id=?
                  AND status='pending'
                  AND (decision IS NULL OR decision='approve')
            """, (ident,)).fetchone()

            if not row:
                return None

            lead = self.unpack(row)

            email = str(lead.get("contact_email") or "").strip()

            if not email:
                return None

            c.execute("""
                UPDATE radar_reviews
                SET decision='approve'
                WHERE id=?
                  AND status='pending'
            """, (ident,))

            return lead

    def complete_approval(self, ident):
        """Clear temporary evidence after Supabase confirms approval."""
        with self.connection() as c:
            cur = c.execute("""
                UPDATE radar_reviews
                SET status='approved',
                    payload=NULL,
                    reviewed_at=?
                WHERE id=?
                  AND status='pending'
                  AND decision='approve'
            """, (
                now(),
                ident,
            ))

            return cur.rowcount == 1

    def reject(self, ident):
        """Reject only undecided pending records, retaining the URL marker."""
        with self.connection() as c:
            cur = c.execute("""
                UPDATE radar_reviews
                SET status='rejected',
                    payload=NULL,
                    telegram_message_id=NULL,
                    reviewed_at=?
                WHERE id=?
                  AND status='pending'
                  AND decision IS NULL
            """, (
                now(),
                ident,
            ))

            return cur.rowcount == 1

    def counts(self):
        with self.connection() as c:
            rows = c.execute("""
                SELECT status, COUNT(*)
                FROM radar_reviews
                GROUP BY status
            """).fetchall()

            return dict(rows)
