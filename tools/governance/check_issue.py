"""Validate an Issue body against the PolarArk Issue contract."""

import argparse
import sys
from pathlib import Path

from issue_contract import SECTION_ORDER, validate_issue


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--type", required=True, choices=sorted(SECTION_ORDER))
    parser.add_argument("--dispatch-ready", action="store_true", help="run the v2 structural readiness preflight only; do not authorize, label, or dispatch")
    parser.add_argument("path", nargs="?", default="-", help="Issue body file, or - for stdin")
    args = parser.parse_args()
    try:
        body = sys.stdin.read() if args.path == "-" else Path(args.path).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        parser.error(str(error))
    errors = validate_issue(body, args.type, dispatch_ready=args.dispatch_ready)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    if args.dispatch_ready:
        print(f"Issue contract {args.type}: OK (v2 structural readiness only; no permission, label, or dispatch; dispatcher must verify approver identity, reference, expiry, scope, dependencies, lease, and epoch)")
    else:
        print(f"Issue contract {args.type}: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
