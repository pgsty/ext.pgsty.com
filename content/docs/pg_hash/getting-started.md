---
title: "Getting started"
description: "Install pg_hash, hash a known byte sequence and compare its text and binary forms. Pin the input encoding and the result layout when sharing hashes across systems."
weight: 10
icon: fa-solid fa-rocket
draft: true
---

## Build for the target server {#install}

From the `pg_hash` source directory, run PGXS with the `pg_config` for the server that will load it. Install its development headers first. Standalone algorithms are bundled and HMAC uses the server crypto provider. Run the install step as a user who can write to that PostgreSQL installation.

```bash
make PG_CONFIG=pg_config
make install PG_CONFIG=pg_config
```

Connect to the target database as a role with database `CREATE` privilege and enable the extension once.

```sql
CREATE EXTENSION pg_hash;
```

```sql
SELECT extversion, extnamespace::regnamespace AS schema
FROM pg_extension WHERE extname = 'pg_hash';
```

```text
0.1.0 | hash
```

As the schema owner, grant access to the existing application role (called `app_reader` here). Use the schema-qualified names in application SQL.

```sql
GRANT USAGE ON SCHEMA hash TO app_reader;
```

## Choose the bytes to hash {#bytes}

```sql
SELECT hash.xxh64('abc'::text) AS from_text,
       hash.xxh64(decode('616263', 'hex')) AS from_bytes,
       hash.xxh64(convert_to('abc', 'UTF8'), seed => 42) AS seeded;
```

```text
4952883123889572249 | 4952883123889572249 | 1423657621850124518
```

A text overload consumes the bytes in the database encoding. For a UTF-8 wire protocol, use `convert_to(value, 'UTF8')`. For binary payloads, use a `bytea` column or `decode(hex, 'hex')`. A plain SQL string literal normally selects the text overload. Text hashing preserves case, whitespace and the original Unicode representation.

## Display saved bits in a protocol {#output}

```sql
SELECT hash.xxh64(''::bytea) AS signed_value,
       encode(int8send(hash.xxh64(''::bytea)), 'hex') AS network_hex,
       hash.xxh64(''::bytea, NULL) AS null_seed;
```

```text
-1205034819632174695 | ef46db3751d8e999 | NULL
```

32-bit results fit in a nonnegative `bigint`. A 64-bit result uses all bits of a signed `bigint`, so negative values are ordinary. Use `int8send` for its eight big-endian bytes. The 128-bit functions return `bytea` in the order defined by each family. Omitting a modern seed selects zero. Passing an explicit NULL to a scalar function returns NULL.
