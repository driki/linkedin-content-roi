"""Core LinkedIn content tracking, engagement scoring, and insights."""

import csv
import io
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

DEFAULT_DB = Path.home() / ".linkedin-content-roi" / "posts.db"

ENGAGEMENT_WEIGHTS = {
    "likes": 1,
    "comments": 5,
    "shares": 3,
    "profile_views": 2,
    "new_follows": 10,
}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    posted_at TEXT NOT NULL,
    topic TEXT,
    format TEXT,
    word_count INTEGER DEFAULT 0,
    has_image INTEGER DEFAULT 0,
    tags TEXT,
    day_of_week TEXT,
    hour_posted INTEGER,
    url TEXT,
    impressions INTEGER,
    likes INTEGER,
    comments INTEGER,
    shares INTEGER,
    profile_views INTEGER,
    new_follows INTEGER,
    engagement_rate REAL,
    engagement_score REAL,
    month TEXT
);
CREATE TABLE IF NOT EXISTS rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rule_name TEXT NOT NULL UNIQUE,
    condition_json TEXT NOT NULL,
    recommendation TEXT NOT NULL,
    confidence REAL DEFAULT 0.5,
    success_count INTEGER DEFAULT 0,
    failure_count INTEGER DEFAULT 0,
    active INTEGER DEFAULT 1,
    created_at TEXT NOT NULL
);
"""


class Tracker:
    def __init__(self, db_path=None):
        self.db_path = Path(db_path) if db_path else DEFAULT_DB
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        conn.executescript(_SCHEMA)
        conn.commit()
        conn.close()

    def _conn(self):
        return sqlite3.connect(str(self.db_path))

    def log(self, topic, fmt="text", word_count=0, tags=None,
            day_of_week=None, hour=None, url=None):
        now = datetime.now()
        if day_of_week is None:
            day_of_week = now.strftime("%A").lower()
        if hour is None:
            hour = now.hour
        has_image = fmt in ("text_image", "image", "carousel", "video")

        conn = self._conn()
        cur = conn.execute(
            "INSERT INTO posts (posted_at, topic, format, word_count, has_image, "
            "tags, day_of_week, hour_posted, url, month) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (now.isoformat(), topic, fmt, word_count, int(has_image),
             tags or "", day_of_week, hour, url, now.strftime("%Y-%m")),
        )
        conn.commit()
        pid = cur.lastrowid
        conn.close()
        return pid

    def update(self, post_id, impressions=0, likes=0, comments=0,
               shares=0, profile_views=0, new_follows=0):
        eng_rate = round(
            (likes + comments + shares) / max(impressions, 1) * 100, 2
        ) if impressions else 0

        raw = (
            likes * ENGAGEMENT_WEIGHTS["likes"]
            + comments * ENGAGEMENT_WEIGHTS["comments"]
            + shares * ENGAGEMENT_WEIGHTS["shares"]
            + profile_views * ENGAGEMENT_WEIGHTS["profile_views"]
            + new_follows * ENGAGEMENT_WEIGHTS["new_follows"]
        )
        eng_score = round(min(raw / max(impressions, 1) * 10, 1.0), 3)

        conn = self._conn()
        conn.execute(
            "UPDATE posts SET impressions=?, likes=?, comments=?, shares=?, "
            "profile_views=?, new_follows=?, engagement_rate=?, engagement_score=? "
            "WHERE id=?",
            (impressions, likes, comments, shares, profile_views,
             new_follows, eng_rate, eng_score, post_id),
        )
        conn.commit()
        conn.close()
        return {"engagement_rate": eng_rate, "engagement_score": eng_score}

    def insights(self):
        conn = self._conn()

        total = conn.execute(
            "SELECT COUNT(*), AVG(impressions), AVG(engagement_rate) "
            "FROM posts WHERE impressions IS NOT NULL"
        ).fetchone()

        by_format = conn.execute(
            "SELECT format, COUNT(*), AVG(impressions), AVG(engagement_rate), "
            "AVG(likes), AVG(comments) FROM posts WHERE impressions IS NOT NULL "
            "GROUP BY format ORDER BY AVG(engagement_rate) DESC"
        ).fetchall()

        by_day = conn.execute(
            "SELECT day_of_week, COUNT(*), AVG(impressions), AVG(engagement_rate) "
            "FROM posts WHERE impressions IS NOT NULL "
            "GROUP BY day_of_week ORDER BY AVG(engagement_rate) DESC"
        ).fetchall()

        by_length = conn.execute(
            "SELECT CASE WHEN word_count<100 THEN 'short (<100)' "
            "WHEN word_count<200 THEN 'medium (100-200)' "
            "ELSE 'long (200+)' END as bucket, COUNT(*), "
            "AVG(engagement_rate), AVG(impressions) "
            "FROM posts WHERE impressions IS NOT NULL AND word_count>0 "
            "GROUP BY bucket ORDER BY AVG(engagement_rate) DESC"
        ).fetchall()

        top = conn.execute(
            "SELECT id, posted_at, topic, impressions, likes, comments, "
            "engagement_rate, format FROM posts WHERE impressions IS NOT NULL "
            "ORDER BY engagement_rate DESC LIMIT 5"
        ).fetchall()

        # Tag analysis
        tagged = conn.execute(
            "SELECT tags, impressions, engagement_rate "
            "FROM posts WHERE tags!='' AND impressions IS NOT NULL"
        ).fetchall()
        by_tag = {}
        for tags_str, imp, eng in tagged:
            for tag in tags_str.split(","):
                tag = tag.strip().lower()
                if not tag:
                    continue
                if tag not in by_tag:
                    by_tag[tag] = {"posts": 0, "imp": 0, "eng": 0}
                by_tag[tag]["posts"] += 1
                by_tag[tag]["imp"] += imp or 0
                by_tag[tag]["eng"] += eng or 0

        conn.close()
        return {
            "total_posts": total[0] or 0,
            "avg_impressions": round(total[1] or 0),
            "avg_engagement": round(total[2] or 0, 2),
            "by_format": [{"format": r[0], "posts": r[1], "avg_imp": round(r[2] or 0),
                           "avg_eng": round(r[3] or 0, 2)} for r in by_format],
            "by_day": [{"day": r[0], "posts": r[1], "avg_imp": round(r[2] or 0),
                        "avg_eng": round(r[3] or 0, 2)} for r in by_day],
            "by_length": [{"bucket": r[0], "posts": r[1], "avg_eng": round(r[2] or 0, 2),
                           "avg_imp": round(r[3] or 0)} for r in by_length],
            "top_posts": [{"id": r[0], "date": r[1][:10], "topic": r[2],
                           "impressions": r[3], "likes": r[4], "comments": r[5],
                           "eng_rate": r[6], "format": r[7]} for r in top],
            "by_tag": {t: {"posts": v["posts"], "avg_imp": round(v["imp"]/v["posts"]),
                           "avg_eng": round(v["eng"]/v["posts"], 2)}
                       for t, v in sorted(by_tag.items(), key=lambda x: x[1]["eng"]/max(x[1]["posts"],1), reverse=True)},
        }

    def history(self, limit=20):
        conn = self._conn()
        rows = conn.execute(
            "SELECT id, posted_at, topic, format, impressions, likes, "
            "comments, shares, engagement_rate, tags "
            "FROM posts ORDER BY posted_at DESC LIMIT ?", (limit,),
        ).fetchall()
        conn.close()
        return [{"id": r[0], "date": r[1][:16], "topic": r[2], "format": r[3],
                 "impressions": r[4], "likes": r[5], "comments": r[6],
                 "shares": r[7], "eng_rate": r[8], "tags": r[9]} for r in rows]

    def import_csv(self, csv_path):
        imported = 0
        with open(csv_path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                date_str = row.get("Date") or row.get("date") or row.get("Published Date", "")
                content = row.get("Post content") or row.get("Content") or row.get("Text", "")
                if not date_str:
                    continue
                pid = self.log(topic=content[:50] or f"imported_{date_str}",
                               word_count=len(content.split()) if content else 0)
                imp = int(row.get("Impressions", 0) or 0)
                likes = int(row.get("Likes", 0) or row.get("Reactions", 0) or 0)
                comments = int(row.get("Comments", 0) or 0)
                shares = int(row.get("Shares", 0) or row.get("Reposts", 0) or 0)
                if imp or likes or comments:
                    self.update(pid, impressions=imp, likes=likes, comments=comments, shares=shares)
                imported += 1
        return imported

    def export_csv(self, path=None):
        conn = self._conn()
        rows = conn.execute(
            "SELECT id, posted_at, topic, format, word_count, tags, "
            "impressions, likes, comments, shares, engagement_rate, engagement_score "
            "FROM posts ORDER BY posted_at"
        ).fetchall()
        conn.close()
        headers = ["id", "posted_at", "topic", "format", "word_count", "tags",
                    "impressions", "likes", "comments", "shares", "engagement_rate", "engagement_score"]
        if path:
            with open(path, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(headers)
                w.writerows(rows)
            return path
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(headers)
        w.writerows(rows)
        return buf.getvalue()
