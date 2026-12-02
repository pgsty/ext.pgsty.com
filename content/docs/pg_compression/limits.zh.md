---
title: "输出与内存限额"
description: "为解压后的明文与编解码器临时内存分别设限。处理多成员输入、并行查询或同时训练多组字典时，需要分别计算这两项开销。"
weight: 50
icon: fa-solid fa-gauge-high
draft: true
---

## 区分两项额度 {#settings}

| 设置 | 类型 | 默认 | 计量对象 |
| --- | --- | --- | --- |
| `compression.max_output_size` | 内存大小 | `256MB` | 一次解压或校验产生的累计明文字节，包含所有成员。校验丢弃的明文也计数。 |
| `compression.max_work_mem` | 内存大小 | `256MB` | 一次调用中的临时缓冲、编解码库工作区和字典，或一组训练样本及其训练工作区。 |
{.fields meta="type default"}

设置为零即额度为零。多组聚合、多个并行进程可以各持一份状态。解压返回的 `bytea` 还受 PostgreSQL 单值大小约束。在 psql 的新会话中先调用一次 `compression.formats()` 加载模块，再用 `SHOW compression.max_output_size` 和 `SHOW compression.max_work_mem` 查看生效值。

## 只在当前事务内调整 {#transaction}

```sql
BEGIN;
SET LOCAL compression.max_output_size = '8MB';
SET LOCAL compression.max_work_mem = '32MB';
SELECT compression.is_valid(compression.compress('batch'::bytea, 'gzip'), 'gzip');
COMMIT;
```

超级用户或获得相应参数 `SET` 权限的角色可以调整额度。超限时先看错误指出了哪项额度，再缩小单次输入或训练样本，或只为这项作业调高对应限额。
