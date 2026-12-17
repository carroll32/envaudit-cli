"""Command line entry point for envaudit."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from envaudit.audit import audit, render_json, render_text
from envaudit.model import EnvParseError

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2


def build_parser():
    parser = argparse.ArgumentParser(
        prog="envaudit",
        description="Compare a .env file against a schema file.",
    )
    parser.add_argument("env", type=Path, help="env file to audit")
    parser.add_argument("schema", type=Path, help="schema env file with required keys")
    parser.add_argument("--json", action="store_true", help="emit a JSON report")
    parser.add_argument("--quiet", action="store_true", help="suppress output, keep the exit code")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        report = audit(args.env, args.schema)
    except (OSError, EnvParseError) as exc:
        print(f"envaudit: {exc}", file=sys.stderr)
        return EXIT_USAGE
    if not args.quiet:
        print(render_json(report) if args.json else render_text(report))
    return EXIT_OK if report.ok else EXIT_FINDINGS


if __name__ == "__main__":
    raise SystemExit(main())
