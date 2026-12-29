"""Add one Skill and its catalog entry to the shared public repository."""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from catalog_build import build_skill, check_name, inspect_path, read_text, render_index, require, skill_files
from catalog_io import INDEX, NAME, REPO, check_skill, parse_index
from share_check import check_public_text

WEB = f"https://github.com/{REPO}"
REMOTE = WEB + ".git"
MAIN = "refs/heads/main"


def prepare(source, stage, *, title=None, keywords=None, requires=None):
    """Freeze only permitted UTF-8 files. Never execute or modify the source."""
    source = Path(source).expanduser().absolute()
    name = source.name
    check_name(name)
    require(re.fullmatch(NAME, name) and len(name) <= 64, "请用小写英文、数字和短横线命名目录")
    require(inspect_path(source), "请选择单个 Skill 目录")
    files = skill_files(source, require_metadata=False)
    texts = {rel: read_text(path) for rel, path in files.items()}
    if "skill.json" not in texts:
        heading = next((line[2:].strip() for line in texts["SKILL.md"].splitlines()
                        if line.startswith("# ") and line[2:].strip()), name)
        title = title or heading
        meta = dict(title=title, version="1.0.0", keywords=keywords or [title], requires=requires or [])
        texts["skill.json"] = json.dumps(meta, indent=2, ensure_ascii=False) + "\n"
    else:
        require(all(v is None for v in (title, keywords, requires)),
                "已有 skill.json，请直接使用其中的元数据或修改临时副本")
    folder = stage / name
    for rel, text in texts.items():
        check_public_text(rel, text)
        dest = folder / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(text.encode("utf-8"))
    record = check_skill(build_skill(folder))
    # JSON escapes in the source can become plain text in the published catalog.
    check_public_text(INDEX, json.dumps(record, ensure_ascii=False, indent=2))
    payload = {record["path"] + "/" + rel: (folder / rel).read_bytes() for rel in record["files"]}
    return record, payload


def extend_index(data, record):
    items = parse_index(data)
    for existing in items:
        if existing["name"] == record["name"]:
            require(existing == record, "同名 Skill 内容不同，已保留原件。请为新 Skill 另取名称")
            return None
    updated = render_index(items + [record]).encode("utf-8")
    parse_index(updated)
    return updated


def bundle(source, *, index, output, **metadata):
    """Prepare a fresh, minimal set of files for an authenticated GitHub connector."""
    output = Path(output).expanduser().absolute()
    require(Path(source).expanduser().resolve() not in output.resolve().parents, "输出目录须在源目录外")
    with TemporaryDirectory() as tmp:
        record, payload = prepare(source, Path(tmp), **metadata)
        index = Path(index)
        require(not inspect_path(index), "需要最新的 skills-index.json 文件")
        updated = extend_index(index.read_bytes(), record)
        require(updated is not None, "索引已有完全相同的记录，请核对远端文件，无需重复提交")
        payload[INDEX] = updated
        output.mkdir(exist_ok=False)
        for rel, content in payload.items():
            dest = output / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        return dict(status="prepared", name=record["name"], directory=str(output), files=sorted(payload))


def git(root, operation, *args, data=None):
    env = os.environ.copy()
    for key in ("GIT_DIR", "GIT_COMMON_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE",
                "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE"):
        env.pop(key, None)
    env.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never")
    try:
        result = subprocess.run(["git", operation, *args], cwd=root, input=data, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"Git {operation} 超时，请核对 main 后再试") from None
    if result.returncode:
        hint = {
            "commit-tree": "请检查本机 Git 提交身份，或用 GitHub 连接器提交",
            "push": "请检查自己的 GitHub 写权限和 Git 登录状态，或改用有写权限的连接器",
            "clone": "请检查网络以及 GitHub 是否可访问",
        }.get(operation, "请核实仓库状态和网络连接")
        raise RuntimeError(f"Git {operation} 失败。{hint}")
    return result.stdout


