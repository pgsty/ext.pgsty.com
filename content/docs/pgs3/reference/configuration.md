---
title: "pgs3 server configuration"
description: "Inspect the registered settings after the library is loaded. All nine GUCs have SIGHUP context; the effective operation also depends on which resources the launcher can change."
weight: 10
---

Inspect the registered settings after the library is loaded. All nine GUCs have SIGHUP context; the effective operation also depends on which resources the launcher can change.

## Registered settings {#settings}

| Name | Type | Default | Meaning |
| --- | --- | --- | --- |
| `pgs3.enabled` | boolean | `off` | Register the static launcher at server startup when preloaded. Dynamic launchers ignore this switch. |
| `pgs3.workers` | integer, 1–64 | `4` | Desired number of HTTP workers. Each uses a worker slot. |
| `pgs3.listen_addr` | IP address | `127.0.0.1` | IPv4/IPv6 listener. Wildcard addresses expose every interface; use a TLS proxy for remote clients. |
| `pgs3.port` | integer, 1–65535 | `9000` | TCP port for the HTTP workers. Verify signed traffic after a rebind. |
| `pgs3.inline_threshold` | bytes, 0–1073741824 | `65536` | Maximum physical inline blob size for new data. Direct PUT has an additional 64 KiB cap. |
| `pgs3.chunk_size` | bytes, 65536–16777216 | `4194304` | Unit for new staged PUT chunks; each request captures its size on admission. |
| `pgs3.statement_timeout_ms` | ms, 1–3600000 | `30000` | Semantic SPI transaction and lock timeout. Affects new transactions; network idle timers are separate. |
| `pgs3.target_database` | database name | `postgres` | Database for a preloaded launcher; changing the database of the pool requires a server restart. |
| `pgs3.server_role` | role name | `pgs3_server` | HTTP service identity. A custom role must already exist: NOLOGIN NOINHERIT, no elevated attributes, no inbound members, outbound membership SET-only, without ADMIN or INHERIT. Install/update grants the required runtime privileges. |
{.fields meta="type default"}

## Inspect live values {#inspect}

```sql
SELECT name, setting, unit, context, source, pending_restart
FROM pg_settings WHERE name LIKE 'pgs3.%' ORDER BY name;
```

## Reload or restart {#reload}

After SIGHUP verify worker count, bound address/port and request timeout using actual traffic. A failed bind may keep the old listener. New sizes apply to new requests/blobs; old data retains its physical layout. Role changes require pool reconciliation and a grant audit; that reload path is implemented but lacks release acceptance. Changing target database or adding a missing preload launcher requires a server restart. Changing enabled off→on cannot create an unregistered launcher.

## Fixed limits and SQL fallback {#fixed}

Upload leases last five minutes. The body-idle timeout is 60 s; a due heartbeat renews on subsequent body progress. Pending retention is 24 h, GC polls once per minute and processes up to 1,000 rows per batch. These are fixed implementation values. The SQL-only hash fallback separately reads the optional `pgs3.sql_hash_fallback_limit` setting (default 134217728 bytes); it is not a registered GUC. The packaged implementation uses hash helpers. Region, HTTP framing limits, metric buckets and GC intervals have no registered runtime settings.
