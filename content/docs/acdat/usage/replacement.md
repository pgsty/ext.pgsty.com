---
title: "Literal replacement"
description: "Rewrite matched spans in a single pass. Use a replacement-bearing dictionary when overlapping terms must follow a deterministic policy."
weight: 30
---

Rewrite matched spans in a single pass. Use a replacement-bearing dictionary when overlapping terms must follow a deterministic policy.

## Rewrite a value {#example}

```sql
SELECT acdat.replace('catalog and cat',acdat.compile(
    ARRAY['cat','catalog'],ARRAY[1,2]::bigint[],ARRAY['dog','index']));
```

The result is `index and dog`. Replacement text is literal. An empty replacement deletes a span, and choosing a NULL replacement raises an error. The output of one rule is never rescanned in the same call. The bytea overload follows the same rules.

## Bound the rewrite {#limits}

Choose one of the two leftmost policies. Set candidate and output byte limits to fit the workload. A bound on output bytes matters even for a short input if a rule expands it substantially.

See the [SQL reference](/docs/acdat/reference/#scan).
