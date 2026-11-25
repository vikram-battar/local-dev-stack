"""Load and check a stack spec.

A spec is a small JSON file that says which services you want. Everything
else (image, healthcheck, volumes, env) comes from the catalog unless you
override it here. JSON on purpose: no YAML parsing surprises in the input,
and the file diffs cleanly in review.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .catalog import get_entry


class SpecError(ValueError):
    pass


@dataclass
class ServiceSpec:
    type: str
    name: str
    port: int
    version: str | None = None
    environment: dict = field(default_factory=dict)
    profile: str | None = None
    depends_on: list = field(default_factory=list)


@dataclass
class StackSpec:
    name: str
    services: list
    network: str = "devnet"


def load_spec(path: str | Path) -> StackSpec:
    raw = Path(path).read_text()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SpecError(f"{path}: invalid JSON: {exc}") from None
    return parse_spec(data, source=str(path))


def parse_spec(data: dict, source: str = "<spec>") -> StackSpec:
    if not isinstance(data, dict):
        raise SpecError(f"{source}: top level must be a JSON object")
    name = data.get("name")
    if not name or not isinstance(name, str):
        raise SpecError(f"{source}: 'name' is required and must be a string")
    raw_services = data.get("services")
    if not isinstance(raw_services, list) or not raw_services:
        raise SpecError(f"{source}: 'services' must be a non-empty list")

    services = []
    seen_names = set()
    seen_ports = {}
    for i, item in enumerate(raw_services):
        where = f"{source}: services[{i}]"
        if not isinstance(item, dict):
            raise SpecError(f"{where}: each service must be an object")
        stype = item.get("type")
        if not stype:
            raise SpecError(f"{where}: 'type' is required")
        try:
            entry = get_entry(stype)
        except ValueError as exc:
            raise SpecError(f"{where}: {exc}") from None

        sname = item.get("name", stype)
        if sname in seen_names:
            raise SpecError(f"{where}: duplicate service name {sname!r}")
        seen_names.add(sname)

        port = item.get("port", entry.default_port)
        if not isinstance(port, int) or not (1 <= port <= 65535):
            raise SpecError(f"{where}: 'port' must be an integer between 1 and 65535")
        if port in seen_ports:
            raise SpecError(
                f"{where}: host port {port} already used by {seen_ports[port]!r}. "
                "Give one of them a different 'port'."
            )
        seen_ports[port] = sname
        for host, _container in entry.extra_ports:
            if host in seen_ports:
                raise SpecError(f"{where}: extra host port {host} collides with {seen_ports[host]!r}")
            seen_ports[host] = sname

        env = item.get("environment", {})
        if not isinstance(env, dict):
            raise SpecError(f"{where}: 'environment' must be an object")

        services.append(
            ServiceSpec(
                type=stype,
                name=sname,
                port=port,
                version=item.get("version"),
                environment=dict(env),
                profile=item.get("profile"),
                depends_on=list(item.get("depends_on", [])),
            )
        )

    known = {s.name for s in services}
    for s in services:
        for dep in s.depends_on:
            if dep not in known:
                raise SpecError(f"{source}: service {s.name!r} depends on unknown service {dep!r}")
            if dep == s.name:
                raise SpecError(f"{source}: service {s.name!r} cannot depend on itself")

    return StackSpec(name=name, services=services, network=data.get("network", "devnet"))
