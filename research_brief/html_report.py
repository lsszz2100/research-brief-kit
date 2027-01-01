"""Render a standalone, script-free Korean briefing."""

import datetime as dt
import html
import math
import re

from .brief import now_kst, tidy_markdown, source_host

MAX_SNIPPETS = 4
MAX_TITLE = 300
MAX_EXCERPT = 2200

_STYLE = """
:root { color-scheme: light; --bg:#f4f7fa; --ink:#182839; --card:white; --link:#07569e; --line:#bccbd8 }
body { max-width: 980px; margin:auto; padding:2rem; background:var(--bg); color:var(--ink);
       font:1rem/1.7 system-ui, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif; overflow-wrap:anywhere }
header, footer { border-block:1px solid var(--line); padding:1rem 0 }
nav { display:flex; flex-wrap:wrap; gap:1rem; padding:1rem 0 }
a { color:var(--link); text-underline-offset:.2em }
h1,h2,h3 { line-height:1.35 }
section { margin:2rem 0 }
.source { padding:1.3rem; margin:1rem 0; background:var(--card); border:1px solid var(--line);
          border-radius:14px; box-shadow:0 3px 12px #0001 }
h3 { margin:0 }
.badge { background:var(--link); color:var(--card); padding:.1em .5em; border-radius:1em }
blockquote { border-left:3px solid var(--link); margin:1rem 0; padding-left:1rem }
details { margin-top:1rem; padding-top:.7rem; border-top:1px solid var(--line) }
summary { cursor:pointer; color:var(--link) }
ol { list-style:none; padding:0 }
li { margin:.6rem 0 }
@media (prefers-color-scheme: dark) {
  :root { color-scheme:dark; --bg:#101720; --ink:#eef4fa; --card:#1c2938; --link:#91ceff; --line:#50677e }
}
@media (max-width: 640px) {
  body, .source { padding:1rem }
  h1 { font-size:1.6rem }
}
@media print {
  :root { color-scheme:light; --bg:white; --card:white; --ink:black; --link:black }
  body { padding:0 }
  nav { display:none }
  .source { box-shadow:none }
  h2,h3 { break-after:avoid }
  #summary a[target]::after, .source a[target]::after { content:" (" attr(href) ")"; font-size:.85em }
}
"""


def _text(value):
    return value if isinstance(value, str) else ""


def esc(value):
    return html.escape(_text(value), quote=True)


def _rows(value):
    return [row for row in value if isinstance(row, dict)] if isinstance(value, list) else []


def _count(value):
    if type(value) is not int:
        return "0"
    try:
        return esc(str(value))
    except ValueError:
        # Python limits decimal conversion of very large integers.
        return "0"


def _duration(seconds):
    if type(seconds) is int:
        return _count(seconds) + ".0"
    if type(seconds) is float and math.isfinite(seconds):
        return esc(f"{seconds:.1f}")
    return "0.0"


def safe_href(url) -> str:
    url = _text(url)
    if re.match(r"^https?://", url.strip(), re.I) and not re.search(r"[\x00-\x1f]", url):
        return url
    return ""


def anchor(url, label=None):
    href = safe_href(url)
    if not href:
        return f'<span class="url">{esc(url)}</span>'
    return (f'<a href="{esc(href)}" target="_blank" rel="noopener noreferrer">'
            f'{esc(label or url)}</a>')


def _metadata(row, url):
    providers = row.get("providers")
    if not isinstance(providers, list):
        providers = [row.get("provider")]
    names = ", ".join(p for p in providers if _text(p))
    fields = source_host(url), _text(row.get("page_age"))[:10], names
    return esc(" · ".join(filter(None, fields)))


def _source(n, row, raw):
    url = _text(row.get("url"))
    title = (_text(row.get("title")) or url or "제목 없음")[:MAX_TITLE]
    desc = _text(row.get("description"))
    snippets = row.get("snippets")
    quotes = [_text(s) for s in snippets[:MAX_SNIPPETS]] if isinstance(snippets, list) else []
    lead = desc or (quotes[0] if quotes else "")
    summary = f'<li>[{n}] <a href="#src-{n}">{esc(title)}</a>'
    if lead:
        summary += f" — {esc(lead)}"
    summary += f' {anchor(url, "원문")}</li>'

    heading = anchor(url, title) if safe_href(url) else esc(title)
    card = [
        f'<article class="source" id="src-{n}">',
        f'<h3><span class="badge">{n}</span> {heading}</h3>',
        f'<p class="meta">{_metadata(row, url)}</p>',
    ]
    if desc:
        card.append(f"<p>{esc(desc)}</p>")
    card.extend(f"<blockquote>{esc(q)}</blockquote>" for q in quotes if q)
    excerpt = tidy_markdown(_text(raw), limit=MAX_EXCERPT)
    if excerpt:
        card.append("<details><summary>원문 발췌 보기</summary>")
        card.extend(f"<p>{esc(p)}</p>" for p in excerpt.split("\n\n"))
        card.append("</details>")
    card.append("</article>")
    return summary, "\n".join(card)


