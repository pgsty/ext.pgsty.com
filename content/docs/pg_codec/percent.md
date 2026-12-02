---
title: "URL components and form fields"
description: "Escape one URL component or one form field. Use the text functions for UTF-8 on the wire and the byte functions for arbitrary octets, including zero."
weight: 60
icon: fa-solid fa-percent
draft: true
---

## Encode a field containing spaces and plus signs {#spaces}

```sql
SELECT codec.percent_encode(' +~*', 'component') AS component,
       codec.percent_encode(' +~*', 'form') AS form_field,
       codec.percent_decode('a+b%2Bc', 'form') AS decoded;
```

```text
%20%2B~%2A | +%2B%7E* | a b+c
```

Both formats leave letters, digits, hyphen, dot and underscore literal. A component also keeps tilde and uses %20 for space. A form field keeps the asterisk and writes space as +. Both write a literal plus as %2B. Escape each field before adding URL delimiters. On input, a bare + becomes a space only in form mode. Hex digits in escapes may be lowercase.

## Choose text or binary output {#bytes}

```sql
SELECT codec.percent_encode('é', 'component') AS utf8_wire,
       codec.percent_decode('%C3%A9', 'component') AS decoded_text,
       encode(codec.decode('%00%ff', 'component'), 'hex') AS raw_hex;
```

```text
%C3%A9 | é | 00ff
```

The text decoder requires valid UTF-8 that PostgreSQL can store in the target database encoding. A NUL byte, invalid UTF-8 or an unrepresentable character raises an error. A percent escape needs two hex digits. For binary fields, use [codec.encode and codec.decode](../bytes/#functions) with the same `component` or `form` name.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `codec.percent_encode(s text, format text)` | `text` | <span id="percent_encode"></span>Convert database text to UTF-8 and percent-encode each required byte in uppercase hex. |
| `codec.percent_decode(s text, format text)` | `text` | <span id="percent_decode"></span>Unescape bytes, validate UTF-8 and return text in the database encoding. |
{.fields meta="type"}
