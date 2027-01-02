# research-brief-kit

[![GitHub stars](https://img.shields.io/github/stars/lsszz2100/research-brief-kit?style=social)](https://github.com/lsszz2100/research-brief-kit/stargazers)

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

| 文件 | 内容 |
|---|---|
| `<slug>.md` | Markdown 简报 |
| `<slug>.html` | HTML 简报 (`--html`) |
| `<slug>.json` | 清单 |
| `<slug>.mp3` | 语音 (`--audio`) |
| `<slug>.narration.txt` | 旁白脚本 (`--dry-run`) |

## 主要参数

`--outdir` `--slug` `--provider both|youcom|nimble` `--count` `--limit` `--max-per-domain` `--exclude-domain` `--diff` `--extract` `--country` `--language` `--locale` `--freshness` `--audio` `--voice` `--dry-run` `--quiet`

| 参数 | 内容 |
|---|---|
| `--html` | 同时保存单文件 HTML 简报 (`<slug>.html`) |

## 来源筛选及与上次运行的比较

- `--max-per-domain N` — 每个主机最多保留 N 条（去掉 `www.` 后计数，默认 0 表示不限）。
- `--exclude-domain LIST` — 逗号分隔的排除域名。`example.com` 也会排除 `blog.example.com`，粘贴的 URL 或开头的 `www.` 会被规范化。
- 筛选在 `--extract` 之前执行，所以 Nimble 只抽取最终保留的页面，保留下来的来源编号从 `[1]` 重新编起。
- `--diff PREV.json` — 与上一次生成的清单（最大 5 MB）比较，在简报中加入 `## 이전 브리핑 대비 변경` 一节列出新增与消失的来源，并在清单中写入 `diff` 对象。
- `--diff` 文件缺失、格式错误，或 `--max-per-domain` 为负数时，在写出任何文件之前以代码 2 退出。

## 单文件 HTML 简报

```bash
python3 -m research_brief --topic "한국 AI 음성 서비스 시장 동향" --dry-run --html --extract 2 --outdir out --slug market
```

在浏览器中打开 `out/market.html` 即可阅读、打印，也可以直接分享这个文件。打开时不会运行脚本或发起外部请求。展开 `<details>` 可查看原文摘录。配合 `--diff` 使用时，简报还会列出来源变化。

## 环境变量

| 变量 | 用于 | 请求头 |
|---|---|---|
| `YOUCOM_API_KEY` | You.com Search | `X-API-Key` |
| `NIMBLE_API_KEY` | Nimble Search / Extract | `Authorization: Bearer` |
| `MURF_API_KEY` | Murf TTS | `api-key` |

密钥只在调用时从环境变量读取，不会写入文件、日志或错误信息。

## 仓库结构

```
research_brief/
  cli.py             CLI
  providers.py       You.com, Nimble, Murf
  brief.py           Markdown 简报
  html_report.py     单文件 HTML 渲染器
tests/               60 项单元测试 (unittest)
```

## 测试

```bash
python3 -m unittest discover -s tests -v
```

⭐ 如果它帮你减少了没有出处的说法，欢迎给仓库点个 [Star](https://github.com/lsszz2100/research-brief-kit/stargazers)，也欢迎 Issue 和建议。

## 许可

MIT © HumanAPI Lab (lsszz2100)
