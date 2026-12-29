"""Search the public Skill catalog and prepare a verified entry for an agent."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from catalog_io import Catalog
from matching import match_skills


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    default = os.environ.get("CHASSIS_SKILLS_CACHE") or "~/.cache/chassis-control-skills"
    parser.add_argument("--cache-dir", default=default, help="Private, writable cache directory")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--offline", action="store_true", help="Never use the network")
    source.add_argument("--refresh", action="store_true", help="Check the index now, ignoring the 24h TTL")
    source.add_argument("--local", action="store_true", help="Read this full repository without network or cache")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="Show versions, requirements and available updates")
    commands.add_parser("get", help="Fetch one named Skill or reuse its verified copy").add_argument("name")
    commands.add_parser("search", help="Rank candidates without downloading Skill files").add_argument("query")
    commands.add_parser("resolve", help="Prepare a unique match, otherwise return candidates").add_argument("query")
    return parser.parse_args(argv)


def run(args):
    local = Path(__file__).resolve().parents[3] if args.local else None
    cat = Catalog(args.cache_dir, offline=args.offline, refresh=args.refresh, local=local)
    result = {"index_source": cat.source, "warnings": cat.warnings}
    if args.command == "list":
        return dict(result, status="ok", skills=[cat.summary(s) for s in cat.skills])
    if args.command == "get":
        name = args.name
    else:
        hits = match_skills(args.query, cat.skills)
        if not hits:
            return dict(result, status="no_match", candidates=[])
        if args.command == "search" or len(hits) > 1:
            candidates = [dict(cat.summary(cat.by_name[h["name"]]), **h) for h in hits]
            return dict(result, status="ok" if args.command == "search" else "choose", candidates=candidates)
        name = hits[0]["name"]
        result["matched"] = hits[0]["matched"]
    package = cat.materialize(name)
    result["index_source"] = cat.source
    return dict(result, status="ready", **package)


def main(argv=None):
    args = parse_args(argv)
    try:
        result = run(args)
    except (OSError, ValueError) as err:
        result = {"status": "error", "message": str(err)}
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["status"] == "error" else 0


if __name__ == "__main__":
    sys.exit(main())
