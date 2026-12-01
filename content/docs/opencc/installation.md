---
title: "Install pg_opencc"
description: "Install the package for your PostgreSQL major, then enable opencc in the target UTF8 database. The trusted extension can be installed by a role with CREATE on that database."
weight: 10
---

Install the package for your PostgreSQL major, then enable `opencc` in the target UTF8 database. The trusted extension can be installed by a role with CREATE on that database.

## Install a package {#packages}

```bash
pig repo add pgsql -u
pig ext add opencc
```

CI covers PG14–18. The [Pigsty catalog matrix](/download/#opencc) lists PG15–19 by platform. Native names include `pg_opencc_18` on EL and `postgresql-18-opencc` on Debian.

## Build with PGXS {#source}

Use PostgreSQL development headers, CMake 3.12 or newer, a C++17 compiler, Python 3 and Make. Set PG_CONFIG to the target PGDG installation.

```bash
sudo dnf install postgresql18-devel cmake gcc-c++ make python3
export PG_CONFIG=/usr/pgsql-18/bin/pg_config
```

```bash
sudo apt install postgresql-server-dev-18 cmake g++ make python3
export PG_CONFIG=/usr/lib/postgresql/18/bin/pg_config
```

```bash
git clone --branch v0.1.0 --depth 1 https://github.com/pgsty/pg_opencc.git
cd pg_opencc
make PG_CONFIG="$PG_CONFIG"
sudo make install PG_CONFIG="$PG_CONFIG"
```

CMake builds static OpenCC and marisa libraries. The build compiles and embeds dictionaries and configs with a digest. No system OpenCC library or dictionary files are needed at runtime. If a JIT-enabled pg_config lacks clang, build with `with_llvm=no`.

## Enable and check {#enable}

```sql
SHOW server_encoding;
CREATE EXTENSION IF NOT EXISTS opencc;
SELECT * FROM opencc.version();
```

Text conversion in another encoding raises `opencc requires a UTF8 database`. The SQL schema is fixed at `opencc`.
