---
title: "How pgs3 serves an object"
description: "A pgs3 endpoint belongs to one PostgreSQL database. Use the request and storage paths to estimate worker, WAL and memory requirements."
weight: 50
icon: fa-solid fa-sitemap
---

## Request lifecycle {#request}

The launcher starts HTTP workers and garbage collection. Workers verify SigV4, resolve the access key to a database role and make SQL semantic calls through SPI in short transactions. RLS and grants decide visibility. The service returns S3 headers, payload or an S3 XML error.

## Storage paths {#storage}

Object version rows refer to canonical SHA-256 blobs. Small physical blobs keep one inline copy. Larger content uses chunks; completed multipart objects reference ordered extents. An ordinary overwrite creates a new version; an ordinary delete creates a marker. Short uploads may take a direct path; staged uploads remain invisible until the final transaction publishes their version.

## Concurrency and listing {#concurrency}

Same-key writes serialize the condition check and publication. Use ETag preconditions for conditional changes. List pages use indexed key order; a continuation token preserves cursor parameters across pages, while concurrent writes may change what appears later. Fork and copy share bytes and still generate metadata and WAL.

## Standby reads {#standby}

Route writes to the primary. A hot standby may serve stale reads and recovery may cancel long reads. Request metrics backed by writable tables are unavailable during recovery.

[Design](https://github.com/pgsty/pgs3/blob/v0.1.2/docs/design.md) · [Storage schema](https://github.com/pgsty/pgs3/blob/v0.1.2/docs/schema.md) · [Decisions](https://github.com/pgsty/pgs3/blob/v0.1.2/docs/decisions.md)
