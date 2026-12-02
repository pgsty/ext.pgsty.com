---
title: "pg_agg 早期设计稿"
linkTitle: "pg_agg"
weight: 80
icon: "fa-solid fa-calculator"
description: "保留 pg_agg 初步调研时的功能范围、备选接口和取舍依据。当前安装名与接口以共同设计约定为准。"
no_list: true
draft: true
spec_status: archived
---

> [!NOTE]
> 此稿已归档，保留当时的接口、候选方案及证据。当前范围、合同与验收记录见 [pg_agg 工程规格](/zh/spec/pg_agg/)。

## 范围与优先级 {#scope}

母稿由 @Ron 于 2026-11-30 起草。`pg_agg` 是项目工作名。PGSTY 拟用 C 实现，将用户接口装在固定的 `agg` schema 内。已有通用名且契约相同的函数只建一个 SQL 对象，规范用法和旧调用共用它。语义不同的接口另取名。安装目标为 `relocatable = false`、`trusted = true`，无需预加载或后台进程。PostgreSQL 15–19、Pigsty 的 Linux 发行版（x86_64、aarch64）及 macOS Homebrew 均为待验证目标。[扩展设计公共约定](/zh/spec/extension-design/) · [旧接口与迁移明细](/zh/spec/archive/pg_agg/compatibility/)

下表给出母稿列出的 11 个旧扩展的取舍。P0 是首版必须通过的验收，P1 是后续交付范围，P2 待所列前提成立后排期。旧包已进入扩展目录，本表的优先级仅指新项目。

| 来源 | 优先级 | 本期交付及理由 |
| --- | --- | --- |
| first_last_agg | P0 | 跳过 NULL 的首值、末值。用聚合内排序明确先后，作为时序查询的基线。 |
| argm | P0 | `argmin`、`argmax`、`anyold`。按键取整行中的值，允许携带 NULL，适合验证部分聚合。 |
| quantile | P0 | 四种样本类型的标量和数组分位。返回样本值，可在窗口帧内计算。 |
| lower_quantile | P0 | 四个下分位重载。与 `quantile` 的秩不同，单独保留。 |
| count_distinct | P0 | 值或数组元素的精确去重计数及去重数组。保留按值传递的定长类型限制和旧空组结果。 |
| extra_window_functions | P0 / P1 | P0 提供五类忽略 NULL 的基本调用及从帧尾取第 n 个值。P1 补齐扩展默认值、排名、游程和时序函数，逐帧对照。 |
| aggs_for_vecs | P1 | 按数组下标跨行聚合及二维、多维直方图。先验证六种数值类型、形状、逐位置 NULL 和溢出。 |
| aggs_for_arrays | P1 | 单个数组内的 17 个标量统计函数，包括已排序数组的入口。与上项的分组和返回类型不同。 |
| weighted_statistics | P1 | 七个加权数组函数，保留稀疏零值及三种分位估计法。另设逐行加权平均。 |
| financial | P1 | `xirr` 的两个重载。日期口径、初值、多个根及失败结果均须有对照。 |
| pg_statkit | P2 | 将 Rust 描述统计、风险比及标准化效应量迁入 C。待样本定义、零格校正和精度逐项核定后开放。 |

## 首值、末值与同值行 {#first-last}

