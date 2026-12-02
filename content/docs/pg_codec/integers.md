---
title: "Integers in another base"
description: "Represent a signed bigint in bases 2 through 36 or base 62. Choose a digit alphabet and minimum width for a human-readable identifier, then decode it to the original integer."
weight: 30
icon: fa-solid fa-hashtag
draft: true
---

## Keep the sign outside the width {#sign}

```sql
SELECT codec.int_encode(-35, 36, min_length => 3) AS printed,
       codec.int_decode('-00Z', 36) AS parsed,
       codec.int_decode('z', 62) AS base62_lower;
```

```text
-00z | -35 | 61
```

Bases 2–36 use the leading digits of `0123456789abcdefghijklmnopqrstuvwxyz`. Reading the default alphabet ignores letter case. Base 62 uses 0–9, A–Z, a–z in that order and treats case as significant. The complete signed bigint range is available. Leading zero digits are valid. A leading plus, surrounding whitespace, an isolated minus or overflow raises an error.

## Use a custom digit set {#custom}

```sql
SELECT codec.int_encode(-1, 2, min_length => 3, alphabet => 'xY') AS token,
       codec.int_decode('-xxY', 2, alphabet => 'xY') AS original;
```

```text
-xxY | -1
```

Supply exactly one distinct printable non-space ASCII character for each digit. With a custom alphabet, case is significant and the minus sign is reserved. Set `min_length` to the number of digits required by the application. The value must be nonnegative.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `codec.int_encode(value bigint, radix integer, min_length integer DEFAULT 0, alphabet text DEFAULT NULL)` | `text` | <span id="int_encode"></span>Format the sign and magnitude. Pad to min_length digits with the first alphabet character. |
| `codec.int_decode(s text, radix integer, alphabet text DEFAULT NULL)` | `bigint` | <span id="int_decode"></span>Read a numeral with the given radix and alphabet into the signed bigint range. |
{.fields meta="type"}
