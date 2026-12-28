# research-brief-kit

**一条命令生成有出处的韩语市场调研简报（Markdown，可选 MP3 语音播报）。**
简报为**抽取式（extractive）**：每句话都来自搜索结果或页面摘录，并标注来源编号，不经过大模型改写。

仅使用 Python 3.11+ 标准库，无第三方依赖。

| 步骤 | 服务 | 接口 | 作用 |
|---|---|---|---|
| 搜索 | **You.com Web Search API** | `POST /v1/search` | 返回标题、描述与相关片段 |
| 搜索与抽取 | **Nimble Search / Extract v2** | `POST /v2/search`, `POST /v2/extract` | 第二个索引，并将前几条页面正文转为 Markdown |
| 语音 | **Murf Text-to-Speech API** | `POST /v1/speech/generate` | 生成简报开头的韩语语音（可选 MP3） |

English: [README.md](README.md) · 한국어: [README.ko.md](README.ko.md) · 日本語: [README.ja.md](README.ja.md)

## 快速开始

```bash
git clone https://github.com/lsszz2100/research-brief-kit.git
cd research-brief-kit

# 无需密钥的演练（使用内置测试数据，不联网）
python3 -m research_brief --topic "한국 AI 음성 서비스 시장 동향" --dry-run --extract 2 --outdir out --slug dry-run

# 实际运行
export YOUCOM_API_KEY=...
export NIMBLE_API_KEY=...
export MURF_API_KEY=...
python3 -m research_brief --topic "한국 AI 음성 솔루션 시장 동향과 오디오북·ARS 활용 사례" \
  --count 5 --extract 3 --audio --voice ko-KR-hwan --outdir examples --slug 2026-12-29-ai-voice-market-kr
```

输出文件：`<slug>.md`（简报）、`<slug>.json`（清单）、`<slug>.mp3`（使用 `--audio` 时）。

## 主要参数

`--outdir` `--slug` `--provider both|youcom|nimble` `--count` `--limit` `--extract` `--country` `--language` `--locale` `--freshness` `--audio` `--voice` `--dry-run` `--quiet`

## 环境变量

| 变量 | 用于 | 请求头 |
|---|---|---|
| `YOUCOM_API_KEY` | You.com Search | `X-API-Key` |
| `NIMBLE_API_KEY` | Nimble Search / Extract | `Authorization: Bearer` |
| `MURF_API_KEY` | Murf TTS | `api-key` |

密钥只在调用时从环境变量读取，不会写入文件、日志或错误信息。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

## 许可

MIT © HumanAPI Lab (lsszz2100)
