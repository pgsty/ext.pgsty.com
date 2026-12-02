---
title: "字节编解码"
description: "把任意 bytea 编码成对端需要的文本格式。协议要求唯一写法时，先约定填充、折行、分隔符或字母表，再用相同选项校验输入。"
weight: 20
icon: fa-solid fa-code
draft: true
---

## 按对端约定选择格式 {#formats}

| 格式 | 默认写法 | 可用修饰项 |
| --- | --- | --- |
| `hex` | 小写，连续输出 | `upper`, `sep`, `group_bytes` |
| `base64` | 标准字母表，末尾用 = 填充，每 76 列折行（LF） | `pad`, `wrap` |
| `base64url` | URL 字母表（- 及 _），无填充、无折行 | `pad`, `wrap` |
| `base32` | 大写 A–Z 和 2–7，有填充 | `pad`, `upper` |
| `base32hex` | 0–9 和大写 A–V，有填充 | `pad`, `upper` |
| `base58` | Bitcoin 字母表，每个前导零字节写成一个前导 1 | `alphabet` |
| `component`, `form` | 百分号转义，两者对空格的处理不同 | 见[百分号编码](../percent/) |

只传该格式接受的修饰项。Base64 两种格式可用 `wrap => 0` 关闭折行，正的行宽必须是 4 的倍数。完整的三字节组恰好填满一行时，即使输入到此结束，输出也会带上最后一个 LF。[RFC 4648](https://www.rfc-editor.org/rfc/rfc4648)

## 从左或从右对十六进制字节分组 {#hex}

```sql
WITH input AS (SELECT decode('010203', 'hex') AS b)
SELECT codec.encode(b, 'hex', sep => ':', group_bytes => 2) AS from_right,
       codec.encode(b, 'hex', sep => ':', group_bytes => -2) AS from_left
FROM input;
```

```text
01:0203 | 0102:03
```

分隔符选一个可打印、非空白且不属于十六进制数字的 ASCII 字符。设置分隔符后，`group_bytes` 默认为 1，取值不能为 0。读端传相同的分隔符和分组方向。省略分隔符时，普通模式接受混合大小写，以及完整字节之间或首尾的空格、制表符、回车和换行。

## 指定 Base32 或 Base58 的写法 {#alphabets}

```sql
SELECT codec.encode('f'::bytea, 'base32') AS b32,
       codec.encode('f'::bytea, 'base32hex', pad => false, upper => false) AS b32hex,
       codec.encode(decode('000001', 'hex'), 'base58') AS bitcoin;
```

```text
MY====== | co | 112
```

Base58 的 `alphabet` 可选 `bitcoin`、`flickr`、`ripple`，也可传入 58 个互不相同的可打印非空格 ASCII 字符。收发两端使用同一套字母表。空字节串编码为空文本。Base58 输入中的每个字符都须属于选定字母表。

Base58 适合短标识。对含大量非零字节的载荷，换基耗时随长度近似二次增长。传输大块字节且可自选协议时，Base64 更合适。

## 校验规范写法 {#strict}

```sql
SELECT codec.is_valid('my', 'base32') AS readable,
       codec.is_valid('my', 'base32', strict => true) AS canonical_default,
       codec.is_valid('my', 'base32', strict => true,
                      upper => false, pad => false) AS canonical_custom;
```

```text
t | f | t
```

普通模式下，Base32 与 Base64 忽略空格、制表符、回车和换行，填充可完整保留或全部省略。Base32 还接受混合大小写。严格模式用相同选项解码再编码，逐字节比对原串，末尾未用的填充位也会影响结果。格式名、选项、资源超限或取消导致的错误会从 `is_valid` 传给调用者。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `codec.encode(data bytea, format text, pad boolean DEFAULT NULL, wrap integer DEFAULT NULL, upper boolean DEFAULT NULL, sep text DEFAULT NULL, alphabet text DEFAULT NULL, group_bytes integer DEFAULT NULL)` | `text` | <span id="encode"></span>按格式与选项写出规范文本。 |
| `codec.decode(s text, format text, strict boolean DEFAULT false, pad boolean DEFAULT NULL, wrap integer DEFAULT NULL, upper boolean DEFAULT NULL, sep text DEFAULT NULL, alphabet text DEFAULT NULL, group_bytes integer DEFAULT NULL)` | `bytea` | <span id="decode"></span>读回原始字节。数据损坏或与严格模式所要求的写法不符时，抛出错误。 |
| `codec.is_valid(s text, format text, strict boolean DEFAULT false, pad boolean DEFAULT NULL, wrap integer DEFAULT NULL, upper boolean DEFAULT NULL, sep text DEFAULT NULL, alphabet text DEFAULT NULL, group_bytes integer DEFAULT NULL)` | `boolean` | <span id="is_valid"></span>判断相同设置的 decode 能否读入该串。格式名或选项错误仍会报错。 |
{.fields meta="type"}
