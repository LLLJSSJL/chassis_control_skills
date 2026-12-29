"""Exercise actual Git pushes using disposable, file-only repositories."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "router" / "chassis-skills" / "scripts"))
import publish
from catalog_build import build
from catalog_io import Catalog
from matching import match_skills


@unittest.skipUnless(shutil.which("git"), "Git is required for offline publishing tests")
class PublishTests(unittest.TestCase):
    name = "wheel-speed-check"
    description = "检查轮速数据是否有效。"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.remote = self.root / "remote.git"
        self.source = self.root / "source" / self.name
        self.metadata = {
            "title": "轮速检查", "keywords": ["轮速检查", "wheel speed"],
            "requires": ["Python 3.9+"],
        }

        # Ignore inherited repository, identity, credentials, hooks and URL rewrites.
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
        env.update(
            HOME=str(self.root), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
            GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0",
            GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.invalid",
            GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.invalid",
            GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="core.autocrlf", GIT_CONFIG_VALUE_0="false",
        )
        isolated = patch.dict(os.environ, env, clear=True)
        isolated.start()
        self.addCleanup(isolated.stop)
        offline = patch("socket.socket.connect", side_effect=AssertionError("Network disabled"))
        offline.start()
        self.addCleanup(offline.stop)

        seed = self.root / "seed"
        self.git(self.root, "init", "--bare", "-b", "main", str(self.remote))
        self.git(self.root, "init", "-b", "main", str(seed))
        shutil.copytree(ROOT / "skills", seed / "skills", ignore=shutil.ignore_patterns(".git"))
        shutil.copyfile(ROOT / "skills-index.json", seed / "skills-index.json")
        self.git(seed, "add", "skills", "skills-index.json")
        self.git(seed, "commit", "-m", "Seed offline catalog")
        self.git(seed, "push", str(self.remote), "main")
        self.initial = self.head()

    @staticmethod
    def git(cwd, *args):
        return subprocess.run(
            ["git", *args], cwd=cwd, check=True, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=30,
        ).stdout

    def head(self):
        return self.git(self.remote, "rev-parse", "refs/heads/main").decode().strip()

    def write_source(self, with_metadata=True):
        (self.source / "scripts").mkdir(parents=True)
        document = (
            f"---\nname: {self.name}\ndescription: {self.description}\n---\n"
            "# 轮速检查\n使用 scripts/check.py 检查轮速数据。\n"
        )
        (self.source / "SKILL.md").write_bytes(document.encode("utf-8"))
        (self.source / "scripts" / "check.py").write_bytes(b"def valid(x):\n    return x >= 0\n")
        if with_metadata:
            data = json.dumps(dict(self.metadata, version="1.0.0"), ensure_ascii=False, indent=2)
            (self.source / "skill.json").write_bytes((data + "\n").encode("utf-8"))

    def snapshot(self):
        return {p.relative_to(self.source).as_posix(): p.read_bytes()
                for p in self.source.rglob("*") if p.is_file()}

    def submit(self, push=True, **options):
        return publish.publish(self.source, remote=str(self.remote), push=push, **options)

    def assert_published(self, result, original):
        head = self.head()
        self.assertEqual(result["status"], "published")
        self.assertEqual(result["name"], self.name)
        self.assertEqual(result["commit"], head)
        self.assertEqual(self.git(self.remote, "rev-parse", head + "^").decode().strip(), self.initial)
        self.assertEqual(self.snapshot(), original)

        path = "skills/" + self.name
        files = {"SKILL.md", "scripts/check.py", "skill.json"}
        changed = self.git(self.remote, "diff", "--name-only", self.initial, head)
        self.assertEqual(set(changed.decode().splitlines()),
                         {"skills-index.json"} | {f"{path}/{f}" for f in files})
        before = json.loads(self.git(self.remote, "show", self.initial + ":skills-index.json"))
        after = json.loads(self.git(self.remote, "show", head + ":skills-index.json"))
        added = [s for s in after["skills"] if s["name"] == self.name]
        self.assertEqual(len(added), 1)
        record = added[0]
        after["skills"].remove(record)
        self.assertEqual(after, before)
        self.assertEqual(record["path"], path)
        self.assertEqual(record["entry"], path + "/SKILL.md")
        self.assertEqual(record["description"], self.description)
        self.assertEqual(set(record["files"]), files)
        for rel in files:
            content = self.git(self.remote, "show", f"{head}:{path}/{rel}").replace(b"\r\n", b"\n")
            self.assertEqual(record["files"][rel], hashlib.sha256(content).hexdigest())
            if rel == "skill.json":
                meta = json.loads(content)
                for key, value in self.metadata.items():
                    self.assertEqual(meta[key], value)
                self.assertEqual(meta["version"], record["version"])
                self.assertEqual(meta, {key: record[key] for key in meta})
            else:
                self.assertEqual(content, original[rel])

    def test_preview_leaves_all_remote_refs_and_source_unchanged(self):
        self.write_source()
        original = self.snapshot()
        refs = self.git(self.remote, "show-ref")
        result = self.submit(push=False)
        self.assertEqual(result["status"], "preview")
        self.assertEqual(result["name"], self.name)
        self.assertEqual(self.git(self.remote, "show-ref"), refs)
        self.assertEqual(self.snapshot(), original)

    def test_add_once_then_reject_conflicting_content(self):
        self.write_source()
        original = self.snapshot()
        self.assert_published(self.submit(), original)
        head = self.head()
        repeated = self.submit()
        self.assertEqual(repeated["status"], "unchanged")
        self.assertEqual(repeated["name"], self.name)
        self.assertEqual(self.head(), head)
        (self.source / "scripts" / "check.py").write_bytes(b"def valid(x):\n    return x > 0\n")
        with self.assertRaises((ValueError, RuntimeError)):
            self.submit()
        self.assertEqual(self.head(), head)

    def test_generate_metadata_only_in_published_copy(self):
        self.write_source(with_metadata=False)
        original = self.snapshot()
        self.assert_published(self.submit(**self.metadata), original)
        self.assertFalse((self.source / "skill.json").exists())

    def test_unsupported_file_cannot_publish_a_partial_skill(self):
        self.write_source()
        (self.source / "scripts" / "data.bin").write_bytes(b"\x00\x01")
        refs = self.git(self.remote, "show-ref")
        with self.assertRaises((ValueError, RuntimeError)):
            self.submit()
        self.assertEqual(self.git(self.remote, "show-ref"), refs)

    def test_connector_bundle_resolves_and_preserves_originals(self):
        self.write_source(with_metadata=False)
        original = self.snapshot()
        directory = self.root / "for-connector"
        index = ROOT / "skills-index.json"
        result = publish.bundle(self.source, index=index, output=directory, **self.metadata)
        self.assertEqual(result["status"], "prepared")
        self.assertEqual(set(result["files"]), {
            "skills-index.json", f"skills/{self.name}/SKILL.md",
            f"skills/{self.name}/skill.json", f"skills/{self.name}/scripts/check.py",
        })
        catalog = Catalog(self.root, local=directory)
        self.assertIn(self.name, [m["name"] for m in match_skills("帮我做轮速检查", catalog.skills)])
        entry = catalog.materialize(self.name)
        self.assertEqual(Path(entry["entry"]).read_bytes(), original["SKILL.md"])
        shutil.copytree(ROOT / "skills", directory / "skills", dirs_exist_ok=True)
        self.assertEqual(build(directory), (directory / index.name).read_text(encoding="utf-8"))
        with self.assertRaises(FileExistsError):
            publish.bundle(self.source, index=index, output=directory)
        self.assertEqual(self.snapshot(), original)
        self.assertEqual(self.head(), self.initial)

    def test_decoded_secrets_never_reach_git(self):
        self.write_source()
        path = self.source / "skill.json"
        data = json.loads(path.read_bytes())
        data["title"] = "密码=无效测试值"
        path.write_bytes(json.dumps(data, ensure_ascii=True).encode())
        with patch.object(publish, "git") as command, self.assertRaisesRegex(ValueError, "明文凭据"):
            self.submit()
        command.assert_not_called()

    def test_concurrent_additions_are_both_searchable(self):
        self.write_source()
        other = self.source.parent / "gear-check"
        other.mkdir()
        (other / "SKILL.md").write_bytes(
            b"---\nname: gear-check\ndescription: Validate the current gear\n---\n# Gear check\n"
        )
        run = publish.git
        other_heads = []

        def race(root, operation, *args, **kwargs):
            if operation == "push" and not other_heads:
                with patch.object(publish, "git", run):
                    first = publish.publish(other, push=True, remote=str(self.remote))
                    other_heads.append(first["commit"])
            return run(root, operation, *args, **kwargs)

        with patch.object(publish, "git", side_effect=race):
            result = self.submit()
        self.assertEqual(result["status"], "published")
        self.assertEqual(self.git(self.remote, "rev-parse", "main^").decode().strip(), other_heads[0])
        items = json.loads(self.git(self.remote, "show", "main:skills-index.json"))["skills"]
        hits = match_skills("轮速检查 Gear check", items)
        self.assertTrue({"gear-check", self.name} <= {h["name"] for h in hits})


if __name__ == "__main__":
    unittest.main()
