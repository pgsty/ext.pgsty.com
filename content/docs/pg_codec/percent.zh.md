---
title: "URL 组件与表单字段"
description: "对单个 URL 组件或表单字段做百分号转义。需要在线上传输 UTF-8 文本时用文本函数，含零字节或任意二进制内容时用字节入口。"
weight: 60
icon: fa-solid fa-percent
draft: true
---

## 处理输入中的空格和加号 {#spaces}

```sql
SELECT codec.percent_encode(' +~*', 'component') AS component,
       codec.percent_encode(' +~*', 'form') AS form_field,
       codec.percent_decode('a+b%2Bc', 'form') AS decoded;
```

```text
%20%2B~%2A | +%2B%7E* | a b+c
```

两种格式均保留字母、数字、连字符、点和下划线。`component` 还保留波浪线，并把空格写成 %20。`form` 保留星号，把空格写成 +。字面加号在两者中均写作 %2B。先逐字段转义，再拼接 URL 分隔符。读入时仅表单模式把裸加号解释为空格，小写十六进制转义也可读取。

## 选择文本或二进制结果 {#bytes}

```sql
SELECT codec.percent_encode('é', 'component') AS utf8_wire,
       codec.percent_decode('%C3%A9', 'component') AS decoded_text,
       encode(codec.decode('%00%ff', 'component'), 'hex') AS raw_hex;
```

```text
%C3%A9 | é | 00ff
```

文本解码要求输入能还原为合法 UTF-8，字符也须能存入目标数据库编码。NUL、非法 UTF-8 或目标编码无法表示的字符均报错。每个百分号转义必须跟两个十六进制数字。二进制字段用同名格式调用[字节编码与解码函数](../bytes/#functions)。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `codec.percent_encode(s text, format text)` | `text` | <span id="percent_encode"></span>先把数据库文本转为 UTF-8，再把需要转义的字节写成大写十六进制。 |
| `codec.percent_decode(s text, format text)` | `text` | <span id="percent_decode"></span>还原字节，校验 UTF-8，再转换成数据库编码的文本。 |
{.fields meta="type"}
