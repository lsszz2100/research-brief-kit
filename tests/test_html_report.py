import datetime as dt
import io
import json
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from html.parser import HTMLParser

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from research_brief import cli
from research_brief.html_report import render_html, safe_href

URL = "https://www.example.com/a?x=1&y=2"
BAD = '<script>alert(1)</script><img src=x onerror=1>" onmouseover="x'


class Structure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.ids = []
        self.targets = []

    def handle_starttag(self, tag, attrs):
        if tag != "meta":
            self.stack.append(tag)
        fields = dict(attrs)
        if "id" in fields:
            self.ids.append(fields["id"])
        if fields.get("href", "").startswith("#"):
            self.targets.append(fields["href"][1:])

    def handle_endtag(self, tag):
        if self.stack.pop() != tag:
            raise AssertionError(tag)


class HtmlTests(unittest.TestCase):
    def test_document(self):
        when = dt.datetime(2026, 1, 1, 18, 10, tzinfo=dt.timezone.utc)
        doc = render_html("주제", [{}], when=when)
        self.assertTrue(doc.startswith('<!doctype html>\n<html lang="ko">'))
        self.assertTrue(doc.endswith("</html>"))
        for value in ('<meta charset="utf-8">', 'http-equiv="Content-Security-Policy"',
                      "default-src 'none'; style-src 'unsafe-inline'", "<h1>주제</h1>",
                      "2026-01-02 03:10 KST", "출처 1건"):
            self.assertIn(value, doc)

    def test_escape(self):
        row = dict(title=BAD, description=BAD, snippets=[BAD], provider=BAD, page_age=BAD, url=URL+BAD)
        doc = render_html(BAD, [row], {1: BAD}, dict(voice_id=BAD, path=BAD),
                          dict(providers=BAD, language=BAD, country=BAD),
                          changes=dict(baseline_file=BAD, baseline_generated_at=BAD, removed=[row]))
        for raw in ("<script", "<img", ' onmouseover="'):
            self.assertNotIn(raw, doc)
        self.assertIn("&lt;script&gt;", doc)

    def test_rejected_urls(self):
        for url in ("javascript:alert(1)", "data:text/html,x", "file:///etc/passwd",
                    "//evil.com", "relative", URL+"\tq", URL+"\x00", None):
            with self.subTest(url=url):
                self.assertEqual(safe_href(url), "")
                row = dict(url=url)
                doc = render_html("", [row], changes=dict(added=[row]))
                self.assertNotIn('target="_blank"', doc)
                self.assertIn('<span class="url">', doc)
                self.assertNotIn('href="javascript:', doc)

    def test_safe_link(self):
        self.assertEqual(safe_href(" HTTPS://example.com "), " HTTPS://example.com ")
        self.assertIn('href="https://www.example.com/a?x=1&amp;y=2" target="_blank" rel="noopener noreferrer"',
                      render_html("", [dict(url=URL)]))

    def test_offline(self):
        doc = render_html("", [dict(url=URL)])
        for token in ("<script", "<link", "<img", 'src="http', "@import", "url(http"):
            self.assertNotIn(token, doc.lower())
        for token in ("@media print", "prefers-color-scheme: dark", "max-width: 640px"):
            self.assertIn(token, doc)

    def test_card(self):
        row = dict(url=URL, title="첫째", providers=["A", "B"], page_age="2025-12-23T12",
                   snippets=["첫 문장", "둘", "셋", "넷", "다섯"])
        doc = render_html("", [row])
        self.assertIn('[1] <a href="#src-1">첫째</a> — 첫 문장', doc)
        self.assertIn('id="src-1"', doc)
        self.assertIn("example.com · 2025-12-23 · A, B", doc)
        self.assertEqual(doc.count("<blockquote>"), 4)
        self.assertNotIn("다섯", doc)

    def test_excerpt(self):
        for key in (1, "1"):
            doc = render_html("", [{}], {key: f"![image]({URL})\n[menu]({URL})\n<one>\n\ntwo"})
            self.assertIn("<details><summary>원문 발췌 보기</summary>\n<p>&lt;one&gt;</p>\n<p>two</p>", doc)
            self.assertNotIn("menu", doc)
            self.assertNotIn("image", doc)

    def test_empty_excerpt(self):
        self.assertNotIn("<details>", render_html("", [{}], {1: " ", 2: "unused"}))

    def test_large_input(self):
        doc = render_html("", [dict(title="가"*10000)], {1: "나"*10000})
        render_html("", [], audio=dict(seconds=10**5000), meta=dict(count=10**5000))
        self.assertNotIn("가"*301, doc)
        self.assertIn("… (excerpt truncated)", doc)

    def test_optional_sections(self):
        for changes in (None, {}):
            doc = render_html("", [], changes=changes)
            for name in ("audio", "changes"):
                self.assertNotIn(f'id="{name}"', doc)
                self.assertNotIn(f'href="#{name}"', doc)

    def test_changes(self):
        doc = render_html("", [], changes=dict(added=[dict(title="신규", url=URL)],
                          removed=[dict(title="삭제", url=URL)], kept=2, baseline_file="base.json"))
        for token in ("신규", "삭제", "base.json", "새 출처 1건 · 빠진 출처 1건 · 유지 2건"):
            self.assertIn(token, doc)

    def test_audio(self):
        doc = render_html("", [], audio=dict(voice_id="voice", seconds=3.5, path="clip.mp3"))
        self.assertIn("voice · 길이: 3.5초 · 파일: clip.mp3", doc)
        self.assertIn("0.0초", render_html("", [], audio=dict(seconds="bad")))

    def test_empty(self):
        for sources in ([], None, {}, [None, "bad"]):
            self.assertIn("수집된 결과가 없습니다.", render_html("", sources))

    def test_malformed(self):
        for topic in (None, 123):
            doc = render_html(topic, [None, {}, dict(snippets=None, providers=[None], url=1,
                              title=[], page_age=3, description={})], {1: 2}, meta=1)
            self.assertIn("<h1></h1>", doc)
            self.assertIn("출처 2건", doc)

    def test_numbering(self):
        rows = [dict(title=t, number=7) for t in "ab"] + [dict(title="c")]
        doc = render_html("", rows)
        for n, title in enumerate("abc", 1):
            self.assertIn(f'href="#src-{n}">{title}</a>', doc)
            self.assertEqual(doc.count(f'id="src-{n}"'), 1)

    def test_method(self):
        doc = render_html("", [{}], meta=dict(youcom_count=2, nimble_count=3))
        self.assertIn("You.com 2건 · Nimble 3건 → 중복 제거 후 1건", doc)
        self.assertIn("Generated by research-brief-kit (MIT)", doc)


class CliHtmlTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.path = self.root / "dry-run.html"

    def run_cli(self, *args, slug="dry-run"):
        output = io.StringIO()
        with redirect_stdout(output):
            code = cli.main(["--topic", "시장", "--dry-run", "--outdir", str(self.root), "--slug", slug, *args])
        self.assertEqual(code, 0)
        return output.getvalue()

    def manifest(self):
        return json.loads(self.path.with_suffix(".json").read_text(encoding="utf-8"))

    def test_quiet(self):
        output = self.run_cli("--html", "--extract", "2", "--quiet")
        md = self.path.with_suffix(".md")
        self.assertTrue(md.exists())
        self.assertEqual(output, f"{md}\n")
        self.assertEqual(self.manifest()["html"], self.path.name)
        doc = self.path.read_text(encoding="utf-8")
        self.assertTrue(doc.startswith("<!doctype html>"))
        self.assertEqual(doc.count("<details>"), 2)

    def test_verbose(self):
        self.assertIn(f"html         : {self.path}\nbrief        :", self.run_cli("--html"))

    def test_default(self):
        self.assertNotIn("html         :", self.run_cli())
        self.assertFalse(self.path.exists())
        self.assertNotIn("html", self.manifest())

    def test_diff_structure(self):
        self.run_cli(slug="base")
        self.run_cli("--html", "--diff", str(self.root / "base.json"), "--extract", "2", "--audio")
        parser = Structure()
        parser.feed(self.path.read_text(encoding="utf-8"))
        parser.close()
        self.assertFalse(parser.stack)
        self.assertIn("changes", parser.targets)
        self.assertIn("audio", parser.targets)
        self.assertCountEqual(parser.ids, parser.targets)

    def test_limit(self):
        self.run_cli("--html", "--limit", "2")
        self.assertEqual(self.path.read_text(encoding="utf-8").count("<article "), 2)

    def test_output_boundary(self):
        self.path.symlink_to(self.root / "other")
        for slug in ("../outside", "dry-run"):
            with redirect_stderr(io.StringIO()):
                self.assertEqual(cli.main(["--topic", "시장", "--dry-run", "--html", "--outdir",
                                           str(self.root), "--slug", slug]), 2)
        self.assertFalse((self.root / "other").exists())
