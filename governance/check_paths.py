"""Check tracked paths from a NUL-delimited input."""
import os
import re
import sys
from pathlib import PurePosixPath

PORTABLE = re.compile(r"[A-Za-z0-9_.@-]+")
RESERVED = re.compile(r"(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?", re.IGNORECASE)
ROOT = {".github", ".gitignore", ".gitattributes", ".editorconfig", "README.md",
        "AGENTS.md", "LICENSE", "Cargo.toml", "Cargo.lock", "rust-toolchain.toml", ".fvmrc", "apps", "crates",
        "adapters", "docs", "governance", "packaging", "planning", "tests"}
LINTED = {"planning", "governance", "docs"}


def find_errors(paths):
    seen = {}
    for name in paths:
        path = PurePosixPath(name)
        parts = path.parts
        if not parts or parts[0] not in ROOT:
            yield f"{name}: unexpected root entry"
        for index, part in enumerate(parts, 1):
            if not PORTABLE.fullmatch(part) or part.endswith(".") or RESERVED.fullmatch(part):
                yield f"{name}: non-portable component {part}"
            prefix = "/".join(parts[:index])
            previous = seen.setdefault(prefix.casefold(), prefix)
            if previous != prefix:
                yield f"{name}: path case collides with {previous}"
        if len(parts) > 1 and (
            parts[0] in LINTED or parts[:2] in {(".github", "workflows"), (".github", "ISSUE_TEMPLATE")}
        ):
            for part in parts[2:] if parts[0] == ".github" else parts[1:]:
                if part in {"README.md", ".gitkeep"}:
                    continue
                separator = "_" if part.endswith(".py") else "-"
                if not re.fullmatch(rf"[a-z0-9]+(?:{separator}[a-z0-9]+)*(?:\.[a-z0-9]+)*", part):
                    yield f"{name}: unexpected file or directory naming"
        if parts and parts[0] == "planning" and path.suffix == ".md" and path.name != "README.md":
            if not re.fullmatch(r"\d{2}-[a-z][a-z0-9-]+\.md", path.name):
                yield f"{name}: planning Markdown needs a two-digit prefix"
        if parts[:2] == ("docs", "adr") and path.suffix == ".md" and path.name != "README.md":
            if not re.fullmatch(r"\d{4}-[a-z][a-z0-9-]+\.md", path.name):
                yield f"{name}: ADR needs a four-digit prefix"


if __name__ == "__main__":
    paths = (os.fsdecode(name) for name in sys.stdin.buffer.read().split(b"\0") if name)
    errors = list(find_errors(paths))
    if errors:
        print("\n".join(errors), file=sys.stderr)
        sys.exit(1)
