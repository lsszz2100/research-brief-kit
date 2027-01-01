"""Command-line entry point for research-brief-kit."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

from . import __version__
from .brief import (
    build_brief,
    compare_manifests,
    merge_sources,
    narration_script,
    now_kst,
    select_sources,
    slug_for,
    validate_manifest,
)
from .providers import (
    ProviderError,
    murf_synthesize,
    nimble_extract,
    nimble_search,
    parse_nimble_search,
    parse_youcom,
    youcom_search,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_FIXTURES = REPO_ROOT / "fixtures" / "dry_run"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="research_brief",
        description=(
            "Build a sourced Korean market research brief (Markdown + optional MP3) "
            "from You.com Search, Nimble Search/Extract and Murf TTS."
        ),
    )
    parser.add_argument("--topic", required=True, help="Research question or topic (Korean or English).")
    parser.add_argument("--outdir", default="out", help="Output directory (default: out).")
    parser.add_argument("--slug", default="", help="Output file stem (default: date + topic hash).")
    parser.add_argument("--provider", choices=["both", "youcom", "nimble"], default="both")
    parser.add_argument("--count", type=int, default=5, help="Results per search provider (default: 5).")
    parser.add_argument("--limit", type=int, default=10, help="Max sources kept in the brief (default: 10).")
    parser.add_argument(
        "--max-per-domain",
        type=int,
        default=0,
        metavar="N",
        help="Keep at most N sources per host so one site cannot fill the brief (default: 0, no cap).",
    )
    parser.add_argument(
        "--exclude-domain",
        default="",
        metavar="LIST",
        help="Comma-separated domains to drop, with their subdomains (e.g. blog.naver.com,tistory.com).",
    )
    parser.add_argument(
        "--diff",
        default="",
        metavar="PREV.json",
        help="Compare with a previous manifest and add the added/removed sources to the brief.",
    )
    parser.add_argument("--extract", type=int, default=0, help="Extract full text for the top N sources with Nimble.")
    parser.add_argument("--country", default="KR", help="Search country code (default: KR).")
    parser.add_argument("--language", default="KO", help="You.com result language (default: KO).")
    parser.add_argument("--locale", default="ko", help="Nimble locale (default: ko).")
    parser.add_argument("--freshness", default="", help="You.com freshness: day/week/month/year or empty.")
    parser.add_argument("--audio", action="store_true", help="Add Murf TTS narration MP3.")
    parser.add_argument("--voice", default="ko-KR-hwan", help="Murf voice id (default: ko-KR-hwan).")
    parser.add_argument("--dry-run", action="store_true", help="Use bundled fixtures; no network, no keys.")
    parser.add_argument("--fixtures", default=str(DEFAULT_FIXTURES), help="Fixture directory for --dry-run.")
    parser.add_argument("--html", action="store_true", help="Also write a self-contained HTML report (<slug>.html).")
    parser.add_argument("--quiet", action="store_true", help="Only print the output paths.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _split_domains(raw: str) -> list[str]:
    return [part.strip() for part in (raw or "").split(",") if part.strip()]


def _load_previous_manifest(path_text: str) -> dict:
    path = pathlib.Path(path_text)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ProviderError(f"cannot read --diff manifest {path}: {exc.strerror or exc}") from exc
    if len(raw) > 5 * 1024 * 1024:
        raise ProviderError(f"--diff manifest is larger than 5 MB: {path}")
    try:
        data = json.loads(raw.decode("utf-8"))
        validate_manifest(data)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProviderError(f"--diff manifest is not valid UTF-8 JSON: {path}") from exc
    except ValueError as exc:
        raise ProviderError(f"--diff {exc}: {path}") from exc
    return data


def _load_fixture(fixtures: pathlib.Path, name: str) -> dict:
    path = fixtures / name
    if not path.exists():
        raise ProviderError(f"fixture not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _dry_run_inputs(fixtures: pathlib.Path, extract_count: int) -> tuple[list[dict], list[dict], dict[int, str]]:
    youcom = parse_youcom(_load_fixture(fixtures, "youcom_search.json"))
    nimble = parse_nimble_search(_load_fixture(fixtures, "nimble_search.json"))
    extracts: dict[int, str] = {}
    for index in range(1, max(0, extract_count) + 1):
        path = fixtures / f"nimble_extract_{index}.json"
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            body = data.get("data") if isinstance(data, dict) else None
            if isinstance(body, dict) and body.get("markdown"):
                extracts[index] = body["markdown"]
    return youcom, nimble, extracts


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.max_per_domain < 0:
        print("error: --max-per-domain must be 0 or more (0 = no cap).", file=sys.stderr)
        return 2
    previous: dict | None = None
    if args.diff:
        try:
            previous = _load_previous_manifest(args.diff)
        except ProviderError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    when = now_kst()
    slug = args.slug or slug_for(args.topic, when)
    outdir = pathlib.Path(args.outdir)
    if args.html:
        html_path = outdir / f"{slug}.html"
        if html_path.name != f"{slug}.html" or html_path.is_symlink():
            print("error: --html requires a plain file stem and a non-symlink destination.", file=sys.stderr)
            return 2
    outdir.mkdir(parents=True, exist_ok=True)
    excluded = _split_domains(args.exclude_domain)

    warnings: list[str] = []
    youcom: list[dict] = []
    nimble: list[dict] = []

    try:
        if args.dry_run:
            youcom, nimble, extracts = _dry_run_inputs(pathlib.Path(args.fixtures), args.extract)
        else:
            if args.provider in ("both", "youcom"):
                try:
                    youcom = youcom_search(
                        args.topic,
                        count=args.count,
                        country=args.country,
                        language=args.language,
                        freshness=args.freshness or None,
                    )
                except ProviderError as exc:
                    warnings.append(f"You.com: {exc}")
            if args.provider in ("both", "nimble"):
                try:
                    nimble = nimble_search(
                        args.topic,
                        max_results=args.count,
                        country=args.country,
                        locale=args.locale,
                    )
                except ProviderError as exc:
                    warnings.append(f"Nimble search: {exc}")
            extracts = {}
            chosen = select_sources(
                merge_sources(youcom, nimble),
                max(1, args.limit),
                max_per_domain=args.max_per_domain,
                exclude_domains=excluded,
            )
            for item in chosen[: args.extract]:
                try:
                    markdown = nimble_extract(item["url"], country=args.country, locale=args.locale)
                except ProviderError as exc:
                    warnings.append(f"Nimble extract [{item['number']}]: {exc}")
                    continue
                if markdown:
                    extracts[item["number"]] = markdown
    except ProviderError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    sources = select_sources(
        merge_sources(youcom, nimble),
        max(1, args.limit),
        max_per_domain=args.max_per_domain,
        exclude_domains=excluded,
    )

    diff: dict | None = None
    if previous is not None:
        diff = compare_manifests(previous, sources)
        diff["baseline_file"] = pathlib.Path(args.diff).name

    audio: dict | None = None
    script = ""
    if sources and (args.audio or args.dry_run):
        script = narration_script(args.topic, sources)
        audio_path = outdir / f"{slug}.mp3"
        if args.dry_run:
            (outdir / f"{slug}.narration.txt").write_text(script, encoding="utf-8")
            audio = {"voice_id": args.voice, "seconds": 0.0, "path": f"{slug}.narration.txt", "bytes": 0}
        else:
            try:
                audio = murf_synthesize(script, voice_id=args.voice, output_path=str(audio_path))
                audio["path"] = audio_path.name
            except ProviderError as exc:
                warnings.append(f"Murf: {exc}")

    meta = {
        "providers": "You.com Search + Nimble Search/Extract",
        "country": args.country,
        "language": args.language,
        "count": args.count,
        "extract": args.extract,
        "youcom_count": len(youcom),
        "nimble_count": len(nimble),
    }
    brief = build_brief(args.topic, sources, extracts=extracts, audio=audio, meta=meta, when=when, changes=diff)
    brief_path = outdir / f"{slug}.md"
    brief_path.write_text(brief, encoding="utf-8")
    if args.html:
        from .html_report import render_html

        report = render_html(args.topic, sources, extracts=extracts, audio=audio, meta=meta, when=when, changes=diff)
        html_path.write_text(report, encoding="utf-8")

    audio_public = (
        {k: v for k, v in audio.items() if k != "audio_url"} if audio else None
    )
    manifest = {
        "version": __version__,
        "generated_at": when.isoformat(),
        "topic": args.topic,
        "slug": slug,
        "country": args.country,
        "language": args.language,
        "providers_used": sorted(
            {p for s in sources for p in s.get("providers", []) if p}
        ),
        "source_count": len(sources),
        "youcom_count": len(youcom),
        "nimble_count": len(nimble),
        "extracted": sorted(extracts),
        "audio": audio_public,
        "narration": script,
        "warnings": warnings,
        "sources": [
            {"number": s["number"], "title": s.get("title", ""), "url": s["url"], "page_age": s.get("page_age", "")}
            for s in sources
        ],
    }
    if diff is not None:
        manifest["diff"] = diff
    if args.html:
        manifest["html"] = f"{slug}.html"
    manifest_path = outdir / f"{slug}.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if not args.quiet:
        print(f"topic        : {args.topic}")
        print(f"sources      : {len(sources)} (you.com {len(youcom)}, nimble {len(nimble)})")
        print(f"extracted    : {len(extracts)}")
        print(f"audio        : {audio['path'] if audio else '-'}")
        if diff is not None:
            print(f"diff         : +{len(diff['added'])} -{len(diff['removed'])} vs {diff['baseline_file']}")
        if args.html:
            print(f"html         : {html_path}")
        print(f"brief        : {brief_path}")
        print(f"manifest     : {manifest_path}")
        for warning in warnings:
            print(f"warning      : {warning}")
    else:
        print(brief_path)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
