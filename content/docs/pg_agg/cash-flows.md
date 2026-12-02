---
title: "Dated cash flows (XIRR)"
description: "Estimate the annual rate of return of cash flows made on actual dates. Pass outflows as negative amounts and receipts as positive amounts."
weight: 90
icon: fa-solid fa-calendar-days
draft: true
---

## Read the result as an annual rate {#annual-rate}

Paying 1,000 and receiving 1,100 exactly 365 days later gives a rate of 0.10, or 10%. The date arguments count whole days on an Actual/365 basis.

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

## Choose a starting guess {#multiple-roots}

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

Cash flows on the same date are netted first, and zero-net days drop out. A NULL amount or day skips the row. Without both a positive and a negative net flow the result is NULL. For timestamp data, choose the accounting time zone before converting to dates, for example `(ts AT TIME ZONE 'UTC')::date`.

The two-argument form starts at 0.1. An explicit guess must be finite, greater than −1 and constant over participating rows. A NULL guess gives NULL. If the iteration leaves the rate domain or fails to converge it returns NULL. All amounts and dates must be finite.

Annual payments of −100, 240 and −144 have one repeated root at 20%. Reducing the final payment to −144.00000000000003 removes that root and the result is NULL. When discounted payments nearly cancel and the slope is small, the solver recomputes the Newton step from the daily net amounts at higher precision.

## Function signatures {#functions}

| Signature | Returns | Meaning |
| --- | --- | --- |
| `agg.xirr(amount float8, day date)` | `float8` | <span id="xirr"></span>Solve for the annual rate starting at 0.1. The return value is a fraction. |
| `agg.xirr(amount float8, day date, guess float8)` | `float8` | Use the given starting rate. Cash flows with several roots can return different valid rates. |
{.fields meta="type"}
