---
title: "Getting started"
description: "Install the extension, then run a grouped query and a three-row moving window. Inspect the installed functions and set the memory budget for an exact calculation."
weight: 10
icon: fa-solid fa-rocket
draft: true
---

## Install in a database {#install}

From the `pg_agg` source directory, use the `pg_config` for the server that will load the extension. Its development headers and PGXS must be installed. If several majors are installed, replace `pg_config` below with the full path to the target binary. Run the install step with permission to write to that PostgreSQL installation.

```bash
make PG_CONFIG=pg_config
make install PG_CONFIG=pg_config
```

Connect to the target database as a role with `CREATE` on the database. Enable the extension and read its installed version and schema.

```sql
CREATE EXTENSION pg_agg;
```

```sql
SELECT extversion, extnamespace::regnamespace AS schema
FROM pg_extension WHERE extname = 'pg_agg';
```

```text
0.6.0 | agg
```

Grant the application role access to the schema. This assumes the role `analyst` already exists.

```sql
GRANT USAGE ON SCHEMA agg TO analyst;
```

For an existing installation, install the updated server files first. The extension owner can then run `ALTER EXTENSION pg_agg UPDATE TO '0.6.0'` in each database. The supplied upgrade path starts at 0.1.0.

## Group a set of readings {#group}

Return the median latency, the count of distinct latencies and the latest status per service. Each sequence number is unique within its service.

```sql
WITH events(service, seq, ms, status) AS (
  VALUES ('api',1,20,'ready'), ('api',2,40,'busy'), ('api',3,20,'ready'),
         ('db',1,10,'idle'),  ('db',2,30,'busy')
)
SELECT service, agg.median(ms) AS median_ms,
       agg.count_distinct(ms) AS different, agg.max_by(status,seq) AS latest
FROM events GROUP BY service ORDER BY service;
```

```text
api | 20 | 2 | ready
db | 20 | 2 | busy
```

## Slide the frame {#window}

Add `OVER` to retain one output row per event. Here `ROWS BETWEEN 2 PRECEDING AND CURRENT ROW` uses at most three readings, including the current one. Filtering the aggregate affects the calculation within its frame and keeps the original output rows.

```sql
WITH readings(seq, ms) AS (VALUES (1,10), (2,30), (3,20), (4,30))
SELECT seq, ms, agg.median(x => ms) OVER w AS median_ms,
       agg.count_distinct(ms) OVER w AS distinct_ms
FROM readings
WINDOW w AS (ORDER BY seq ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
ORDER BY seq;
```

```text
1 | 10 | 10 | 1
2 | 30 | 20 | 2
3 | 20 | 20 | 3
4 | 30 | 30 | 2
```

Add `PARTITION BY service` for a separate window per service. Use a unique tie-breaker in the window’s `ORDER BY` when timestamps can repeat. Call grouped aggregates with positional arguments. Window calls and array scalar functions also accept named arguments.

For parameters such as the fraction, top count, trim proportions, histogram bounds and XIRR starting guess, every participating row of a group or frame must supply the same value. Switching between NULL and a non-NULL parameter within that set is an error. For arrays of fractions, the dimensions and lower bounds must match too.

## Limit memory per state {#memory}

| Setting | Type | Default | Effect |
| --- | --- | --- | --- |
| `agg.max_state_mem` | integer, PostgreSQL memory units | `256MB` | Limits an individual group state, a worker’s partial state, a window state or a single array call. Concurrent states each receive their own budget. |
{.fields meta="type default"}

An exact quantile over a large group can reach this limit. Narrow the group or frame, reduce the number of histogram buckets if applicable, or have an authorized role raise the limit for that transaction. The state takes its budget when it is created. Query-wide memory can exceed one state’s allowance.

```sql
BEGIN;
SET LOCAL agg.max_state_mem = '64MB';
SELECT agg.array_median(ARRAY[1,3,5]::float8[]);
COMMIT;
```

A superuser can delegate changes to this setting with `GRANT SET ON PARAMETER agg.max_state_mem TO analyst`. Array functions are `STABLE STRICT` and check the active budget on each execution, including prepared queries.

## Look up a function {#lookup}

Use `\da agg.*` in psql to list aggregates. The following SQL groups the installed public interfaces by kind, excluding the extension’s private support functions.

```sql
SELECT CASE p.prokind WHEN 'a' THEN 'aggregate' ELSE 'array function' END AS kind,
       count(DISTINCT p.proname) AS names, count(*) AS signatures
FROM pg_proc AS p
JOIN pg_depend AS d ON d.classid = 'pg_proc'::regclass AND d.objid = p.oid
JOIN pg_extension AS e ON d.refclassid = 'pg_extension'::regclass AND d.refobjid = e.oid
WHERE e.extname = 'pg_agg' AND d.deptype = 'e'
  AND p.pronamespace = 'agg'::regnamespace AND left(p.proname,1) <> '_'
GROUP BY p.prokind ORDER BY 1;
```

```text
aggregate | 36 | 51
array function | 24 | 32
```
