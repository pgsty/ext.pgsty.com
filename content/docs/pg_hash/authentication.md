---
title: "HMAC, SHA-1 and SipHash"
description: "Produce HMAC tags for a shared-key protocol, reproduce SHA-1 digests for existing data, or compute SipHash-2-4 for a keyed 64-bit lookup. Match the key bytes and output width at both ends."
weight: 60
icon: fa-solid fa-key
draft: true
---

## Reproduce an HMAC-SHA-256 test vector {#tag}

```sql
SELECT encode(hash.hmac('Hi There'::bytea, decode(repeat('0b', 20), 'hex'),
                        'SHA256'), 'hex') AS tag;
```

```text
b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7
```

The example key belongs to RFC 4231. In application queries bind the actual key as a parameter. Algorithm names are `md5`, `sha1`, `sha224`, `sha256`, `sha384` and `sha512` (ASCII case-insensitive, no added hyphens or spaces). Digest lengths are 16, 20, 28, 32, 48 and 64 bytes respectively. The PostgreSQL crypto provider determines which algorithms are available under local policy. [RFC 4231 test case 1](https://www.rfc-editor.org/rfc/rfc4231#section-4.2)

```sql
SELECT hash.hmac('message'::text, 'key'::text, 'sha256')
     = hash.hmac(convert_to('message', 'UTF8'), convert_to('key', 'UTF8'), 'sha256')
       AS same_ascii_tag;
```

```text
t
```

## Check an existing SHA-1 digest {#digest}

```sql
SELECT encode(hash.sha1('abc'::text), 'hex') AS digest,
       hash.sha1(decode('616263', 'hex')) = hash.sha1('abc'::text) AS same_bytes;
```

```text
a9993e364706816aba3e25717850c26c9cd0d89d | t
```

Use SHA-1 when the stored or external format already specifies SHA-1. For a new shared-key protocol, HMAC-SHA-256 gives the recipient a tag that depends on both message and key.

## Check a keyed 64-bit hash {#keyed}

```sql
WITH sample AS (SELECT decode('000102030405060708090a0b0c0d0e0f', 'hex') AS k)
SELECT hash.siphash24(''::text, k) AS from_text,
       hash.siphash24(''::bytea, k) AS from_bytes
FROM sample;
```

```text
8246050544436514353 | 8246050544436514353
```

The SipHash key is binary for both overloads. A 32-character hex key must first be decoded to 16 bytes. Keep each key with the protocol or lookup table whose values depend on it.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `hash.hmac(data bytea, key bytea, algorithm text)` | `bytea` | <span id="hmac"></span>Compute an HMAC digest for the selected algorithm. Text data pairs with a text key and binary data with a binary key. |
| `hash.hmac(data text, key text, algorithm text)` | `bytea` | Compute an HMAC digest for the selected algorithm. Text data pairs with a text key and binary data with a binary key. |
| `hash.sha1(data bytea)` | `bytea` | <span id="sha1"></span>Return the standard 20-byte SHA-1 digest of the input for legacy interoperability. |
| `hash.sha1(data text)` | `bytea` | Return the standard 20-byte SHA-1 digest of the input for legacy interoperability. |
| `hash.siphash24(data bytea, key bytea)` | `bigint` | <span id="siphash24"></span>Compute SipHash-2-4 using an exactly 16-byte key and return its 64-bit value in bigint. |
| `hash.siphash24(data text, key bytea)` | `bigint` | Compute SipHash-2-4 using an exactly 16-byte key and return its 64-bit value in bigint. |
{.fields meta="type"}
