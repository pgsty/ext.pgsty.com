---
title: "pg_codec 工程规格"
linkTitle: "pg_codec"
description: "八类能力覆盖字节格式、可逆数值与标识符、Sqids 及百分号编码。严格输入按同一配置重编码后的字节判定。"
weight: 50
icon: fa-solid fa-code
no_list: true
draft: true
spec_status: maintained
menus:
  main:
    identifier: spec-pg-codec
    parent: spec
    weight: 50
    params:
      icon: fa-solid fa-code
---

## 当前合同与验收 {#current}

本地开发版 `0.1.0`，安装名为 `pg_codec`，固定模式为 `codec`。11 个名称、11 个标量签名。

[接口、规范编码与迁移合同](design/) · [共同设计约定](/zh/spec/extension-design/) · [用户手册](/zh/docs/pg_codec/)

复核固定编码向量、三种数据库编码、非确定性 ICU 业务列，以及已有类型和 Hashids 链接的迁移边界。当前安装 SQL 见 `pg_codec/sql/pg_codec--0.1.0.sql`。按版本的实测、例外及原始证据位置见实现仓库的 `pg_codec/ACCEPTANCE.md`。完整独立审查任务保存在伴生站源码的 `prompts/review/pg_codec.md`。

## 设计沿革 {#history}

[已关闭的原始设计与上游调查](/zh/spec/archive/pg_base/)保留候选方案。立项时的范围、开发任务和验收快照均保存在站点提交 `323beee`。
