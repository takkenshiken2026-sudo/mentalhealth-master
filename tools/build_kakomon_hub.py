#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""I種・II種・III種をまとめた「過去問」案内ページ（q/kakomon/index.html）を生成する。

狙い（2026-12 SEO 施策）:
  「メンタルヘルスマネジメント検定 過去問」「メンタルヘルスマネジメント 過去問」など、
  コース（種）を指定しない過去問検索の受け皿。これまでは II種の過去問一覧（/q/）が
  6位前後に出ていたが、検索意図（どのコースか未定・過去問の入手方法を知りたい）と
  ずれていた。各コースの無料問題への入口・入手方法・コースの違い・使い方を1ページで答える。

  プライマリ種（II種・basePath なし）のビルドでのみ生成する。副種（/self・/master）の
  ビルドでは q/ ごと作り直されるため、ここでは何もしない。

数値の出典（2026-12-14 確認）:
  - 試験の概要・合格基準・受験料: https://www.mental-health.ne.jp/about/ ・ https://www.mental-health.ne.jp/guide/
  - 合格率: https://www.mental-health.ne.jp/data/ （直近12回＝第30〜41回の単純平均）
  - 過去問題集を発行していない旨: https://www.mental-health.ne.jp/text/
"""

from __future__ import annotations

import csv
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.build_past_question_pages import rel_href  # noqa: E402
from tools.html_footer import (  # noqa: E402
    ROBOTS_INDEX_FOLLOW,
    breadcrumb_html,
    shell_body_class,
    site_page_footer,
    site_page_header,
    site_page_wrap_close,
    site_page_wrap_open,
)
from tools.seo_editorial_chrome import seo_brand_asset_tags  # noqa: E402
from tools.seo_utils import hub_collection_jsonld  # noqa: E402
from tools.site_config import (  # noqa: E402
    base_path,
    brand_title_suffix,
    clean_origin,
    organization_ld,
    public_url,
    publisher_ref,
)

REL = Path("q/kakomon/index.html")
UPDATED = "2026-12-14"
OFFICIAL_ABOUT = "https://www.mental-health.ne.jp/about/"
OFFICIAL_GUIDE = "https://www.mental-health.ne.jp/guide/"
OFFICIAL_DATA = "https://www.mental-health.ne.jp/data/"
OFFICIAL_TEXT = "https://www.mental-health.ne.jp/text/"

COMPOSITION_NOTE = (
    "本サイトの「過去問」は、本試験の過去問の一部と、過去問の出題形式・出題範囲を再現した問題で構成しています。"
)

CSS = """
.kakomon-page .kk-body{max-width:820px}
.kakomon-page .kk-lead{font-size:1rem;line-height:1.85}
.kakomon-page .kk-note{margin:10px 0 18px;padding:12px 14px;border-radius:10px;background:var(--bg2);font-size:.9rem;line-height:1.7}
.kakomon-page .kk-cards{list-style:none;padding:0;margin:12px 0 22px;display:grid;gap:12px}
.kakomon-page .kk-cards a.kk-card{display:block;padding:16px 18px;border:1px solid var(--border);border-radius:12px;text-decoration:none;color:var(--text);background:var(--bg)}
.kakomon-page .kk-card-title{display:block;font-size:1.05rem;font-weight:700;color:var(--accent)}
.kakomon-page .kk-card-sub{display:block;font-size:.88rem;color:var(--text2);margin-top:4px;line-height:1.6}
.kakomon-page .kk-card-extra{font-size:.85rem;margin:6px 2px 0}
.kakomon-page table.kk-table{border-collapse:collapse;width:100%;font-size:.88rem;margin:10px 0 18px}
.kakomon-page table.kk-table th,.kakomon-page table.kk-table td{border:1px solid var(--border);padding:8px;vertical-align:top;line-height:1.6;text-align:left}
.kakomon-page table.kk-table thead th{background:var(--bg2)}
.kakomon-page .kk-table-wrap{overflow-x:auto}
.kakomon-page .kk-faq h3{font-size:1rem;margin:18px 0 6px}
.kakomon-page .kk-src{font-size:.85rem;color:var(--text2);line-height:1.7}
.kakomon-page .kk-body h2{font-size:1.25rem;line-height:1.45;margin:28px 0 10px;padding-bottom:6px;border-bottom:2px solid var(--accent)}
.kakomon-page .kk-body > ul,.kakomon-page .kk-body > ol{padding-left:1.4em;margin:8px 0 14px;line-height:1.8}
.kakomon-page .kk-body > ul{list-style:disc}
.kakomon-page .kk-body > ol{list-style:decimal}
.kakomon-page .kk-body > ul > li,.kakomon-page .kk-body > ol > li{margin:4px 0}
"""


def _count_rows(path: Path, *, skip_invalid: bool = True) -> int:
    if not path.is_file():
        return 0
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if skip_invalid:
        rows = [r for r in rows if str(r.get("is_invalidated") or "").strip().upper() != "TRUE"]
    return len(rows)


def _abs(path: str) -> str:
    return f"{clean_origin().rstrip('/')}/{path.lstrip('/')}"


def _faq() -> list[tuple[str, str]]:
    return [
        (
            "メンタルヘルス・マネジメント検定の公式の過去問は無料で公開されていますか？",
            "主催の大阪商工会議所は過去問題集を発行していません（公式サイトの公式テキストのページに明記）。"
            "公式サイトでは各回の選択問題の模範解答（正解番号）がPDF・画像で公開されています。"
            "本試験の問題を年度ごとにまとめて解きたい場合は、出版社から市販されている過去問題集を使います。",
        ),
        (
            "このサイトの過去問は本試験の問題ですか？",
            COMPOSITION_NOTE
            + "全問に正解と解説を付け、Web上で無料で解けるようにしています。",
        ),
        (
            "1種・2種・3種のどれから受ければよいですか？",
            "いずれのコースからも受験でき、下のコースを先に受ける必要はありません。"
            "一般社員が自分のセルフケアを学ぶならIII種（3種）、部下を持つ管理職はII種（2種）、"
            "人事労務担当や経営幹部はI種（1種）が対象です。II種とIII種は集合時刻が異なるため同じ日に併願できます。",
        ),
        (
            "過去問だけで合格できますか？",
            "出題は公式テキストの内容と、それを理解したうえでの応用力を問う形です。"
            "過去問で出題形式と頻出テーマをつかみ、公式テキストで用語と根拠を確認する組み合わせが確実です。"
            "合格基準はII種・III種とも100点満点中70点以上です。",
        ),
        (
            "過去問をPDFでダウンロードしたり印刷したりできますか？",
            "I種・II種・III種とも、印刷・PDF保存できるページを用意しています（ブラウザの印刷機能で「PDFとして保存」）。"
            "全問はWeb上で解説付きで解けます。",
        ),
    ]


def build_page() -> str:
    rel = REL
    up = "../../"
    n_line = _count_rows(ROOT / "data" / "past_questions.csv")
    n_self = _count_rows(ROOT / "grades" / "self" / "data" / "past_questions.csv")
    n_master = _count_rows(ROOT / "grades" / "master" / "data" / "past_questions.csv")

    title = (
        f"メンタルヘルス・マネジメント検定の過去問まとめ【1種{n_master}問・2種{n_line}問・3種{n_self}問／Web無料・解説付き】"
        f"｜{brand_title_suffix()}"
    )
    desc = (
        f"メンタルヘルス・マネジメント検定の過去問を、コース別（1種{n_master}問・2種{n_line}問・3種{n_self}問）にWeb無料・解説付きで解けます。"
        "公式は過去問題集を発行していないため、過去問の入手方法、1種・2種・3種の違い（対象・合格基準・合格率）、"
        "過去問の効果的な使い方もまとめました。"
    )
    canonical = public_url(rel.as_posix())

    e = html.escape
    q_line = e(rel_href(rel, "q/index.html"))
    print_line = e(rel_href(rel, "q/print/index.html"))
    q_self = e(_abs("self/q/index.html"))
    print_self = e(_abs("self/q/print/index.html"))
    print_master = e(_abs("master/q/print/index.html"))
    q_master = e(_abs("master/q/index.html"))

    def art(slug: str) -> str:
        return e(rel_href(rel, f"articles/{slug}/index.html"))

    cards = f"""
  <ul class="kk-cards">
    <li>
      <a class="kk-card" href="{q_line}">
        <span class="kk-card-title">II種（2種・ラインケアコース）の過去問 {n_line}問 →</span>
        <span class="kk-card-sub">管理職向け。3分野（基礎・役割／職場環境・配慮／相談・連携・復職）に分けて、全問に正解と解説付き。</span>
      </a>
      <p class="kk-card-extra"><a href="{print_line}">II種の過去問を印刷・PDF保存（分野別サンプル）</a></p>
    </li>
    <li>
      <a class="kk-card" href="{q_self}">
        <span class="kk-card-title">III種（3種・セルフケアコース）の過去問 {n_self}問 →</span>
        <span class="kk-card-sub">一般社員向け。3分野（基礎知識／セルフケア・気づき／対処・軽減・資源活用）に分けて、全問に正解と解説付き。</span>
      </a>
      <p class="kk-card-extra"><a href="{print_self}">III種の過去問を印刷・PDF保存（分野別サンプル）</a></p>
    </li>
    <li>
      <a class="kk-card" href="{q_master}">
        <span class="kk-card-title">I種（1種・マスターコース）の過去問 {n_master}問 →</span>
        <span class="kk-card-sub">人事労務担当・経営幹部向け。選択問題の過去問を解説付きで解けます（I種は論述問題もあります）。</span>
      </a>
      <p class="kk-card-extra"><a href="{print_master}">I種の過去問を印刷・PDF保存</a></p>
    </li>
  </ul>"""

    table = """
  <div class="kk-table-wrap">
  <table class="kk-table">
    <thead><tr><th scope="col"></th><th scope="col">I種（マスター）</th><th scope="col">II種（ラインケア）</th><th scope="col">III種（セルフケア）</th></tr></thead>
    <tbody>
      <tr><th scope="row">対象</th><td>人事労務管理スタッフ・経営幹部</td><td>管理監督者（管理職）</td><td>一般社員</td></tr>
      <tr><th scope="row">試験</th><td>選択問題2時間＋論述問題1時間</td><td>選択問題2時間</td><td>選択問題2時間</td></tr>
      <tr><th scope="row">合格基準</th><td>選択100点＋論述50点の合計105点以上（論述25点以上）</td><td>100点満点中70点以上</td><td>100点満点中70点以上</td></tr>
      <tr><th scope="row">受験料（税込）</th><td>11,550円</td><td>7,480円</td><td>5,280円</td></tr>
      <tr><th scope="row">実施</th><td>11月のみ</td><td>3月・11月</td><td>3月・11月</td></tr>
      <tr><th scope="row">合格率</th><td>約2割（第37回20.9％・第39回19.4％）</td><td>直近12回 46.4〜78.0％（平均約59.6％）</td><td>直近12回 58.8〜81.9％（平均約71.3％）</td></tr>
    </tbody>
  </table>
  </div>
  <p class="kk-src">直近12回は第30〜41回（2026年11月実施）。合格率は回によって大きく変わります（II種は第40回78.0％→第41回47.7％）。</p>"""

    faq = _faq()
    faq_html = "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq)
    faq_ld = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq
            ],
        },
        ensure_ascii=False,
    )
    collection_ld = hub_collection_jsonld(
        canonical=canonical,
        name=title,
        description=desc,
        breadcrumb=[("トップ", public_url("")), ("過去問まとめ（I種・II種・III種）", canonical)],
        organization=organization_ld(),
        publisher=publisher_ref(),
        date_modified=UPDATED,
    )
    crumb = breadcrumb_html(rel, [("トップ", "index.html"), ("過去問まとめ（I種・II種・III種）", None)])

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
{seo_brand_asset_tags(rel)}
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{e(canonical)}">
<meta name="twitter:card" content="summary_large_image">
{ROBOTS_INDEX_FOLLOW}
<link rel="canonical" href="{e(canonical)}">
<link rel="stylesheet" href="{up}site-pages.css">
<link rel="stylesheet" href="{up}site-theme.css">
<style>{CSS}</style>
{collection_ld}
<script type="application/ld+json">{faq_ld}</script>
</head>
<body class="{shell_body_class('kakomon-page')}">
{site_page_wrap_open()}
{site_page_header(rel, current="q")}
<main class="site-page-main kakomon-page">
  {crumb}
  <h1>メンタルヘルス・マネジメント検定の過去問（I種・II種・III種）</h1>
  <div class="kk-body site-prose">
  <p class="kk-lead">メンタルヘルス・マネジメント検定（メンタルヘルスマネジメント検定）の過去問は、このサイトでI種（1種）{n_master}問・II種（2種）{n_line}問・III種（3種）{n_self}問をWeb上で無料で解けます。全問に正解と解説が付いていて、スマホ・PCのブラウザからそのまま学習できます。</p>
  <p class="kk-note">{e(COMPOSITION_NOTE)}主催の大阪商工会議所は過去問題集を発行していません。</p>
  <p class="kk-src">更新日：{UPDATED}</p>

  <h2>コース別に過去問を解く（Web無料・解説付き）</h2>
  {cards}

  <h2>公式の過去問はある？過去問の入手方法</h2>
  <ul>
    <li><strong>主催者が発行する過去問題集はありません。</strong>主催の大阪商工会議所は「過去問題集は発行しておりません」と公式サイトで案内しています。</li>
    <li><strong>模範解答は公式サイトで公開。</strong>各回の選択問題の模範解答（正解番号）が、合格率などの試験結果と一緒にPDF・画像で公開されています（問題文はありません）。</li>
    <li><strong>市販の過去問題集。</strong>本試験の問題を年度ごとにまとめて解きたい場合は、出版社から出ている過去問題集を使います。</li>
    <li><strong>Webで無料で解くなら本サイト。</strong>I種・II種・III種の過去問を分野別に解け、間違えた問題だけを解き直すこともできます。</li>
  </ul>

  <h2>I種・II種・III種の違い</h2>
  <p>いずれのコースからも受験でき、下のコースから順に受ける必要はありません。II種とIII種は集合時刻（II種10:00・III種13:30）が異なるため、同じ日に併願できます。</p>
  {table}

  <h2>過去問の効果的な使い方</h2>
  <ol>
    <li>分野別に1周解き、正解・不正解より「なぜその選択肢か」を解説で確認する。</li>
    <li>間違えた問題だけを2周目で解き直し、根拠を公式テキストで確かめる。</li>
    <li>直前期は時間を計って本番と同じ2時間で解き、合格基準の70点に届くかを測る。</li>
    <li>点が伸びない分野は、一問一答で用語と数値をまとめて覚え直す。</li>
  </ol>
  <p>詳しくは<a href="{art('past-questions-by-field')}">II種の過去問の分野別の使い方</a>、<a href="{art('review-and-weak-points')}">復習と弱点の見直し方</a>、<a href="{art('pass-score')}">合格点（70点）の考え方</a>を参照してください。</p>

  <h2>PDF・印刷で解きたい場合</h2>
  <p>紙で解きたい場合は、<a href="{print_line}">II種の印刷・PDF保存ページ</a>・<a href="{print_self}">III種の印刷・PDF保存ページ</a>・<a href="{print_master}">I種の印刷・PDF保存ページ</a>から、分野ごとのサンプル（問題編と解答編）を印刷できます。ブラウザの印刷画面で「PDFとして保存」を選ぶとPDFファイルになります。</p>

  <h2>メンタルヘルス・マネジメント検定の過去問 よくある質問</h2>
  <div class="kk-faq">{faq_html}</div>

  <h2>出典</h2>
  <ul class="kk-src">
    <li><a href="{OFFICIAL_ABOUT}" rel="noopener">大阪商工会議所「検定試験について」</a>（対象・試験時間・配点・合格基準、2026年12月14日確認）</li>
    <li><a href="{OFFICIAL_GUIDE}" rel="noopener">大阪商工会議所「受験要項」</a>（受験料・集合時刻、2026年12月14日確認）</li>
    <li><a href="{OFFICIAL_DATA}" rel="noopener">大阪商工会議所「試験結果データ」</a>（合格率・模範解答、2026年12月14日確認）</li>
    <li><a href="{OFFICIAL_TEXT}" rel="noopener">大阪商工会議所「公式テキスト」</a>（過去問題集を発行していない旨、2026年12月14日確認）</li>
  </ul>
  </div>
</main>
{site_page_footer(rel, current="q")}
{site_page_wrap_close()}
</body>
</html>
"""


def main() -> int:
    out = ROOT / REL
    if base_path():
        # 副種（/self・/master）では作らない（全コース共通の案内はプライマリ種に1ページだけ）。
        if out.parent.is_dir():
            import shutil

            shutil.rmtree(out.parent)
        print("build_kakomon_hub: 副種のためスキップ")
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_page(), encoding="utf-8")
    print(f"build_kakomon_hub: {REL.as_posix()} を生成")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
