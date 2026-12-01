---
title: "Operate acdat"
description: "Separate dictionary administration from scanning. Preserve source rules and measure the plan on representative data before rolling out a large build."
weight: 30
---

Separate dictionary administration from scanning. Preserve source rules and measure the plan on representative data before rolling out a large build.

## Privileges {#privileges}

A superuser installs the extension. PUBLIC can use the schema and scan functions. Grant scan-only roles SELECT on `acdat.active_machine` when they need named dictionaries. Publication requires EXECUTE on the three management functions and privileges on their tables because they run as the invoker.

```sql
CREATE ROLE ext_dict_admin;
GRANT SELECT,INSERT,UPDATE,DELETE ON acdat.dictionary,acdat.dictionary_version,
    acdat.dictionary_build,acdat.dictionary_build_data,acdat.active_dictionary TO ext_dict_admin;
GRANT EXECUTE ON FUNCTION acdat.publish(text,bigint,acdat.machine,jsonb),
    acdat.activate(text,bytea),acdat.retire_build(text,bytea) TO ext_dict_admin;
```

## Backup, restore and replication {#recovery}

A logical dump carries dictionary/version/build metadata, active pointers and active payloads. Recompile inactive payloads from separately backed-up source rules. Physical backup, PITR and physical replication include all logged payloads. Install a compatible library on the restore host. For logical replication, provision the extension on subscribers and replicate metadata, payload and activation in one transaction, or rebuild independently.

## Size and plan the scan {#performance}

Compile once outside the row loop. Narrow rows with existing indexes and use contains for existence checks. Bound overlap-heavy output. Each parallel worker can hold its own machine/cache and results. In EXPLAIN (ANALYZE, BUFFERS), inspect the machine scan’s loops; an uncorrelated scalar subquery can load it as an InitPlan. Benchmark compilation memory separately from steady scans with the actual rule set.

For bulk filtering choose contains. For a large hit export, stream rows through a cursor to bound client buffering. Measure cold and warm machine-cache latency separately for point queries.

[Performance measurements](/spec/acdat/performance/) · [Benchmark notes](/spec/acdat/benchmark/)

## Diagnose errors {#errors}

| Message | Action |
| --- | --- |
| `acdat compile failed: pattern ID 1 is duplicated` | Assign unique IDs. |
| `acdat scan failed: match count exceeds limit 2` | Reduce overlap or raise the measured cap. |
| `acdat pattern ID 1 has no replacement` | Set a literal replacement before rewriting. |
| `cannot retire the active acdat build` | Activate another ready build first. |
| `acdat machine input kind does not match function input` | Use the matching text or bytea overload. |

Cast empty arrays explicitly. An empty aggregate yields NULL. For a missing active machine check the dictionary name, ready build and payload. For permission errors check both function and relation grants.

## Uninstall {#uninstall}

> [!WARNING]
> Dropping acdat removes its managed data. CASCADE can also drop dependent application objects. Back up source rules, inspect dependencies and test restoration before removing the extension.
