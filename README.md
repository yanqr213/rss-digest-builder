# RSS Digest Builder

RSS Digest Builder 是一个本地 RSS/Atom 摘要生成 CLI。它面向开发者、研究者和内容策展人：给定一个 feeds JSON 配置，工具会抓取 feed XML、解析 RSS/Atom、按关键词和时间过滤、去重、排序，并生成 Markdown、HTML 或 JSON 摘要。

项目坚持 Python 标准库零运行时依赖，适合放进本地脚本、cron、内部知识库流程，也适合在 GitHub Actions 里定时生成摘要 artifact。

## 功能

- 读取 `feeds.json` 配置，支持全局和单 feed 设置。
- 真实 HTTP(S) 抓取 XML，支持 `timeout`、自定义 `User-Agent` 和 JSON cache file。
- 解析 RSS 2.x、RSS 1.0/RDF 和 Atom。
- 支持 include/exclude 关键词过滤。
- 支持 `since_days` 时间窗口过滤。
- 按 link 优先、title 兜底去重。
- 支持 `date-desc`、`date-asc`、`title` 排序。
- 输出 Markdown、HTML、JSON。
- CLI 可覆盖配置里的常用参数。
- 测试使用本地 fixture 和本地 HTTP server，不依赖外网。

## 安装

从源码目录安装：

```bash
python -m pip install .
```

也可以不安装，直接用 `PYTHONPATH` 运行：

```bash
PYTHONPATH=src python -m rss_digest_builder --config examples/feeds.json
```

Windows PowerShell：

```powershell
$env:PYTHONPATH="src"
python -m rss_digest_builder --config examples/feeds.json
```

## 快速开始

生成 Markdown 到标准输出：

```bash
rss-digest-builder --config examples/feeds.json --format markdown
```

生成 HTML 文件：

```bash
rss-digest-builder --config examples/feeds.json --format html --output digest.html
```

生成 JSON 文件，并在命令行追加关键词：

```bash
rss-digest-builder \
  --config examples/feeds.json \
  --format json \
  --include "python" \
  --exclude "sponsored" \
  --since-days 7 \
  --output digest.json
```

## 配置格式

最小配置：

```json
{
  "feeds": [
    "https://example.com/feed.xml"
  ]
}
```

完整示例：

```json
{
  "title": "Tech Research Digest",
  "timeout": 15,
  "user_agent": "rss-digest-builder-example/0.1",
  "cache_file": ".cache/rss-cache.json",
  "since_days": 14,
  "include": ["python", "ai", "security"],
  "exclude": ["sponsored", "advertisement"],
  "sort": "date-desc",
  "feeds": [
    {
      "name": "Python Insider",
      "url": "https://blog.python.org/feeds/posts/default",
      "include": ["python"],
      "exclude": ["release candidate"]
    }
  ]
}
```

字段说明：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `title` | string | 摘要标题，默认 `RSS Digest`。 |
| `feeds` | array | 必填。元素可以是 URL 字符串，也可以是 feed 对象。 |
| `timeout` | number | HTTP 超时秒数，默认 `20`。 |
| `user_agent` | string | 抓取 feed 时使用的 User-Agent。 |
| `cache_file` | string | JSON 缓存文件路径。抓取成功会更新缓存；网络失败时可用缓存兜底。 |
| `since_days` | integer | 只保留最近 N 天的条目。没有发布日期的条目不会被该规则丢弃。 |
| `include` | string 或 string[] | 包含关键词。设置后，标题、摘要、链接或来源中至少命中一个才保留。 |
| `exclude` | string 或 string[] | 排除关键词。命中任一关键词即丢弃。 |
| `sort` | string | `date-desc`、`date-asc` 或 `title`。 |
| `enabled` | boolean | feed 对象字段。设为 `false` 可临时禁用。 |

全局 `include`/`exclude` 会和 feed 级别的关键词合并。

## CLI 参数

```text
rss-digest-builder --config feeds.json [options]
```

常用参数：

- `--format markdown|html|json`：输出格式，默认 `markdown`。
- `--output PATH`：写入文件；不传则输出到 stdout。
- `--since-days N`：覆盖配置里的时间窗口。
- `--include KEYWORD`：追加包含关键词，可重复。
- `--exclude KEYWORD`：追加排除关键词，可重复。
- `--timeout SECONDS`：覆盖 HTTP 超时。
- `--user-agent VALUE`：覆盖 User-Agent。
- `--cache-file PATH`：覆盖缓存文件。
- `--sort date-desc|date-asc|title`：覆盖排序。
- `--fail-on-feed-error`：任一 feed 失败时返回非零退出码。

默认情况下，单个 feed 失败会写入报告并继续处理其它 feed。这对定时任务更友好。

## GitHub Actions 定时任务

可以参考 `examples/github-actions-digest.yml`。该 workflow 只生成 artifact，不需要 token，也不会提交回仓库：

```yaml
name: Build RSS Digest

on:
  schedule:
    - cron: "17 2 * * *"
  workflow_dispatch:

jobs:
  digest:
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: |
          python -m pip install .
          rss-digest-builder --config examples/feeds.json --format markdown --output digest.md
      - uses: actions/upload-artifact@v4
        with:
          name: rss-digest
          path: digest.md
```

## 开发与测试

运行测试：

```bash
python -m unittest discover -s tests
```

本项目没有运行时依赖。测试也只使用 Python 标准库。

## 安全与隐私

- 不需要 GitHub token。
- 不会读取环境里的密钥。
- 不提交 cache、虚拟环境、构建产物或真实配置。
- feed 内容会写入你指定的 cache file；如果 feed 内容敏感，请将缓存路径加入私有忽略规则。

## License

MIT，见 `LICENSE`。

---

## English

RSS Digest Builder is a local RSS/Atom digest generator CLI for developers, researchers, and content curators. Given a feeds JSON configuration, it fetches feed XML, parses RSS/Atom, filters by keywords and recency, deduplicates, sorts, and renders Markdown, HTML, or JSON.

It has zero runtime dependencies beyond the Python standard library.

### Features

- JSON feed configuration with global and per-feed options.
- Real HTTP(S) XML fetching with timeout, custom User-Agent, and JSON cache fallback.
- RSS 2.x, RSS 1.0/RDF, and Atom parsing.
- Include/exclude keyword filters.
- `since_days` recency filter.
- Deduplication by normalized link first, then title.
- Markdown, HTML, and JSON output.
- CLI overrides for common configuration fields.
- Local fixture tests, including a local HTTP server CLI test.

### Install

```bash
python -m pip install .
```

Or run from source:

```bash
PYTHONPATH=src python -m rss_digest_builder --config examples/feeds.json
```

### Usage

```bash
rss-digest-builder --config examples/feeds.json --format markdown
rss-digest-builder --config examples/feeds.json --format html --output digest.html
rss-digest-builder --config examples/feeds.json --format json --output digest.json
```

### Configuration

```json
{
  "title": "Tech Research Digest",
  "timeout": 15,
  "user_agent": "rss-digest-builder-example/0.1",
  "cache_file": ".cache/rss-cache.json",
  "since_days": 14,
  "include": ["python", "ai", "security"],
  "exclude": ["sponsored"],
  "sort": "date-desc",
  "feeds": [
    {
      "name": "Python Insider",
      "url": "https://blog.python.org/feeds/posts/default",
      "include": ["python"]
    }
  ]
}
```

### Test

```bash
python -m unittest discover -s tests
```
