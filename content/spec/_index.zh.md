---
title: "规格"
description: "按扩展查阅工程规格。规划中的扩展列出功能边界和验收条件，已发布的扩展提供对应版本的设计与实测记录。"
weight: 50
icon: "fa-solid fa-file-code"
type: "docs"
sidebar_root_for: "self"
no_list: true
cascade: {"type": "docs"}
---

## 设计草案 {#proposals}

2026 年 11 月 30 日的两份 PRD 拆为以下四个栏目，每栏都可以单独评审。PRD 里 JSON 一组的 pg_json 已撤销，原因记在[共同设计约定](/zh/spec/extension-design/#scope)。安装权限、兼容接口和跨版本升级遵循同一份[共同设计约定](/zh/spec/extension-design/)。

| 扩展规格 | 设计范围 | 留给其他项目的能力 |
| --- | --- | --- |
| [pg_compression](/zh/spec/pg_zlib/) | gzip、zlib、zstd、LZ4 帧的压解与校验，zstd 字典训练 | PostgreSQL 的 TOAST 与 WAL 压缩 |
| [pg_codec](/zh/spec/pg_base/) | 字节编解码、整数和 UUID 表示、Sqids、百分号编码 | 旧扩展提供的 base36、base62 等列类型 |
| [pg_hash](/zh/spec/pg_hash/) | 跨架构稳定的哈希、校验和，以及与外部系统对齐的分片计算 | 密码存储与摘要专用类型 |
| [pg_agg](/zh/spec/pg_agg/) | 第 0 环的按键取值、精确分位数、中位数和去重计数，支持滑动窗口 | HLL、t-digest 等带持久化类型的近似统计 |

## 已发布扩展 {#released}

以下规格注明适用版本，并链接到发布标签中的原始材料。

### [acdat](/zh/spec/acdat/) {#acdat}

- [Go 与 PostgreSQL 性能对照](/zh/spec/acdat/performance/)
- [基准测试记录](/zh/spec/acdat/benchmark/)

### [pgs3](/zh/spec/pgs3/) {#pgs3}

- [系统设计](/zh/spec/pgs3/design/)
- [架构决策记录](/zh/spec/pgs3/decisions/)
- [实现中的易错点](/zh/spec/pgs3/pitfalls/)
- [存储结构](/zh/spec/pgs3/schema/)
- [S3 API 与 SQL 语义映射](/zh/spec/pgs3/api-sql-mapping/)
- [发布验收记录](/zh/spec/pgs3/acceptance/)
- [性能测试结果](/zh/spec/pgs3/perf/)

### [opencc](/zh/spec/opencc/) {#opencc}

- [opencc 规格（架构、算法与首版实测）](/zh/spec/opencc/)
