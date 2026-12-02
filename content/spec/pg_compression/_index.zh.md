---
title: "pg_compression 工程规格"
linkTitle: "pg_compression"
description: "读写 gzip、zlib、zstd 与 LZ4 标准帧。接口合同还规定了多成员校验、字典身份和每次调用的资源限额。"
weight: 40
icon: fa-solid fa-file-zipper
no_list: true
draft: true
spec_status: maintained
menus:
  main:
    identifier: spec-pg-compression
    parent: spec
    weight: 40
    params:
      icon: fa-solid fa-file-zipper
---

## 当前合同与验收 {#current}

本地开发版 `0.1.0`，安装名为 `pg_compression`，固定模式为 `compression`。7 个名称、8 个签名，包括字典训练聚合的两个重载。

[接口、格式与资源合同](design/) · [共同设计约定](/zh/spec/extension-design/) · [用户手册](/zh/docs/pg_compression/)

复核四种格式的标准工具互读、字典互操作、两个预算的边界和旧 gzip、zstd 数据迁移。当前安装 SQL 见 `pg_compression/sql/pg_compression--0.1.0.sql`。按版本的实测、例外及原始证据位置见实现仓库的 `pg_compression/ACCEPTANCE.md`。完整独立审查任务保存在伴生站源码的 `prompts/review/pg_compression.md`。

## 设计沿革 {#history}

[已关闭的原始设计与上游调查](/zh/spec/archive/pg_zlib/)保留候选方案。立项时的范围、开发任务和验收快照均保存在站点提交 `323beee`。
