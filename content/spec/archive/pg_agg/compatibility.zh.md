---
title: "pg_agg 旧接口与迁移"
linkTitle: "旧接口与迁移"
weight: 10
icon: "fa-solid fa-code-compare"
description: "未发布的兼容性设计草案。按旧扩展查找拟保留的 SQL 签名、空值与排序差异，以及在同一数据库内验证替换结果的方法。"
draft: true
spec_status: archived
aliases:
  - /spec/pg_agg/compatibility/
---

> [!NOTE]
> 此稿已归档，保留当时的接口、候选方案及证据。当前范围、合同与验收记录见 [pg_agg 工程规格](/zh/spec/pg_agg/)。

## 对照版本与许可 {#baseline}

以下是 @Ron 于 2026-11-30 起草的母稿所列来源。版本用于固定差分基线。安装 SQL 可确定调用形态，返回值、异常、并列顺序和发行版补丁仍须用实际旧包复核。表中 P0、P1、P2 的交付条件见[主规格](/zh/spec/archive/pg_agg/#scope)。

| 旧扩展 | 对照版本 | 许可依据与公开接口 |
| --- | --- | --- |
| first_last_agg | 0.1.4 | PostgreSQL。[发行元数据](https://api.pgxn.org/src/first_last_agg/first_last_agg-0.1.4/META.json) · [安装 SQL](https://github.com/wulczer/first_last_agg/blob/v0.1.4/sql/first_last_agg.sql) |
| argm | 1.1.1 | PostgreSQL。[许可证](https://github.com/bashtanov/argm/blob/1.1.1/LICENSE) · [安装 SQL](https://github.com/bashtanov/argm/blob/1.1.1/argm--1.1.1.sql) |
| quantile | 1.1.8 | BSD-2-Clause。[许可证](https://github.com/tvondra/quantile/blob/v1.1.8/LICENSE) · [安装 SQL](https://github.com/tvondra/quantile/blob/v1.1.8/sql/quantile--1.1.8.sql) |
| lower_quantile | 1.0.3 | BSD-2-Clause。PGXN 页面顶部和发行包文本不一致，移植以包内 LICENSE 为准。[许可证](https://github.com/tvondra/lower_quantile/blob/v1.0.3/LICENSE) · [安装及升级 SQL](https://github.com/tvondra/lower_quantile/tree/v1.0.3/sql) |
| count_distinct | 3.0.2 | BSD-2-Clause。[许可证](https://github.com/tvondra/count_distinct/blob/v3.0.2/LICENSE) · [安装 SQL](https://github.com/tvondra/count_distinct/blob/v3.0.2/sql/count_distinct--3.0.2.sql) |
| extra_window_functions | 2.0 | PostgreSQL。[许可证](https://github.com/xocolatl/extra_window_functions/blob/v2.0/LICENSE) · [安装 SQL](https://github.com/xocolatl/extra_window_functions/blob/v2.0/extra_window_functions--2.0.sql) |
| aggs_for_vecs | 1.4.1 | MIT。以 PGXN 发行包为对照。[许可证](https://api.pgxn.org/src/aggs_for_vecs/aggs_for_vecs-1.4.1/LICENSE) · [安装 SQL](https://api.pgxn.org/src/aggs_for_vecs/aggs_for_vecs-1.4.1/aggs_for_vecs--1.4.1.sql) |
| aggs_for_arrays | 1.3.3 | MIT。[许可证](https://github.com/pjungwir/aggs_for_arrays/blob/v1.3.3/LICENSE) · [安装 SQL](https://github.com/pjungwir/aggs_for_arrays/blob/v1.3.3/aggs_for_arrays--1.3.3.sql) |
| weighted_statistics | 1.0.0 | PGXN 元数据标 PostgreSQL。移植前另核所用文件的授权和署名，缺乏明确授权时按公开接口重写。[发行元数据](https://api.pgxn.org/dist/weighted_statistics/1.0.0/META.json) · [安装 SQL](https://api.pgxn.org/src/weighted_statistics/weighted_statistics-1.0.0/sql/weighted_statistics--1.0.0.sql) |
| financial | 1.0.1 | PostgreSQL。[许可证](https://github.com/intgr/pg_financial/blob/v1.0.1/LICENSE) · [安装 SQL](https://github.com/intgr/pg_financial/blob/v1.0.1/sql/financial.sql) |
| pg_statkit | 1.1.0 | MIT。pgrx 导出的接口和发行包安装后的目录一起核对。[许可证](https://github.com/kirdmi/pg_statkit/blob/v1.1.0/LICENSE) · [公开函数声明](https://github.com/kirdmi/pg_statkit/blob/v1.1.0/src/lib.rs) |

## 首末值与按键取值 {#selection}

| 旧签名 → 拟建签名（均加 `agg.` 前缀） | 兼容要求 |
| --- | --- |
| `first(anyelement)`、`last(anyelement) → anyelement` | 沿用忽略 NULL 的行为。排序用 `first(v ORDER BY ts, id)`。业务按最早一行取可空字段时，改用 `argmin(v, ts, id)` 并明确键的 NULL 策略。 |
| `argmin(anyelement, VARIADIC "any")`、`argmax(anyelement, VARIADIC "any") → anyelement` | 首参是载荷，后面是一个或多个可比较键，键类型可以不同。核对排序规则、复合键、全 NULL 键及 NULL 载荷。完整键同值的结果允许多个候选。 |
| `anyold(anyelement) → anyelement` | 返回遇到的一个非 NULL 值，空组返回 NULL。旧 SQL 若要指定哪一行，用聚合内排序及足以打破同值的键。 |

一个旧查询按时间排序但允许相同时间时，先决定业务上以哪个列作次键。随机改换输入排列或 worker 数时，只有完整键唯一、或所有并列候选载荷等价，才逐值比较结果。[首末值查询示例](/zh/spec/archive/pg_agg/#first-last) · [argm 上游约定](https://github.com/bashtanov/argm/blob/1.1.1/README.md)

## 分位与去重 {#quantiles}

| 旧入口 | 拟保留的类型与差异 |
| --- | --- |
| `quantile(x, q)` | x 为 int4、int8、float8 或 numeric，q 为 float8 或 float8[]，共 8 个聚合。标量返回 x 的类型，数组返回对应元素类型的数组。 |
| `lower_quantile(x, q)` | x 仅为 float8，q 为 float8、numeric、float8[] 或 numeric[]，共 4 个聚合。返回 float8 或 float8[]。旧实现将 numeric 概率换为 float8 后取秩，边界附近的十进制输入也要按旧版对照。 |
| `count_distinct(anyelement)`、`count_distinct_elements(anyarray) → bigint` | 前者按行去重，后者展开每行数组后对元素去重。均忽略 NULL，有效元素为零时返回 NULL。 |
| `array_agg_distinct(anynonarray)`、`array_agg_distinct_elements(anyarray) → anyarray` | 分别处理标量值和数组元素，没有有效元素时返回空数组。旧版只接受定长、按值传递的元素类型，例如 int4 或 int8，签名中的多态类型不代表支持 text。 |

分位参数沿用首个有效样本行的值。传每行不同的 q 并依赖旧行为时，迁移应先选定该行，或写出聚合内排序并继续串行。样本为 NULL 时跳过。第一行有效样本的概率为 NULL、NaN、越界，或概率数组为空、多维、含 NULL 时，草案统一报 `22023`。旧浮点比较器对 NaN 没有给出全序，拟对 float8 样本中的 NaN 报 `22023` 并登记此差异，有限值和正负无穷按值排序。`quantile(numeric, ...)` 沿用 PostgreSQL 的 numeric 排序。依赖越界输入的查询应先修正数据。概率数组的结果下标和重复项也列入差分。[分位取秩实现](https://github.com/tvondra/quantile/blob/v1.1.8/quantile.c) · [下分位取秩实现](https://github.com/tvondra/lower_quantile/blob/v1.0.3/lower_quantile.c)

去重旧实现按字节比较。新兼容入口在同一平台须复核 +0、−0、不同 NaN 位型和去重数组的元素顺序。不能用 SQL 的 `DISTINCT` 代替这些边界的参考答案，也不能把返回数组当作 SQL 升序数组。需要稳定升序的应用显式展开并按元素排序。只需要空组返回 0 的窗口计数，可在调用外使用 `coalesce(..., 0::bigint)`。[去重逻辑与空状态终结](https://github.com/tvondra/count_distinct/blob/v3.0.2/count_distinct.c)

## 28 个窗口重载 {#window-api}

以下是 2.0 安装 SQL 中的 28 个窗口函数重载，均须接 `OVER`。x 与默认值 d 为同一元素类型，偏移量 offset 和序号 n 为 integer。中括号表示存在少一个实参的重载。

| 阶段 | 调用 | 对照方法 |
| --- | --- | --- |
| P0 | `lag_ignore_nulls(x [, offset [, d]])`、`lead_ignore_nulls(x [, offset [, d]])` | 六个重载，返回 x 类型。PG 19 分别与 `lag/lead(...) IGNORE NULLS OVER w` 对照分区首尾、当前值为 NULL、偏移为零/负数和越界默认值。 |
| P0 | `first_value_ignore_nulls(x)`、`last_value_ignore_nulls(x)`、`nth_value_ignore_nulls(x, n)` | 在帧内跳过 NULL，PG 19 对照对应的内核调用。覆盖空帧、同值行、`EXCLUDE` 和第 n 个非 NULL 不存在。 |
| P0 | `nth_value_from_last(x, n)`、`nth_value_from_last_ignore_nulls(x, n)` | 从实际帧尾计数，前者保留 NULL，后者跳过。用显式构造的帧按倒序编号作对照。有界帧不能仅把窗口的 ASC 改成 DESC。 |
| P1 | `first_value_ignore_nulls(x,d)`、`last_value_ignore_nulls(x,d)`、`nth_value(x,n,d)`、`nth_value_ignore_nulls(x,n,d)`、`nth_value_from_last(x,n,d)`、`nth_value_from_last_ignore_nulls(x,n,d)` | 这六个重载的帧外默认值没有对应标准语法。区分没有目标行和命中一行 NULL，使用带前缀的 `agg.nth_value`。 |
| P1 | `flip_flop(bool [, bool]) → bool`、`group_number(bool) → bigint`、`run_length(x)`、`run_position(x) → bigint` | 两个翻转开关重载，另有分段、连续相等值长度与位置。逐行核对分区重置、连续 NULL、同值次序。 |
| P1 | `count_ties() → bigint`、`avg_rank()`、`avg_percent_rank() → float8` | 按窗口排序键识别同值组。测试含三个同值行与单行分区。在排名的窗口 ORDER BY 中加入唯一列会改变同值组。 |
| P1 | `ema(float8,float8)`、`interpolate(float8) → float8`、`most_common(x) → x 的类型` | EMA 依赖前序状态，插值查找两侧非空行，众数按帧计数、同频取先出现者。分别覆盖缺测、首尾缺值和频次并列。 |

PG 15–19 均拟安装上述已交付的签名。用 PG 19 原生语法改写前，先在同帧同序下比较结果。旧版告警、特殊 offset、默认值求值及非正 n 的错误另记。未通过的对应关系继续保留旧入口，不作自动 SQL 替换。[2.0 函数说明](https://github.com/xocolatl/extra_window_functions/blob/v2.0/README.md) · [PG 19 窗口函数](https://www.postgresql.org/docs/19/functions-window.html)

## 向量、单数组和权重 {#arrays}

**aggs_for_vecs（P1）。** 一行给一个向量，跨行在同一位置上统计。`vec_to_count/sum/mean/weighted_mean/var_samp/min/max` 各有六种数值类型（int2、int4、int8、float4、float8、numeric），加权版取两个同型数组。`vec_agg_count/max/mean/min/sum` 五组旧名也保留。两个直方图各六个重载，另外 `vec_to_first(anyarray)`、`vec_to_last(anyarray)` 是两个多态聚合，合计 86 个聚合声明。顺序敏感的两项用 `ORDER BY` 按位置取首末非 NULL 值。[1.4.1 安装 SQL](https://api.pgxn.org/src/aggs_for_vecs/aggs_for_vecs-1.4.1/aggs_for_vecs--1.4.1.sql)

计数返回 bigint[]，和、最小、最大保留元素类型。均值、加权均值、样本方差对 numeric[] 返回 numeric[]，其他五种输入返回 float8[]。`hist_2d(x,y,x0,y0,dx,dy,nx,ny)` 输出二维整数计数。`hist_md(vals,indexes,starts,widths,counts)` 接受各轴定义。逐轴校验桶数和各维乘积后才分配。辅助标量 `vec_add/div/mul/sub` 等留在原扩展。依赖它们的应用应保留旧包。[向量与直方图公开接口](https://pgxn.org/dist/aggs_for_vecs/1.4.1/)

规范输入为等长一维数组，逐下标忽略 NULL，权重按位置配对。整组只有 NULL 数组时返回 NULL。一行 `ARRAY[NULL,NULL]::int[]` 则建立两个位置，`vec_to_count` 得 `{0,0}`，`vec_to_max` 得 `{NULL,NULL}`。不同长度报 `22023`，禁止补零或截断。空数组、非 1 下界、多维输入的旧行为逐项差分，确认输出维度和下界后才扩大兼容范围。[上游计数用例结果](https://api.pgxn.org/src/aggs_for_vecs/aggs_for_vecs-1.4.1/expected/vec_to_count.out) · [逐位置最大值用例结果](https://api.pgxn.org/src/aggs_for_vecs/aggs_for_vecs-1.4.1/expected/vec_to_max.out)

**aggs_for_arrays（P1）。** 17 个都是对单行数组求值的标量函数。`array_to_mean/median/mode/percentile/percentiles/min/max/min_max/count/skewness/kurtosis/hist/hist_2d` 共 13 个，另有 `sorted_array_to_median/mode/percentile/percentiles` 四个。已排序版本要求调用者提供升序值。min/max 返回元素，min_max 返回输入数组类型，count 返回 integer，直方图返回 int[]，其余返回 float8 或 float8[]。旧中位数对中间两项求平均，旧众数在频次并列时也取并列值的平均，例如 `array_to_mode(ARRAY[1,1,3,3])` 应得 2。空数组和 NULL 元素须单测。旧数组调用可限定为 `agg.array_to_median(a)`，跨行求中位数则调用 `agg.median(x)`。[1.3.3 数组接口](https://github.com/pjungwir/aggs_for_arrays/blob/v1.3.3/README.md)

**weighted_statistics（P1）。** 值 v 和权重 w 都是 float8[]。`weighted_mean(v,w)`、`weighted_median(v,w)`、`weighted_variance(v,w,ddof integer DEFAULT 0)`、`weighted_std(v,w,ddof integer DEFAULT 0)` 返回 float8。`weighted_quantile(v,w,q)`、`wquantile(v,w,q)`、`whdquantile(v,w,q)` 的 q 和结果均为 float8[]，分别采用经验分布、加权 Type 7 和加权 Harrell–Davis 估计。测试相同值、权重集中、总权重为 0 或不足 1、负权重、NULL 配对、长度不同及 ddof 边界。对三种分位分别保存参考结果。[加权安装 SQL](https://api.pgxn.org/src/weighted_statistics/weighted_statistics-1.0.0/sql/weighted_statistics--1.0.0.sql) · [加权分位文献](https://arxiv.org/abs/2304.07265)

旧数组接口把总权重小于 1 的差额分配给隐含的零值。例如值 `[10,20]` 配权重 `[0.2,0.3]`，旧加权平均为 8。新的逐行 `agg.weighted_avg(x,w)` 按已观测权重归一化，同一对样本应为 16。要保留前一种结果，继续调用 `agg.weighted_mean`。[旧接口的稀疏权重定义](https://pgxn.org/dist/weighted_statistics/1.0.0/) · [新聚合契约](/zh/spec/archive/pg_agg/#additions)

## 财务与效应量 {#financial}

**financial（P1）。** 保留 `xirr(float8,timestamptz)` 与 `xirr(float8,timestamptz,float8)` 两个返回 float8 的独立聚合。旧版从首行读取 guess，后续即使换值也不重新初始化。迁移时按 `ts,id` 排序、每组给一个有效初值。两参版保留年化初猜，三参版显式传 0.1 才能在相同初值下对照电子表格。旧版金额或时间为 NULL 会报错，迭代失败返回 SQL NULL。草案将 NULL 输入错误归为 `22004`，核对异常处理代码是否依赖旧 SQLSTATE。新增的输入域校验和残差检查可能把异常旧结果改为报错或 NULL，差分报告须列出输入及原因。按日期截断、换成无时区 timestamp 或取各分片利率求平均都会改变计算。[上游 XIRR](https://pgxn.org/dist/financial/1.0.1/) · [求根契约与参考算例](/zh/spec/archive/pg_agg/#xirr)

**pg_statkit（P2）。** 拟迁移的 25 个计算函数均为标量，保留 `statkit_` 前缀、参数顺序和命名参数。返回值为 float8 或 NULL。下列名称省略共同前缀。[1.1.0 接口](https://github.com/kirdmi/pg_statkit/blob/v1.1.0/src/lib.rs) · [定义与例子](https://github.com/kirdmi/pg_statkit/blob/v1.1.0/README.md)

| 输入 | 名称 | 迁入 C 前的核验 |
| --- | --- | --- |
| 一个 float8[] | `mean`、`sum`、`min`、`max`、`range`、`median`、`variance_population/sample`、`stddev_population/sample`、`q1/q2/q3`、`iqr`、`mad`、`cv_population/sample`、`sem` | 核对总体/样本分母、四分位定义、小样本、无穷、零方差和 NULL 元素。 |
| float8[] 与 float8 | `percentile` | p 用百分数，第 40 百分位传 40。旧分位聚合的 q 用 0 到 1。 |
| 四个 bigint，依次为 a、b、c、d | `risk_difference`、`risk_ratio`、`odds_ratio` | 逐项核对 2×2 表的行列、零分母及溢出。旧优势比遇任一零格会给四格均加 0.5。 |
| 两个 float8[] | `cohens_d`、`hedges_g`、`glass_delta` | 对照合并样本方差、小样本修正和参照组的标准差，保留 treatment/control 的参数方向。 |

`statkit_version()` 另属旧扩展身份查询，暂缓兼容。应用若需知道实际安装的扩展版本，应查 `pg_extension`。假设检验、置信区间不在这批接口内。

## SQL 对照用例 {#probes}

候选版本具备相应阶段功能后，在同一事务快照内分别使用旧包实际 schema 和 `agg` 执行。以下为预期值。尚无 pg_agg 测试结果。

```sql
-- 空的全表聚合仍输出一行。空表按列 GROUP BY 则没有分组行。
WITH t(x) AS (SELECT 1::int WHERE false)
SELECT agg.first(x), agg.count_distinct(x), agg.array_agg_distinct(x),
       count(DISTINCT x)
FROM t;
-- NULL、NULL、{}::int[]、0。再用单行 VALUES (NULL::int) 重跑。

SELECT agg.quantile(i, ARRAY[1,0.6,0,0.6]::float8[]) AS discrete_q,
       agg.lower_quantile(i::float8, 0.6::numeric) AS lower_q,
       agg.median(i) AS median_q,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY i::float8) AS reference_q
FROM generate_series(1,4) AS s(i);
-- {4,3,1,3}、2、2.5、2.5。

WITH f(id, a, ts) AS (
  VALUES (1, -100::float8, timestamptz '2001-01-01 00:00:00+00'),
         (2,  110::float8, timestamptz '2002-01-01 00:00:00+00')
)
SELECT agg.xirr(a, ts, 0.1 ORDER BY ts, id) FROM f;
-- 年利率 0.10，按浮点容差比较。
```

在 PG 19，以下两列对标准覆盖的调用应相等，预期按 id 依次为 −1、5、5。PG 15–18 的同一数据集仅运行扩展列，以预期列对照。窗口中只有 NULL、offset 为 0 和合法行值恰等于默认值时再分别核验。

```sql
WITH t(id, x) AS (VALUES (1, 5), (2, NULL::int), (3, 8))
SELECT id, agg.lag_ignore_nulls(x, 1, -1) OVER w AS old_form,
       lag(x, 1, -1) IGNORE NULLS OVER w AS standard_form
FROM t
WINDOW w AS (ORDER BY id)
ORDER BY id;
```

## 同库迁移与回退 {#migration}

1. **确认扩展身份。** 检查服务器实际提供的 control 文件、包的来源、已装扩展、schema 所有者和 CREATE 权限。公开目录另有同名 `mikeizbicki/pg_agg`，依赖 `plpython3u`，与本草案无升级关系。两者会争用同一 PostgreSQL 安装目录下的 `share/extension/pg_agg.control`，同库也只能有一个同名扩展。身份冲突时保留原安装，用独立的 PostgreSQL 安装目录或容器和独立数据库演练。遇已有业务对象或可被非受信任用户写入的 `agg` schema 时，先登记冲突。不能用 `CREATE EXTENSION IF NOT EXISTS` 判断装对了项目。[同名项目的 control 文件](https://github.com/mikeizbicki/pg_agg/blob/c64ecaee6441b73b7e2ed3bbb7c56b868a789e72/pg_agg.control)
2. **保留旧包，导出目录。** 在演练库安装候选版本，旧扩展保留实际命名空间。用下面的目录查询存档已装签名、结果类型、默认参数、窗口/聚合/标量类别及并行标志，按旧包的实际版本复核安装和升级 SQL。保留旧包、配置、权限及依赖对象原 DDL 供回退。
3. **显式限定 schema 验证。** 新旧调用共享数据、快照和排序规则，覆盖[对照用例](/zh/spec/archive/pg_agg/compatibility/#probes)及[逐项验收](/zh/spec/archive/pg_agg/#acceptance)。对声明了顺序的数组比较形状、下界和逐项值。对同键任选的载荷比较合法候选。未交付的 P1/P2 签名继续绑定旧扩展。确认差异后再在事务中改写调用和依赖对象。
4. **检查绑定并保留回退路径。** 已解析视图、物化视图、表达式索引或 SQL 函数可以绑定旧对象 OID。改 `search_path` 仅影响后续名字解析。需依对象类型重新定义、重建或刷新，再复查依赖。另查动态 SQL、函数体文本、作业、驱动预备语句、显式 `public.` 限定名和权限。在旧包仍在时可用原 DDL 恢复旧绑定。最后才考虑 `DROP EXTENSION ... RESTRICT`，依赖阻止删除就继续迁移，避免 `CASCADE` 连带删除业务对象。[PostgreSQL 依赖跟踪](https://www.postgresql.org/docs/19/ddl-depend.html) · [DROP EXTENSION](https://www.postgresql.org/docs/19/sql-dropextension.html)

0.x 期间的接口变化须在迁移明细中指出。1.0 起保留已发布的 SQL API，各版本提供升级脚本。只有通过相应旧包的签名和行为验收，才在扩展目录登记 `absorbs` / `superseded_by` 关系。旧扩展仍可单独使用。[扩展设计公共约定](/zh/spec/extension-design/)

以下查询可直接在旧库只读运行。第一条同时列出转移函数是否 STRICT，以及合并、序列化、反序列化、逆转移函数，便于发现同名签名对应了不同执行能力。第二条以 `first_last_agg` 为例查外部依赖。按待迁移扩展替换名称，返回的视图规则须追溯到相应视图。

```sql
SELECT e.extname, e.extversion, n.nspname, p.proname, p.prokind,
       pg_get_function_arguments(p.oid) AS arguments,
       pg_get_function_result(p.oid) AS result,
       p.proparallel, tr.proisstrict AS transition_strict,
       a.aggcombinefn, a.aggserialfn, a.aggdeserialfn, a.aggminvtransfn
FROM pg_extension AS e
JOIN pg_depend AS d ON d.refclassid = 'pg_extension'::regclass
                   AND d.refobjid = e.oid AND d.deptype = 'e'
JOIN pg_proc AS p ON d.classid = 'pg_proc'::regclass AND p.oid = d.objid
JOIN pg_namespace AS n ON n.oid = p.pronamespace
LEFT JOIN pg_aggregate AS a ON a.aggfnoid = p.oid
LEFT JOIN pg_proc AS tr ON tr.oid = a.aggtransfn
WHERE e.extname IN ('first_last_agg','argm','quantile','lower_quantile',
                    'count_distinct','extra_window_functions','aggs_for_vecs',
                    'aggs_for_arrays','weighted_statistics','financial',
                    'pg_statkit','pg_agg')
ORDER BY e.extname, n.nspname, p.proname, arguments;

WITH members AS (
  SELECT d.classid, d.objid, d.objsubid
  FROM pg_depend AS d JOIN pg_extension AS e ON d.refobjid = e.oid
  WHERE d.refclassid = 'pg_extension'::regclass AND d.deptype = 'e'
    AND e.extname = 'first_last_agg'
)
SELECT DISTINCT pg_describe_object(m.classid, m.objid, m.objsubid) AS old_object,
       pg_describe_object(d.classid, d.objid, d.objsubid) AS dependent
FROM members AS m
JOIN pg_depend AS d ON (d.refclassid, d.refobjid, d.refobjsubid)
                      = (m.classid, m.objid, m.objsubid)
WHERE NOT EXISTS (SELECT 1 FROM members AS own
                  WHERE (own.classid, own.objid) = (d.classid, d.objid))
ORDER BY old_object, dependent;
```
