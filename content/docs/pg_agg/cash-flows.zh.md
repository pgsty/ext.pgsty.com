---
title: "不规则现金流收益率（XIRR）"
description: "按现金流实际发生的日期计算年化内部收益率。支出记负数，收入记正数，适用于出入金间隔不规则的投资记录。"
weight: 90
icon: fa-solid fa-calendar-days
draft: true
---

## 把结果换算成年化收益率 {#annual-rate}

投入 1,000，恰好 365 天后收回 1,100，年化收益率为 0.10，即 10%。日期之差按实际整天数计算，以 365 天为一年。

```sql
WITH flows(amount, day) AS (
  VALUES (-1000, date '2023-01-01'), (1100, date '2024-01-01')
)
SELECT round((100 * agg.xirr(amount, day))::numeric, 2) AS annual_percent
FROM flows;
```

```text
10.00
```

## 多解时选择初猜 {#multiple-roots}

```sql
WITH flows(amount, day) AS (
  VALUES (-100, date '2022-01-01'), (230, date '2023-01-01'),
         (-132, date '2024-01-01')
)
SELECT round(agg.xirr(amount, day, 0.1)::numeric, 2) AS first_rate,
       round(agg.xirr(amount, day, 0.2)::numeric, 2) AS second_rate
FROM flows;
```

```text
0.10 | 0.20
```

同日的现金流先取净额，净额为零的日期不参与求解。金额或日期有一项为 NULL 就跳过该行。剩余净额缺少正数或负数时返回 NULL。时间戳应先选定记账时区再取日期，例如 `(ts AT TIME ZONE 'UTC')::date`。

二参形式从 0.1 开始求根。显式初猜须为大于 −1 的有限数，且同一组或帧的参与行保持一致。显式传 NULL 得 NULL。迭代越出收益率定义域或无法收敛时也返回 NULL。参与运算的金额与日期均须有限。

以 365 天为间隔，三笔现金流 −100、240、−144 有一个 20% 的重根。把末笔改为 −144.00000000000003 后，方程无实根，结果为 NULL。折现额几乎抵消且曲线接近水平时，求解器用每日净额以更高精度复算牛顿步。

## 函数签名 {#functions}

| 签名 | 返回类型 | 用途 |
| --- | --- | --- |
| `agg.xirr(amount float8, day date)` | `float8` | <span id="xirr"></span>从 0.1 开始求年化内部收益率，结果以小数表示。 |
| `agg.xirr(amount float8, day date, guess float8)` | `float8` | 从指定收益率开始求根。一组现金流有多个根时，不同初猜可能得到不同的有效收益率。 |
{.fields meta="type"}