def _changes(data):
    added, removed = _rows(data.get("added")), _rows(data.get("removed"))
    yield '<section id="changes"><h2>이전 브리핑 대비 변경</h2>'
    yield f'<p>기준 파일: {esc(data.get("baseline_file"))} · 시각: {esc(data.get("baseline_generated_at"))}</p>'
    yield f'<p>새 출처 {len(added)}건 · 빠진 출처 {len(removed)}건 · 유지 {_count(data.get("kept"))}건</p>'
    for label, entries in (("새 출처", added), ("빠진 출처", removed)):
        if entries:
            yield f"<h3>{label}</h3><ul>"
            for entry in entries:
                title = _text(entry.get("title"))[:MAX_TITLE]
                yield f'<li>{esc(title)} {anchor(entry.get("url"))}</li>'
            yield "</ul>"
    yield "</section>"


def render_html(topic, sources, extracts=None, audio=None, meta=None, when=None, changes=None) -> str:
    """Use display order for IDs, matching the CLI's final source selection."""
    sources = _rows(sources)
    extracts = extracts if isinstance(extracts, dict) else {}
    meta = meta if isinstance(meta, dict) else {}
    has_changes = isinstance(changes, dict) and bool(changes)
    has_audio = isinstance(audio, dict)
    when = when if isinstance(when, dt.datetime) else now_kst()
    if when.tzinfo:
        when = when.astimezone(dt.timezone(dt.timedelta(hours=9)))
    stamp = esc(when.strftime("%Y-%m-%d %H:%M KST"))
    topic = esc(topic)
    country = esc(meta.get("country", "KR"))
    language = esc(meta.get("language", "KO"))
    providers = esc(meta.get("providers", "You.com Search + Nimble Search/Extract"))
    out = [f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>{topic} — 리서치 브리핑</title>
<style>{_STYLE}</style>
</head>
<body>
<header>
<h1>{topic}</h1>
<p>생성: {stamp} · 출처 {len(sources)}건 · 수집: {providers} · 언어/지역: {language}/{country}</p>
<p>검색 결과의 설명과 원문 발췌를 모은 추출형 브리핑입니다.</p>
</header>
<nav>
<a href="#summary">요약</a> <a href="#sources">출처</a>"""]
    if has_changes:
        out.append('<a href="#changes">변경</a>')
    if has_audio:
        out.append('<a href="#audio">오디오</a>')
    out.append('<a href="#method">방법론</a></nav>')
    out.append('<section id="summary"><h2>핵심 요약</h2>')
    cards = []
    if sources:
        out.append("<ol>")
        for n, row in enumerate(sources, 1):
            summary, card = _source(n, row, extracts.get(n, extracts.get(str(n))))
            out.append(summary)
            cards.append(card)
        out.append("</ol>")
    else:
        out.append('<p class="empty">수집된 결과가 없습니다. 검색어를 바꾸거나 <code>--count</code>를 늘려 다시 실행하세요.</p>')
    out.append('</section><section id="sources"><h2>출처별 상세</h2>')
    out.extend(cards)
    out.append("</section>")
    if has_changes:
        out.extend(_changes(changes))
    if has_audio:
        out.append('<section id="audio"><h2>오디오 내레이션 (Murf TTS)</h2>')
        out.append(
            f'<p>음성: {esc(audio.get("voice_id"))} · 길이: {_duration(audio.get("seconds"))}초 · '
            f'파일: {esc(audio.get("path"))}</p></section>'
        )
    narration = "Murf Text-to-Speech API (한국어 보이스)" if has_audio else "없음"
    out.append(f"""<section id="method"><h2>방법론 · 데이터 출처</h2>
<ul>
<li>검색: You.com Web Search API (POST /v1/search, country={country}, language={language})</li>
<li>검색·발췌: Nimble Search/Extract v2 (max_results={_count(meta.get("count"))}, extract={_count(meta.get("extract"))}건)</li>
<li>내레이션: {narration}</li>
<li>수집 건수: You.com {_count(meta.get("youcom_count"))}건 · Nimble {_count(meta.get("nimble_count"))}건 → 중복 제거 후 {len(sources)}건</li>
<li>편집 원칙: 요약·인용은 모두 원문 발췌이며, 본문에 쓰인 수치·주장은 출처 번호로 추적 가능합니다.</li>
<li>면책: 검색 결과의 정확성·최신성은 원문 발행처에 따릅니다. 투자·계약 판단 전 원문을 직접 확인하세요.</li>
</ul></section>
<footer>Generated by research-brief-kit (MIT)</footer>
</body>
</html>""")
    return "\n".join(out)
