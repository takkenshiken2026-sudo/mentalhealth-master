# -*- coding: utf-8 -*-
"""次回試験までの残り日数の1行（トップ・過去問一覧で共通）。

試験日はビルド時に埋め込み、残り日数は閲覧時に日本時間で計算する（静的ページのため、
ビルド日の数字を書くと古くなる）。JavaScript が無い環境では「次回試験 第42回 2027年3月21日（日）」
とだけ表示し、試験日を過ぎて次の日程が無いときは JavaScript で行ごと隠す。

試験日の出所:
  1. site-config.json の examCountdown.exams（[{"label": "第42回", "date": "YYYY-MM-DD"}]）
  2. 1 が無ければ data/exam_schedule_mhm.csv の round_label・exam_date_iso
examCountdown が無い種（I種など）や、ビルド日以降の試験日が無い場合は何も出さない。

一般申込の期間がある回は、リンクの文言を閲覧日で切り替える（スマホで1行に収まる長さ）:
  開始前 …「申込1/22〜」／期間中 …「申込〜2/4」／締切後 … linkText（既定「日程・申込」）。
  期間の出所: examCountdown.exams の applyFrom・applyTo（YYYY-MM-DD）、無ければ
  data/exam_schedule_mhm.csv の application_general。JavaScript が無い環境では linkText のまま。
"""

from __future__ import annotations

import csv
import html
import json
import re
from datetime import date

from tools.site_config import CONFIG, ROOT

SCHEDULE_CSV = ROOT / "data" / "exam_schedule_mhm.csv"
WEEKDAYS_JA = "月火水木金土日"


def _config() -> dict | None:
    raw = CONFIG.get("examCountdown")
    if not isinstance(raw, dict) or raw.get("enabled") is False:
        return None
    return raw


def _exams_from_csv() -> list[tuple[str, str]]:
    if not SCHEDULE_CSV.is_file():
        return []
    out: list[tuple[str, str]] = []
    with SCHEDULE_CSV.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            d = (row.get("exam_date_iso") or "").strip()
            label = (row.get("round_label") or "").strip()
            if d and (label, d) not in out:
                out.append((label, d))
    return out


_MD_RE = re.compile(r"(?:(\d{4})/)?(\d{1,2})/(\d{1,2})")


def _parse_window(raw: str, exam_iso: str) -> tuple[str, str] | None:
    """「2027/1/22（金）～2/4（木）」→ ('2027-01-22', '2027-02-04')。年が無い日付は試験日から補う。"""
    hits = _MD_RE.findall(raw or "")
    if len(hits) < 2:
        return None
    exam = date.fromisoformat(exam_iso)
    out: list[str] = []
    year = None
    for y, m, d in hits[:2]:
        if y:
            year = int(y)
        elif year is None:
            year = exam.year if int(m) <= exam.month else exam.year - 1
        try:
            out.append(date(year, int(m), int(d)).isoformat())
        except ValueError:
            return None
    if not (out[0] <= out[1] <= exam_iso):
        return None
    return out[0], out[1]


def application_windows() -> dict[str, tuple[str, str]]:
    """試験日 → (一般申込の開始日, 締切日)。設定の applyFrom・applyTo を優先し、無い回は CSV から。"""
    out: dict[str, tuple[str, str]] = {}
    for e in (_config() or {}).get("exams") or []:
        if not isinstance(e, dict):
            continue
        d, s, en = (str(e.get(k) or "").strip() for k in ("date", "applyFrom", "applyTo"))
        if d and s and en:
            for v in (d, s, en):
                date.fromisoformat(v)
            if not (s <= en <= d):
                raise ValueError(f"examCountdown の申込期間が試験日と矛盾しています: {s}〜{en}（試験日 {d}）")
            out[d] = (s, en)
    if not SCHEDULE_CSV.is_file():
        return out
    with SCHEDULE_CSV.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            d = (row.get("exam_date_iso") or "").strip()
            if not d or d in out:
                continue
            try:
                w = _parse_window((row.get("application_general") or "").strip(), d)
            except ValueError:
                w = None
            if w:
                out[d] = w
    return out


def upcoming_exams(today: date | None = None) -> list[tuple[str, str]]:
    """ビルド日以降の (回の名前, YYYY-MM-DD) を日付順に。"""
    cfg = _config()
    if cfg is None:
        return []
    raw = cfg.get("exams")
    if isinstance(raw, list) and raw:
        exams = [
            (str(e.get("label") or "").strip(), str(e.get("date") or "").strip())
            for e in raw
            if isinstance(e, dict) and e.get("date")
        ]
    else:
        exams = _exams_from_csv()
    today_iso = (today or date.today()).isoformat()
    valid = []
    for label, d in exams:
        try:
            date.fromisoformat(d)
        except ValueError:
            raise ValueError(f"examCountdown の試験日が YYYY-MM-DD ではありません: {d!r}") from None
        if d >= today_iso:
            valid.append((label, d))
    return sorted(set(valid), key=lambda x: x[1])


