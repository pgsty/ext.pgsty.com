---
title: "Install and start pgs3"
description: "Install a build for your PostgreSQL major on Linux. Choose automatic startup for a persistent endpoint or manual startup for a temporary pool in the current database."
weight: 20
---

Install a build for your PostgreSQL major on Linux. Choose automatic startup for a persistent endpoint or manual startup for a temporary pool in the current database.

## Install a package {#packages}

```bash
pig repo add pgsql -u
pig ext add pgs3
```

The release acceptance matrix covers PG17, 18 and 19; PG16 is best effort. Pigsty provides PG17–19 packages, with platform-specific gaps shown in [Downloads](/download/#pgs3). Binaries built with PG17.12 or PG18.7 headers require at least the corresponding minor.

## Build from the tag {#source}

```bash
git clone --branch v0.1.2 --depth 1 https://github.com/pgsty/pgs3.git
cd pgs3
make image PG_MAJOR=17
```

This creates `pgs3-test:pg17`. For a native build use Rust ≥1.99.1, PostgreSQL server headers and cargo-pgrx 0.20.1. `make package PG_MAJOR=17` stages the shared library, control file, generated install SQL and the two update scripts. Install the staged files in their matching server directories.

## Automatic startup {#automatic}

```conf
shared_preload_libraries = 'pgs3'
pgs3.enabled = on
pgs3.target_database = 'postgres'
pgs3.listen_addr = '127.0.0.1'
```

Append pgs3 to existing preload entries. Install the extension in the configured database before opening traffic. Restart PostgreSQL to register the static launcher. If provisioning in two steps, install SQL with automatic startup disabled, then enable and restart. Size `max_worker_processes` for other extensions as well.

## Manual startup {#manual}

```sql
CREATE EXTENSION IF NOT EXISTS pgs3;
SELECT pgs3.start();
```

The dynamic launcher uses the current database and ends when PostgreSQL stops. This path can run with an empty preload list. Use one pool per endpoint. See [worker readiness](/docs/pgs3/getting-started/#start).

## Upgrade {#upgrade}

```sql
ALTER EXTENSION pgs3 UPDATE TO '0.1.2';
SELECT pgs3.extension_version();
```

Drain traffic, install the new matching binary and SQL files, restart the instance, then update each database using pgs3. Versions 0.1.0 and 0.1.1 have a forward path. Validate HTTP operations and tenant isolation before routing traffic.
