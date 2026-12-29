"""Build the public skills-index.json from local Skill files (Python 3.9+)."""

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "router" / "chassis-skills" / "scripts"))
from catalog_build import build, inspect_path, read_text, require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the committed index is stale")
    args = parser.parse_args()
    target = ROOT / "skills-index.json"
    try:
        result = build(ROOT)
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
