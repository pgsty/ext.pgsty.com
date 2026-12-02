---
title: "Byte encodings"
description: "Use a named wire format to turn any bytea into text. Specify the writer’s padding, line breaks, separators or alphabet when a receiving protocol requires a canonical spelling."
weight: 20
icon: fa-solid fa-code
draft: true
---

## Match the receiving format {#formats}

| Format | Default output | Options |
| --- | --- | --- |
| `hex` | Lowercase, no separators | `upper`, `sep`, `group_bytes` |
| `base64` | Standard alphabet, trailing = padding, LF wrapping at 76 columns | `pad`, `wrap` |
| `base64url` | URL alphabet (- and _), no padding or line breaks | `pad`, `wrap` |
| `base32` | A–Z and 2–7, uppercase, padded | `pad`, `upper` |
| `base32hex` | 0–9 and A–V, uppercase, padded | `pad`, `upper` |
| `base58` | Bitcoin alphabet, one leading 1 per leading zero byte | `alphabet` |
| `component`, `form` | Percent escapes, with different rules for spaces | See [percent encoding](../percent/) |

Specify only options accepted by the format. For `base64` and `base64url`, `wrap => 0` produces one line. A positive width must be a multiple of four. At an exact line boundary formed by complete three-byte groups, the encoder writes an LF even at the end. [RFC 4648](https://www.rfc-editor.org/rfc/rfc4648)

## Group hex bytes from either end {#hex}

```sql
WITH input AS (SELECT decode('010203', 'hex') AS b)
SELECT codec.encode(b, 'hex', sep => ':', group_bytes => 2) AS from_right,
       codec.encode(b, 'hex', sep => ':', group_bytes => -2) AS from_left
FROM input;
```

```text
01:0203 | 0102:03
```

Choose a single visible ASCII separator outside the hex digits. With a separator, `group_bytes` defaults to 1 and must be nonzero. Decode with the same separator and grouping. Without a separator, relaxed hex accepts mixed case and spaces, tabs, CR or LF between complete bytes or at the ends.

## Choose a Base32 or Base58 alphabet {#alphabets}

```sql
SELECT codec.encode('f'::bytea, 'base32') AS b32,
       codec.encode('f'::bytea, 'base32hex', pad => false, upper => false) AS b32hex,
       codec.encode(decode('000001', 'hex'), 'base58') AS bitcoin;
```

```text
MY====== | co | 112
```

Base58 accepts `bitcoin`, `flickr`, `ripple` or exactly 58 distinct printable non-space ASCII characters. Choose the same alphabet at both ends. Empty bytes encode to empty text. Base58 input accepts only members of the selected alphabet.

Use Base58 for short identifiers. Conversion time grows roughly quadratically with the length of the significant payload. For bulk binary data, choose Base64 when the protocol permits it.

## Validate the spelling as well as the bytes {#strict}

```sql
SELECT codec.is_valid('my', 'base32') AS readable,
       codec.is_valid('my', 'base32', strict => true) AS canonical_default,
       codec.is_valid('my', 'base32', strict => true,
                      upper => false, pad => false) AS canonical_custom;
```

```text
t | f | t
```

Relaxed Base32 and Base64 ignore space, tab, CR and LF and accept either full padding or none. Base32 also accepts mixed case. Strict mode checks byte-for-byte equality with re-encoding under the same options, including unused padding bits. An unknown format, an invalid option, a size limit or cancellation can still raise an error in `is_valid`.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `codec.encode(data bytea, format text, pad boolean DEFAULT NULL, wrap integer DEFAULT NULL, upper boolean DEFAULT NULL, sep text DEFAULT NULL, alphabet text DEFAULT NULL, group_bytes integer DEFAULT NULL)` | `text` | <span id="encode"></span>Write the canonical text for the chosen format and options. |
| `codec.decode(s text, format text, strict boolean DEFAULT false, pad boolean DEFAULT NULL, wrap integer DEFAULT NULL, upper boolean DEFAULT NULL, sep text DEFAULT NULL, alphabet text DEFAULT NULL, group_bytes integer DEFAULT NULL)` | `bytea` | <span id="decode"></span>Return the original bytes. Malformed input or a strict spelling mismatch raises an error. |
| `codec.is_valid(s text, format text, strict boolean DEFAULT false, pad boolean DEFAULT NULL, wrap integer DEFAULT NULL, upper boolean DEFAULT NULL, sep text DEFAULT NULL, alphabet text DEFAULT NULL, group_bytes integer DEFAULT NULL)` | `boolean` | <span id="is_valid"></span>Return whether decode would accept this text under the same settings. A format or option error still raises an error. |
{.fields meta="type"}
