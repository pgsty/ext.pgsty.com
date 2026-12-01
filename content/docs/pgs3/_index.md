---
title: "pgs3"
description: "Serve versioned objects through an S3 endpoint backed by PostgreSQL. Use it for tenant-isolated artifacts when application rows and object data need the same backup and recovery point."
weight: 20
---

Serve versioned objects through an S3 endpoint backed by PostgreSQL. Use it for tenant-isolated artifacts when application rows and object data need the same backup and recovery point.

> [!WARNING]
> pgs3 is early alpha. Small-object GET/PUT and the 100,000-object bucket fork missed their release targets. Size your workload against the [measured limits](/docs/pgs3/limits/).

## Choose an interface {#capabilities}

| Task | Interface |
| --- | --- |
| Create buckets, upload, list, copy and read versions | [S3 API](/docs/pgs3/reference/s3-compatibility/) |
| Restore a version or fork the latest state of a bucket | [SQL](/docs/pgs3/usage/sql/) |
| Map keys to PostgreSQL roles and isolate tenants | [Tenants](/docs/pgs3/usage/tenants/) |

## First object {#start}

A PostgreSQL worker accepts signed HTTP requests. SQL controls visibility, versions and authorization. Follow [Getting started](/docs/pgs3/getting-started/) for a loopback endpoint or review the [architecture](/docs/pgs3/architecture/) before sizing it.
