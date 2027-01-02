# research-brief-kit

[![GitHub stars](https://img.shields.io/github/stars/lsszz2100/research-brief-kit?style=social)](https://github.com/lsszz2100/research-brief-kit/stargazers)

**명령어 한 줄로 출처가 추적되는 한국어 시장조사 브리핑(Markdown)과 내레이션(MP3)을 만듭니다.**
LLM이 문장을 지어내지 않는 **추출형(extractive)** 브리핑이라, 모든 문장에 원문 출처 번호가 붙습니다.

Python 3.11 이상 **표준 라이브러리만** 사용하며 외부 패키지가 없습니다.

| 단계 | 서비스 | 엔드포인트 | 역할 |
|---|---|---|---|
| 검색 | **You.com Web Search API** | `POST /v1/search` | 제목·설명·스니펫이 포함된 웹 검색 결과 |
| 검색·발췌 | **Nimble Search / Extract v2** | `POST /v2/search`, `POST /v2/extract` | 두 번째 검색 인덱스 + 상위 페이지 본문을 Markdown으로 발췌 |
| 내레이션 | **Murf Text-to-Speech API** | `POST /v1/speech/generate` | 브리핑 도입부를 한국어 음성(MP3)으로 읽어 줌(선택) |

영문 문서: [README.md](README.md) · 日本語: [README.ja.md](README.ja.md) · 简体中文: [README.zh-CN.md](README.zh-CN.md)

---

## 빠른 시작

```bash
git clone https://github.com/lsszz2100/research-brief-kit.git
cd research-brief-kit

# 1) 키 없이 시험 실행 — 번들된 픽스처 사용, 네트워크 없음
python3 -m research_brief --topic "한국 AI 음성 서비스 시장 동향" --dry-run --extract 2 --outdir out --slug dry-run

# 2) 실제 실행 (아래 '환경 변수' 참고)
export YOUCOM_API_KEY=...      # You.com 플랫폼 → API keys
export NIMBLE_API_KEY=...      # Nimble → API keys
export MURF_API_KEY=...        # Murf → API keys
python3 -m research_brief \
  --topic "한국 AI 음성 솔루션 시장 동향과 오디오북·ARS 활용 사례" \
  --count 5 --extract 3 --audio --voice ko-KR-hwan \
  --outdir examples --slug 2026-12-29-ai-voice-market-kr
```

결과 파일(`--outdir`):

| 파일 | 내용 |
|---|---|
| `<slug>.md` | 핵심 요약 → 주요 스니펫 → 원문 발췌 → 출처 목록 → 오디오 정보 → 방법론 |
| `<slug>.html` | 단일 파일 HTML 브리핑 (`--html`) |
| `<slug>.json` | 매니페스트: 주제, 출처, 사용 서비스, 발췌 번호, 오디오 정보, 경고 |
| `<slug>.mp3` | 한국어 내레이션(`--audio` 사용 시) |
| `<slug>.narration.txt` | `--dry-run`에서 저장되는 내레이션 대본(오디오는 생성하지 않음) |

실제 실행 결과물은 [`examples/`](examples/)에 있습니다 — 출처 10건, 원문 발췌 2건, 22.8초 한국어 MP3.

## 명령줄 옵션

```
python3 -m research_brief --topic TEXT [옵션]
  --outdir DIR        출력 폴더 (기본: out)
  --slug SLUG         파일 이름 줄기 (기본: YYYY-MM-DD-주제 해시 8자)
  --provider both|youcom|nimble   사용할 검색 서비스 (기본: both)
  --count N           검색 서비스당 결과 수 (기본: 5, 최대 50)
  --limit N           브리핑에 남길 최대 출처 수 (기본: 10)
  --max-per-domain N  호스트당 최대 출처 수 (기본: 0, 제한 없음)
  --exclude-domain LIST   쉼표로 구분한 제외 도메인(하위 도메인 포함)
  --diff PREV.json    이전 매니페스트와 비교해 새·빠진 출처 표시
  --extract N         상위 N개 출처를 Nimble Extract로 본문 발췌
  --country KR        검색 국가 코드 (기본: KR)
  --language KO       You.com 결과 언어 (기본: KO)
  --locale ko         Nimble 로케일 (기본: ko)
  --freshness day|week|month|year   You.com 최신성 필터 (선택)
  --audio             Murf TTS 내레이션 MP3 추가
  --voice ko-KR-hwan  Murf 보이스 ID (ko-KR-hwan 남성, ko-KR-gyeong 여성)
  --dry-run           번들 픽스처 사용, 네트워크·키 불필요
  --html              자체 완결 HTML 브리핑도 저장 (<slug>.html)
  --quiet             브리핑 경로만 출력
  --version
```

종료 코드: `0` 성공, `2` 출력 파일을 쓰기 전 설정·서비스 오류.

## 환경 변수

키는 호출 시점에 환경 변수에서 읽으며 파일·로그·오류 메시지에 값이 남지 않습니다.

| 변수 | 사용처 | 보내는 헤더 |
|---|---|---|
| `YOUCOM_API_KEY` | `youcom_search` | `X-API-Key: <key>` → `https://ydc-index.io/v1/search` |
| `NIMBLE_API_KEY` | `nimble_search`, `nimble_extract` | `Authorization: Bearer <key>` → `https://api.nimbleway.com/v2/...` |
| `MURF_API_KEY` | `murf_synthesize` | `api-key: <key>` → `https://api.murf.ai/v1/speech/generate` |

선택: `NIMBLE_API_BASE`로 Nimble API 기본 주소를 바꿀 수 있습니다. 키가 없으면 변수 이름만 담은 `ProviderError`가 발생합니다.

## 출처 필터링과 이전 실행과의 비교

한 사이트가 결과를 독차지하는 경우가 많습니다. 두 옵션이 렌더링 전에 출처 목록을 다듬고, 세 번째 옵션이 오늘 브리핑을 이전 실행과 비교합니다.

```bash
# 호스트당 1건만, 이 도메인들(하위 도메인 포함)은 제외
python3 -m research_brief --topic "한국 AI 음성 시장" --max-per-domain 1 \
  --exclude-domain blog.naver.com,tistory.com --outdir out --slug today

# 이전 매니페스트 대비 새 출처·빠진 출처
python3 -m research_brief --topic "한국 AI 음성 시장" --diff out/yesterday.json --outdir out --slug today
```

- `--max-per-domain N`은 호스트마다 셉니다(`www.`는 제거 후). 기본값 `0`은 제한 없음입니다.
- `--exclude-domain`은 쉼표로 구분한 목록을 받습니다. `example.com`은 `blog.example.com`도 제외하고, 붙여 넣은 URL이나 앞의 `www.`는 정규화합니다.
- 필터는 `--extract`보다 먼저 돌아서 Nimble은 실제로 남는 페이지만 발췌하고, 남은 출처 번호는 `[1]`부터 다시 매깁니다.
- `--diff PREV.json`은 이전 실행이 쓴 매니페스트(최대 5 MB)를 읽습니다. 브리핑에는 새·빠진 출처를 적은 `## 이전 브리핑 대비 변경` 절이 추가되고, 매니페스트에는 `diff` 객체(`baseline_file`, `added`, `removed`, `kept`, `baseline_topic`, `baseline_generated_at`)가 붙습니다.
- `--diff` 파일이 없거나 형식이 틀렸거나 `--max-per-domain`이 음수이면 파일을 쓰기 전에 종료 코드 2로 끝납니다.

## 단일 파일 HTML 브리핑

```bash
python3 -m research_brief --topic "한국 AI 음성 서비스 시장 동향" --dry-run --html --extract 2 --outdir out --slug market
```

브라우저에서 `out/market.html`을 열어 읽거나 인쇄하고 파일 하나로 공유할 수 있습니다. 열 때 스크립트 실행이나 외부 요청이 없습니다. `<details>`를 펼치면 원문 발췌가 보이며, `--diff`를 함께 쓰면 출처 변경 내역도 표시됩니다.

## 동작 방식

```
주제 ──▶ You.com Search (count)
     └──▶ Nimble Search  (max_results)
                │
                ▼
      URL 정규화로 병합·중복 제거
      (추적 파라미터 제거, 의미 있는 쿼리 유지, 구글 리다이렉트 제외)
                │
      ┌─────────┴──────────┐
      ▼                    ▼
 Nimble Extract        Murf TTS
 상위 N개 페이지 →      내레이션 대본 →
 Markdown 발췌          MP3 (ko-KR-hwan)
      │                    │
      └─────────┬──────────┘
                ▼
   <slug>.md · <slug>.html · <slug>.json · <slug>.mp3
```

설계 원칙:

- **추출형만** — 제목·설명·스니펫·발췌만 인용하고 LLM이 문장을 다시 쓰지 않습니다.
- **모든 내용에 출처 번호** — 출처 목록에 URL·날짜·수집 서비스를 함께 표시합니다.
- **발췌 정리** — 내비게이션 링크·이미지·링크만 있는 줄을 지우고 문단 경계에서 자릅니다.
- **부분 실패 허용** — 한 서비스가 실패해도 나머지로 브리핑을 만들고 `warnings`에 남깁니다.
- **무의존성** — `urllib`, `json`, `argparse`, `hashlib`, `unittest`만 사용. CI는 Python 3.11·3.12에서 실행.

## 저장소 구조

```
research_brief/
  __main__.py        python -m research_brief 진입점
  cli.py             인자 파싱·실행 흐름
  providers.py       You.com / Nimble / Murf HTTP 클라이언트 (표준 urllib)
  brief.py           URL 정규화·병합·발췌 정리·Markdown 렌더러
  html_report.py     단일 파일 HTML 렌더러
fixtures/dry_run/    --dry-run과 테스트용 합성 응답
tests/               단위 테스트 60개 (unittest), 네트워크 없음
examples/            실제 실행 결과: 브리핑·매니페스트·MP3
.github/workflows/   CI: Python 3.11 / 3.12 단위 테스트 (contents: read)
```

## 테스트

```bash
python3 -m unittest discover -s tests -v
```

URL 정규화, 중복 제거, 리다이렉트 필터, 발췌 정리, Markdown 렌더링, 도메인 필터와 호스트당 상한, 매니페스트 차이 비교, 서비스 요청 형식(헤더·본문), 키 누락 오류, `--dry-run` 전체 흐름을 검증합니다.

## 확장

서비스 계층은 작은 함수 3개로 되어 있어, `providers.py`에 함수 하나를 추가하고 `cli.py`에서 부르면 새 서비스를 붙일 수 있습니다.

예정 어댑터(인터페이스만 예약):

- **문서 파싱** — PDF·계약서를 발췌 단계에 넣어 웹 출처와 함께 인용
- **저장** — 매니페스트를 Postgres(예: Neon)에 보관해 검색 가능한 브리핑 아카이브 구축
- **스케줄러** — 같은 주제를 매일 돌려 출처 목록의 신규·삭제를 비교

## 준수 사항

- 각 서비스의 이용약관과 호출 한도를 지켜 주세요.
- API 키를 커밋하지 마세요. 저장소에는 `--dry-run`용 픽스처만 들어 있습니다.
- AI 합성 음성은 필요한 곳에 AI 생성임을 표시하고, 목소리 사용 권한을 따라야 합니다.
- 브리핑의 면책 문구대로 수치·주장의 정확성과 최신성은 원문 발행처에 따르므로, 투자·계약 판단 전 원문을 직접 확인하세요.

⭐ 근거 없는 주장을 줄이는 데 도움이 되었다면 저장소에 [Star](https://github.com/lsszz2100/research-brief-kit/stargazers)를 눌러 주세요. 이슈와 아이디어는 언제나 환영합니다.

## 라이선스

MIT © HumanAPI Lab (lsszz2100). [LICENSE](LICENSE) 참고.
