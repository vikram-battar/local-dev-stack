"""The service catalog.

Every entry pins an image version on purpose. A local stack that floats on
``latest`` works today and breaks next month when someone else checks the
repo out. Healthchecks and named volumes are part of the entry, not an
afterthought, because a database without a healthcheck is how you get an
app that crash-loops for the first thirty seconds of every morning.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CatalogEntry:
    type: str
    image: str
    default_port: int
    container_port: int
    description: str
    stateful: bool = False
    volume: str | None = None
    healthcheck: dict | None = None
    environment: dict = field(default_factory=dict)
    secret_keys: tuple = ()
    extra_ports: tuple = ()  # (host, container) pairs beyond the main port


def _hc(test, interval="10s", timeout="5s", retries=5):
    return {"test": test, "interval": interval, "timeout": timeout, "retries": retries}


CATALOG: dict[str, CatalogEntry] = {
    "postgres": CatalogEntry(
        type="postgres",
        image="postgres:16-alpine",
        default_port=5432,
        container_port=5432,
        description="PostgreSQL 16",
        stateful=True,
        volume="postgres-data:/var/lib/postgresql/data",
        healthcheck=_hc(["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-app}"]),
        environment={
            "POSTGRES_USER": "${POSTGRES_USER:-app}",
            "POSTGRES_PASSWORD": "${POSTGRES_PASSWORD:-localdev}",
            "POSTGRES_DB": "${POSTGRES_DB:-app}",
        },
        secret_keys=("POSTGRES_PASSWORD",),
    ),
    "redis": CatalogEntry(
        type="redis",
        image="redis:7-alpine",
        default_port=6379,
        container_port=6379,
        description="Redis 7",
        stateful=True,
        volume="redis-data:/data",
        healthcheck=_hc(["CMD", "redis-cli", "ping"]),
    ),
    "mysql": CatalogEntry(
        type="mysql",
        image="mysql:8.0",
        default_port=3306,
        container_port=3306,
        description="MySQL 8.0",
        stateful=True,
        volume="mysql-data:/var/lib/mysql",
        healthcheck=_hc(["CMD", "mysqladmin", "ping", "-h", "localhost"]),
        environment={
            "MYSQL_ROOT_PASSWORD": "${MYSQL_ROOT_PASSWORD:-localdev}",
            "MYSQL_DATABASE": "${MYSQL_DATABASE:-app}",
        },
        secret_keys=("MYSQL_ROOT_PASSWORD",),
    ),
    "mongodb": CatalogEntry(
        type="mongodb",
        image="mongo:7",
        default_port=27017,
        container_port=27017,
        description="MongoDB 7",
        stateful=True,
        volume="mongo-data:/data/db",
        healthcheck=_hc(["CMD", "mongosh", "--eval", "db.adminCommand('ping')"]),
    ),
    "kafka": CatalogEntry(
        type="kafka",
        image="bitnami/kafka:3.6",
        default_port=9092,
        container_port=9092,
        description="Kafka 3.6 (KRaft, single node)",
        stateful=True,
        volume="kafka-data:/bitnami/kafka",
        healthcheck=_hc(["CMD-SHELL", "kafka-topics.sh --bootstrap-server localhost:9092 --list"]),
        environment={
            "KAFKA_CFG_NODE_ID": "0",
            "KAFKA_CFG_PROCESS_ROLES": "controller,broker",
            "KAFKA_CFG_LISTENERS": "PLAINTEXT://:9092,CONTROLLER://:9093",
            "KAFKA_CFG_ADVERTISED_LISTENERS": "PLAINTEXT://localhost:9092",
            "KAFKA_CFG_CONTROLLER_LISTENER_NAMES": "CONTROLLER",
            "KAFKA_CFG_LISTENER_SECURITY_PROTOCOL_MAP": "CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT",
            "KAFKA_CFG_CONTROLLER_QUORUM_VOTERS": "0@localhost:9093",
            "ALLOW_PLAINTEXT_LISTENER": "yes",
        },
    ),
    "rabbitmq": CatalogEntry(
        type="rabbitmq",
        image="rabbitmq:3-management-alpine",
        default_port=5672,
        container_port=5672,
        description="RabbitMQ 3 with management UI on 15672",
        stateful=True,
        volume="rabbitmq-data:/var/lib/rabbitmq",
        healthcheck=_hc(["CMD", "rabbitmq-diagnostics", "-q", "ping"]),
        extra_ports=((15672, 15672),),
    ),
    "localstack": CatalogEntry(
        type="localstack",
        image="localstack/localstack:3",
        default_port=4566,
        container_port=4566,
        description="LocalStack 3 (S3, SQS, DynamoDB, Lambda)",
        stateful=True,
        volume="localstack-data:/var/lib/localstack",
        healthcheck=_hc(["CMD", "curl", "-f", "http://localhost:4566/_localstack/health"]),
        environment={"SERVICES": "${LOCALSTACK_SERVICES:-s3,sqs,dynamodb}", "DEBUG": "0"},
    ),
    "prometheus": CatalogEntry(
        type="prometheus",
        image="prom/prometheus:v2.53.0",
        default_port=9090,
        container_port=9090,
        description="Prometheus 2.53",
        stateful=True,
        volume="prometheus-data:/prometheus",
        healthcheck=_hc(["CMD", "wget", "-qO-", "http://localhost:9090/-/healthy"]),
    ),
    "grafana": CatalogEntry(
        type="grafana",
        image="grafana/grafana:11.1.0",
        default_port=3000,
        container_port=3000,
        description="Grafana 11.1",
        stateful=True,
        volume="grafana-data:/var/lib/grafana",
        healthcheck=_hc(["CMD", "wget", "-qO-", "http://localhost:3000/api/health"]),
        environment={
            "GF_SECURITY_ADMIN_USER": "${GRAFANA_USER:-admin}",
            "GF_SECURITY_ADMIN_PASSWORD": "${GRAFANA_PASSWORD:-localdev}",
        },
        secret_keys=("GF_SECURITY_ADMIN_PASSWORD",),
    ),
    "mailhog": CatalogEntry(
        type="mailhog",
        image="mailhog/mailhog:v1.0.1",
        default_port=1025,
        container_port=1025,
        description="MailHog (SMTP 1025, UI 8025)",
        extra_ports=((8025, 8025),),
    ),
    "minio": CatalogEntry(
        type="minio",
        image="minio/minio:RELEASE.2024-07-16T23-46-41Z",
        default_port=9000,
        container_port=9000,
        description="MinIO S3-compatible storage (console 9001)",
        stateful=True,
        volume="minio-data:/data",
        healthcheck=_hc(["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]),
        environment={
            "MINIO_ROOT_USER": "${MINIO_ROOT_USER:-minioadmin}",
            "MINIO_ROOT_PASSWORD": "${MINIO_ROOT_PASSWORD:-localdev123}",
        },
        secret_keys=("MINIO_ROOT_PASSWORD",),
        extra_ports=((9001, 9001),),
    ),
    "elasticsearch": CatalogEntry(
        type="elasticsearch",
        image="docker.elastic.co/elasticsearch/elasticsearch:8.14.3",
        default_port=9200,
        container_port=9200,
        description="Elasticsearch 8.14, single node, security off",
        stateful=True,
        volume="es-data:/usr/share/elasticsearch/data",
        healthcheck=_hc(["CMD-SHELL", "curl -sf http://localhost:9200/_cluster/health || exit 1"]),
        environment={
            "discovery.type": "single-node",
            "xpack.security.enabled": "false",
            "ES_JAVA_OPTS": "-Xms512m -Xmx512m",
        },
    ),
    "vault": CatalogEntry(
        type="vault",
        image="hashicorp/vault:1.17",
        default_port=8200,
        container_port=8200,
        description="Vault 1.17 in dev mode (in-memory, root token localdev)",
        healthcheck=_hc(["CMD", "vault", "status"]),
        environment={"VAULT_DEV_ROOT_TOKEN_ID": "${VAULT_TOKEN:-localdev}", "VAULT_DEV_LISTEN_ADDRESS": "0.0.0.0:8200"},
        secret_keys=("VAULT_DEV_ROOT_TOKEN_ID",),
    ),
    "keycloak": CatalogEntry(
        type="keycloak",
        image="quay.io/keycloak/keycloak:24.0",
        default_port=8080,
        container_port=8080,
        description="Keycloak 24 (dev mode, H2 storage)",
        healthcheck=_hc(["CMD-SHELL", "exec 3<>/dev/tcp/127.0.0.1/8080 && echo -e 'GET /health/ready HTTP/1.1\\r\\nHost: localhost\\r\\n\\r\\n' >&3 && grep -q UP <&3"]),
        environment={
            "KEYCLOAK_ADMIN": "${KEYCLOAK_ADMIN:-admin}",
            "KEYCLOAK_ADMIN_PASSWORD": "${KEYCLOAK_ADMIN_PASSWORD:-localdev}",
        },
        secret_keys=("KEYCLOAK_ADMIN_PASSWORD",),
    ),
}


def get_entry(service_type: str) -> CatalogEntry:
    try:
        return CATALOG[service_type]
    except KeyError:
        known = ", ".join(sorted(CATALOG))
        raise ValueError(f"unknown service type {service_type!r}. Known types: {known}") from None
