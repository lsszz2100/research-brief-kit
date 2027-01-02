# research-brief-kit

[![GitHub stars](https://img.shields.io/github/stars/lsszz2100/research-brief-kit?style=social)](https://github.com/lsszz2100/research-brief-kit/stargazers)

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

| ファイル | 内容 |
|---|---|
| `<slug>.md` | Markdown ブリーフ |
| `<slug>.html` | HTML ブリーフ (`--html`) |
| `<slug>.json` | マニフェスト |
| `<slug>.mp3` | 音声 (`--audio`) |
| `<slug>.narration.txt` | 読み上げ原稿 (`--dry-run`) |

## 主なオプション

`--outdir` `--slug` `--provider both|youcom|nimble` `--count` `--limit` `--max-per-domain` `--exclude-domain` `--diff` `--extract` `--country` `--language` `--locale` `--freshness` `--audio` `--voice` `--dry-run` `--quiet`

| オプション | 内容 |
|---|---|
| `--html` | 単一ファイルの HTML レポートも保存 (`<slug>.html`) |

## 出典のフィルタと前回との比較

- `--max-per-domain N` — ホストごとに最大 N 件（`www.` は除いて数える。既定は 0 で上限なし）。
- `--exclude-domain LIST` — カンマ区切りの除外ドメイン。`example.com` は `blog.example.com` も除外し、貼り付けた URL や先頭の `www.` は正規化します。
- フィルタは `--extract` より先に動くので、残るページだけを抽出し、出典番号は `[1]` から振り直します。
- `--diff PREV.json` — 前回のマニフェスト（最大 5 MB）と比べて、新しく増えた出典・消えた出典をブリーフの `## 이전 브리핑 대비 변경` 節とマニフェストの `diff` オブジェクトに記録します。
- `--diff` ファイルがない・壊れている、または `--max-per-domain` が負のときは、ファイルを書く前に終了コード 2 で終わります。

## 単一ファイルの HTML レポート

```bash
python3 -m research_brief --topic "한국 AI 음성 서비스 시장 동향" --dry-run --html --extract 2 --outdir out --slug market
```

ブラウザーで `out/market.html` を開いて閲覧・印刷でき、ファイル単体で共有できます。開く際にスクリプトの実行や外部へのリクエストはありません。`<details>` を展開すると原文の抜粋を読めます。`--diff` を併用すると出典の変更点も表示されます。

## 環境変数

| 変数 | 使用先 | ヘッダー |
|---|---|---|
| `YOUCOM_API_KEY` | You.com Search | `X-API-Key` |
| `NIMBLE_API_KEY` | Nimble Search / Extract | `Authorization: Bearer` |
| `MURF_API_KEY` | Murf TTS | `api-key` |

キーは呼び出し時に環境変数から読み込み、ファイル・ログ・エラーメッセージには残しません。

## リポジトリ構成

```
research_brief/
  cli.py             CLI
  providers.py       You.com, Nimble, Murf
  brief.py           Markdown ブリーフ
  html_report.py     単一ファイルの HTML レンダラー
tests/               単体テスト 60 件 (unittest)
```

## テスト

```bash
python3 -m unittest discover -s tests -v
```

⭐ 出典のない主張を減らす助けになったら、リポジトリに [Star](https://github.com/lsszz2100/research-brief-kit/stargazers) をお願いします。Issue やアイデアも歓迎です。

## ライセンス

MIT © HumanAPI Lab (lsszz2100)
