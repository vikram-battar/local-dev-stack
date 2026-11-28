import pytest

from local_dev_stack.catalog import CATALOG, get_entry


def test_catalog_has_core_services():
    for name in ("postgres", "redis", "kafka", "localstack", "prometheus", "grafana"):
        assert name in CATALOG


def test_every_image_is_pinned():
    for entry in CATALOG.values():
        tail = entry.image.rsplit("/", 1)[-1]
        assert ":" in tail and not tail.endswith(":latest"), entry.image


def test_stateful_services_have_volumes_and_healthchecks():
    for entry in CATALOG.values():
        if entry.stateful:
            assert entry.volume, entry.type
            assert entry.healthcheck, entry.type


def test_get_entry_unknown_type():
    with pytest.raises(ValueError, match="unknown service type"):
        get_entry("oracle")
