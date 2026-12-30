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


class DomainTests(unittest.TestCase):
    def test_source_host_strips_www_port_and_case(self):
        self.assertEqual(brief.source_host("HTTPS://WWW.Example.COM:8080/a?utm_source=x"), "example.com")
        self.assertEqual(brief.source_host("https://user@blog.naver.com/Post"), "blog.naver.com")
        self.assertEqual(brief.source_host("not a url"), "")
        self.assertEqual(brief.source_host(""), "")

    def test_normalize_domain(self):
        for raw in ("https://www.Tistory.com/post", "tistory.com.", ".tistory.com", "www.tistory.com"):
            self.assertEqual(brief.normalize_domain(raw), "tistory.com")

    def test_domain_matches_subdomains(self):
        self.assertTrue(brief.domain_matches("blog.naver.com", "naver.com"))
        self.assertTrue(brief.domain_matches("naver.com", "naver.com"))
        self.assertFalse(brief.domain_matches("notnaver.com", "naver.com"))
        self.assertFalse(brief.domain_matches("", "naver.com"))


class SelectSourcesTests(unittest.TestCase):
    def rows(self):
        return [
            {"url": "https://a.com/1", "title": "A1"},
            {"url": "https://a.com/2", "title": "A2"},
            {"url": "https://b.com/3", "title": "B1"},
            {"url": "https://b.com/4", "title": "B2"},
            {"url": "https://c.com/5", "title": "C1"},
        ]

    def test_default_keeps_order_and_numbers(self):
        kept = brief.select_sources(self.rows(), 10)
        self.assertEqual([k["number"] for k in kept], [1, 2, 3, 4, 5])
        self.assertEqual([k["url"] for k in kept], [r["url"] for r in self.rows()])

    def test_limit_renumbers(self):
        kept = brief.select_sources(self.rows(), 2)
        self.assertEqual([k["title"] for k in kept], ["A1", "A2"])
        self.assertEqual([k["number"] for k in kept], [1, 2])

    def test_max_per_domain(self):
        kept = brief.select_sources(self.rows(), 10, max_per_domain=1)
        self.assertEqual([k["title"] for k in kept], ["A1", "B1", "C1"])
        kept = brief.select_sources(self.rows(), 10, max_per_domain=2)
        self.assertEqual([k["title"] for k in kept], ["A1", "A2", "B1", "B2", "C1"])

    def test_max_per_domain_counts_each_host(self):
        rows = [
            {"url": "https://b.com/1", "title": "root"},
            {"url": "https://www.b.com/2", "title": "www"},
            {"url": "https://m.b.com/3", "title": "mobile"},
        ]
        kept = brief.select_sources(rows, 10, max_per_domain=1)
        self.assertEqual([k["title"] for k in kept], ["root", "mobile"])

    def test_exclude_domain_drops_subdomains(self):
        kept = brief.select_sources(self.rows(), 10, exclude_domains=["b.com", "https://www.a.com/"])
        self.assertEqual([k["title"] for k in kept], ["C1"])
        self.assertEqual(kept[0]["number"], 1)

    def test_does_not_mutate_input(self):
        rows = self.rows()
        brief.select_sources(rows, 2)
        self.assertNotIn("number", rows[0])


class ManifestDiffTests(unittest.TestCase):
    def previous(self):
        return {
            "topic": "이전 주제",
            "generated_at": "2026-12-29T03:00:00+09:00",
            "sources": [
                {"number": 1, "title": "A", "url": "https://a.com/1?utm_source=x"},
                {"number": 2, "title": "Gone", "url": "https://old.com/page"},
            ],
        }

    def test_added_removed_kept(self):
        current = [
            {"number": 1, "title": "A", "url": "https://a.com/1"},
            {"number": 2, "title": "New", "url": "https://new.com/x"},
        ]
        diff = brief.compare_manifests(self.previous(), current)
        self.assertEqual(diff["kept"], 1)
        self.assertEqual([x["url"] for x in diff["added"]], ["https://new.com/x"])
        self.assertEqual([x["url"] for x in diff["removed"]], ["https://old.com/page"])
        self.assertEqual(diff["baseline_topic"], "이전 주제")

    def test_validate_manifest_rejects_bad_shapes(self):
        for bad in (None, [], {}, {"sources": "x"}, {"sources": ["u"]},
                    {"sources": [{"url": ""}]}, {"sources": [{"url": "https://a.com", "title": 3}]}):
            with self.assertRaises(ValueError):
                brief.validate_manifest(bad)
        self.assertEqual(brief.validate_manifest({"sources": []})["sources"], [])

    def test_build_brief_renders_changes(self):
        sources = brief.merge_sources([{"url": "https://a.com/1", "title": "제목 A", "provider": "you.com"}])
        changes = {
            "baseline_file": "base.json",
            "baseline_generated_at": "2026-12-29T03:00:00+09:00",
            "added": [{"title": "새 글", "url": "https://a.com/1"}],
            "removed": [{"title": "", "url": "https://old.com/page"}],
            "kept": 0,
        }
        text = brief.build_brief("주제 X", sources, changes=changes,
                                 when=dt.datetime(2026, 12, 30, 9, 0, tzinfo=brief.KST))
        self.assertIn("## 이전 브리핑 대비 변경", text)
        self.assertIn("- 기준: `base.json` (2026-12-29T03:00:00+09:00)", text)
        self.assertIn("- 새 출처 1건 · 빠진 출처 1건 · 유지 0건", text)
        self.assertIn("### 새 출처", text)
        self.assertIn("- 새 글 — <https://a.com/1>", text)
        self.assertIn("- https://old.com/page — <https://old.com/page>", text)
        self.assertNotIn("이전 브리핑 대비 변경", brief.build_brief("주제 X", sources))


if __name__ == "__main__":
    unittest.main()
