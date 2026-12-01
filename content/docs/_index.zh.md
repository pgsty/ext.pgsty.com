---
title: "扩展文档"
description: "这里收录 PGSTY 自主开发的 acdat、pgs3、pg_opencc，并提供 PGSTY 接手维护的 Vchord 和 Mooncake 系列文档入口。"
weight: 10
type: "docs"
sidebar_root_for: "self"
no_list: true
cascade: {"type": "docs"}
---

这里收录 PGSTY 自主开发的 acdat、pgs3、pg_opencc，并提供 PGSTY 接手维护的 Vchord 和 Mooncake 系列文档入口。

## 第一方扩展 {#extensions}

{{< cards >}}
{{< card title="acdat" link="/zh/docs/acdat/" icon="fa-solid fa-code-branch" badge="v0.1.1" >}}
将一组字面规则编译为字典，在文本或二进制数据中匹配、替换。
{{< /card >}}
{{< card title="pgs3" link="/zh/docs/pgs3/" icon="fa-solid fa-box-archive" badge="v0.1.2" >}}
通过签名 HTTP 接口读写对象，在 PostgreSQL 中保存版本与载荷。
{{< /card >}}
{{< card title="pg_opencc (opencc)" link="/zh/docs/opencc/" icon="fa-solid fa-language" badge="v0.1.0" >}}
使用内置 OpenCC 词典转换简繁字形、地区用字与词汇。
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

## 关于这些项目 {#about}

查看[维护政策、许可证与致谢](/zh/docs/about/)。
