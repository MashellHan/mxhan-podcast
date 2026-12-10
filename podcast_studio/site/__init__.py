"""Static podcast player & RSS feed generator for mxhan.com/podcast/.

Phase 1 renders a studio-grade audio-only player with synced transcript, topic cards,
unified timeline, keyboard shortcuts, Media Session support, and RSS feed.
Phase 2 video segments (type == "video") are already supported by the segment playlist
architecture so adding inline video broadcast requires zero schema migration.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape
from pathlib import Path
from typing import Any


PLAYER_HTML_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="robots" content="noindex, nofollow" />
  <title>__PAGE_TITLE__</title>
  <style>
    :root {
      --bg: #f6f4ef;
      --surface: #ffffff;
      --surface-2: #efece4;
      --fg: #1c1b18;
      --muted: #666258;
      --line: #e2ddd2;
      --accent: #b84a27;
      --accent-soft: #f7e8e2;
      --ok: #1f6f50;
      --shadow: 0 12px 34px rgba(28, 27, 24, 0.06);
      --radius: 16px;
    }
    @media (prefers-color-scheme: dark) {
      :root {
        --bg: #141311;
        --surface: #1d1c19;
        --surface-2: #262420;
        --fg: #f2efe9;
        --muted: #a6a095;
        --line: #322f29;
        --accent: #e06d46;
        --accent-soft: rgba(224, 109, 70, 0.16);
        --ok: #46b587;
        --shadow: 0 12px 34px rgba(0, 0, 0, 0.35);
      }
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", system-ui, sans-serif;
      background: var(--bg);
      color: var(--fg);
      line-height: 1.65;
      -webkit-font-smoothing: antialiased;
    }
    .frame {
      max-width: 1440px;
      margin: 0 auto;
      padding: 28px clamp(16px, 3vw, 40px) 64px;
    }
    .topbar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      padding-bottom: 18px;
      border-bottom: 1px solid var(--line);
      margin-bottom: 24px;
    }
    .brand { display: flex; flex-direction: column; gap: 2px; }
    .brand-eyebrow {
      font-size: 12px;
      letter-spacing: .12em;
      text-transform: uppercase;
      color: var(--accent);
      font-weight: 700;
    }
    .brand h1 {
      margin: 0;
      font-size: clamp(22px, 2.4vw, 30px);
      letter-spacing: -.02em;
      line-height: 1.2;
    }
    .brand p { margin: 4px 0 0; color: var(--muted); font-size: 14px; }
    .nav-pills { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
    .pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 7px 13px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: var(--surface);
      color: var(--fg);
      text-decoration: none;
      font-size: 13px;
      font-weight: 500;
    }
    .pill:hover { border-color: var(--accent); color: var(--accent); }
    .pill.badge { background: var(--accent-soft); border-color: transparent; color: var(--accent); }

    .grid {
      display: grid;
      grid-template-columns: minmax(0, 1.45fr) minmax(320px, 0.9fr);
      gap: 24px;
      align-items: start;
    }
    @media (max-width: 980px) {
      .grid { grid-template-columns: 1fr; }
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      overflow: hidden;
    }
    .stage { padding: 26px 28px 24px; }
    .stage-meta {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 14px;
    }
    .tag {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      background: var(--surface-2);
      color: var(--muted);
    }
    .tag.live { background: var(--accent-soft); color: var(--accent); }
    .stage-title {
      margin: 0 0 12px;
      font-size: clamp(20px, 2.2vw, 28px);
      line-height: 1.3;
      letter-spacing: -.015em;
    }
    .facts {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 12px;
      margin: 18px 0 20px;
    }
    .fact-box {
      background: var(--surface-2);
      border-radius: 12px;
      padding: 13px 15px;
    }
    .fact-box .k {
      font-size: 11.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: .06em;
      color: var(--muted);
      margin-bottom: 5px;
    }
    .fact-box .v { font-size: 14px; color: var(--fg); margin: 0; }

    .highlights {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin: 0 0 18px;
      padding: 0;
      list-style: none;
    }
    .highlights li {
      font-size: 12.5px;
      padding: 4px 10px;
      border-radius: 8px;
      border: 1px solid var(--line);
      background: var(--bg);
      color: var(--fg);
    }

    .player-deck {
      margin-top: 16px;
      padding: 18px 20px;
      background: var(--surface-2);
      border-radius: 14px;
    }
    .controls-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
      margin-bottom: 14px;
    }
    button.btn {
      appearance: none;
      border: 1px solid var(--line);
      background: var(--surface);
      color: var(--fg);
      border-radius: 10px;
      height: 40px;
      padding: 0 14px;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    button.btn:hover { border-color: var(--accent); color: var(--accent); }
    button.btn.primary {
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
      padding: 0 20px;
    }
    button.btn.primary:hover { filter: brightness(1.06); color: #fff; }
    .time-readout {
      margin-left: auto;
      font-variant-numeric: tabular-nums;
      font-size: 13.5px;
      color: var(--muted);
      font-weight: 600;
    }
    .timeline-wrap { position: relative; padding: 6px 0; }
    .timeline-bar {
      display: flex;
      gap: 3px;
      height: 12px;
      border-radius: 999px;
      overflow: hidden;
      cursor: pointer;
      background: var(--line);
    }
    .timeline-seg {
      position: relative;
      height: 100%;
      background: rgba(128, 120, 108, 0.28);
      overflow: hidden;
      transition: opacity .15s;
    }
    .timeline-seg:hover { opacity: .85; }
    .timeline-seg .fill {
      position: absolute;
      inset: 0 auto 0 0;
      width: 0%;
      background: var(--accent);
    }
    .timeline-seg.done .fill { width: 100%; }
    .timeline-seg.video-seg { background: rgba(31, 111, 80, 0.25); }
    .timeline-seg.video-seg .fill { background: var(--ok); }

    .video-stage {
      display: none;
      margin: 0 0 16px;
      border-radius: 12px;
      overflow: hidden;
      background: #090b0f;
      aspect-ratio: 16 / 9;
    }
    .video-stage.active { display: block; }
    .video-stage video { width: 100%; height: 100%; display: block; object-fit: contain; }

    .transcript-box {
      margin-top: 20px;
      padding-top: 18px;
      border-top: 1px solid var(--line);
    }
    .transcript-box h3 {
      margin: 0 0 10px;
      font-size: 13px;
      text-transform: uppercase;
      letter-spacing: .08em;
      color: var(--muted);
    }
    .transcript-body {
      font-size: 15px;
      line-height: 1.85;
      color: var(--fg);
      white-space: pre-wrap;
    }
    .cue {
      transition: background .15s, color .15s;
      border-radius: 4px;
      padding: 1px 2px;
    }
    .cue.active {
      background: var(--accent-soft);
      color: var(--accent);
      font-weight: 600;
    }

    .source-link {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      margin-top: 14px;
      font-size: 13.5px;
      color: var(--accent);
      text-decoration: none;
      font-weight: 600;
    }
    .source-link:hover { text-decoration: underline; }

    .rundown-head {
      padding: 18px 20px 14px;
      border-bottom: 1px solid var(--line);
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 10px;
    }
    .rundown-head h2 { margin: 0; font-size: 16px; }
    .rundown-head span { font-size: 12.5px; color: var(--muted); font-variant-numeric: tabular-nums; }
    .rundown-list { list-style: none; margin: 0; padding: 8px; display: flex; flex-direction: column; gap: 4px; }
    .rundown-item {
      display: grid;
      grid-template-columns: 34px minmax(0, 1fr) auto;
      gap: 10px;
      align-items: start;
      padding: 11px 12px;
      border-radius: 12px;
      cursor: pointer;
      border: 1px solid transparent;
      transition: background .15s, border-color .15s;
    }
    .rundown-item:hover { background: var(--surface-2); }
    .rundown-item.active { background: var(--accent-soft); border-color: rgba(184, 74, 39, 0.35); }
    .idx-pill {
      width: 28px;
      height: 28px;
      border-radius: 8px;
      display: grid;
      place-items: center;
      font-size: 12px;
      font-weight: 700;
      background: var(--surface-2);
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }
    .rundown-item.active .idx-pill { background: var(--accent); color: #fff; }
    .item-title { font-size: 14px; font-weight: 600; line-height: 1.38; margin-bottom: 3px; }
    .item-sub { font-size: 12px; color: var(--muted); }
    .item-dur { font-size: 12px; font-variant-numeric: tabular-nums; color: var(--muted); padding-top: 2px; }

    .footer-note {
      margin-top: 24px;
      padding-top: 16px;
      border-top: 1px solid var(--line);
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 10px;
      font-size: 12.5px;
      color: var(--muted);
    }
  </style>
</head>
<body>
  <div class="frame">
    <header class="topbar">
      <div class="brand">
        <span class="brand-eyebrow" id="showEyebrow"></span>
        <h1 id="episodeTitle"></h1>
        <p id="episodeSubtitle"></p>
      </div>
      <nav class="nav-pills">
        <span class="pill badge" id="modeBadge"></span>
        <a class="pill" id="fullDownloadLink" download>下载整期 MP3</a>
        <a class="pill" href="../feed.xml">RSS</a>
        <a class="pill" href="/x/">Daily X</a>
        <a class="pill" href="/github/">GitHub 精选</a>
      </nav>
    </header>

    <main class="grid">
      <section class="card stage">
        <div class="stage-meta">
          <span class="tag live" id="segBadge"></span>
          <span class="tag" id="segCategory"></span>
        </div>

        <div class="video-stage" id="videoStage">
          <video id="videoPlayer" controls playsinline preload="metadata"></video>
        </div>

        <h2 class="stage-title" id="segTitle"></h2>

        <div class="facts" id="factsGrid"></div>
        <ul class="highlights" id="highlightsList"></ul>

        <div class="player-deck">
          <div class="controls-row">
            <button class="btn primary" id="playBtn" type="button">▶ 开始播放</button>
            <button class="btn" id="prevBtn" type="button">上一章</button>
            <button class="btn" id="nextBtn" type="button">下一章</button>
            <button class="btn" id="speedBtn" type="button">1.0x</button>
            <span class="time-readout" id="timeReadout">00:00 / 00:00</span>
          </div>
          <div class="timeline-wrap">
            <div class="timeline-bar" id="timelineBar" role="slider" aria-label="整期播客进度条"></div>
          </div>
          <audio id="audioPlayer" preload="auto"></audio>
        </div>

        <a class="source-link" id="sourceLink" target="_blank" rel="noopener noreferrer" style="display:none">查看一手来源 ↗</a>

        <div class="transcript-box">
          <h3>本节口播文稿（支持实时跟读）</h3>
          <div class="transcript-body" id="transcriptBody"></div>
        </div>
      </section>

      <aside class="card">
        <div class="rundown-head">
          <h2>本期节目单</h2>
          <span id="rundownSummary"></span>
        </div>
        <ol class="rundown-list" id="rundownList"></ol>
      </aside>
    </main>

    <footer class="footer-note">
      <span id="footerMeta"></span>
      <span>快捷键：Space 播放/暂停 · ← / → 切换章节 · 倍速可随时切换</span>
    </footer>
  </div>

  <script id="episode-data" type="application/json">__EPISODE_JSON__</script>
  <script>
    (() => {
      const ep = JSON.parse(document.getElementById('episode-data').textContent);
      const segs = ep.segments || [];
      const audioEl = document.getElementById('audioPlayer');
      const videoEl = document.getElementById('videoPlayer');
      const videoStage = document.getElementById('videoStage');
      const playBtn = document.getElementById('playBtn');
      const prevBtn = document.getElementById('prevBtn');
      const nextBtn = document.getElementById('nextBtn');
      const speedBtn = document.getElementById('speedBtn');
      const timeReadout = document.getElementById('timeReadout');
      const timelineBar = document.getElementById('timelineBar');
      const rundownList = document.getElementById('rundownList');

      const speeds = [1.0, 1.25, 1.5, 1.75];
      let speedIdx = 0;
      let currentIdx = 0;
      let isPlaying = false;

      const fmt = (sec) => {
        const s = Math.max(0, Math.floor(sec || 0));
        const m = Math.floor(s / 60);
        const r = s % 60;
        return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`;
      };

      const totalSec = segs.reduce((acc, s) => acc + (s.durationSec || 0), 0);
      const segOffsets = [];
      let cursor = 0;
      for (const s of segs) {
        segOffsets.push(cursor);
        cursor += s.durationSec || 0;
      }

      document.getElementById('showEyebrow').textContent = `${ep.show.title} · ${ep.date} · Profile: ${ep.profileId}`;
      document.getElementById('episodeTitle').textContent = ep.title;
      document.getElementById('episodeSubtitle').textContent = ep.summary;
      document.getElementById('modeBadge').textContent = ep.mode === 'hybrid' ? '新闻联播视听版' : 'Phase 1 · 纯语音版';
      document.getElementById('fullDownloadLink').href = ep.fullAudio.src;
      document.getElementById('rundownSummary').textContent = `${segs.length} 节 · 总长 ${fmt(totalSec)}`;
      document.getElementById('footerMeta').textContent =
        `选题池 ${ep.editorialReport.candidateCount} 条 → 精选 ${ep.editorialReport.selectedCount} 条 · 响度 ${ep.audioMetrics.integratedLufs || '-16'} LUFS`;

      const segFillEls = [];
      segs.forEach((seg, idx) => {
        const barSeg = document.createElement('div');
        barSeg.className = `timeline-seg${seg.type === 'video' ? ' video-seg' : ''}`;
        barSeg.style.flex = String(Math.max(seg.durationSec || 1, 1));
        barSeg.title = `${seg.title} (${fmt(seg.durationSec)})`;
        const fill = document.createElement('div');
        fill.className = 'fill';
        barSeg.appendChild(fill);
        barSeg.addEventListener('click', (e) => {
          const rect = barSeg.getBoundingClientRect();
          const ratio = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width));
          loadSegment(idx, true, ratio * (seg.durationSec || 0));
        });
        timelineBar.appendChild(barSeg);
        segFillEls.push({ barSeg, fill });

        const li = document.createElement('li');
        li.className = 'rundown-item';
        li.innerHTML = `
          <span class="idx-pill">${String(idx + 1).padStart(2, '0')}</span>
          <div>
            <div class="item-title">${escapeHtml(seg.title)}</div>
            <div class="item-sub">${escapeHtml(seg.category || seg.kind)} ${seg.type === 'video' ? '· 🎬 视频插播' : '· 🎙️ 语音'}</div>
          </div>
          <span class="item-dur">${fmt(seg.durationSec)}</span>
        `;
        li.addEventListener('click', () => loadSegment(idx, true, 0));
        rundownList.appendChild(li);
      });

      function escapeHtml(str) {
        return String(str || '').replace(/[&<>"']/g, (c) => ({
          '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
        }[c]));
      }

      function activeMedia() {
        return segs[currentIdx]?.type === 'video' ? videoEl : audioEl;
      }

      function syncUI() {
        const seg = segs[currentIdx];
        if (!seg) return;
        const media = activeMedia();
        const cur = media.currentTime || 0;
        const globalPos = (segOffsets[currentIdx] || 0) + cur;
        timeReadout.textContent = `${fmt(globalPos)} / ${fmt(totalSec)}`;
        playBtn.textContent = media.paused ? '▶ 继续播放' : '⏸ 暂停播放';

        segFillEls.forEach(({ barSeg, fill }, i) => {
          barSeg.classList.toggle('done', i < currentIdx);
          if (i < currentIdx) fill.style.width = '100%';
          else if (i > currentIdx) fill.style.width = '0%';
          else {
            const pct = seg.durationSec ? Math.min(100, (cur / seg.durationSec) * 100) : 0;
            fill.style.width = `${pct.toFixed(2)}%`;
          }
        });

        // Highlight active sentence cue
        const cueEls = document.querySelectorAll('#transcriptBody .cue');
        cueEls.forEach((el) => {
          const st = Number(el.dataset.start);
          const ed = Number(el.dataset.end);
          el.classList.toggle('active', cur >= st && cur <= ed + 0.15);
        });
      }

      function renderStage(seg, idx) {
        document.getElementById('segBadge').textContent =
          `第 ${idx + 1} / ${segs.length} 节 · ${seg.type === 'video' ? '视频详情' : '主播播报'} · ${fmt(seg.durationSec)}`;
        document.getElementById('segCategory').textContent = seg.category || seg.kind;
        document.getElementById('segTitle').textContent = seg.title;

        const facts = [];
        if (seg.whatItIs) facts.push(['它是什么', seg.whatItIs]);
        if (seg.problemSolved) facts.push(['解决什么问题', seg.problemSolved]);
        if (seg.keyTakeaway) facts.push(['主播判断', seg.keyTakeaway]);
        document.getElementById('factsGrid').innerHTML = facts.map(([k, v]) =>
          `<div class="fact-box"><div class="k">${escapeHtml(k)}</div><p class="v">${escapeHtml(v)}</p></div>`
        ).join('');

        document.getElementById('highlightsList').innerHTML = (seg.highlights || [])
          .map((h) => `<li>${escapeHtml(h)}</li>`).join('');

        const srcLink = document.getElementById('sourceLink');
        if (seg.sourceUrl) {
          srcLink.href = seg.sourceUrl;
          srcLink.textContent = `查看一手来源：${seg.sourceLabel || seg.sourceUrl} ↗`;
          srcLink.style.display = 'inline-flex';
        } else {
          srcLink.style.display = 'none';
        }

        const tBody = document.getElementById('transcriptBody');
        if (seg.cues && seg.cues.length) {
          tBody.innerHTML = seg.cues.map((c) =>
            `<span class="cue" data-start="${c.startSec}" data-end="${c.endSec}">${escapeHtml(c.text)}</span>`
          ).join(' ');
        } else {
          tBody.textContent = seg.spokenText || '';
        }

        Array.from(rundownList.children).forEach((el, i) => {
          el.classList.toggle('active', i === idx);
        });

        if ('mediaSession' in navigator) {
          navigator.mediaSession.metadata = new MediaMetadata({
            title: seg.title,
            artist: ep.show.title,
            album: `${ep.date} · ${ep.title}`,
          });
        }
      }

      function loadSegment(idx, autoplay = false, seekSec = 0) {
        if (idx < 0 || idx >= segs.length) return;
        audioEl.pause();
        videoEl.pause();
        currentIdx = idx;
        const seg = segs[idx];
        renderStage(seg, idx);

        const isVideo = seg.type === 'video';
        videoStage.classList.toggle('active', isVideo);
        const media = isVideo ? videoEl : audioEl;
        if (isVideo && seg.poster) videoEl.poster = seg.poster;
        if (media.getAttribute('src') !== seg.src) {
          media.src = seg.src;
          media.load();
        }
        media.playbackRate = speeds[speedIdx];

        const onReady = () => {
          if (seekSec > 0 && Number.isFinite(seekSec)) {
            media.currentTime = Math.min(seekSec, Math.max(0, (media.duration || seg.durationSec) - 0.2));
          }
          if (autoplay) {
            media.play().then(() => { isPlaying = true; syncUI(); }).catch(() => { syncUI(); });
          } else {
            syncUI();
          }
        };
        if (media.readyState >= 1) onReady();
        else media.addEventListener('loadedmetadata', onReady, { once: true });
      }

      [audioEl, videoEl].forEach((m) => {
        m.addEventListener('timeupdate', syncUI);
        m.addEventListener('play', () => { isPlaying = true; syncUI(); });
        m.addEventListener('pause', () => { isPlaying = false; syncUI(); });
        m.addEventListener('ended', () => {
          if (currentIdx + 1 < segs.length) {
            loadSegment(currentIdx + 1, true, 0);
          } else {
            isPlaying = false;
            syncUI();
          }
        });
      });

      playBtn.addEventListener('click', () => {
        const m = activeMedia();
        if (m.paused) m.play().catch(() => {});
        else m.pause();
      });
      prevBtn.addEventListener('click', () => loadSegment(Math.max(0, currentIdx - 1), isPlaying, 0));
      nextBtn.addEventListener('click', () => loadSegment(Math.min(segs.length - 1, currentIdx + 1), isPlaying, 0));
      speedBtn.addEventListener('click', () => {
        speedIdx = (speedIdx + 1) % speeds.length;
        const rate = speeds[speedIdx];
        speedBtn.textContent = `${rate}x`;
        audioEl.playbackRate = rate;
        videoEl.playbackRate = rate;
      });
      document.addEventListener('keydown', (e) => {
        if (e.target && ['INPUT', 'TEXTAREA'].includes(e.target.tagName)) return;
        if (e.code === 'Space') { e.preventDefault(); playBtn.click(); }
        else if (e.code === 'ArrowRight') nextBtn.click();
        else if (e.code === 'ArrowLeft') prevBtn.click();
      });

      loadSegment(0, false, 0);
    })();
  </script>
</body>
</html>
"""