def _date_ja(d_iso: str) -> str:
    d = date.fromisoformat(d_iso)
    return f"{d.year}年{d.month}月{d.day}日（{WEEKDAYS_JA[d.weekday()]}）"


def _date_short(d_iso: str) -> str:
    """スマホで1行に収めるための短い日付（年・曜日なし）。"""
    d = date.fromisoformat(d_iso)
    return f"{d.month}月{d.day}日"


def _date_md(d_iso: str) -> str:
    """リンク文言用の最短の日付（1/22）。"""
    d = date.fromisoformat(d_iso)
    return f"{d.month}/{d.day}"


# 閲覧日（日本時間）以降で最も近い試験日を選び、残り日数を書き込む。無ければ行を隠す。
_SCRIPT = (
    "<script>(function(){var el=document.currentScript.previousElementSibling;"
    "if(!el||!el.getAttribute('data-exam-countdown'))return;"
    "try{var xs=JSON.parse(el.getAttribute('data-exam-countdown'));"
    "var n=new Date(Date.now()+9*36e5),t=Date.UTC(n.getUTCFullYear(),n.getUTCMonth(),n.getUTCDate()),x=null,k;"
    "for(k=0;k<xs.length;k++){var p=xs[k].d.split('-'),e=Date.UTC(+p[0],p[1]-1,+p[2]);"
    "if(e>=t){x=xs[k];x.n=Math.round((e-t)/864e5);break;}}"
    "if(!x){el.hidden=true;return;}"
    "var w=el.querySelector('.exam-countdown-text');"
    "w.textContent='';"
    "if(x.n===0){w.appendChild(document.createTextNode('本日は'+x.l+'試験日です'));}"
    "else{w.appendChild(document.createTextNode(x.l+'試験（'+x.j+'）まで あと'));"
    "var b=document.createElement('strong');b.className='exam-countdown-days';b.textContent=x.n+'日';"
    "b.style.cssText='margin-left:3px;color:var(--accent)';"
    "w.appendChild(b);}"
    "var a=el.querySelector('.exam-countdown-link');"
    "if(a&&x.s&&x.e){var u=function(s){var q=s.split('-');return Date.UTC(+q[0],q[1]-1,+q[2]);};"
    "if(t<u(x.s)){a.textContent='申込'+x.sm+'〜 →';}"
    "else if(t<=u(x.e)){a.textContent='申込〜'+x.em+' →';}}"
    "}catch(_e){}})();</script>"
)


def schedule_article_rel() -> str | None:
    """日程記事（schedule）のサイト内パス（articles/…/index.html）。この種に無ければ None。"""
    from tools.guide_slugs import load_guide_slugs
    from tools.internal_links import resolve_published_guide_slug

    slug = resolve_published_guide_slug("schedule", {g["slug"]: g for g in load_guide_slugs()})
    return f"articles/{slug}/index.html" if slug else None


def countdown_html(schedule_href: str | None = None, *, margin: str = "8px 0 0") -> str:
    """残り日数の1行（<p>＋直後の <script>）。表示する試験日が無ければ空文字。"""
    exams = upcoming_exams()
    if not exams:
        return ""
    cfg = _config() or {}
    windows = application_windows()
    data = []
    for label, d in exams:
        item = {"l": label or "次回", "d": d, "j": _date_short(d)}
        w = windows.get(d)
        if w:
            item.update({"s": w[0], "e": w[1], "sm": _date_md(w[0]), "em": _date_md(w[1])})
        data.append(item)
    first_label, first_date = exams[0]
    static_text = f"次回試験 {first_label}{' ' if first_label else ''}{_date_ja(first_date)}"
    link = ""
    if schedule_href:
        link_text = str(cfg.get("linkText") or "日程・申込")
        link = (
            f' <a class="exam-countdown-link" href="{html.escape(schedule_href, quote=True)}" '
            f'style="margin-left:.5em;white-space:nowrap">{html.escape(link_text)} →</a>'
        )
    attr = html.escape(json.dumps(data, ensure_ascii=False, separators=(",", ":")), quote=True)
    return (
        f'<p class="exam-countdown" data-exam-countdown="{attr}" '
        f'style="margin:{margin};font-size:.85rem;line-height:1.6;color:var(--text2)">'
        f'<span class="exam-countdown-text">{html.escape(static_text)}</span>{link}</p>'
        + _SCRIPT
    )
