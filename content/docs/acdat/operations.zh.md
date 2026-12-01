---
title: "运维与排错"
description: "将字典发布权限与日常扫描权限分开。大字典上线前保存源规则，并用真实候选行检查执行计划。"
weight: 30
---

将字典发布权限与日常扫描权限分开。大字典上线前保存源规则，并用真实候选行检查执行计划。

## 权限 {#privileges}

超级用户安装扩展。普通角色可使用模式并调用扫描函数；读取当前托管字典还需 `acdat.active_machine` 的 SELECT 权限。发布、激活和退役以调用者权限执行，需要同时授予控制函数和底层目录表权限。

```sql
CREATE ROLE ext_dict_admin;
GRANT SELECT,INSERT,UPDATE,DELETE ON acdat.dictionary,acdat.dictionary_version,
    acdat.dictionary_build,acdat.dictionary_build_data,acdat.active_dictionary TO ext_dict_admin;
GRANT EXECUTE ON FUNCTION acdat.publish(text,bigint,acdat.machine,jsonb),
    acdat.activate(text,bytea),acdat.retire_build(text,bytea) TO ext_dict_admin;
```

## 备份、恢复与复制 {#recovery}

逻辑备份包含字典、版本、构建元数据、激活指针及当前载荷。历史载荷需用另行备份的源规则重编。物理备份、PITR 和物理复制可保留全部已记 WAL 的载荷；恢复主机需装好兼容的库。逻辑订阅端先安装扩展，在同一事务交付元数据、载荷与指针，或在各节点重建。

## 容量与执行计划 {#performance}

把编译移出行循环。先用已有索引缩小范围，存在性判断优先用 contains，并限制高重叠输入的结果数。每个并行 worker 可能各自持有机器、缓存和结果。查看 EXPLAIN (ANALYZE, BUFFERS) 中字典节点的 loops，必要时用不相关标量子查询生成 InitPlan。编译峰值与稳态扫描分别用实际规则测量。

批量过滤优先采用 contains；需返回大量命中明细时用游标分批提取，避免在客户端一次缓存全部结果。延迟敏感的逐条扫描应区分冷缓存和热缓存。

[性能报告](/spec/acdat/performance/) · [基准记录](/spec/acdat/benchmark/)

## 定位错误 {#errors}

| 原文 | 处理 |
| --- | --- |
| `acdat compile failed: pattern ID 1 is duplicated` | 分配唯一 ID。 |
| `acdat scan failed: match count exceeds limit 2` | 减少重叠或在测量后调整上限。 |
| `acdat pattern ID 1 has no replacement` | 为该规则指定替换值。 |
| `cannot retire the active acdat build` | 先激活另一份可用构建。 |
| `acdat machine input kind does not match function input` | 保持机器与输入的类型一致。 |

空数组要显式声明类型。空集聚合返回 NULL。读不到当前字典时核对名称、ready 状态与载荷；权限报错时同时检查函数和表授权。

## 卸载 {#uninstall}

> [!WARNING]
> 删除扩展会移除托管数据，使用 CASCADE 还可能删除依赖它的业务对象。卸载前备份源规则、核对依赖并验证恢复。
