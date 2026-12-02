---
title: "Getting started"
description: "Enable pg_codec, then accept an incoming Base64 value and choose a single spelling to store or send. The same calls work on PostgreSQL 15 through 19."
weight: 10
icon: fa-solid fa-rocket
draft: true
---

## Build for the target server {#install}

From the `pg_codec` source directory, run PGXS with the `pg_config` for the server that will load it. Install its development headers first. The extension uses the PostgreSQL server as its only runtime dependency. Run the install step as a user who can write to that PostgreSQL installation.

```bash
make PG_CONFIG=pg_config
make install PG_CONFIG=pg_config
```

Connect to the target database as a role with database `CREATE` privilege and enable the extension once.

```sql
CREATE EXTENSION pg_codec;
```

```sql
SELECT extversion, extnamespace::regnamespace AS schema
FROM pg_extension WHERE extname = 'pg_codec';
```

```text
0.1.0 | codec
```

As the schema owner, grant access to the existing application role (called `app_reader` here). Use the schema-qualified names in application SQL.

```sql
GRANT USAGE ON SCHEMA codec TO app_reader;
```

## Decode valid input and keep invalid rows visible {#read}

```sql
WITH incoming(id, s) AS (VALUES (1, 'Zg=='), (2, 'Zg'), (3, '!'))
SELECT id, codec.is_valid(s, 'base64') AS readable,
       CASE WHEN codec.is_valid(s, 'base64')
            THEN encode(codec.decode(s, 'base64'), 'hex') END AS payload_hex
FROM incoming ORDER BY id;
```

```text
1 | t | 66
2 | t | 66
3 | f | NULL
```

The first two values encode the same byte. When a consumer requires exactly the form emitted by the writer, use `strict => true` with the writer’s options. Specify `codec.encode` and `codec.decode` in stored queries. PostgreSQL also has functions of those names in `pg_catalog`.

## Write a canonical value {#write}

```sql
SELECT codec.encode(codec.decode('Zg', 'base64'), 'base64') AS padded,
       codec.is_valid('Zg', 'base64', strict => true) AS matches_default,
       codec.is_valid('Zg', 'base64', strict => true, pad => false) AS matches_unpadded;
```

```text
Zg== | f | t
```

A required NULL value, format or radix gives NULL. Optional NULL arguments use the option default. For all eight byte formats, see [byte encodings](../bytes/).
