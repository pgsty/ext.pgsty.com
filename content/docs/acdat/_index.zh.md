---
title: "acdat"
linkTitle: "acdat"
description: "将成百上千乃至十万条字面规则一次性编译成双数组 Trie 上的 Aho–Corasick 自动机，在 PostgreSQL 中单趟扫描完成文本或二进制数据的匹配、坐标提取与批量替换。"
weight: 10
icon: fa-solid fa-diagram-project
sidebar_root_for: self
---

在数据库里用 `LIKE ANY`、正则交替（`a|b|c`）或反复嵌套 `replace()` 去比对上千条关键词时，规则一多查询就会线性变慢。`acdat` 把整份词典一次性编译成紧凑的自动机值（`acdat.machine`），扫描每条数据时**一趟即可同时检测所有规则**。

## 为什么使用 acdat {#why}

- **扫描耗时与规则数几乎无关**：无论词典有 20 条还是 10 万条规则，扫描时间主要取决于输入长度，不随规则规模线性退化。
- **同时支持文本与二进制**：既支持 `text`（返回 1 起算的字节偏移和 Unicode 字符偏移），也支持包含 `\x00` 的任意 `bytea` 载荷。
- **单趟确定性替换**：`acdat.replace()` 按明确策略（最长优先或优先级优先）处理重叠命中，且绝不会对替换后的输出做二次重扫。
- **原子词典发布与回滚**：内置托管目录支持版本化发布、基于 MVCC 的无锁原子切流和秒级回滚。

## 什么时候适合用 acdat {#choose}

| 场景 | 推荐方案 | 原因 |
| --- | --- | --- |
| 在 PostgreSQL 内用大词表做敏感词审核、脱敏、日志 IOC 特征提取或商品打标 | `acdat` | 单趟扫描，自带业务规则 ID、优先级与确定性替换 |
| 需要词干提取、分词或相关性排序的自然语言检索 | PostgreSQL 全文检索 / `vchord_bm25` | `acdat` 做精确字面字节匹配，不做语言学分词 |
| 模式含通配符、量词或复杂结构（如 `\d{4}-\d{2}`） | 正则表达式（`~` / `regexp_replace`） | `acdat` 只处理固定字面模式 |
| 从海量表中用少量关键词筛选极少候选行 | `pg_trgm` 索引（或先索引起滤再交 `acdat`） | 先用常规索引缩小候选集，再对候选行做多规则扫描 |

## 工作原理 {#mechanism}

```mermaid
flowchart LR
    R["业务规则表 (pattern, id, replacement, priority)"] -->|acdat.compile| M["acdat.machine (双数组 Trie 自动机)"]
    M -->|acdat.publish + activate| CAT["acdat.active_machine (MVCC 活跃指针)"]
    CAT -->|acdat.contains| B["boolean（快速筛选）"]
    CAT -->|acdat.matches| H["SETOF acdat.hit（规则 ID 与位置）"]
    CAT -->|acdat.replace| T["text / bytea（单趟改写）"]
```

1. **业务表保管源规则**：由你的应用表维护模式文本、稳定的 `pattern_id`、替换串、优先级和分类标签等业务属性。
2. **编译一次，反复复用**：`acdat.compile()` 将数组或表行编译为不可变的 `acdat.machine`。实测 1,114 条真实规则编译仅需约 1.2 ms，单后端常驻缓存仅约 227 KiB。
3. **保存或原子发布**：既可以把 `acdat.machine` 存进自己的表，也可以用 `acdat.publish()` + `acdat.activate()` 纳入内置目录做版本发布与回滚。
4. **单趟扫描处理数据**：按需调用 `acdat.contains()` 筛选命中行、`acdat.matches()` 提取位置与规则 ID，或 `acdat.replace()` 一步完成脱敏改写。
{.steps}
