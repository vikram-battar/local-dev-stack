import yaml

from local_dev_stack.generate import build_compose, render_compose, render_env_example
from local_dev_stack.spec import parse_spec


def make_spec():
    return parse_spec({
        "name": "shop",
        "services": [
            {"type": "postgres", "name": "db"},
            {"type": "redis", "name": "cache"},
            {"type": "grafana", "profile": "observability", "depends_on": ["db"]},
        ],
    })


def test_build_compose_structure():
    compose = build_compose(make_spec())
    assert compose["name"] == "shop"
    assert set(compose["services"]) == {"db", "cache", "grafana"}
    assert "postgres-data" in compose["volumes"]
    assert compose["networks"] == {"devnet": {"driver": "bridge"}}


def test_service_details():
    db = build_compose(make_spec())["services"]["db"]
    assert db["image"] == "postgres:16-alpine"
    assert db["container_name"] == "shop-db"
    assert db["ports"] == ["5432:5432"]
    assert db["restart"] == "unless-stopped"
    assert "healthcheck" in db


def test_profile_and_depends_on():
    grafana = build_compose(make_spec())["services"]["grafana"]
    assert grafana["profiles"] == ["observability"]
    assert grafana["depends_on"] == {"db": {"condition": "service_healthy"}}


def test_version_override():
    spec = parse_spec({"name": "x", "services": [{"type": "postgres", "version": "15-alpine"}]})
    assert build_compose(spec)["services"]["postgres"]["image"] == "postgres:15-alpine"


def test_rendered_compose_is_valid_yaml():
    data = yaml.safe_load(render_compose(make_spec()))
    assert data["services"]["db"]["image"] == "postgres:16-alpine"


def test_env_example_lists_variables_without_values():
    text = render_env_example(make_spec())
    assert "POSTGRES_PASSWORD=" in text
    assert "GRAFANA_PASSWORD=" in text
    for line in text.splitlines():
        if "=" in line and not line.startswith("#"):
            assert line.endswith("="), line
