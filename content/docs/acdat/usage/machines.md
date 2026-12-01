---
title: "Inspect and transport machines"
description: "Inspect a machine before publishing it or exchanging it between databases. Use the source fingerprint for rule identity and the artifact checksum for the compiled payload."
weight: 50
---

Inspect a machine before publishing it or exchanging it between databases. Use the source fingerprint for rule identity and the artifact checksum for the compiled payload.

## Inspect a build {#inspect}

```sql
WITH d AS (SELECT acdat.compile(ARRAY['猫','cat']) AS m)
SELECT acdat.info(m)->>'engine' AS engine,encode(acdat.source_fingerprint(m),'hex') AS rules,
       encode(acdat.build_fingerprint(m),'hex') AS build,encode(acdat.artifact_checksum(m),'hex') AS payload
FROM d;
```

`info` includes format and compiler versions, input kind and encoding, pattern/state/slot counts, maximum pattern lengths, replacement and compiled sizes. A source fingerprint covers canonical rules; a build fingerprint incorporates compiler, engine and format.

## Round-trip the artifact {#transport}

```sql
WITH blob AS (SELECT acdat.export(acdat.compile(ARRAY['cat'])) AS bytes)
SELECT acdat.validate(bytes), acdat.contains('cat',acdat.import(bytes)) FROM blob;
```

Keep the complete bytea value. Validation returns false on malformed data; import reports an error. Transfer text machines between databases with the same compatible encoding. A binary machine is independent of database text encoding.

See the [SQL reference](/docs/acdat/reference/#inspection).
