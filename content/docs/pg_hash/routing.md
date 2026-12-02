---
title: "Jump consistent hash"
description: "Map a stable 64-bit key to a numbered bucket. Keep old bucket numbers in place when growing a shard set so only keys assigned to the added bucket need to move."
weight: 70
icon: fa-solid fa-shuffle
draft: true
---

## Route an integer or a string {#bucket}

```sql
SELECT hash.jump_consistent(256, 1024) AS bucket_for_256,
       hash.jump_consistent(hash.farm_fingerprint64('account-42'), 16) AS account_bucket;
```

```text
520 | 11
```

The bucket range is 0 through `num_buckets - 1`. A negative `bigint` still supplies a valid 64-bit key. One bucket always returns 0. Zero or a negative bucket count raises an error. For text account IDs, keep the input encoding and fingerprint stable across writers.

## Check which keys move on growth {#growth}

```sql
WITH assignments AS (
  SELECT hash.jump_consistent(k, 16) AS old_bucket,
         hash.jump_consistent(k, 17) AS new_bucket
  FROM generate_series(1, 1000) AS keys(k)
)
SELECT bool_and(new_bucket = old_bucket OR new_bucket = 16) AS grows_at_end,
       count(*) FILTER (WHERE new_bucket <> old_bucket) AS moved
FROM assignments;
```

```text
t | 56
```

Maintain the mapping from bucket number to physical shard separately. Renumbering the old buckets changes the destination even for a key whose computed bucket stayed the same.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `hash.jump_consistent(key bigint, num_buckets integer)` | `integer` | <span id="jump_consistent"></span>Return a zero-based bucket for all 64 bits of the key and a positive bucket count. |
{.fields meta="type"}
