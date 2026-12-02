---
title: "Output and memory limits"
description: "Bound the plaintext accepted from a stream and the temporary memory used by a codec or trainer. Estimate both budgets when processing many members or training groups concurrently."
weight: 50
icon: fa-solid fa-gauge-high
draft: true
---

## Choose a budget {#settings}

| Setting | Type | Default | Applies to |
| --- | --- | --- | --- |
| `compression.max_output_size` | memory size | `256MB` | Total plaintext bytes across every member of one decompress or validation call. Validation counts even discarded output. |
| `compression.max_work_mem` | memory size | `256MB` | Temporary buffers, native codec state and dictionaries per call, or samples and workspace per dictionary-training group. |
{.fields meta="type default"}

A value of zero is a zero-byte budget. Multiple groups or workers can hold separate states at the same time. A returned `bytea` must also fit the PostgreSQL single-value limit. To inspect the active values in psql, first call `compression.formats()` in that session to load the module, then run `SHOW compression.max_output_size` and `SHOW compression.max_work_mem`.

## Limit a single transaction {#transaction}

```sql
BEGIN;
SET LOCAL compression.max_output_size = '8MB';
SET LOCAL compression.max_work_mem = '32MB';
SELECT compression.is_valid(compression.compress('batch'::bytea, 'gzip'), 'gzip');
COMMIT;
```

A superuser or a role granted `SET` on the parameter can change it. When a budget is reached, reduce the input or the training set, or raise the applicable limit for that job. The error reports which setting was exceeded.
