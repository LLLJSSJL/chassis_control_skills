"""Offline integration checks. No external accounts, user caches or MATLAB needed."""

import copy
import hashlib
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "router" / "chassis-skills" / "scripts"))
import catalog_io as io
import hub


class HubTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cache = Path(tmp.name)
        self.index = json.loads((ROOT / io.INDEX).read_text(encoding="utf-8"))
        self.skill = next(s for s in self.index["skills"] if s["name"] == "hfut-library")
        self.entry = self.skill["entry"]
        self.remote = {}
        self.calls = []
        self.original_fetch = io.fetch
        mock = patch.object(io, "fetch", side_effect=self.fetch)
        mock.start()
        self.addCleanup(mock.stop)

    def fetch(self, path):
        self.calls.append(path)
        if path in self.remote:
            val = self.remote[path]
            if isinstance(val, Exception):
                raise val
            return val
        if path == io.INDEX:
            return json.dumps(self.index).encode()
        return (ROOT / path).read_bytes().replace(b"\r\n", b"\n")

    def cli(self, *args):
        return hub.run(hub.parse_args(["--cache-dir", str(self.cache), *args]))

    def new_version(self):
        self.skill["version"] = "1.1.0"
        for name in ("SKILL.md", "skill.json"):
            rel = self.skill["path"] + "/" + name
            content = (ROOT / rel).read_bytes().replace(b"\r\n", b"\n")
            updated = content + b"\n" if name == "SKILL.md" else content.replace(b"1.0.0", b"1.1.0")
            self.remote[rel] = updated
            self.skill["files"][name] = hashlib.sha256(updated).hexdigest()

    def test_query_stays_local_and_reads_no_packages(self):
        out = self.cli("search", "查询文献 secret-query")
        self.assertEqual(out["candidates"][0]["name"], "hfut-library")
        self.assertNotIn("secret-query", str(out))
        self.assertEqual(self.cli("resolve", "查论文并用 BLF 画图")["status"], "choose")
        self.assertEqual(self.cli("resolve", "给我一个甜点食谱")["status"], "no_match")
        self.assertEqual(self.calls, [io.INDEX])

    def test_selected_only_and_repeat_without_network(self):
        first = self.cli("resolve", "查几篇论文")
        self.assertEqual(first["package"], "downloaded")
        self.assertEqual(set(self.calls), {io.INDEX} | {
            self.skill["path"] + "/" + p for p in self.skill["files"]})
        self.assertTrue(Path(first["entry"]).is_file())
        self.calls.clear()
        self.assertEqual(self.cli("get", "hfut-library")["package"], "hit")
        self.assertEqual(self.cli("--offline", "get", "hfut-library")["entry"], first["entry"])
        self.assertEqual(self.calls, [])
        self.cli("--refresh", "get", "hfut-library")
        self.assertEqual(self.calls, [io.INDEX])

    def test_offline_cold_and_local_checkout(self):
        with self.assertRaises(io.Unavailable):
            self.cli("--offline", "list")
        out = self.cli("--local", "resolve", "采集日志 run.blf 和 dbc 画图")
        self.assertEqual(out["package"], "local")
        self.assertEqual(out["name"], "blf-to-matlab-plot")
        self.assertEqual(self.calls, [])
        self.assertEqual(list(self.cache.iterdir()), [])

    def test_expiry_and_stale_index_fallback(self):
        self.cli("get", "hfut-library")
        self.remote[io.INDEX] = io.Unavailable("offline")
        os.utime(self.cache / "chassis-cache-v1" / io.INDEX, (1, 1))
        out = self.cli("get", "hfut-library")
        self.assertEqual(out["index_source"], "stale")
        self.assertTrue(out["warnings"])
        self.remote[io.INDEX] = b"{}"
        self.assertEqual(self.cli("--refresh", "list")["index_source"], "stale")
        self.assertEqual(self.cli("--offline", "get", "hfut-library")["package"], "hit")

    def test_update_and_rollback_on_failed_download(self):
        first = self.cli("get", "hfut-library")
        prior = Path(first["entry"])
        before = prior.read_bytes()
        self.new_version()
        listed = self.cli("--refresh", "list")
        item = next(s for s in listed["skills"] if s["name"] == "hfut-library")
        self.assertTrue(item["update_available"])
        self.assertEqual(item["cached_version"], "1.0.0")
        expected = self.remote[self.entry]
        for failure in (io.Unavailable("offline"), b"wrong hash"):
            self.remote[self.entry] = failure
            out = self.cli("get", "hfut-library")
            self.assertEqual(out["package"], "fallback")
            self.assertEqual(out["requested_version"], "1.1.0")
            self.assertEqual(out["version"], "1.0.0")
            self.assertTrue(out["warnings"])
        self.assertEqual(self.cli("--offline", "get", "hfut-library")["entry"], first["entry"])
        self.remote[self.entry] = expected
        last = self.cli("get", "hfut-library")
        self.assertEqual(last["version"], "1.1.0")
        self.assertEqual(Path(last["entry"]).read_bytes(), expected)
        self.assertNotEqual(last["entry"], first["entry"])
        self.assertEqual(prior.read_bytes(), before)

    def test_bad_first_download_never_activated(self):
        self.remote[self.entry] = b"bad package"
        with self.assertRaises(io.Invalid):
            self.cli("get", "hfut-library")
        self.assertFalse(any(self.cache.rglob("SKILL.md")))
        with self.assertRaises(io.Unavailable):
            self.cli("--offline", "get", "hfut-library")

    def test_refresh_if_uncached_skill_changed_after_index_lookup(self):
        self.cli("list")
        self.new_version()
        result = self.cli("get", "hfut-library")
        self.assertEqual(result["version"], "1.1.0")
        self.assertEqual(self.calls.count(io.INDEX), 2)
        self.assertEqual(result["index_source"], "github")

    def test_cache_isolated_from_existing_files(self):
        existing = self.cache / io.INDEX
        existing.write_bytes(b"user project")
        self.cli("--refresh", "list")
        self.assertEqual(existing.read_bytes(), b"user project")

    def test_partial_response_uses_alternate_endpoint(self):
        from http.client import IncompleteRead
        from io import BytesIO
        with patch.object(io, "urlopen", side_effect=[IncompleteRead(b"x"), BytesIO(b"abc")]) as request:
            self.assertEqual(self.original_fetch(io.INDEX), b"abc")
            self.assertEqual(request.call_count, 2)

    def test_modified_cache_not_replaced_or_executed(self):
        entry = Path(self.cli("get", "hfut-library")["entry"])
        entry.write_bytes(b"local edits")
        with self.assertRaises(io.Invalid):
            self.cli("get", "hfut-library")
        self.assertEqual(entry.read_bytes(), b"local edits")

    def test_invalid_name_or_path(self):
        for path in ("../escape", "scripts/../../x.py", "scripts/CON.py", "C:/x.py",
                     "scripts/a.bat", r"scripts\foo.m", "/abs", "scripts/foo.py?query"):
            item = copy.deepcopy(self.skill)
            item["files"][path] = "0" * 64
            with self.subTest(path=path), self.assertRaises(io.Invalid):
                io.check_skill(item)
        with self.assertRaises(io.Invalid):
            self.cli("get", "../invalid")


if __name__ == "__main__":
    unittest.main()
