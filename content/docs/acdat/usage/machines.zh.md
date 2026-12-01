---
title: "检查与传输字典"
description: "发布或跨库传输前，可核查规则身份、编译信息和载荷完整性。不同用途对应不同指纹。"
weight: 50
---

发布或跨库传输前，可核查规则身份、编译信息和载荷完整性。不同用途对应不同指纹。

## 查看构建 {#inspect}

```sql
WITH d AS (SELECT acdat.compile(ARRAY['猫','cat']) AS m)
SELECT acdat.info(m)->>'engine' AS engine,encode(acdat.source_fingerprint(m),'hex') AS rules,
       encode(acdat.build_fingerprint(m),'hex') AS build,encode(acdat.artifact_checksum(m),'hex') AS payload
FROM d;
```

`info` 显示格式、编译器、输入类型和编码，以及模式、状态、槽位数量、最长模式和编译大小。源指纹涵盖规范化后的规则集，构建指纹还区分编译器、引擎与格式。

## 传输与校验 {#transport}

```sql
WITH blob AS (SELECT acdat.export(acdat.compile(ARRAY['cat'])) AS bytes)
SELECT acdat.validate(bytes), acdat.contains('cat',acdat.import(bytes)) FROM blob;
```

完整保存 bytea 载荷。检验失败返回假，直接导入损坏数据会报错。文本字典应在兼容且相同的编码之间传输，二进制字典不依赖数据库文本编码。

函数签名与默认值见[SQL 参考](/zh/docs/acdat/reference/#inspection).
