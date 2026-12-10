# mxhan-podcast

从「可配置数据源」到「可上线播客站点」的独立制作框架，面向 `https://mxhan.com/podcast/`。

- **Phase 1（当前）**：完整跑通纯语音日播链路（多源采集 → 兴趣筛选 → 口播脚本 → TTS 语音合成 → 响度对齐与转场封装 → 静态网页播放器 + 整期 MP3 + RSS）。
- **Phase 2（已预留协议）**：同一份 `episode.json` 分段清单天然支持 `type: "video"` 节点，后续开启 `videoPolicy.enabled = true` 即可升级为「新闻联播式」音视频交叠插播，无需迁移底层结构。

## 核心特点：数据源与关注领域完全可配置

所有领域偏好、关键词加权、过滤规则、数据源列表、时长红线与音色配置都收口在 `config/profiles/*.json` 中：

- [config/profiles/ai-daily.json](config/profiles/ai-daily.json)：默认 AI 与开源日播配置，直接对接本地 Daily X 与 GitHub 精选。
- [config/profiles/crypto-macro.example.json](config/profiles/crypto-macro.example.json)：示例模板，展示如何**零改代码**切换到加密货币 / 财经 / 政治等主题（内置 `rss_feed` 与 `json_items` 通用适配器）。

### 内置数据源适配器

| `type` | 用途 |
| --- | --- |
| `xreport_daily_x` | 读取 `xreport-magazine` 的 Daily X JSON 与媒体元数据 |
| `xreport_github_managed` | 读取 GitHub 开源每日精选与视频清单 |
| `rss_feed` | 接入任意 RSS / Atom 订阅源（加密、财经、时政、科技博客） |
| `json_items` | 接入自定义或外部脚本抓取的标准化 JSON 条目 |

新增适配器只需在 `podcast_studio/sources/__init__.py` 用 `@register_adapter("your_type")` 注册即可。

## 节目制作硬规则

1. **选题筛选**：基于 Profile 的兴趣关键词、实测/一手权重与去重规则筛出高价值话题，不逐条朗读原始摘要。
2. **讲清本质**：每条脚本按「它是什么 → 解决什么问题 → 核心解法/实测边界 → 主播判断」四步口语化展开。
3. **时长门禁**：单个话题严格落在 **30 秒 ～ 3 分钟**；整期目标 10 分钟起跳、严格不超过 **20 分钟**（不达标会自动阻断构建）。
4. **广播级音频**：每段独立 EBU R128 响度归一化（`-16 LUFS`），加轻提示音与自然停顿，同时产出单段 MP3（供网页章节跳转）和整期合并 MP3（供下载与 RSS 订阅）。

## 快速运行

```bash
cd /Users/mengxionghan/workspace/mxhan-podcast

# 1. 采集并筛选候选池（生成 brief.json）
.venv/bin/python -m podcast_studio.cli ingest \
  --profile config/profiles/ai-daily.json \
  --date 2026-12-10 \
  --out content/episodes/2026-12-10

# 2. 基于编剧脚本合成语音、校验时长并构建网页与 RSS
.venv/bin/python -m podcast_studio.cli build \
  --profile config/profiles/ai-daily.json \
  --script content/episodes/2026-12-10/script.json \
  --brief content/episodes/2026-12-10/brief.json \
  --site-out output/site \
  --work-dir output/work

# 3. 运行单元测试
.venv/bin/python -m unittest discover -s tests -v
```

## 目录结构

```text
mxhan-podcast/
├── config/profiles/          # 可编辑的领域、数据源、时长与音色配置
├── podcast_studio/
│   ├── sources/              # 可插拔数据源适配器注册表
│   ├── selector.py           # 兴趣打分、过滤与去重筛选器
│   ├── tts/                  # 语音合成层（Edge TTS + 发音词典 + 句子时间轴）
│   ├── audio/                # ffmpeg 响度对齐、提示音、拼接与实测
│   ├── site/                 # 静态演播室网页播放器 + RSS 生成器
│   ├── pipeline.py           # 端到端流水线与时长门禁校验
│   └── cli.py                # 命令行入口
├── content/episodes/         # 每日 brief.json 与编剧 script.json
├── tests/                    # 单元测试（配置、筛选、发音、时长门禁、站点构建）
└── output/                   # 构建产物（站点 HTML、分段/整期 MP3、episode.json）
```
