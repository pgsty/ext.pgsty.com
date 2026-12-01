---
title: "acdat 发布说明"
description: "早期标签使用 bytea 格式，0.1.0 起提供带类型的 SQL 接口。升级前先安装版本化脚本。"
weight: 10
type: "blog"
blog_index: "table"
icon: fa-solid fa-diagram-project
---

早期标签使用 bytea 格式，0.1.0 起提供带类型的 SQL 接口。升级前先安装版本化脚本。

## 历史 {#history}

源头是 2018 年的 Go 库 Vonng/ac。2022 年的 PG14 原型提供 contains，2024 年适配 PG16 并新增替换，2026 年以 PGXS 和带类型的机器重建。原始 Go 基准的词表和语料单独存放于[历史数据集发布页](https://github.com/pgsty/acdat/releases/tag/benchmark-data-2018)。
