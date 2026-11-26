"""Text and JSON rendering for CLI output."""

from __future__ import annotations

import json


def render_catalog(entries) -> str:
    lines = [f"{'TYPE':<16} {'PORT':<8} {'IMAGE':<48} DESCRIPTION"]
    for entry in entries:
        lines.append(f"{entry.type:<16} {entry.default_port:<8} {entry.image:<48} {entry.description}")
    return "\n".join(lines)


def render_findings(findings) -> str:
    if not findings:
        return "No findings. This compose file passes every check."
    lines = []
    for f in findings:
        lines.append(f"[{f.severity.upper():<6}] {f.service}: {f.code} - {f.message}")
    counts = {"high": 0, "medium": 0, "low": 0}
    for f in findings:
        counts[f.severity] += 1
    lines.append("")
    lines.append(
        f"{len(findings)} finding(s): {counts['high']} high, "
        f"{counts['medium']} medium, {counts['low']} low"
    )
    return "\n".join(lines)


def findings_json(findings) -> str:
    return json.dumps({"findings": [f.to_dict() for f in findings]}, indent=2)


def render_ports(spec, catalog_get) -> str:
    lines = [f"{'SERVICE':<20} {'TYPE':<16} {'HOST':<8} CONTAINER"]
    for svc in spec.services:
        entry = catalog_get(svc.type)
        lines.append(f"{svc.name:<20} {svc.type:<16} {svc.port:<8} {entry.container_port}")
        for host, container in entry.extra_ports:
            lines.append(f"{svc.name:<20} {svc.type:<16} {host:<8} {container} (extra)")
    return "\n".join(lines)
