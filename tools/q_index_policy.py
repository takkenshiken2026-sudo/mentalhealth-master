#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""過去問の個別ページを検索に出すかどうかの判定と、題名用の論点名の抽出。

2026-12-14 方針:
- 過去問（過去問形式）の個別ページは index, follow にする。
- ただし重複は出さない。次のどちらかに当たる問題は、番号の若い 1 問だけを
  index にし、残りは noindex, follow のままにする。
  1. 問題文・記述・選択肢の文字 3-gram 類似度（Jaccard）が DUP_THRESHOLD 以上
     （「ア○ イ× …」のような組合せ選択肢の定型は比較から除く）。
  2. 問題文から抜き出した論点名が完全に同じ（題名が同じ論点で競合するため）。
- 実践演習（過去問と同一問題）と一問一答の個別ページは対象外（noindex のまま）。
"""

from __future__ import annotations

import re

DUP_THRESHOLD = 0.45

_COMBO_CHOICE_RE = re.compile(r"^[ア-エA-Da-d][○×]")
_STATEMENT_KEYS = ("statement_a", "statement_b", "statement_c", "statement_d")
_CHOICE_KEYS = tuple(f"choice_{i}" for i in range(1, 9))

_TOPIC_LEAD_RE = re.compile(r"^(?:次のうち、|次の記述のうち、|以下のうち、)")
_TOPIC_PATTERNS = (
    re.compile(r"^(.{2,70}?)(?:に関する|についての|について|に関して)(?:次の|以下の|、)"),
    re.compile(r"^(.{2,70}?)として(?:、)?(?:最も|もっとも|正しい|適切|不適切)"),
    re.compile(r"^(.{2,70}?)(?:のうち|の中で)(?:、)?(?:最も|もっとも)"),
)
_TOPIC_TAIL_RE = re.compile(r"(?:の説明|の記述|の内容|に関する記述)$")

# 題名用の略称（正式名称が長い指針・手引き）。本文・見出しは正式名称のまま。
_TITLE_ABBREVIATIONS = (
    ("「労働者の心の健康の保持増進のための指針」", "メンタルヘルス指針"),
    ("「心の健康問題により休業した労働者の職場復帰支援の手引き」", "職場復帰支援の手引き"),
    ("「事業場における治療と仕事の両立支援のためのガイドライン」", "両立支援ガイドライン"),
    ("「過重労働による健康障害防止のための総合対策」", "過重労働防止の総合対策"),
    ("「情報機器作業における労働衛生管理のためのガイドライン」", "情報機器作業ガイドライン"),
)


def _norm(s: str | None) -> str:
    return re.sub(r"\s+", "", s or "")


def question_topic(stem: str | None) -> str:
    """問題文の冒頭から論点名を抜き出す（例:「労働基準法に定める時間外労働の上限規制」）。

    取れないときは空文字（呼び出し側で分野名にフォールバックする）。
    """
    s = _TOPIC_LEAD_RE.sub("", _norm(stem))
    for pat in _TOPIC_PATTERNS:
        m = pat.match(s)
        if not m:
            continue
        topic = _TOPIC_TAIL_RE.sub("", m.group(1)).strip("、。")
        if "。" in topic:
            # 事例文（「部下が『…』と話した。これに対する…」）は最後の文だけを使う。
            topic = re.sub(r"^これ(?:に対する|について)の?", "", topic.rsplit("。", 1)[-1])
        if len(topic) >= 2:
            return topic
    return ""


def title_topic(topic: str) -> str:
    """<title> 用に長い指針・手引きの正式名称を通称へ置き換える。"""
    t = topic
    for long_name, short in _TITLE_ABBREVIATIONS:
        t = t.replace(long_name, short)
    t = re.sub(r"^(メンタルヘルス指針|職場復帰支援の手引き|両立支援ガイドライン|過重労働防止の総合対策|情報機器作業ガイドライン)(?:に示された|における|が留意事項として挙げる)、?", r"\1の", t)
    return t


def _grams(text: str, n: int = 3) -> set[str]:
    s = _norm(text)
    return {s[i : i + n] for i in range(max(0, len(s) - n + 1))}


def _content_text(row: dict) -> str:
    parts = [row.get("stem") or ""]
    parts += [row.get(k) or "" for k in _STATEMENT_KEYS]
    for k in _CHOICE_KEYS:
        v = (row.get(k) or "").strip()
        if v and not _COMBO_CHOICE_RE.match(v):
            parts.append(v)
    return "".join(parts)


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def duplicate_question_ids(items: list[tuple[str, dict]]) -> dict[str, str]:
    """重複として noindex にする問題 ID → 理由（どの問題と重複か）。

    items は (問題ID, CSV 行) を出題順（番号の若い順）に並べたもの。
    先に出てきた問題を残し、後の問題を重複扱いにする。
    """
    grams = [_grams(_content_text(row)) for _, row in items]
    topics = [_norm(row.get("topic")) or question_topic(row.get("stem")) for _, row in items]
    out: dict[str, str] = {}
    first_by_topic: dict[str, str] = {}
    for j, (qid, _row) in enumerate(items):
        if qid in out:
            continue
        topic = topics[j]
        if topic and topic in first_by_topic:
            out[qid] = f"論点名が {first_by_topic[topic]} と同じ（{topic}）"
            continue
        for i in range(j):
            kept_id = items[i][0]
            if kept_id in out:
                continue
            sim = _jaccard(grams[i], grams[j])
            if sim >= DUP_THRESHOLD:
                out[qid] = f"{kept_id} と類似（{sim:.2f}）"
                break
        if qid not in out and topic:
            first_by_topic.setdefault(topic, qid)
    return out
