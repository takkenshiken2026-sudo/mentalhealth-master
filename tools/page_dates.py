#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ページの「中身が変わった日」を記録し、更新日・公開日に使う。

以前はビルドのたびにファイルの作成日時や「本日」を更新日にしていたため、
内容が変わっていなくても全ページが毎回「本日更新」になっていた
（サイトマップの lastmod・解答速報の dateModified / datePublished）。
Google は実際の更新と合わない日付を信用しなくなるため、中身の要約値（ハッシュ）を
data/page_dates.json に記録し、要約値が変わったときだけ日付を進める。

- 要約値は <main> の中身（無ければ <body>）から、<script> と、ビルドのたびに
  変わる部分（版番号 ?v=、更新日の表記）を除いて計算する。
  ヘッダー・フッター・<head> だけの変更では日付は進まない。
- data/page_dates.json はビルドで更新されるので、生成物と一緒にコミットする。
  I種・III種は tools/build_grade.py が grades/<種>/data/ に書き戻す。
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "page_dates.json"

# 解答速報など、生成時点で日付が決まっていない箇所に入れておく仮の文字列
PLACEHOLDER_MODIFIED = "__MHM_PAGE_MODIFIED__"
PLACEHOLDER_PUBLISHED = "__MHM_PAGE_PUBLISHED__"

_ISO = r"\d{4}-\d{2}-\d{2}"
_VOLATILE = [
    re.compile(r"\?v=[0-9A-Za-z._-]+"),
    re.compile(rf'"date(?:Published|Modified)"\s*:\s*"(?:{_ISO}|__MHM_PAGE_\w+__)"'),
    re.compile(rf"最終更新日[：:]\s*(?:{_ISO}|__MHM_PAGE_\w+__)"),
    re.compile(rf"<th>最終更新日</th><td>(?:{_ISO}|__MHM_PAGE_\w+__)</td>"),
]
_MAIN_RE = re.compile(r"<main\b.*?</main>", re.S | re.I)
_BODY_RE = re.compile(r"<body\b.*?</body>", re.S | re.I)
_SCRIPT_RE = re.compile(r"<script\b.*?</script>", re.S | re.I)
_WS_RE = re.compile(r"\s+")
_INDEX_HTML_RE = re.compile(r"/index\.html(?=[\"'#?])")


def content_hash(html_text: str) -> str:
    m = _MAIN_RE.search(html_text) or _BODY_RE.search(html_text)
    text = m.group(0) if m else html_text
    text = _SCRIPT_RE.sub("", text)
    for pat in _VOLATILE:
        text = pat.sub("", text)
    # ビルドの最後に normalize_article_links が「…/index.html」→「…/」に整えるため、どちらも同じとみなす
    text = _INDEX_HTML_RE.sub("/", text)
    text = _WS_RE.sub(" ", text).strip()
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def _seed_from_existing(rel: str) -> tuple[str | None, str | None]:
    """記録が無いページの初期値。既存の生成物の日付（構造化データ）か、既存サイトマップの lastmod。"""
    path = ROOT / rel
    modified = published = None
    if path.is_file():
        text = path.read_text(encoding="utf-8", errors="replace")
        m = re.search(rf'"dateModified"\s*:\s*"({_ISO})"', text)
        p = re.search(rf'"datePublished"\s*:\s*"({_ISO})"', text)
        modified = m.group(1) if m else None
        published = p.group(1) if p else None
    if not modified:
        modified = _sitemap_seed().get(rel)
    return modified, published


_SITEMAP_SEED: dict[str, str] | None = None


def _sitemap_seed() -> dict[str, str]:
    """既存 sitemap.xml の lastmod を rel パスで引けるようにする（初回だけの移行用）。"""
    global _SITEMAP_SEED
    if _SITEMAP_SEED is not None:
        return _SITEMAP_SEED
    out: dict[str, str] = {}
    sm = ROOT / "sitemap.xml"
    if sm.is_file():
        text = sm.read_text(encoding="utf-8", errors="replace")
        for loc, mod in re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", text):
            path = re.sub(r"^https?://[^/]+", "", loc).lstrip("/")
            rel = path + "index.html" if (path == "" or path.endswith("/")) else path
            out[rel] = mod
    _SITEMAP_SEED = out
    return out


class PageDates:
    """data/page_dates.json の読み書き。{rel: {"h": 要約値, "m": 更新日, "p": 初出日}}"""

    def __init__(self, manifest: Path = MANIFEST, today: str | None = None) -> None:
        self.manifest = manifest
        self.today = today or date.today().isoformat()
        try:
            self.data: dict[str, dict[str, str]] = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.data = {}
        self._dirty = False

    def dates_for(self, rel: str, html_text: str) -> tuple[str, str]:
        """(更新日, 初出日) を返す。中身が変わっていれば更新日を本日に進める。"""
        h = content_hash(html_text)
        cur = self.data.get(rel)
        if cur is None:
            seed_m, seed_p = _seed_from_existing(rel)
            modified = seed_m or self.today
            published = min(x for x in (seed_p, modified) if x)
            cur = {"h": h, "m": modified, "p": published}
            self.data[rel] = cur
            self._dirty = True
        elif cur.get("h") != h:
            cur["h"] = h
            cur["m"] = self.today
            cur.setdefault("p", self.today)
            self._dirty = True
        return cur["m"], cur.get("p") or cur["m"]

    def modified_for_file(self, rel: str, path: Path) -> str | None:
        if not path.is_file():
            return None
        text = path.read_text(encoding="utf-8", errors="replace")
        return self.dates_for(rel, text)[0]

    def save(self) -> None:
        if not self._dirty and self.manifest.is_file():
            return
        self.manifest.parent.mkdir(parents=True, exist_ok=True)
        ordered = {k: self.data[k] for k in sorted(self.data)}
        self.manifest.write_text(
            json.dumps(ordered, ensure_ascii=False, indent=0, separators=(",", ":")) + "\n",
            encoding="utf-8",
        )
        self._dirty = False


_SHARED: PageDates | None = None


def shared() -> PageDates:
    """1回のビルド（1プロセス）で共有するインスタンス。"""
    global _SHARED
    if _SHARED is None:
        _SHARED = PageDates()
    return _SHARED
