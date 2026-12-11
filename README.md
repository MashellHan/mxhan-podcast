<div align="center">

# 🎙️ VisualCast

**把每天的资讯流变成「带同步动画板书、实时字幕、全集跟读」的交互式视觉播客**

*Audio-Synced Interactive Courseware Podcast Studio — Zero MP4 Rendering, Pure Static Web + RSS*

[![Live Demo](https://img.shields.io/badge/Live%20Demo-mxhan.com%2Fpodcast-f97316?style=for-the-badge&logo=cloudflare&logoColor=white)](https://mxhan.com/podcast/)
[![RSS Feed](https://img.shields.io/badge/RSS-2.0%20Podcast-0284c7?style=for-the-badge&logo=rss&logoColor=white)](https://mxhan.com/podcast/feed.xml)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776ab?style=for-the-badge&logo=python&logoColor=white)](pyproject.toml)
[![Zero Video Render](https://img.shields.io/badge/Render-SVG%2FHTML%20Real--Time-10b981?style=for-the-badge)](#-%E4%BB%80%E4%B9%88%E6%98%AF-visualcast)

<br />

<img src="docs/images/hero-studio-dark.png" alt="VisualCast Studio Dark Mode — 3-Show Daily Interactive Podcast" width="100%" />

</div>

---

## ✨ 什么是 VisualCast？

传统播客只能「盲听」，传统知识视频渲染慢、成本高、难以每日全自动出片。

**VisualCast** 提供了一种更轻、更清晰的新形态：以**广播级口播音频 + 逐句毫秒时间戳**为驱动，在浏览器里实时渲染多场景交互式动画课件（架构数据流、前后对比、关键指标卡、原始实测图表、KOL 观点聚光卡），同时提供**同步单句字幕**、**一日多档节目清单**与**全集可滚动自动跟随文稿**。

| 核心指标 | 实测表现（2026-12-10 线上首发） |
| :--- | :--- |
| 🎧 **一日多档同页播报** | **3 档独立节目**（X 日报 `05:47` · GitHub 热门 `05:13` · KOL 动态 `02:15`），共 `13:15` / `12 节` |
| 🎬 **多场景同步动画** | **9 种声明式场景模板**，按口播 `cues` 自动切幕，**零 MP4 渲染耗时** |
| 🔊 **广播级音频标准** | `edge-tts` + `ffmpeg` 独立 EBU R128 响度对齐（`-16 LUFS`），支持 `0.75x ~ 2.0x` 倍速 |
| ⚡ **纯静态零后端部署** | 全量静态产物（HTML + MP3 + RSS）仅 **26 MB**，直接托管于 Cloudflare Workers Assets |

---

## 🖼️ 产品界面一览

<table>
  <tr>
    <td width="50%">
      <img src="docs/images/studio-light-github.png" alt="GitHub 热门项目 · 工程蓝图浅色主题" />
      <p align="center"><b>GitHub 热门项目（工程蓝图风 · 浅色模式）</b><br />三档节目独立视觉主题色 + 右侧卡片化节目分区</p>
    </td>
    <td width="50%">
      <img src="docs/images/show-kol-spotlight.png" alt="KOL 动态 · 聚光引语卡主题" />
      <p align="center"><b>KOL 动态（聚光引语卡风 · 暗黑模式）</b><br />按当日高热观点弹性出片，绝不凑时长</p>
    </td>
  </tr>
  <tr>
    <td colspan="2">
      <img src="docs/images/transcript-autofollow.png" alt="全集可滚动自动跟随文稿" />
      <p align="center"><b>全集完整文稿 + 自动平滑跟随</b> — 切章不丢失前文，点击任意一句跨章直跳，手动翻阅自动暂停拉回</p>
    </td>
  </tr>
</table>

---

## 🎯 核心能力

- **三档独立视觉语言，一页统一收听**：`X 日报`（暖橙编辑风）、`GitHub 热门项目`（青蓝工程蓝图风）、`KOL 动态`（紫粉聚光雷达风），共享统一的 ~80vh 演播室舞台，支持暗黑 / 浅色一键切换。
- **口播驱动的多场景动画舞台**：支持 `hero`、`topics`、`flow`（Archify 风格交互架构图）、`compare`、`metrics`、`matrix`、`checklist`、`media`（原始实测图表/官图）、`kol_quote` 与 `callout`；无需预渲染视频即可实现逐句切幕。
- **全集可滚动跟读与笔记**：下方默认展开「它是什么 / 解决什么问题 / 核心判断」三栏笔记与全部章节完整文稿，随音频平滑定位高亮句。
- **编辑与工程彻底解耦**：编辑侧仅维护结构化选题、口播稿与分镜 JSON；工程侧维护可复用渲染引擎、音频归一化流水线与时长门禁（单条 `30s–180s`，总时长 `≤20m`）。
- **完全可配置的领域与数据源**：所有关键词权重、观察名单、音色与时长红线收口在 `config/profiles/*.json`，通过可插拔适配器可零改代码切换到 AI、开源、财经或自定义 RSS 频道。

---

## 🏗️ 架构与流水线

```mermaid
flowchart LR
    A["多源采集 Sources\nDaily X · GitHub · KOL · RSS"] --> B["兴趣打分 & 筛选\nProfile Selector"]
    B --> C["编剧脚本 & 分镜\nScript + Storyboard JSON"]
    C --> D["语音合成 & 时间轴\nEdge TTS + Cues"]
    D --> E["广播级音频封装\nffmpeg -16 LUFS + 转场"]
    E --> F["纯静态视觉播客构建\nInteractive HTML + MP3 + RSS"]
    F --> G["一键发布上线\nCloudflare / Static Host"]
```

### 目录结构

```text
visualcast/
├── config/profiles/     # 节目配置（daily-x / github-trending / kol-radar / 自定义模板）
├── podcast_studio/
│   ├── sources/         # 可插拔数据源适配器（Daily X / GitHub / RSS / JSON）
│   ├── selector.py      # 兴趣打分、去重与编辑筛选
│   ├── storyboard.py    # 声明式多场景课件校验与时间戳解析
│   ├── tts/             # 语音合成 + 专业术语发音词典 + 逐句时间戳
│   ├── audio/           # ffmpeg EBU R128 响度归一化与无缝拼接
│   ├── site/            # 交互式视觉播客播放器模板 + RSS 2.0 生成器
│   └── pipeline.py      # 端到端构建与时长门禁
├── content/episodes/    # 每日选题 brief、口播脚本、分镜与原始配图
└── tests/               # 单元测试
```

---

## 🚀 快速上手

```bash
git clone https://github.com/MashellHan/visualcast.git
cd visualcast
python3 -m venv .venv && .venv/bin/pip install -e .

# 1. 运行单元测试
.venv/bin/python -m unittest discover -s tests -v

# 2. 基于已有节目清单重渲染交互式播客站点
.venv/bin/python -m podcast_studio.cli render-site \
  --manifest content/episodes/2026-12-10/bundle.json \
  --site-out output/site

# 3. 采集候选池并从头构建一期节目
.venv/bin/python -m podcast_studio.cli ingest \
  --profile config/profiles/daily-x.json \
  --date 2026-12-10 \
  --out content/episodes/2026-12-10

.venv/bin/python -m podcast_studio.cli build \
  --profile config/profiles/daily-x.json \
  --script content/episodes/2026-12-10/script.json \
  --brief content/episodes/2026-12-10/brief.json \
  --site-out output/site \
  --work-dir output/work
```

> 在线体验：[**https://mxhan.com/podcast/**](https://mxhan.com/podcast/)
