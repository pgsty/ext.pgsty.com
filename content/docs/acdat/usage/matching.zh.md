---
title: "查找字面命中"
description: "只关心有没有命中时用 contains，需要位置和规则 ID 时用 matches。每段输入只允许选一条规则时，指定最左匹配策略。"
weight: 20
---

只关心有没有命中时用 `contains`，需要位置和规则 ID 时用 `matches`。每段输入只允许选一条规则时，指定最左匹配策略。

## 读取命中位置 {#hits}

```sql
SELECT pattern_id,start_byte,start_char,byte_length
FROM acdat.matches('猫cat',acdat.compile(ARRAY['cat','猫']))
ORDER BY start_byte,pattern_id;
SELECT * FROM acdat.matches(decode('00ff00','hex'),acdat.compile(ARRAY[decode('ff','hex')]));
```

位置从 1 起算。文本同时报告字节和 Unicode 码点位置，一个可见字符可能跨多个码点。二进制匹配的字符位置与字符长度为 NULL。需要固定顺序时加 ORDER BY。

## 重叠与上限 {#policy}

全部重叠模式会返回前缀、后缀以及不同 ID 对应的同一模式。最左策略先消耗选中的区间，再继续扫描。同起点的决胜顺序见[策略表](/zh/docs/acdat/reference/#policies)。上限在消除重叠前按原始候选计数，超限报错。外层 LIMIT 无法限制已物化的结果。

## 文本与二进制输入 {#encoding}

文本按数据库编码的字节精确比较，不折叠大小写、不做 Unicode 规范化，也不考虑排序规则和词界。需要预处理时对规则与输入使用同一流程；要回写原文还须保存位置映射。文本接口可用 UTF8 和单字节服务端编码，其他编码或任意字节流走 `bytea`。
