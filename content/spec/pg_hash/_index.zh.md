---
title: "pg_hash 工程规格"
linkTitle: "pg_hash"
description: "按固定的输入字节、算法与返回布局计算指纹、CRC、认证码和分桶值。"
weight: 60
icon: fa-solid fa-fingerprint
no_list: true
draft: true
spec_status: maintained
menus:
  main:
    identifier: spec-pg-hash
    parent: spec
    weight: 60
    params:
      icon: fa-solid fa-fingerprint
---

## 当前合同与验收 {#current}

本地开发版 `0.1.0`，安装名为 `pg_hash`，固定模式为 `hash`。25 个名称、57 个签名，含重算旧 hashlib 结果的接口，对应 19 条签名改写。

[算法、位序与兼容合同](design/) · [共同设计约定](/zh/spec/extension-design/) · [用户手册](/zh/docs/pg_hash/)

复核固定向量、112 个 CRC 模型、对照两个旧实现的 29 条改写及持久化值。0.1.0 发版前的复验覆盖原生 arm64 和 x86_64，两台宿主机分别记录了短输入、长输入与行外存储的 CRC 成本。当前安装 SQL 见 `pg_hash/sql/pg_hash--0.1.0.sql`。按版本的实测、例外及原始证据位置见实现仓库的 `pg_hash/ACCEPTANCE.md`。完整独立审查任务保存在伴生站源码的 `prompts/review/pg_hash.md`。

## 设计沿革 {#history}

[已关闭的原始设计与上游调查](/zh/spec/archive/pg_hash/)保留候选方案。立项时的范围、开发任务和验收快照均保存在站点提交 `323beee`。

<details>
<summary>按原有章节定位早期稿</summary>

- <span id="scope"></span>[范围与优先级](/zh/spec/archive/pg_hash/#scope)
- <span id="sql-api"></span>[SQL 入口](/zh/spec/archive/pg_hash/#sql-api)
- <span id="byte-contract"></span>[输入、位模式与种子](/zh/spec/archive/pg_hash/#byte-contract)
- <span id="algorithms"></span>[算法与变体](/zh/spec/archive/pg_hash/#algorithms)
- <span id="checksums"></span>[PostgreSQL 校验和](/zh/spec/archive/pg_hash/#checksums)
- <span id="routing"></span>[分片函数与外部基准](/zh/spec/archive/pg_hash/#routing)
- <span id="fingerprints"></span>[行指纹与表指纹](/zh/spec/archive/pg_hash/#fingerprints)
- <span id="acceptance"></span>[实现风险与验收](/zh/spec/archive/pg_hash/#acceptance)
- <span id="open-questions"></span>[未决项与判定依据](/zh/spec/archive/pg_hash/#open-questions)

</details>
