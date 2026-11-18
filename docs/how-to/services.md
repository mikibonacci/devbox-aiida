# Manage the services

PostgreSQL and RabbitMQ are declared by devbox and supervised by [process-compose](https://github.com/F1bonacc1/process-compose). The commands below work from your normal shell.

## Start, stop, inspect

| Command | What it does |
| --- | --- |
| `devbox services up -b` | Start all services in the background |
| `devbox services up` | Start all services in the foreground, showing the process-compose interface |
| `devbox services ls` | List the services and their status |
| `devbox services attach` | Open the process-compose interface of the running services |
| `devbox services restart` | Restart all services (or the one you name) |
| `devbox services stop` | Stop all services |

!!! note "`up -b` when the services already run"
    `devbox services up -b` stops with `Error: exit status 1` if the services are already running. This is harmless: check with `devbox services ls`. (`devbox services start` starts the services in the same way and only reports "already running" in that case. The init-hook banner, `devbox run create-aiida-profile` and this documentation all use `up -b`; the profile script ignores the error.)

Three processes run: `postgresql`, `rabbitmq` and `rabbitmq-logs`. The last one only follows the RabbitMQ log file; it may restart a few times while RabbitMQ boots, until the log file exists. This is harmless.

!!! tip
    Stop the AiiDA daemon before stopping the services (`verdi daemon stop`), and start it again afterwards (`verdi daemon start`).

## PostgreSQL

| Property | Value |
| --- | --- |
| Version | 17.10 (pinned in `devbox.json`) |
| Host and port | `localhost`, `5432` |
| Data directory (`PGDATA`) | `.devbox/virtenv/postgresql/data` |
| Socket directory (`PGHOST`) | `.devbox/virtenv/postgresql/` |
| Superuser | your operating-system user, no password |

The data directory is created automatically, once, by the init hook the first time you run a `devbox` command (it runs `initdb` if `PG_VERSION` is missing).

Open a SQL prompt, for example to list the databases:

```bash
devbox run -- psql -d postgres
```

Every AiiDA profile created with `verdi presto --use-postgres` gets its own role and database named `aiida-<profile>`.

## RabbitMQ

| Property | Value |
| --- | --- |
| Version | 3.8.9 (pinned in `devbox.json`) |
| AMQP port | `5672` |
| Credentials | `guest` / `guest` |
| Configuration | `devbox.d/jetify-com.devbox-plugins.rabbitmq/conf.d/rabbitmq.conf` |
| Data (`mnesia`) and logs | `.devbox/virtenv/jetify-com.devbox-plugins.rabbitmq/` |

The configuration file shipped by the plugin contains only comments, so RabbitMQ runs with its defaults. The management web interface is **not** enabled.

Diagnostics:

```bash
devbox run -- rabbitmq-diagnostics listeners
devbox run -- rabbitmqctl list_queues
```

!!! warning "Do not upgrade RabbitMQ blindly"
    RabbitMQ enforces an acknowledgement timeout on consumers (30 minutes by default), which long AiiDA processes can hit. The AiiDA documentation states that, from RabbitMQ 3.8.15, AiiDA is not compatible with the default configuration, and asks you to set `consumer_timeout` (in milliseconds) in the RabbitMQ configuration file to a value longer than your longest calculation or workflow; its example is `consumer_timeout = 36000000000` (10,000 hours). See the [RabbitMQ incompatibility section](https://aiida.readthedocs.io/projects/aiida-core/en/stable/installation/troubleshooting.html) of the AiiDA troubleshooting page. The pinned 3.8.9 is older than 3.8.15; if you change the version, set `consumer_timeout` in `devbox.d/jetify-com.devbox-plugins.rabbitmq/conf.d/rabbitmq.conf`.

## Logs

| File | Content |
| --- | --- |
| `.devbox/compose.log` | Output of all services (it grows over time) |
| `.devbox/virtenv/jetify-com.devbox-plugins.rabbitmq/log/` | RabbitMQ logs |

## Change a port

The plugins read their ports from environment variables, which you can override for one run:

```bash
devbox services up -b --env PGPORT=5433
```

or permanently with an `env` section in `devbox.json`:

```json
"env": {
  "PGPORT": "5433"
}
```

The `--env` override works when you run the command from your shell. It was **not** applied when `devbox services` was called from inside a `devbox run` script (such as `create-aiida-profile`): use the `env` section of `devbox.json` for a permanent change.

!!! warning
    `verdi presto` looks for the default ports `5432` and `5672`. If you change them, create the profile by hand with `verdi profile setup core.psql_dos`.
