import pytest

from local_dev_stack.spec import SpecError, parse_spec


def test_parse_minimal_spec():
    spec = parse_spec({"name": "shop", "services": [{"type": "postgres"}]})
    assert spec.name == "shop"
    assert spec.services[0].name == "postgres"
    assert spec.services[0].port == 5432


def test_name_defaults_to_type_and_port_is_overridable():
    spec = parse_spec({"name": "shop", "services": [{"type": "redis", "name": "cache", "port": 6380}]})
    assert spec.services[0].name == "cache"
    assert spec.services[0].port == 6380


def test_missing_name_rejected():
    with pytest.raises(SpecError, match="'name' is required"):
        parse_spec({"services": [{"type": "redis"}]})


def test_unknown_type_rejected():
    with pytest.raises(SpecError, match="unknown service type"):
        parse_spec({"name": "x", "services": [{"type": "cassandra"}]})


def test_duplicate_name_rejected():
    with pytest.raises(SpecError, match="duplicate service name"):
        parse_spec({"name": "x", "services": [{"type": "redis"}, {"type": "redis"}]})


def test_port_conflict_rejected():
    with pytest.raises(SpecError, match="host port 5432 already used"):
        parse_spec({"name": "x", "services": [
            {"type": "postgres"},
            {"type": "mysql", "port": 5432},
        ]})


def test_bad_port_rejected():
    with pytest.raises(SpecError, match="between 1 and 65535"):
        parse_spec({"name": "x", "services": [{"type": "redis", "port": 99999}]})


def test_unknown_dependency_rejected():
    with pytest.raises(SpecError, match="depends on unknown service"):
        parse_spec({"name": "x", "services": [{"type": "redis", "depends_on": ["db"]}]})
