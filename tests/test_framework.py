"""Unit tests for configurable profiles, source ingestion, selector, pronunciation, and duration gates."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from podcast_studio.pipeline import validate_episode_durations
from podcast_studio.profile import load_profile
from podcast_studio.selector import select_candidates
from podcast_studio.site import build_episode_page, build_root_redirect_and_rss
from podcast_studio.sources import collect_sources, load_rss_feed
from podcast_studio.storyboard import resolve_storyboard_beats, validate_storyboard
from podcast_studio.tts import apply_pronunciation_map

REPO_ROOT = Path(__file__).resolve().parents[1]


class PodcastFrameworkTests(unittest.TestCase):
    def test_profiles_are_valid(self) -> None:
        ai_profile = load_profile(REPO_ROOT / "config/profiles/ai-daily.json")
        self.assertEqual(ai_profile["profileId"], "ai-daily")
        self.assertEqual(ai_profile["editorial"]["minItemDurationSec"], 30)
        self.assertEqual(ai_profile["editorial"]["maxItemDurationSec"], 180)
        self.assertEqual(ai_profile["editorial"]["maxTotalDurationSec"], 1200)

        crypto_profile = load_profile(REPO_ROOT / "config/profiles/crypto-macro.example.json")
        self.assertEqual(crypto_profile["profileId"], "crypto-macro-example")

        kol_profile = load_profile(REPO_ROOT / "config/profiles/kol-radar.json")
        self.assertEqual(kol_profile["profileId"], "kol-radar")
        self.assertGreaterEqual(len(kol_profile["interests"]["watchlist"]), 20)

        dx_profile = load_profile(REPO_ROOT / "config/profiles/daily-x.json")
        self.assertEqual(dx_profile["profileId"], "daily-x")
        gh_profile = load_profile(REPO_ROOT / "config/profiles/github-trending.json")
        self.assertEqual(gh_profile["profileId"], "github-trending")

        mk_profile = load_profile(REPO_ROOT / "config/profiles/markets-finance.json")
        self.assertEqual(mk_profile["profileId"], "markets-finance")
        self.assertEqual(mk_profile["show"]["theme"], "markets-gold")

    def test_profile_extends_overlay_and_env_expansion(self) -> None:
        overlay = load_profile(REPO_ROOT / "config/profiles/personal-overlay.example.json")
        self.assertEqual(overlay["profileId"], "my-markets-exclusive")
        self.assertEqual(overlay["show"]["theme"], "markets-gold")
        by_id = {s["id"]: s for s in overlay["sources"]}
        self.assertIn("us-hk-market-feed", by_id)
        self.assertTrue(by_id["personal-trading-exclusive"]["enabled"])
        self.assertTrue(by_id["personal-trading-exclusive"]["exclusive"])

    def test_custom_json_source_and_selector_filtering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            items_file = Path(tmp) / "macro.json"
            items_file.write_text(
                json.dumps(
                    {
                        "items": [
                            {
                                "id": "m1",
                                "title": "美联储最新利率决议与通胀预期拆解",
                                "summary": "围绕本次点阵图变化与降息路径，梳理对科技股与债券收益率的实际影响。" * 3,
                                "whyItMatters": "直接决定未来两个季度美元流动性预期。",
                                "tags": ["美联储", "利率"],
                            },
                            {
                                "id": "m2",
                                "title": "某某币十倍喊单空投教程",
                                "summary": "快冲",
                            },
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            profile = {
                "profileId": "macro-test",
                "interests": {"focusKeywords": ["美联储", "利率"], "excludePatterns": ["喊单", "空投教程"]},
                "editorial": {"maxItems": 5},
                "sources": [
                    {
                        "id": "local-macro",
                        "type": "json_items",
                        "enabled": True,
                        "weight": 1.0,
                        "config": {"path": str(items_file)},
                    }
                ],
            }
            items = collect_sources(profile, "2026-12-10")
            self.assertEqual(len(items), 2)
            selected, rejected = select_candidates(items, profile)
            self.assertEqual([s.id for s in selected], ["m1"])
            self.assertEqual([r.id for r in rejected], ["m2"])
            self.assertIn("excluded_by_pattern", rejected[0].score_reasons)

    def test_json_items_preserves_exclusive_metrics_and_optional_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            items_file = Path(tmp) / "exclusive.json"
            items_file.write_text(
                json.dumps(
                    {
                        "schemaVersion": 1,
                        "items": [
                            {
                                "id": "ex1",
                                "title": "专属策略复盘：严控回撤与仓位纪律",
                                "summary": "围绕三轨模拟盘与跨市场观察池，梳理今日仓位压降与风控过闸记录。" * 2,
                                "whyItMatters": "检验交易纪律是否落地执行。",
                                "category": "专属炒股",
                                "tags": ["风控门禁", "仓位"],
                                "exclusive": True,
                                "metrics": {"positionRatioPct": 19.53, "holdingCount": 6},
                            },
                            {
                                "id": "ex2",
                                "title": "继承源级别专属标记的策略观察",
                                "summary": "当单个条目未显式写 exclusive 字段时，继承数据源的 exclusive 配置。" * 2,
                                "whyItMatters": "降低外部导出器接入成本。",
                                "metrics": {"winRatePct": 57.1},
                            },
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            profile = {
                "profileId": "exclusive-test",
                "interests": {"focusKeywords": ["风控门禁", "仓位"], "excludePatterns": []},
                "editorial": {"maxItems": 5},
                "sources": [
                    {
                        "id": "missing-optional-feed",
                        "type": "json_items",
                        "enabled": True,
                        "optional": True,
                        "weight": 1.0,
                        "config": {"path": str(Path(tmp) / "does-not-exist.json")},
                    },
                    {
                        "id": "personal-trading-exclusive",
                        "type": "json_items",
                        "enabled": True,
                        "exclusive": True,
                        "weight": 1.5,
                        "config": {"path": str(items_file)},
                    },
                ],
            }
            items = collect_sources(profile, "2026-12-11")
            self.assertEqual(len(items), 2)
            self.assertTrue(all(it.exclusive for it in items))
            self.assertEqual(items[0].metrics["positionRatioPct"], 19.53)
            self.assertEqual(items[0].metrics["holdingCount"], 6)
            self.assertEqual(items[0].metrics["sourceWeight"], 1.5)
            self.assertEqual(items[1].metrics["winRatePct"], 57.1)

            selected, rejected = select_candidates(items, profile)
            self.assertEqual(len(selected), 2)
            self.assertEqual(rejected, [])
            self.assertIn("exclusive_source", selected[0].score_reasons)
            self.assertTrue(selected[0].to_dict()["exclusive"])

    def test_site_renders_exclusive_segment_badge(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site_root = Path(tmp)
            ep_dir = site_root / "20261211"
            manifest = {
                "profileId": "markets-finance",
                "date": "2026-12-11",
                "mode": "courseware",
                "title": "财经理财专属测试",
                "summary": "测试专属徽章透传",
                "show": {
                    "title": "财经理财",
                    "subtitle": "副标题",
                    "theme": "markets-gold",
                    "language": "zh-CN",
                    "siteBaseUrl": "https://mxhan.com/podcast",
                },
                "editorialReport": {"candidateCount": 3, "selectedCount": 1},
                "audioMetrics": {"totalDurationSec": 120.0, "integratedLufs": "-16.0"},
                "fullAudio": {"src": "./media/full.mp3", "durationSec": 120.0, "bytes": 12345},
                "segments": [
                    {
                        "id": "t1",
                        "kind": "topic",
                        "type": "audio",
                        "title": "三轨模拟盘复盘",
                        "exclusive": True,
                        "metrics": {"positionRatioPct": 19.53},
                        "src": "./media/01.mp3",
                        "durationSec": 60.0,
                        "spokenText": "内容",
                        "cues": [],
                    }
                ],
            }
            page = build_episode_page(manifest, ep_dir)
            html = page.read_text(encoding="utf-8")
            self.assertIn('"exclusive": true', html)
            self.assertIn("exclusive-tag", html)

    def test_pronunciation_map_word_boundaries(self) -> None:
        out = apply_pronunciation_map(
            "OpenSpec 用 CLI 和 MCP 接入 CI 流程，不会误伤 SPECIAL。",
            {"OpenSpec": "Open Spec", "CLI": "C L I", "MCP": "M C P", "CI": "C I"},
        )
        self.assertIn("Open Spec", out)
        self.assertIn("C L I", out)
        self.assertIn("M C P", out)
        self.assertIn("C I", out)
        self.assertIn("SPECIAL", out)

    def test_duration_gate_rules(self) -> None:
        cfg = {"minItemDurationSec": 30, "maxItemDurationSec": 180, "maxTotalDurationSec": 1200}
        good = [
            {"id": "intro", "kind": "intro", "durationSec": 25.0},
            {"id": "t1", "kind": "topic", "durationSec": 65.0},
            {"id": "t2", "kind": "topic", "durationSec": 140.0},
        ]
        self.assertEqual(validate_episode_durations(good, 650.0, cfg), [])

        bad = [
            {"id": "t_short", "kind": "topic", "durationSec": 22.0},
            {"id": "t_long", "kind": "topic", "durationSec": 195.0},
        ]
        errs = validate_episode_durations(bad, 1250.0, cfg)
        self.assertEqual(len(errs), 3)

    def test_site_and_rss_generation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site_root = Path(tmp)
            ep_dir = site_root / "20261210"
            manifest = {
                "profileId": "ai-daily",
                "date": "2026-12-10",
                "mode": "audio-only",
                "title": "测试期次",
                "summary": "测试摘要",
                "show": {"title": "MXHan AI 日播", "subtitle": "副标题", "language": "zh-CN", "siteBaseUrl": "https://mxhan.com/podcast"},
                "editorialReport": {"candidateCount": 30, "selectedCount": 1},
                "audioMetrics": {"totalDurationSec": 620.0, "integratedLufs": "-16.0"},
                "fullAudio": {"src": "./media/full.mp3", "durationSec": 620.0, "bytes": 123456},
                "segments": [
                    {"id": "t1", "kind": "topic", "type": "audio", "title": "话题一", "src": "./media/01.mp3", "durationSec": 60.0, "spokenText": "内容", "cues": []}
                ],
            }
            page = build_episode_page(manifest, ep_dir)
            self.assertTrue(page.is_file())
            self.assertIn("测试期次", page.read_text(encoding="utf-8"))
            build_root_redirect_and_rss([manifest], site_root)
            self.assertTrue((site_root / "index.html").is_file())
            rss = (site_root / "feed.xml").read_text(encoding="utf-8")
            self.assertIn("<enclosure url=\"https://mxhan.com/podcast/20261210/media/full.mp3\"", rss)

    def test_storyboard_validation_and_cue_resolution(self) -> None:
        sb = {
            "scenes": [
                {"type": "hero", "cueStart": 0, "cueEnd": 0, "title": "开场"},
                {"type": "media", "cueStart": 1, "cueEnd": 1, "image": "./assets/a.png"},
            ]
        }
        self.assertEqual(validate_storyboard("seg1", sb), [])
        cues = [
            {"startSec": 0.1, "endSec": 5.0, "text": "a"},
            {"startSec": 5.0, "endSec": 12.0, "text": "b"},
        ]
        resolved = resolve_storyboard_beats(sb, cues, 12.5)
        self.assertIsNotNone(resolved)
        self.assertEqual(resolved["scenes"][0]["startSec"], 0.0)
        self.assertEqual(resolved["scenes"][1]["startSec"], 5.0)
        self.assertEqual(resolved["scenes"][1]["endSec"], 12.5)

        bad_errs = validate_storyboard("bad", {"scenes": [{"type": "unknown"}]})
        self.assertGreaterEqual(len(bad_errs), 1)

    def test_rss_source_rejects_non_http_schemes(self) -> None:
        with self.assertRaises(ValueError):
            load_rss_feed(
                {"id": "evil", "type": "rss_feed", "config": {"url": "file:///etc/passwd"}},
                "2026-12-10",
            )

    def test_safe_xml_rejects_xxe_doctype(self) -> None:
        from podcast_studio.sources import _parse_safe_xml

        xxe = b'<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><rss/>'
        with self.assertRaises(ValueError):
            _parse_safe_xml(xxe)


if __name__ == "__main__":
    unittest.main()
