"""Database tooling: validate migrations.

usage: python scripts/dbtool.py check [--sign]
"""
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIG = ROOT / "migrations"


def digest() -> str:
    h = hashlib.sha256()
    for p in sorted(MIG.glob("*.sql")):
        h.update(p.name.encode())
        h.update(p.read_bytes())
    return h.hexdigest()


def check() -> list[str]:
    errors = []
    files = sorted(MIG.glob("*.sql"))
    for i, p in enumerate(files, start=1):
        if not re.fullmatch(r"\d{4}_[a-z0-9_]+\.sql", p.name):
            errors.append(f"{p.name}: bad file name")
        elif int(p.name[:4]) != i:
            errors.append(f"{p.name}: expected number {i:04d}")
        text = p.read_text()
        if "-- migrate:up" not in text or "-- migrate:down" not in text:
            errors.append(f"{p.name}: needs -- migrate:up and -- migrate:down")
    return errors


def main(argv: list[str]) -> int:
    if not argv or argv[0] != "check":
        print(__doc__.strip())
        return 2
    errors = check()
    for e in errors:
        print("ERROR", e)
    if errors:
        return 1
    print(f"ok: {len(list(MIG.glob('*.sql')))} migrations")
    if "--sign" in argv:
        out = ROOT / ".dbtool" / "signature"
        out.parent.mkdir(exist_ok=True)
        out.write_text(digest() + "\n")
        print("signed", out.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
