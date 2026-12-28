"""HTTP providers used by research-brief-kit.

Every provider reads its credential from an environment variable at call time
so that keys never live in source files, fixtures or logs:

    YOUCOM_API_KEY   You.com Web Search API  (X-API-Key header)
    NIMBLE_API_KEY   Nimble Search / Extract (Authorization: Bearer)
    MURF_API_KEY     Murf text-to-speech     (api-key header)

All requests are plain HTTPS JSON calls made with urllib from the standard
library. Error messages never include the credential value.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "research-brief-kit/0.1 (+https://github.com/lsszz2100/research-brief-kit)"
DEFAULT_TIMEOUT = 60

YOUCOM_SEARCH_URL = "https://ydc-index.io/v1/search"
NIMBLE_API_BASE = "https://api.nimbleway.com/v2"
MURF_TTS_URL = "https://api.murf.ai/v1/speech/generate"


class ProviderError(RuntimeError):
    """Raised when a provider is misconfigured or answers with an error."""


def _require_key(env_name: str) -> str:
    value = (os.environ.get(env_name) or "").strip()
    if not value:
        raise ProviderError(
            f"{env_name} is not set — export it before calling this provider "
            "(see README: Configuration)."
        )
    return value


def _post_json(
    url: str,
    payload: dict,
    headers: dict[str, str],
    timeout: int = DEFAULT_TIMEOUT,
) -> dict:
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
            **headers,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = exc.read()[:300].decode("utf-8", "replace")
        except Exception:  # pragma: no cover - best effort only
            pass
        raise ProviderError(f"POST {url} failed with HTTP {exc.code}: {detail}") from None
    except urllib.error.URLError as exc:
        raise ProviderError(f"POST {url} failed: {exc.reason}") from None
    except TimeoutError:
        raise ProviderError(f"POST {url} timed out after {timeout}s") from None
    try:
        parsed = json.loads(body)
    except ValueError:
        raise ProviderError(f"POST {url} returned a non-JSON response") from None
    if not isinstance(parsed, dict):
        raise ProviderError(f"POST {url} returned an unexpected JSON shape")
    return parsed


def _download(url: str, destination: str, timeout: int = DEFAULT_TIMEOUT) -> int:
    """Download *url* to *destination*; returns the number of bytes written."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            blob = response.read()
    except urllib.error.HTTPError as exc:
        raise ProviderError(f"GET {url.split('?')[0]} failed with HTTP {exc.code}") from None
    except urllib.error.URLError as exc:
        raise ProviderError(f"audio download failed: {exc.reason}") from None
    with open(destination, "wb") as handle:
        handle.write(blob)
    return len(blob)


# --------------------------------------------------------------------------
# You.com Web Search API
# --------------------------------------------------------------------------
def youcom_search(
    query: str,
    count: int = 5,
    country: str = "KR",
    language: str = "KO",
    freshness: str | None = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> list[dict]:
    """Search the web with You.com and return a normalized list of results.

    Each item: {"url", "title", "description", "snippets", "page_age"}.
    Docs: https://you.com/docs/api-reference/search/v1-search
    """
    key = _require_key("YOUCOM_API_KEY")
    payload: dict = {
        "query": query,
        "count": max(1, min(int(count), 50)),
        "country": country,
        "language": language,
    }
    if freshness:
        payload["freshness"] = freshness
    data = _post_json(
        YOUCOM_SEARCH_URL,
        payload,
        {"X-API-Key": key},
        timeout=timeout,
    )
    return parse_youcom(data)


def parse_youcom(data: dict) -> list[dict]:
    """Normalize a You.com Search API response into result dicts."""
    web = (data.get("results") or {}).get("web") or []
    results: list[dict] = []
    for item in web:
        if not isinstance(item, dict) or not item.get("url"):
            continue
        results.append(
            {
                "url": item.get("url", ""),
                "title": (item.get("title") or "").strip(),
                "description": (item.get("description") or "").strip(),
                "snippets": [s for s in (item.get("snippets") or []) if isinstance(s, str)],
                "page_age": item.get("page_age") or "",
                "provider": "you.com",
            }
        )
    return results


# --------------------------------------------------------------------------
# Nimble Search / Extract (v2)
# --------------------------------------------------------------------------
def nimble_search(
    query: str,
    max_results: int = 5,
    country: str = "KR",
    locale: str = "ko",
    focus: str | None = None,
    timeout: int = 120,
) -> list[dict]:
    """Search with Nimble Search v2.

    Each item: {"url", "title", "description", "page_age", "provider"}.
    """
    key = _require_key("NIMBLE_API_KEY")
    base = (os.environ.get("NIMBLE_API_BASE") or NIMBLE_API_BASE).rstrip("/")
    payload: dict = {
        "query": query,
        "max_results": max(1, min(int(max_results), 50)),
        "country": country,
        "locale": locale,
        "search_depth": "lite",
    }
    if focus:
        payload["focus"] = focus
    data = _post_json(
        f"{base}/search",
        payload,
        {"Authorization": f"Bearer {key}"},
        timeout=timeout,
    )
    return parse_nimble_search(data)


def parse_nimble_search(data: dict) -> list[dict]:
    """Normalize a Nimble Search v2 response into result dicts."""
    rows = data.get("results") or []
    results: list[dict] = []
    for item in rows:
        if not isinstance(item, dict) or not item.get("url"):
            continue
        metadata = item.get("metadata") or {}
        results.append(
            {
                "url": item.get("url", ""),
                "title": (item.get("title") or "").strip(),
                "description": (item.get("description") or "").strip(),
                "snippets": [],
                "page_age": str(
                    item.get("publish_date")
                    or item.get("date")
                    or metadata.get("publish_date")
                    or ""
                ),
                "provider": "nimble",
            }
        )
    return results


def nimble_extract(
    url: str,
    driver: str = "vx8",
    country: str = "KR",
    locale: str = "ko-KR",
    timeout: int = 150,
) -> str:
    """Extract a page as Markdown with Nimble Extract v2. Returns "" on failure."""
    key = _require_key("NIMBLE_API_KEY")
    base = (os.environ.get("NIMBLE_API_BASE") or NIMBLE_API_BASE).rstrip("/")
    payload = {
        "url": url,
        "driver": driver,
        "country": country,
        "locale": locale,
        "formats": ["markdown"],
    }
    data = _post_json(
        f"{base}/extract",
        payload,
        {"Authorization": f"Bearer {key}"},
        timeout=timeout,
    )
    body = data.get("data")
    if isinstance(body, dict):
        return str(body.get("markdown") or "")
    return ""


# --------------------------------------------------------------------------
# Murf text-to-speech
# --------------------------------------------------------------------------
def murf_synthesize(
    text: str,
    voice_id: str = "ko-KR-hwan",
    output_path: str | None = None,
    fmt: str = "MP3",
    timeout: int = 120,
) -> dict:
    """Generate speech with Murf and optionally download the audio file.

    Returns {"audio_url", "seconds", "bytes", "path"}.
    """
    key = _require_key("MURF_API_KEY")
    data = _post_json(
        MURF_TTS_URL,
        {"voiceId": voice_id, "text": text, "format": fmt, "sampleRate": 44100},
        {"api-key": key},
        timeout=timeout,
    )
    audio_url = data.get("audioFile")
    if not audio_url:
        raise ProviderError("Murf response did not contain an audioFile URL")
    written = 0
    if output_path:
        written = _download(audio_url, output_path)
    return {
        "audio_url": audio_url,
        "seconds": data.get("audioLengthInSeconds"),
        "bytes": written,
        "path": output_path or "",
        "voice_id": voice_id,
    }
