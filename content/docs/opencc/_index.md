---
title: "pg_opencc (opencc)"
description: "pg_opencc packages OpenCC inside PostgreSQL under the SQL extension name opencc. Use it to convert Chinese character forms or regional vocabulary, or inspect ambiguous conversions before publishing."
weight: 30
---

pg_opencc packages OpenCC inside PostgreSQL under the SQL extension name `opencc`. Use it to convert Chinese character forms or regional vocabulary, or inspect ambiguous conversions before publishing.

## Dictionary-backed conversion {#mechanism}

The shared library embeds OpenCC and fixed dictionaries. An immutable conversion expression can therefore be used in an expression index or a stored generated column. Results can change when a new extension release changes dictionaries.

## Try a phrase {#example}

```sql
SELECT opencc.s2twp('安装内存条');
```

After [installation](/docs/opencc/installation/), this returns `安裝記憶體模組`. Choose a region-aware route when the reader needs local vocabulary.
