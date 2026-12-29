"""Build the public skills-index.json from reviewed text files (Python 3.9+)."""

import argparse
import hashlib
import json
import re
import stat
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "LLLJSSJL/chassis_control_skills"
MAX_BYTES = 2 * 1024 * 1024
MAX_FILES = 128
EXTENSIONS = {
    "scripts": {".m", ".py", ".ps1", ".sh", ".js"},
    "references": {".md"},
}
REQUIRED = {"SKILL.md", "skill.json"}
RESERVED = {"CON", "PRN", "AUX", "NUL"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inspect_path(path):
    """Reject links, Windows junctions and hidden files before traversal."""
    info = path.lstat()
    attrs = getattr(info, "st_file_attributes", 0)
    require(not stat.S_ISLNK(info.st_mode) and
            not attrs & (stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_HIDDEN)
            and not path.name.startswith("."), f"Hidden path or link: {path}")
    if stat.S_ISDIR(info.st_mode):
        return True
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"Unsafe file: {path}")
    require(0 < info.st_size <= MAX_BYTES, f"File empty or over 2 MiB: {path}")
    return False


def check_name(name):
    base = name.split(".")[0].upper()
    require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*", name)
            and not name.endswith(".") and base not in RESERVED
            and not re.fullmatch(r"(COM|LPT)[1-9]", base), f"Unsafe path component: {name}")


def skill_files(root):
    pending, files = [root], {}
    while pending:
        folder = pending.pop()
        seen = set()
        for item in sorted(folder.iterdir()):
            check_name(item.name)
            key = item.name.lower()
            require(key not in seen, f"Case collision: {item}")
            seen.add(key)
            relative = item.relative_to(root)
            name = relative.as_posix()
            area = relative.parts[0]
            if inspect_path(item):
                require(name == "agents" or area in EXTENSIONS, f"Unexpected directory: {item}")
                pending.append(item)
                continue
            allowed = name in REQUIRED or name == "agents/openai.yaml" or (
                len(relative.parts) > 1 and item.suffix in EXTENSIONS.get(area, set())
            )
            require(allowed, f"Unexpected file: {item}")
            files[name] = item
            require(len(files) <= MAX_FILES, f"Over {MAX_FILES} files in {root}")
    require(REQUIRED <= files.keys(), f"Missing SKILL.md or skill.json in {root}")
    return files


def read_text(path):
    text = path.read_bytes().replace(b"\r\n", b"\n").decode("utf-8")
    require(not text.startswith("\ufeff") and "\0" not in text and "\r" not in text,
            f"Expected UTF-8 without BOM and LF or CRLF line endings: {path}")
    return text


def header(text, name):
    # Keep the shared front matter intentionally simple. No YAML dependency.
    lines = text.splitlines()
    require(lines and lines[0] == "---" and "---" in lines[1:], f"{name}: missing front matter")
    fields = {}
    end = lines.index("---", 1)
    for line in lines[1:end]:
        key, _, value = line.partition(":")
        if key not in ("name", "description"):
            continue
        value = value.strip()
        require(key not in fields and value and not value.startswith((">", "|")),
                f"{name}: expected one single-line {key}")
        if value.startswith('"'):
            value = json.loads(value)
        elif value.startswith("'") and value.endswith("'"):
            value = value[1:-1].replace("''", "'")
        require(value.strip() and "\n" not in value and "\r" not in value,
                f"{name}: invalid {key}")
        fields[key] = value
    require(fields.get("name") == name, f"{name}: name must match the folder")
    require("description" in fields and len(fields["description"]) <= 1024,
            f"{name}: expected description of 1 to 1024 characters")
    require(any(line.strip() for line in lines[end + 1:]), f"{name}: missing instructions")
    return fields["description"]


def check_metadata(meta, name):
    require(isinstance(meta, dict) and set(meta) == {"title", "version", "keywords", "requires"},
            f"{name}: skill.json requires exactly title, version, keywords and requires")
    require(isinstance(meta["version"], str)
            and re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", meta["version"]),
            f"{name}: expected version X.Y.Z")
    for key in ("title", "keywords", "requires"):
        values = [meta[key]] if key == "title" else meta[key]
        require(isinstance(values, list) and (values or key == "requires")
                and all(isinstance(s, str) and s.strip() == s and s and s.isprintable() for s in values),
                f"{name}: invalid {key}")
        require(len(set(s.casefold() for s in values)) == len(values), f"{name}: duplicate {key}")


def build_skill(folder):
    name = folder.name
    check_name(name)
    require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) and len(name) <= 64,
            f"Invalid skill name: {name}")
    files = skill_files(folder)
    hashes = {}
    for rel, path in sorted(files.items()):
        # Match the router's normalized content on both LF and CRLF checkouts.
        text = read_text(path)
        hashes[rel] = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if rel == "skill.json":
            meta = json.loads(text)
            check_metadata(meta, name)
        if rel == "SKILL.md":
            description = header(text, name)
    return {
        "name": name, "title": meta["title"], "version": meta["version"],
        "description": description, "keywords": meta["keywords"], "requires": meta["requires"],
        "path": f"skills/{name}", "entry": f"skills/{name}/SKILL.md", "files": hashes,
    }


def build(root=ROOT):
    skills = root / "skills"
    require(inspect_path(skills), f"Missing directory: {skills}")
    records = []
    for folder in sorted(skills.iterdir(), key=lambda path: path.name):
        require(inspect_path(folder), f"Expected a skill folder: {folder}")
        records.append(build_skill(folder))
    require(records, "No skills found")
    index = {"schema_version": 1, "repository": REPOSITORY, "skills": records}
    result = json.dumps(index, indent=2, ensure_ascii=False) + "\n"
    require(len(result.encode("utf-8")) <= MAX_BYTES, "Index exceeds 2 MiB")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the committed index is stale")
    args = parser.parse_args()
    target = ROOT / "skills-index.json"
    try:
        result = build()
        try:
            require(not inspect_path(target), f"Expected a regular file: {target}")
        except FileNotFoundError:
            if args.check:
                raise
        if args.check:
            require(read_text(target) == result, "Index differs. Run python tools/build_index.py")
            print("Index matches all Skill files.")
        else:
            with target.open("w", encoding="utf-8", newline="\n") as stream:
                stream.write(result)
            print("Wrote skills-index.json")
    except (OSError, ValueError) as error:
        print(f"Index error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
