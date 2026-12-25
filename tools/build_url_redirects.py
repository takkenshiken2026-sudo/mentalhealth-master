#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""廃止した URL（記事以外）に noindex の転送スタブを置く。種ごとに data/url_redirects.json で指定する。

形式: {"redirects": {"q/ichimon/index.html": "", "terms/index.html": "articles/index.html"}}
  - キー: 転送元のサイト内パス（その種のサイトルートからの相対パス）
  - 値:   転送先のサイト内パス（"" はその種のトップ）。site_config.public_url で絶対 URL にする
          （副種では basePath が付く）。
転送元に生成済みのページが既にあれば上書きしない（現行ページを壊さない）。

背景: tools/validate_known_urls.py が検索実績のある URL の 404 を検出したとき、
記事（data/guide_retired.json）以外の URL も転送で解消できるようにする（2026-12）。
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.site_config import public_url  # noqa: E402

CONFIG_PATH = ROOT / "data" / "url_redirects.json"

STUB = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta http-equiv="refresh" content="0;url={url}">
<link rel="canonical" href="{url}">
<meta name="robots" content="noindex, follow">
<title>ページ移動中…</title>
<script>location.replace({url_js});</script>
</head>
<body>
<p>このページは移動しました。<a href="{url}">こちら</a></p>
</body>
</html>
"""


def main() -> int:
    if not CONFIG_PATH.is_file():
        print("build_url_redirects: data/url_redirects.json がありません（スキップ）")
        return 0
    data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    redirects = data.get("redirects") or {}
    count = 0
    for src, target in sorted(redirects.items()):
        rel = str(src).strip().lstrip("/")
        if not rel or ".." in Path(rel).parts:
            continue
        if not rel.endswith(".html"):
            rel = rel.rstrip("/") + "/index.html"
        out = ROOT / rel
        if out.is_file() and "http-equiv=\"refresh\"" not in out.read_text(encoding="utf-8", errors="ignore")[:2000]:
            print(f"build_url_redirects: {rel} は現行ページのため転送しません")
            continue
        url = public_url(str(target or "").strip().lstrip("/"))
        if not str(target or "").strip():
            url = url.rstrip("/") + "/"
        out.parent.mkdir(parents=True, exist_ok=True)
        esc = html.escape(url, quote=True)
        out.write_text(STUB.format(url=esc, url_js=json.dumps(url)), encoding="utf-8")
        count += 1
    print(f"build_url_redirects: {count} 件の転送スタブを作成")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
