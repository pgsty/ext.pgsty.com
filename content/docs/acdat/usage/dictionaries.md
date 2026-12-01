---
title: "Compile and publish dictionaries"
description: "Keep source rules in an application table when IDs, review history or rollback matter. Store or publish the compiled machine once per rule set."
weight: 10
---

Keep source rules in an application table when IDs, review history or rollback matter. Store or publish the compiled machine once per rule set.

## Compile arrays or rows {#build}

```sql
CREATE TEMP TABLE ext_rules(id bigint PRIMARY KEY, pattern text, replacement text, priority integer);
INSERT INTO ext_rules VALUES (10,'cat','dog',0),(20,'catalog','index',0);
SELECT acdat.contains('catalog', acdat.compile(pattern,id,replacement,priority))
FROM ext_rules;
```

Parallel arrays must be one-dimensional with equal lengths. Patterns must be present and nonempty, explicit IDs unique and non-NULL. Repeated literal text may have different IDs. Missing priorities count as zero. A typed empty array builds an empty machine. A NULL pattern array or an aggregate over no rows returns NULL. Groups can compile independent machines. Canonical ordering makes the source fingerprint independent of row order when the rule IDs are stable.

## Publish, activate and roll back {#publish}

```sql
CREATE TEMP TABLE ext_builds(version bigint, id bytea);
INSERT INTO ext_builds SELECT 1, acdat.publish('site_demo',1,acdat.compile(pattern,id,replacement,priority))
FROM ext_rules;
SELECT acdat.activate('site_demo',id) FROM ext_builds WHERE version=1;
INSERT INTO ext_rules VALUES (30,'bird','finch',0);
INSERT INTO ext_builds SELECT 2, acdat.publish('site_demo',2,acdat.compile(pattern,id,replacement,priority))
FROM ext_rules;
SELECT acdat.activate('site_demo',id) FROM ext_builds WHERE version=2;
SELECT version, acdat.contains('bird',machine) FROM acdat.active_machine WHERE name='site_demo';
SELECT acdat.activate('site_demo',id) FROM ext_builds WHERE version=1;
SELECT acdat.retire_build('site_demo',id) FROM ext_builds WHERE version=2;
```

Publish records an immutable semantic version and returns a dictionary-scoped build ID. Save that ID. Activation moves a pointer visible according to the reader’s MVCC snapshot. Roll back by reactivating an earlier ready build. Retire a build after switching traffic away from it. Keep source rules and optional source-reference JSON so an inactive payload can be rebuilt after restore.

## Reference {#reference}

See the [SQL reference](/docs/acdat/reference/#build).
