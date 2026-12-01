---
title: "Extension documentation"
description: "PGSTY develops acdat, pgs3 and pg_opencc for PostgreSQL. The Vchord and Mooncake suites have their own documentation."
weight: 10
type: "docs"
sidebar_root_for: "self"
no_list: true
cascade: {"type": "docs"}
---

PGSTY develops acdat, pgs3 and pg_opencc for PostgreSQL. The Vchord and Mooncake suites have their own documentation.

## First-party extensions {#extensions}

{{< cards >}}
{{< card title="acdat" link="/docs/acdat/" icon="fa-solid fa-code-branch" badge="v0.1.1" >}}
Compile literal rules once and match or replace them in text and bytea.
{{< /card >}}
{{< card title="pgs3" link="/docs/pgs3/" icon="fa-solid fa-box-archive" badge="v0.1.2" >}}
Serve versioned S3 objects from PostgreSQL through a signed HTTP endpoint.
{{< /card >}}
{{< card title="pg_opencc (opencc)" link="/docs/opencc/" icon="fa-solid fa-language" badge="v0.1.0" >}}
Convert Chinese character forms and regional vocabulary with embedded OpenCC dictionaries.
{{< /card >}}
{{< /cards >}}

## Extension suites {#suites}

{{< cards >}}
{{< card title="vchord" link="https://vchord.pgsty.com/docs/vchord/" icon="fa-solid fa-arrow-up-right-from-square" >}}
Approximate nearest-neighbor indexes for pgvector types.
{{< /card >}}
{{< card title="vchord_bm25" link="https://vchord.pgsty.com/docs/bm25/" icon="fa-solid fa-arrow-up-right-from-square" >}}
BM25 ranking for PostgreSQL full-text search.
{{< /card >}}
{{< card title="pg_tokenizer" link="https://vchord.pgsty.com/docs/tokenizer/" icon="fa-solid fa-arrow-up-right-from-square" >}}
Tokenize multilingual text inside PostgreSQL.
{{< /card >}}
{{< card title="pg_mooncake" link="https://mooncake.pgsty.com/docs/intro/" icon="fa-solid fa-arrow-up-right-from-square" >}}
Query an Iceberg mirror of a PostgreSQL table.
{{< /card >}}
{{< card title="moonlink" link="https://mooncake.pgsty.com/docs/intro/moonlink/" icon="fa-solid fa-arrow-up-right-from-square" >}}
Apply logical replication changes to Iceberg tables.
{{< /card >}}
{{< card title="duckdb_mooncake" link="https://mooncake.pgsty.com/docs/intro/duckdb-mooncake/" icon="fa-solid fa-arrow-up-right-from-square" >}}
Scan Parquet and recent in-memory changes together.
{{< /card >}}
{{< /cards >}}

## About the projects {#about}

Read the [maintenance policy, licenses and credits](/docs/about/).
