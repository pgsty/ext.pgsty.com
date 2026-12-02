---
title: "Getting started"
description: "Enable pg_compression, compress three binary bytes and read them back. Set the format explicitly so the same query can consume frames produced outside PostgreSQL."
weight: 10
icon: fa-solid fa-rocket
draft: true
---

## Build for the target server {#install}

From the `pg_compression` source directory, run PGXS with the `pg_config` for the server that will load it. Install its development headers first. The build also needs headers and libraries for zlib, libzstd and liblz4. Run the install step as a user who can write to that PostgreSQL installation.

```bash
make PG_CONFIG=pg_config
make install PG_CONFIG=pg_config
```

Connect to the target database as a role with database `CREATE` privilege and enable the extension once.

```sql
CREATE EXTENSION pg_compression;
```

```sql
SELECT extversion, extnamespace::regnamespace AS schema
FROM pg_extension WHERE extname = 'pg_compression';
```

```text
0.1.0 | compression
```

As the schema owner, grant access to the existing application role (called `app_reader` here). Use the schema-qualified names in application SQL.

```sql
GRANT USAGE ON SCHEMA compression TO app_reader;
```

## Write and read a binary value {#round-trip}

```sql
WITH packet AS (
  SELECT compression.compress(decode('0041ff', 'hex'), 'zstd') AS body
)
SELECT compression.is_valid(body, 'zstd') AS valid,
       encode(compression.decompress(body, 'zstd'), 'hex') AS original_hex
FROM packet;
```

```text
t | 0041ff
```

Use a `bytea` column for the returned frame. For text, choose the wire encoding with `convert_to` before compression and use the same encoding with `convert_from` after decompression. Each query here returns ordinary PostgreSQL types.

## Read a frame produced by Python {#external}

This gzip fixture from the interoperability tests contains a NUL and a byte with value 255. Display the plaintext in hex to preserve both.

```sql
SELECT encode(compression.decompress(decode(
  '1f8b08000000000002ffcb48cdc9c96728cf2fca49f90f00220462ad0c000000',
  'hex'), 'gzip'), 'hex') AS original_hex;
```

```text
68656c6c6f00776f726c64ff
```

Use the [format table](../frames/#levels) to find levels and the [validation guide](../validation/) to decide how to handle incomplete input.
