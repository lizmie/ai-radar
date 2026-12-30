"""只用标准库和测试数据检查筛选、增量、失败保护以及网页快照。"""

import io
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import update as radar


def sample(term, cutoff):
    descriptions = {
        "image": "AI image upscaler", "speech": "Speech recognition engine",
        "video": "AI video editor", "notes": "AI note-taking app",
        "local": "Local LLM engine", "code": "Open-source coding agent",
    }
    key = next(k for k, terms in radar.QUERIES.items() if term in terms)
    start = list(radar.QUERIES).index(key) * 100
    return [dict(id=start+i, full_name=f"demo/{key}-{i}", language="Python", size=500,
                 archived=False, disabled=False, private=False, fork=False, license=None,
                 description=descriptions[key], stargazers_count=1000-i,
                 pushed_at=datetime.now(timezone.utc).isoformat()) for i in range(1, 17)]


class RadarTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(radar.BEIJING)
        self.first = radar.collect({"tools": [], "seen": []}, self.now, sample, lambda _: True)

    def test_difference_and_return(self):
        self.assertTrue(all(t["new"] and t["delta"] is None for t in self.first["tools"]))
        self.first["tools"][0]["stars"] -= 10
        self.first["tools"][1]["stars"] += 2
        self.first["seen"].append(7)
        second = radar.collect(self.first, self.now, sample, lambda r: r["id"] not in (6, 106))
        tools = {t["id"]: t for t in second["tools"]}
        self.assertEqual([tools[i]["delta"] for i in (1, 2, 3, 7)], [10, -2, 0, None])
        self.assertFalse(tools[7]["new"])
        self.assertTrue(tools[107]["new"])
        self.assertIn(6, second["seen"])
        self.assertIsNone(tools[1]["license"])

    def test_backups_are_checked_and_do_not_count_as_seen(self):
        def overlapping(term, cutoff):
            rows = sample(term, cutoff)
            if term in radar.QUERIES["image"]:
                # 图片候选中的备选也是语音类的第 1 名，短名重复也只能使用一次。
                rows[7].update(id=101, full_name="demo/speech-1")
                rows[9]["full_name"] = "other/SPEECH-2"
            return rows

        pools, stats = radar.candidate_pools(self.now - radar.MAX_AGE, overlapping,
                                              lambda r: r["id"] not in {1, 9})
        all_rows = [r for pool in pools.values() for r in pool]
        self.assertTrue(all(s["verified"] >= 12 for s in stats.values()))
        self.assertEqual(len({r["id"] for r in all_rows}), 72)
        self.assertEqual(len({r["full_name"].split("/")[1].lower() for r in all_rows}), 72)
        self.assertNotIn(9, {r["id"] for r in all_rows})
        self.assertEqual(pools["speech"][0]["id"], 101)
        self.assertEqual(len(self.first["seen"]), 36)
        self.assertNotIn(7, self.first["seen"])
        self.assertNotIn("candidateStats", radar.web_data(self.first))

    def test_drop_in_candidates_still_fills_cards(self):
        limited = lambda *args: sample(*args)[:12]
        reduced = radar.collect(self.first, self.now, limited, lambda r: r["id"] % 100 > 3)
        self.assertEqual(len(reduced["tools"]), 36)
        self.assertTrue(all(s["verified"] == 9 for s in reduced["candidateStats"].values()))
        self.assertTrue(all(t["new"] for t in reduced["tools"] if t["id"] % 100 > 6))
        with self.assertRaises(ValueError):
            radar.collect(self.first, self.now, limited, lambda r: r["id"] % 100 > 7)

    def test_topic_alone_does_not_qualify(self):
        base = sample("topic:local-llm", None)[0]
        for text in ("Run LLMs on any cloud provider", "Share prompts for local LLMs",
                     "An agent with optional local AI support", "Local LLM inference tutorial"):
            repo = {**base, "topics": ["local-llm", "local-ai"], "description": text}
            self.assertFalse(radar.eligible(repo, "local", self.now - radar.MAX_AGE))
        for text in ("Run open models locally on your own PC", "Local LLM inference on CPUs"):
            self.assertTrue(radar.eligible({**base, "description": text}, "local", self.now - radar.MAX_AGE))
        for key, text in [
            ("notes", "Turn books into skills to apply knowledge across AI agents."),
            ("code", "Stock market data for AI coding assistants"),
            ("video", "A non-AI tutorial about video editing"),
        ]:
            self.assertFalse(radar.eligible({**base, "description": text}, key, self.now - radar.MAX_AGE))

    def test_timezone(self):
        workflow = (radar.ROOT / ".github/workflows/radar.yml").read_text(encoding="utf-8")
        self.assertRegex(workflow, r"""(?m)^    - cron: ['"]23 7 \* \* \*['"]\n      timezone: "Asia/Shanghai"$""")
        self.assertIn("  workflow_dispatch:", workflow)

    def test_noise_and_retirement(self):
        repo = sample("topic:note-taking", None)[0]
        for change in (dict(archived=True), dict(fork=True), dict(pushed_at="2001-01-01T00:00:00Z"),
                       dict(description="Plain text notes"), dict(description="AI note-taking tutorial"),
                       dict(full_name="demo/awesome-notes"), dict(full_name="bad/../link")):
            self.assertFalse(radar.eligible({**repo, **change}, "notes", self.now - radar.MAX_AGE))
        with patch.object(radar, "request", return_value="Install. This repo is no longer actively maintained."):
            self.assertFalse(radar.documented(repo))

    def test_bad_response(self):
        page = dict(total_count=6, incomplete_results=False, items=[{"id": i} for i in range(6)])
        for change in (dict(total_count=7), dict(incomplete_results=True), dict(items=[]),
                       dict(items=[{"id": 1}]*6)):
            with self.assertRaises(ValueError):
                radar.parse_page(io.StringIO(json.dumps({**page, **change})))

    def test_failure_keeps_files(self):
        with tempfile.TemporaryDirectory(dir=radar.ROOT) as tmp:
            root = Path(tmp)
            (root / "site").mkdir()
            (root / "archive").mkdir()
            old = root / "archive" / "old.json"
            self.first["updatedAt"] = "2020-01-01T00:00:00+08:00"
            old.write_text(json.dumps(self.first), encoding="utf-8")
            site = root / "site" / "data.js"
            site.write_bytes(b"previous")
            before = old.read_bytes()
            for query in (lambda *_: [], lambda *args: sample(*args)[:5]):
                with self.assertRaises(ValueError):
                    radar.update(root, query, lambda _: True)
            with self.assertRaises(TimeoutError):
                radar.update(root, query=unittest.mock.Mock(side_effect=TimeoutError))
            self.assertEqual(site.read_bytes(), b"previous")
            self.assertEqual(old.read_bytes(), before)
            self.assertEqual(list(old.parent.iterdir()), [old])

    def test_text_and_publication(self):
        payload = '</script><b>" & \u2028\u2029'
        self.first["tools"][0]["description"] = payload
        data = radar.web_data(self.first)
        self.assertNotIn("<", data)
        self.assertEqual(json.loads(data.split(" = ", 1)[1][:-2])["tools"][0]["description"], payload)
        latest = max((radar.ROOT / "archive").glob("*.json"))
        actual = json.loads(latest.read_text(encoding="utf-8"))
        radar.validate(actual)
        site = radar.ROOT / "site"
        self.assertEqual(radar.web_data(actual), (site / "data.js").read_text(encoding="utf-8"))
        for filename in ["index.html", "zh.js", "style.css", "app.js", "icons.svg", "sky.svg"]:
            self.assertGreater((site / filename).stat().st_size, 0)


if __name__ == "__main__":
    unittest.main(buffer=True)
