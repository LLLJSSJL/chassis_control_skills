"""Read the fixed public catalog and cache only verified Skill packages."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import stat
from tempfile import NamedTemporaryFile, TemporaryDirectory
import time
from urllib.request import Request, urlopen

REPO = "LLLJSSJL/chassis_control_skills"
RAW = f"https://raw.githubusercontent.com/{REPO}/main/"
INDEX = "skills-index.json"
TTL = 24 * 60 * 60
LIMIT = 2 * 1024 * 1024
NAME = r"[a-z0-9]+(?:-[a-z0-9]+)*"
VERSION = r"[0-9]+\.[0-9]+\.[0-9]+"
SUFFIXES = {"scripts": {".py", ".m", ".ps1", ".sh", ".js"}, "references": {".md"}}


class Invalid(ValueError):
    """Malformed catalog, unsafe path or invalid file contents."""


class Unavailable(OSError):
    """Network or offline cache miss."""


def check_location(base, path):
    """Reject redirected paths, including Windows junctions on Python 3.9."""
    current = base
    for part in path.relative_to(base).parts:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            break
        attrs = getattr(info, "st_file_attributes", 0)
        if stat.S_ISLNK(info.st_mode) or attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise Invalid(f"拒绝链接或重定向目录 {current}")


def safe_path(path):
    parts = path.split("/")
    for part in parts:
        if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", part)
                or part.endswith(".")
                or re.fullmatch(r"(?i)con|prn|aux|nul|com[1-9]|lpt[1-9]", part.split(".")[0])):
            raise Invalid(f"不支持此相对路径 {path!r}")
    if path in {"SKILL.md", "skill.json", "agents/openai.yaml"}:
        return
    if len(parts) < 2 or Path(path).suffix.lower() not in SUFFIXES.get(parts[0], ()):
        raise Invalid(f"未支持的文件类型 {path!r}")


def check_skill(item):
    if not isinstance(item, dict):
        raise Invalid("Skill 记录必须为对象")
    for key in ("name", "version", "title", "description", "path", "entry"):
        if not isinstance(item.get(key), str) or not item[key].strip():
            raise Invalid(f"缺少有效字段 {key}")
    name = item["name"]
    if not re.fullmatch(NAME, name) or len(name) > 64 or not re.fullmatch(VERSION, item["version"]):
        raise Invalid("Skill 名称或版本格式无效")
    if name in {"con", "prn", "aux", "nul"} or re.fullmatch(r"(com|lpt)[1-9]", name):
        raise Invalid("不支持的目录名")
    if item["path"] != f"skills/{name}" or item["entry"] != f"skills/{name}/SKILL.md":
        raise Invalid("入口与 Skill 名称不符")
    for key in ("requires", "keywords"):
        if not isinstance(item.get(key), list) or not all(isinstance(v, str) and v.strip() for v in item[key]):
            raise Invalid(f"无效字段 {key}")
    files = item.get("files")
    if not item["keywords"] or not isinstance(files, dict) or not {"SKILL.md", "skill.json"} <= files.keys():
        raise Invalid("需要关键词、说明和文件清单")
    if len(files) > 128 or len({k.lower() for k in files}) != len(files):
        raise Invalid("文件太多或存在同名文件")
    for path, digest in files.items():
        safe_path(path)
        if not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
            raise Invalid("文件校验值格式错误")
    return item


def parse_index(data):
    if len(data) > LIMIT:
        raise Invalid("索引过大")
    obj = json.loads(data.decode("utf-8"))
    if not isinstance(obj, dict) or obj.get("schema_version") != 1 or obj.get("repository") != REPO:
        raise Invalid("不支持的索引版本或来源")
    skills = obj.get("skills")
    if not isinstance(skills, list) or not skills:
        raise Invalid("没有可用的 Skill")
    names = {check_skill(s)["name"] for s in skills}
    if len(names) != len(skills):
        raise Invalid("Skill 名称重复")
    return skills


def fetch(path):
    """Only fixed public endpoints. No query text, file uploads or credentials."""
    urls = [RAW + path, f"https://api.github.com/repos/{REPO}/contents/{path}?ref=main"]
    for url in urls:
        try:
            req = Request(url, headers={"User-Agent": "chassis-skills/1.0",
                                        "Accept": "application/vnd.github.raw+json"})
            with urlopen(req, timeout=8) as response:
                payload = response.read(LIMIT + 1)
            if len(payload) > LIMIT:
                raise Invalid(f"文件超过 2 MiB 限制 {path}")
            return payload
        except (OSError, HTTPException, EOFError) as err:
            reason = str(err)
    raise Unavailable(f"无法获取 {path}，{reason}")


def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        out.write(data)
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def normalized(data, digest, name):
    data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    if len(data) > LIMIT or sha256(data).hexdigest() != digest:
        raise Invalid(f"校验失败 {name}，请刷新索引后重试")
    return data


def verify(folder, item):
    if not folder.is_dir() or folder.is_symlink():
        raise Invalid(f"找不到可用目录 {folder}")
    files = set()
    pending = [folder]
    while pending:
        for p in pending.pop().iterdir():
            check_location(p.parent, p)
            if p.is_dir():
                pending.append(p)
            elif not p.is_file() or p.stat().st_size > 2 * LIMIT:
                raise Invalid(f"文件类型或大小不符合要求 {p}")
            else:
                files.add(p.relative_to(folder).as_posix())
    if files != set(item["files"]):
        raise Invalid(f"目录文件与清单不符 {folder}，请保留原件并改用新的缓存目录")
    for rel, digest in item["files"].items():
        normalized((folder / rel).read_bytes(), digest, rel)


def fingerprint(item):
    return sha256(json.dumps(item["files"], sort_keys=True).encode()).hexdigest()[:16]


class Catalog:
    def __init__(self, root, *, offline=False, refresh=False, local=None):
        self.base = Path(root).expanduser().resolve()
        self.root = self.base / "chassis-cache-v1"
        self.offline = offline
        self.local = local
        self.warnings = []
        self.skills, self.source = self._load(refresh)
        self.by_name = {item["name"]: item for item in self.skills}

    def _load(self, refresh):
        if self.local is not None:
            return parse_index((self.local / INDEX).read_bytes()), "local"
        index = self.root / INDEX
        check_location(self.base, index)
        saved = None
        if index.is_file():
            try:
                saved = parse_index(index.read_bytes())
            except ValueError as err:
                if self.offline:
                    raise
                self.warnings.append(f"缓存索引无效，重新获取。{err}")
        if self.offline:
            if saved is None:
                raise Unavailable("没有缓存索引，请先联网运行 list，或从完整仓库以 --local 运行")
            return saved, "offline"
        if saved and not refresh and 0 <= time.time() - index.stat().st_mtime < TTL:
            return saved, "cache"
        try:
            data = fetch(INDEX)
            skills = parse_index(data)
        except (Unavailable, ValueError) as err:
            if not saved:
                raise
            self.warnings.append(f"未能刷新，沿用上次有效索引。{err}")
            return saved, "stale"
        write_atomic(index, data)
        return skills, "github"

    def _marker(self, item):
        marker = self.root / "last-good" / (item["name"] + ".json")
        if self.local is None:
            check_location(self.base, marker)
        return marker

    def _previous(self, item):
        marker = self._marker(item)
        if self.local is not None or not marker.is_file():
            return None
        try:
            old = check_skill(json.loads(marker.read_text(encoding="utf-8")))
            return old if old["name"] == item["name"] else None
        except ValueError:
            return None

    def summary(self, item):
        info = {key: item[key] for key in ("name", "title", "version", "description", "requires", "entry")}
        old = self._previous(item)
        info["cached_version"] = old["version"] if old else None
        info["update_available"] = bool(old and (old["version"] != item["version"]
                                                 or fingerprint(old) != fingerprint(item)))
        return info

    def _folder(self, item):
        folder = self.root / "packages" / item["name"] / (item["version"] + "-" + fingerprint(item))
        check_location(self.base, folder)
        return folder

    def _download(self, item, folder):
        if self.offline or self.source == "stale":
            raise Unavailable("目标版本尚未缓存，联网后重新获取")
        folder.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=folder.parent, prefix=".staging-") as stage:
            temp = Path(stage)

            def save(rel):
                data = fetch(item["path"] + "/" + rel)
                data = normalized(data, item["files"][rel], rel)
                out = temp / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_bytes(data)

            with ThreadPoolExecutor(max_workers=4) as pool:
                list(pool.map(save, item["files"]))
            verify(temp, item)
            try:
                temp.rename(folder)
            except OSError:
                if not folder.is_dir():
                    raise
                verify(folder, item)  # Another client may have finished first.

    def materialize(self, name, *, retry=True):
        if name not in self.by_name:
            raise Invalid(f"索引中没有 {name}，请用 list 查看名称")
        item = self.by_name[name]
        requested = item["version"]
        if self.local is not None:
            folder = self.local / item["path"]
            check_location(self.local, folder)
            state = "local"
        else:
            folder = self._folder(item)
            state = "hit"
            if not folder.exists():
                try:
                    self._download(item, folder)
                    state = "downloaded"
                except (Unavailable, Invalid) as err:
                    # A publish between reading the manifest and fetching files
                    # can change main. Retry only once, with a new manifest.
                    if retry and not self.offline and self.source != "stale":
                        self.skills, self.source = self._load(True)
                        self.by_name = {s["name"]: s for s in self.skills}
                        newer = self.by_name.get(name)
                        if not newer:
                            raise Invalid("此 Skill 已从最新索引移除") from err
                        if newer != item:
                            self.warnings.append("远端文件清单已变化，已刷新索引并重新核验")
                            return self.materialize(name, retry=False)
                    old = self._previous(item)
                    if not old or self._folder(old) == folder:
                        raise
                    item = old
                    folder = self._folder(old)
                    state = "fallback"
                    self.warnings.append(f"未取得目标版本，改用上次已核验的版本。{err}")
        verify(folder, item)
        if state in ("downloaded", "hit") and self._previous(item) != item:
            write_atomic(self._marker(item), json.dumps(item, ensure_ascii=False).encode())
        return {"name": name, "version": item["version"], "requested_version": requested,
                "package": state, "entry": str(folder / "SKILL.md"), "requires": item["requires"]}
