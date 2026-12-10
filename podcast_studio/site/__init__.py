"""Interactive courseware podcast player & RSS feed generator for mxhan.com/podcast/.

Renders an Archify + OpenMotion inspired Audio-Driven Courseware Stage:
- Synchronized interactive animated SVG/HTML canvas (`flow`, `compare`, `matrix`, `checklist`, `metrics`)
- Beat timeline pills tied to TTS sentence cues (auto-advances with audio + click-to-seek)
- Node inspector drawer on click/hover for deep reading while listening
- Dark/light theme toggle (defaults to crisp dark studio canvas like Archify)
- Seamless Phase 2 inline `<video>` stage support without schema migration
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape
from pathlib import Path
from typing import Any


PLAYER_HTML_TEMPLATE = """<!doctype html>
<html lang="zh-CN" data-theme="dark">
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
      --bg: #0c0f14;
      --bg-grid: rgba(148, 163, 184, 0.065);
      --surface: #131822;
      --surface-2: #192130;
      --surface-elevated: #1e283b;
      --fg: #eef2f8;
      --muted: #93a1b8;
      --line: rgba(148, 163, 184, 0.16);
      --line-strong: rgba(148, 163, 184, 0.30);
      --accent: #f97316;
      --accent-glow: rgba(249, 115, 22, 0.32);
      --accent-soft: rgba(249, 115, 22, 0.14);
      --blue: #38bdf8;
      --blue-soft: rgba(56, 189, 248, 0.14);
      --green: #34d399;
      --green-soft: rgba(52, 211, 153, 0.14);
      --amber: #fbbf24;
      --amber-soft: rgba(251, 191, 36, 0.14);
      --danger: #fb7185;
      --danger-soft: rgba(251, 113, 133, 0.14);
      --shadow: 0 20px 50px rgba(0, 0, 0, 0.42);
      --radius: 18px;
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }
    html[data-theme="light"] {
      --bg: #f5f3ee;
      --bg-grid: rgba(30, 41, 59, 0.05);
      --surface: #ffffff;
      --surface-2: #f1eee7;
      --surface-elevated: #faf8f4;
      --fg: #181a1f;
      --muted: #5c6574;
      --line: rgba(24, 26, 31, 0.11);
      --line-strong: rgba(24, 26, 31, 0.22);
      --accent: #c84b1e;
      --accent-glow: rgba(200, 75, 30, 0.24);
      --accent-soft: rgba(200, 75, 30, 0.11);
      --blue: #0284c7;
      --blue-soft: rgba(2, 132, 199, 0.11);
      --green: #059669;
      --green-soft: rgba(5, 150, 105, 0.11);
      --amber: #b45309;
      --amber-soft: rgba(180, 83, 9, 0.11);
      --danger: #e11d48;
      --danger-soft: rgba(225, 29, 72, 0.11);
      --shadow: 0 14px 36px rgba(15, 23, 42, 0.08);
    }

    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", system-ui, sans-serif;
      background: var(--bg);
      color: var(--fg);
      line-height: 1.6;
      -webkit-font-smoothing: antialiased;
    }

    .frame {
      max-width: 1480px;
      margin: 0 auto;
      padding: 22px clamp(14px, 2.6vw, 34px) 56px;
    }

    .topbar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      padding-bottom: 16px;
      border-bottom: 1px solid var(--line);
      margin-bottom: 20px;
    }
    .brand { display: flex; flex-direction: column; gap: 3px; max-width: 820px; }
    .brand-eyebrow {
      font-family: var(--mono);
      font-size: 11.5px;
      letter-spacing: .11em;
      text-transform: uppercase;
      color: var(--accent);
      font-weight: 700;
    }
    .brand h1 {
      margin: 0;
      font-size: clamp(20px, 2.1vw, 27px);
      letter-spacing: -.02em;
      line-height: 1.24;
    }
    .brand p { margin: 2px 0 0; color: var(--muted); font-size: 13.5px; }

    .nav-pills { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    .pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: var(--surface);
      color: var(--fg);
      text-decoration: none;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
    }
    .pill:hover { border-color: var(--accent); color: var(--accent); }
    .pill.badge { background: var(--accent-soft); border-color: rgba(249, 115, 22, 0.35); color: var(--accent); cursor: default; }

    .workspace {
      display: grid;
      grid-template-columns: minmax(0, 1.62fr) minmax(320px, 0.78fr);
      gap: 20px;
      align-items: start;
    }
    @media (max-width: 1040px) {
      .workspace { grid-template-columns: 1fr; }
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      overflow: hidden;
    }

    .stage-shell { padding: 20px 22px 22px; }

    .stage-header {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 12px;
    }
    .meta-tags { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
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
      border: 1px solid var(--line);
    }
    .tag.live { background: var(--accent-soft); border-color: rgba(249, 115, 22, 0.35); color: var(--accent); }
    .tag.mono { font-family: var(--mono); font-size: 11px; letter-spacing: .04em; }

    .stage-title {
      margin: 0 0 14px;
      font-size: clamp(19px, 1.9vw, 24px);
      line-height: 1.3;
      letter-spacing: -.015em;
    }

    /* ===== Archify / OpenMotion Courseware Canvas ===== */
    .courseware-frame {
      position: relative;
      border-radius: 16px;
      border: 1px solid var(--line-strong);
      background-color: var(--bg);
      background-image:
        radial-gradient(circle at 14% 12%, var(--accent-soft), transparent 42%),
        radial-gradient(circle at 88% 85%, var(--blue-soft), transparent 45%),
        linear-gradient(var(--bg-grid) 1px, transparent 1px),
        linear-gradient(90deg, var(--bg-grid) 1px, transparent 1px);
      background-size: 100% 100%, 100% 100%, 26px 26px, 26px 26px;
      overflow: hidden;
      margin-bottom: 14px;
    }
    .canvas-topbar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 12px 16px;
      border-bottom: 1px solid var(--line);
      background: rgba(15, 23, 42, 0.25);
      backdrop-filter: blur(8px);
    }
    html[data-theme="light"] .canvas-topbar {
      background: rgba(255, 255, 255, 0.72);
    }
    .canvas-eyebrow {
      font-family: var(--mono);
      font-size: 11px;
      letter-spacing: .09em;
      text-transform: uppercase;
      color: var(--accent);
      font-weight: 700;
    }
    .canvas-headline {
      font-size: 14.5px;
      font-weight: 700;
      color: var(--fg);
      margin-top: 2px;
    }
    .canvas-status {
      display: inline-flex;
      align-items: center;
      gap: 7px;
      font-family: var(--mono);
      font-size: 11.5px;
      color: var(--muted);
      padding: 4px 10px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: var(--surface);
    }
    .pulse-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--green);
      box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.65);
    }
    .pulse-dot.playing {
      animation: dotPulse 1.6s infinite;
    }
    @keyframes dotPulse {
      0% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.65); }
      70% { box-shadow: 0 0 0 8px rgba(52, 211, 153, 0); }
      100% { box-shadow: 0 0 0 0 rgba(52, 211, 153, 0); }
    }

    .canvas-body {
      min-height: 360px;
      padding: 16px 18px 14px;
      display: flex;
      flex-direction: column;
      justify-content: center;
      position: relative;
    }

    /* Beat Caption Banner */
    .beat-banner {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 11px 16px;
      border-top: 1px solid var(--line);
      background: var(--surface-2);
    }
    .beat-caption-wrap { display: flex; align-items: center; gap: 10px; min-width: 0; flex: 1; }
    .beat-pill {
      flex-shrink: 0;
      font-family: var(--mono);
      font-size: 11.5px;
      font-weight: 700;
      padding: 3px 9px;
      border-radius: 7px;
      background: var(--accent);
      color: #fff;
    }
    .beat-caption {
      font-size: 14px;
      font-weight: 600;
      color: var(--fg);
      transition: opacity .25s ease;
    }
    .beat-dots {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      align-items: center;
    }
    .beat-btn {
      appearance: none;
      border: 1px solid var(--line);
      background: var(--surface);
      color: var(--muted);
      font-size: 11.5px;
      font-weight: 600;
      padding: 4px 9px;
      border-radius: 999px;
      cursor: pointer;
      transition: all .18s ease;
    }
    .beat-btn:hover { border-color: var(--accent); color: var(--fg); }
    .beat-btn.active {
      background: var(--accent-soft);
      border-color: var(--accent);
      color: var(--accent);
    }

    /* Node Inspector Bar */
    .inspector-bar {
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 9px 16px;
      border-top: 1px dashed var(--line);
      background: var(--surface);
      font-size: 13px;
      color: var(--muted);
      min-height: 40px;
    }
    .inspector-bar strong { color: var(--fg); }

    /* ===== Template 1: Archify Flow SVG ===== */
    .arch-svg {
      width: 100%;
      height: auto;
      max-height: 365px;
      display: block;
      user-select: none;
    }
    .arch-edge {
      fill: none;
      stroke: var(--line-strong);
      stroke-width: 2.2;
      transition: stroke .35s ease, opacity .35s ease, stroke-width .35s ease;
      opacity: 0.48;
    }
    .arch-edge.active {
      stroke: var(--accent);
      stroke-width: 3;
      opacity: 1;
      stroke-dasharray: 8 6;
      animation: flowDash 1.05s linear infinite;
    }
    @keyframes flowDash {
      to { stroke-dashoffset: -28; }
    }
    .arch-edge-pill {
      fill: var(--bg);
      stroke: var(--line);
      stroke-width: 1;
      opacity: 0.92;
      transition: stroke .25s ease;
    }
    .arch-edge-pill.active {
      stroke: var(--accent);
    }
    .arch-edge-label {
      font-size: 11px;
      font-weight: 600;
      fill: var(--muted);
      transition: fill .25s ease, opacity .25s ease;
      opacity: 0.85;
    }
    .arch-edge-label.active { fill: var(--accent); opacity: 1; }

    .arch-node {
      cursor: pointer;
      transition: transform .32s cubic-bezier(.22, 1, .36, 1), opacity .32s ease;
      transform-box: fill-box;
      transform-origin: center;
    }
    .arch-node.dim { opacity: 0.36; }
    .arch-node.active {
      opacity: 1;
      transform: translateY(-3px) scale(1.028);
    }
    .arch-node rect.box {
      fill: var(--surface);
      stroke: var(--line-strong);
      stroke-width: 1.6;
      rx: 13;
      transition: stroke .3s ease, fill .3s ease, filter .3s ease;
    }
    .arch-node.tone-accent rect.stripe { fill: var(--accent); }
    .arch-node.tone-blue rect.stripe { fill: var(--blue); }
    .arch-node.tone-green rect.stripe { fill: var(--green); }
    .arch-node.tone-amber rect.stripe { fill: var(--amber); }
    .arch-node.tone-danger rect.stripe { fill: var(--danger); }
    .arch-node.tone-muted rect.stripe { fill: var(--muted); }

    .arch-node.active rect.box {
      stroke: var(--accent);
      stroke-width: 2.4;
      filter: drop-shadow(0 0 14px var(--accent-glow));
    }
    .arch-node.selected rect.box {
      stroke: var(--blue);
      stroke-width: 2.4;
    }
    .arch-node text.n-title {
      font-size: 13.5px;
      font-weight: 700;
      fill: var(--fg);
    }
    .arch-node text.n-sub {
      font-size: 11.2px;
      fill: var(--muted);
    }

    /* ===== Template 2: Compare / Collapse Board ===== */
    .compare-stage { display: flex; flex-direction: column; gap: 14px; }
    .kpi-strip {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
      gap: 10px;
    }
    .kpi-pill {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 10px 12px;
      transition: transform .25s ease, border-color .25s ease;
    }
    .kpi-pill .kv {
      font-family: var(--mono);
      font-size: 20px;
      font-weight: 800;
      line-height: 1.15;
    }
    .kpi-pill .kl { font-size: 11.5px; color: var(--muted); margin-top: 3px; }
    .kpi-pill.tone-accent .kv { color: var(--accent); }
    .kpi-pill.tone-green .kv { color: var(--green); }
    .kpi-pill.tone-blue .kv { color: var(--blue); }
    .kpi-pill.tone-amber .kv { color: var(--amber); }
    .kpi-pill.tone-danger .kv { color: var(--danger); }

    .compare-cols {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 14px;
    }
    @media (max-width: 720px) {
      .compare-cols { grid-template-columns: 1fr; }
    }
    .compare-col {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 14px 15px;
      transition: all .4s cubic-bezier(.22, 1, .36, 1);
    }
    .compare-col.focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 1px var(--accent), 0 12px 28px var(--accent-glow);
      transform: translateY(-2px);
    }
    .compare-col.collapsed {
      opacity: 0.42;
      transform: scale(0.96);
      filter: grayscale(0.45);
    }
    .compare-col.collapsed .c-item {
      text-decoration: line-through;
    }
    .compare-col-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 10px;
    }
    .compare-col-head h4 { margin: 0; font-size: 14px; }
    .mini-badge {
      font-size: 11px;
      font-weight: 700;
      padding: 2px 8px;
      border-radius: 999px;
      background: var(--surface-2);
      color: var(--muted);
      white-space: nowrap;
      flex-shrink: 0;
    }
    .compare-col.before .mini-badge { background: var(--danger-soft); color: var(--danger); }
    .compare-col.after .mini-badge { background: var(--green-soft); color: var(--green); }

    .c-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
    .c-item {
      padding: 9px 11px;
      border-radius: 10px;
      background: var(--surface-2);
      border: 1px solid var(--line);
      cursor: pointer;
      transition: border-color .2s ease;
    }
    .c-item:hover { border-color: var(--accent); }
    .c-item strong { display: block; font-size: 13px; }
    .c-item span { display: block; font-size: 12px; color: var(--muted); margin-top: 2px; }

    /* ===== Template 3: Matrix Grid ===== */
    .matrix-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
    }
    @media (max-width: 680px) {
      .matrix-grid { grid-template-columns: 1fr; }
    }
    .m-card {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 14px 15px;
      cursor: pointer;
      transition: all .32s cubic-bezier(.22, 1, .36, 1);
      position: relative;
      overflow: hidden;
    }
    .m-card::before {
      content: "";
      position: absolute;
      inset: 0 auto 0 0;
      width: 4px;
      background: var(--line-strong);
    }
    .m-card.tone-blue::before { background: var(--blue); }
    .m-card.tone-green::before { background: var(--green); }
    .m-card.tone-amber::before { background: var(--amber); }
    .m-card.tone-danger::before { background: var(--danger); }
    .m-card.dim { opacity: 0.38; transform: scale(0.985); }
    .m-card.active {
      opacity: 1;
      border-color: var(--accent);
      box-shadow: 0 0 0 1px var(--accent), 0 10px 26px var(--accent-glow);
      transform: translateY(-2px);
    }
    .m-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px; }
    .m-head h4 { margin: 0; font-size: 14px; }
    .m-points { margin: 0; padding-left: 16px; font-size: 12.8px; color: var(--muted); }
    .m-points li { margin: 4px 0; }
    .m-card.active .m-points { color: var(--fg); }

    /* ===== Template 4: Checklist / Action Cards ===== */
    .check-stack { display: flex; flex-direction: column; gap: 11px; }
    .check-row {
      display: grid;
      grid-template-columns: 44px minmax(0, 1fr) auto;
      gap: 12px;
      align-items: center;
      padding: 13px 15px;
      border-radius: 14px;
      background: var(--surface);
      border: 1px solid var(--line);
      transition: all .32s cubic-bezier(.22, 1, .36, 1);
      cursor: pointer;
    }
    .check-row.dim { opacity: 0.4; }
    .check-row.active {
      opacity: 1;
      border-color: var(--accent);
      box-shadow: 0 0 0 1px var(--accent), 0 10px 24px var(--accent-glow);
      transform: translateX(4px);
    }
    .check-num {
      width: 38px;
      height: 38px;
      border-radius: 10px;
      display: grid;
      place-items: center;
      font-family: var(--mono);
      font-weight: 800;
      font-size: 14px;
      background: var(--surface-2);
      color: var(--muted);
    }
    .check-row.active .check-num { background: var(--accent); color: #fff; }
    .check-row h4 { margin: 0 0 2px; font-size: 14.5px; }
    .check-row p { margin: 0; font-size: 12.8px; color: var(--muted); }

    /* ===== Video Stage (Phase 2 ready) ===== */
    .video-stage {
      display: none;
      margin: 0 0 14px;
      border-radius: 14px;
      overflow: hidden;
      background: #06080c;
      aspect-ratio: 16 / 9;
      border: 1px solid var(--line-strong);
    }
    .video-stage.active { display: block; }
    .video-stage video { width: 100%; height: 100%; display: block; object-fit: contain; }

    /* ===== Player Deck ===== */
    .player-deck {
      padding: 15px 17px;
      background: var(--surface-2);
      border: 1px solid var(--line);
      border-radius: 14px;
    }
    .controls-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 9px;
      margin-bottom: 12px;
    }
    button.btn {
      appearance: none;
      border: 1px solid var(--line-strong);
      background: var(--surface);
      color: var(--fg);
      border-radius: 10px;
      height: 38px;
      padding: 0 13px;
      font-size: 13.5px;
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
    button.btn.primary:hover { filter: brightness(1.07); color: #fff; }
    .time-readout {
      margin-left: auto;
      font-family: var(--mono);
      font-variant-numeric: tabular-nums;
      font-size: 13px;
      color: var(--muted);
      font-weight: 600;
    }
    .timeline-bar {
      display: flex;
      gap: 3px;
      height: 11px;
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
    .timeline-seg.video-seg .fill { background: var(--green); }

    /* ===== Summary Facts & Transcript ===== */
    .facts {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 10px;
      margin: 14px 0 12px;
    }
    .fact-box {
      background: var(--surface-2);
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 11px 13px;
    }
    .fact-box .k {
      font-family: var(--mono);
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: .06em;
      color: var(--accent);
      margin-bottom: 4px;
    }
    .fact-box .v { font-size: 13.5px; color: var(--fg); margin: 0; }

    .highlights {
      display: flex;
      flex-wrap: wrap;
      gap: 7px;
      margin: 0 0 12px;
      padding: 0;
      list-style: none;
    }
    .highlights li {
      font-size: 12px;
      padding: 3px 9px;
      border-radius: 8px;
      border: 1px solid var(--line);
      background: var(--surface-2);
      color: var(--muted);
    }

    .source-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-top: 10px;
    }
    .source-link {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 13px;
      color: var(--blue);
      text-decoration: none;
      font-weight: 600;
    }
    .source-link:hover { text-decoration: underline; }

    .transcript-details {
      margin-top: 14px;
      border-top: 1px solid var(--line);
      padding-top: 12px;
    }
    .transcript-details summary {
      cursor: pointer;
      font-size: 12.5px;
      font-weight: 700;
      letter-spacing: .06em;
      text-transform: uppercase;
      color: var(--muted);
      list-style: none;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .transcript-body {
      margin-top: 10px;
      font-size: 14.5px;
      line-height: 1.85;
      color: var(--muted);
    }
    .cue {
      transition: background .15s, color .15s;
      border-radius: 5px;
      padding: 1px 3px;
      cursor: pointer;
    }
    .cue:hover { color: var(--fg); background: var(--surface-2); }
    .cue.active {
      background: var(--accent-soft);
      color: var(--fg);
      font-weight: 600;
    }

    /* ===== Right Rail Rundown ===== */
    .rundown-head {
      padding: 16px 18px 13px;
      border-bottom: 1px solid var(--line);
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 10px;
    }
    .rundown-head h2 { margin: 0; font-size: 15.5px; }
    .rundown-head span { font-family: var(--mono); font-size: 12px; color: var(--muted); }
    .rundown-list { list-style: none; margin: 0; padding: 8px; display: flex; flex-direction: column; gap: 5px; }
    .rundown-item {
      display: grid;
      grid-template-columns: 32px minmax(0, 1fr) auto;
      gap: 10px;
      align-items: start;
      padding: 10px 11px;
      border-radius: 12px;
      cursor: pointer;
      border: 1px solid transparent;
      transition: background .15s, border-color .15s;
    }
    .rundown-item:hover { background: var(--surface-2); }
    .rundown-item.active { background: var(--accent-soft); border-color: rgba(249, 115, 22, 0.42); }
    .idx-pill {
      width: 28px;
      height: 28px;
      border-radius: 8px;
      display: grid;
      place-items: center;
      font-family: var(--mono);
      font-size: 11.5px;
      font-weight: 700;
      background: var(--surface-2);
      color: var(--muted);
    }
    .rundown-item.active .idx-pill { background: var(--accent); color: #fff; }
    .item-title { font-size: 13.5px; font-weight: 600; line-height: 1.36; margin-bottom: 3px; }
    .item-sub { font-size: 11.5px; color: var(--muted); }
    .item-dur { font-family: var(--mono); font-size: 11.5px; color: var(--muted); padding-top: 2px; }

    .footer-note {
      margin-top: 20px;
      padding-top: 14px;
      border-top: 1px solid var(--line);
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 10px;
      font-size: 12px;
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
        <button class="pill" id="themeBtn" type="button">切换浅色</button>
        <a class="pill" id="fullDownloadLink" download>下载整期 MP3</a>
        <a class="pill" href="../feed.xml">RSS</a>
        <a class="pill" href="/x/">Daily X</a>
        <a class="pill" href="/github/">GitHub 精选</a>
      </nav>
    </header>

    <main class="workspace">
      <section class="card stage-shell">
        <div class="stage-header">
          <div class="meta-tags">
            <span class="tag live" id="segBadge"></span>
            <span class="tag" id="segCategory"></span>
            <span class="tag mono" id="tplBadge"></span>
          </div>
          <a class="source-link" id="sourceLink" target="_blank" rel="noopener noreferrer" style="display:none">查看一手来源 ↗</a>
        </div>

        <h2 class="stage-title" id="segTitle"></h2>

        <div class="video-stage" id="videoStage">
          <video id="videoPlayer" controls playsinline preload="metadata"></video>
        </div>

        <div class="courseware-frame" id="coursewareFrame">
          <div class="canvas-topbar">
            <div>
              <div class="canvas-eyebrow" id="canvasEyebrow"></div>
              <div class="canvas-headline" id="canvasHeadline"></div>
            </div>
            <div class="canvas-status">
              <span class="pulse-dot" id="pulseDot"></span>
              <span id="beatCounter">BEAT 1 / 1</span>
            </div>
          </div>

          <div class="canvas-body" id="canvasBody"></div>

          <div class="beat-banner">
            <div class="beat-caption-wrap">
              <span class="beat-pill" id="beatLabel"></span>
              <span class="beat-caption" id="beatCaption"></span>
            </div>
            <div class="beat-dots" id="beatDots"></div>
          </div>

          <div class="inspector-bar" id="inspectorBar">
            <span>💡 提示：点击画布中的任意模块可查看细节注释，点击下方节拍胶囊可直达该讲解位置。</span>
          </div>
        </div>

        <div class="player-deck">
          <div class="controls-row">
            <button class="btn primary" id="playBtn" type="button">▶ 开始播放</button>
            <button class="btn" id="prevBtn" type="button">上一章</button>
            <button class="btn" id="nextBtn" type="button">下一章</button>
            <button class="btn" id="prevBeatBtn" type="button">上一步课件</button>
            <button class="btn" id="nextBeatBtn" type="button">下一步课件</button>
            <button class="btn" id="speedBtn" type="button">1.0x</button>
            <span class="time-readout" id="timeReadout">00:00 / 00:00</span>
          </div>
          <div class="timeline-bar" id="timelineBar" role="slider" aria-label="整期播客进度条"></div>
          <audio id="audioPlayer" preload="auto"></audio>
        </div>

        <div class="facts" id="factsGrid"></div>
        <ul class="highlights" id="highlightsList"></ul>

        <details class="transcript-details" open>
          <summary>
            <span>本节同步口播文稿（点击任意一句可直接跳转，画布随之联动）</span>
            <span>展开 / 收起</span>
          </summary>
          <div class="transcript-body" id="transcriptBody"></div>
        </details>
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
      <span>快捷键：Space 播放/暂停 · ← / → 切换章节 · [ / ] 切换课件节拍 · 点击任意口播句跳转</span>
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
      const coursewareFrame = document.getElementById('coursewareFrame');
      const canvasBody = document.getElementById('canvasBody');
      const beatDots = document.getElementById('beatDots');
      const inspectorBar = document.getElementById('inspectorBar');
      const pulseDot = document.getElementById('pulseDot');

      const playBtn = document.getElementById('playBtn');
      const prevBtn = document.getElementById('prevBtn');
      const nextBtn = document.getElementById('nextBtn');
      const prevBeatBtn = document.getElementById('prevBeatBtn');
      const nextBeatBtn = document.getElementById('nextBeatBtn');
      const speedBtn = document.getElementById('speedBtn');
      const themeBtn = document.getElementById('themeBtn');
      const timeReadout = document.getElementById('timeReadout');
      const timelineBar = document.getElementById('timelineBar');
      const rundownList = document.getElementById('rundownList');

      const speeds = [1.0, 1.25, 1.5, 1.75];
      let speedIdx = 0;
      let currentIdx = 0;
      let currentBeatIdx = -1;
      let pendingSeekSec = null;
      let isPlaying = false;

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

      const tplLabels = {
        flow: 'ARCHIFY · 架构数据流',
        compare: 'OPENMOTION · 前后对比坍缩',
        matrix: 'COURSEWARE · 矩阵卡片',
        checklist: 'COURSEWARE · 行动清单',
        metrics: 'COURSEWARE · 实测指标',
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
      document.getElementById('modeBadge').textContent =
        ep.mode === 'hybrid' ? '新闻联播视听版' : (ep.mode === 'courseware' ? '交互课件同步版' : '纯语音版');
      document.getElementById('fullDownloadLink').href = ep.fullAudio.src;
      document.getElementById('rundownSummary').textContent = `${segs.length} 节 · ${fmt(totalSec)}`;
      document.getElementById('footerMeta').textContent =
        `选题池 ${ep.editorialReport.candidateCount} 条 → 严选 ${ep.editorialReport.selectedCount} 条 · 响度 ${ep.audioMetrics.integratedLufs || '-16'} LUFS · Schema v${ep.schemaVersion || 2}`;

      function updateThemeBtn() {
        const cur = document.documentElement.getAttribute('data-theme') || 'dark';
        themeBtn.textContent = cur === 'dark' ? '☀ 切换浅色' : '☾ 切换暗黑';
      }
      updateThemeBtn();
      themeBtn.addEventListener('click', () => {
        const cur = document.documentElement.getAttribute('data-theme') || 'dark';
        const next = cur === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', next);
        try { localStorage.setItem('mxhan-podcast-theme', next); } catch (_) {}
        updateThemeBtn();
      });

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
        const sbTag = seg.storyboard ? ` · ${seg.storyboard.beats?.length || 0} 步课件` : '';
        li.innerHTML = `
          <span class="idx-pill">${String(idx + 1).padStart(2, '0')}</span>
          <div>
            <div class="item-title">${escapeHtml(seg.title)}</div>
            <div class="item-sub">${escapeHtml(seg.category || seg.kind)}${escapeHtml(sbTag)}</div>
          </div>
          <span class="item-dur">${fmt(seg.durationSec)}</span>
        `;
        li.addEventListener('click', () => loadSegment(idx, true, 0));
        rundownList.appendChild(li);
      });

      function activeMedia() {
        return segs[currentIdx]?.type === 'video' ? videoEl : audioEl;
      }

      function setInspector(title, detail) {
        inspectorBar.innerHTML = `<span>🔎 <strong>${escapeHtml(title)}</strong>：${escapeHtml(detail || '暂无额外注释')}</span>`;
      }

      function buildFlowCanvas(sb) {
        const nodes = sb.nodes || [];
        const edges = sb.edges || [];
        const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));

        function edgePath(from, to) {
          const fx = from.x + from.w / 2;
          const fy = from.y + from.h / 2;
          const tx = to.x + to.w / 2;
          const ty = to.y + to.h / 2;
          const dx = tx - fx;
          const dy = ty - fy;

          let sx, sy, ex, ey;
          if (Math.abs(dx) >= Math.abs(dy)) {
            sx = dx >= 0 ? from.x + from.w : from.x;
            sy = fy;
            ex = dx >= 0 ? to.x : to.x + to.w;
            ey = ty;
            const mx = (sx + ex) / 2;
            return { d: `M ${sx} ${sy} C ${mx} ${sy}, ${mx} ${ey}, ${ex} ${ey}`, lx: mx, ly: (sy + ey) / 2 - 8 };
          } else {
            sx = fx;
            sy = dy >= 0 ? from.y + from.h : from.y;
            ex = tx;
            ey = dy >= 0 ? to.y : to.y + to.h;
            const my = (sy + ey) / 2;
            return { d: `M ${sx} ${sy} C ${sx} ${my}, ${ex} ${my}, ${ex} ${ey}`, lx: (sx + ex) / 2 + 10, ly: my };
          }
        }

        const edgeSvg = edges.map((e) => {
          const from = byId[e.from];
          const to = byId[e.to];
          if (!from || !to) return '';
          const p = edgePath(from, to);
          const pillW = Math.max(54, (e.label || '').length * 10 + 16);
          return `
            <path class="arch-edge" data-edge="${escapeHtml(e.id)}" d="${p.d}" marker-end="url(#arrowHead)" />
            ${e.label ? `
              <rect class="arch-edge-pill" data-edge-pill="${escapeHtml(e.id)}" x="${p.lx - pillW / 2}" y="${p.ly - 13}" width="${pillW}" height="19" rx="9" />
              <text class="arch-edge-label" data-edge-label="${escapeHtml(e.id)}" x="${p.lx}" y="${p.ly}" text-anchor="middle">${escapeHtml(e.label)}</text>
            ` : ''}
          `;
        }).join('');

        const nodeSvg = nodes.map((n) => `
          <g class="arch-node tone-${escapeHtml(n.tone || 'blue')}" data-node="${escapeHtml(n.id)}" tabindex="0" role="button" aria-label="${escapeHtml(n.label)}">
            <rect class="box" x="${n.x}" y="${n.y}" width="${n.w}" height="${n.h}" />
            <rect class="stripe" x="${n.x}" y="${n.y}" width="6" height="${n.h}" rx="3" />
            <text class="n-title" x="${n.x + 18}" y="${n.y + 32}">${escapeHtml(n.label)}</text>
            <text class="n-sub" x="${n.x + 18}" y="${n.y + 56}">${escapeHtml(n.sub || '')}</text>
          </g>
        `).join('');

        canvasBody.innerHTML = `
          <svg class="arch-svg" viewBox="0 0 860 355" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <marker id="arrowHead" markerWidth="9" markerHeight="9" refX="7" refY="3.5" orient="auto">
                <polygon points="0 0, 8 3.5, 0 7" fill="currentColor" style="color: var(--accent);" />
              </marker>
            </defs>
            ${edgeSvg}
            ${nodeSvg}
          </svg>
        `;

        canvasBody.querySelectorAll('.arch-node').forEach((el) => {
          const n = byId[el.dataset.node];
          const inspect = () => {
            canvasBody.querySelectorAll('.arch-node').forEach((o) => o.classList.remove('selected'));
            el.classList.add('selected');
            setInspector(n.label, n.detail || n.sub);
          };
          el.addEventListener('click', inspect);
          el.addEventListener('keydown', (e) => { if (e.key === 'Enter') inspect(); });
        });
      }

      function buildCompareCanvas(sb) {
        const kpisHtml = (sb.kpis || []).map((k) => `
          <div class="kpi-pill tone-${escapeHtml(k.tone || 'accent')}">
            <div class="kv">${escapeHtml(k.value)}</div>
            <div class="kl">${escapeHtml(k.label)}</div>
          </div>
        `).join('');

        const renderList = (items) => (items || []).map((it) => `
          <li class="c-item" data-title="${escapeHtml(it.label)}" data-detail="${escapeHtml(it.sub || '')}">
            <strong>${escapeHtml(it.label)}</strong>
            <span>${escapeHtml(it.sub || '')}</span>
          </li>
        `).join('');

        canvasBody.innerHTML = `
          <div class="compare-stage">
            ${kpisHtml ? `<div class="kpi-strip">${kpisHtml}</div>` : ''}
            <div class="compare-cols">
              <div class="compare-col before" data-col="before">
                <div class="compare-col-head">
                  <h4>${escapeHtml(sb.before?.title || '改造前')}</h4>
                  <span class="mini-badge">${escapeHtml(sb.before?.badge || 'Before')}</span>
                </div>
                <ul class="c-list">${renderList(sb.before?.items)}</ul>
              </div>
              <div class="compare-col after" data-col="after">
                <div class="compare-col-head">
                  <h4>${escapeHtml(sb.after?.title || '改造后')}</h4>
                  <span class="mini-badge">${escapeHtml(sb.after?.badge || 'After')}</span>
                </div>
                <ul class="c-list">${renderList(sb.after?.items)}</ul>
              </div>
            </div>
          </div>
        `;

        canvasBody.querySelectorAll('.c-item').forEach((el) => {
          el.addEventListener('click', () => setInspector(el.dataset.title, el.dataset.detail));
        });
      }

      function buildMatrixCanvas(sb) {
        canvasBody.innerHTML = `
          <div class="matrix-grid">
            ${(sb.cards || []).map((c) => `
              <div class="m-card tone-${escapeHtml(c.tone || 'blue')}" data-node="${escapeHtml(c.id)}">
                <div class="m-head">
                  <h4>${escapeHtml(c.title)}</h4>
                  <span class="mini-badge">${escapeHtml(c.badge || '')}</span>
                </div>
                <ul class="m-points">${(c.points || []).map((p) => `<li>${escapeHtml(p)}</li>`).join('')}</ul>
              </div>
            `).join('')}
          </div>
        `;
        const byId = Object.fromEntries((sb.cards || []).map((c) => [c.id, c]));
        canvasBody.querySelectorAll('.m-card').forEach((el) => {
          el.addEventListener('click', () => {
            const c = byId[el.dataset.node];
            setInspector(c.title, (c.points || []).join(' · '));
          });
        });
      }

      function buildChecklistCanvas(sb) {
        canvasBody.innerHTML = `
          <div class="check-stack">
            ${(sb.items || []).map((it) => `
              <div class="check-row" data-node="${escapeHtml(it.id)}">
                <div class="check-num">${escapeHtml(it.step || '01')}</div>
                <div>
                  <h4>${escapeHtml(it.title)}</h4>
                  <p>${escapeHtml(it.detail || '')}</p>
                </div>
                <span class="mini-badge">${escapeHtml(it.tag || '')}</span>
              </div>
            `).join('')}
          </div>
        `;
        const byId = Object.fromEntries((sb.items || []).map((it) => [it.id, it]));
        canvasBody.querySelectorAll('.check-row').forEach((el) => {
          el.addEventListener('click', () => {
            const it = byId[el.dataset.node];
            setInspector(it.title, it.detail);
          });
        });
      }

      function renderStoryboardSkeleton(seg) {
        const sb = seg.storyboard;
        currentBeatIdx = -1;
        if (!sb) {
          coursewareFrame.style.display = 'none';
          document.getElementById('tplBadge').style.display = 'none';
          return;
        }
        coursewareFrame.style.display = 'block';
        const tplBadge = document.getElementById('tplBadge');
        tplBadge.style.display = 'inline-flex';
        tplBadge.textContent = tplLabels[sb.template] || sb.template;

        document.getElementById('canvasEyebrow').textContent = sb.eyebrow || '';
        document.getElementById('canvasHeadline').textContent = sb.headline || seg.title;

        if (sb.template === 'flow') buildFlowCanvas(sb);
        else if (sb.template === 'compare') buildCompareCanvas(sb);
        else if (sb.template === 'matrix') buildMatrixCanvas(sb);
        else if (sb.template === 'checklist') buildChecklistCanvas(sb);
        else canvasBody.innerHTML = '';

        const beats = sb.beats || [];
        beatDots.innerHTML = '';
        beats.forEach((b, i) => {
          const btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'beat-btn';
          btn.textContent = `${i + 1}. ${b.label}`;
          btn.addEventListener('click', () => {
            const media = activeMedia();
            const targetSec = Math.max(0, Number(b.startSec || 0) + 0.05);
            pendingSeekSec = targetSec;
            applyBeatState(seg, i);
            if (media.readyState >= 1) {
              media.currentTime = Math.min(targetSec, Math.max(0, (media.duration || seg.durationSec) - 0.2));
              pendingSeekSec = null;
              syncUI();
            }
          });
          beatDots.appendChild(btn);
        });

        inspectorBar.innerHTML = `<span>💡 提示：点击画布中的任意节点可查看细节注释，播放音频时课件会随口播自动演进。</span>`;
        applyBeatState(seg, 0);
      }

      function applyBeatState(seg, beatIdx) {
        const sb = seg.storyboard;
        if (!sb || !sb.beats || !sb.beats.length) return;
        const clamped = Math.max(0, Math.min(sb.beats.length - 1, beatIdx));
        if (clamped === currentBeatIdx) return;
        currentBeatIdx = clamped;
        const beat = sb.beats[clamped];

        document.getElementById('beatCounter').textContent = `BEAT ${clamped + 1} / ${sb.beats.length}`;
        document.getElementById('beatLabel').textContent = beat.label || `步骤 ${clamped + 1}`;
        document.getElementById('beatCaption').textContent = beat.caption || '';

        Array.from(beatDots.children).forEach((el, i) => {
          el.classList.toggle('active', i === clamped);
        });

        const hiNodes = new Set(beat.highlightNodes || []);
        const hiEdges = new Set(beat.highlightEdges || []);

        if (sb.template === 'flow') {
          canvasBody.querySelectorAll('.arch-node').forEach((el) => {
            const id = el.dataset.node;
            const active = hiNodes.size === 0 || hiNodes.has(id);
            el.classList.toggle('active', hiNodes.has(id));
            el.classList.toggle('dim', hiNodes.size > 0 && !active);
          });
          canvasBody.querySelectorAll('.arch-edge').forEach((el) => {
            el.classList.toggle('active', hiEdges.has(el.dataset.edge));
          });
          canvasBody.querySelectorAll('.arch-edge-label').forEach((el) => {
            el.classList.toggle('active', hiEdges.has(el.dataset.edgeLabel));
          });
          canvasBody.querySelectorAll('.arch-edge-pill').forEach((el) => {
            el.classList.toggle('active', hiEdges.has(el.dataset.edgePill));
          });
        } else if (sb.template === 'compare') {
          const mode = beat.mode || 'both';
          const beforeCol = canvasBody.querySelector('[data-col="before"]');
          const afterCol = canvasBody.querySelector('[data-col="after"]');
          if (beforeCol && afterCol) {
            beforeCol.classList.toggle('focus', mode === 'before');
            beforeCol.classList.toggle('collapsed', mode === 'collapse' || mode === 'after');
            afterCol.classList.toggle('focus', mode === 'collapse' || mode === 'after');
            afterCol.classList.toggle('collapsed', mode === 'before');
          }
        } else if (sb.template === 'matrix' || sb.template === 'checklist') {
          const sel = sb.template === 'matrix' ? '.m-card' : '.check-row';
          canvasBody.querySelectorAll(sel).forEach((el) => {
            const id = el.dataset.node;
            el.classList.toggle('active', hiNodes.has(id));
            el.classList.toggle('dim', hiNodes.size > 0 && !hiNodes.has(id));
          });
        }
      }

      function syncBeatForTime(seg, curSec) {
        const beats = seg.storyboard?.beats;
        if (!beats || !beats.length) return;
        let found = 0;
        for (let i = 0; i < beats.length; i++) {
          if (curSec >= Number(beats[i].startSec || 0) - 0.08) {
            found = i;
          }
        }
        applyBeatState(seg, found);
      }

      function syncUI() {
        const seg = segs[currentIdx];
        if (!seg) return;
        const media = activeMedia();
        const cur = media.currentTime || 0;
        const globalPos = (segOffsets[currentIdx] || 0) + cur;
        timeReadout.textContent = `${fmt(globalPos)} / ${fmt(totalSec)}`;
        playBtn.textContent = media.paused ? '▶ 继续播放' : '⏸ 暂停播放';
        pulseDot.classList.toggle('playing', !media.paused);

        segFillEls.forEach(({ barSeg, fill }, i) => {
          barSeg.classList.toggle('done', i < currentIdx);
          if (i < currentIdx) fill.style.width = '100%';
          else if (i > currentIdx) fill.style.width = '0%';
          else {
            const pct = seg.durationSec ? Math.min(100, (cur / seg.durationSec) * 100) : 0;
            fill.style.width = `${pct.toFixed(2)}%`;
          }
        });

        syncBeatForTime(seg, cur);

        const cueEls = document.querySelectorAll('#transcriptBody .cue');
        cueEls.forEach((el) => {
          const st = Number(el.dataset.start);
          const ed = Number(el.dataset.end);
          el.classList.toggle('active', cur >= st && cur <= ed + 0.15);
        });
      }

      function renderStage(seg, idx) {
        document.getElementById('segBadge').textContent =
          `第 ${idx + 1} / ${segs.length} 节 · ${seg.type === 'video' ? '视频插播' : '课件播报'} · ${fmt(seg.durationSec)}`;
        document.getElementById('segCategory').textContent = seg.category || seg.kind;
        document.getElementById('segTitle').textContent = seg.title;

        renderStoryboardSkeleton(seg);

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
          srcLink.textContent = `一手来源：${seg.sourceLabel || seg.sourceUrl} ↗`;
          srcLink.style.display = 'inline-flex';
        } else {
          srcLink.style.display = 'none';
        }

        const tBody = document.getElementById('transcriptBody');
        if (seg.cues && seg.cues.length) {
          tBody.innerHTML = seg.cues.map((c) =>
            `<span class="cue" data-start="${c.startSec}" data-end="${c.endSec}">${escapeHtml(c.text)}</span>`
          ).join(' ');
          tBody.querySelectorAll('.cue').forEach((el) => {
            el.addEventListener('click', () => {
              const target = Number(el.dataset.start || 0) + 0.05;
              const m = activeMedia();
              if (m.readyState >= 1) {
                m.currentTime = target;
                syncUI();
              } else {
                loadSegment(currentIdx, true, target);
              }
            });
          });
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

      function jumpBeat(delta) {
        const seg = segs[currentIdx];
        const beats = seg?.storyboard?.beats || [];
        if (!beats.length) return;
        const targetIdx = Math.max(0, Math.min(beats.length - 1, currentBeatIdx + delta));
        const targetSec = Math.max(0, Number(beats[targetIdx].startSec || 0) + 0.05);
        pendingSeekSec = targetSec;
        applyBeatState(seg, targetIdx);
        const media = activeMedia();
        if (media.readyState >= 1) {
          media.currentTime = Math.min(targetSec, Math.max(0, (media.duration || seg.durationSec) - 0.2));
          pendingSeekSec = null;
          syncUI();
        }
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
      prevBeatBtn.addEventListener('click', () => jumpBeat(-1));
      nextBeatBtn.addEventListener('click', () => jumpBeat(1));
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
        else if (e.key === '[') jumpBeat(-1);
        else if (e.key === ']') jumpBeat(1);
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
