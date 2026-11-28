import json

import yaml

from local_dev_stack.cli import main

SPEC = {
    "name": "shop",
    "services": [{"type": "postgres", "name": "db"}, {"type": "redis", "name": "cache"}],
}


def write_spec(tmp_path):
    path = tmp_path / "spec.json"
    path.write_text(json.dumps(SPEC))
    return path


def test_catalog_command(capsys):
    assert main(["catalog"]) == 0
    out = capsys.readouterr().out
    assert "postgres" in out and "localstack" in out


def test_generate_writes_compose_and_env(tmp_path, capsys):
    spec = write_spec(tmp_path)
    compose = tmp_path / "docker-compose.yml"
    env = tmp_path / ".env.example"
    assert main(["generate", str(spec), "-o", str(compose), "--env-file", str(env)]) == 0
    data = yaml.safe_load(compose.read_text())
    assert set(data["services"]) == {"db", "cache"}
    assert "POSTGRES_PASSWORD=" in env.read_text()


def test_generate_bad_spec_returns_1(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"name": "x", "services": [{"type": "nope"}]}')
    assert main(["generate", str(bad)]) == 1


def test_validate_clean_file_returns_0(tmp_path):
    spec = write_spec(tmp_path)
    compose = tmp_path / "docker-compose.yml"
    assert main(["generate", str(spec), "-o", str(compose)]) == 0
    assert main(["validate", str(compose)]) == 0


def test_validate_high_finding_returns_2(tmp_path):
    bad = tmp_path / "bad.yml"
    bad.write_text(yaml.safe_dump({"services": {"app": {"image": "x:1", "privileged": True, "restart": "no"}}}))
    assert main(["validate", str(bad)]) == 2


def test_validate_json_format(tmp_path, capsys):
    bad = tmp_path / "bad.yml"
    bad.write_text(yaml.safe_dump({"services": {"app": {"image": "x:latest", "restart": "no"}}}))
    assert main(["validate", str(bad), "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["findings"][0]["code"] == "LATEST_TAG"


def test_ports_command(tmp_path, capsys):
    spec = write_spec(tmp_path)
    assert main(["ports", str(spec)]) == 0
    out = capsys.readouterr().out
    assert "5432" in out and "6379" in out
