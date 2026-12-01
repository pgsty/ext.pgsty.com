---
title: "Operate an endpoint"
description: "Run one endpoint per database and control traffic at a TLS proxy. Before accepting writes, verify worker identity, backup recovery and actual signed client requests."
weight: 40
---

Run one endpoint per database and control traffic at a TLS proxy. Before accepting writes, verify worker identity, backup recovery and actual signed client requests.

## Deployment and preflight {#preflight}

Record PostgreSQL minor and pgs3 package version. Budget slots for launcher, HTTP, GC and other workers. Verify a free Linux SO_REUSEPORT listener, restricted service role, database selection, disk/WAL headroom, proxy limits and backup encryption. Start with loopback. Choose an [automatic or manual launcher](/docs/pgs3/installation/).

## Terminate TLS in nginx {#proxy}

Point the certificate paths and name below at the service. Preserve the original Host (including port), path, query and signed headers. Keep proxy_pass free of a URI component. Select an upload cap and timeouts that match measured capacity.

```nginx
upstream pgs3_backend {
    server 127.0.0.1:9000;
    keepalive 64;
}

server {
    listen 443 ssl;
    server_name s3.example.internal;

    ssl_certificate     /etc/nginx/tls/s3.crt;
    ssl_certificate_key /etc/nginx/tls/s3.key;

    client_max_body_size 0;
    client_body_timeout 300s;

    location / {
        # No URI component on proxy_pass: retain the original request URI.
        proxy_pass http://pgs3_backend;
        proxy_http_version 1.1;
        proxy_set_header Host $http_host;
        proxy_set_header Connection "";
        proxy_request_buffering off;
        proxy_buffering off;
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
    }
}
```

## Primary and standby routing {#routing}

Route writes and read-after-write traffic to the primary. Probe pg_is_in_recovery(), worker readiness and a signed read. A standby write returns 503 ServiceUnavailable. Retry a version-sensitive write only after checking whether it committed; use an ETag or If-None-Match condition. Fence the old primary at failover before reenabling writes.

## Recover objects and credentials {#backup}

Use physical base backups with all tablespaces and WAL/PITR. Encrypt and restrict backups because they contain recoverable signing secrets. Keep traffic off after restore: verify library/catalog match, refcounts and pending uploads, sample inline and chunked object hashes, exercise tenant isolation, and disable credentials resurrected by PITR. Logical dump/restore and logical replication of object state lack a supported recovery path.

## Monitor workers and storage {#monitor}

```sql
SELECT worker_kind,desired,status,count(*) FROM pgs3.worker_state GROUP BY 1,2,3;
TABLE pgs3.stats;
```

Watch desired versus running workers, errors, latency buckets, in-flight requests, transfer bytes, pending ages/leases and GC backlog. Counters flush periodically; standby metrics may be absent. Check dead tuples, partitions, TOAST, checkpoints, WAL and replication lag. Keep autovacuum active; ANALYZE after bulk loads/forks. LISTEN pgs3 carries operation class only. Consumers needing replay need durable, access-controlled storage.

## Change configuration and stop {#changes}

Change one setting at a time. Reload, then verify the effective listener address, generation and a signed request on the new endpoint. A failed rebind can leave the old listener active. Drain traffic before stopping a pool; `pgs3.stop()` stops a dynamic pool, and postmaster shutdown also stops its workers. See [reload/restart behavior](/docs/pgs3/reference/configuration/#reload).

## Incident response {#incidents}

For TCP success with HTTP errors, compare worker state, target database and service grants. For signature failures behind a proxy, compare signed Host, raw URI, clock and region. If uploads remain pending, check leases and GC before intervening. For suspected refcount corruption pause writes and GC, preserve a backup and reconcile version, chunk and extent owners. After a worker failure inspect SQL logs and reopen traffic only after committed content and tenant isolation are verified.

## Upgrade, roll back and verify {#upgrade}

Take a recoverable physical backup. Follow the [SQL update procedure](/docs/pgs3/installation/#upgrade) with a controlled outage. Restore to a compatible physical point if rollback is required. Validate listing, reads, writes, tenant isolation, backup restoration and workload performance before routing production clients. [Acceptance record](/spec/pgs3/acceptance/) · [Performance measurements](/spec/pgs3/perf/).
