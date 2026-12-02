---
title: "pg_agg 工程规格"
linkTitle: "pg_agg"
description: "第 0 至 5 环均通过本地开发验收。覆盖分组、滑动窗口、向量与单数组统计，保留各环升级路径。"
weight: 70
icon: fa-solid fa-calculator
no_list: true
draft: true
spec_status: maintained
menus:
  main:
    identifier: spec-pg-agg
    parent: spec
    weight: 70
    params:
      icon: fa-solid fa-calculator
---

## 当前合同与验收 {#current}

本地开发版 `0.6.0`，安装名为 `pg_agg`，固定模式为 `agg`。60 个名称、83 个签名，含 51 个普通聚合重载与 32 个数组标量重载。

[函数与数值合同](api/) · [架构、资源与性能验收](architecture/) · [共同设计约定](/zh/spec/extension-design/) · [用户手册](/zh/docs/pg_agg/)

第 0 环的三个窗口场景仍须各自达到 2 倍。验收记录覆盖累计目录、五步扩展升级、并行计划和 M1、M3 的配对计时。当前安装 SQL 见 `pg_agg/sql/pg_agg--0.6.0.sql`。按版本的实测、例外及原始证据位置见实现仓库的 `pg_agg/ACCEPTANCE.md`。完整独立审查任务保存在伴生站源码的 `prompts/review/pg_agg.md`。

## 设计沿革 {#history}

[已关闭的原始设计与上游调查](/zh/spec/archive/pg_agg/)保留候选方案。立项时的范围、开发任务和验收快照均保存在站点提交 `323beee`。

<details>
<summary>按原有章节定位早期稿</summary>

- <span id="scope"></span>[范围与优先级](/zh/spec/archive/pg_agg/#scope)
- <span id="first-last"></span>[首值、末值与同值行](/zh/spec/archive/pg_agg/#first-last)
- <span id="exact"></span>[精确分位、去重与中位数](/zh/spec/archive/pg_agg/#exact)
- <span id="windows"></span>[窗口与滑动帧](/zh/spec/archive/pg_agg/#windows)
- <span id="additions"></span>[新增统计量](/zh/spec/archive/pg_agg/#additions)
- <span id="xirr"></span>[XIRR 与数值边界](/zh/spec/archive/pg_agg/#xirr)
- <span id="execution"></span>[部分聚合与状态内存](/zh/spec/archive/pg_agg/#execution)
- <span id="exclusions"></span>[排除项与许可](/zh/spec/archive/pg_agg/#exclusions)
- <span id="acceptance"></span>[发布验收](/zh/spec/archive/pg_agg/#acceptance)
- <span id="open-questions"></span>[发布前的取舍](/zh/spec/archive/pg_agg/#open-questions)

</details>
