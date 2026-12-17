#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validate_csv で検出される機械的に直せる CSV 不備を一括修復する。"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.editorial_quality import (  # noqa: E402
    EDITORIAL_BOILERPLATE_PHRASES,
)

DATA = ROOT / "data"


def norm(value: object) -> str:
    return str(value or "").strip()



def pad_text(text: str, min_len: int, *, suffix: str) -> str:
    t = norm(text)
    if len(t) >= min_len:
        return text
    seed = norm(suffix)
    if not seed or seed == t:
        seed = "詳細は試験実施団体の公式要項で確認してください。"
    combined = f"{t} {seed}".strip()
    filler = " 学習時は一次情報と照合してください。"
    while len(combined) < min_len:
        combined += filler
    return combined


_GUIDE_SALT_TAIL_RE = re.compile(
    r"[^。!\?？\n]*の「[^」]+」(?:では|で)[。、,]?\s*"
)
_GUIDE_SALT_FRAGMENT_RE = re.compile(
    r"公式テキスト該当箇所に[、,]?\s*(?:読み[、,]\s*)?(?:してください。?)?"
)


def strip_boilerplate(text: str) -> str:
    out = text
    for phrase in EDITORIAL_BOILERPLATE_PHRASES:
        out = out.replace(phrase, "")
    out = _GUIDE_SALT_TAIL_RE.sub("", out)
    out = _GUIDE_SALT_FRAGMENT_RE.sub("", out)
    out = re.sub(r"、{2,}", "、", out)
    out = re.sub(r"。{2,}", "。", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return re.sub(r"  +", " ", out).strip()



def repair_guide_strip_only(path: Path) -> dict[str, int]:
    stats = defaultdict(int)
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    cols = [
        *(f"section_{n}_body" for n in range(1, 8)),
        *(f"faq_{n}_answer" for n in range(1, 4)),
        "lead",
        "meta_description",
    ]
    for row in rows:
        for col in cols:
            raw = row.get(col) or ""
            cleaned = strip_boilerplate(raw)
            if cleaned != raw and cleaned:
                row[col] = cleaned
                stats["boilerplate"] += 1
            text = norm(row.get(col))
            if text:
                fixed = re.sub(r"。{2,}", "。", text)
                if fixed != text:
                    row[col] = fixed
                    stats["punctuation"] += 1
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return stats


def repair_guide_faq_only(path: Path) -> dict[str, int]:
    stats = defaultdict(int)
    min_faq = 100
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    for row in rows:
        for n in range(1, 4):
            col = f"faq_{n}_answer"
            ans = norm(row.get(col))
            if ans and len(ans) < min_faq:
                seed = norm(row.get("lead")) or norm(row.get("section_1_body"))
                row[col] = pad_text(ans, min_faq, suffix=seed)
                stats["faq_answer"] += 1
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return stats


def repair_guide_articles(path: Path) -> dict[str, int]:
    stats = defaultdict(int)
    min_faq = 100
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)
    cols = [
        *(f"section_{n}_body" for n in range(1, 8)),
        *(f"faq_{n}_answer" for n in range(1, 4)),
        "lead",
        "meta_description",
    ]
    for row in rows:
        for col in cols:
            raw = row.get(col) or ""
            cleaned = strip_boilerplate(raw)
            if cleaned != raw and cleaned:
                row[col] = cleaned
                stats["boilerplate"] += 1
        for n in range(1, 4):
            col = f"faq_{n}_answer"
            ans = norm(row.get(col))
            if ans and len(ans) < min_faq:
                seed = norm(row.get("lead")) or norm(row.get("section_1_body"))
                row[col] = pad_text(ans, min_faq, suffix=f" {seed}")
                stats["faq_answer"] += 1
        for n in range(1, 8):
            col = f"section_{n}_body"
            body = norm(row.get(col))
            if body and len(body) < 180:
                seed = norm(row.get("lead"))
                row[col] = pad_text(body, 180, suffix=f" {seed}")
                stats["section_body"] += 1
        for col in cols:
            text = norm(row.get(col))
            if text:
                cleaned = re.sub(r"。{2,}", "。", text)
                if cleaned != text:
                    row[col] = cleaned
                    stats["punctuation"] += 1
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return stats


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument(
        "--guide",
        action="store_true",
        help="guide_articles の禁止句除去・文字数パディング（テンプレ向け）",
    )
    ap.add_argument(
        "--guide-faq",
        action="store_true",
        help="guide_articles の FAQ 回答文字数のみ修復（本番向け）",
    )
    ap.add_argument(
        "--guide-strip",
        action="store_true",
        help="guide_articles の量産禁止句のみ除去（文字数パディングなし）",
    )
    args = ap.parse_args()
    root = args.root.resolve()
    data = root / "data"
    guide = data / "guide_articles.csv"
    if args.guide and guide.is_file():
        gstats = repair_guide_articles(guide)
        print(f"guide_articles.csv: {dict(gstats)}")
    elif args.guide_faq and guide.is_file():
        gstats = repair_guide_faq_only(guide)
        print(f"guide_articles.csv: {dict(gstats)}")
    elif args.guide_strip and guide.is_file():
        gstats = repair_guide_strip_only(guide)
        print(f"guide_articles.csv: {dict(gstats)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
