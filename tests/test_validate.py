from local_dev_stack.generate import build_compose
from local_dev_stack.spec import parse_spec
from local_dev_stack.validate import validate_compose


def codes(findings):
    return {f.code for f in findings}


def test_generated_stack_is_clean():
    spec = parse_spec({"name": "shop", "services": [
        {"type": "postgres"}, {"type": "redis"}, {"type": "grafana"},
    ]})
    assert validate_compose(build_compose(spec)) == []


def test_no_services():
    assert codes(validate_compose({})) == {"NO_SERVICES"}


def test_latest_tag_flagged():
    data = {"services": {"app": {"image": "myapp:latest", "restart": "unless-stopped"}}}
    assert "LATEST_TAG" in codes(validate_compose(data))


def test_missing_image_flagged():
    data = {"services": {"app": {"restart": "unless-stopped"}}}
    assert "MISSING_IMAGE" in codes(validate_compose(data))


def test_hardcoded_secret_flagged():
    data = {"services": {"db": {
        "image": "postgres:16", "restart": "unless-stopped",
        "environment": {"POSTGRES_PASSWORD": "hunter2"},
        "healthcheck": {"test": ["CMD", "true"]},
        "volumes": ["db-data:/var/lib/postgresql/data"],
    }}}
    assert "HARDCODED_SECRET" in codes(validate_compose(data))


def test_env_reference_is_not_a_hardcoded_secret():
    data = {"services": {"db": {
        "image": "postgres:16", "restart": "unless-stopped",
        "environment": {"POSTGRES_PASSWORD": "${POSTGRES_PASSWORD}"},
        "healthcheck": {"test": ["CMD", "true"]},
        "volumes": ["db-data:/var/lib/postgresql/data"],
    }}}
    assert "HARDCODED_SECRET" not in codes(validate_compose(data))


def test_port_conflict_flagged():
    data = {"services": {
        "a": {"image": "redis:7", "restart": "unless-stopped", "ports": ["8080:80"],
              "healthcheck": {"test": ["CMD", "true"]}, "volumes": ["a:/data"]},
        "b": {"image": "redis:7", "restart": "unless-stopped", "ports": ["8080:80"],
              "healthcheck": {"test": ["CMD", "true"]}, "volumes": ["b:/data"]},
    }}
    assert "PORT_CONFLICT" in codes(validate_compose(data))


def test_privileged_and_host_network_flagged():
    data = {"services": {"app": {
        "image": "myapp:1.0", "restart": "unless-stopped",
        "privileged": True, "network_mode": "host",
    }}}
    found = codes(validate_compose(data))
    assert {"PRIVILEGED", "HOST_NETWORK"} <= found


def test_stateful_without_healthcheck_or_volume():
    data = {"services": {"db": {"image": "postgres:16", "restart": "unless-stopped"}}}
    found = codes(validate_compose(data))
    assert {"NO_HEALTHCHECK", "NO_VOLUME"} <= found


def test_findings_sorted_high_first():
    data = {"services": {"app": {"image": "myapp:latest", "privileged": True}}}
    findings = validate_compose(data)
    assert findings[0].severity == "high"
