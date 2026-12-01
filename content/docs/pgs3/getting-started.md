---
title: "Getting started with pgs3"
linkTitle: "Getting started"
description: "Install pgs3, launch a local S3 endpoint inside PostgreSQL, and walk through uploading, overwriting, deleting, and recovering an earlier version with mc (MinIO Client) in three minutes."
weight: 10
icon: fa-solid fa-rocket
aliases:
  - /docs/pgs3/installation/
---

## 1. Install pgs3 {#packages}

Across PostgreSQL 15–19, Pigsty ships pgs3 0.1.2 on Linux for PG17 (17.12+), PG18 (18.7+) and PG19. Run `SHOW server_version;` in the target database and pass its major version to `-v`. [Packages by distribution and architecture](/download/#pgs3)

```bash
pig repo add pgsql -u
pig ext add pgs3 -v 19
```

PG16 is a best-effort source target. The HTTP workers require PG17 or newer to connect as their `NOLOGIN` service role. [Build from source or Docker](/docs/pgs3/operations/#source)

## 2. Enable the extension and start the endpoint {#start}

<a id="manual"></a>
<a id="automatic"></a>

Connect to your database as an administrator, create an unprivileged tenant role with an S3 key pair, and start the HTTP worker pool:

```sql
CREATE EXTENSION IF NOT EXISTS pgs3;

CREATE ROLE pgs3_demo NOLOGIN NOINHERIT
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;

SELECT pgs3.create_credential('PGS3DEMOKEY01', 'change-me-in-production-secret', 'pgs3_demo');
SELECT pgs3.start();
```

Check how many HTTP workers are listening. With the defaults, four workers share one address and port.

```sql
SELECT listen_addr, port, count(*) AS http_workers
FROM pgs3.worker_state
WHERE worker_kind = 'http' AND status = 'running'
GROUP BY listen_addr, port;
```

```text
 listen_addr | port | http_workers
-------------+------+--------------
 127.0.0.1   | 9000 |            4
```

`pgs3.start()` starts a dynamic pool for the current database without editing `postgresql.conf`. For persistent endpoints that boot with PostgreSQL, see [Automatic startup](/docs/pgs3/operations/#automatic).

## 3. Upload, version, and recover with mc {#mc}

Using the MinIO Client (`mc`, packaged as `mcli` on some Linux distributions), register the local endpoint with SigV4 and path-style addressing (`--path on`):

1. Add the alias and create a bucket:

   ```bash
   mc alias set pgs3 http://127.0.0.1:9000 PGS3DEMOKEY01 change-me-in-production-secret --api S3v4 --path on
   mc mb pgs3/demo
   ```

2. Upload a file and read it back:

   ```bash
   printf 'v1: hello pgs3\n' > hello.txt
   mc cp hello.txt pgs3/demo/notes/hello.txt
   mc cat pgs3/demo/notes/hello.txt
   ```

   ```text
   v1: hello pgs3
   ```

3. Overwrite the object and delete it—`pgs3` keeps versioning permanently enabled, so an ordinary delete writes a delete marker instead of losing history:

   ```bash
   printf 'v2: updated\n' > hello.txt
   mc cp hello.txt pgs3/demo/notes/hello.txt
   mc rm pgs3/demo/notes/hello.txt
   mc ls --versions pgs3/demo/notes/hello.txt
   ```

   The listing shows a delete marker, the 12-byte replacement, and the original 15-byte upload.

4. Read the original upload using the version ID on its 15-byte `PUT` row. The example uses `1`. IDs come from a database-wide sequence, so use the value from your listing.

   ```bash
   mc cat --version-id 1 pgs3/demo/notes/hello.txt
   ```

   ```text
   v1: hello pgs3
   ```
{.steps}

## 4. Clean up {#cleanup}

<a id="upgrade"></a>

When you are done testing, stop the worker pool and remove the local alias:

```bash
psql -c 'SELECT pgs3.stop()'
mc alias rm pgs3
rm -f hello.txt
```

## Next steps {#next}

- [Connect S3 clients](/docs/pgs3/clients/) — Full recipes for `mc`, `rclone`, Python (`boto3`), DuckDB (`httpfs`), and `s3fs`.
- [SQL, versioning, and tenants](/docs/pgs3/workflows/) — Commit objects in SQL transactions, restore versions, fork buckets, and isolate multiple tenants.
- [Deploy and operate](/docs/pgs3/operations/) — Automatic startup, Nginx TLS proxy, backups, upgrades, and source/container builds.
- [Performance and limits](/docs/pgs3/performance/) — Benchmark charts against MinIO and hard operational boundaries.
