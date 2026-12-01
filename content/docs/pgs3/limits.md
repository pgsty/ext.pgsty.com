---
title: "Workload and compatibility limits"
description: "Check the largest object, expected request rate and bucket size before choosing pgs3. The release evidence measures particular workloads on specific hardware."
weight: 70
---

Check the largest object, expected request rate and bucket size before choosing pgs3. The release evidence measures particular workloads on specific hardware.

## Object and memory limits {#storage}

A full GET materializes a SQL bytea and Rust buffer. Range GET bounds the returned slice. The 5 GiB parser ceiling is unsuitable as a memory budget; set a much smaller tested proxy limit. A key can hold up to 1,024 encoded bytes and cannot contain NUL. One signed aws-chunked data chunk is capped at 1 MiB. Inline and multipart payload sharing saves persistent copies; it does not prove a bound on peak memory.

## Measured release gates {#performance}

The PG17 Docker Desktop object-size sweep missed the small GET/PUT targets. Forking the latest state of 100,000 objects took 1944.071 ms against a one-second target; the 8 MiB PUT and LIST gates passed. Re-run the relevant workload, concurrency and durability settings on deployment hardware. [Environment, data and full curves](/spec/pgs3/perf/).

## Client and deployment boundaries {#compatibility}

One Linux endpoint serves one database. HTTP/1.1 persistence is sequential. S3 subresources and storage classes beyond the [API list](/docs/pgs3/reference/s3-compatibility/) are unsupported. A hot standby can serve stale reads and redirectable writes receive 503. LIST pagination has no cross-page snapshot. Use PostgreSQL physical recovery and test restored credentials. Background workers compete with SQL for memory, I/O and WAL. [Operational procedures](/docs/pgs3/operations/) · [Release acceptance](/spec/pgs3/acceptance/).
