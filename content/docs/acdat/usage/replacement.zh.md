---
title: "字面替换"
description: "为规则指定替换值，即可按确定的顺序改写重叠片段。一次调用只处理原输入中的命中。"
weight: 30
---

为规则指定替换值，即可按确定的顺序改写重叠片段。一次调用只处理原输入中的命中。

## 改写输入 {#example}

```sql
SELECT acdat.replace('catalog and cat',acdat.compile(
    ARRAY['cat','catalog'],ARRAY[1,2]::bigint[],ARRAY['dog','index']));
```

结果为 `index and dog`。替换值按字面写出，空串表示删除；选中 NULL 替换值会报错。本次写出的内容不会再次参与匹配。二进制接口遵循同样的规则。

## 限制改写规模 {#limits}

选用两种最左策略之一，并按业务设定候选数量和输出字节上限。即使输入很短，替换串也可能大幅放大结果。

函数签名与默认值见[SQL 参考](/zh/docs/acdat/reference/#scan).