`agg.first(x ORDER BY ...)` 和 `agg.last(x ORDER BY ...)` 取排序后首个或末个非 NULL 的 `x`，返回类型与 `x` 相同。没有输入行、全部为 NULL 或 `FILTER` 排除所有行时均返回 NULL。上游转移函数声明了 `STRICT`。查询最外层的 `ORDER BY` 只排结果行。省略聚合内排序时，或排序键同值且载荷不同时，执行计划改变即可换一个答案。[first_last_agg 安装 SQL](https://github.com/wulczer/first_last_agg/blob/v0.1.4/sql/first_last_agg.sql) · [PostgreSQL 聚合表达式](https://www.postgresql.org/docs/19/sql-expressions.html#SYNTAX-AGGREGATES)

`agg.argmin(v, k1, k2, ...)` / `agg.argmax(v, k1, k2, ...)` 逐键比较，所有键同向，采用调用处的排序规则。每一级都是非 NULL 键优先，双方均为 NULL 则继续比较下一键。胜出行的 `v` 可以是 NULL。所有键全等时，任一胜出行的值都合法。要让结果可复现，在末尾加组内唯一、非 NULL 的键。混合升降序或各键采用不同排序规则时，直接写聚合内 `ORDER BY` 或 `DISTINCT ON`。这些约定也适用于文本按排序规则相等而字节不同的情形。[argm 1.1.1 对照实现](https://github.com/bashtanov/argm/blob/1.1.1/argm.c)

```sql
WITH e(t, id, v) AS (
  VALUES (1, 10, NULL::text), (1, 20, '甲'), (2, 30, '乙')
)
SELECT agg.first(v ORDER BY t, id) AS first_nonnull,
       agg.last(v ORDER BY t, id)  AS last_nonnull,
       agg.argmin(v, t, id)        AS first_row,
       agg.argmax(v, t, id)        AS last_row
FROM e;
-- 四列依次应为甲、乙、NULL、乙。
```

要用按键取值改写跳过 NULL 的首末值，先统一 NULL 键的排序或过滤条件，再给 `argmin` / `argmax` 加上 `FILTER (WHERE v IS NOT NULL)`。要在窗口中保留首行的 NULL，可用内核 `first_value(v) OVER w`。取分区末行用 `last_value(v) OVER w`，并把 `w` 的帧尾明确写成 `UNBOUNDED FOLLOWING`。仅需任一非 NULL 值时可用 `agg.anyold(v)`。内核有 `any_value` 的版本也提供这种无序选择。[PostgreSQL 窗口函数](https://www.postgresql.org/docs/19/functions-window.html)

## 精确分位、去重与中位数 {#exact}

丢弃 NULL 样本后，设组内有 n 个值，按升序从 1 编号。两种旧分位都选取实际样本。P1 新增的 `median` 也使用全部有效样本，偶数个样本在线性插值后可以得到样本以外的值。

| 调用 | 取值规则 | 1 至 4 | 1 至 1000 |
| --- | --- | --- | --- |
| `agg.quantile(x, q)` | 第 `max(1, ceil(n*q))` 项 | q = 0.6 取 3 | q = 0.5 取 500 |
| `agg.lower_quantile(x, q)` | 第 `1 + floor((n-1)*q)` 项 | q = 0.6 取 2 | q = 0.5 取 500 |
| `agg.median(x)` | 奇数取正中，偶数取中间两项的算术平均 | 2.5 | 500.5 |

两个旧名均支持标量或数组 q，端点 0、1 分别返回最小和最大样本，数组按请求顺序返回，重复 q 保留。兼容入口沿用首个非 NULL 样本行的 q，建议每组传常量。该行的 q 须为有限值且在 `[0,1]` 内。数组须为一维、非空且无 NULL 元素，违反输入约定报 `22023`。候选实现对浮点 NaN 样本及旧版未定义的参数输入采用的边界见[兼容明细](/zh/spec/archive/pg_agg/compatibility/#quantiles)。空组或全 NULL 样本返回 NULL，包括数组重载。[quantile 1.1.8](https://github.com/tvondra/quantile/blob/v1.1.8/quantile.c) · [lower_quantile 1.0.3](https://github.com/tvondra/lower_quantile/blob/v1.0.3/README.md)

拟定 `median(float8) → float8` 对照内核 `percentile_cont(0.5) WITHIN GROUP (ORDER BY x)`，包括浮点排序和插值的特殊值。`median(int4|int8|numeric) → numeric` 采用相同的秩和插值定义，对有限值做十进制运算，非有限 numeric 报 `22023`。例如两个相邻 bigint `9007199254740992` 和 `9007199254740993`，期望中位数为 `9007199254740992.5`。这项应以 numeric 算术复核，转换成 float8 会丢失一位。[内核有序集聚合](https://www.postgresql.org/docs/19/functions-aggregate.html#FUNCTIONS-ORDEREDSET-TABLE)

`agg.count_distinct(x)` 跳过 NULL。旧版在没有任何有效值时返回 NULL，两个返回数组的去重入口此时返回带元素类型的空数组。需与内核 `count(DISTINCT x)` 的空组结果对齐时用 `coalesce(agg.count_distinct(x), 0::bigint)`。对定长整数可用内核计数作差分。旧版按值的字节表示去重，浮点正负零等输入要单列核验。[count_distinct 3.0.2](https://github.com/tvondra/count_distinct/blob/v3.0.2/count_distinct.c)

## 窗口与滑动帧 {#windows}

普通聚合加 `OVER` 后每行按当前帧求值。分位与去重都保留普通聚合形式，可把窗口排序放到 `OVER` 中。内核有序集 `percentile_cont` 不能直接接 `OVER`。`count(DISTINCT x) OVER (...)` 以及在窗口聚合的参数内写 `ORDER BY` 也受内核限制。母稿记录了 PG 16.15 的语法观察，发布验收须按目标主版本重跑。[PostgreSQL 窗口表达式](https://www.postgresql.org/docs/19/sql-expressions.html#SYNTAX-WINDOW-FUNCTIONS) · [PG 19 解析器](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_func.c)

```sql
WITH t(id, x) AS (VALUES (1, NULL::int), (2, 1), (3, 3), (4, 3))
SELECT id, agg.quantile(x, 0.5::float8) OVER w AS q,
       agg.count_distinct(x) OVER w AS d, agg.median(x) OVER w AS m
FROM t
WINDOW w AS (ORDER BY id ROWS BETWEEN 1 PRECEDING AND CURRENT ROW)
ORDER BY id;
-- (q, d, m) 依次应为 (NULL,NULL,NULL)、(1,1,1)、(1,2,2)、(3,1,3)。
```

专用窗口函数必须带 `OVER`。`lag` / `lead` 按分区定位。`first_value` / `last_value` / `nth_value` 受帧界限约束。默认有序帧延伸至当前行的最后一个同值行，故取整分区末值或做逐行累积时应显式给出帧。PG 19 为这五类函数加入 SQL 标准的 `IGNORE NULLS` / `RESPECT NULLS`，默认保留 NULL，`nth_value ... FROM LAST` 仍缺。PG 15–18 用扩展入口。PG 19 保留相同入口，并对有内核对应形式的调用做差分。带额外默认值和从尾部计数的重载单独验收。[PG 18 窗口函数](https://www.postgresql.org/docs/18/functions-window.html) · [PG 19 窗口函数](https://www.postgresql.org/docs/19/functions-window.html) · [旧窗口接口](/zh/spec/archive/pg_agg/compatibility/#window-api)

滑动优化须证明移走帧首行后能恢复正确状态。计数维护频次，最后一次出现移出时才删除键。求和、均值、加权均值、偏度和峰度逐个验证 `MSFUNC` / `MINVFUNC`。浮点抵消、移除最后一个有效值或高阶矩精度不足时，逆转移可返回 NULL 让执行器重算整帧。连乘遇零不可除回，精确分位也不能从中位数反推样本，两者首版都允许按帧重算。EMA、排名、游程用窗口 API 访问分区或同值行，不注册聚合转移函数。[PostgreSQL 自定义聚合与逆转移](https://www.postgresql.org/docs/18/xaggr.html)

## 新增统计量 {#additions}

P1 的 SQL 名称参照 DuckDB、ClickHouse 的分析用法。除表内例外，逐行聚合跳过 NULL 观测，空组及全 NULL 组返回 NULL。对有效观测校验参数，非法权重、桶界、k、n 或应为组内常量的参数发生变化，报 `22023`。[DuckDB 聚合](https://duckdb.org/docs/stable/sql/functions/aggregates) · [ClickHouse topK](https://clickhouse.com/docs/sql-reference/aggregate-functions/reference/topk)

| P1 接口 | 拟定契约 |
| --- | --- |
| `median(x)` | 奇数取中间一项，偶数对中间两项做线性插值。[类型与数值示例](/zh/spec/archive/pg_agg/#exact) |
| `product(numeric) → numeric` | 串行连乘有限值，保留乘积符号。可表示的连乘含零时结果为零，某一步超出 numeric 范围报 `22003`。 |
| `weighted_avg(float8, float8) → float8` | 逐行接收 (x,w)，返回 `sum(w*x)/sum(w)`。缺任一值跳过，权重须有限且非负，x 须有限。零权重无贡献，总权重为零返回 NULL。 |
| `skewness(float8)`、`kurtosis(float8) → float8` | 采用校正的样本偏度与样本超额峰度（正态总体基准为 0）。分别至少需 3、4 个有限值，方差为零或样本不足返回 NULL。按中心矩合并，验收包括均值很大而离差很小的样本。 |
| `top_k(x, k int) → 与 x 同类型的值构成的数组` | 按出现次数降序，次数相同按值升序，最多 k 项。空组返回有类型的空数组。首批接受 int4、int8 和确定性排序规则的 text。k 须为组内恒定正整数，保留所有不同值的频次，不能拼接各分片各自的前 k 项。 |
| `histogram(x float8, lo float8, hi float8, n int) → bigint[]` | n 个等宽桶，左闭右开，末桶含 hi，界外值忽略。lo、hi 和 n 组内恒定，lo < hi、n > 0，所有浮点参数须有限。有有效观测但全在界外返回 n 个零。无有效观测返回 NULL。 |

浮点加权与中心矩须避免中间乘法溢出或大数相减丢失有效位。单笔 `(x,w) = (1e308,2)` 的加权平均仍应是 `1e308`。对 `[1,2,3,4]`，校正样本偏度应为 0、超额峰度应为 −1.2。把这四个样本各加 1e12 再重算，结果须在容差内一致。计数和桶频使用受检整数运算，合法输入的最终结果超出返回类型时报告 `22003`。

P2 保留几何平均、调和平均、NPV 和 Chatterjee ξ。几何、调和平均先定零与负值的定义域，NPV 先定期初或期末折现及时间序号。ξ 按论文定义处理同值与常量序列，固定可复核的并列处理后再引入。GPL 的 xicor 只作公开行为对照。[Chatterjee 原论文](https://arxiv.org/abs/1909.10140)

## XIRR 与数值边界 {#xirr}

`agg.xirr(amount float8, ts timestamptz [, guess float8]) → float8` 是普通聚合。建议用 `agg.xirr(amount, ts, 0.1 ORDER BY ts, id)` 建立稳定的输入顺序。以首笔有效现金流的瞬时为基准，按实际经过秒数除以 `365 * 86400` 得到每笔的年数 t，求使 `Σ amount / (1+r)^t = 0` 的年利率 r，要求 r > −1。相同瞬时的相邻现金流可相加，零金额不参与折现。时间戳保留日内精度。在电子表格中比对日历日期，要用 UTC 零点构造 timestamptz，避免夏令时造成小时差。[financial 接口与初值](https://pgxn.org/dist/financial/1.0.1/) · [1.0.1 求根与时间单位](https://github.com/intgr/pg_financial/blob/v1.0.1/src/xirr.c)

兼容入口对 NULL 金额或时间报错，草案采用 `22004`。业务要跳过这些行时显式写 `FILTER`。缺省或首行的 NULL guess 采用旧扩展的年化收益初猜，电子表格算例显式传 0.1。金额和时间须有限，显式初值须有限且大于 −1，否则报 `22023`。空组、净现金流全同号、有效瞬时不足两个、在上限内未找到满足残差的有限根，都返回 NULL。正负现金流都有也可能无根或有多个根。多根时保留从指定初值收敛到的根。求解用有界迭代（基线 50 次），检查导数、步长和归一化残差，防止产生无穷结果或假收敛。累加折现前扩大时间差运算范围，防止极端时间戳相减溢出。

验收用相隔 365 天的 −100、110 对照 0.10。相隔各 365 天的 −100、230、−132 有 0.10 和 0.20 两根，用 0.09 与 0.21 分别作初猜。对每个返回的根，用高精度数值代回折现式，要求净现值绝对值不超过各笔折现额绝对值之和的 1e-12。另测乱序、同刻抵消、单一方向、闰日、跨时区同一瞬时和接近 −1 的初值。

Excel 帮助页给出 0.373362535（显示 37.34%）。用它列出的五笔金额和日期按 365 天折现，二分求根约为 0.3733625335188315。验收时用后者检查数值精度，再核对电子表格显示的 37.34%。LibreOffice 的五笔算例按同一方法求根约为 0.1828434858207836，显示为 18.28%。这些是参考方程的根，pg_agg 的实现仍待测试。[Excel XIRR](https://support.microsoft.com/en-us/excel/functions/xirr-function) · [LibreOffice Calc XIRR](https://help.libreoffice.org/latest/en-US/text/scalc/01/04060118.html#hd_id3147485)

## 部分聚合与状态内存 {#execution}

把一个分组拆给多个进程，需要查询允许无序地划分输入，两个部分状态能合成与整组等价的状态，调用的运算也能在并行进程安全执行。PostgreSQL 按聚合签名登记能力，同一个多态签名的并行标志不能随实参类型变化。若它能调用未经审查的用户类型比较或收发函数，先按串行交付。需要并行时采用可静态区分、已审核的类型签名。同一聚合层有调用带 `ORDER BY`、`DISTINCT` 或使用有序集等不支持的形式时，该层不能作部分聚合，底层扫描仍可能并行。[PostgreSQL 并行计划](https://www.postgresql.org/docs/19/parallel-plans.html#PARALLEL-AGGREGATION)

| 首版执行方式 | 对象与依据 |
| --- | --- |
| 可合并的候选 | 按键选行合并胜出候选，去重做集合并集，直方图按桶相加，加权平均合并分子与分母，高阶矩合并样本数、均值及中心矩。精确 Top-K 先合并完整频次表。打乱分块、交换左右状态并改变合并树，复核结合性及换序后的结果或浮点误差。 |
| 保留串行聚合 | `first` / `last`、向量首末值依赖到达顺序。兼容分位沿用首行 q。旧 XIRR 的初猜与到达次序有关。各 worker 的分位数、中位数、XIRR 结果本身均不足以还原整组。新 median 先串行。将来须合并完整样本或等价的精确状态，并通过内存验收。 |
| 窗口或标量执行 | 专用窗口函数由 `WindowAgg` 执行。单数组统计、加权数组和 `statkit_*` 为标量调用。二者均无聚合 `COMBINEFUNC` 验收项。 |

可合并的聚合声明 `COMBINEFUNC` 和聚合本身的 `PARALLEL = SAFE`。拟跨进程传递的 `internal` 状态还需 `SERIALFUNC(internal) → bytea` 与 `DESERIALFUNC(bytea, internal) → internal`。普通 SQL 状态可用内核传输。`internal` 的 combine 函数不能声明 `STRICT`，要能合并两个空状态，并在左状态为空时把右状态复制到目标聚合上下文。编码记录格式版本、类型、长度和计数，解码先校验边界及一致性，损坏报 `XX001`。进程指针、排序句柄及 `Datum` 地址不进传输格式。[CREATE AGGREGATE](https://www.postgresql.org/docs/19/sql-createaggregate.html)

精确分位、median 和 XIRR 的状态最坏随行数增长，去重与 Top-K 随不同值个数增长，直方图随桶数、向量统计随宽度增长。P0 对扩展自管的一个活动状态采用建态时的 `work_mem` 为预算。扩容前把容量、变长载荷、排序副本、输出及序列化工作区计入峰值。合并时计入同时存活的两个状态和新缓冲区。先检查维度、乘加与 PostgreSQL 分配上限，再分配。超预算报 `54000` 并提示缩小分组或帧，允许误差的查询可自行选用近似扩展。此版本不把部分结果截断为近似值。多个组、多个聚合或多个 worker 可各占一份预算，`work_mem` 本身不会替扩展限制整个查询的 RSS。[PostgreSQL 资源配置](https://www.postgresql.org/docs/19/runtime-config-resource.html#RUNTIME-CONFIG-RESOURCE-MEMORY)

用 `AggCheckCallContext` 找到所属聚合上下文。跨行保存的文本、数组、numeric 等按引用值须复制到该上下文，替换胜出行时释放旧副本。每行的解包和比较使用短命上下文，窗口重复终结用只读状态或在工作副本上排序。分组结束、重扫、帧重启、报错和取消都要回收所属分配。非 palloc 资源登记清理回调。在长循环中检查中断。在数组输出及序列化尺寸越界处报 `54000`，计数器溢出或结果超出 SQL 返回类型的范围时报 `22003`。[聚合函数的内存上下文](https://www.postgresql.org/docs/18/xaggr.html#XAGGR-SUPPORT-FUNCTIONS)

## 排除项与许可 {#exclusions}

- hll、tdigest、topn、datasketches、ddsketch 继续由专用扩展提供。其可存储的摘要和跨节点合并协议超出本项目范围。topn 的公开状态是 JSONB。Citus 对 hll、topn、tdigest 有专门的分布式聚合支持。`agg.top_k` 从完整频次表独立实现，不读取 AGPL topn 的实现或复制其测试。[TopN 公开接口](https://github.com/citusdata/postgresql-topn/blob/master/README.md) · [Citus 分布式聚合](https://docs.citusdata.com/en/stable/develop/reference_sql.html)
- arraymath、floatvec 的数组逐元素算术留给原扩展。arraymath 的自定义运算符（如 `@>`、`@<`）涉及既有 SQL 解析，PG 18 已提供 `array_sort`。向量来源中附带的逐元素算术同样在此范围之外。[PG 18 数组函数](https://www.postgresql.org/docs/18/functions-array.html)
- pg_math 关联 GPL 的 GSL，timescaledb_toolkit 有 Timescale License 覆盖的部分。两者均排除。磁盘类型、hook、后台进程也不引入。[GSL](https://www.gnu.org/software/gsl/) · [Toolkit 许可证](https://github.com/timescale/timescaledb-toolkit/blob/1.29.0/LICENSE)

项目拟用 Apache-2.0。移植宽松许可来源前，对照指定发行包逐文件核对授权，在源码、NOTICE 及二进制分发材料保留原版权、条件和免责声明。GPL、AGPL、LGPL 及无明确授权的实现走 clean-room，只参考规范、公开接口、可公开复核的输入输出向量，自写实现和测试。[各来源与许可依据](/zh/spec/archive/pg_agg/compatibility/#baseline)

## 发布验收 {#acceptance}

| 验收项 | 执行方法与通过条件 |
| --- | --- |
| 旧接口与升级 | 每个阶段固定旧包版本、安装/升级 SQL 和平台补丁。在同库不同 schema 限定调用新旧函数，跑该阶段所涉上游 regress。11 类全部交付后汇总全部适用用例，排除接口和已知差异逐项登记。全新安装、旧版 pg_agg 更新和跨 PG 大版本升级后核对签名、权限、视图依赖及相同输入的结果。 |
| NULL、排序与精度 | 固定种子生成重复键、乱序、空组、全 NULL、NULL 载荷/键/数组元素、变长数组及极端数值，随机分组和移动帧。用 [SQL 对照用例](/zh/spec/archive/pg_agg/compatibility/#probes) 及逐帧子查询复算。精确值、类型、数组形状和已定义的顺序须一致。同键未定序的结果只检查是否属于胜出候选。浮点有限且远离零时相对误差 ≤ 1e-12。参考值绝对值小于 1 时用绝对误差 ≤ 1e-12。分别核对 NULL、NaN、无穷和正负零。 |
| 并行与滑窗 | 对已承诺无序部分聚合的签名分别设置 `max_parallel_workers_per_gather = 0` 和 `4`，在足够大的已分析普通表上先测整数去重。对已开放并行的 argmax 重载以非空唯一全键测试。用 `EXPLAIN (ANALYZE, VERBOSE, FORMAT JSON)` 确认实际启动 worker，存在 Partial 和 Finalize 两阶段，再比结果。只有 Gather 或 Parallel Scan 不算通过。对有序调用和 WindowAgg 另查计划和输出。滑窗将逆转移结果与每行重新聚合对照，覆盖 ROWS、RANGE、GROUPS、EXCLUDE 及空帧。 |
| 内存与释放 | 调低 `work_mem`，改变单组基数、组数、重复率、向量宽度及 worker 数，分别让转移、合并、序列化、最终输出触顶。核对 SQLSTATE、取消后连接可用、重复查询后长期内存上下文没有累积。记录进程峰值、临时文件和串并行之差。畸形/截断状态用内部测试输入验证。 |
| 性能 | 目标是各已吸收操作在同等正确性和预算下性能不低于旧扩展。同机同 PG、相同输入、索引、计划和缓存条件，分别测试大单组、多小组、高/低重复、固定宽度滑窗。预热后重复测耗时、吞吐和峰值内存，保存数据生成 SQL 与计划。基线在同一预算能完成时，以重复运行的中位耗时比较。若差距落在测量波动内，增加重复次数再判。 |

## 发布前的取舍 {#open-questions}

- **扩展名。** 首个包发布前须解决已有同名项目的 control 文件冲突，另定可共存的扩展名，或与原项目明确接续关系。另核业务 schema `agg` 的属主和既有对象。[迁移前核验](/zh/spec/archive/pg_agg/compatibility/#migration)
- **精确状态能否落盘。** 首版超过预算报错。若目标负载经常触顶，再比较按组落盘与内核有序集的耗时、临时空间及取消后清理情况。
- **哪些签名能启用优化。** 以各签名的精度、峰值内存及多版本差分决定是否启用部分聚合或逆转移。未达标的签名保留串行或按帧重算，并记录原因。
