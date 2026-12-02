---
title: "旧编码与已有标识符迁移"
description: "替换旧 Base58、base36、base62 或 URL 编码调用时，同时核对结果的字节与类型。对于已经发出的 Hashids 链接，还需保留原来的解码路径。"
weight: 70
icon: fa-solid fa-arrows-rotate
draft: true
---

## 对照已有列的值 {#values}

| 旧扩展 | 可迁移的用法与边界 |
| --- | --- |
| `pg_base58` | Bitcoin 字母表对应 `codec.encode` 和 `codec.decode` 的 `base58` 格式，前导零字节会保留。两套接口对坏串报出的错误不同。 |
| `base36` | 整数显示与读取可改为 `codec.int_encode(n, 36)` 和 `codec.int_decode(s, 36)`。原 base36、bigbase36 列、类型转换和索引仍依赖旧类型。 |
| `base62` | 非负数显示可改用 `codec.int_encode(n, 62)`。原 `bigbase62_encode` 对负数及 NULL 的处理与新入口不同。 |
| `url_encode` | UTF-8 字段可用 `component`。旧的整 URI 编码和 %uXXXX 写法要单独处理。裸加号表示空格时显式选择 `form`。 |

```sql
SELECT codec.encode(decode('0001', 'hex'), 'base58') AS old_base58,
       codec.int_encode(-62, 62) AS signed_base62,
       codec.percent_encode('a/b?c', 'component') AS one_url_field;
```

```text
12 | -10 | a%2Fb%3Fc
```

## 让已发出的 Hashids 链接继续有效 {#links}

旧 Hashids 部署可能设置了盐、字母表和最短长度。保留原解码器和配置，或先保存旧码到数字 ID 的映射。新发的 Sqids 可使用独立的 URL 路径或版本。仓库迁移样本中，同一个数字 1000 的旧 Hashids 是 gN3，默认 Sqids 是 pnd。

```sql
SELECT codec.sqids_encode(ARRAY[1000]::bigint[]) AS new_code,
       codec.sqids_decode('pnd') AS ids;
```

```text
pnd | {1000}
```

改动持久化表达式前，应用旧列样本做对照，至少包括 NULL、空值、前导零和已公开的链接。扩展仓库的 `test/legacy_sql.sh` 收录了这五个旧扩展的对照样本和备份恢复验证。[Sqids 配置与用法](../sqids/)