def make_commit(repo, base, name, payload):
    # No checkout, clean filters, downloaded scripts or changes in the user's working tree.
    git(repo, "read-tree", base)
    entries = []
    for path, content in sorted(payload.items()):
        blob = git(repo, "hash-object", "-w", "--stdin", data=content).strip()
        entries.append(b"100644 " + blob + b"\t" + path.encode("ascii") + b"\0")
    git(repo, "update-index", "-z", "--index-info", data=b"".join(entries))
    changed = git(repo, "diff", "--cached", "--name-only", "-z", base).decode().split("\0")
    require(set(changed) - {""} == set(payload), "提交文件范围异常，已停止")
    tree = git(repo, "write-tree").decode().strip()
    return git(repo, "commit-tree", tree, "-p", base, "-m", f"Add Skill {name}").decode().strip()


def publish(source, *, remote=REMOTE, push=False, **metadata):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        record, files = prepare(source, root / "input", **metadata)
        name, path = record["name"], record["path"]
        info = dict(name=name, version=record["version"], files=sorted([INDEX, *files]))
        if not push:
            return dict(info, status="preview", keywords=record["keywords"], requires=record["requires"])
        # Only tests pass a local repository. CLI publishing always targets REMOTE.
        require(remote == REMOTE or Path(remote).is_absolute() and Path(remote).is_dir(),
                "目标仓库不受支持")
        for attempt in range(3):
            repo = root / f"repo-{attempt}"
            git(root, "clone", "--no-checkout", "--no-tags", "--depth=1", "--single-branch",
                "--branch", "main", "--", remote, str(repo))
            if remote == REMOTE:
                require(git(repo, "remote", "get-url", "--push", "--all", "origin").decode().strip()
                        == REMOTE, "Git 配置重定向了推送地址，请使用 GitHub 连接器")
            base = git(repo, "rev-parse", "HEAD").decode().strip()
            updated = extend_index(git(repo, "show", f"{base}:{INDEX}"), record)
            tracked = git(repo, "ls-tree", "-r", "-z", "--name-only", base, "--", path)
            if updated is None:
                require(set(tracked.decode().split("\0")) - {""} == set(files) and
                        all(git(repo, "show", f"{base}:{p}").replace(b"\r\n", b"\n") == data
                            for p, data in files.items()), "远端文件与索引不一致，已停止")
                return dict(info, status="unchanged", commit=base, url=f"{WEB}/tree/{base}/{path}")
            require(not tracked, "远端已有同名目录，已停止")
            commit = make_commit(repo, base, name, {**files, INDEX: updated})
            try:
                git(repo, "push", "origin", f"{commit}:{MAIN}")
            except RuntimeError:
                # A concurrent addition can advance main. Rebuild from its new tip, never force.
                head = git(repo, "ls-remote", "--exit-code", "origin", MAIN).split()[0].decode()
                if head == base or attempt == 2:
                    raise
                if head != commit:
                    continue
            head = git(repo, "ls-remote", "--exit-code", "origin", MAIN).split()[0].decode()
            if head == commit:
                return dict(info, status="published", commit=commit, url=f"{WEB}/tree/{commit}/{path}")
        raise RuntimeError("main 在发布期间多次更新，请核对最新索引后重试")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="One directory containing SKILL.md")
    parser.add_argument("--title", help="Display title when generating missing skill.json")
    parser.add_argument("--keyword", dest="keywords", action="append", help="Repeat for matching phrases")
    parser.add_argument("--require", dest="requires", action="append", help="Repeat for dependencies")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--push", action="store_true", help=f"Publish directly to {REPO} main")
    mode.add_argument("--bundle", type=Path, help="Write only the files needed by a GitHub connector")
    parser.add_argument("--index", type=Path, help="Current skills-index.json for --bundle")
    args = parser.parse_args(argv)
    if bool(args.bundle) != bool(args.index):
        parser.error("--bundle and --index must be given together")
    meta = dict(title=args.title, keywords=args.keywords, requires=args.requires)
    try:
        if args.bundle:
            result = bundle(args.source, output=args.bundle, index=args.index, **meta)
        else:
            result = publish(args.source, push=args.push, **meta)
    except (OSError, RuntimeError, ValueError) as error:
        result = dict(status="error", message=str(error))
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] == "error")


if __name__ == "__main__":
    sys.exit(main())
