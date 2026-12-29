"""The index must describe the publishable files, including on Windows."""

import hashlib
import json
import stat
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "router" / "chassis-skills" / "scripts"))
import catalog_build as index


class IndexTests(unittest.TestCase):
    def test_committed_index_matches_sources(self):
        content = index.build()
        self.assertEqual(content, (index.ROOT / "skills-index.json").read_text(encoding="utf-8"))
        self.assertEqual(content, index.build())
        catalog = json.loads(content)
        self.assertEqual(catalog["schema_version"], 1)
        names = [skill["name"] for skill in catalog["skills"]]
        self.assertEqual(names, sorted(names))
        for item in catalog["skills"]:
            root = index.ROOT / item["path"]
            self.assertEqual(root / "SKILL.md", index.ROOT / item["entry"])
            files = {
                path.relative_to(root).as_posix(): hashlib.sha256(
                    path.read_bytes().replace(b"\r\n", b"\n")
                ).hexdigest()
                for path in root.rglob("*") if path.is_file()
            }
            self.assertEqual(item["files"], files)

    def test_wrong_name_and_multiline_description_are_rejected(self):
        template = "---\nname: demo\ndescription: {}\n---\nInstructions\n"
        self.assertEqual(index.header(template.format("One line"), "demo"), "One line")
        with self.assertRaises(ValueError):
            index.header(template.format("One line"), "another")
        with self.assertRaises(ValueError):
            index.header(template.format("|\n  More text"), "demo")

    def test_bad_metadata_cannot_silently_enter_index(self):
        meta = dict(title="Example", version="1.0.0", keywords=["speed"], requires=[])
        index.check_metadata(meta, "demo")
        for change in (dict(title=""), dict(version="1.2"), dict(keywords=[]),
                       dict(keywords=["CAN", "can"]), dict(requires="MATLAB"), dict(extra=1)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                index.check_metadata({**meta, **change}, "demo")

    def test_unsafe_names_are_rejected(self):
        for name in ("..", ".private", "x/y", "x\\y", "aux.md", "COM1.m", "a.", "a:b"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                index.check_name(name)

    def test_crlf_checkout_matches_lf_digest_input(self):
        with patch.object(Path, "read_bytes", return_value=b"text\r\nmore\r\n"):
            self.assertEqual(index.read_text(Path("x.md")), "text\nmore\n")
        for content in (b"bad\rline", b"\xef\xbb\xbftext", b"bin\x00data"):
            with patch.object(Path, "read_bytes", return_value=content), self.assertRaises(ValueError):
                index.read_text(Path("x.md"))

    def test_links_and_oversized_files_are_rejected(self):
        attrs = dict(st_mode=stat.S_IFREG, st_nlink=1, st_size=1)
        for change in (dict(st_mode=stat.S_IFLNK), dict(st_nlink=2),
                       dict(st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT),
                       dict(st_file_attributes=stat.FILE_ATTRIBUTE_HIDDEN),
                       dict(st_size=index.MAX_BYTES + 1)):
            info = SimpleNamespace(**{**attrs, **change})
            with self.subTest(change=change), patch.object(Path, "lstat", return_value=info):
                with self.assertRaises(ValueError):
                    index.inspect_path(Path("example.py"))

    def test_reject_data_before_opening_any_file(self):
        root = Path("demo")
        children = [root / "SKILL.md", root / "skill.json", root / "recording.blf"]
        with patch.object(Path, "iterdir", return_value=children), \
             patch.object(index, "inspect_path", return_value=False), \
             patch.object(index, "read_text") as reader:
            with self.assertRaisesRegex(ValueError, "Unexpected file"):
                index.build_skill(root)
            reader.assert_not_called()


if __name__ == "__main__":
    unittest.main()
