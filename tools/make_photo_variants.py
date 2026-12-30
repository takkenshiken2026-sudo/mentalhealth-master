#!/usr/bin/env python3
"""記事の写真（images/photos/*.webp）から表示幅ごとの縮小版を作る。

写真を追加・差し替えたら実行する: python3 tools/make_photo_variants.py
出力: images/photos/w160/・w400/・w800/（同じファイル名）。既にあって元より新しいものは作り直さない。
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "images" / "photos"
WIDTHS = (160, 400, 800)


def main() -> int:
    made = 0
    for f in sorted(SRC.glob("*.webp")):
        im = None
        for w in WIDTHS:
            out = SRC / f"w{w}" / f.name
            if out.exists() and out.stat().st_mtime >= f.stat().st_mtime:
                continue
            if im is None:
                im = Image.open(f)
                im.load()
            out.parent.mkdir(exist_ok=True)
            h = round(im.height * w / im.width)
            im.resize((w, h), Image.LANCZOS).save(out, "WEBP", quality=78, method=6)
            made += 1
    print(f"make_photo_variants: {made} file(s) written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
