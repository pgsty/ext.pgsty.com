---
title: "运维手册"
linkTitle: "运维手册"
description: "配置扫描角色与词典管理员的最小权限分离，规划逻辑与物理备份策略，速查常见报错并安全卸载扩展。"
weight: 40
icon: fa-solid fa-screwdriver-wrench
---

吞吐实测、并行计划优化与多进程缓存预算请查阅[性能参考与调优](/zh/docs/acdat/performance/)。

## 1. 最小权限配置 {#privileges}

安装扩展需要超级用户权限。默认情况下，`PUBLIC` 仅拥有 `acdat` 模式的 `USAGE` 权与扫描/编译函数的 `EXECUTE` 权，而托管目录表及 `publish` / `activate` / `retire_build` 均已对 `PUBLIC` 撤销权限。

建议把只读扫描角色与词典管理员角色严格分离：

```sql
-- 只读扫描角色：仅查询当前生效的活跃自动机视图
CREATE ROLE app_scanner;
GRANT SELECT ON acdat.active_machine TO app_scanner;

-- 词典管理员角色：负责发布、切换与退役构建
-- （管理函数为 SECURITY INVOKER，须同时授予目录表权限与函数执行权）
CREATE ROLE dict_admin;
GRANT SELECT, INSERT, UPDATE, DELETE ON
    acdat.dictionary,
    acdat.dictionary_version,
    acdat.dictionary_build,
    acdat.dictionary_build_data,
    acdat.active_dictionary
TO dict_admin;

GRANT EXECUTE ON FUNCTION
    acdat.publish(text, bigint, acdat.machine, jsonb),
    acdat.activate(text, bytea),
    acdat.retire_build(text, bytea)
TO dict_admin;
```

## 2. 备份、恢复与复制 {#recovery}

- **逻辑备份（`pg_dump`）**：`acdat` 通过 `pg_extension_config_dump()` 自动导出全部词典、版本、构建元数据、活跃指针，以及**当前活跃构建**的载荷。非活跃的历史载荷不会被导出以控制备份体积，因此务必同步备份应用源规则表，按需随时重编译。
- **物理备份与 PITR**：自动包含全部已记录的活跃与历史构建载荷。恢复主机在启动 PostgreSQL 前须预先安装兼容版本的 `acdat` 动态库。
- **逻辑复制**：先在订阅端安装 `acdat` 扩展，随后在单个事务内同步元数据、载荷与激活状态，或在订阅端基于复制的源规则表独立重新编译。

## 3. 常见报错速查 {#errors}

| 错误信息 | 原因与处理方式 |
| --- | --- |
| `acdat compile failed: pattern ID 1 is duplicated` | 同一个词典内出现重复 `pattern_id`，请去重或分配唯一 ID。 |
| `acdat scan failed: match count exceeds limit 2` | 重叠消歧**之前**的原始候选命中数超过 `max_matches`（或 `max_replacements`）。精简高重叠规则或按需调高上限。 |
| `acdat pattern ID 1 has no replacement` | `acdat.replace()` 选中了替换值为 `NULL` 的规则。请补齐字面替换值（需删除则设为 `''`）。 |
| `cannot retire the active acdat build` | 不能直接退役正在生效的构建，请先用 `acdat.activate()` 切换到其他 `ready` 构建。 |
| `acdat machine input kind does not match function input` | 把 `text` 自动机传给了 `bytea` 函数（或相反），保持输入类型与自动机类型一致。 |
| `acdat build is absent, retired, or has no artifact payload` | 目标构建不存在、已退役或缺少载荷，请先发布或重编译后再激活。 |

此外，传入空数组须显式强转类型（`ARRAY[]::text[]`），空行聚合返回 `NULL`；遇到权限报错请同时检查管理函数及其操作的目录表授权。

## 4. 卸载 {#uninstall}

> [!WARNING]
> 执行 `DROP EXTENSION acdat` 会清除全部托管目录表与已编译自动机；追加 `CASCADE` 还会连带删除依赖它的业务表、视图或函数。卸载前务必备份源规则表并核查对象依赖。
