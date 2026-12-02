---
title: "pg_agg 接口设计"
linkTitle: "接口设计"
weight: 30
icon: "fa-solid fa-code"
description: "pg_agg 为分组与窗口查询提供精确聚合，在 agg 模式下调用。0.6.0 已交付六环共 60 个名称、83 个签名，包含第 5 环面向单个数组的 24 个标量函数名。"
date: 2026-12-02T00:00:00+08:00
author: "Codex"
draft: true
spec_status: maintained
---

## 结论 {#verdict}

本页维护 0.6.0 六环的函数合同。SQL 扩展名为 `pg_agg`，固定 schema 为 `agg`。内核先例以 PostgreSQL `REL_19_0` 为准。12 月 1 日的原型及参考 SQL 测量，与 12 月 2 日完成的 18.7 新签名桩解析，分别列在[核对记录](#verified)。

接口由三样东西组成。

1. **一张统计量表。** 内核已有的 9 个基本聚合，加上本库新增的 15 个基础聚合。
2. **四个前缀。** `weighted_` 每行多带一个权重。`trimmed_` 先截掉两端再算。`vec_` 每行是一个数组，按位置聚合。`array_` 对单个数组求值。
3. **每个入口有可独立计算的结果。** 参考 SQL 规定参与行、排序和空输入。迭代求解另规定初值、终止条件和失败结果。

第 0 环有 6 个名称、11 个签名。`max_by` 和 `min_by` 各有一个二参签名，`quantile_disc` 两个，`quantile_cont` 四个，`median` 两个，`count_distinct` 一个。第 1 环交付三参 `max_by`、三参 `min_by` 和 `set_agg`。六环合计 60 名 83 签名，其中普通聚合 51 个签名，数组标量 32 个签名。母稿的兼容方案列了 186 个签名。[各环清单](/zh/spec/pg_agg/architecture/#rings)

## 一眼看全 {#overview}

表里打勾的格子是本稿提供的函数，名字是前缀加统计量名。“内核”表示直接用内核的聚合。空着的格子没有函数，其中有意义的那些见[留出的位置](#reserved)。

| 统计量 | 逐行聚合 | `weighted_` | `trimmed_` | `vec_` | `array_` |
| --- | --- | --- | --- | --- | --- |
| `count` | 内核 | | | ✓ | ✓ |
| `sum` | 内核 | | | ✓ | ✓ |
| `avg` | 内核 | ✓ | ✓ | ✓ | ✓ |
| `min`、`max` | 内核 | | | ✓ | ✓ |
| `var_pop`、`stddev_pop` | 内核 | ✓ | ✓ | ✓ | ✓ |
| `var_samp`、`stddev_samp` | 内核 | | ✓ | ✓ | ✓ |
| `max_by`、`min_by` | ✓ | | | ✓ | |
| `quantile_disc` | ✓ | ✓ | | | ✓ |
| `quantile_cont`、`median` | ✓ | | | | ✓ |
| `mad` | ✓ | | | | ✓ |
| `count_distinct` | ✓ | | | | ✓ |
| `set_agg` | ✓ | | | | |
| `most_common` | ✓ | | | | ✓ |
| `skewness_samp`、`skewness_pop`、`kurtosis_samp`、`kurtosis_pop` | ✓ | | | | ✓ |
| `histogram` | ✓ | | | | ✓ |
| `xirr` | ✓ | | | | |

带权重的统计量另有叠加的写法：`vec_weighted_avg`，以及 `array_weighted_` 开头的 4 个。逐行聚合 15 个名字，`weighted_` 4 个，`trimmed_` 5 个，`vec_` 12 个，`array_` 24 个。

第一条分组查询用到第 0–2 环的接口。第二条滑动窗口查询只用第 0 环。

```sql
SELECT acct,
       agg.max_by(note, ROW(ts, id))                AS last_note,      -- 最后一笔的备注
       agg.max_by(amount, ROW(ts, id), 3)           AS last3_amounts,  -- 第 1 环：按键取前三行
       agg.median(amount)                           AS p50,
       agg.quantile_cont(amount, ARRAY[0.9, 0.99])  AS p90_p99,        -- 两个分位共用一份状态
       agg.count_distinct(merchant)                 AS merchants,
       agg.most_common(merchant)                    AS top_merchant,
       agg.trimmed_avg(amount, 0, 0.01)             AS avg_wo_top1pct, -- 去掉最大的 1% 再平均
       agg.weighted_avg(price, qty)                 AS vwap
FROM txn
GROUP BY acct;

SELECT id, agg.median(amount) OVER w AS rolling_p50,
           agg.count_distinct(merchant) OVER w AS rolling_merchants
FROM txn
WINDOW w AS (PARTITION BY acct ORDER BY ts, id ROWS BETWEEN 9 PRECEDING AND CURRENT ROW);
```

## 设计规则 {#rules}

### 语义由等式给出 {#rule-reference}

下文用 `g` 表示同一分组或窗口帧中交给聚合的行。基础聚合给出参考 SQL 或数值算法；四种前缀规定如何取得元素、配对样本或变换样本。实现与差分测试均使用同一输入类型和排序规则。

读等式有三条约定。

1. **右边的参数是按签名转换之后的值。** 签名写 `float8` 的参数，右边就按 `float8` 算。例如 `agg.array_avg(a)` 对 `int[]` 等于对各元素求 `avg(x::float8)`，返回 `float8`。内核的 `avg(int)` 返回的是 `numeric`。
2. **等式只在有效的输入上成立。** 负的个数、负的权重、越界的比例、长度不一的数组一律报错，清单见[报错](#rule-errors)。参考 SQL 在这些输入上碰巧给出的结果不作数。
3. **没有行参与时的结果统一规定，** 见 [NULL 与空输入](#rule-null)，不看参考 SQL。

在有效的输入上，等式还有三处放宽。

- 计数、离散名次要求精确，返回样本按类型相等和并列规则比较。浮点累加的结合次序可能改变结果，例如 `1e20, 1, -1e20` 可得 0 或 1。对有限参考值 `r`，参考向量同时给出绝对、相对容差，以 `abs(actual-r) <= atol + rtol*abs(r)` 验收。抵消严重的输入单列允许结果或按输入尺度设绝对容差。NaN 与无穷单独验类别及符号。[xaggr.sgml:545–559](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/xaggr.sgml#L545-L559)
- **并列时不保证选中哪一个。** 键并列的行，以及相等但写法不同的值，见[排序、相等与并列](#rule-order)。参考 SQL 同样不保证。
- 计算受[状态预算](#settings)约束。内核的排序可写临时文件，也受临时空间、单个结果大小等限制。

### 命名 {#rule-naming}

1. **沿用内核术语与参数位置。** 使用 `avg`、`var_samp`、`stddev_pop`、`_disc` 和 `_cont`。直方图的值、两端边界、桶数按四参 `width_bucket` 的顺序；`lo`、`hi`、`n` 是本库的形参名。
2. **内核没有的，用别处已经在用的名字。** `max_by`、`min_by`、`median`、`skewness`、`kurtosis` 是多数引擎的叫法。`weighted_avg` 和 `mad` 取自 DuckDB，`count_distinct` 取自同名的旧扩展。对照见[各家引擎的叫法](#engines)。
3. **公开调用使用 `agg` 限定名，同名重载按输入类型解析。** 这 60 个名称已同 PG 15.0 至 19.0 及当时 `master` 快照 `cb94cb4` 的函数目录比对，未与内核重名。众数叫 `most_common`，分位叫 `quantile_*`。第三方扩展共存时仍使用限定名。
4. **有两种估计量的统计量，名字里写明 `_samp` 或 `_pop`。** 不设不带后缀的默认名。各引擎的默认并不一致：偏度在 Snowflake 和 DuckDB 是样本估计，在 Spark 和 Trino 是总体估计。
5. **一个概念一个规范名。** `median` 是 `quantile_cont(x, 0.5)` 的简写。不给历史拼写另建别名；规范名如 `count_distinct` 可与旧函数同名，按本页合同验收。
6. **表里的行只有两个来源。** 内核已有的聚合名，和本库新增的基础聚合。内核同时有方差和标准差，所以两种名字都在。极差、四分位距、变异系数和标准误在内核里没有名字，由表里的函数做一次算术就能得到，不设函数。
7. **前缀分两类。** `weighted_` 和 `trimmed_` 是修饰，改变哪些行参与、各占多大分量。`vec_` 和 `array_` 说明数据装在数组里。两类可以叠加，数组前缀在外，例如 `vec_weighted_avg`、`array_weighted_var_pop`。同一类的两个前缀不叠加。

第 3 条有一个 18.7 的解析例。内核有序集聚合在函数目录中登记为 `mode(anyelement)` 和 `percentile_cont(float8, float8)` 等重载。省略 `pg_catalog` 并将 `agg` 加入默认搜索路径时，未限定的同签名 `mode(x)` 命中内核，随即报错。

```text
ERROR:  WITHIN GROUP is required for ordered-set aggregate mode
```

`pg_catalog` 未显式列出时由内核放到搜索路径的前面。显式列出时按所放的位置，同签名按可见顺序取首项，异签名仍按实参作最佳匹配。旧扩展的 `count_distinct(anyelement)`、窗口函数 `most_common(anyelement)` 也可能与本库同签名。持久化表达式、迁移示例和直方图调用写 `agg.` 限定名。[namespace.c:63–76](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/catalog/namespace.c#L63-L76) · [typeconv.sgml:578–592](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/typeconv.sgml#L578-L592)

### 参数 {#rule-arguments}

`CREATE AGGREGATE` 可以声明形参名，不能声明 `DEFAULT`。分组或全表聚合只接受位置实参，例如 `agg.quantile_disc(x,0.5)`。同一普通聚合用作窗口时，可以写 `agg.quantile_disc(x, q => 0.5) OVER w`，也可以全部按名传入。PG 18.7 的 12 月 2 日新桩实际解析 `agg.median(x => 1)` 得 `0A000`，加 `OVER ()` 命中 `agg.median(double precision)`。公开形参名属于窗口与标量接口。[syntax.sgml:2765–2770](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/syntax.sgml#L2765-L2770) · [parse_func.c:871–899](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_func.c#L871-L899) · [gram.y:8750–8773](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/gram.y#L8750-L8773)

1. **第一个参数是被统计的数据。** 结果从它里面选出来，或者对它算出来。
2. **其后是同样逐行取值的伴随列。** 键 `key`、权重 `w`、日期 `day`。
3. **最后是组或帧内恒定的参数。** 包括分位 `q`、前 n 行、截尾比例、直方图的边界和桶数、初始收益率 `guess`。

常量参数的规则如下。

- 普通聚合对每个通过 `FILTER` 且数据参与的行读取常量参数。一个分组或一帧中按类型比较必须一致，数组还比较维数和下界，NULL 与非 NULL 也算变化（`22023`）。合并部分状态时须跨 worker 核对；移出行后按当前帧判断。不参与的行不设置也不检查常量。有序集的直接参数按组求值，参考 SQL 应用已分组的参数，或先在内层核对并取出该组参数，再交给外层分位计算。[syntax.sgml:1703–1713](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/syntax.sgml#L1703-L1713) · [parse_agg.c:1551–1558](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_agg.c#L1551-L1558)
- 参与行的常量参数全为 SQL NULL 时返回 NULL。内核分位的两个 NULL 例分别写 `percentile_cont(NULL::float8)` 和 `percentile_cont(NULL::float8[])`，都须接 `WITHIN GROUP`。
- 可选聚合参数用不同元数的重载，例如第 0 环的 `max_by(v,k)` 和第 1 环的 `max_by(v,k,n)`。标量可声明 `DEFAULT NULL` 与 `STRICT`；仅当显式 NULL 和省略后填入的 NULL 都应当短路时这样声明。若 NULL 要触发计算分支，标量必须能接收 NULL。[PG 19 CREATE FUNCTION](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/ref/create_function.sgml#L187-L196)
- 前 `n` 行使用 `bigint`，与 `LIMIT` 相同。直方图的桶数使用 `integer`，多维直方图各维桶数使用 `integer[]`，与四参 `width_bucket` 和数组维长的 32 位表示对齐。驱动应按相应类型绑定。[parse_clause.c:1886–1898](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_clause.c#L1886-L1898) · [pg_proc.dat:881–883](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_proc.dat#L881-L883)
- `q` 为有限的 0 到 1，含两个端点。有参与样本时，数组形式保留 `q` 的维度、下界、重复和 NULL 元素，空 `q` 返回空数组；没有参与样本时整个结果为 NULL。[orderedsetaggs.c:674–714](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/orderedsetaggs.c#L674-L714) · [orderedsetaggs.c:748–772](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/orderedsetaggs.c#L748-L772)

### NULL 与空输入 {#rule-null}

本页说一个参数为 NULL，指的是整个值为 NULL。`ROW(1, NULL)` 不是 NULL，尽管 SQL 的 `ROW(1, NULL) IS NOT NULL` 为假。参数可以是行值的地方，参考 SQL 用 `IS DISTINCT FROM NULL` 来判断，它对普通类型与 `IS NOT NULL` 相同，对行值问的是整个值。

| 情形 | 结果 |
| --- | --- |
| 数据参数为 NULL 的行 | 不参与。数据参数有两个时，任何一个为 NULL 都不参与 |
| `max_by`、`min_by` 的 `value` 为 NULL | 键整体非 NULL 时仍参与，胜出时保留 NULL 载荷 |
| 数组里的 NULL 元素 | `vec_` 按位置跳过，`array_` 跳过 |
| 常量参数为 NULL | 结果为 NULL |
| `array_` 函数的数组实参为 NULL | NULL |

| 没有东西可算的情形 | 结果 |
| --- | --- |
| 聚合没有任何行参与 | NULL。只有 `count_distinct` 返回 0，与 `count` 一致 |
| `array_` 函数的数组里没有非 NULL 元素 | NULL。`array_count` 和 `array_count_distinct` 返回 0 |
| `vec_` 的某个位置上没有非 NULL 元素 | 结果的这个位置是 NULL，`vec_count` 的这个位置是 0 |
| 有行参与，但统计量没有定义 | NULL。例如只有一个样本的样本方差，全部样本相等时的偏度 |

`value` 保留 NULL 的理由见[架构方案](/zh/spec/pg_agg/architecture/#first-row)：要跳过可以加 `FILTER`，反过来默认跳过的话，“最后一行的备注恰好为空”就写不出来。

**行值键里的 NULL 列按 PostgreSQL 的排序规则算最大。** `ROW(ts, id)` 整体不是 NULL，所以这一行照常参与，比较时 NULL 列排在所有值之后。这与 `ORDER BY ts DESC, id DESC` 的默认次序和内核的 `max(record)` 一致，但与标量键不同：`max_by(note, ts)` 不理会 `ts` 为 NULL 的行。下面三行数据在 18.7 上的结果说明了差别。

```sql
-- (id, ts, note)：(1, 10, 'early')、(2, 20, 'late')、(3, NULL, 'unknown time')
agg.max_by(note, ts)                                        -- late
agg.max_by(note, ROW(ts, id))                               -- unknown time
agg.max_by(note, ROW(ts, id)) FILTER (WHERE ts IS NOT NULL) -- late
```

若业务要求忽略未知时间，应显式加 `FILTER (WHERE ts IS NOT NULL)`。若要保留该行但让空键落在另一端，可把空值标志写进复合键。[迁移实例](#mapping-ring0)

### 类型 {#rule-types}

返回类型由结果的来历决定。

| 结果怎么来 | 返回类型 | 对输入的要求 |
| --- | --- | --- |
| 从输入里选出来：`max_by`、`quantile_disc`、`most_common`、`set_agg`、`vec_min`、`array_max` 等 | 与输入相同，或它的数组 | 被比较的类型有默认的 btree 排序 |
| 数出来：`count_distinct`、`histogram`、`vec_count`、`array_count` 等 | `bigint` 或 `bigint[]` | `count_distinct` 同上。`vec_count` 和 `array_count` 不比较，任何类型都行。直方图要能转换成 `float8` |
| 加出来：`vec_sum`、`array_sum` | 与内核 `sum` 相同。`smallint` 和 `int` 得 `bigint`，`bigint` 和 `numeric` 得 `numeric`，`real` 得 `real`，`float8` 得 `float8` | 只支持这六种数值类型的数组。`interval` 和 `money` 的数组不支持 |
| 算出来：其余全部 | `float8` 或 `float8[]` | 能隐式转换成 `float8` |

返回计算结果的一般数值入口接受 `float8`。历史桩上整数、`numeric` 和 `real` 均可隐式转换，内核数值 `percentile_cont` 也在 `float8` 上计算。并非所有超过 2^53 的整数都可精确表示，十进制输入转二进制同样可能舍入；需要选取原值时用离散或按键选值。

唯一的例外是 `quantile_cont` 和 `median` 这两个聚合多一组 `interval` 重载，返回 `interval`。内核的 `percentile_cont` 支持 `interval`，替代它的函数不应该少一种类型，而两个时间戳相减得到的耗时正是中位数最常见的输入。它们的 `array_` 形态没有这一组，原因见[核对过什么](#verified)。

`date`、`timestamptz`、`money` 和文本通常不能作为隐式浮点实参。18.7 的 `agg.median(date)` 没有匹配签名；内核有序集连续分位对这些类型也须另选明确的度量。需要原类型样本时可用 `quantile_disc`。

### 排序、相等与并列 {#rule-order}

- 泛型排序与逻辑相等以默认 B-tree 运算符类和本次排序规则为准，例如 `point` 和 `xid` 缺少所需默认排序。`money` 有 B-tree 但没有默认哈希类，集合实现须提供比较树路径。`boolean` 可排序但没有 `min(boolean)`，泛型极值用有序子查询取一项。[pg_opclass.dat:166–175](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_opclass.dat#L166-L175) · [parse_agg.c:202–221](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_agg.c#L202-L221)
- **NaN 按 PostgreSQL 的排序规则算最大的值，+0 和 −0 相等。** 所以 `max_by` 的键里有 NaN 时它胜出，`count_distinct` 把 ±0 算成一个值。
- **键并列时不保证选中哪一行。** `max_by` 返回并列行之一，取前 n 个时截断处的并列任取。`most_common` 在次数并列时取最小的值。
- **相等但写法不同的值算同一个值，返回其中哪一个不保证。** 例如 `numeric` 的 1.0 和 1.00，+0 和 −0，不区分大小写的排序规则下的 `ABC` 和 `abc`。`set_agg`、`most_common` 和 `quantile_disc` 都可能遇到。
- 文本键与参考 SQL 必须使用本次调用推导出的同一 collation。例如 18.7 上 `note` 声明 `COLLATE "C"`、`name` 使用默认排序规则时，`max_by(note, name)` 以 `"C"` 比较键，直接 `ORDER BY name` 可能选另一行。要固定口径，可在键和参考排序上都写 `name COLLATE "C"`。两个不同的隐式非默认排序规则可能使比较所需的 collation 不确定。复合键按字段的类型和排序规则比较。[parse_collate.c:801–860](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_collate.c#L801-L860) · [rowtypes.c:952–960](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/rowtypes.c#L952-L960)

### 报错 {#rule-errors}

参考 SQL 也报错的输入，报同一个 SQLSTATE。其余按[共同设计约定](/zh/spec/extension-design/#sql)的基线。

| 情形 | SQLSTATE | 与谁对齐 |
| --- | --- | --- |
| 参与行的非 NULL `q` 为 NaN、无穷或超出 [0,1]，包括数组中的元素 | `22003` | 内核分位；没有参与样本时直接返回 NULL |
| 桶数 ≤ 0，或任一维边界相等、含 NaN 或无穷 | `2201G` | 四参 `width_bucket`。**数据** NaN 归入越界桶 |
| `vec_` 非空输入不是一维或宽度不同，直方图坐标与各维规格形状不符 | `2202E` | 本库采用的数组形状错误；内核拼接数组另有其空数组规则 |
| 参与行常量变化，前 `n` 行的 `n < 0`，截尾比例非有限、为负或和 ≥ 1，权重为负或非有限，非 NULL 权重数组元素总数不匹配，直方图规格数组含 NULL 元素，XIRR 输入金额或日期非有限、初猜非有限或 ≤ −1 | `22023` | 本库的参数约定 |
| 转移、合并、收发、终结或数组临时状态超过 `agg.max_state_mem`，或结果形状、元素数、字节数超出实现可表示的大小 | `54000` | 在扩容或分配前检查；算术值或计数本身溢出用 `22003` |

### 可组合性 {#rule-composable}

`array_` 以外的 51 个签名都是普通聚合，可用于分组、`FILTER` 或 `OVER`。哈希分组还要求分组键可哈希且该聚合层允许哈希。部分聚合须有 `COMBINEFUNC`，对 `internal` 状态还须有 `SERIALFUNC` / `DESERIALFUNC`；并行计划另受安全性与成本约束。第 5 环的 32 个标量签名统一 `STABLE STRICT`，每次执行按当时的状态预算准入，并行安全逐条验证。[架构说明](/zh/spec/pg_agg/architecture/#forms)

分组聚合的局部 `ORDER BY` 或 `DISTINCT` 使本层失去哈希分组和部分聚合资格，扫描仍可能并行，也可复用已有序的路径。`DISTINCT` 先对整组实参去重，可能改变统计量，实参须能排序。作为窗口使用时，顺序写在 `OVER`，内核拒绝聚合内 `ORDER BY` 和 `DISTINCT`；`FILTER` 可用。未给唯一键时并列代表可变，浮点累加次序也会影响结果。[prepagg.c:240–250](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/prep/prepagg.c#L240-L250) · [planner.c:4142–4166](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/plan/planner.c#L4142-L4166) · [parse_func.c:903–951](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_func.c#L903-L951)

同一分组层的多个指标可共享转移状态。输入表达式、实参类型、`FILTER`、局部排序、`DISTINCT`、调用 collation 等须相容，转移函数、状态类型、初值、合并和收发函数须匹配，终结函数还须允许共享。易变输入阻止共享。18.7 的两个不同终结函数例子在三行上合计三次转移。以下各组按这些条件设计。[prepagg.c:387–442](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/prep/prepagg.c#L387-L442) · [prepagg.c:478–515](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/prep/prepagg.c#L478-L515)

- 同一列上的 `skewness_samp`、`skewness_pop`、`kurtosis_samp`、`kurtosis_pop`。
- 同一组参数的 `trimmed_avg` 和四个截尾方差。
- 同一对 `(x, w)` 的 `weighted_avg`、`weighted_var_pop` 和 `weighted_stddev_pop`。
- 同一个数组列上的 `vec_avg` 和四个 `vec_` 方差。

作为窗口聚合时，上述两个不同调用在同一测试中合计六次转移。相同且无易变成分的窗口表达式可复用同一个结果。[nodeWindowAgg.c:2753–2768](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/executor/nodeWindowAgg.c#L2753-L2768)

## 基础聚合 {#base}

### 按键取值 {#by-key}

```sql
-- 第 0 环，按键取一行
agg.max_by(value anyelement,  key anycompatible)           → anyelement
agg.min_by(value anyelement,  key anycompatible)           → anyelement
-- 第 1 环，按键取前 n 行
agg.max_by(value anynonarray, key anycompatible, n bigint) → anyarray
agg.min_by(value anynonarray, key anycompatible, n bigint) → anyarray
```

| 调用 | 等于 |
| --- | --- |
| `agg.max_by(v, k)` | `(SELECT v FROM g WHERE k IS DISTINCT FROM NULL ORDER BY k DESC LIMIT 1)` |
| `agg.min_by(v, k)` | `(SELECT v FROM g WHERE k IS DISTINCT FROM NULL ORDER BY k LIMIT 1)` |
| `agg.max_by(v, k, n)` | 从合格行按 `k DESC` 取 `LIMIT n`，再按同一键倒序收集 `v` |
| `agg.min_by(v, k, n)` | 从合格行按 `k ASC` 取 `LIMIT n`，再按同一键升序收集 `v` |

第 1 环三参 `max_by` 的参考式如下。三参 `min_by` 将两处排序方向都改为 `ASC`。`g` 是一组或一帧，`n` 是核对后的组参数；带排序规则的键在两层使用同一规则。

```sql
CASE WHEN n IS NULL OR NOT EXISTS
          (SELECT 1 FROM g WHERE k IS DISTINCT FROM NULL) THEN NULL
     ELSE ARRAY(SELECT t.v
                FROM (SELECT k, v FROM g WHERE k IS DISTINCT FROM NULL
                      ORDER BY k DESC LIMIT n) AS t
                ORDER BY t.k DESC)
END
```

- 复合键 `ROW(k1, k2)` 按字段从左到右比较，字段中的 NULL 排在非 NULL 之后。列方向相反时可用逐列指定 `ASC`、`DESC`、`NULLS FIRST/LAST` 的参考子查询。对有符号整数取负会在最小值处溢出。
- `n` 为 `bigint`。有候选且 `n = 0` 返回有类型的空数组，无候选或 `n` 为 NULL 返回 NULL。`n` 大于候选数时只返回现有行。载荷为 NULL 仍可入选。要最大的 `n` 个值本身，写 `agg.max_by(x, x, n)`。
- 数组载荷可用于二参形式，返回胜出行的整个数组。三参限定 `anynonarray`。内核 `array_agg(anyarray)` 会拼出高一维数组，不能当作从任意数组载荷中取胜出行的参考式。[pg_aggregate.dat:563–573](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_aggregate.dat#L563-L573)
- **`value` 是没有类型的 NULL 字面量时要写类型。** `agg.max_by(NULL, ts)` 报 `could not determine polymorphic type because input has type unknown`。
- **不叫 `first` 和 `last`。** 理由见[架构方案](/zh/spec/pg_agg/architecture/#first-row)。

### 次序统计 {#order-stats}

```sql
agg.quantile_disc(x anyelement,  q float8)   → anyelement
agg.quantile_disc(x anynonarray, q float8[]) → anyarray
agg.quantile_cont(x float8,      q float8)   → float8
agg.quantile_cont(x float8,      q float8[]) → float8[]
agg.quantile_cont(x interval,    q float8)   → interval
agg.quantile_cont(x interval,    q float8[]) → interval[]
agg.median(x float8)                         → float8
agg.median(x interval)                       → interval
agg.mad(x float8)                            → float8
```

| 调用 | 等于 |
| --- | --- |
| `agg.quantile_disc(x, q)` | `percentile_disc(q) WITHIN GROUP (ORDER BY x)` |
| `agg.quantile_cont(x, q)` | `percentile_cont(q) WITHIN GROUP (ORDER BY x)` |
| `agg.median(x)` | `percentile_cont(0.5) WITHIN GROUP (ORDER BY x)` |
| `agg.mad(x)` | 设 `m` 为 `g` 上 `x` 的中位数，对 `abs(x - m)` 再求一次中位数 |

`quantile_disc` 返回一个可排序的样本。`quantile_cont` 对相邻样本做线性插值，结果可能不在输入样本集合中。计算 MAD 要先按组求 `m`，再在外层对 `abs(x - m)` 求中位数。零行或全 NULL 时两层均遵守空输入规则。[架构算例](/zh/spec/pg_agg/architecture/#quantiles)

离散名次为 `max(1, ceil(q * N::float8))`，按内核的 `float8` 乘法取秩，随后精确选取该样本。18.7 上对 1 到 100 求 `percentile_disc(0.07)` 得到 8，因为积略大于 7。[orderedsetaggs.c:470–485](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/orderedsetaggs.c#L470-L485)

`mad` 是中位数绝对偏差，不乘任何系数。R 的 `mad()` 默认乘 1.4826，要那个口径自己乘。这个缩写在别处也指平均绝对偏差，这里不是。

### 频次 {#frequency}

```sql
agg.count_distinct(x anyelement) → bigint
agg.set_agg(x anynonarray)       → anyarray
agg.most_common(x anyelement)    → anyelement
```

| 调用 | 等于 |
| --- | --- |
| `agg.count_distinct(x)` | `count(DISTINCT x)`，空组为 0 |
| `agg.set_agg(x)` | `array_agg(DISTINCT x ORDER BY x) FILTER (WHERE x IS DISTINCT FROM NULL)` |
| `agg.most_common(x)` | `mode() WITHIN GROUP (ORDER BY x)` |

- **`set_agg` 的结果升序、不含重复值、不含 NULL。** 有行参与时 `cardinality(agg.set_agg(x))` 等于 `agg.count_distinct(x)`，对行值也成立。
- **`most_common` 在次数并列时返回最小的值。** 18.7 上参考 SQL 对并列的 {1, 3} 返回 1。
- **多列去重写 `agg.count_distinct(ROW(a, b))`。** 它等于 `count(DISTINCT (a, b))`，部分列为 NULL 的组合也算一个值。

### 偏度与峰度 {#moments}

```sql
agg.skewness_pop(x float8)  → float8
agg.skewness_samp(x float8) → float8
agg.kurtosis_pop(x float8)  → float8
agg.kurtosis_samp(x float8) → float8
```

设 `n = count(x)`。先在内层求非 NULL 样本的均值 `mu`，再在外层分别计算 `avg((x - mu)^k)` 得到 `m2`、`m3`、`m4`。下式的校正系数先将 `n` 转为浮点或高精度数，再乘除，避免整数除法和整数乘积溢出。

```text
skewness_pop  = m3 / m2^1.5
skewness_samp = skewness_pop * sqrt(n * (n - 1)) / (n - 2)
kurtosis_pop  = m4 / m2^2 - 3
kurtosis_samp = (n - 1) / ((n - 2) * (n - 3)) * ((n + 1) * kurtosis_pop + 6)
```

峰度是超额峰度，正态分布为 0。`_samp` 两个是 Excel 的 `SKEW` 和 `KURT` 用的修正估计量，`_pop` 两个是矩的直接比值。

- 先检查有效样本数。总体量需要至少一项，样本偏度至少三项，样本峰度至少四项，不足返回 NULL。
- 达到所需样本数后，若有 NaN 或无穷，返回 NaN。其余输入若 `min(x) = max(x)`，返回 NULL。三个 0.1 的浮点 `m2` 曾得到 1.9e-34，直接代公式会算出 −1。
- 其余情况下应用上式。

### 等宽直方图 {#histogram}

```sql
agg.histogram(x float8,   lo float8,   hi float8,   n integer)   → bigint[]
agg.histogram(p float8[], lo float8[], hi float8[], n integer[]) → bigint[]
```

一维结果下界为 1，长 `n + 2`。下标 `i + 1` 存放桶号 `i` 的计数，`i` 从 0 到 `n + 1`。升序时 `x < lo` 入 0 桶，`x >= hi` 入 `n + 1` 桶，中间各桶含小端、不含大端。降序时 `x > lo` 入 0 桶，`x <= hi` 入 `n + 1` 桶，内部区间含大端、不含小端。数据 NaN 在所有支持版本遵循 PG 19，升序入 `n + 1` 桶，降序入 0 桶。无穷按方向进越界桶，NULL 数据跳过。[float.c:4355–4385](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/float.c#L4355-L4385) · [float.c:4416–4443](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/float.c#L4416-L4443) · [numeric.out:1466–1483](https://github.com/postgres/postgres/blob/REL_19_0/src/test/regress/expected/numeric.out#L1466-L1483)

PG 19 的参考桶号为 `pg_catalog.width_bucket(x, lo, hi, n)`。PG 15–18 核对数据 NaN 时用下式。先检查参与行的参数和结果尺寸，再执行 `CASE`，以免无效边界或桶数被 NaN 分支遮住。有限样本在极端边界或舍入点还应对照 PG 19 的实现，早期小版本的有限数分桶算式也有差别。

```sql
CASE WHEN x = 'NaN'::float8 THEN
       CASE WHEN lo < hi THEN n + 1 ELSE 0 END
     ELSE pg_catalog.width_bucket(x, lo, hi, n)
END
```

每个桶对上述桶号做 `count(*) FILTER (WHERE bucket = i)`，所有计数之和等于参与行数，`h[2:n+1]` 取内部桶。无参与行则整个聚合返回 NULL。TimescaleDB 2.32.1 的一维聚合与本稿输入签名完全相同，返回 `integer[]`，且拒绝反向界限。共库时按 schema 限定，不能在同一 schema 以返回类型区分。[安装 SQL](https://github.com/timescale/timescaledb/blob/2.32.1/sql/histogram.sql#L25-L46) · [边界检查](https://github.com/timescale/timescaledb/blob/2.32.1/src/histogram.c#L67-L95)

多维形式要求 `p`、`lo`、`hi`、`n` 都是一维向量，按位置配对，长度相同且为 1–6。每个点先核对宽度，任一坐标为 SQL NULL 时整行跳过；规格数组的 NULL 元素报 `22023`。在有参与点时逐维校验边界与正桶数。结果每维下界为 1，位置是该维桶号加 1。各维长 `n[i] + 2`、维长乘积、`bigint` 计数字节与数组头用宽整数预检，超过表示或状态预算报 `54000`，包括一维和 `array_histogram`。[array.h:74–82](https://github.com/postgres/postgres/blob/REL_19_0/src/include/utils/array.h#L74-L82) · [arrayutils.c:67–101](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/arrayutils.c#L67-L101)

`x`、`lo`、`hi` 按 `float8` 分桶。十进制值刚好在桶界上时，转换后的结果可能与 `width_bucket(numeric, …)` 相差一个桶。早期 15.0 在有限数上先乘桶数再除以区间宽度；PG 19 先算比例、处理跨度溢出并钳住所属的内部桶号。需要跨小版本逐桶复算极端有限数时，采用 PG 19 这段运算次序。[PG 15.0 有限数路径](https://github.com/postgres/postgres/blob/REL_15_0/src/backend/utils/adt/float.c#L4037-L4064) · [float.c:4388–4439](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/float.c#L4388-L4439)

### 不规则现金流的内部收益率 {#xirr}

```sql
agg.xirr(amount float8, day date)               → float8
agg.xirr(amount float8, day date, guess float8) → float8
```

保留金额与日期均非 NULL 的行，验证金额及日期有限，按日期归并，用输入二进制金额的精确和求同日净额，再删除净额为零的日期。令 `d0` 为保留的最早日期，`t = (day - d0) / 365.0` 以整天数（宽整数差）计算。求定义域 `r > −1` 中的根。

```text
F(r) = sum(amount / (1 + r)^t)
D(r) = -sum(t * amount / (1 + r)^(t + 1))
S(r) = sum(abs(amount) / (1 + r)^t)
```

这是 Excel XIRR 的 Actual/365 方程。微软五笔现金流算例给出 0.373362535，18.7 的参考 SQL 代入所得残差显示为 0.0000。这里另规定可独立复算的求根路径。[微软 XIRR 算例](https://support.microsoft.com/en-us/office/xirr-function-de1242ec-6477-445b-b11b-a303ad9adc9d)

- **日期参数是 `date`。** `timestamptz` 不会隐式转成 `date`，转换要写在调用处，用哪个时区由调用者决定：`ts::date` 用会话时区，`(ts AT TIME ZONE 'UTC')::date` 用固定时区。
- 同日净额全零，或其余日期缺少正额或负额时返回 NULL。省略 `guess` 的二参重载从 0.1 开始。显式传 NULL 遵循常量规则；非有限或 ≤ −1 的初猜报 `22023`。
- 从 `r = guess` 开始，按日期升序计算 `F,D,S`，要求各项有限且 `S > 0`。普通迭代在 `F = 0` 时返回当前利率。其余情况取牛顿步 `h = F / D`。当 `abs(F) / S <= 1e-12` 且 `abs(h) <= 1e-12 * greatest(1, abs(r))` 时接受当前利率。
- 折现额几乎抵消且曲线接近水平时，先复核双精度给出的零残差或小步长。若现金流的符号和日期使精确判别式足以证明无根，直接返回 NULL。其余情况使用同日净额的全部有效位，以 PostgreSQL `numeric` 复算残差和步长，并把步长收紧到返回利率的浮点分辨率。例如，相隔 365 天的三笔金额 `(-100020026, 240044062, -144024037)` 的判别式为 −4，应返回 NULL；`(-100, 240, -144)` 有一个 20% 的重根。
- 尚未收敛时更新为 `r - h`。残差非零且导数为零、下一点非有限或 ≤ −1 时返回 NULL。最多更新 100 次，在最后一点再验收。复算沿用给定初猜和牛顿路径，有限根按绝对或相对误差 `1e-10` 核对。
- 现金流 `(-100, 230, -132)` 分别发生在第 0、365、730 天时，10% 和 20% 都是根。初猜 0.1 的期望为 0.1，初猜 0.2 的期望为 0.2；只验证代入方程会漏掉选错根。默认初猜和失败规则属于本库合同。

## 四个前缀 {#forms}

### 带权重 {#weighted}

```sql
agg.weighted_avg(x float8, w float8)        → float8
agg.weighted_var_pop(x float8, w float8)    → float8
agg.weighted_stddev_pop(x float8, w float8) → float8
agg.weighted_quantile_disc(x anyelement,  w float8, q float8)   → anyelement
agg.weighted_quantile_disc(x anynonarray, w float8, q float8[]) → anyarray
```

正整数权重表示重复次数。在能安全展开的小样本上先按下述输入规则校验，`f` 表示相应的普通聚合，以下写法为展开参考。

```sql
SELECT f(x)
FROM g CROSS JOIN LATERAL generate_series(1::bigint, g.w::bigint) AS rep
WHERE x IS DISTINCT FROM NULL AND w > 0;
```

分子、分母、方差和离散分位只使用同一批行。跳过 SQL NULL 数据或 NULL 权重；对其余行先拒绝负权、NaN 或无穷权重，再跳过零权行。只有正权行参与 q 一致性校验。设 `W = sum(w)`、`m = sum(w*x)/W`，没有正权样本返回 NULL。

```text
weighted_avg        = m
weighted_var_pop    = sum(w * (x - m)^2) / W
weighted_stddev_pop = sqrt(weighted_var_pop)
weighted_quantile_disc(x, w, q) = 按 x 的升序，在累计权重首次达到门槛时取该 x
```

带权均值在合并时保留权重和、带权乘积和的舍入余量。等权样本 `(1e16, 1, -1e16)` 的均值为 `1/3`。总体方差按中心二阶矩合并，合并相近均值时保留小于一个浮点间距的差异。等权样本 `(1e16, 1e16 + 2, 1e16 + 4)` 的总体方差为 `8/3`。这两组样本同时用于校验聚合顺序、部分状态和数组标量。

离散分位先按排序相等的值归并权重。对输入 `float8` 表示的权重精确累加全组总量与各个前缀（并行合并也相加精确和）。总量舍入到最近的 `float8` 得到 `W8`，门槛用一次 `float8` 乘法 `q * W8`；用精确前缀和与这个门槛比较。端点 `q = 0`、`q = 1` 分别取首、末个正权样本；若最终舍入使门槛略大于精确总量，则取末项。总量超出有限 `float8` 的范围报 `22003`。数组 `q` 逐项用同一规则。[orderedsetaggs.c:470–478](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/orderedsetaggs.c#L470-L478)

在精确算术中等比放大所有权重保留上述统计量。离散选值须以浮点门槛验收。样本 1 到 100、`q = 0.07` 时，单位权重得到门槛 7.000000000000001，返回 8。权重全为 5 时门槛舍入为 35，返回 7。这两项分别与对应次数的展开结果核对；串、并行对同一份权重必须选中同一名次。

**不设加权的样本方差。** 它没有这个性质，也没有公认的定义。三个来源各用了一种分母：weighted_stats 按非零权重的个数校正，weighted_statistics 按有效样本量校正，重复次数的定义则是 `W - 1`。按 `W - 1` 做的话，归一化的权重会得到 NULL 或一个没有意义的大数：四个权重 0.1、0.2、0.3、0.4 之和恰好是 1，而 49 个 1/49 之和在 `float8` 里是 1.0000000000000007。需要样本估计的用户从 `weighted_var_pop` 乘上自己的校正系数。

### 截尾 {#trimmed}

```sql
agg.trimmed_avg(x float8, cut_low float8, cut_high float8)         → float8
agg.trimmed_var_pop(x float8, cut_low float8, cut_high float8)     → float8
agg.trimmed_var_samp(x float8, cut_low float8, cut_high float8)    → float8
agg.trimmed_stddev_pop(x float8, cut_low float8, cut_high float8)  → float8
agg.trimmed_stddev_samp(x float8, cut_low float8, cut_high float8) → float8
```

截尾先去掉排序后最小的 `floor(n * cut_low)` 项、最大的 `floor(n * cut_high)` 项，再求统计量。`n` 只数非 NULL 样本。

```sql
SELECT f(x)
FROM (SELECT x, row_number() OVER (ORDER BY x) AS rn, count(*) OVER () AS n
      FROM g WHERE x IS NOT NULL) s
WHERE rn > floor(n * cut_low::float8) AND rn <= n - floor(n * cut_high::float8);
```

- 两个比例均须有限、非负，浮点和小于 1。如果按浮点乘积取整后的区间为空，返回 NULL；样本方差和样本标准差在只剩一行时也返回 NULL。
- **去掉几个按 `float8` 计算。** 100 行截 0.29 去掉的是 28 行，不是 29 行，因为 100 × 0.29 在 `float8` 里是 28.999999999999996。trimmed_aggregates 和 SciPy 的 `trim_mean` 也是这样向下取整。
- **只截一端时另一端写 0，** 例如 `agg.trimmed_avg(latency, 0, 0.01)`。

### 按位置聚合 {#vec}

```sql
agg.vec_count(a anyarray)   → bigint[]
agg.vec_sum(a int[])        → bigint[]     -- 另有 smallint[]、bigint[]、real[]、float8[]、numeric[]
agg.vec_avg(a float8[])     → float8[]
agg.vec_min(a anyarray)     → anyarray
agg.vec_max(a anyarray)     → anyarray
agg.vec_var_pop(a float8[]) → float8[]     -- 另有 vec_var_samp、vec_stddev_pop、vec_stddev_samp
agg.vec_weighted_avg(a float8[], w float8[])      → float8[]
agg.vec_max_by(a anyarray, key anycompatible)     → anyarray
agg.vec_min_by(a anyarray, key anycompatible)     → anyarray
```

`i` 为从 1 开始的位置，`ai = array_lower(a, 1) + (i - 1)`，`wi = array_lower(w, 1) + (i - 1)`。例如 `'[0:1]={10,20}'::int[]` 的第一个位置取下标 0，得到 10。

```sql
(agg.vec_f(a))[i] = f(a[ai]) FILTER (WHERE a[ai] IS DISTINCT FROM NULL)
```

`vec_weighted_avg(a, w)` 的第 `i` 项等于 `agg.weighted_avg(a[ai], w[wi])`。`vec_max_by` 的对应式是 `agg.max_by(a[ai], key) FILTER (WHERE a[ai] IS DISTINCT FROM NULL)`，逐位置取最大有效键上的非空元素。

- 非空输入必须一维。整组内数组宽度相同，包括非 NULL 的空数组（宽 0）；有权重时，值向量与权重向量也要等宽。不同下界按位置配对。
- **位置按元素的先后数，不看下标从几开始。** 结果的下标从 1 开始，长度等于输入的长度。输入都是空数组时结果是空数组。
- **为 NULL 的数组不参与。** 没有数组参与时返回 NULL。
- **`vec_` 指的是 SQL 数组。** pgvector 的 `vector` 类型自带 `sum` 和 `avg`，不在这里。

### 单个数组 {#array}

**规律：数组不为 NULL 时，结果等于把它展开以后求同名的聚合。**

```sql
agg.array_f(a, p) = (SELECT f(x, p) FROM (SELECT unnest(a) AS x) AS elements)
```

`f` 是内核或本库聚合，`p` 是该调用需要的参数；把 `unnest(a)` 放在 SELECT 列中可将复合元素保留为一个值。多维数组按存储顺序展开。两数组均非 NULL 时，先核对 `cardinality(a) = cardinality(w)`，再按存储顺序逐对处理，避免多数组 `unnest` 在短侧补 NULL。需要转换的元素先按签名转为 `float8`。对只有 B-tree 运算符类、没有同型 `min/max` 聚合的元素，参考式跳过整体 NULL 后用 `ORDER BY x ASC/DESC LIMIT 1`。[func-array.sgml:586–627](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/func/func-array.sgml#L586-L627)

| 对应的聚合 | `array_` 函数 | 参数与返回 |
| --- | --- | --- |
| 内核的基本聚合 | `array_count`、`array_sum`、`array_avg`、`array_min`、`array_max`、`array_var_samp`、`array_var_pop`、`array_stddev_samp`、`array_stddev_pop` | 见[类型](#rule-types) |
| 次序统计 | `array_quantile_disc(a, q)`、`array_quantile_cont(a, q)`、`array_median`、`array_mad` | `q` 可以是数组。后三个只接受 `float8[]` |
| 频次 | `array_count_distinct`、`array_most_common` | |
| 偏度与峰度 | `array_skewness_samp`、`array_skewness_pop`、`array_kurtosis_samp`、`array_kurtosis_pop` | `float8` |
| 直方图 | `array_histogram(a float8[], lo float8, hi float8, n integer)` | 返回 `bigint[]`，逐元素沿用一维直方图的 NaN、桶号和预算规则 |
| 带权重 | `array_weighted_avg(a, w)`、`array_weighted_var_pop`、`array_weighted_stddev_pop`、`array_weighted_quantile_disc(a, w, q)` | |

`array_count(a)` 是非 NULL 元素的个数，对空数组返回 0。它与 `cardinality(a)` 的差别是不计 NULL 元素。

第 5 环的 24 个名称、32 个标量签名统一使用本页[状态预算](#settings)。所有入口均为 `STABLE STRICT`，包括固定大小的计数状态。非 NULL 常量数组也在执行语句时按当前额度准入。按元素扫描能省去相关子查询在外层各行的重复求值；收益由基准测量。

## 算例 {#example}

以下表格保留 2026-12-01 在 18.7 上用参考 SQL 算出的结果。涉及新增的边界或本轮签名变更的例子另在各自的接口条款给出。

```sql
CREATE TABLE obs(id int, ts timestamptz, x float8, w float8, tag text);
INSERT INTO obs VALUES
  (1, '2026-11-03 09:00+00', 10,   1, 'a'),
  (2, '2026-11-03 09:05+00', 10,   2, 'b'),
  (3, '2026-11-03 09:10+00', 20,   1, 'a'),
  (4, '2026-11-03 09:15+00', 40,   3, NULL),
  (5, '2026-11-03 09:20+00', 40,   1, 'c'),
  (6, '2026-11-03 09:25+00', NULL, 5, 'c'),
  (7, '2026-11-03 09:30+00', 70,   0, 'b'),
  (8, '2026-11-03 09:35+00', 90,   2, NULL);
```

| 调用 | 结果 | 说明 |
| --- | --- | --- |
| `agg.max_by(tag, ts)` | NULL | 最后一行的 `tag` 是 NULL |
| `agg.max_by(tag, ts) FILTER (WHERE tag IS NOT NULL)` | `b` | 最后一个非空的 `tag` |
| `agg.max_by(id, x, 2)` | `{8,7}` | 第 1 环，取 `x` 最大的两行。第 6 行的 `x` 为 NULL，不参与 |
| `agg.min_by(tag, x)` | `a` 或 `b` | 第 1、2 行的 `x` 并列最小 |
| `agg.quantile_disc(x, 0.5)` | 40 | |
| `agg.median(x)` | 40 | 七个样本的中间一个 |
| `agg.quantile_cont(x, ARRAY[0.25, 0.5, 0.9])` | `{15,40,78}` | |
| `agg.mad(x)` | 30 | 各值到 40 的距离是 0、0、20、30、30、30、50 |
| `agg.count_distinct(x)` | 5 | |
| `agg.set_agg(x)` | `{10,20,40,70,90}` | |
| `agg.most_common(x)` | 10 | 10 和 40 各出现两次，取小的 |
| `agg.skewness_pop(x)`、`agg.skewness_samp(x)` | 0.568211、0.736485 | |
| `agg.kurtosis_pop(x)`、`agg.kurtosis_samp(x)` | −1.026786、−0.664286 | |
| `agg.histogram(x, 0, 80, 4)` | `{0,2,1,2,1,1}` | 最后一个 1 是 90，落在上界之外 |
| `agg.weighted_avg(x, w)` | 39 | 第 7 行权重为 0，不参与 |
| `agg.weighted_var_pop(x, w)` | 809 | 权重之和是 10 |
| `agg.weighted_quantile_disc(x, w, 0.5)` | 40 | |
| `agg.trimmed_avg(x, 0.2, 0.2)` | 36 | `floor(7 × 0.2) = 1`，两端各去掉一个 |
| `agg.trimmed_var_samp(x, 0.2, 0.2)` | 530 | |

加权的三个结果用两种办法各算了一遍，按公式和按“每行重复 `w` 次”，数字相同。

```sql
CREATE TABLE v(id int, ts int, a int[]);
INSERT INTO v VALUES (1, 1, '{1,10,NULL}'), (2, 2, '{2,NULL,NULL}'), (3, 3, '{6,30,NULL}'), (4, 4, NULL);
```

| 调用 | 结果 |
| --- | --- |
| `agg.vec_sum(a)` | `{9,40,NULL}` |
| `agg.vec_avg(a)` | `{3,20,NULL}` |
| `agg.vec_count(a)` | `{3,2,0}` |
| `agg.vec_max(a)` | `{6,30,NULL}` |
| `agg.vec_var_samp(a)` | `{7,200,NULL}` |
| `agg.vec_max_by(a, ts)` | `{6,30,NULL}` |
| `agg.array_sum('{3,1,NULL,8}'::int[])`、`agg.array_avg(…)`、`agg.array_count(…)` | 12、4、3 |
| `agg.array_median('{3,1,NULL,8}'::int[])` | 3 |
| `agg.array_sum('{}'::int[])`、`agg.array_count('{}'::int[])` | NULL、0 |

## 配置参数 {#settings}

| 参数 | 类型与默认值 | 生效范围 |
| --- | --- | --- |
| `agg.max_state_mem` | `integer`，`GUC_UNIT_KB`，初值 262144 kB，SQL 写 `'256MB'` | `PGC_SUSET`。每个聚合实例的每组、每个 worker、每个活动窗口状态及每次数组标量调用各用一份预算。扩容前计入转移、合并、收发、临时副本和终结的同时存活字节，超限报 `54000`。 |
{.fields}

超级用户或持该参数 `SET` 权限的角色均可调高、调低，例如用 `GRANT SET ON PARAMETER agg.max_state_mem TO analyst` 授权。每条语句按执行时的预算准入，状态建立时固定该次额度。多个状态可同时达到各自限额，`work_mem` 与 HashAgg 落盘都不提供查询总内存硬上限。[角色默认与资源边界](/zh/spec/pg_agg/architecture/#memory)

## 核对过什么 {#verified}

**0.6.0 成品。** 六环分别通过开发验收。`pg_agg/ACCEPTANCE.md` 按环保存真实查询、参考值、错误与计划、升级和配对计时。2026-12-02 在 Debian 13 arm64 再次实装 PG 15–19，各版均为 51 个聚合、32 个数组标量签名。第 0 环的三个窗口场景继续执行[配对测量与 2 倍门槛](/zh/spec/pg_agg/architecture/#queries)。

**2026-12-02，PG 18.7 旧命名方案的签名桩。** 四个扩展共 159 个公开签名，其中 `pg_agg` 的六环 83 个全部在同一 `agg` 模式建成。326 种搜索路径 × 3,381 种调用写法，共 1,102,206 次解析；在这个矩阵中，同一写法成功绑定不同对象的次数为 0，含原有的 242 种反例。桩体返回 NULL，测量的是解析目标和 SQLSTATE。原始 `~/tmp/ext-site/review-collection-convergence-codex-20261202/resolution.log` 第 1–12 行，逐项结果在同目录 `resolution.tsv.gz`。[共同验收记录](/zh/spec/extension-design/#sql)

| 新桩调用（PG 18.7） | 解析结果 |
| --- | --- |
| `agg.histogram(1::float8,0::float8,8::float8,4::integer)` | 命中四参一维签名；同位置改绑 `bigint` 得 `42883`。多维的第四参为 `integer[]` |
| `agg.array_histogram(n=>4,a=>ARRAY[1::float8],hi=>8::float8,lo=>0::float8)` | 乱序命名实参命中桶数为 `integer` 的数组标量 |
| `agg.median(x=>1)` 与 `agg.median(x=>1) OVER ()` | 前者 `0A000`，后者命中 `agg.median(double precision)` |

**2026-12-01，PG 18.7 历史桩和参考 SQL。** 下表保留旧桩的测量。其直方图桶数为 `bigint` / `bigint[]`，聚合未声明形参名，数组标量标为 `IMMUTABLE`。原始脚本与输出在 `~/tmp/ext-site/pg_agg-claude-20261201/api/`。此表仅记录原型，成品结果见本节开头的验收账本。

| 核对的内容 | 结果 |
| --- | --- |
| 83 个签名能否在同一个 schema 里共存 | 51 个聚合签名和 32 个标量函数签名全部建成，没有冲突 |
| 与内核重名 | 与 PG 15.0 至 19.0 各大版本和 `master` 的 `pg_proc.dat` 比对，60 个名字没有重名。只实跑了 18.7 |
| 在历史桩的搜索路径中加入 `agg` 并省略限定名 | 测试调用命中 `agg` 中的桩；共存的旧扩展须另按实际搜索路径判断 |
| 整数、`bigint`、`numeric`、`real` 列传给 `float8` 一组 | 都解析到 `float8`。`interval` 列和两个时间戳之差解析到 `interval`。`time` 列也解析到 `interval`，内核的 `percentile_cont` 同样如此 |
| `q` 传数值字面量、`numeric[]` 数组 | 字面量解析到标量重载，数组解析到数组重载 |
| `q` 传没有标类型的 `$1` | `x` 是数值类型时解析到标量重载。`x` 是文本、日期、时间戳或枚举时报 `is not unique`，内核的 `percentile_disc` 有同样的问题，要写 `$1::float8` |
| `q` 传没有标类型的 `'{0.5,0.9}'` | 报 `invalid input syntax for type double precision`，内核同样，要写 `::float8[]` |
| 原桩 `n` 传 `int` 字面量、`int` 列、`bigint` 列、未知类型的 `$1` | 解析到当时的 `bigint` 重载；第 1 环的两个前 n 重载沿用该类型。新版直方图的 `integer` 与 `bigint` 绑定结果见上表 |
| `vec_sum`、`array_sum` 的六种输入 | 返回类型与内核 `sum` 相同 |
| `int[]`、`numeric[]`、`real[]` 传给 `float8[]` 参数 | 隐式转换成立 |
| 没有标类型的数组字面量和 `$1` 传给 `array_median`、`array_quantile_cont` | 能解析。初稿给这两个函数加了 `interval[]` 重载，结果变成 `is not unique`，所以撤掉了 |
| 分组调用的 `DISTINCT`、窗口调用与 `FILTER` | 已测组合解析通过。窗口聚合内的 `DISTINCT` 或 `ORDER BY` 仍由解析器拒绝 |
| 设计为兼容的两个不同聚合，共用转移函数 | 分组测试合计三次转移，同样两个窗口调用合计六次 |
| 行值的 NULL 判断 | `ROW(1, NULL) IS DISTINCT FROM NULL` 为真，`IS NOT NULL` 为假。`set_agg` 的参考 SQL 对三个不同的行值给出 3 个元素，与 `count(DISTINCT …)` 相同 |
| 算例里的每个数字 | 由参考 SQL 算出 |

2026-12-01 的独立评审还用 `api-review/` 复算了以上算例。历史数据集上，样本偏度和峰度与 Excel 的 `SKEW`、`KURT` 对齐；402 组随机数据的加权均值、总体方差和分位与按整数权重展开一致，分位覆盖 17 个 q（含 0、1 及并列）。截尾比例之和小于 1 的试验覆盖至 2000 行，均至少留下一个样本。这些记录来自当时的参考 SQL，未测本次修订的实现。

正式实现仍需覆盖以下项目。

- 任何函数的实际行为。等式两边的一致要等实现以后用随机数据差分。
- PG 15–17 和 19 上的新接口解析及运行结果。内核源码以 `REL_19_0` 固定核对，函数命名另与各版本目录比对。
- 两个文本参数各有不同的非默认排序规则时的报错。
- 带 `ROW(...)` 键时的并行收发、record typmod 和回调安全性，见[架构方案](/zh/spec/pg_agg/architecture/#composability)。
- 各引擎的函数由一轮文档核对确认，Spark、Trino 和 DuckDB 的偏度、峰度口径读的是源码，没有实跑。

## 没有采用的设计 {#rejected}

| 设计 | 没有采用的原因 |
| --- | --- |
| 有序集语法，`agg.quantile_cont(0.5) WITHIN GROUP (ORDER BY x)` | 有序聚合阻止本层哈希分组和部分聚合；有序集不能直接作窗口聚合 |
| 沿用 `mode` 和 `percentile_cont` | 在默认搜索路径中可能命中同签名的有序集聚合，见[命名](#rule-naming) |
| 重载内核的名字。trimmed_aggregates 把截尾均值叫 `avg(x, lo, hi)` | 同名函数的含义随参数个数变化，读 SQL 的人要去数参数。内核将来给 `avg` 加参数时会冲突 |
| 权重作为可选的末位参数，如 `quantile_cont(x, q, w)` | `w` 逐行变化，`q` 是常量，放在一起违反参数顺序。`(x, q)` 和 `(x, w)` 都是两个 `float8`，无法区分 |
| 不带后缀的 `skewness`、`kurtosis`、`variance` | 各引擎的默认估计量不一致，见[各家引擎的叫法](#engines) |
| 加权样本方差与标准差 | 重复计数权重、可靠性权重、有效样本量的分母不同。调用者须先确定估计口径，[见加权公式](#weighted) |
| 一次返回多个统计量的复合聚合 | 对相容输入、支持函数与可共享终结函数，分组层可共用状态，见[可组合性](#rule-composable) |
| 可变参数的键，`max_by(v, k1, k2)` | 第 1 环的两个三参重载都将第三个位置留给 `n`，与 DuckDB、Snowflake、Spark 一致。`ROW(k1, k2)` 已经能表达复合键 |
| `q` 用 0 到 100 的百分数 | 内核分位用 0 到 1，迁移百分数时写 `p / 100.0` |
| “算出来”的统计量按输入类型返回 `numeric` | 平均值和插值分位在十进制下也要舍入，换不来精确。这一条现在就要定：以后再给 `quantile_cont` 加 `numeric` 重载，已有的 `quantile_cont(numeric_col, 0.5)` 会从返回 `float8` 变成返回 `numeric` |
| `vec_` 遇到长度不同的数组自动补 NULL | 维数不同通常是上游的错误，悄悄算下去更难发现 |
| 一个通用的 `array_reduce(a, 'median')` | 返回类型随聚合而变，SQL 的函数签名表达不了 |
| `first`、`last` | 暗示有一个默认顺序，见[架构方案](/zh/spec/pg_agg/architecture/#first-row) |

## 各家引擎的叫法 {#engines}

2026 年 12 月 1 日读各家当前文档，文档没有写明的读了源码。空格表示没有对应函数，或没有核对。

| 概念 | 本稿 | DuckDB 2.0 | Snowflake | Spark 4.3 | Trino 484 | ClickHouse |
| --- | --- | --- | --- | --- | --- | --- |
| 按键取值 | `max_by(v, k)` | `arg_max`，别名 `max_by` | `MAX_BY` | `max_by` | `max_by` | `argMax` |
| 取前 n 个（本稿第 1 环） | `max_by(v, k, n)` | `arg_max(arg, val, n)` | `MAX_BY(…, n)` | `max_by(x, y, k)` | `max_by(x, y, n)` | |
| 值为 NULL 的行 | 保留 | 跳过，另有 `arg_max_null` 保留 | 只说明跳过 NULL 键 | 只说明跳过 NULL 键 | 保留（源码） | 跳过 |
| 插值分位 | `quantile_cont(x, q)` | `quantile_cont(x, pos)`，`pos` 可为列表 | | `percentile(col, p)`，`p` 可为数组 | | |
| 中位数 | `median` | `median` | `MEDIAN` | `median` | | |
| 中位数绝对偏差 | `mad` | `mad` | | | | |
| 众数 | `most_common` | `mode` | `MODE` | `mode` | | |
| 偏度 | `skewness_samp`、`skewness_pop` | `skewness`，样本 | `SKEW`，样本 | `skewness`，总体 | `skewness`，总体 | `skewSamp`、`skewPop` |
| 峰度 | `kurtosis_samp`、`kurtosis_pop`，超额 | `kurtosis` 样本、`kurtosis_pop`，都是超额 | `KURTOSIS`，样本超额 | `kurtosis`，总体超额 | `kurtosis`，样本超额 | `kurtSamp`、`kurtPop`，不减 3 |
| 加权平均 | `weighted_avg` | `weighted_avg` | | | | `avgWeighted` |
| 去重数组 | `set_agg` | | `ARRAY_UNIQUE_AGG` | `collect_set` | | `groupUniqArray` |
| 单个数组上求聚合 | `array_f(a)` | `list_f(l)`、`list_aggregate` | `ARRAY_MAX`、`ARRAY_MIN` | `array_max`、`array_min` | `array_max`、`array_min` | `arrayReduce` |
| 按位置跨行聚合 | `vec_f(a)` | | | | | `-ForEach` 组合器 |

几点说明：

- **`_samp` 与 `_pop` 的写法取自 Oracle** 的 `SKEWNESS_POP`、`SKEWNESS_SAMP`、`KURTOSIS_POP`、`KURTOSIS_SAMP`，也与内核的 `var_samp`、`var_pop` 一致。
- **偏度和峰度的默认口径各家不同，同一家内部也不统一。** Trino 的偏度是总体估计，峰度是样本估计。ClickHouse 的峰度不减 3。这是命名规则第 4 条的依据。
- **`set_agg` 这个名字来自 Presto。** Presto 的 `set_agg` 保留 NULL，本稿不保留，这样它与 `count_distinct` 才对得上。Snowflake 的 `ARRAY_UNIQUE_AGG` 也不保留。
- 一维 `histogram(float8, float8, float8, integer)` 与 TimescaleDB 2.32.1 同签名，同库示例写 `agg.histogram`。两者的结果类型和反向边界规则见[等宽直方图](#histogram)。
- **`mad` 只有 DuckDB 有同名函数。** 定义与本稿相同。

[DuckDB 聚合函数](https://duckdb.org/docs/2.0/sql/functions/aggregates.html) · [DuckDB 列表函数](https://duckdb.org/docs/2.0/sql/functions/list.html) · [Snowflake SKEW](https://docs.snowflake.com/en/sql-reference/functions/skew) · [Snowflake KURTOSIS](https://docs.snowflake.com/en/sql-reference/functions/kurtosis) · [Snowflake ARRAY_UNIQUE_AGG](https://docs.snowflake.com/en/sql-reference/functions/array_unique_agg) · [Spark 聚合函数](https://spark.apache.org/docs/latest/api/sql/agg-functions/) · [Trino 聚合函数](https://trino.io/docs/current/functions/aggregate.html) · [Presto 聚合函数](https://github.com/prestodb/presto/blob/master/presto-docs/src/main/sphinx/functions/aggregate.rst) · [ClickHouse kurtPop](https://clickhouse.com/docs/reference/functions/aggregate-functions/kurtPop) · [ClickHouse 组合器](https://clickhouse.com/docs/sql-reference/aggregate-functions/combinators) · [Oracle SKEWNESS_POP](https://docs.oracle.com/en/database/oracle/oracle-database/26/sqlrf/SKEWNESS_POP.html) · [TimescaleDB histogram](https://www.tigerdata.com/docs/reference/timescaledb/hyperfunctions/distribution-analysis/histogram) · [Excel XIRR](https://support.microsoft.com/en-us/office/xirr-function-de1242ec-6477-445b-b11b-a303ad9adc9d) · [SciPy trim_mean](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.trim_mean.html)

## 留出的位置 {#reserved}

下列是可以独立评审的新增名称或元数。将来增加重载时仍须在目标 schema 与第三方共存条件下核对未定型实参、短调用和未知绑定参数。哈希指纹聚合不进首版，字典训练由压缩扩展负责，PG 15–18 的窗口空值语法保留在专用窗口扩展。[架构边界](/zh/spec/pg_agg/architecture/#scope-never)

| 位置 | 加进来的样子 | 现在不做的原因 |
| --- | --- | --- |
| [总表](#overview)里空着的格子 | `vec_skewness_pop`、`weighted_most_common`、`array_set_agg` 等。多数格子的定义由规律直接给出，少数不能，例如加权的插值分位在非整数权重下有多种定义 | 名单里的来源没有，也没有人提过 |
| 出现次数最多的 n 个值 | `most_common(x, n)` 返回数组，返回形态与第 1 环的 `max_by(v, k, n)` 相同 | 同上 |
| 不等宽的直方图 | `histogram(x, thresholds)`，两个参数，对应内核的 `width_bucket(operand, thresholds)` | 同上 |
| 数组类型的值取前 n 个 | `max_by(value anyarray, key, n)` 返回高一维的数组，同 `array_agg(anyarray)`。现在这样调用是“函数不存在” | 要求各行的数组同形，用得少 |
| 时间加权平均 | 一个新的名字，与 `xirr` 同一类状态 | 名单里的来源没有。上一版方案把它列在第 3 环，现在撤下 |

正数的几何平均可写 `exp(avg(ln(x::float8)))`。非零数的调和平均可写 `count(x)::float8 / nullif(sum(1.0::float8 / x), 0)`，含零样本的处理须由调用方另外规定。将这两个聚合表达式用于窗口时，`OVER` 写在每个聚合调用上。

## 旧函数对照 {#mapping}

表中按旧包版本给出具体调用的迁移条件。按 11 个已打包来源计算，首发整包可替代 **0/11**，3 包有条件、8 包缺覆盖；六环交付后为 0 整包、6 条件、5 缺。至少一项能力有去向的来源为 **11/11**。另 7 个未打包项目单列，不计入分母。[逐包判定](/zh/spec/pg_agg/architecture/#legacy)

### 第 0 环的来源 {#mapping-ring0}

| 旧函数 | 新写法 | 差别 |
| --- | --- | --- |
| first_last_agg `first(v ORDER BY k)` | `agg.min_by(v,k) FILTER (WHERE v IS DISTINCT FROM NULL)` | 限键非空且顺序、collation 和并列约定一致。含空键、混向多键时，按原 ORDER BY 筛出整体非空载荷再取首行 |
| first_last_agg `last(v ORDER BY k)` | `agg.max_by(v,k) FILTER (WHERE v IS DISTINCT FROM NULL)` | 同上。若用 LIMIT 1 保留旧尾行，反转原排序各列及其 NULLS FIRST/LAST；无显式顺序的调用无固定胜出行 |
| argm `argmax(v,k1,k2)`、`argmin` | 最大键传 `ROW(k1 IS DISTINCT FROM NULL,k1,k2 IS DISTINCT FROM NULL,k2)`，最小键把两个布尔标志分别改成 `NOT (ki IS DISTINCT FROM NULL)` | 两个方向均逐列优先选非 NULL，当前列同为 NULL 再看下一列。直接丢弃含 NULL 的行会改变结果，完全并列时旧版保留已有候选。[argm · argm.c:257–282](https://github.com/bashtanov/argm/blob/ea0306d784dc4a86f5ba18ff7466782eb020619a/argm.c#L257-L282) |
| argm `anyold(v)` | PG 16+ 用 `pg_catalog.any_value(v)`，PG 15 对每组用 `(SELECT v FROM g WHERE v IS DISTINCT FROM NULL LIMIT 1)` | 取任意整体非空值，没有候选返回 NULL；适用于没有 `min` 的类型 |
| quantile 1.1.8 `quantile(x,q)`，标量或数组 q | `agg.quantile_disc(x,q)` | 限固定有效 q 和旧、新比较器可比的样本。旧版按首个非空样本固定 q，float8 的旧 C 比较器对 NaN 不构成 PG 总序。[quantile · quantile.c:193–224](https://github.com/tvondra/quantile/blob/83ce53d3c985d82cf18795e5a4b4a15cb140f922/quantile.c#L193-L224) · [quantile · quantile.c:928–933](https://github.com/tvondra/quantile/blob/83ce53d3c985d82cf18795e5a4b4a15cb140f922/quantile.c#L928-L933) |
| lower_quantile 1.0.3 `lower_quantile(x,q)` | 使用下方按左端点取样的 SQL | x 为 `float8`；q 为 `float8`、`numeric`、`float8[]` 或 `numeric[]`。旧包和内核离散分位的名次公式不同 |
| count_distinct 3.0.2 `count_distinct(x)` | `NULLIF(agg.count_distinct(x),0)`；纯内核用 `NULLIF(count(DISTINCT x),0)` | 旧空状态为 NULL。旧版仅支持定长按值传递类型，逐字节去重会把 ±0 分开 |
| 同包 `array_agg_distinct(x)` | 第 0 环用 `coalesce(array_agg(DISTINCT x ORDER BY x) FILTER (WHERE x IS DISTINCT FROM NULL), '{}'::integer[])`，示例 x 为 integer；第 1 环可用 `coalesce(agg.set_agg(x),'{}'::integer[])` | 空数组须带原元素类型。新结果按 SQL 升序，不能恢复旧位表示或旧数组顺序 |
| 同包 `count_distinct_elements(a)`、`array_agg_distinct_elements(a)` | 保留原分组再侧向展开，分别计数或收集，见下例 | 空组、SQL NULL 数组、空数组和全 NULL 元素组均须保留；若原组来自维表，先保留该维表的外连接 |

**lower_quantile 的标量和数组。** 令 `g(x)` 为当前组，`$1` 为标量 q，`$2` 为数组 q。下面按非空样本的 `float8` 升序只排序一次。适用域为固定、有限、在 [0,1] 内的 q；数组示例限非空一维且无 NULL 元素，包含重复 q 时保留原次序。旧 C 读取首个有效样本的参数，按扁平位置构造一维输出，NaN 样本的旧比较器不具有内核的全序。异常输入、变化的 q 不据此承诺整包可替代。[lower_quantile · lower_quantile--1.0.0.sql:32–54](https://github.com/tvondra/lower_quantile/blob/0590189f9f3fa61189e625ea321243e3066e4792/sql/lower_quantile--1.0.0.sql#L32-L54) · [lower_quantile · lower_quantile.c:389–422](https://github.com/tvondra/lower_quantile/blob/0590189f9f3fa61189e625ea321243e3066e4792/lower_quantile.c#L389-L422) · [lower_quantile · lower_quantile.c:557–596](https://github.com/tvondra/lower_quantile/blob/0590189f9f3fa61189e625ea321243e3066e4792/lower_quantile.c#L557-L596)

```sql
WITH samples AS (
  SELECT array_agg(x ORDER BY x) FILTER (WHERE x IS NOT NULL) AS s FROM g
), sized AS (
  SELECT s, cardinality(s) AS n FROM samples
)
SELECT s[1 + floor((n - 1) * $1::float8)::integer] AS scalar_result,
       CASE WHEN n IS NULL THEN NULL::float8[]
            ELSE ARRAY(SELECT s[1 + floor((n - 1) * u.q)::integer]
                       FROM unnest($2::float8[]) WITH ORDINALITY AS u(q, ord)
                       ORDER BY u.ord) END AS array_result
FROM sized;
```

**count_distinct 的元素入口。** 给定原关系 `src(group_id, a integer[])`，下式保留原有的组和旧版空状态。若原查询按一张组维表保留没有源行的组，先从该维表左连接 `src`，再做同样的侧向展开。没有分组键的全表聚合省略 `GROUP BY`。第 1 环后可用 `agg.set_agg(e)` 替换数组聚合并保留相同的 `coalesce`。依赖按位去重的调用仍需原实现。[count_distinct · count_distinct.c:275–306](https://github.com/tvondra/count_distinct/blob/ca86eff0417ea1e4d74655d192d3397d2be96b6d/count_distinct.c#L275-L306) · [count_distinct · count_distinct.c:516–550](https://github.com/tvondra/count_distinct/blob/ca86eff0417ea1e4d74655d192d3397d2be96b6d/count_distinct.c#L516-L550) · [count_distinct · count_distinct.c:563–571](https://github.com/tvondra/count_distinct/blob/ca86eff0417ea1e4d74655d192d3397d2be96b6d/count_distinct.c#L563-L571)

```sql
SELECT src.group_id, NULLIF(count(DISTINCT u.e), 0) AS old_count,
       coalesce(array_agg(DISTINCT u.e ORDER BY u.e)
                FILTER (WHERE u.e IS DISTINCT FROM NULL), '{}'::integer[]) AS old_empty_array
FROM src LEFT JOIN LATERAL unnest(src.a) AS u(e) ON true
GROUP BY src.group_id;
```

### 第 1 到 3 环的来源 {#mapping-ring1}

| 旧函数 | 新写法 | 差别 |
| --- | --- | --- |
| trimmed_aggregates 2.0.0-dev `avg(x,lo,hi)` | `agg.trimmed_avg(x,lo,hi)` | 新结果为 `float8`，旧 numeric 的精度应单独保留。固定提交对截尾比例之和 ≥ 1 也会报错 |
| 同包 `var`、`var_pop`、`var_samp`、`stddev`、`stddev_pop`、`stddev_samp`，各三个参数 | 带后缀按后缀迁移；旧 `var` → `agg.trimmed_var_pop`，旧 `stddev` → `agg.trimmed_stddev_pop` | 两个旧别名按总体分母。输入 1、3 且不截尾时旧 var=1，误换成样本方差会得 2。[旧计算](https://github.com/tvondra/trimmed_aggregates/blob/bc8c1918f5d21885378cabbd070cb1b8eea02e5f/trimmed_aggregates.c#L1215-L1229) |
| 同包 `trimmed(x,lo,hi)`，七元数组 | 按原槽次序组装均值、总体方差、样本方差、总体方差、总体标准差、样本标准差、总体标准差 | 旧两个总体槽有不同浮点计算路径；如需重现原舍入或 numeric，请保留旧算法。新分组调用仅在状态相容时共享 |
| first_last `first(v ORDER BY k)`、`last(v ORDER BY k)` | 第 0 环的二参 `agg.min_by(v,k)` 或 `agg.max_by(v,k)`，附 `FILTER (WHERE v IS DISTINCT FROM NULL)` | 限键非空且次序一致；否则采用保留原键、空值与并列次序的首尾 SQL |
| first_last `first(v,n ORDER BY k)`、`last(v,n ORDER BY k)` | 第 1 环的三参 `agg.min_by(v,k,n)` 取头段；三参 `agg.max_by(v,k,n)` 取尾段后反转结果，恢复原 ASC 顺序 | 限固定正 n、非 NULL 键和唯一顺序。k=1,2,3、n=2 时旧 last 得 {2,3}，三参 max_by 得 {3,2}。旧初态为空数组，空组须显式 coalesce；NULL 载荷、变化 n 与非正 n 另核。[PGXN 0.1.1 安装 SQL](https://api.pgxn.org/src/first_last/first_last-0.1.1/first_last--0.1.1.sql) |
| pg_median `median(x)` | 奇数样本可按有序中项取原类型；偶数样本若要保留旧结果须按原类型运算 | int 1、2 旧结果 1，新 `agg.median` 为 1.5；偶数文本在旧版因缺算术运算符而报错，改离散分位会掩盖错误。[median · median.c:245–269](https://github.com/za-arthur/pg_median/blob/0a43525499153317020d8cd71f8c3258c2f34fc5/median.c#L245-L269) |
| pg_median_utils `rolling_median(x,n)` | `CASE WHEN count(*) OVER w = n AND count(x) OVER w = n THEN agg.median(x) OVER w END`，例如 n=5 时 `w` 取唯一顺序的 `ROWS BETWEEN 4 PRECEDING AND CURRENT ROW` | 旧版使用含当前行的完整窗口，n 为固定奇数且 ≥3。开头不足 n 行或窗口含 NULL 返回 NULL；同样须核对旧类型。[pg_median_utils · rolling_median.c:18–50](https://github.com/greenape/pg_median_utils/blob/f457fe5eb85376fb81f5c8e0ccdab517bcc5012f/src/rolling_median.c#L18-L50) |
| pg_median_utils `median_filter`、`iterated_median_filter`、`backfilled_rolling_median`、`rolling_median_impute` | 不带过来 | 信号处理和插补，不是聚合 |
| extra_window_functions 2.0 `most_common(x)` | 仅在无平票、或接受平票取最小值时改 `agg.most_common(x) OVER w` | 帧序 1、2、2、1 时，旧实现先把 2 的计数推到 2，再遇同票仍保留 2；新合同返回 1。其余 27 个专用窗口签名单列。[extra_window_functions · extra_window_functions.c:893–923](https://github.com/xocolatl/extra_window_functions/blob/6dddea4f8349c9b95df10fdd48a3bb5cc830c4c7/extra_window_functions.c#L893-L923) |
| weighted_mean `weighted_mean(x,w)` | 接受二进制浮点精度时用 `agg.weighted_avg(x,w)` | 旧为 numeric，空状态或总权重 0 返回 numeric 0；需要原行为时保留 numeric 分子、分母及零分支 |
| weighted_stats `weighted_mean(x,w)` | `agg.weighted_avg(x,w)` | 旧有 numeric、float4、float8 三组，新函数统一返回 float8；按原类型核对精度与零权重 |
| weighted_stats `weighted_stddev_samp(x,w)` | `CASE WHEN k > 1 THEN sqrt(agg.weighted_var_pop(x,w) * k::float8 / (k-1)) END` | k 仅数有效样本的非零权重。旧样本校正按行数；先校验权重及 k，再计算，新入口的 NULL 与精度另核 |
| pg_running_stats `running_stats(x)` 的八个字段 | `count(x)`、`avg(x)`、`var_samp(x)`、`stddev_samp(x)`、`agg.skewness_pop(x)`、`agg.kurtosis_pop(x)`、`min(x)`、`max(x)` | 样本不足或方差为 0 时旧版返回 0，新版返回 NULL |
| pg_running_stats `rstat_state`、`rstat_state_merge`、`rstat_state_result` | 不带过来 | 可存储的中间状态，在[大边界](/zh/spec/pg_agg/architecture/#boundary)之外 |
| financial `xirr(amount,ts)`、`xirr(amount,ts,guess)` | 在业务规定的时区取日期，例如 `agg.xirr(amount,(ts AT TIME ZONE 'UTC')::date,guess)` | 旧版按微秒计时，NULL 金额或时间报错、初猜仅首行取值、省略时估算。新版跳过空数据、同日净额合并、默认 0.1，按[固定牛顿迭代规则](#xirr)选根；要求保留日内现金流的应用继续使用旧包 |

### 第 4 环的来源 {#mapping-ring4}

| 旧函数 | 新写法 | 差别 |
| --- | --- | --- |
| aggs_for_vecs `vec_to_count`、`vec_to_min`、`vec_to_max` | `agg.vec_count`、`agg.vec_min`、`agg.vec_max` | 按原元素类型、等宽一维有效向量逐位置比对；新规则明确允许宽度为 0 的数组，并规定输入下界和空位置 |
| aggs_for_vecs `vec_to_sum` | `agg.vec_sum` | 返回类型按内核 `sum` 提升，旧版与输入同类型 |
| aggs_for_vecs `vec_to_mean`、`vec_to_var_samp`、`vec_to_weighted_mean` | `agg.vec_avg`、`agg.vec_var_samp`、`agg.vec_weighted_avg` | 三种旧 `numeric[]` 路径均返回 `numeric[]`，新结果均为 `float8[]`；依赖十进制精度或已发布视图列类型时保留旧实现或迁移依赖。[aggs_for_vecs · aggs_for_vecs--1.4.1.sql:456–473](https://github.com/pjungwir/aggs_for_vecs/blob/f6fae16ec1fbbfbb64254464609ecf481021e574/aggs_for_vecs--1.4.1.sql#L456-L473) · [aggs_for_vecs · aggs_for_vecs--1.4.1.sql:574–591](https://github.com/pjungwir/aggs_for_vecs/blob/f6fae16ec1fbbfbb64254464609ecf481021e574/aggs_for_vecs--1.4.1.sql#L574-L591) · [aggs_for_vecs · aggs_for_vecs--1.4.1.sql:694–709](https://github.com/pjungwir/aggs_for_vecs/blob/f6fae16ec1fbbfbb64254464609ecf481021e574/aggs_for_vecs--1.4.1.sql#L694-L709) |
| aggs_for_vecs `vec_to_first(a ORDER BY k)`、`vec_to_last(a ORDER BY k)` | `agg.vec_min_by(a,k)`、`agg.vec_max_by(a,k)` | 限非空键及相同的明确顺序。旧 first 跳过空数组，按位置找第一个非 NULL 元素。新实现还须按组核对宽度。[aggs_for_vecs · vec_to_first.c:35–72](https://github.com/pjungwir/aggs_for_vecs/blob/f6fae16ec1fbbfbb64254464609ecf481021e574/vec_to_first.c#L35-L72) |
| aggs_for_vecs `vec_agg_count`、`vec_agg_sum`、`vec_agg_min`、`vec_agg_max`、`vec_agg_mean` | 同上面对应的 `agg.vec_*` | 旧版用这一组名字让几个聚合共用状态 |
| aggs_for_vecs `hist_2d(x, y, x0, y0, xw, yw, xn, yn)` | `agg.histogram(ARRAY[x, y], ARRAY[x0, y0], ARRAY[x0 + xw * xn, y0 + yw * yn], ARRAY[xn, yn])` | 每一维多出首尾两个桶，元素类型是 `bigint` |
| aggs_for_vecs `hist_md(vals, indexes, starts, widths, counts)` | 同上，要哪几维就把哪几个元素取出来拼成数组 | 同上 |
| aggs_for_vecs `vec_add`、`vec_sub`、`vec_mul`、`vec_div`、`vec_pow`、`vec_elements`、`pad_vec`、`vec_coalesce`、`vec_trim_scale`、`vec_without_outliers` | 不带过来 | 数组的逐元素运算，不是聚合 |

### 第 5 环的来源 {#mapping-ring5}

| 旧函数 | 新写法 | 差别 |
| --- | --- | --- |
| aggs_for_arrays `array_to_mean`、`array_to_min`、`array_to_max`、`array_to_count` | `agg.array_avg`、`agg.array_min`、`agg.array_max`、`agg.array_count` | 以 count 为例，旧 SQL 返回 integer，SQL NULL 数组报错，空数组得 NULL，多维报错；新返回 bigint，依次为 NULL、0、多维展平计非空。[aggs_for_arrays · aggs_for_arrays--1.3.3.sql:85–94](https://github.com/pjungwir/aggs_for_arrays/blob/93e80132e012a0a4febce7acc771f6bdfb0370c1/aggs_for_arrays--1.3.3.sql#L85-L94) · [aggs_for_arrays · array_to_count.c:39–53](https://github.com/pjungwir/aggs_for_arrays/blob/93e80132e012a0a4febce7acc771f6bdfb0370c1/array_to_count.c#L39-L53) |
| aggs_for_arrays `array_to_median`、`array_to_percentile(a,p)`、`array_to_percentiles(a,ps)` | `agg.array_median(a)`、`agg.array_quantile_cont(a,p)` 或传 q 数组 | 线性插值的有效一维样本可比；需另外核对空数组、SQL NULL、形状及可转换的元素类型 |
| aggs_for_arrays 四个 `sorted_array_to_*`：median、mode、percentile、percentiles | 分别按上、下行对应的 `agg.array_*` 写法 | 新接口自己处理输入次序；mode 的平票语义仍有差别 |
| aggs_for_arrays `array_to_mode` | `agg.array_most_common` | 旧返回 double precision，并列众数取均值；新返回原元素类型，取并列最小值 |
| aggs_for_arrays `array_to_min_max` | `ARRAY[agg.array_min(a), agg.array_max(a)]` | 不设函数 |
| aggs_for_arrays `array_to_skewness`、`array_to_kurtosis` | `agg.array_skewness_pop(a)`、`agg.array_kurtosis_pop(a) + 3` | 旧版的峰度不减 3 |
| aggs_for_arrays `array_to_hist(a, start, width, n)` | `agg.array_histogram(a, start, start + width * n, n)` | 多出首尾两个桶，旧版丢弃范围之外的值 |
| aggs_for_arrays `array_to_hist_2d(xs,ys,…)` | 先验两个数组的形状和元素数，再 `SELECT agg.histogram(ARRAY[x,y], …) FROM unnest(xs,ys) AS t(x,y)` | 新结果各维包含越界桶并用 bigint 计数；旧接口的 NULL、维序、桶宽与范围要单独对照 |
| weighted_statistics `weighted_mean(v,w)` | 接受正权归一化口径时用 `agg.array_weighted_avg(v,w)` | 旧总权重小于 1 时为隐含值 0 补足权重，新算法只使用显式正权样本 |
| weighted_statistics `weighted_variance(v,w,ddof)`、`weighted_std(v,w,ddof)` | 有效输入、无隐含零且 ddof=0 时对照 `agg.array_weighted_var_pop`、`agg.array_weighted_stddev_pop` | ddof=1 的有效样本量校正与总权重小于 1 的稀疏分支另算 |
| weighted_statistics 1.0.0 `weighted_quantile(v,w,qs)`、`weighted_median(v,w)` | 若业务接受改用离散抽样，才用 `agg.array_weighted_quantile_disc(v,w,qs)`；标量中位数传 `0.5::float8` | v={10,20}、w={1,1}、qs={0.75} 时旧插值得 {15}，新品取 {20}。旧总权重小于 1 时还补隐含零；依赖插值的查询使用原算法。[weighted_statistics · weighted_statistics--1.0.0.sql:39–46](https://github.com/schmidni/pg_weighted_statistics/blob/31610bc1d17b40cadab0e0d8ca5f84f42db37e22/sql/weighted_statistics--1.0.0.sql#L39-L46) · [weighted_statistics · weighted_quantiles.c:221–243](https://github.com/schmidni/pg_weighted_statistics/blob/31610bc1d17b40cadab0e0d8ca5f84f42db37e22/src/weighted_quantiles.c#L221-L243) |
| weighted_statistics `wquantile`、`whdquantile` | 保留旧包相应算法 | 固定的 1.0.0 安装 SQL 将两者列为独立入口，分别用于加权插值和 Harrell–Davis 估计。开发或计时辅助函数不计入这七个公开统计入口。[weighted_statistics · weighted_statistics--1.0.0.sql:60–87](https://github.com/schmidni/pg_weighted_statistics/blob/31610bc1d17b40cadab0e0d8ca5f84f42db37e22/sql/weighted_statistics--1.0.0.sql#L60-L87) |
| pg_statkit `statkit_mean`、`statkit_sum`、`statkit_min`、`statkit_max`、`statkit_median`、`statkit_q2`、`statkit_mad` | `agg.array_avg`、`agg.array_sum`、`agg.array_min`、`agg.array_max`、`agg.array_median`、`agg.array_mad` | 以旧输入和返回类型核对；旧 q2 来自四分位函数，少于两项时返回 NULL。NaN、空组、数组内 NULL 分别验收 |
| pg_statkit `statkit_variance_population`、`statkit_variance_sample`、`statkit_stddev_population`、`statkit_stddev_sample` | `agg.array_var_pop`、`agg.array_var_samp`、`agg.array_stddev_pop`、`agg.array_stddev_samp` | 同上 |
| pg_statkit `statkit_percentile(a,p)` | `agg.array_quantile_cont(a,p / 100.0)` | 旧 p 为 0–100；越界或非有限 p 在旧版返回 NULL，新接口对参与样本的非法比例报错 |
| pg_statkit `statkit_q1`、`statkit_q3`、`statkit_iqr` | 新口径分别为 `agg.array_quantile_cont(a,0.25)`、`agg.array_quantile_cont(a,0.75)`、后者减前者，三者均为标量 | 旧算法各取上下半组中位数，奇数时排除正中项；1,2,3,4,5 得旧 Q1=1.5、Q3=4.5、IQR=3，新得 2、4、2。旧版样本不足两项或含 NaN 返回 NULL。[pg_statkit · descriptive.rs:120–151](https://github.com/kirdmi/pg_statkit/blob/dd386e23846e620ab13a6c98ec870f42630ceca2/src/descriptive.rs#L120-L151) |
| pg_statkit `statkit_range`、`statkit_cv_population`、`statkit_cv_sample`、`statkit_sem` | 对有效样本分别取 max−min、相应标准差除以 `nullif(均值,0)`、样本标准差除以 `sqrt(agg.array_count(a)::float8)` | 均值为零时旧 CV 返回 NULL；样本标准误保留样本量要求。[pg_statkit · descriptive.rs:203–228](https://github.com/kirdmi/pg_statkit/blob/dd386e23846e620ab13a6c98ec870f42630ceca2/src/descriptive.rs#L203-L228) |
| pg_statkit 六个效应量函数和 `statkit_version` | 不带过来 | 效应量属于统计包 |

## 版本维护时的复核项 {#open}

六环验收后的新实现仍应逐项比较下表。结果及适用平台在实现仓库的 `ACCEPTANCE.md` 登记。

| 验收项 | 可独立复核的条件 |
| --- | --- |
| 签名与调用 | 分别列 PG 15–19 的公开对象；第 0 环按 6 名 11 签名验，第 1 环核对 `max_by` 和 `min_by` 两个三参重载，第 5 环按 24 名 32 个标量签名验。带名参数的 `OVER`、未定型参数与限定 schema 分别检查 |
| 选值与排序 | 第 0 环核对二参取值的复合键、NULL 载荷、非默认 collation、并列键和无候选。第 1 环分别对正反两个方向核对 `bigint` 行数、截断处并列、无候选及有候选但 n=0 时的数组 |
| 直方图 | 用 integer 和 integer[] 绑定桶数，按两种方向检查 NaN、无穷、相等边界、SQLSTATE、维长乘积、预算与共库时的 schema 限定。第 2、4 环已验桶中计数、边界和预算错误 |
| 精确与浮点统计 | 对照内核分位的浮点取秩、按参与行计算的权重、等权与五倍权重的 8 / 7 反例、截尾边界及高阶矩的非有限值 |
| XIRR | 按固定初猜复算两个根和五笔现金流，并覆盖同日抵消、迭代失败和无解输入 |
| 状态、权限与计划 | 对 `STABLE STRICT` 数组标量复用预备语句并改变预算；分别核对 PG 15 / 16+ 角色权限、参数授权、组与 worker 的分配及 `54000`。[架构验收](/zh/spec/pg_agg/architecture/#acceptance) |
| 迁移 | 按旧包实际版本逐项比对标量与数组 q、空组、返回类型、旧排序、插值与错误，再登记有条件迁移的包 |
