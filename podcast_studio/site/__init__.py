"""Clean, cinema-grade 80vh multi-show daily bundle podcast player & RSS generator.

Supports a daily bundle of three distinct programs on one page ("一天一组节目清单"):
- X 日报 (`editorial-x`): warm editorial amber/terracotta visual language
- GitHub 热门项目 (`blueprint-github`): crisp cyan/emerald Archify engineering blueprint language
- KOL 动态 (`pulse-kol`): spotlight violet/rose social radar & quote-card language

Also remains 100% backward-compatible with single-episode manifests.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from email.utils import format_datetime
from html import escape
from pathlib import Path
from typing import Any

PLAYER_HTML_TEMPLATE = """<!doctype html>
<html lang="zh-CN" data-theme="dark" data-show-theme="editorial-x">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="robots" content="noindex, nofollow" />
  <title>__PAGE_TITLE__</title>
  <script>
    (function () {
      try {
        var saved = localStorage.getItem('mxhan-podcast-theme');
        if (saved === 'light' || saved === 'dark') {
          document.documentElement.setAttribute('data-theme', saved);
        }
      } catch (_) {}
    })();
  </script>
  <style>
    :root {
      --bg: #0a0d13;
      --bg-grid: rgba(148, 163, 184, 0.055);
      --surface: #111621;
      --surface-2: #171f2e;
      --fg: #f3f6fb;
      --muted: #8e9cb5;
      --line: rgba(148, 163, 184, 0.14);
      --line-strong: rgba(148, 163, 184, 0.28);
      --accent: #f97316;
      --accent-2: #38bdf8;
      --accent-glow: rgba(249, 115, 22, 0.26);
      --accent-soft: rgba(249, 115, 22, 0.13);
      --accent-soft-2: rgba(56, 189, 248, 0.12);
      --blue: #38bdf8;
      --blue-soft: rgba(56, 189, 248, 0.14);
      --green: #34d399;
      --green-soft: rgba(52, 211, 153, 0.14);
      --amber: #fbbf24;
      --amber-soft: rgba(251, 191, 36, 0.14);
      --danger: #fb7185;
      --danger-soft: rgba(251, 113, 133, 0.14);
      --shadow: 0 24px 60px rgba(0, 0, 0, 0.45);
      --radius: 20px;
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --grid-size: 30px;
    }

    /* Program Theme 1: X 日报 — Warm Editorial Signal */
    html[data-show-theme="editorial-x"] {
      --accent: #f97316;
      --accent-2: #fbbf24;
      --accent-glow: rgba(249, 115, 22, 0.26);
      --accent-soft: rgba(249, 115, 22, 0.14);
      --accent-soft-2: rgba(251, 191, 36, 0.10);
      --grid-size: 34px;
    }

    /* Program Theme 2: GitHub 热门项目 — Archify Engineering Blueprint */
    html[data-show-theme="blueprint-github"] {
      --accent: #22d3ee;
      --accent-2: #34d399;
      --accent-glow: rgba(34, 211, 238, 0.25);
      --accent-soft: rgba(34, 211, 238, 0.13);
      --accent-soft-2: rgba(52, 211, 153, 0.12);
      --grid-size: 24px;
    }

    /* Program Theme 3: KOL 动态 — Spotlight Radar & Quote Pulse */
    html[data-show-theme="pulse-kol"] {
      --accent: #c084fc;
      --accent-2: #fb7185;
      --accent-glow: rgba(192, 132, 252, 0.27);
      --accent-soft: rgba(192, 132, 252, 0.15);
      --accent-soft-2: rgba(251, 113, 133, 0.12);
      --grid-size: 40px;
    }

    /* Program Theme 4: 财经理财 — Emerald & Gold Market Desk */
    html[data-show-theme="markets-gold"] {
      --accent: #10b981;
      --accent-2: #f59e0b;
      --accent-glow: rgba(16, 185, 129, 0.26);
      --accent-soft: rgba(16, 185, 129, 0.14);
      --accent-soft-2: rgba(245, 158, 11, 0.12);
      --grid-size: 28px;
    }

    html[data-theme="light"] {
      --bg: #f6f4ef;
      --bg-grid: rgba(30, 41, 59, 0.045);
      --surface: #ffffff;
      --surface-2: #f1eee7;
      --fg: #16181d;
      --muted: #626b7a;
      --line: rgba(22, 24, 29, 0.10);
      --line-strong: rgba(22, 24, 29, 0.20);
      --shadow: 0 16px 40px rgba(15, 23, 42, 0.08);
    }
    html[data-theme="light"][data-show-theme="editorial-x"] {
      --accent: #c84b1e;
      --accent-2: #b45309;
      --accent-glow: rgba(200, 75, 30, 0.20);
      --accent-soft: rgba(200, 75, 30, 0.11);
      --accent-soft-2: rgba(180, 83, 9, 0.09);
    }
    html[data-theme="light"][data-show-theme="blueprint-github"] {
      --accent: #0284c7;
      --accent-2: #059669;
      --accent-glow: rgba(2, 132, 199, 0.20);
      --accent-soft: rgba(2, 132, 199, 0.10);
      --accent-soft-2: rgba(5, 150, 105, 0.10);
    }
    html[data-theme="light"][data-show-theme="pulse-kol"] {
      --accent: #7c3aed;
      --accent-2: #e11d48;
      --accent-glow: rgba(124, 58, 237, 0.20);
      --accent-soft: rgba(124, 58, 237, 0.10);
      --accent-soft-2: rgba(225, 29, 72, 0.09);
    }
    html[data-theme="light"][data-show-theme="markets-gold"] {
      --accent: #059669;
      --accent-2: #b45309;
      --accent-glow: rgba(5, 150, 105, 0.20);
      --accent-soft: rgba(5, 150, 105, 0.10);
      --accent-soft-2: rgba(180, 83, 9, 0.09);
    }

    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", system-ui, sans-serif;
      background: var(--bg);
      color: var(--fg);
      line-height: 1.55;
      -webkit-font-smoothing: antialiased;
    }

    /* Designed viewport frame — generous ~97vw studio width & ~84vh stage */
    .frame {
      max-width: 1920px;
      width: min(1920px, 97vw);
      margin: 0 auto;
      padding: clamp(14px, 2vh, 24px) clamp(12px, 1.5vw, 22px) 44px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }

    /* Top Studio Bar */
    .topbar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 0 2px;
    }
    .brand { display: flex; align-items: center; flex-wrap: wrap; gap: 12px; }
    .brand-name { font-size: 16px; font-weight: 800; letter-spacing: -.015em; }

    /* Edition Date Stepper + Calendar Popover */
    .date-picker {
      position: relative;
      display: inline-flex;
      align-items: center;
      border-radius: 10px;
      border: 1px solid var(--line-strong);
      background: var(--surface);
      overflow: visible;
    }
    .date-step {
      appearance: none;
      border: 0;
      background: transparent;
      color: var(--fg);
      width: 30px;
      height: 30px;
      display: grid;
      place-items: center;
      cursor: pointer;
      transition: background .15s ease, color .15s ease;
    }
    .date-step:first-child { border-radius: 9px 0 0 9px; border-right: 1px solid var(--line); }
    .date-step:last-of-type { border-radius: 0 9px 9px 0; border-left: 1px solid var(--line); }
    .date-step:hover:not(:disabled) { background: var(--surface-2); color: var(--accent); }
    .date-step:disabled { opacity: 0.34; cursor: not-allowed; }
    .date-step svg { width: 15px; height: 15px; }
    .date-trigger {
      appearance: none;
      border: 0;
      background: transparent;
      color: var(--fg);
      font-family: var(--mono);
      font-size: 12.5px;
      font-weight: 700;
      height: 30px;
      padding: 0 11px;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      cursor: pointer;
      transition: background .15s ease, color .15s ease;
    }
    .date-trigger:hover { background: var(--surface-2); color: var(--accent); }
    .date-trigger .cal-ico { width: 13px; height: 13px; color: var(--accent); }
    .date-trigger .chev { width: 12px; height: 12px; color: var(--muted); transition: transform .18s ease; }
    .date-picker.open .date-trigger .chev { transform: rotate(180deg); }
    .cal-popover {
      position: absolute;
      top: calc(100% + 8px);
      left: 0;
      width: 286px;
      padding: 12px;
      border-radius: 16px;
      background: var(--surface);
      border: 1px solid var(--line-strong);
      box-shadow: 0 18px 44px rgba(0, 0, 0, 0.36);
      z-index: 40;
      display: none;
    }
    html[data-theme="light"] .cal-popover {
      box-shadow: 0 18px 42px rgba(15, 23, 42, 0.14);
    }
    .date-picker.open .cal-popover { display: block; animation: subFade .16s ease both; }
    .cal-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 10px;
    }
    .cal-month-label {
      font-family: var(--mono);
      font-size: 13.5px;
      font-weight: 800;
      letter-spacing: .01em;
    }
    .cal-nav-btn {
      appearance: none;
      width: 28px;
      height: 28px;
      border-radius: 8px;
      border: 1px solid var(--line);
      background: var(--surface-2);
      color: var(--fg);
      display: grid;
      place-items: center;
      cursor: pointer;
    }
    .cal-nav-btn:hover { border-color: var(--accent); color: var(--accent); }
    .cal-weekdays {
      display: grid;
      grid-template-columns: repeat(7, 1fr);
      gap: 4px;
      margin-bottom: 6px;
      text-align: center;
      font-size: 11px;
      font-weight: 700;
      color: var(--muted);
    }
    .cal-grid {
      display: grid;
      grid-template-columns: repeat(7, 1fr);
      gap: 4px;
    }
    .cal-cell {
      height: 34px;
      border-radius: 9px;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      font-family: var(--mono);
      font-size: 12px;
      text-decoration: none;
      position: relative;
      border: 1px solid transparent;
    }
    .cal-cell.empty { pointer-events: none; }
    .cal-cell.disabled { color: var(--muted); opacity: 0.34; cursor: default; }
    .cal-cell.available {
      color: var(--fg);
      font-weight: 700;
      background: var(--surface-2);
      border-color: var(--line);
      cursor: pointer;
    }
    .cal-cell.available::after {
      content: "";
      width: 4px;
      height: 4px;
      border-radius: 50%;
      background: var(--accent);
      margin-top: 2px;
    }
    .cal-cell.available:hover {
      border-color: var(--accent);
      color: var(--accent);
      background: var(--accent-soft);
    }
    .cal-cell.current {
      background: var(--accent);
      color: #fff;
      border-color: var(--accent);
      font-weight: 800;
    }
    .cal-cell.current::after { background: #fff; }
    html[data-theme="dark"][data-show-theme="blueprint-github"] .cal-cell.current { color: #06141a; }
    html[data-theme="dark"][data-show-theme="blueprint-github"] .cal-cell.current::after { background: #06141a; }
    .cal-foot {
      margin-top: 10px;
      padding-top: 8px;
      border-top: 1px solid var(--line);
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 11.5px;
      color: var(--muted);
    }
    .cal-foot a { color: var(--accent); text-decoration: none; font-weight: 700; }
    .cal-foot a:hover { text-decoration: underline; }

    /* Three-Show Daily Switcher */
    .show-switcher {
      display: inline-flex;
      flex-wrap: wrap;
      gap: 6px;
      padding: 4px;
      border-radius: 999px;
      background: var(--surface);
      border: 1px solid var(--line);
    }
    .show-tab {
      appearance: none;
      border: 1px solid transparent;
      background: transparent;
      color: var(--muted);
      border-radius: 999px;
      padding: 6px 14px;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 7px;
      transition: all .2s ease;
    }
    .show-tab:hover { color: var(--fg); }
    .show-tab.active {
      background: var(--accent-soft);
      border-color: var(--accent);
      color: var(--fg);
    }
    .show-tab .tab-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: currentColor;
      opacity: 0.45;
    }
    .show-tab.active .tab-dot {
      background: var(--accent);
      opacity: 1;
      box-shadow: 0 0 8px var(--accent-glow);
    }
    .show-tab .tab-dur {
      font-family: var(--mono);
      font-size: 11px;
      color: var(--muted);
      font-weight: 600;
    }

    .nav-actions { display: flex; flex-wrap: wrap; gap: 7px; align-items: center; }
    .pill {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 5px 11px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: var(--surface);
      color: var(--muted);
      text-decoration: none;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
    }
    .pill:hover { border-color: var(--accent); color: var(--fg); }

    /* Main 2-column Studio — wider right rundown (+20%) & roomier viewport */
    .workspace {
      display: grid;
      grid-template-columns: minmax(0, 1.98fr) minmax(370px, 0.72fr);
      gap: 18px;
      align-items: stretch;
      height: clamp(580px, 84vh, 920px);
    }
    @media (max-width: 1080px) {
      .frame { justify-content: flex-start; min-height: auto; }
      .workspace { grid-template-columns: 1fr; height: auto; }
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      overflow: hidden;
    }

    /* Cinema Stage Card */
    .stage-card {
      display: flex;
      flex-direction: column;
      height: 100%;
      min-height: 0;
    }

    .stage-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      padding: 16px 22px 12px;
      flex-shrink: 0;
    }
    .stage-title-group {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
    }
    .show-kicker {
      flex-shrink: 0;
      font-family: var(--mono);
      font-size: 11px;
      font-weight: 700;
      padding: 3px 9px;
      border-radius: 999px;
      background: var(--accent-soft);
      color: var(--accent);
      border: 1px solid rgba(148, 163, 184, 0.16);
    }
    .chapter-title {
      margin: 0;
      font-size: clamp(16px, 1.45vw, 20px);
      font-weight: 700;
      letter-spacing: -.015em;
      line-height: 1.3;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    @media (max-width: 780px) {
      .chapter-title { white-space: normal; }
    }
    .source-link {
      flex-shrink: 0;
      font-size: 12px;
      color: var(--muted);
      text-decoration: none;
      font-weight: 600;
      padding: 4px 10px;
      border-radius: 999px;
      border: 1px solid var(--line);
    }
    .source-link:hover { color: var(--accent); border-color: var(--accent); }

    /* Visual Stage Canvas — flexes smoothly inside 80vh */
    .visual-stage {
      position: relative;
      flex: 1 1 0;
      min-height: 290px;
      margin: 0 20px;
      border-radius: 18px;
      border: 1px solid var(--line);
      background-color: var(--bg);
      background-image:
        radial-gradient(circle at 14% 16%, var(--accent-soft), transparent 46%),
        radial-gradient(circle at 86% 84%, var(--accent-soft-2), transparent 48%),
        linear-gradient(var(--bg-grid) 1px, transparent 1px),
        linear-gradient(90deg, var(--bg-grid) 1px, transparent 1px);
      background-size: 100% 100%, 100% 100%, var(--grid-size) var(--grid-size), var(--grid-size) var(--grid-size);
      display: flex;
      flex-direction: column;
      justify-content: center;
      overflow: hidden;
      padding: clamp(20px, 2.6vh, 38px) clamp(24px, 2.8vw, 44px);
      transition: border-color .35s ease;
    }
    /* Subtle differentiated canvas signatures per program */
    html[data-show-theme="blueprint-github"] .visual-stage {
      background-image:
        radial-gradient(circle at 85% 18%, var(--accent-soft), transparent 42%),
        radial-gradient(circle at 14% 88%, var(--accent-soft-2), transparent 44%),
        linear-gradient(var(--bg-grid) 1px, transparent 1px),
        linear-gradient(90deg, var(--bg-grid) 1px, transparent 1px);
    }
    html[data-show-theme="pulse-kol"] .visual-stage {
      background-image:
        radial-gradient(circle at 50% 12%, var(--accent-soft), transparent 56%),
        radial-gradient(circle at 82% 86%, var(--accent-soft-2), transparent 48%),
        radial-gradient(var(--bg-grid) 1.4px, transparent 1.4px);
      background-size: 100% 100%, 100% 100%, 26px 26px;
    }

    #sceneMount {
      width: 100%;
      max-width: 1040px;
      margin: 0 auto;
    }

    .scene-enter {
      animation: sceneIn 0.4s cubic-bezier(.22, 1, .36, 1) both;
    }
    @keyframes sceneIn {
      from { opacity: 0; transform: translateY(10px) scale(0.988); }
      to { opacity: 1; transform: translateY(0) scale(1); }
    }

    .scene-heading {
      font-size: 13px;
      font-weight: 700;
      color: var(--muted);
      margin: 0 0 14px;
      letter-spacing: .015em;
    }

    .scene-dots {
      position: absolute;
      top: 12px;
      right: 14px;
      display: flex;
      gap: 5px;
      z-index: 3;
    }
    .s-dot {
      width: 7px;
      height: 7px;
      border-radius: 999px;
      background: var(--line-strong);
      border: 0;
      padding: 0;
      cursor: pointer;
      transition: width .25s ease, background .25s ease;
    }
    .s-dot.active { width: 22px; background: var(--accent); }

    /* Stage Play Overlay — large, clear play trigger on the animation canvas when paused */
    .stage-play-overlay {
      position: absolute;
      inset: 0;
      z-index: 4;
      display: flex;
      align-items: center;
      justify-content: center;
      background: rgba(11, 14, 20, 0.22);
      backdrop-filter: blur(2px);
      -webkit-backdrop-filter: blur(2px);
      transition: opacity .24s ease, visibility .24s ease;
    }
    html[data-theme="light"] .stage-play-overlay {
      background: rgba(246, 244, 239, 0.34);
    }
    .stage-play-overlay.hidden {
      opacity: 0;
      visibility: hidden;
      pointer-events: none;
    }
    .stage-play-btn {
      display: inline-flex;
      align-items: center;
      gap: 12px;
      padding: 15px 28px 15px 22px;
      border-radius: 999px;
      border: 1.5px solid rgba(255, 255, 255, 0.24);
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      color: #fff;
      font-size: 17px;
      font-weight: 800;
      letter-spacing: .01em;
      cursor: pointer;
      box-shadow: 0 14px 36px var(--accent-glow), 0 6px 18px rgba(0, 0, 0, 0.24);
      transition: transform .18s cubic-bezier(.22, 1, .36, 1), box-shadow .18s ease, filter .18s ease;
    }
    .stage-play-btn:hover {
      transform: translateY(-2px) scale(1.03);
      box-shadow: 0 18px 42px var(--accent-glow), 0 10px 24px rgba(0, 0, 0, 0.3);
      filter: brightness(1.04);
    }
    .stage-play-btn:active {
      transform: translateY(0) scale(0.99);
    }
    .stage-play-btn .sp-icon {
      width: 34px;
      height: 34px;
      border-radius: 50%;
      background: rgba(255, 255, 255, 0.22);
      display: grid;
      place-items: center;
      flex-shrink: 0;
    }
    .stage-play-btn .sp-icon svg {
      width: 16px;
      height: 16px;
      fill: currentColor;
      transform: translateX(1px);
    }
    html[data-theme="dark"][data-show-theme="blueprint-github"] .stage-play-btn {
      color: #06141a;
      border-color: rgba(6, 20, 26, 0.16);
    }
    html[data-theme="dark"][data-show-theme="blueprint-github"] .stage-play-btn .sp-icon {
      background: rgba(6, 20, 26, 0.16);
    }

    /* Live Subtitle Band — 30% smaller, holds 1-2 comfortable lines */
    .subtitle-band {
      flex-shrink: 0;
      margin: 12px 20px 0;
      padding: 13px 22px;
      border-radius: 14px;
      background: var(--surface-2);
      border: 1px solid var(--line);
      min-height: 62px;
      display: flex;
      align-items: center;
      justify-content: center;
      text-align: center;
    }
    .subtitle-text {
      font-size: clamp(15px, 1.38vw, 18.5px);
      font-weight: 600;
      line-height: 1.52;
      letter-spacing: -.005em;
      color: var(--fg);
      max-width: 70ch;
      word-break: keep-all;
      overflow-wrap: break-word;
      animation: subFade .2s ease both;
    }
    @keyframes subFade {
      from { opacity: 0.4; transform: translateY(2px); }
      to { opacity: 1; transform: translateY(0); }
    }

    /* Minimal Playback Controls */
    .player-bar {
      flex-shrink: 0;
      padding: 12px 20px 14px;
      display: flex;
      flex-direction: column;
      gap: 9px;
    }
    .controls-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }
    button.btn {
      appearance: none;
      border: 1px solid var(--line-strong);
      background: var(--surface-2);
      color: var(--fg);
      border-radius: 10px;
      height: 36px;
      padding: 0 13px;
      font-size: 13px;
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
      padding: 0 18px;
    }
    html[data-theme="dark"][data-show-theme="blueprint-github"] button.btn.primary {
      color: #06141a;
    }
    button.btn.primary:hover { filter: brightness(1.07); }
    .time-readout {
      margin-left: auto;
      font-family: var(--mono);
      font-size: 12px;
      color: var(--muted);
      font-weight: 600;
    }
    .timeline-bar {
      display: flex;
      gap: 3px;
      height: 8px;
      border-radius: 999px;
      overflow: hidden;
      cursor: pointer;
      background: var(--line);
    }
    .timeline-seg {
      position: relative;
      height: 100%;
      background: rgba(148, 163, 184, 0.22);
      overflow: hidden;
    }
    .timeline-seg .fill {
      position: absolute;
      inset: 0 auto 0 0;
      width: 0%;
      background: var(--accent);
    }
    .timeline-seg.done .fill { width: 100%; }

    /* Optional collapsible notes & full transcript below the 80vh studio */
    .extras-wrap {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 0 20px;
    }
    .extras-wrap details { padding: 11px 0; }
    .extras-wrap summary {
      cursor: pointer;
      font-size: 12.5px;
      font-weight: 600;
      color: var(--muted);
      list-style: none;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .extras-wrap summary .toggle-hint::after { content: "展开 ▾"; }
    .extras-wrap details[open] summary .toggle-hint::after { content: "收起 ▴"; }
    .extras-wrap summary:hover { color: var(--fg); }
    .extras-body { padding-top: 12px; display: flex; flex-direction: column; gap: 12px; }
    .notes-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 10px;
    }
    .note-box {
      background: var(--surface-2);
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 10px 12px;
    }
    .note-box .k { font-size: 11px; font-weight: 700; color: var(--accent); margin-bottom: 4px; }
    .note-box .v { font-size: 13px; color: var(--fg); margin: 0; }
    .transcript-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding-top: 4px;
    }
    .transcript-bar-label { font-size: 12px; font-weight: 700; color: var(--muted); }
    .follow-btn {
      appearance: none;
      border: 1px solid var(--line);
      background: var(--surface-2);
      color: var(--muted);
      border-radius: 999px;
      padding: 3px 10px;
      font-size: 11.5px;
      font-weight: 600;
      cursor: pointer;
    }
    .follow-btn.paused { border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }
    .transcript-scroll {
      max-height: 360px;
      overflow-y: auto;
      padding: 4px 10px 12px 2px;
      display: flex;
      flex-direction: column;
      gap: 14px;
      scroll-behavior: smooth;
    }
    .t-chapter {
      padding: 12px 14px;
      border-radius: 12px;
      border: 1px solid var(--line);
      border-left: 3px solid transparent;
      background: var(--surface-2);
      transition: border-color .2s ease, background .2s ease;
    }
    .t-chapter.active {
      border-color: var(--line-strong);
      border-left-color: var(--accent);
    }
    .t-chapter-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 8px;
      cursor: pointer;
    }
    .t-chapter-meta { display: flex; align-items: center; gap: 8px; min-width: 0; }
    .t-prog-tag {
      font-family: var(--mono);
      font-size: 10.5px;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 999px;
      background: var(--surface);
      border: 1px solid var(--line);
      color: var(--muted);
      flex-shrink: 0;
    }
    .t-chapter.active .t-prog-tag { color: var(--accent); border-color: var(--accent); background: var(--accent-soft); }
    .t-chapter-title {
      font-size: 13.5px;
      font-weight: 700;
      color: var(--fg);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .t-chapter-dur { font-family: var(--mono); font-size: 11.5px; color: var(--muted); flex-shrink: 0; }
    .transcript-body { font-size: 14px; line-height: 1.85; color: var(--muted); }
    .cue { border-radius: 4px; padding: 1px 3px; cursor: pointer; }
    .cue:hover { color: var(--fg); background: var(--surface); }
    .cue.active { background: var(--accent-soft); color: var(--fg); font-weight: 600; }

    /* ===== Scene Type Styles ===== */
    .sc-hero {
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      gap: 14px;
      padding: 8px 6px;
    }
    .hero-top { display: flex; align-items: center; gap: 14px; }
    .hero-icon {
      width: 50px;
      height: 50px;
      border-radius: 14px;
      background: var(--accent-soft);
      border: 1px solid var(--accent);
      color: var(--accent);
      display: grid;
      place-items: center;
      flex-shrink: 0;
    }
    .hero-badge {
      font-family: var(--mono);
      font-size: 12px;
      font-weight: 700;
      color: var(--accent);
      letter-spacing: .06em;
    }
    .sc-hero h3 {
      margin: 0;
      font-size: clamp(26px, 2.8vw, 38px);
      line-height: 1.18;
      letter-spacing: -.025em;
    }
    .sc-hero p { margin: 0; font-size: 16px; color: var(--muted); max-width: 58ch; }
    .tag-row { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 2px; }
    .chip {
      padding: 5px 12px;
      border-radius: 999px;
      font-size: 12.5px;
      font-weight: 600;
      background: var(--surface);
      border: 1px solid var(--line-strong);
      color: var(--fg);
    }

    .topics-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 10px;
    }
    .topic-tile {
      display: flex;
      align-items: center;
      gap: 11px;
      padding: 12px 14px;
      border-radius: 12px;
      background: var(--surface);
      border: 1px solid var(--line-strong);
      animation: popUp .34s cubic-bezier(.22, 1, .36, 1) both;
    }
    @keyframes popUp {
      from { opacity: 0; transform: translateY(10px); }
      to { opacity: 1; transform: translateY(0); }
    }
    .t-num {
      width: 28px;
      height: 28px;
      border-radius: 8px;
      background: var(--accent-soft);
      color: var(--accent);
      font-family: var(--mono);
      font-size: 12px;
      font-weight: 800;
      display: grid;
      place-items: center;
      flex-shrink: 0;
    }
    .t-title { font-size: 13.5px; font-weight: 700; line-height: 1.25; }
    .t-tag { font-size: 11.5px; color: var(--muted); margin-top: 2px; }

    /* Archify Flow Scene */
    .arch-svg { width: 100%; height: auto; max-height: 360px; display: block; }
    .arch-edge {
      fill: none;
      stroke: var(--accent);
      stroke-width: 2.6;
      stroke-dasharray: 8 6;
      animation: flowDash 1.05s linear infinite;
    }
    @keyframes flowDash { to { stroke-dashoffset: -28; } }
    .arch-edge-pill { fill: var(--bg); stroke: var(--accent); stroke-width: 1; }
    .arch-edge-label { font-size: 11px; font-weight: 700; fill: var(--accent); }
    .arch-node rect.box { fill: var(--surface); stroke: var(--line-strong); stroke-width: 1.8; rx: 14; }
    .arch-node.active rect.box {
      stroke: var(--accent);
      stroke-width: 2.2;
      filter: drop-shadow(0 0 12px var(--accent-glow));
    }
    .arch-node.tone-accent rect.stripe { fill: var(--accent); }
    .arch-node.tone-blue rect.stripe { fill: var(--blue); }
    .arch-node.tone-green rect.stripe { fill: var(--green); }
    .arch-node.tone-amber rect.stripe { fill: var(--amber); }
    .arch-node.tone-danger rect.stripe { fill: var(--danger); }
    .arch-node text.n-title { font-size: 14px; font-weight: 700; fill: var(--fg); }
    .arch-node text.n-sub { font-size: 11.5px; fill: var(--muted); }

    /* Source Media / Chart Scene */
    .sc-media { display: flex; flex-direction: column; align-items: center; gap: 10px; }
    .media-frame {
      width: 100%;
      max-height: clamp(260px, 42vh, 450px);
      border-radius: 14px;
      overflow: hidden;
      border: 1px solid var(--line-strong);
      background: #070a0f;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .media-frame img {
      width: 100%;
      max-height: clamp(260px, 42vh, 450px);
      object-fit: contain;
      display: block;
      animation: kenBurns 12s ease-out both;
    }
    @keyframes kenBurns { from { transform: scale(1.0); } to { transform: scale(1.03); } }
    .media-cap { font-size: 12.5px; color: var(--muted); text-align: center; }

    /* Metrics Scene */
    .metrics-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(155px, 1fr));
      gap: 12px;
    }
    .metric-card {
      background: var(--surface);
      border: 1px solid var(--line-strong);
      border-radius: 14px;
      padding: 18px 16px;
      animation: popUp .36s cubic-bezier(.22, 1, .36, 1) both;
    }
    .metric-card .mv {
      font-family: var(--mono);
      font-size: clamp(24px, 2.4vw, 32px);
      font-weight: 800;
      line-height: 1.15;
    }
    .metric-card .ml { font-size: 13px; color: var(--muted); margin-top: 8px; }
    .metric-card.tone-accent .mv { color: var(--accent); }
    .metric-card.tone-green .mv { color: var(--green); }
    .metric-card.tone-blue .mv { color: var(--blue); }
    .metric-card.tone-amber .mv { color: var(--amber); }
    .metric-card.tone-danger .mv { color: var(--danger); }

    /* Compare Scene */
    .compare-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
    @media (max-width: 700px) { .compare-cols { grid-template-columns: 1fr; } }
    .compare-col {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 15px 16px;
      transition: all .45s cubic-bezier(.22, 1, .36, 1);
    }
    .compare-col.focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 1px var(--accent), 0 12px 26px var(--accent-glow);
    }
    .compare-col.collapsed { opacity: 0.42; transform: scale(0.96); filter: grayscale(0.45); }
    .compare-col.collapsed .c-item { text-decoration: line-through; }
    .compare-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 10px; }
    .compare-head h4 { margin: 0; font-size: 14.5px; }
    .mini-badge {
      font-size: 11px;
      font-weight: 700;
      padding: 2px 9px;
      border-radius: 999px;
      white-space: nowrap;
      flex-shrink: 0;
    }
    .compare-col.before .mini-badge { background: var(--danger-soft); color: var(--danger); }
    .compare-col.after .mini-badge { background: var(--green-soft); color: var(--green); }
    .c-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
    .c-item { padding: 9px 11px; border-radius: 10px; background: var(--surface-2); border: 1px solid var(--line); }
    .c-item strong { display: block; font-size: 13.5px; }
    .c-item span { display: block; font-size: 12px; color: var(--muted); margin-top: 2px; }

    /* Matrix Scene */
    .matrix-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }
    .m-card {
      background: var(--surface);
      border: 1px solid var(--line-strong);
      border-radius: 14px;
      padding: 15px 16px;
      position: relative;
      overflow: hidden;
      animation: popUp .36s cubic-bezier(.22, 1, .36, 1) both;
    }
    .m-card::before { content: ""; position: absolute; inset: 0 auto 0 0; width: 4px; background: var(--accent); }
    .m-card.tone-blue::before { background: var(--blue); }
    .m-card.tone-green::before { background: var(--green); }
    .m-card.tone-amber::before { background: var(--amber); }
    .m-card.tone-danger::before { background: var(--danger); }
    .m-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px; }
    .m-head h4 { margin: 0; font-size: 14.5px; }
    .m-head .mini-badge { background: var(--surface-2); color: var(--muted); }
    .m-points { margin: 0; padding-left: 16px; font-size: 13px; color: var(--muted); }
    .m-points li { margin: 5px 0; }

    /* Checklist Scene */
    .check-stack { display: flex; flex-direction: column; gap: 10px; }
    .check-row {
      display: grid;
      grid-template-columns: 40px minmax(0, 1fr) auto;
      gap: 12px;
      align-items: center;
      padding: 13px 15px;
      border-radius: 14px;
      background: var(--surface);
      border: 1px solid var(--line-strong);
      animation: popUp .36s cubic-bezier(.22, 1, .36, 1) both;
    }
    .check-num {
      width: 36px;
      height: 36px;
      border-radius: 10px;
      background: var(--accent);
      color: #fff;
      font-family: var(--mono);
      font-weight: 800;
      font-size: 13px;
      display: grid;
      place-items: center;
    }
    html[data-theme="dark"][data-show-theme="blueprint-github"] .check-num { color: #06141a; }
    .check-row h4 { margin: 0 0 2px; font-size: 14.5px; }
    .check-row p { margin: 0; font-size: 12.8px; color: var(--muted); }
    .check-row .mini-badge { background: var(--surface-2); color: var(--muted); }

    /* KOL Quote Spotlight Scene (distinct for KOL 动态) */
    .sc-kol {
      max-width: 820px;
      margin: 0 auto;
      background: var(--surface);
      border: 1px solid var(--line-strong);
      border-radius: 20px;
      padding: 26px 28px;
      box-shadow: 0 18px 40px rgba(0, 0, 0, 0.28);
      position: relative;
      overflow: hidden;
    }
    .sc-kol::before {
      content: "";
      position: absolute;
      inset: 0 0 auto 0;
      height: 3px;
      background: linear-gradient(90deg, var(--accent), var(--accent-2));
    }
    .kol-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 18px;
    }
    .kol-person { display: flex; align-items: center; gap: 12px; }
    .kol-avatar {
      width: 46px;
      height: 46px;
      border-radius: 50%;
      background: linear-gradient(135deg, var(--accent), var(--accent-2));
      color: #fff;
      font-weight: 800;
      font-size: 18px;
      display: grid;
      place-items: center;
      flex-shrink: 0;
    }
    .kol-name { font-size: 16px; font-weight: 800; }
    .kol-handle { font-family: var(--mono); font-size: 12px; color: var(--muted); }
    .kol-group {
      font-family: var(--mono);
      font-size: 11px;
      font-weight: 700;
      padding: 4px 10px;
      border-radius: 999px;
      background: var(--accent-soft);
      color: var(--accent);
    }
    .kol-quote {
      margin: 0 0 16px;
      font-size: clamp(19px, 2vw, 25px);
      font-weight: 700;
      line-height: 1.44;
      letter-spacing: -.01em;
    }
    .kol-foot {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding-top: 14px;
      border-top: 1px dashed var(--line);
      font-size: 13px;
      color: var(--muted);
    }
    .kol-stat {
      font-family: var(--mono);
      font-size: 12px;
      color: var(--accent);
      font-weight: 700;
    }

    /* Callout Scene */
    .sc-callout {
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      gap: 14px;
      padding: 16px 18px;
    }
    .callout-eyebrow {
      font-family: var(--mono);
      font-size: 12px;
      font-weight: 700;
      letter-spacing: .1em;
      color: var(--accent);
    }
    .sc-callout blockquote {
      margin: 0;
      font-size: clamp(20px, 2.2vw, 28px);
      font-weight: 800;
      line-height: 1.38;
      max-width: 32ch;
      letter-spacing: -.015em;
    }
    .sc-callout p { margin: 0; font-size: 14.5px; color: var(--muted); max-width: 52ch; }

    /* Video Stage (Phase 2 ready) */
    .video-stage {
      display: none;
      margin: 0 20px;
      border-radius: 16px;
      overflow: hidden;
      background: #06080c;
      aspect-ratio: 16 / 9;
      border: 1px solid var(--line-strong);
    }
    .video-stage.active { display: block; }
    .video-stage video { width: 100%; height: 100%; display: block; object-fit: contain; }

    /* Right Rail Daily Bundle Playlist ("一天一组节目清单") */
    .rundown-card {
      display: flex;
      flex-direction: column;
      height: 100%;
      min-height: 0;
    }
    .rundown-head {
      padding: 16px 18px 13px;
      border-bottom: 1px solid var(--line);
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 10px;
      flex-shrink: 0;
    }
    .rundown-head h2 { margin: 0; font-size: 15px; }
    .rundown-head span { font-family: var(--mono); font-size: 12px; color: var(--muted); }
    .rundown-scroll {
      flex: 1 1 0;
      min-height: 0;
      overflow-y: auto;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    .program-group {
      --prog-color: #f97316;
      --prog-soft: rgba(249, 115, 22, 0.13);
      --prog-border: rgba(249, 115, 22, 0.34);
      display: flex;
      flex-direction: column;
      gap: 6px;
      padding: 8px;
      border-radius: 14px;
      background: var(--surface-2);
      border: 1px solid var(--line);
      border-left: 4px solid var(--prog-color);
      transition: border-color .2s ease, box-shadow .2s ease, background .2s ease;
    }
    .program-group[data-prog-theme="blueprint-github"] {
      --prog-color: #22d3ee;
      --prog-soft: rgba(34, 211, 238, 0.13);
      --prog-border: rgba(34, 211, 238, 0.36);
    }
    .program-group[data-prog-theme="pulse-kol"] {
      --prog-color: #c084fc;
      --prog-soft: rgba(192, 132, 252, 0.14);
      --prog-border: rgba(192, 132, 252, 0.36);
    }
    .program-group[data-prog-theme="markets-gold"] {
      --prog-color: #10b981;
      --prog-soft: rgba(16, 185, 129, 0.14);
      --prog-border: rgba(16, 185, 129, 0.36);
    }
    html[data-theme="light"] .program-group {
      --prog-color: #c84b1e;
      --prog-soft: rgba(200, 75, 30, 0.10);
      --prog-border: rgba(200, 75, 30, 0.30);
      background: rgba(241, 238, 231, 0.72);
    }
    html[data-theme="light"] .program-group[data-prog-theme="blueprint-github"] {
      --prog-color: #0284c7;
      --prog-soft: rgba(2, 132, 199, 0.10);
      --prog-border: rgba(2, 132, 199, 0.30);
    }
    html[data-theme="light"] .program-group[data-prog-theme="pulse-kol"] {
      --prog-color: #7c3aed;
      --prog-soft: rgba(124, 58, 237, 0.10);
      --prog-border: rgba(124, 58, 237, 0.30);
    }
    html[data-theme="light"] .program-group[data-prog-theme="markets-gold"] {
      --prog-color: #059669;
      --prog-soft: rgba(5, 150, 105, 0.10);
      --prog-border: rgba(5, 150, 105, 0.30);
    }
    .program-group.active {
      border-color: var(--prog-border);
      border-left-color: var(--prog-color);
      box-shadow: 0 6px 18px rgba(0, 0, 0, 0.08);
    }
    .program-group-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 8px 10px;
      border-radius: 10px;
      background: var(--prog-soft);
      border: 1px solid transparent;
      cursor: pointer;
      transition: background .18s ease, border-color .18s ease;
    }
    .program-group-head:hover {
      border-color: var(--prog-border);
    }
    .program-group-head.active {
      border-color: var(--prog-border);
    }
    .prog-head-main {
      display: flex;
      align-items: center;
      gap: 8px;
      min-width: 0;
    }
    .prog-index {
      font-family: var(--mono);
      font-size: 11px;
      font-weight: 800;
      padding: 2px 6px;
      border-radius: 6px;
      background: var(--prog-color);
      color: #fff;
      flex-shrink: 0;
      letter-spacing: .02em;
    }
    html[data-theme="dark"] .program-group[data-prog-theme="blueprint-github"] .prog-index {
      color: #06141a;
    }
    .prog-title {
      font-size: 15px;
      font-weight: 800;
      color: var(--fg);
      letter-spacing: -.01em;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .program-group-head.active .prog-title {
      color: var(--prog-color);
    }
    .prog-meta {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-shrink: 0;
      font-family: var(--mono);
      font-size: 11.5px;
      font-weight: 700;
      color: var(--prog-color);
    }
    .prog-count {
      font-size: 11px;
      font-weight: 600;
      color: var(--muted);
    }
    .rundown-list { list-style: none; margin: 0; padding: 0 2px 2px; display: flex; flex-direction: column; gap: 3px; }
    .rundown-item {
      display: grid;
      grid-template-columns: 26px minmax(0, 1fr) auto;
      gap: 8px;
      align-items: start;
      padding: 8px 9px;
      border-radius: 10px;
      cursor: pointer;
      border: 1px solid transparent;
    }
    .rundown-item:hover { background: var(--surface); }
    .rundown-item.active { background: var(--surface); border-color: var(--prog-color); box-shadow: 0 2px 10px rgba(0, 0, 0, 0.06); }
    .idx-pill {
      width: 23px;
      height: 23px;
      border-radius: 7px;
      display: grid;
      place-items: center;
      font-family: var(--mono);
      font-size: 11px;
      font-weight: 700;
      background: var(--surface);
      color: var(--muted);
    }
    .rundown-item.active .idx-pill { background: var(--prog-color); color: #fff; }
    html[data-theme="dark"] .program-group[data-prog-theme="blueprint-github"] .rundown-item.active .idx-pill { color: #06141a; }
    .item-title { font-size: 12.8px; font-weight: 600; line-height: 1.34; }
    .exclusive-tag {
      display: inline-block;
      margin-left: 5px;
      padding: 1px 6px;
      border-radius: 999px;
      font-size: 10px;
      font-weight: 800;
      vertical-align: middle;
      background: rgba(245, 158, 11, 0.18);
      color: #f59e0b;
      border: 1px solid rgba(245, 158, 11, 0.35);
    }
    html[data-theme="light"] .exclusive-tag {
      background: rgba(180, 83, 9, 0.12);
      color: #b45309;
      border-color: rgba(180, 83, 9, 0.28);
    }
    .item-dur { font-family: var(--mono); font-size: 11px; color: var(--muted); padding-top: 2px; }
  </style>
</head>
<body>
  <div class="frame">
    <header class="topbar">
      <div class="brand">
        <span class="brand-name" id="bundleTitle"></span>
        <div class="date-picker" id="datePicker">
          <button class="date-step" id="prevDateBtn" type="button" aria-label="上一期">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12.5 4.5 7 10l5.5 5.5"/></svg>
          </button>
          <button class="date-trigger" id="dateTrigger" type="button" aria-haspopup="dialog" aria-expanded="false">
            <svg class="cal-ico" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="3" y="4.5" width="14" height="12.5" rx="2"/><path d="M6.5 2.5v3M13.5 2.5v3M3 8.5h14"/></svg>
            <span id="episodeDate"></span>
            <svg class="chev" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8"><path d="m6 8 4 4 4-4"/></svg>
          </button>
          <button class="date-step" id="nextDateBtn" type="button" aria-label="下一期">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M7.5 4.5 13 10l-5.5 5.5"/></svg>
          </button>
          <div class="cal-popover" id="calPopover" role="dialog" aria-label="按日历选择播客日期">
            <div class="cal-head">
              <button class="cal-nav-btn" id="calPrevMonth" type="button" aria-label="上个月">‹</button>
              <span class="cal-month-label" id="calMonthLabel"></span>
              <button class="cal-nav-btn" id="calNextMonth" type="button" aria-label="下个月">›</button>
            </div>
            <div class="cal-weekdays">
              <span>一</span><span>二</span><span>三</span><span>四</span><span>五</span><span>六</span><span>日</span>
            </div>
            <div class="cal-grid" id="calGrid"></div>
            <div class="cal-foot">
              <span id="calCountText"></span>
              <a id="calLatestLink" href="../">回到最新一期</a>
            </div>
          </div>
        </div>
      </div>
      <div class="show-switcher" id="showSwitcher" role="tablist" aria-label="今日节目频道"></div>
      <nav class="nav-actions">
        <button class="pill" id="themeBtn" type="button">☀ 浅色</button>
        <a class="pill" id="fullDownloadLink" download>下载本档 MP3</a>
        <a class="pill" href="../feed.xml">RSS</a>
      </nav>
    </header>

    <main class="workspace">
      <section class="card stage-card">
        <div class="stage-top">
          <div class="stage-title-group">
            <span class="show-kicker" id="showKicker"></span>
            <h1 class="chapter-title" id="segTitle"></h1>
          </div>
          <a class="source-link" id="sourceLink" target="_blank" rel="noopener noreferrer" style="display:none">一手来源 ↗</a>
        </div>

        <div class="video-stage" id="videoStage">
          <video id="videoPlayer" controls playsinline preload="metadata"></video>
        </div>

        <div class="visual-stage" id="visualStage">
          <div class="scene-dots" id="sceneDots"></div>
          <div id="sceneMount"></div>
          <div class="stage-play-overlay" id="stagePlayOverlay">
            <button class="stage-play-btn" id="stagePlayBtn" type="button" aria-label="开始播放播客">
              <span class="sp-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24"><polygon points="6,4 20,12 6,20"/></svg>
              </span>
              <span id="stagePlayLabel">点击开始播放</span>
            </button>
          </div>
        </div>

        <div class="subtitle-band" aria-live="polite">
          <div class="subtitle-text" id="liveSubtitle"></div>
        </div>

        <div class="player-bar">
          <div class="controls-row">
            <button class="btn primary" id="playBtn" type="button">▶ 播放</button>
            <button class="btn" id="prevBtn" type="button">上一章</button>
            <button class="btn" id="nextBtn" type="button">下一章</button>
            <button class="btn" id="speedBtn" type="button">1.0x</button>
            <span class="time-readout" id="timeReadout">00:00 / 00:00</span>
          </div>
          <div class="timeline-bar" id="timelineBar" role="slider" aria-label="当前节目进度条"></div>
          <audio id="audioPlayer" preload="auto"></audio>
        </div>
      </section>

      <aside class="card rundown-card">
        <div class="rundown-head">
          <h2>今日节目清单</h2>
          <span id="rundownSummary"></span>
        </div>
        <div class="rundown-scroll" id="rundownScroll"></div>
      </aside>
    </main>

    <section class="extras-wrap">
      <details open>
        <summary>
          <span>本期笔记与全集文稿（可上下滑动回看，自动跟随当前播报）</span>
          <span class="toggle-hint"></span>
        </summary>
        <div class="extras-body">
          <div class="notes-grid" id="notesGrid"></div>
          <div class="transcript-bar">
            <span class="transcript-bar-label" id="transcriptCount">全集文稿</span>
            <button class="follow-btn" id="followBtn" type="button">自动跟随中</button>
          </div>
          <div class="transcript-scroll" id="transcriptScroll"></div>
        </div>
      </details>
    </section>
  </div>

  <script id="episode-data" type="application/json">__EPISODE_JSON__</script>
  <script>
    (() => {
      const raw = JSON.parse(document.getElementById('episode-data').textContent);

      // Normalize both 3-program daily bundle and legacy single-episode manifest
      const bundle = Array.isArray(raw.programs) && raw.programs.length
        ? raw
        : {
            date: raw.date,
            title: raw.show?.title || 'MXHan 播客',
            programs: [{
              id: raw.profileId || 'daily',
              title: raw.show?.title || '今日节目',
              tagline: raw.show?.subtitle || '',
              theme: raw.show?.theme || 'editorial-x',
              fullAudio: raw.fullAudio,
              segments: raw.segments || [],
            }],
          };

      const programs = bundle.programs;

      const audioEl = document.getElementById('audioPlayer');
      const videoEl = document.getElementById('videoPlayer');
      const videoStage = document.getElementById('videoStage');
      const visualStage = document.getElementById('visualStage');
      const sceneMount = document.getElementById('sceneMount');
      const sceneDots = document.getElementById('sceneDots');
      const liveSubtitle = document.getElementById('liveSubtitle');
      const showSwitcher = document.getElementById('showSwitcher');
      const rundownScroll = document.getElementById('rundownScroll');
      const transcriptScroll = document.getElementById('transcriptScroll');
      const followBtn = document.getElementById('followBtn');

      const playBtn = document.getElementById('playBtn');
      const stagePlayOverlay = document.getElementById('stagePlayOverlay');
      const stagePlayBtn = document.getElementById('stagePlayBtn');
      const stagePlayLabel = document.getElementById('stagePlayLabel');
      const prevBtn = document.getElementById('prevBtn');
      const nextBtn = document.getElementById('nextBtn');
      const speedBtn = document.getElementById('speedBtn');
      const themeBtn = document.getElementById('themeBtn');
      const timeReadout = document.getElementById('timeReadout');
      const timelineBar = document.getElementById('timelineBar');

      const speeds = [0.75, 1.0, 1.25, 1.5, 2.0];
      let speedIdx = 1;
      let currentProgIdx = 0;
      let currentSegIdx = 0;
      let currentSceneIdx = -1;
      let pendingSeekSec = null;
      let lastSubText = '';
      let isPlaying = false;
      let userScrollingUntil = 0;
      let isProgrammaticScroll = false;
      let lastScrolledCueKey = '';

      const ICONS = {
        podcast: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="11" r="2"/><path d="M8.5 14.5a5 5 0 1 1 7 0"/><path d="M5.5 17.5a9 9 0 1 1 13 0"/><path d="M12 13v8"/></svg>',
        spec: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>',
        brain: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z"/><path d="M12 5a3 3 0 1 1 5.997.125 4 4 0 0 1 2.526 5.77 4 4 0 0 1-.556 6.588A4 4 0 1 1 12 18Z"/></svg>',
        desktop: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/></svg>',
        shield: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
        scissors: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4L8.12 15.88M14.47 14.48L20 20M8.12 8.12L12 12"/></svg>',
        compass: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>',
        alert: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
        check: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>',
        spark: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2l2.4 7.4L22 12l-7.6 2.6L12 22l-2.4-7.4L2 12l7.6-2.6z"/></svg>',
        radar: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5" fill="currentColor"/><path d="M12 12l6.4-6.4"/></svg>',
        code: '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>',
      };

      const fmt = (sec) => {
        const s = Math.max(0, Math.floor(sec || 0));
        const m = Math.floor(s / 60);
        const r = s % 60;
        return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`;
      };

      function escapeHtml(str) {
        return String(str || '').replace(/[&<>"']/g, (c) => ({
          '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
        }[c]));
      }

      function cleanDisplayText(str) {
        return String(str || '')
          .replace(/\\bK O L\\b/g, 'KOL')
          .replace(/\\bC A D\\b/g, 'CAD')
          .replace(/\\bC L I\\b/g, 'CLI')
          .replace(/\\bM C P\\b/g, 'MCP')
          .replace(/\\bC I\\b/g, 'CI')
          .replace(/\\bP R\\b/g, 'PR')
          .replace(/Open Spec/g, 'OpenSpec');
      }

      function buildSubChunks(seg) {
        const chunks = [];
        const cues = seg.cues || [];
        for (const c of cues) {
          const text = cleanDisplayText(c.text || '').trim();
          const st = Number(c.startSec || 0);
          const ed = Math.max(st + 0.2, Number(c.endSec || st + 1));
          const rawParts = text.split(/(?<=[，。；：！？、])/).map((p) => p.trim()).filter(Boolean);
          const merged = [];
          for (const part of rawParts) {
            if (merged.length && (merged[merged.length - 1].length + part.length <= 46)) {
              merged[merged.length - 1] += part;
            } else if (part.length > 52) {
              for (let i = 0; i < part.length; i += 42) merged.push(part.slice(i, i + 42));
            } else {
              merged.push(part);
            }
          }
          const pieces = merged.length ? merged : [text];
          const totalChars = pieces.reduce((acc, p) => acc + Math.max(p.length, 1), 0);
          let cur = st;
          for (const p of pieces) {
            const span = (ed - st) * (Math.max(p.length, 1) / totalChars);
            chunks.push({ startSec: cur, endSec: cur + span, text: p.replace(/[，、；]$/, '') });
            cur += span;
          }
        }
        return chunks;
      }

      const progMeta = programs.map((p) => {
        const segs = p.segments || [];
        const offsets = [];
        let acc = 0;
        for (const s of segs) {
          offsets.push(acc);
          acc += s.durationSec || 0;
        }
        return {
          totalSec: acc,
          offsets,
          subChunks: segs.map(buildSubChunks),
        };
      });

      const dayTotalSec = progMeta.reduce((acc, m) => acc + m.totalSec, 0);
      document.getElementById('bundleTitle').textContent = bundle.title || 'MXHan 日播';
      const curDateStr = String(bundle.date || '');
      document.getElementById('episodeDate').textContent = curDateStr.replace(/-/g, '.');
      document.getElementById('rundownSummary').textContent = `${programs.length} 档 · ${fmt(dayTotalSec)}`;

      // Calendar Date Picker & Prev/Next Edition Switcher
      const datePicker = document.getElementById('datePicker');
      const dateTrigger = document.getElementById('dateTrigger');
      const prevDateBtn = document.getElementById('prevDateBtn');
      const nextDateBtn = document.getElementById('nextDateBtn');
      const calMonthLabel = document.getElementById('calMonthLabel');
      const calGrid = document.getElementById('calGrid');
      const calPrevMonth = document.getElementById('calPrevMonth');
      const calNextMonth = document.getElementById('calNextMonth');
      const calCountText = document.getElementById('calCountText');
      const calLatestLink = document.getElementById('calLatestLink');

      const rawDates = Array.isArray(bundle.availableDates) && bundle.availableDates.length
        ? bundle.availableDates
        : (curDateStr ? [{ date: curDateStr, url: './' }] : []);
      const sortedDates = [...rawDates]
        .filter((d) => d && d.date)
        .sort((a, b) => String(b.date).localeCompare(String(a.date)));
      const dateMap = new Map(sortedDates.map((d) => [d.date, d]));
      const curDateIdx = sortedDates.findIndex((d) => d.date === curDateStr);

      function goToEdition(item) {
        if (!item || !item.url) return;
        window.location.href = item.url;
      }

      if (curDateIdx >= 0 && curDateIdx + 1 < sortedDates.length) {
        const older = sortedDates[curDateIdx + 1];
        prevDateBtn.title = `上一期：${older.date.replace(/-/g, '.')}`;
        prevDateBtn.addEventListener('click', () => goToEdition(older));
      } else {
        prevDateBtn.disabled = true;
        prevDateBtn.title = '已经是最早一期';
      }

      if (curDateIdx > 0) {
        const newer = sortedDates[curDateIdx - 1];
        nextDateBtn.title = `下一期：${newer.date.replace(/-/g, '.')}`;
        nextDateBtn.addEventListener('click', () => goToEdition(newer));
      } else {
        nextDateBtn.disabled = true;
        nextDateBtn.title = '已经是最新一期';
      }

      const initParts = (curDateStr || '2026-12-10').split('-').map(Number);
      let viewYear = initParts[0] || 2026;
      let viewMonth = (initParts[1] || 12) - 1;

      function renderCalendar() {
        calMonthLabel.textContent = `${viewYear}年 ${String(viewMonth + 1).padStart(2, '0')}月`;
        const firstDay = new Date(viewYear, viewMonth, 1);
        const startOffset = (firstDay.getDay() + 6) % 7; // Monday = 0
        const daysInMonth = new Date(viewYear, viewMonth + 1, 0).getDate();
        const cells = [];
        for (let i = 0; i < startOffset; i++) {
          cells.push('<span class="cal-cell empty"></span>');
        }
        for (let day = 1; day <= daysInMonth; day++) {
          const iso = `${viewYear}-${String(viewMonth + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
          const hit = dateMap.get(iso);
          if (hit) {
            const isCur = iso === curDateStr;
            const label = hit.programsCount ? `${iso}（${hit.programsCount} 档）` : iso;
            cells.push(`<a class="cal-cell available${isCur ? ' current' : ''}" href="${escapeHtml(hit.url)}" title="${escapeHtml(label)}"${isCur ? ' aria-current="page"' : ''}>${day}</a>`);
          } else {
            cells.push(`<span class="cal-cell disabled">${day}</span>`);
          }
        }
        calGrid.innerHTML = cells.join('');
        calCountText.textContent = `已归档 ${sortedDates.length} 期`;
        if (sortedDates.length) {
          calLatestLink.href = sortedDates[0].url;
          calLatestLink.style.display = sortedDates[0].date === curDateStr ? 'none' : 'inline';
        }
      }

      function setCalOpen(open) {
        datePicker.classList.toggle('open', open);
        dateTrigger.setAttribute('aria-expanded', open ? 'true' : 'false');
        if (open) renderCalendar();
      }

      dateTrigger.addEventListener('click', (e) => {
        e.stopPropagation();
        setCalOpen(!datePicker.classList.contains('open'));
      });
      calPrevMonth.addEventListener('click', (e) => {
        e.stopPropagation();
        viewMonth -= 1;
        if (viewMonth < 0) { viewMonth = 11; viewYear -= 1; }
        renderCalendar();
      });
      calNextMonth.addEventListener('click', (e) => {
        e.stopPropagation();
        viewMonth += 1;
        if (viewMonth > 11) { viewMonth = 0; viewYear += 1; }
        renderCalendar();
      });
      document.addEventListener('click', (e) => {
        if (datePicker.classList.contains('open') && !datePicker.contains(e.target)) {
          setCalOpen(false);
        }
      });
      document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && datePicker.classList.contains('open')) setCalOpen(false);
      });

      function updateThemeBtn() {
        const cur = document.documentElement.getAttribute('data-theme') || 'dark';
        themeBtn.textContent = cur === 'dark' ? '☀ 浅色' : '☾ 暗黑';
      }
      updateThemeBtn();
      themeBtn.addEventListener('click', () => {
        const cur = document.documentElement.getAttribute('data-theme') || 'dark';
        const next = cur === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', next);
        try { localStorage.setItem('mxhan-podcast-theme', next); } catch (_) {}
        updateThemeBtn();
      });

      // Build top 3-show switcher + right-rail grouped daily bundle playlist
      const tabEls = [];
      const groupEls = [];
      const groupHeadEls = [];
      const rundownItemEls = [];

      programs.forEach((p, pIdx) => {
        const tab = document.createElement('button');
        tab.type = 'button';
        tab.className = 'show-tab';
        tab.setAttribute('role', 'tab');
        tab.innerHTML = `<span class="tab-dot"></span><span>${escapeHtml(p.title)}</span><span class="tab-dur">${fmt(progMeta[pIdx].totalSec)}</span>`;
        tab.addEventListener('click', () => loadProgramSegment(pIdx, 0, isPlaying, 0));
        showSwitcher.appendChild(tab);
        tabEls.push(tab);

        const grp = document.createElement('section');
        grp.className = 'program-group';
        grp.setAttribute('data-prog-theme', p.theme || 'editorial-x');
        const gHead = document.createElement('div');
        gHead.className = 'program-group-head';
        const segCount = (p.segments || []).length;
        gHead.innerHTML = `
          <div class="prog-head-main">
            <span class="prog-index">P${pIdx + 1}</span>
            <span class="prog-title">${escapeHtml(p.title)}</span>
          </div>
          <div class="prog-meta">
            <span class="prog-count">${segCount}节</span>
            <span>${fmt(progMeta[pIdx].totalSec)}</span>
          </div>
        `;
        gHead.addEventListener('click', () => loadProgramSegment(pIdx, 0, isPlaying, 0));
        grp.appendChild(gHead);
        groupEls.push(grp);
        groupHeadEls.push(gHead);

        const ol = document.createElement('ol');
        ol.className = 'rundown-list';
        const itemList = [];
        (p.segments || []).forEach((seg, sIdx) => {
          const li = document.createElement('li');
          li.className = 'rundown-item';
          const badge = seg.exclusive ? '<span class="exclusive-tag">专属</span>' : '';
          li.innerHTML = `
            <span class="idx-pill">${String(sIdx + 1).padStart(2, '0')}</span>
            <div class="item-title">${escapeHtml(seg.title)}${badge}</div>
            <span class="item-dur">${fmt(seg.durationSec)}</span>
          `;
          li.addEventListener('click', () => loadProgramSegment(pIdx, sIdx, true, 0));
          ol.appendChild(li);
          itemList.push(li);
        });
        grp.appendChild(ol);
        rundownScroll.appendChild(grp);
        rundownItemEls.push(itemList);
      });

      if (programs.length <= 1) showSwitcher.style.display = 'none';

      // Build the full scrollable transcript across ALL programs & chapters once
      // so switching chapters never hides earlier text.
      const chapterBlockEls = [];
      const cueElsByKey = new Map();
      let totalChapters = 0;
      programs.forEach((p, pIdx) => {
        const blocks = [];
        (p.segments || []).forEach((seg, sIdx) => {
          totalChapters += 1;
          const block = document.createElement('article');
          block.className = 't-chapter';
          block.dataset.prog = String(pIdx);
          block.dataset.seg = String(sIdx);

          const head = document.createElement('div');
          head.className = 't-chapter-head';
          head.innerHTML = `
            <div class="t-chapter-meta">
              <span class="t-prog-tag">${escapeHtml(p.title)} · ${String(sIdx + 1).padStart(2, '0')}</span>
              <span class="t-chapter-title">${escapeHtml(seg.title)}</span>
            </div>
            <span class="t-chapter-dur">${fmt(seg.durationSec)}</span>
          `;
          head.addEventListener('click', () => loadProgramSegment(pIdx, sIdx, true, 0));
          block.appendChild(head);

          const body = document.createElement('div');
          body.className = 'transcript-body';
          const cueList = [];
          if (seg.cues && seg.cues.length) {
            seg.cues.forEach((c, cIdx) => {
              const span = document.createElement('span');
              span.className = 'cue';
              span.dataset.start = String(c.startSec);
              span.dataset.end = String(c.endSec);
              span.textContent = cleanDisplayText(c.text);
              span.addEventListener('click', () => {
                const target = Number(c.startSec || 0) + 0.05;
                if (pIdx === currentProgIdx && sIdx === currentSegIdx) {
                  const m = activeMedia();
                  if (m.readyState >= 1) {
                    m.currentTime = target;
                    syncUI();
                    return;
                  }
                }
                loadProgramSegment(pIdx, sIdx, true, target);
              });
              body.appendChild(span);
              if (cIdx < seg.cues.length - 1) body.appendChild(document.createTextNode(' '));
              cueList.push(span);
            });
          } else {
            body.textContent = cleanDisplayText(seg.spokenText || '');
          }
          cueElsByKey.set(`${pIdx}:${sIdx}`, cueList);
          block.appendChild(body);
          transcriptScroll.appendChild(block);
          blocks.push(block);
        });
        chapterBlockEls.push(blocks);
      });
      document.getElementById('transcriptCount').textContent = `全部 ${totalChapters} 节完整文稿（点击任意一句跳转）`;

      function updateFollowBadge() {
        const paused = Date.now() < userScrollingUntil;
        followBtn.classList.toggle('paused', paused);
        followBtn.textContent = paused ? '回到当前播报 ↻' : '自动跟随中';
      }

      function scrollTranscriptToElement(targetEl, force = false) {
        if (!targetEl || !transcriptScroll) return;
        if (!force && Date.now() < userScrollingUntil) return;
        const cRect = transcriptScroll.getBoundingClientRect();
        const tRect = targetEl.getBoundingClientRect();
        const relTop = tRect.top - cRect.top + transcriptScroll.scrollTop;
        const desiredTop = Math.max(0, relTop - Math.round(transcriptScroll.clientHeight * 0.28));
        isProgrammaticScroll = true;
        transcriptScroll.scrollTo({ top: desiredTop, behavior: 'smooth' });
        window.setTimeout(() => { isProgrammaticScroll = false; }, 450);
      }

      transcriptScroll.addEventListener('scroll', () => {
        if (isProgrammaticScroll) return;
        userScrollingUntil = Date.now() + 6000;
        updateFollowBadge();
      }, { passive: true });

      followBtn.addEventListener('click', () => {
        userScrollingUntil = 0;
        updateFollowBadge();
        const activeCue = transcriptScroll.querySelector('.cue.active')
          || chapterBlockEls[currentProgIdx]?.[currentSegIdx];
        scrollTranscriptToElement(activeCue, true);
      });

      let segFillEls = [];
      function rebuildTimeline(pIdx) {
        timelineBar.innerHTML = '';
        segFillEls = [];
        const segs = programs[pIdx].segments || [];
        segs.forEach((seg, sIdx) => {
          const barSeg = document.createElement('div');
          barSeg.className = 'timeline-seg';
          barSeg.style.flex = String(Math.max(seg.durationSec || 1, 1));
          barSeg.title = `${seg.title} (${fmt(seg.durationSec)})`;
          const fill = document.createElement('div');
          fill.className = 'fill';
          barSeg.appendChild(fill);
          barSeg.addEventListener('click', (e) => {
            const rect = barSeg.getBoundingClientRect();
            const ratio = Math.min(1, Math.max(0, (e.clientX - rect.left) / rect.width));
            loadProgramSegment(pIdx, sIdx, true, ratio * (seg.durationSec || 0));
          });
          timelineBar.appendChild(barSeg);
          segFillEls.push({ barSeg, fill });
        });
      }

      function currentSeg() {
        return (programs[currentProgIdx]?.segments || [])[currentSegIdx];
      }
      function activeMedia() {
        return currentSeg()?.type === 'video' ? videoEl : audioEl;
      }

      function renderSceneHtml(sc) {
        if (!sc) return '';
        if (sc.type === 'hero') {
          const iconSvg = ICONS[sc.icon] || ICONS.spark;
          return `
            <div class="sc-hero scene-enter">
              <div class="hero-top">
                <div class="hero-icon">${iconSvg}</div>
                <div class="hero-badge">${escapeHtml(sc.badge || '')}</div>
              </div>
              <h3>${escapeHtml(sc.title || '')}</h3>
              <p>${escapeHtml(sc.subtitle || '')}</p>
              ${(sc.tags && sc.tags.length) ? `<div class="tag-row">${sc.tags.map((t) => `<span class="chip">${escapeHtml(t)}</span>`).join('')}</div>` : ''}
            </div>
          `;
        }
        if (sc.type === 'topics') {
          return `
            <div class="scene-enter">
              ${sc.title ? `<div class="scene-heading">${escapeHtml(sc.title)}</div>` : ''}
              <div class="topics-grid">
                ${(sc.topics || []).map((t, i) => `
                  <div class="topic-tile" style="animation-delay:${i * 45}ms">
                    <span class="t-num">${escapeHtml(t.num || String(i + 1).padStart(2, '0'))}</span>
                    <div>
                      <div class="t-title">${escapeHtml(t.title)}</div>
                      <div class="t-tag">${escapeHtml(t.tag || '')}</div>
                    </div>
                  </div>
                `).join('')}
              </div>
            </div>
          `;
        }
        if (sc.type === 'kol_quote') {
          const initial = String(sc.author || 'K').trim().charAt(0).toUpperCase();
          return `
            <div class="sc-kol scene-enter">
              <div class="kol-head">
                <div class="kol-person">
                  <div class="kol-avatar">${escapeHtml(initial)}</div>
                  <div>
                    <div class="kol-name">${escapeHtml(sc.author || '')}</div>
                    <div class="kol-handle">${escapeHtml(sc.handle || '')}</div>
                  </div>
                </div>
                ${sc.group ? `<span class="kol-group">${escapeHtml(sc.group)}</span>` : ''}
              </div>
              <blockquote class="kol-quote">“${escapeHtml(sc.quote || '')}”</blockquote>
              <div class="kol-foot">
                <span>${escapeHtml(sc.takeaway || '')}</span>
                ${sc.heat ? `<span class="kol-stat">${escapeHtml(sc.heat)}</span>` : ''}
              </div>
            </div>
          `;
        }
        if (sc.type === 'media') {
          return `
            <div class="sc-media scene-enter">
              ${sc.title ? `<div class="scene-heading" style="align-self:flex-start;margin-bottom:4px">${escapeHtml(sc.title)}</div>` : ''}
              <div class="media-frame">
                <img src="${escapeHtml(sc.image)}" alt="${escapeHtml(sc.caption || sc.title || '')}" />
              </div>
              ${sc.caption ? `<div class="media-cap">${escapeHtml(sc.caption)}</div>` : ''}
            </div>
          `;
        }
        if (sc.type === 'metrics') {
          return `
            <div class="scene-enter">
              ${sc.title ? `<div class="scene-heading">${escapeHtml(sc.title)}</div>` : ''}
              <div class="metrics-grid">
                ${(sc.metrics || []).map((m, i) => `
                  <div class="metric-card tone-${escapeHtml(m.tone || 'accent')}" style="animation-delay:${i * 55}ms">
                    <div class="mv">${escapeHtml(m.value)}</div>
                    <div class="ml">${escapeHtml(m.label)}</div>
                  </div>
                `).join('')}
              </div>
            </div>
          `;
        }
        if (sc.type === 'compare') {
          const mode = sc.mode || 'both';
          const bCls = mode === 'before' ? 'focus' : (mode === 'collapse' || mode === 'after' ? 'collapsed' : '');
          const aCls = (mode === 'collapse' || mode === 'after') ? 'focus' : (mode === 'before' ? 'collapsed' : '');
          const list = (items) => (items || []).map((it) => `
            <li class="c-item"><strong>${escapeHtml(it.label)}</strong><span>${escapeHtml(it.sub || '')}</span></li>
          `).join('');
          return `
            <div class="scene-enter">
              ${sc.title ? `<div class="scene-heading">${escapeHtml(sc.title)}</div>` : ''}
              <div class="compare-cols">
                <div class="compare-col before ${bCls}">
                  <div class="compare-head">
                    <h4>${escapeHtml(sc.before?.title || '')}</h4>
                    <span class="mini-badge">${escapeHtml(sc.before?.badge || '')}</span>
                  </div>
                  <ul class="c-list">${list(sc.before?.items)}</ul>
                </div>
                <div class="compare-col after ${aCls}">
                  <div class="compare-head">
                    <h4>${escapeHtml(sc.after?.title || '')}</h4>
                    <span class="mini-badge">${escapeHtml(sc.after?.badge || '')}</span>
                  </div>
                  <ul class="c-list">${list(sc.after?.items)}</ul>
                </div>
              </div>
            </div>
          `;
        }
        if (sc.type === 'flow') {
          const nodes = sc.nodes || [];
          const edges = sc.edges || [];
          const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));
          const edgePath = (from, to) => {
            const fx = from.x + from.w / 2, fy = from.y + from.h / 2;
            const tx = to.x + to.w / 2, ty = to.y + to.h / 2;
            const dx = tx - fx, dy = ty - fy;
            if (Math.abs(dx) >= Math.abs(dy)) {
              const sx = dx >= 0 ? from.x + from.w : from.x, sy = fy;
              const ex = dx >= 0 ? to.x : to.x + to.w, ey = ty;
              const mx = (sx + ex) / 2;
              return { d: `M ${sx} ${sy} C ${mx} ${sy}, ${mx} ${ey}, ${ex} ${ey}`, lx: mx, ly: (sy + ey) / 2 - 8 };
            }
            const sx = fx, sy = dy >= 0 ? from.y + from.h : from.y;
            const ex = tx, ey = dy >= 0 ? to.y : to.y + to.h;
            const my = (sy + ey) / 2;
            return { d: `M ${sx} ${sy} C ${sx} ${my}, ${ex} ${my}, ${ex} ${ey}`, lx: (sx + ex) / 2 + 12, ly: my };
          };
          const edgeSvg = edges.map((e) => {
            const f = byId[e.from], t = byId[e.to];
            if (!f || !t) return '';
            const p = edgePath(f, t);
            const pillW = Math.max(54, (e.label || '').length * 10 + 16);
            return `
              <path class="arch-edge" d="${p.d}" marker-end="url(#arrowHead)" />
              ${e.label ? `<rect class="arch-edge-pill" x="${p.lx - pillW / 2}" y="${p.ly - 13}" width="${pillW}" height="19" rx="9" /><text class="arch-edge-label" x="${p.lx}" y="${p.ly}" text-anchor="middle">${escapeHtml(e.label)}</text>` : ''}
            `;
          }).join('');
          const nodeSvg = nodes.map((n) => `
            <g class="arch-node active tone-${escapeHtml(n.tone || 'blue')}">
              <rect class="box" x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" />
              <rect class="stripe" x="${n.x}" y="${n.y}" width="6" height="${n.h}" rx="3" />
              <text class="n-title" x="${n.x + 18}" y="${n.y + 34}">${escapeHtml(n.label)}</text>
              <text class="n-sub" x="${n.x + 18}" y="${n.y + 58}">${escapeHtml(n.sub || '')}</text>
            </g>
          `).join('');
          return `
            <div class="scene-enter">
              ${sc.title ? `<div class="scene-heading">${escapeHtml(sc.title)}</div>` : ''}
              <svg class="arch-svg" viewBox="0 0 860 320" xmlns="http://www.w3.org/2000/svg">
                <defs>
                  <marker id="arrowHead" markerWidth="9" markerHeight="9" refX="7" refY="3.5" orient="auto">
                    <polygon points="0 0, 8 3.5, 0 7" fill="currentColor" style="color: var(--accent);" />
                  </marker>
                </defs>
                ${edgeSvg}
                ${nodeSvg}
              </svg>
            </div>
          `;
        }
        if (sc.type === 'matrix') {
          return `
            <div class="scene-enter">
              ${sc.title ? `<div class="scene-heading">${escapeHtml(sc.title)}</div>` : ''}
              <div class="matrix-grid">
                ${(sc.cards || []).map((c, i) => `
                  <div class="m-card tone-${escapeHtml(c.tone || 'blue')}" style="animation-delay:${i * 55}ms">
                    <div class="m-head">
                      <h4>${escapeHtml(c.title)}</h4>
                      <span class="mini-badge">${escapeHtml(c.badge || '')}</span>
                    </div>
                    <ul class="m-points">${(c.points || []).map((p) => `<li>${escapeHtml(p)}</li>`).join('')}</ul>
                  </div>
                `).join('')}
              </div>
            </div>
          `;
        }
        if (sc.type === 'checklist') {
          return `
            <div class="scene-enter">
              ${sc.title ? `<div class="scene-heading">${escapeHtml(sc.title)}</div>` : ''}
              <div class="check-stack">
                ${(sc.items || []).map((it, i) => `
                  <div class="check-row" style="animation-delay:${i * 55}ms">
                    <div class="check-num">${escapeHtml(it.step || String(i + 1).padStart(2, '0'))}</div>
                    <div>
                      <h4>${escapeHtml(it.title)}</h4>
                      <p>${escapeHtml(it.detail || '')}</p>
                    </div>
                    <span class="mini-badge">${escapeHtml(it.tag || '')}</span>
                  </div>
                `).join('')}
              </div>
            </div>
          `;
        }
        if (sc.type === 'callout') {
          const iconSvg = ICONS[sc.icon] || ICONS.spark;
          return `
            <div class="sc-callout scene-enter">
              <div class="hero-icon">${iconSvg}</div>
              ${sc.eyebrow ? `<div class="callout-eyebrow">${escapeHtml(sc.eyebrow)}</div>` : ''}
              <blockquote>${escapeHtml(sc.quote || '')}</blockquote>
              ${sc.sub ? `<p>${escapeHtml(sc.sub)}</p>` : ''}
            </div>
          `;
        }
        return '';
      }

      function applyScene(seg, sceneIdx) {
        const scenes = seg.storyboard?.scenes || [];
        if (!scenes.length) {
          visualStage.style.display = 'none';
          return;
        }
        visualStage.style.display = 'flex';
        const clamped = Math.max(0, Math.min(scenes.length - 1, sceneIdx));
        if (clamped === currentSceneIdx) return;
        currentSceneIdx = clamped;
        sceneMount.innerHTML = renderSceneHtml(scenes[clamped]);
        Array.from(sceneDots.children).forEach((el, i) => el.classList.toggle('active', i === clamped));
      }

      function syncSceneAndSubtitle(seg, curSec) {
        const scenes = seg.storyboard?.scenes || [];
        if (scenes.length) {
          let found = 0;
          for (let i = 0; i < scenes.length; i++) {
            if (curSec >= Number(scenes[i].startSec || 0) - 0.08) found = i;
          }
          applyScene(seg, found);
        }

        const chunks = progMeta[currentProgIdx]?.subChunks[currentSegIdx] || [];
        let activeSub = chunks[0]?.text || seg.title;
        for (const ch of chunks) {
          if (curSec >= ch.startSec - 0.05) activeSub = ch.text;
        }
        if (activeSub !== lastSubText) {
          lastSubText = activeSub;
          liveSubtitle.textContent = activeSub;
        }
      }

      function syncUI() {
        const seg = currentSeg();
        if (!seg) return;
        const meta = progMeta[currentProgIdx];
        const media = activeMedia();
        const cur = media.currentTime || 0;
        const pos = (meta.offsets[currentSegIdx] || 0) + cur;
        timeReadout.textContent = `${fmt(pos)} / ${fmt(meta.totalSec)}`;
        playBtn.textContent = media.paused ? '▶ 播放' : '⏸ 暂停';
        if (stagePlayOverlay) {
          stagePlayOverlay.classList.toggle('hidden', !media.paused);
          if (stagePlayLabel) {
            stagePlayLabel.textContent = pos > 0.5 ? '继续播放' : '点击开始播放';
          }
        }

        segFillEls.forEach(({ barSeg, fill }, i) => {
          barSeg.classList.toggle('done', i < currentSegIdx);
          if (i < currentSegIdx) fill.style.width = '100%';
          else if (i > currentSegIdx) fill.style.width = '0%';
          else {
            const pct = seg.durationSec ? Math.min(100, (cur / seg.durationSec) * 100) : 0;
            fill.style.width = `${pct.toFixed(2)}%`;
          }
        });

        syncSceneAndSubtitle(seg, cur);

        const activeKey = `${currentProgIdx}:${currentSegIdx}`;
        let activeCueEl = null;
        let activeCueIdx = -1;
        cueElsByKey.forEach((list, key) => {
          const isCurSeg = key === activeKey;
          list.forEach((el, idx) => {
            const st = Number(el.dataset.start);
            const ed = Number(el.dataset.end);
            const on = isCurSeg && cur >= st && cur <= ed + 0.15;
            el.classList.toggle('active', on);
            if (on && !activeCueEl) {
              activeCueEl = el;
              activeCueIdx = idx;
            }
          });
        });

        updateFollowBadge();
        if (activeCueEl) {
          const cueKey = `${activeKey}:${activeCueIdx}`;
          if (cueKey !== lastScrolledCueKey) {
            lastScrolledCueKey = cueKey;
            scrollTranscriptToElement(activeCueEl, false);
          }
        }
      }

      function renderStage(pIdx, sIdx) {
        const prog = programs[pIdx];
        const seg = (prog.segments || [])[sIdx];
        currentSceneIdx = -1;
        lastSubText = '';

        document.documentElement.setAttribute('data-show-theme', prog.theme || 'editorial-x');
        document.getElementById('showKicker').textContent = prog.title;
        document.getElementById('segTitle').textContent = seg.title;

        const dl = document.getElementById('fullDownloadLink');
        if (prog.fullAudio?.src) {
          dl.href = prog.fullAudio.src;
          dl.style.display = 'inline-flex';
        } else {
          dl.style.display = 'none';
        }

        const srcLink = document.getElementById('sourceLink');
        if (seg.sourceUrl) {
          srcLink.href = seg.sourceUrl;
          srcLink.textContent = `${seg.sourceLabel || '一手来源'} ↗`;
          srcLink.style.display = 'inline-flex';
        } else {
          srcLink.style.display = 'none';
        }

        const scenes = seg.storyboard?.scenes || [];
        sceneDots.innerHTML = '';
        scenes.forEach((sc, i) => {
          const dot = document.createElement('button');
          dot.type = 'button';
          dot.className = 's-dot';
          dot.setAttribute('aria-label', `画面 ${i + 1}`);
          dot.addEventListener('click', () => {
            const targetSec = Math.max(0, Number(sc.startSec || 0) + 0.05);
            const media = activeMedia();
            pendingSeekSec = targetSec;
            applyScene(seg, i);
            syncSceneAndSubtitle(seg, targetSec);
            if (media.readyState >= 1) {
              media.currentTime = Math.min(targetSec, Math.max(0, (media.duration || seg.durationSec) - 0.2));
              pendingSeekSec = null;
              syncUI();
            }
          });
          sceneDots.appendChild(dot);
        });
        applyScene(seg, 0);

        const chunks = progMeta[pIdx]?.subChunks[sIdx] || [];
        liveSubtitle.textContent = chunks[0]?.text || seg.title;

        const notes = [];
        if (seg.whatItIs) notes.push(['它是什么', seg.whatItIs]);
        if (seg.problemSolved) notes.push(['解决什么问题', seg.problemSolved]);
        if (seg.keyTakeaway) notes.push(['核心判断', seg.keyTakeaway]);
        document.getElementById('notesGrid').innerHTML = notes.map(([k, v]) =>
          `<div class="note-box"><div class="k">${escapeHtml(k)}</div><p class="v">${escapeHtml(v)}</p></div>`
        ).join('');

        chapterBlockEls.forEach((blocks, i) => {
          blocks.forEach((el, j) => el.classList.toggle('active', i === pIdx && j === sIdx));
        });
        lastScrolledCueKey = '';
        const curBlock = chapterBlockEls[pIdx]?.[sIdx];
        if (curBlock) scrollTranscriptToElement(curBlock, false);

        tabEls.forEach((el, i) => {
          el.classList.toggle('active', i === pIdx);
          el.setAttribute('aria-selected', i === pIdx ? 'true' : 'false');
        });
        groupEls.forEach((el, i) => el.classList.toggle('active', i === pIdx));
        groupHeadEls.forEach((el, i) => el.classList.toggle('active', i === pIdx));
        rundownItemEls.forEach((list, i) => {
          list.forEach((el, j) => el.classList.toggle('active', i === pIdx && j === sIdx));
        });

        if ('mediaSession' in navigator) {
          navigator.mediaSession.metadata = new MediaMetadata({
            title: seg.title,
            artist: prog.title,
            album: `${bundle.date} · ${bundle.title}`,
          });
        }
      }

      function loadProgramSegment(pIdx, sIdx, autoplay = false, seekSec = 0) {
        if (pIdx < 0 || pIdx >= programs.length) return;
        const segs = programs[pIdx].segments || [];
        if (sIdx < 0 || sIdx >= segs.length) return;

        audioEl.pause();
        videoEl.pause();
        const progChanged = pIdx !== currentProgIdx || !segFillEls.length;
        currentProgIdx = pIdx;
        currentSegIdx = sIdx;
        if (progChanged) rebuildTimeline(pIdx);

        const seg = segs[sIdx];
        renderStage(pIdx, sIdx);

        const isVideo = seg.type === 'video';
        videoStage.classList.toggle('active', isVideo);
        visualStage.style.display = isVideo ? 'none' : 'flex';
        const media = isVideo ? videoEl : audioEl;
        if (isVideo && seg.poster) videoEl.poster = seg.poster;
        if (media.getAttribute('src') !== seg.src) {
          media.src = seg.src;
          media.load();
        }
        media.playbackRate = speeds[speedIdx];

        const onReady = () => {
          const targetSeek = pendingSeekSec !== null ? pendingSeekSec : seekSec;
          pendingSeekSec = null;
          if (targetSeek > 0 && Number.isFinite(targetSeek)) {
            media.currentTime = Math.min(targetSeek, Math.max(0, (media.duration || seg.durationSec) - 0.2));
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

      function stepChapter(delta) {
        const segs = programs[currentProgIdx].segments || [];
        const nextS = currentSegIdx + delta;
        if (nextS >= 0 && nextS < segs.length) {
          loadProgramSegment(currentProgIdx, nextS, isPlaying, 0);
        } else if (delta > 0 && currentProgIdx + 1 < programs.length) {
          loadProgramSegment(currentProgIdx + 1, 0, isPlaying, 0);
        } else if (delta < 0 && currentProgIdx - 1 >= 0) {
          const prevSegs = programs[currentProgIdx - 1].segments || [];
          loadProgramSegment(currentProgIdx - 1, Math.max(0, prevSegs.length - 1), isPlaying, 0);
        }
      }

      [audioEl, videoEl].forEach((m) => {
        m.addEventListener('timeupdate', syncUI);
        m.addEventListener('play', () => { isPlaying = true; syncUI(); });
        m.addEventListener('pause', () => { isPlaying = false; syncUI(); });
        m.addEventListener('ended', () => {
          const segs = programs[currentProgIdx].segments || [];
          if (currentSegIdx + 1 < segs.length) {
            loadProgramSegment(currentProgIdx, currentSegIdx + 1, true, 0);
          } else if (currentProgIdx + 1 < programs.length) {
            loadProgramSegment(currentProgIdx + 1, 0, true, 0);
          } else {
            isPlaying = false;
            syncUI();
          }
        });
      });

      function togglePlayback() {
        const m = activeMedia();
        if (m.paused) m.play().catch(() => {});
        else m.pause();
      }
      playBtn.addEventListener('click', togglePlayback);
      if (stagePlayBtn) stagePlayBtn.addEventListener('click', togglePlayback);
      if (stagePlayOverlay) {
        stagePlayOverlay.addEventListener('click', (e) => {
          if (e.target === stagePlayOverlay) togglePlayback();
        });
      }
      prevBtn.addEventListener('click', () => stepChapter(-1));
      nextBtn.addEventListener('click', () => stepChapter(1));
      speedBtn.addEventListener('click', () => {
        speedIdx = (speedIdx + 1) % speeds.length;
        const rate = speeds[speedIdx];
        speedBtn.textContent = `${Number.isInteger(rate) ? rate.toFixed(1) : rate}x`;
        audioEl.playbackRate = rate;
        videoEl.playbackRate = rate;
      });
      document.addEventListener('keydown', (e) => {
        if (e.target && ['INPUT', 'TEXTAREA'].includes(e.target.tagName)) return;
        if (e.code === 'Space') { e.preventDefault(); playBtn.click(); }
        else if (e.code === 'ArrowRight') nextBtn.click();
        else if (e.code === 'ArrowLeft') prevBtn.click();
      });

      loadProgramSegment(0, 0, false, 0);

      // OpenMausBot WholePage iframe handshake (same challenge/ready protocol as Daily X & GitHub Activity)
      if (window.parent !== window) {
        const announce = (type, nonce, target) => {
          const message = { visualcast: 1, type, path: window.location.pathname };
          if (nonce) message.nonce = nonce;
          window.parent.postMessage(message, target || '*');
        };
        window.addEventListener('message', (event) => {
          if (event.source !== window.parent || !/^http:\\/\\/127\\.0\\.0\\.1:(?:8799|18799|28799|5199)$/.test(event.origin)) return;
          const message = event.data;
          if (!message || message.visualcast !== 1 || message.type !== 'challenge'
            || typeof message.nonce !== 'string'
            || !/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(message.nonce)) return;
          announce('ready', message.nonce, event.origin);
        });
        window.addEventListener('pagehide', () => announce('leaving'));
        window.addEventListener('pageshow', () => announce('shown'));
      }
    })();
  </script>
</body>
</html>
"""


def _discover_available_dates(site_root: Path, current_manifest: dict[str, Any]) -> list[dict[str, Any]]:
    """Collect published episode dates under site_root for calendar date switching."""
    found: dict[str, dict[str, Any]] = {}
    if site_root.is_dir():
        for child in sorted(site_root.iterdir()):
            if not child.is_dir() or len(child.name) != 8 or not child.name.isdigit():
                continue
            for fname in ("bundle.json", "episode.json"):
                fp = child / fname
                if fp.is_file():
                    try:
                        m = json.loads(fp.read_text(encoding="utf-8"))
                        dt = m.get("date")
                        if dt:
                            found[dt] = {
                                "date": dt,
                                "url": f"../{dt.replace('-', '')}/",
                                "programsCount": len(m.get("programs", [])) or 1,
                            }
                    except (OSError, json.JSONDecodeError):
                        continue
                    break
    cur_dt = current_manifest.get("date")
    if cur_dt:
        found[cur_dt] = {
            "date": cur_dt,
            "url": f"../{cur_dt.replace('-', '')}/",
            "programsCount": len(current_manifest.get("programs", [])) or 1,
        }
    return sorted(found.values(), key=lambda x: x["date"], reverse=True)


def build_episode_page(
    episode_manifest: dict[str, Any],
    out_dir: Path,
    available_dates: list[dict[str, Any]] | None = None,
) -> Path:
    """Write index.html for one episode or daily multi-show bundle directory."""
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = dict(episode_manifest)
    if available_dates is not None:
        payload["availableDates"] = available_dates
    elif "availableDates" not in payload:
        payload["availableDates"] = _discover_available_dates(out_dir.parent, episode_manifest)
    safe_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    if "programs" in payload:
        page_title = escape(f"{payload.get('date', '')} — {payload.get('title', 'MXHan 播客')}")
    else:
        page_title = escape(f"{payload['title']} — {payload['show']['title']}")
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
    show_title = latest.get("show", {}).get("title") or latest.get("title", "MXHan 播客")
    show_subtitle = latest.get("show", {}).get("subtitle") or latest.get("summary", "")
    base_url = (latest.get("show", {}).get("siteBaseUrl") or latest.get("siteBaseUrl") or "https://mxhan.com/podcast").rstrip("/")

    redirect_html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta http-equiv="refresh" content="0; url=./{latest_slug}/" />
  <title>{escape(show_title)}</title>
</head>
<body>
  <p>正在前往最新一期：<a href="./{latest_slug}/">{escape(latest.get('title', show_title))}</a></p>
</body>
</html>
"""
    (site_root / "index.html").write_text(redirect_html, encoding="utf-8")

    rss_items: list[str] = []
    for ep in episodes_sorted:
        slug = ep["date"].replace("-", "")
        ep_url = f"{base_url}/{slug}/"
        pub_dt = datetime.fromisoformat(f"{ep['date']}T09:00:00+08:00").astimezone(UTC)
        if "programs" in ep:
            for prog in ep["programs"]:
                fa = prog.get("fullAudio") or {}
                if not fa.get("src"):
                    continue
                mp3_rel = fa["src"].lstrip("./")
                mp3_url = f"{base_url}/{slug}/{mp3_rel}"
                rss_items.append(
                    f"""    <item>
      <title>{escape(f"{ep['date']} · {prog['title']}")}</title>
      <link>{escape(ep_url)}</link>
      <guid isPermaLink="false">{escape(f"{ep['date']}-{prog['id']}")}</guid>
      <pubDate>{format_datetime(pub_dt)}</pubDate>
      <description>{escape(prog.get('tagline', ''))}</description>
      <enclosure url="{escape(mp3_url)}" length="{int(fa.get('bytes', 0))}" type="audio/mpeg" />
      <itunes:duration>{round(fa.get('durationSec', 0))}</itunes:duration>
    </item>"""
                )
        else:
            mp3_rel = ep["fullAudio"]["src"].lstrip("./")
            mp3_url = f"{base_url}/{slug}/{mp3_rel}"
            rss_items.append(
                f"""    <item>
      <title>{escape(ep['title'])}</title>
      <link>{escape(ep_url)}</link>
      <guid isPermaLink="true">{escape(ep_url)}</guid>
      <pubDate>{format_datetime(pub_dt)}</pubDate>
      <description>{escape(ep['summary'])}</description>
      <enclosure url="{escape(mp3_url)}" length="{int(ep['fullAudio']['bytes'])}" type="audio/mpeg" />
      <itunes:duration>{round(ep['fullAudio']['durationSec'])}</itunes:duration>
    </item>"""
            )

    rss_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
  <channel>
    <title>{escape(show_title)}</title>
    <link>{escape(base_url)}/</link>
    <language>zh-CN</language>
    <description>{escape(show_subtitle)}</description>
{chr(10).join(rss_items)}
  </channel>
</rss>
"""
    (site_root / "feed.xml").write_text(rss_xml, encoding="utf-8")
