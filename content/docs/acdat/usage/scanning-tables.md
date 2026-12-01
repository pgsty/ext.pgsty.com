---
title: "Scan application tables"
description: "Apply a single machine to a set of candidate rows. Preserve the rule ID and build identity if hits will later be audited or used for reverse lookup."
weight: 40
---

Apply a single machine to a set of candidate rows. Preserve the rule ID and build identity if hits will later be audited or used for reverse lookup.

## Filter and enumerate {#scan}

```sql
CREATE TEMP TABLE ext_documents(id bigint, body text);
INSERT INTO ext_documents VALUES (1,'cat in catalog'),(2,'bird');
CREATE TEMP TABLE ext_scan_machine AS SELECT acdat.compile(ARRAY['cat','catalog']) AS machine;
SELECT id FROM ext_documents WHERE acdat.contains(body,(SELECT machine FROM ext_scan_machine));
SELECT d.id,h.pattern_id,h.start_byte
FROM ext_documents d CROSS JOIN LATERAL acdat.matches(d.body,(SELECT machine FROM ext_scan_machine)) h
ORDER BY d.id,h.start_byte,h.pattern_id;
```

## Join and materialize {#persist}

Join `pattern_id` to the application rule table for labels and metadata. For repeated reverse lookups persist one row per hit, including document identity, location and the dictionary build. Index the rule ID in that relation. Rebuild derived hits when source documents or rules change. Inspect the machine subplan for repeated scans under parallel execution.

[Plan guidance](/docs/acdat/operations/#performance)
