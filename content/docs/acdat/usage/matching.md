---
title: "Find literal matches"
description: "Use contains to filter rows and matches to enumerate occurrences. Choose a leftmost policy when a span must belong to a single rule."
weight: 20
---

Use `contains` to filter rows and `matches` to enumerate occurrences. Choose a leftmost policy when a span must belong to a single rule.

## Read hit positions {#hits}

```sql
SELECT pattern_id,start_byte,start_char,byte_length
FROM acdat.matches('猫cat',acdat.compile(ARRAY['cat','猫']))
ORDER BY start_byte,pattern_id;
SELECT * FROM acdat.matches(decode('00ff00','hex'),acdat.compile(ARRAY[decode('ff','hex')]));
```

Offsets start at one. Text reports bytes and Unicode code points; a grapheme may span several code points. Binary hits have NULL character fields. Add ORDER BY for stable output.

## Overlap and limits {#policy}

All-overlapping includes prefixes, suffixes and duplicate text under different IDs. The leftmost policies consume a chosen span before continuing. At the same start, choose length or priority first according to the [policy table](/docs/acdat/reference/#policies). The hit limit counts raw overlaps before resolution; the next candidate above the cap raises an error. An outer LIMIT cannot bound the materialized set.

## Text and binary input {#encoding}

Text compares exact encoding bytes. Case folding, collation rules, normalization and word boundaries are outside this operation. Normalize input and patterns identically if needed. Track an offset map before using normalized positions on the original string. The text API accepts UTF8 and single-byte server encodings. Use `bytea` for other encodings or arbitrary bytes.
