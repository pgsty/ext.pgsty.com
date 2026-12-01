---
title: "Getting started with acdat"
description: "Install acdat in a database and run a literal scan with two rules. Use a UTF8 database for multilingual text."
weight: 10
---

Install acdat in a database and run a literal scan with two rules. Use a UTF8 database for multilingual text.

## Install the library {#install}

```bash
pig repo add pgsql -u
pig ext add acdat
```

The release CI matrix covers PG14–18. Pigsty lists packages for PG15–19 by OS and CPU in [Downloads](/download/). For a source install, select the target server’s `pg_config`:

```bash
git clone --branch v0.1.1 --depth 1 https://github.com/pgsty/acdat.git
cd acdat
make PG_CONFIG=pg_config
sudo make install PG_CONFIG=pg_config
```

## Build and scan {#first-scan}

```sql
CREATE EXTENSION IF NOT EXISTS acdat;
SELECT acdat.contains('catalog entry', acdat.compile(ARRAY['cat','dog'])) AS found;
SELECT pattern_id, start_byte, byte_length
FROM acdat.matches('a cat', acdat.compile(ARRAY['cat','dog']));
```

The first query returns true. The second returns rule 1, starting at byte 3 with length 3. Array positions supply IDs when you omit them. Installation requires a superuser. Qualify all API names with `acdat`.

## Reuse the machine {#next}

Persist the compiled value or [publish a named build](/docs/acdat/usage/dictionaries/). The tagged [end-to-end demo](https://github.com/pgsty/acdat/blob/v0.1.1/examples/demo.sql) also exercises dictionary publication and matching workflows.
