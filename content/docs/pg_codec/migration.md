---
title: "Migration and existing identifiers"
description: "Match bytes and types when replacing older Base58, base36, base62 or URL-encoding calls. Keep enough information to continue resolving links issued by Hashids."
weight: 70
icon: fa-solid fa-arrows-rotate
draft: true
---

## Match stored values {#values}

| Existing extension | Replacement and boundary |
| --- | --- |
| `pg_base58` | For its Bitcoin alphabet use `codec.encode` and `codec.decode` with `base58`. Preserve leading zero bytes. Malformed input raises a different error in the two extensions. |
| `base36` | Reproduce numeric display with `codec.int_encode(n, 36)` and parse with `codec.int_decode(s, 36)`. Existing base36 and bigbase36 columns, casts and indexes still depend on their original types. |
| `base62` | Display nonnegative numbers with `codec.int_encode(n, 62)`. The older `bigbase62_encode` had different behavior for negative and NULL inputs. |
| `url_encode` | For UTF-8 field values use `component`. The old full-URI and %uXXXX forms require separate handling. Select `form` explicitly when a plus stands for a space. |

```sql
SELECT codec.encode(decode('0001', 'hex'), 'base58') AS old_base58,
       codec.int_encode(-62, 62) AS signed_base62,
       codec.percent_encode('a/b?c', 'component') AS one_url_field;
```

```text
12 | -10 | a%2Fb%3Fc
```

## Keep historical Hashids resolvable {#links}

An existing Hashids deployment may use a salt, an alphabet and a minimum length. Keep those settings and the old decoder, or store a mapping from old strings to their underlying numeric IDs. Issue Sqids under a distinguishable URL or version. In the migration fixture, Hashids emits `gN3` for 1000 and default Sqids emits `pnd`. Default Sqids successfully decodes `gN3` as 1959. Select the decoder by route or version before decoding.

```sql
SELECT codec.sqids_encode(ARRAY[1000]::bigint[]) AS new_code,
       codec.sqids_decode('pnd') AS ids;
```

```text
pnd | {1000}
```

Compare representative old rows, including NULL, empty values, leading zeros and published links, before changing persisted expressions. The source checkout includes fixtures for all five older extensions and a dump/restore comparison in `test/legacy_sql.sh`. [Sqids use and configuration](../sqids/)

## Preserve Sqids issued by early SQL_ASCII builds {#early-sql-ascii}

Early development builds ignored custom blocklist words containing non-ASCII bytes in SQL_ASCII databases. If your list contains the Kelvin sign `K` and you have issued links, save the original settings and materialize a mapping of issued strings to IDs on a copy using the old binary before replacing it. To retain the old writer, remove whole words containing non-ASCII bytes from its custom list. Pass an explicit empty array if all words are removed. Verify stored generated values and expression-index lookups by issued code both before and after restoring the copy. The default list and all-ASCII configurations preserve their previously issued codes.
