---
title: "文档"
description: "这里收录 PGSTY 自主开发的 acdat、pgs3、opencc，并提供 PGSTY 接手维护的 vchord 和 mooncake 系列文档入口。"
weight: 10
type: "docs"
sidebar_root_for: "self"
no_list: true
cascade: {"type": "docs"}
icon: fa-solid fa-book-open
---

## 第一方扩展 {#extensions}

{{< cards >}}
{{< card title="acdat" link="/zh/docs/acdat/" icon="fa-solid fa-diagram-project" badge="v0.1.1" >}}
将字面规则一次性编译为自动机，单趟扫描完成文本与二进制数据的匹配和替换。
{{< /card >}}
{{< card title="pgs3" link="/zh/docs/pgs3/" icon="fa-solid fa-box-archive" badge="v0.1.2" >}}
让 PostgreSQL 直接提供带版本控制的 S3 对象存储接口，支持 SQL 事务、桶分叉与 RLS 隔离。
{{< /card >}}
{{< card title="opencc" link="/zh/docs/opencc/" icon="fa-solid fa-language" badge="v0.1.0" >}}
使用内置 OpenCC 词典在库内完成中文简繁转换、两岸三地词汇本地化与歧义排查。
{{< /card >}}
{{< /cards >}}

## 扩展系列 {#suites}

{{< cards >}}
{{< card title="vchord" link="https://vchord.pgsty.com/zh/docs/vchord/" icon="fa-solid fa-arrow-up-right-from-square" >}}
为 pgvector 的向量类型建立近似最近邻索引。
{{< /card >}}
{{< card title="vchord_bm25" link="https://vchord.pgsty.com/zh/docs/bm25/" icon="fa-solid fa-arrow-up-right-from-square" >}}
按 BM25 相关性对全文检索结果排序。
{{< /card >}}
{{< card title="pg_tokenizer" link="https://vchord.pgsty.com/zh/docs/tokenizer/" icon="fa-solid fa-arrow-up-right-from-square" >}}
在数据库内完成多语言分词。
{{< /card >}}
{{< card title="pg_mooncake" link="https://mooncake.pgsty.com/zh/docs/intro/" icon="fa-solid fa-arrow-up-right-from-square" >}}
为 PostgreSQL 行存表维护可查询的 Iceberg 镜像。
{{< /card >}}
{{< card title="moonlink" link="https://mooncake.pgsty.com/zh/docs/intro/moonlink/" icon="fa-solid fa-arrow-up-right-from-square" >}}
消费逻辑复制变更并维护 Iceberg 快照。
{{< /card >}}
{{< card title="duckdb_mooncake" link="https://mooncake.pgsty.com/zh/docs/intro/duckdb-mooncake/" icon="fa-solid fa-arrow-up-right-from-square" >}}
在 DuckDB 中合并读取 Parquet 与尚未落盘的变更。
{{< /card >}}
{{< /cards >}}
