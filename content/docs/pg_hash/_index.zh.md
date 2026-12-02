---
title: "pg_hash"
description: "在 SQL 中计算稳定指纹、校验和、消息认证码和桶号。先确定对端使用的算法和输入字节，再将结果用于持久化或路由。"
weight: 70
icon: fa-solid fa-fingerprint
draft: true
linkTitle: pg_hash
sidebar_root_for: self
no_list: true
menus:
  main:
    identifier: docs-pg-hash
    parent: docs
    weight: 70
    params:
      icon: fa-solid fa-fingerprint
---

## 先确定结果的用途 {#choose}

去重时可以先用指纹缩小候选，再比较原文。协议校验应采用协议指定的 CRC 参数。需要用共享密钥认证消息时，选 HMAC。路由可以先取得固定的 64 位指纹，再用跳跃一致性哈希算桶号。

```sql
WITH payload AS (SELECT convert_to('123456789', 'UTF8') AS b)
SELECT hash.crc(b, 'CRC-32/ISO-HDLC') AS crc32,
       hash.crc(b, 'CRC-32/ISCSI') AS crc32c
FROM payload;
```

```text
3421780262 | 3808858755
```

[快速开始](getting-started/) 说明如何安装以及如何区分字节和文本输入。需要长期复算时，把算法变体、种子或密钥约定、序列化方式写入协议。迁移既有路由值见[旧版 hashlib 兼容](legacy/)。

## 按用途查函数 {#lookup}

| 任务 | 函数 |
| --- | --- |
| [计算指定种子的 xxHash 指纹](xxhash/) | [`xxh32`](xxhash/#xxh32), [`xxh64`](xxhash/#xxh64), [`xxh3_64`](xxhash/#xxh3_64), [`xxh3_128`](xxhash/#xxh3_128) |
| [匹配 MurmurHash2 或 MurmurHash3 的具体变体](murmur/) | [`murmur2_32`](murmur/#murmur2_32), [`murmur2_64a`](murmur/#murmur2_64a), [`murmur3_x86_32`](murmur/#murmur3_x86_32), [`murmur3_x64_128`](murmur/#murmur3_x64_128) |
| [复算 FNV 或 FarmHash 固定指纹](fingerprints/) | [`fnv1_32`](fingerprints/#fnv1_32), [`fnv1a_32`](fingerprints/#fnv1a_32), [`fnv1_64`](fingerprints/#fnv1_64), [`fnv1a_64`](fingerprints/#fnv1a_64), [`farm_fingerprint64`](fingerprints/#farm_fingerprint64) |
| [校验 CRC、Adler-32 或查询模型参数](checksums/) | [`crc`](checksums/#crc), [`crc_algorithms`](checksums/#crc_algorithms), [`adler32`](checksums/#adler32) |
| [计算消息认证码、已有摘要或带密钥的 SipHash](authentication/) | [`hmac`](authentication/#hmac), [`sha1`](authentication/#sha1), [`siphash24`](authentication/#siphash24) |
| [把稳定键映射到分片桶号](routing/) | [`jump_consistent`](routing/#jump_consistent) |
| [重算历史 hashlib 路由值和二进制结果](legacy/) | [`legacy_hash32`](legacy/#legacy_hash32), [`legacy_hash64`](legacy/#legacy_hash64), [`legacy_hash128`](legacy/#legacy_hash128), [`legacy_int32`](legacy/#legacy_int32), [`legacy_int64`](legacy/#legacy_int64) |

## 源码版本 {#source}

本手册对应 0.1.0 源码 `e13b0d9`。函数签名见扩展仓库的 `sql/pg_hash--0.1.0.sql`，PostgreSQL 15–19 的验收记录见同仓库的 `ACCEPTANCE.md`。[中文工程规格](/zh/spec/pg_hash/)
