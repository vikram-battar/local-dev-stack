# local-dev-stack

I built this because I kept writing the same docker-compose file. New project, same Postgres, same Redis, same missing healthcheck, same password committed by accident at 1am. The file always worked on my machine and broke on the next person's, usually because something floated on `latest` or two services wanted the same port.

This tool takes a small JSON spec that says which services you want, and writes the compose file for you. Images are pinned. Databases get healthchecks and named volumes. Passwords stay in `.env`. Then it can also check any compose file, including hand-written ones, for the mistakes I keep making.

This is a portfolio reference implementation, not employer internals. It only writes and reads files. It never runs Docker for you.

## What is in the catalog

Fourteen services I reach for most weeks: Postgres, Redis, MySQL, MongoDB, Kafka, RabbitMQ, LocalStack, Prometheus, Grafana, MailHog, MinIO, Elasticsearch, Vault (dev mode), and Keycloak. Each one has a pinned image, a healthcheck, and a named volume if it holds data.

See the full list with ports:

```bash
local-dev-stack catalog
```

## Install

```bash
pip install .
```

Python 3.9 or newer. The only dependency is PyYAML.

## Write a spec

A spec is JSON. Name the stack, list the services. Everything else has a default.

```json
{
  "name": "shop",
  "services": [
    { "type": "postgres", "name": "db" },
    { "type": "redis", "name": "cache" },
    { "type": "mailhog", "name": "mail" },
    { "type": "prometheus", "profile": "observability" },
    { "type": "grafana", "profile": "observability", "depends_on": ["prometheus"] }
  ]
}
```

Per service you can set `name` (defaults to the type), `port` (host port, defaults to the catalog port), `version` (override the pinned image tag), `environment` (extra or replacement env vars), `profile` (a Compose profile, so heavy services only start when asked), and `depends_on` (waits for the dependency's healthcheck, not just container start).

The spec checker refuses duplicate names and port collisions before anything is written. If Postgres on your machine already owns 5432, set `"port": 5433` on the service and move on with your day.

Two ready examples are in `examples/`: `spec-web-app.json` and `spec-data.json`.

## Generate the stack

```bash
local-dev-stack generate examples/spec-web-app.json -o docker-compose.yml --env-file .env.example
cp .env.example .env
docker compose up -d
```

That is the whole flow. The generated compose file has pinned images, healthchecks, named volumes, a bridge network, and `restart: unless-stopped` on everything. The `.env.example` lists every variable the stack reads. The compose file carries throwaway defaults like `${POSTGRES_PASSWORD:-localdev}` so the stack starts with zero setup. Change the values in your `.env`, never in the compose file, so the compose file stays safe to commit.

Check which host ports a spec will take before you generate:

```bash
local-dev-stack ports examples/spec-web-app.json
```

## Validate a compose file

```bash
local-dev-stack validate docker-compose.yml
local-dev-stack validate docker-compose.yml --format json
local-dev-stack validate docker-compose.yml --strict
```

It works on any compose file, not just generated ones. The checks:

- `HARDCODED_SECRET` (high): a password, token, or key set to a literal value instead of `${VAR}`
- `PORT_CONFLICT` (high): two services publish the same host port
- `PRIVILEGED` (high): a service runs privileged
- `MISSING_IMAGE` (high): a service with neither `image` nor `build`
- `LATEST_TAG` (medium): image not pinned to a version
- `NO_HEALTHCHECK` (medium): a stateful service (database, broker, storage) with no healthcheck
- `NO_VOLUME` (medium): a stateful service with no named volume, so data dies with the container
- `HOST_NETWORK` (medium): `network_mode: host`
- `NO_RESTART` (low): no restart policy

Exit codes: 0 when clean, 2 when there is a high-severity finding (or any finding with `--strict`), 1 on a bad file or bad arguments. That makes it a one-line CI gate:

```bash
local-dev-stack validate docker-compose.yml || exit 1
```

Try it on the deliberately bad example:

```bash
local-dev-stack validate examples/bad-compose.yml
```

## What it does not do

It does not start or stop containers. `docker compose` already does that well. It does not build your app service either. Add your app to the generated file by hand, or keep it in a `docker-compose.override.yml` (already in the `.gitignore` pattern here). The generated file is yours after generation. The header comment just asks you to edit the spec and regenerate, so the next person can see where the file came from.

## Tests

```bash
pip install pytest
pytest -q
```

The suite covers the catalog, spec parsing and its error cases, compose generation, every validation rule, and the CLI exit codes. CI also generates the web-app example and validates it, so a change that makes the generator produce a file its own validator rejects fails the build.

## License

MIT. See `LICENSE`.
