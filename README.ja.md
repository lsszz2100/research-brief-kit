# research-brief-kit

**コマンド1行で、出典を追跡できる韓国語の市場調査ブリーフ（Markdown＋任意でMP3ナレーション）を作成します。**
LLMが文章を作り直さない**抽出型（extractive）**のブリーフなので、すべての記述に出典番号が付きます。

Python 3.11以上の標準ライブラリのみで動作し、外部パッケージは不要です。

| ステップ | サービス | エンドポイント | 役割 |
|---|---|---|---|
| 検索 | **You.com Web Search API** | `POST /v1/search` | タイトル・説明・スニペット付きのWeb検索結果 |
| 検索・抽出 | **Nimble Search / Extract v2** | `POST /v2/search`, `POST /v2/extract` | 2つ目の検索インデックスと上位ページの本文をMarkdownで取得 |
| ナレーション | **Murf Text-to-Speech API** | `POST /v1/speech/generate` | ブリーフ冒頭の韓国語音声（MP3、任意） |

English: [README.md](README.md) · 한국어: [README.ko.md](README.ko.md) · 简体中文: [README.zh-CN.md](README.zh-CN.md)

## クイックスタート

```bash
git clone https://github.com/lsszz2100/research-brief-kit.git
cd research-brief-kit

# キー不要のドライラン（同梱フィクスチャ使用・ネットワークなし）
python3 -m research_brief --topic "한국 AI 음성 서비스 시장 동향" --dry-run --extract 2 --outdir out --slug dry-run

# 実実行
export YOUCOM_API_KEY=...
export NIMBLE_API_KEY=...
export MURF_API_KEY=...
python3 -m research_brief --topic "한국 AI 음성 솔루션 시장 동향과 오디오북·ARS 활용 사례" \
  --count 5 --extract 3 --audio --voice ko-KR-hwan --outdir examples --slug 2026-12-29-ai-voice-market-kr
```

出力: `<slug>.md`（ブリーフ）、`<slug>.json`（マニフェスト）、`<slug>.mp3`（`--audio`使用時）。

## 主なオプション

`--outdir` `--slug` `--provider both|youcom|nimble` `--count` `--limit` `--extract` `--country` `--language` `--locale` `--freshness` `--audio` `--voice` `--dry-run` `--quiet`

## 環境変数

| 変数 | 使用先 | ヘッダー |
|---|---|---|
| `YOUCOM_API_KEY` | You.com Search | `X-API-Key` |
| `NIMBLE_API_KEY` | Nimble Search / Extract | `Authorization: Bearer` |
| `MURF_API_KEY` | Murf TTS | `api-key` |

キーは呼び出し時に環境変数から読み込み、ファイル・ログ・エラーメッセージには残しません。

## テスト

```bash
python3 -m unittest discover -s tests -v
```

## ライセンス

MIT © HumanAPI Lab (lsszz2100)
