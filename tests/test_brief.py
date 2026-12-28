"""Unit tests for research_brief.brief (no network, no keys)."""

from __future__ import annotations

import datetime as dt
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from research_brief import brief  # noqa: E402

FIXTURES = pathlib.Path(__file__).resolve().parent.parent / "fixtures" / "dry_run"


class SlugTests(unittest.TestCase):
    def test_slug_is_date_plus_hash(self):
        when = dt.datetime(2026, 12, 29, 3, 0, tzinfo=brief.KST)
        slug = brief.slug_for("한국 AI 음성 시장", when)
        self.assertRegex(slug, r"^2026-12-29-[0-9a-f]{8}$")

    def test_slug_is_stable(self):
        when = dt.datetime(2026, 12, 29, tzinfo=brief.KST)
        self.assertEqual(
            brief.slug_for("같은 주제", when),
            brief.slug_for("같은 주제", when),
        )


class MergeTests(unittest.TestCase):
    def test_normalize_url(self):
        self.assertEqual(
            brief.normalize_url("HTTPS://Example.com/Path/?utm_source=x&idxno=101#top"),
            "https://example.com/Path?idxno=101",
        )

    def test_normalize_url_keeps_distinct_queries(self):
        a = brief.normalize_url("https://mstoday.co.kr/news/articleView.html?idxno=101591")
        b = brief.normalize_url("https://mstoday.co.kr/news/articleView.html?idxno=101730")
        self.assertNotEqual(a, b)

    def test_merge_dedupes_and_numbers(self):
        first = [{"url": "https://a.com/1/", "title": "A", "provider": "you.com", "snippets": ["s1"]}]
        second = [
            {"url": "https://a.com/1", "title": "A dup", "provider": "nimble", "snippets": []},
            {"url": "https://b.com/2", "title": "B", "provider": "nimble", "snippets": []},
        ]
        merged = brief.merge_sources(first, second)
        self.assertEqual([m["number"] for m in merged], [1, 2])
        self.assertEqual(merged[0]["title"], "A")
        self.assertEqual(merged[0]["providers"], ["nimble", "you.com"])

    def test_merge_skips_google_redirector(self):
        rows = [
            {"url": "https://www.google.com/goto?url=abc", "title": "redirect", "provider": "you.com"},
            {"url": "https://real.example/page", "title": "real", "provider": "you.com"},
        ]
        merged = brief.merge_sources(rows)
        self.assertEqual([m["url"] for m in merged], ["https://real.example/page"])
        self.assertTrue(brief.is_skippable_url("https://www.google.com/url?q=x"))


class TidyTests(unittest.TestCase):
    def test_removes_images_and_link_only_lines(self):
        raw = "![x](https://img)\n\n[only](https://link)\n\n* [전체](https://a)\n* [AI](https://b)\n* [Biz](https://c)\n\nActual text here."
        out = brief.tidy_markdown(raw)
        self.assertNotIn("![", out)
        self.assertNotIn("[only]", out)
        self.assertNotIn("[전체]", out)
        self.assertIn("Actual text here.", out)

    def test_truncates(self):
        raw = ("paragraph one\n\n" * 400)
        out = brief.tidy_markdown(raw, limit=500)
        self.assertLess(len(out), 700)


class RenderTests(unittest.TestCase):
    def test_build_brief_contains_sources_and_citations(self):
        sources = brief.merge_sources(
            [{"url": "https://a.com/1", "title": "제목 A", "description": "설명", "snippets": ["인용문"], "provider": "you.com"}],
            [{"url": "https://b.com/2", "title": "제목 B", "description": "설명 B", "provider": "nimble"}],
        )
        text = brief.build_brief(
            "주제 X",
            sources,
            extracts={1: "# 원문\n\n발췌 내용"},
            audio={"voice_id": "ko-KR-hwan", "seconds": 12.3, "path": "out.mp3"},
            meta={"providers": "You.com + Nimble", "country": "KR", "language": "KO", "count": 5, "extract": 1, "youcom_count": 1, "nimble_count": 1},
            when=dt.datetime(2026, 12, 29, 3, 0, tzinfo=brief.KST),
        )
        self.assertIn("# 주제 X — 리서치 브리핑", text)
        self.assertIn("2026-12-29 03:00 KST", text)
        self.assertIn("**[1] 제목 A**", text)
        self.assertIn("https://a.com/1", text)
        self.assertIn("발췌 내용", text)
        self.assertIn("주요 스니펫", text)
        self.assertIn("오디오 내레이션", text)
        self.assertIn("출처 목록", text)

    def test_narration_script(self):
        sources = [{"title": "첫 번째 기사"}, {"title": "두 번째 기사"}]
        script = brief.narration_script("한국 AI 음성 시장", sources)
        self.assertIn("휴먼에이피아이랩", script)
        self.assertIn("한국 AI 음성 시장", script)
        self.assertIn("첫 번째 기사", script)
        self.assertLessEqual(len(script), 480)


if __name__ == "__main__":
    unittest.main()