def build_episode_page(episode_manifest: dict[str, Any], out_dir: Path) -> Path:
    """Write index.html for one episode directory (e.g. site/20261210/index.html)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_json = json.dumps(episode_manifest, ensure_ascii=False).replace("</", "<\\/")
    page_title = escape(f"{episode_manifest['title']} — {episode_manifest['show']['title']}")
    html = (
        PLAYER_HTML_TEMPLATE.replace("__PAGE_TITLE__", page_title)
        .replace("__EPISODE_JSON__", safe_json)
    )
    index_path = out_dir / "index.html"
    index_path.write_text(html, encoding="utf-8")
    return index_path


def build_root_redirect_and_rss(episodes: list[dict[str, Any]], site_root: Path) -> None:
    """Write /podcast/index.html (latest redirect) and /podcast/feed.xml (RSS 2.0)."""
    site_root.mkdir(parents=True, exist_ok=True)
    episodes_sorted = sorted(episodes, key=lambda e: e["date"], reverse=True)
    latest = episodes_sorted[0]
    latest_slug = latest["date"].replace("-", "")

    redirect_html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta http-equiv="refresh" content="0; url=./{latest_slug}/" />
  <title>{escape(latest['show']['title'])}</title>
</head>
<body>
  <p>正在前往最新一期：<a href="./{latest_slug}/">{escape(latest['title'])}</a></p>
</body>
</html>
"""
    (site_root / "index.html").write_text(redirect_html, encoding="utf-8")

    base_url = latest["show"].get("siteBaseUrl", "https://mxhan.com/podcast").rstrip("/")
    rss_items: list[str] = []
    for ep in episodes_sorted:
        slug = ep["date"].replace("-", "")
        ep_url = f"{base_url}/{slug}/"
        mp3_rel = ep["fullAudio"]["src"].lstrip("./")
        mp3_url = f"{base_url}/{slug}/{mp3_rel}"
        pub_dt = datetime.fromisoformat(f"{ep['date']}T09:00:00+08:00").astimezone(timezone.utc)
        rss_items.append(
            f"""    <item>
      <title>{escape(ep['title'])}</title>
      <link>{escape(ep_url)}</link>
      <guid isPermaLink="true">{escape(ep_url)}</guid>
      <pubDate>{format_datetime(pub_dt)}</pubDate>
      <description>{escape(ep['summary'])}</description>
      <enclosure url="{escape(mp3_url)}" length="{int(ep['fullAudio']['bytes'])}" type="audio/mpeg" />
      <itunes:duration>{int(round(ep['fullAudio']['durationSec']))}</itunes:duration>
    </item>"""
        )

    rss_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
  <channel>
    <title>{escape(latest['show']['title'])}</title>
    <link>{escape(base_url)}/</link>
    <language>{escape(latest['show'].get('language', 'zh-CN'))}</language>
    <description>{escape(latest['show'].get('subtitle', ''))}</description>
{chr(10).join(rss_items)}
  </channel>
</rss>
"""
    (site_root / "feed.xml").write_text(rss_xml, encoding="utf-8")
