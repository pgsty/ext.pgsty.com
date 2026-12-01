---
title: "编译与发布字典"
description: "需要审计或回滚时，把规则和稳定 ID 保存在业务表中。规则集确定后编译一次，再选择自行保存或发布到托管目录。"
weight: 10
---

需要审计或回滚时，把规则和稳定 ID 保存在业务表中。规则集确定后编译一次，再选择自行保存或发布到托管目录。

## 从数组或行编译 {#build}

```sql
CREATE TEMP TABLE ext_rules(id bigint PRIMARY KEY, pattern text, replacement text, priority integer);
INSERT INTO ext_rules VALUES (10,'cat','dog',0),(20,'catalog','index',0);
SELECT acdat.contains('catalog', acdat.compile(pattern,id,replacement,priority))
FROM ext_rules;
```

并行数组须一维且等长。模式不能为空，显式 ID 不能重复或为 NULL，同一字面值可对应多个 ID。优先级缺省为零。带类型的空数组生成空字典，NULL 模式数组或没有输入行的聚合得到 NULL。可按字典分组编译；ID 固定时，源指纹与扫描行序无关。

## 发布、切换与回滚 {#publish}

```sql
CREATE TEMP TABLE ext_builds(version bigint, id bytea);
INSERT INTO ext_builds SELECT 1, acdat.publish('site_demo',1,acdat.compile(pattern,id,replacement,priority))
FROM ext_rules;
SELECT acdat.activate('site_demo',id) FROM ext_builds WHERE version=1;
INSERT INTO ext_rules VALUES (30,'bird','finch',0);
INSERT INTO ext_builds SELECT 2, acdat.publish('site_demo',2,acdat.compile(pattern,id,replacement,priority))
FROM ext_rules;
SELECT acdat.activate('site_demo',id) FROM ext_builds WHERE version=2;
SELECT version, acdat.contains('bird',machine) FROM acdat.active_machine WHERE name='site_demo';
SELECT acdat.activate('site_demo',id) FROM ext_builds WHERE version=1;
SELECT acdat.retire_build('site_demo',id) FROM ext_builds WHERE version=2;
```

发布会登记语义版本，并返回该字典的构建 ID，请保存返回值。激活操作移动指针，读者按事务快照看见相应版本。回滚时重新激活之前处于 ready 状态的构建；流量切走后才可退役。保存源规则及来源信息，恢复时可能要重编历史版本。

## 参考 {#reference}

函数签名与默认值见[SQL 参考](/zh/docs/acdat/reference/#build).
