"""Unit tests for research_brief.providers and the CLI dry-run."""

from __future__ import annotations

import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from research_brief import cli, providers  # noqa: E402

FIXTURES = pathlib.Path(__file__).resolve().parent.parent / "fixtures" / "dry_run"


class ParseTests(unittest.TestCase):
    def test_parse_youcom(self):
        data = json.loads((FIXTURES / "youcom_search.json").read_text(encoding="utf-8"))
        results = providers.parse_youcom(data)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["provider"], "you.com")
        self.assertEqual(results[0]["snippets"][0][:5], "한국어 음")

    def test_parse_nimble(self):
        data = json.loads((FIXTURES / "nimble_search.json").read_text(encoding="utf-8"))
        results = providers.parse_nimble_search(data)
        self.assertEqual(len(results), 3)
        self.assertEqual(results[1]["provider"], "nimble")


class MissingKeyTests(unittest.TestCase):
    def test_missing_keys_raise_provider_error(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(providers.ProviderError):
                providers.youcom_search("x")
            with self.assertRaises(providers.ProviderError):
                providers.nimble_search("x")
            with self.assertRaises(providers.ProviderError):
                providers.murf_synthesize("x")


class RequestTests(unittest.TestCase):
    def test_youcom_search_sends_api_key_header(self):
        captured = {}

        def fake_post(url, payload, headers, timeout=60):
            captured.update(url=url, payload=payload, headers=headers)
            return json.loads((FIXTURES / "youcom_search.json").read_text(encoding="utf-8"))

        with mock.patch.dict(os.environ, {"YOUCOM_API_KEY": "test-key"}), mock.patch.object(
            providers, "_post_json", side_effect=fake_post
        ):
            rows = providers.youcom_search("주제", count=3, country="KR", language="KO")
        self.assertEqual(len(rows), 2)
        self.assertEqual(captured["headers"]["X-API-Key"], "test-key")
        self.assertEqual(captured["payload"]["count"], 3)
        self.assertEqual(captured["url"], providers.YOUCOM_SEARCH_URL)

    def test_nimble_search_sends_bearer(self):
        captured = {}

        def fake_post(url, payload, headers, timeout=60):
            captured.update(url=url, payload=payload, headers=headers)
            return json.loads((FIXTURES / "nimble_search.json").read_text(encoding="utf-8"))

        with mock.patch.dict(os.environ, {"NIMBLE_API_KEY": "n-key"}), mock.patch.object(
            providers, "_post_json", side_effect=fake_post
        ):
            rows = providers.nimble_search("주제", max_results=4)
        self.assertEqual(len(rows), 3)
        self.assertEqual(captured["headers"]["Authorization"], "Bearer n-key")
        self.assertTrue(captured["url"].endswith("/search"))
        self.assertEqual(captured["payload"]["max_results"], 4)

    def test_nimble_extract_returns_markdown(self):
        fixture = json.loads((FIXTURES / "nimble_extract_1.json").read_text(encoding="utf-8"))
        with mock.patch.dict(os.environ, {"NIMBLE_API_KEY": "n-key"}), mock.patch.object(
            providers, "_post_json", return_value=fixture
        ):
            markdown = providers.nimble_extract("https://example.com/korea-voice-ai-market-2026")
        self.assertIn("# 한국 AI 음성 서비스 시장 2026", markdown)

    def test_murf_synthesize_downloads_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = pathlib.Path(tmp) / "sample.mp3"
            with mock.patch.dict(os.environ, {"MURF_API_KEY": "m-key"}), mock.patch.object(
                providers, "_post_json", return_value={"audioFile": "https://cdn.example/a.mp3", "audioLengthInSeconds": 7.5}
            ), mock.patch.object(providers, "_download", side_effect=lambda url, path: pathlib.Path(path).write_bytes(b"ID3") or 3):
                info = providers.murf_synthesize("안녕하세요", output_path=str(dest))
            self.assertEqual(info["seconds"], 7.5)
            self.assertEqual(info["bytes"], 3)
            self.assertTrue(dest.exists())

    def test_murf_requires_audio_url(self):
        with mock.patch.dict(os.environ, {"MURF_API_KEY": "m-key"}), mock.patch.object(
            providers, "_post_json", return_value={}
        ):
            with self.assertRaises(providers.ProviderError):
                providers.murf_synthesize("x")


class CliDryRunTests(unittest.TestCase):
    def test_dry_run_writes_brief_manifest_and_narration(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = cli.main(
                [
                    "--topic",
                    "한국 AI 음성 서비스 시장 동향",
                    "--dry-run",
                    "--extract",
                    "2",
                    "--outdir",
                    tmp,
                    "--slug",
                    "dry-run",
                    "--quiet",
                ]
            )
            self.assertEqual(code, 0)
            md = (pathlib.Path(tmp) / "dry-run.md").read_text(encoding="utf-8")
            manifest = json.loads((pathlib.Path(tmp) / "dry-run.json").read_text(encoding="utf-8"))
            self.assertIn("리서치 브리핑", md)
            self.assertEqual(manifest["source_count"], 4)  # 2 you.com + 3 nimble - 1 duplicate
            self.assertEqual(manifest["extracted"], [1, 2])
            self.assertTrue((pathlib.Path(tmp) / "dry-run.narration.txt").exists())


if __name__ == "__main__":
    unittest.main()
