"""Command line interface.

Exit codes:
  0  success / validation clean
  1  usage or input error
  2  validation found high-severity findings (CI gate)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .catalog import CATALOG, get_entry
from .generate import render_compose, render_env_example
from .output import findings_json, render_catalog, render_findings, render_ports
from .spec import SpecError, load_spec
from .validate import validate_file


def _cmd_catalog(args) -> int:
    entries = [CATALOG[k] for k in sorted(CATALOG)]
    print(render_catalog(entries))
    return 0


def _cmd_generate(args) -> int:
    try:
        spec = load_spec(args.spec)
    except (SpecError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    compose_text = render_compose(spec)
    if args.output == "-":
        print(compose_text, end="")
    else:
        Path(args.output).write_text(compose_text)
        print(f"wrote {args.output} ({len(spec.services)} services)")
    if args.env_file:
        Path(args.env_file).write_text(render_env_example(spec))
        print(f"wrote {args.env_file}")
    return 0


def _cmd_validate(args) -> int:
    try:
        findings = validate_file(args.compose)
    except Exception as exc:  # file and YAML errors land here
        print(f"error: cannot validate {args.compose}: {exc}", file=sys.stderr)
        return 1
    if args.format == "json":
        print(findings_json(findings))
    else:
        print(render_findings(findings))
    if any(f.severity == "high" for f in findings):
        return 2
    if args.strict and findings:
        return 2
    return 0


def _cmd_ports(args) -> int:
    try:
        spec = load_spec(args.spec)
    except (SpecError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(render_ports(spec, get_entry))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="local-dev-stack",
        description="Generate and validate a Docker Compose local development stack from a small JSON spec.",
    )
    parser.add_argument("--version", action="version", version=f"local-dev-stack {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("catalog", help="list the services you can put in a spec")

    gen = sub.add_parser("generate", help="turn a JSON spec into docker-compose.yml")
    gen.add_argument("spec", help="path to the JSON spec")
    gen.add_argument("-o", "--output", default="docker-compose.yml", help="output path, or - for stdout")
    gen.add_argument("--env-file", default=None, help="also write a .env.example to this path")

    val = sub.add_parser("validate", help="check a compose file for common local-stack mistakes")
    val.add_argument("compose", help="path to the compose file")
    val.add_argument("--format", choices=["text", "json"], default="text")
    val.add_argument("--strict", action="store_true", help="fail on medium and low findings too, not just high")

    ports = sub.add_parser("ports", help="show the host port map for a spec")
    ports.add_argument("spec", help="path to the JSON spec")

    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {
        "catalog": _cmd_catalog,
        "generate": _cmd_generate,
        "validate": _cmd_validate,
        "ports": _cmd_ports,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
