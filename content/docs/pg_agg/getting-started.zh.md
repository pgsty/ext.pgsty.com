---
title: "快速上手"
description: "从源码启用扩展，跑通分组统计和三行滑动窗口，再查看已安装的函数及精确统计的内存上限。"
weight: 10
icon: fa-solid fa-rocket
draft: true
---

## 在数据库里安装 {#install}

从 `pg_agg` 源码目录构建。需要目标 PostgreSQL 的开发头文件和 PGXS。如果机器上有多个大版本，把下面的 `pg_config` 换成目标服务端对应的绝对路径。执行安装的系统用户需要有权写入该 PostgreSQL 的安装目录。

```bash
make PG_CONFIG=pg_config
make install PG_CONFIG=pg_config
```

在目标数据库中，用拥有该数据库 `CREATE` 权限的角色启用扩展，然后查询已安装版本和固定模式。

```sql
CREATE EXTENSION pg_agg;
```

```sql
SELECT extversion, extnamespace::regnamespace AS schema
FROM pg_extension WHERE extname = 'pg_agg';
```

```text
0.6.0 | agg
```

给业务角色授予模式使用权。下例假定已有 `analyst` 角色。

```sql
GRANT USAGE ON SCHEMA agg TO analyst;
```

已有旧版时，先更新服务端扩展文件，再由扩展所有者在各数据库中执行 `ALTER EXTENSION pg_agg UPDATE TO '0.6.0'`。随附的升级脚本从 0.1.0 起逐版衔接。

## 分组汇总读数 {#group}

按服务输出延迟中位数、不同延迟的个数及最近一次状态。这里每个服务内的序号唯一，直接按序号选值即可。

```sql
WITH events(service, seq, ms, status) AS (
  VALUES ('api',1,20,'ready'), ('api',2,40,'busy'), ('api',3,20,'ready'),
         ('db',1,10,'idle'),  ('db',2,30,'busy')
)
SELECT service, agg.median(ms) AS median_ms,
       agg.count_distinct(ms) AS different, agg.max_by(status,seq) AS latest
FROM events GROUP BY service ORDER BY service;
```

```text
api | 20 | 2 | ready
db | 20 | 2 | busy
```

## 滑动窗口保留每一行 {#window}

加上 `OVER` 后，每条事件仍保留一行结果。`ROWS BETWEEN 2 PRECEDING AND CURRENT ROW` 取当前行及之前至多两行。给聚合加 `FILTER` 可以只计算帧内符合条件的观测，输出仍保留原有行。

```sql
WITH readings(seq, ms) AS (VALUES (1,10), (2,30), (3,20), (4,30))
SELECT seq, ms, agg.median(x => ms) OVER w AS median_ms,
       agg.count_distinct(ms) OVER w AS distinct_ms
FROM readings
WINDOW w AS (ORDER BY seq ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
ORDER BY seq;
```

```text
1 | 10 | 10 | 1
2 | 30 | 20 | 2
3 | 20 | 20 | 3
4 | 30 | 30 | 2
```

按服务独立滑动时，在窗口里加 `PARTITION BY service`。若时间戳可能重复，窗口的 `ORDER BY` 需要包含可排定先后的唯一键。普通分组聚合使用位置参数。窗口调用及数组标量也支持命名参数。

分位比例、取前几项的数量、截尾比例、直方图参数以及 XIRR 初猜，都要在同一组或同一帧的参与行之间保持一致。在这些行之间从 NULL 变为非空值也会报错。若传入比例数组，它的维度和下界也须一致。

## 设置每份状态的内存上限 {#memory}

| 参数 | 类型 | 默认值 | 作用 |
| --- | --- | --- | --- |
| `agg.max_state_mem` | integer，接受 PostgreSQL 内存单位 | `256MB` | 每个组、每个 worker 的部分状态、每个活动窗口状态及每次数组函数调用各有一份额度。多个状态可同时使用各自额度。 |
{.fields meta="type default"}

大组的精确分位可能触及上限。可以缩小组或窗口帧，直方图可以减少桶数，也可以让已获授权的角色为当前事务调整额度。状态在建立时取得额度，整条查询用到的内存可能超过单份上限。

```sql
BEGIN;
SET LOCAL agg.max_state_mem = '64MB';
SELECT agg.array_median(ARRAY[1,3,5]::float8[]);
COMMIT;
```

超级用户可用 `GRANT SET ON PARAMETER agg.max_state_mem TO analyst` 授予调节权限。数组标量属于 `STABLE STRICT` 函数，预备语句重复执行时也会按当时的额度检查。

## 查询已安装的函数 {#lookup}

在 psql 里用 `\da agg.*` 查看聚合。下面的查询按类型统计本扩展的公开接口，并排除内部支持函数。

```sql
SELECT CASE p.prokind WHEN 'a' THEN 'aggregate' ELSE 'array function' END AS kind,
       count(DISTINCT p.proname) AS names, count(*) AS signatures
FROM pg_proc AS p
JOIN pg_depend AS d ON d.classid = 'pg_proc'::regclass AND d.objid = p.oid
JOIN pg_extension AS e ON d.refclassid = 'pg_extension'::regclass AND d.refobjid = e.oid
WHERE e.extname = 'pg_agg' AND d.deptype = 'e'
  AND p.pronamespace = 'agg'::regnamespace AND left(p.proname,1) <> '_'
GROUP BY p.prokind ORDER BY 1;
```

```text
aggregate | 36 | 51
array function | 24 | 32
```
