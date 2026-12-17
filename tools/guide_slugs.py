# -*- coding: utf-8 -*-
"""公開中の試験ガイド記事（data/guide_articles.csv）の slug・題名一覧。

旧用語集の生成処理（2026-12 に廃止）から移したもの。
"""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def norm(s: str | None) -> str:
    return (s or "").strip()


def load_guide_slugs() -> list[dict[str, str]]:
    path = ROOT / "data" / "guide_articles.csv"
    if not path.is_file():
        return []
    from tools.editorial_quality import is_published_guide

    text = path.read_text(encoding="utf-8-sig")
    rows: list[dict[str, str]] = []
    for row in csv.DictReader(text.splitlines()):
        if not is_published_guide(row):
            continue
        slug = norm(row.get("slug"))
        title = norm(row.get("title"))
        if slug and title:
            try:
                priority = int(norm(row.get("priority")) or 9999)
            except ValueError:
                priority = 9999
            rows.append(
                {
                    "slug": slug,
                    "title": title,
                    "genre": norm(row.get("genre")),
                    "tags": norm(row.get("tags")),
                    "priority": priority,
                }
            )
    rows.sort(key=lambda r: r["priority"])
    return rows


GUIDE_LINK_FALLBACK_SLUGS = (
    "exam-overview",
    "study-plan",
    "past-question-strategy",
    "glossary-how-to",
    "self-study-roadmap",
)
