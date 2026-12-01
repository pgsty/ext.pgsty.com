---
title: "pg_opencc（opencc）"
description: "pg_opencc 把 OpenCC 带入 PostgreSQL，SQL 扩展名为 opencc。它可以转换简繁字形、台湾和香港用语，还可找出需要人工校对的歧义片段。"
weight: 30
---

pg_opencc 把 OpenCC 带入 PostgreSQL，SQL 扩展名为 `opencc`。它可以转换简繁字形、台湾和香港用语，还可找出需要人工校对的歧义片段。

## 基于词典的转换 {#mechanism}

词典和引擎随扩展一同编译。在同一版本中，转换表达式具有 IMMUTABLE 语义，可以用于表达式索引和存储生成列。升级到含新词典的版本时，要检查物化结果。

## 试转一个词组 {#example}

```sql
SELECT opencc.s2twp('安装内存条');
```

[安装扩展](/zh/docs/opencc/installation/)后执行，结果为 `安裝記憶體模組`。想保留原词只换字形时，可在[使用指南](/zh/docs/opencc/usage/)中选择对应配置。
