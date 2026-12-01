---
title: "扫描业务表"
description: "先筛出候选业务行，再用同一个字典扫描。需要回查命中依据时，保存规则 ID、字典版本和构建 ID。"
weight: 40
---

先筛出候选业务行，再用同一个字典扫描。需要回查命中依据时，保存规则 ID、字典版本和构建 ID。

## 筛选并展开命中 {#scan}

```sql
CREATE TEMP TABLE ext_documents(id bigint, body text);
INSERT INTO ext_documents VALUES (1,'cat in catalog'),(2,'bird');
CREATE TEMP TABLE ext_scan_machine AS SELECT acdat.compile(ARRAY['cat','catalog']) AS machine;
SELECT id FROM ext_documents WHERE acdat.contains(body,(SELECT machine FROM ext_scan_machine));
SELECT d.id,h.pattern_id,h.start_byte
FROM ext_documents d CROSS JOIN LATERAL acdat.matches(d.body,(SELECT machine FROM ext_scan_machine)) h
ORDER BY d.id,h.start_byte,h.pattern_id;
```

## 关联与落表 {#persist}

用 `pattern_id` 关联业务规则表取标签。反复按规则找文档时，可把每处命中连同文档、位置和字典构建落表，再给规则 ID 建索引。文档或字典变更后更新派生结果。并行扫描时留意执行计划是否重复读取字典。

[并行计划与性能](/zh/docs/acdat/operations/#performance)
