# -*- coding: utf-8 -*-
"""記事ページ（試験ガイド・解答速報・日程）で共通に使う HTML 部品。

旧用語集・知識ハブの共通部品（2026-12 に廃止）から、記事で使う関数だけを移したもの。
"""

from __future__ import annotations

import html


def seo_key_points_box_html(
    items: list[str],
    *,
    title: str = "この記事の要点",
    heading_id: str = "key-points-title",
    intro: str = "",
) -> str:
    """リード直後に置く要点ボックス（導入文 + 3〜5項目）。"""
    cleaned = [item.strip() for item in items if item and item.strip()]
    intro_text = intro.strip()
    if not cleaned and not intro_text:
        return ""
    intro_html = ""
    if intro_text:
        if "[" in intro_text:
            from tools.inline_markup import render_inline_markup

            intro_html = f"<p>{render_inline_markup(intro_text)}</p>"
        else:
            intro_html = f"<p>{html.escape(intro_text)}</p>"
    list_html = ""
    if cleaned:
        lis = "".join(f"<li>{html.escape(item)}</li>" for item in cleaned[:5])
        list_html = f'<ul class="seo-key-points-list">{lis}</ul>'
    return (
        f'<section class="seo-key-points-box" aria-labelledby="{html.escape(heading_id)}">'
        f'<h2 id="{html.escape(heading_id)}">{html.escape(title)}</h2>'
        f"{intro_html}{list_html}"
        "</section>"
    )


def faq_items_html(items: list[dict[str, str]]) -> str:
    """FAQ を details で出力（FAQPage JSON-LD と併用）。すべて open。"""
    from tools.inline_markup import render_inline_markup

    if not items:
        return ""
    return "".join(
        '<details class="term-faq-item" open>'
        f'<summary>{html.escape(item["question"])}</summary>'
        f'<div>{render_inline_markup(item["answer"])}</div>'
        "</details>"
        for item in items
    )


def faq_section_html(
    items: list[dict[str, str]],
    *,
    heading_id: str,
    section_num: int | None = None,
) -> str:
    """「よくある質問」セクション。H2 見出しにのみ section-heading-num を付ける。"""
    body = faq_items_html(items)
    if not body:
        return ""
    num_html = f'<span class="section-heading-num">{section_num}</span>' if section_num is not None else ""
    return (
        f'<section class="seo-article-section" aria-labelledby="{heading_id}">'
        f'<h2 id="{heading_id}">{num_html}よくある質問</h2>'
        f"{body}</section>"
    )
