---
title: "压缩帧与级别"
description: "写出标准格式的压缩帧，按顺序读回一个或多个成员。先确定对端需要的封装，再查看本机压缩库支持的级别。"
weight: 20
icon: fa-solid fa-file-zipper
draft: true
---

## 查询可用级别 {#levels}

```sql
SELECT format, library, default_level, max_level, supports_dict
FROM compression.formats()
ORDER BY format COLLATE "C";
```

```text
gzip | zlib | 6 | 9 | f
lz4 | lz4 | 0 | 12 | f
zlib | zlib | 6 | 9 | f
zstd | zstd | 3 | 19 | t
```

记录编码环境时，再查 `version` 和 `min_level`。gzip 与 zlib 的级别为 0–9，LZ4 为 0–12。Zstandard 支持负数快速级别，下限由链接库决定，上限为 19，传 0 会采用级别 3。格式名须按表中小写拼写。原始 DEFLATE 流没有 `zlib` 入口需要的封装头。

## 读取连续成员 {#members}

```sql
WITH parts AS (
  SELECT compression.compress('north/'::bytea, 'gzip', level => 1) AS a,
         compression.compress('south'::bytea, 'gzip', level => 9) AS b
)
SELECT convert_from(compression.decompress(a || b, 'gzip'), 'UTF8') AS route
FROM parts;
```

```text
north/south
```

一个输入可以顺次包含多个同格式的完整成员。Zstandard 与 LZ4 还接受两者共用的可跳过帧。遇到截断、混入异种格式或尾随垃圾，整次解压报错。把空明文压缩后所得的帧可以读回。直接传零字节输入则没有可读的帧。

压缩库升级后，相同明文可能产生不同的压缩字节。用普通 `bytea` 列保存帧，按原始内容判等。调用方本来就要读明文时，直接解压即可。先校验再解压会把数据解码两遍。

## 按读取方式决定压缩粒度 {#storage}

按主键取单条记录时，每行存一个帧，给键建索引。通常整份读取的归档可以压成一个帧，编码器可以利用不同行间的重复内容。从这个帧中抽取一条记录也要解开整份明文。

字段相似的短记录可以试逐行 zstd 级别 3 加共享字典。用部分记录训练，在留出的记录上计算压缩比。核算落盘空间时计入字典表和索引，再按业务的访问方式测读写耗时。[字典如何保留](/zh/docs/pg_compression/dictionaries/#keep) · [固定语料实测](/zh/spec/pg_compression/design/#measurements)

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `compression.compress(data bytea, format text, level integer DEFAULT NULL, dict bytea DEFAULT NULL)` | `bytea` | <span id="compress"></span>按给定格式写出单帧，省略级别或传 NULL 时采用该格式的默认值。 |
| `compression.decompress(data bytea, format text, dict bytea DEFAULT NULL)` | `bytea` | <span id="decompress"></span>消费整个输入，按成员顺序拼接明文。 |
| `compression.formats()` | `TABLE(format text, library text, version text, min_level integer, max_level integer, default_level integer, supports_dict boolean)` | <span id="formats"></span>每种格式一行，给出实际链接的库版本、级别范围和字典支持情况。 |
{.fields meta="type"}
