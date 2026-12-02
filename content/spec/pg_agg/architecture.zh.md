---
title: "pg_agg 架构方案"
linkTitle: "架构方案"
weight: 20
icon: "fa-solid fa-sitemap"
description: "pg_agg 在 agg 模式下补充分组与滑动窗口所需的精确聚合。首版交付 6 名 11 签名，六环共 60 名 83 签名。本页给出原生 SQL 对照、已有性能测量和旧扩展逐包迁移的边界。"
date: 2026-12-02T00:00:00+08:00
author: "Codex"
draft: true
spec_status: maintained
---

## 结论 {#verdict}

本页维护 0.6.0 的六环架构与性能验收。12 月 1 日的 PostgreSQL 18.7 原型、计划及测量列在[三条查询](#queries)。12 月 2 日的新桩实测列在[验收](#acceptance)，内核证据固定到 `REL_19_0`（`5c839a2a08b9b87a349be97371fac6c5a2873b10`）。[历史主稿](/zh/spec/archive/pg_agg/) · [原兼容清单](/zh/spec/archive/pg_agg/compatibility/)

SQL 扩展 `pg_agg` 在固定 schema `agg` 提供分组与滑动窗口使用的普通聚合，补足按键选行、精确分位和去重。它以完整参数与分组键、支持函数、并行安全性和计划成本为条件，争取哈希分组和部分聚合。

第 0–4 环交付普通聚合，第 5 环交付数组标量。每个阶段均有可核对的参考式和迁移范围。[接口设计](/zh/spec/pg_agg/api/)

### 大边界 {#boundary}

候选能力先过两项技术条件。

1. **只用普通 SQL 类型。** 不引入新的存储类型、磁盘格式、索引、钩子或后台进程。输入和输出都是数值、文本、时间、数组这些已有类型。
2. **由输入多重集及显式参数决定结果。** 允许声明排序键、并列等价类和浮点误差。结果顺序、选样名次和根选择都须给出可复算的规则。

还须有可指认的查询或旧入口、能核对的改写，以及在支持的发行版上不新增外部构建包的实现。结果按[全景规划](#rings)分期。由其他扩展负责的能力见[不收](#scope-never)。

### 六环交付清单 {#rings}

| 环 | 能力 | 新函数 | 吸收哪些来源的能力 | 各环验收依据 |
| --- | --- | --- | --- | --- |
| 0，首版 | 按键取一行、精确分位、去重计数 | `max_by(v,k)`、`min_by(v,k)` 各一个，`quantile_disc` 两个、`quantile_cont` 四个、`median` 两个、`count_distinct` 一个 | first_last_agg、argm、quantile 的有条件改写，lower_quantile、count_distinct 另给旧 SQL 后备式 | 通用 `median` 和 `count_distinct` 在规定滑动帧上的速度至少达到两层原生写法的 2 倍 |
| 1，同状态延伸 | 每组按最大或最小键取前 n 行、众数、去重数组、MAD、截尾统计 | `max_by(v,k,n)`、`min_by(v,k,n)`、`most_common`、`set_agg`、`mad`、`trimmed_avg` 和四个截尾方差或标准差 | first_last 的头尾 n 项、count_distinct 的数组出口、trimmed_aggregates、median、pg_median_utils 的滚动中位数及 extra_window_functions 的帧内众数 | 首版通过验收，备齐两种排序方向的 `LIMIT n` 参考式、有界堆预算和合并用例 |
| 2，矩与加权 | 加权均值、总体方差、离散分位，偏度、峰度，一维直方图 | `weighted_avg`、`weighted_var_pop`、`weighted_stddev_pop`、`weighted_quantile_disc`、四个偏度/峰度、`histogram` 一维形式 | weighted_mean、weighted_stats、pg_running_stats；weighted_statistics 的插值、稀疏权重另列迁移差异 | 逐个核对数值契约、容差和参考向量 |
| 3，带键的序列 | 按日期结算的不规则现金流收益率 | `xirr` 两个重载 | financial，仅限接受整日计时和新求根规则的调用 | 通过单根、多根、全零和不收敛参考向量 |
| 4，按下标的向量聚合 | 每行一个数组，跨行按位置计数、求和、均值、极值、方差、加权平均和按键取值。二维与多维直方图由 `histogram` 的多维形式承担 | `vec_count`、`vec_sum`、`vec_avg`、`vec_min`、`vec_max`、四个 `vec_` 方差、`vec_weighted_avg`、`vec_max_by`、`vec_min_by` | aggs_for_vecs | 与上游确认分工 |
| 5，数组入口 | 前面各环的聚合对单个数组求值 | `array_` 开头的 24 个，如 `array_median(a)`、`array_quantile_cont(a, q)`、`array_most_common(a)` | aggs_for_arrays、pg_statkit 的描述统计、weighted_statistics 的基础部分 | 约定为结果等于对 `unnest(a)` 求同名聚合。逐个核对与旧函数的差别 |

第 0 环 **6 个名称、11 个签名**。六环共 **60 个名称、83 个签名**，其中聚合 51 个签名，第 5 环的 24 个数组标量名称合计 32 个签名。按 11 个已打包来源判定，**整包可替代 / 有条件迁移 / 缺覆盖**在首发为 **0 / 3 / 8**，六环交付后为 **0 / 6 / 5**。至少一项能力有去向是 **11/11**，首发整包可替代是 **0/11**。另有 7 个未打包来源，独立列在[逐包清单](#legacy)。几何、调和及时间加权平均的去向见[接口设计](/zh/spec/pg_agg/api/#reserved)。

先交付有原生参考式、能复用状态结构并有直接查询需求的入口。第 5 环复用逐行算法，在单个数组上求值，用相关 `unnest` 子查询作对照。

表中环号对应 0.1.0 至 0.6.0 的交付顺序。逐环实测与源码提交见 `pg_agg/ACCEPTANCE.md`。

### 首版做 {#scope-now}

| 聚合 | 结果等于哪条原生 SQL |
| --- | --- |
| `agg.max_by(v, k)`、`agg.min_by(v, k)` | `(SELECT v FROM g WHERE k IS DISTINCT FROM NULL ORDER BY k DESC LIMIT 1)`，取最小改用 `ASC`。两侧使用同一排序规则，胜出行的载荷可以为 NULL 或数组 |
| `agg.quantile_disc(x, q)` | `percentile_disc(q) WITHIN GROUP (ORDER BY x)` |
| `agg.quantile_cont(x, q)`、`agg.median(x)` | `percentile_cont(q) WITHIN GROUP (ORDER BY x)`，`median` 即 q = 0.5 |
| `agg.count_distinct(x)` | `count(DISTINCT x)` |

首版为上述 11 个签名设计合并与收发；仅经回调与并行状态传递验收的实现登记 `PARALLEL SAFE`。分位和去重另设可逆的移动状态。普通聚合的 `q` 逐行传入，核对后用每组同一 `q` 作有序集直接参数。每状态超限报 `54000`。随首版发布五个来源的改写与限制，`set_agg` 于第 1 环交付。

### 不收 {#scope-never}

| 原因 | 涉及的项目 | 说明 |
| --- | --- | --- |
| 需要持久状态或属于已有类型 | hll、tdigest、ddsketch、omnisketch、hdr_histogram、datasketches、topn，以及 roaringbitmap、istore、int128、pgvector 自带的聚合 | 草图与类型操作由原项目维护。TopN 虽可用 JSONB 表示摘要，仍有专用的频次估计、合并和提取语义 |
| 依赖行序的专用窗口函数 | extra_window_functions | PG 19 为五个导航函数提供空值语法，PG 15–18 需要兼容入口时可继续使用旧包。28 个窗口签名中只有帧内众数有聚合方向，并列规则仍不同。[2.0 说明](https://github.com/xocolatl/extra_window_functions/blob/v2.0/README.md) |
| 领域口径要有人负责 | pg_statkit 的效应量、weighted_statistics 的稀疏权重与 Harrell–Davis 分位、xicor、vasco、pg_math、pgquant、pg_ta、fbsql | 效应量、相关性检验、分布函数和量化金融属于统计包。xicor 和 vasco 是 GPL-3.0 |
| 其他扩展的职责 | 数组逐元素算术、哈希指纹聚合、压缩字典训练、文档归并 | 数组算术归原项目。行指纹与多重集哈希由 pg_hash 另审，两家首版均不交付哈希指纹聚合。`compression.zstd_train_dict` 由压缩扩展规定样本顺序、版本及容量。JSON 拼装用内核，自定义深层求和另按领域定义。[哈希范围](/zh/spec/pg_hash/design/#about) · [字典训练](/zh/spec/pg_compression/design/#dict) |
| 内核已有或已过时 | range_agg、intagg、pg_bitcount、popcount、argm 的 `anyold` | `range_agg` 在 PG 14 进了内核，`bit_count` 同在 PG 14，`any_value` 在 PG 16。intagg 在 contrib 里标为过时 |
| 许可不允许移植 | timescaledb_toolkit | Timescale License。蜡烛图可以用 `min_by`、`max_by`、`max`、`min` 四个聚合写出。时间加权平均不在这一轮的范围内，接口稿给它留了位置。其余功能依赖可存储的中间类型 |
| 设计上不做 | 旧名兼容层、为 PG 15–18 补窗口空值语法、扩展内部落盘的精确分位 | 给出按签名的迁移条件。预算耗尽报 `54000`。有序集分位或原生去重可利用外部排序，仍受磁盘与结果尺寸约束 |

累积帧中的最后一个非空值可在明确行序后用 `max_by … FILTER … OVER` 求得；帧内众数和中位数也可用普通聚合。`lag`、`lead`、`nth_value` 的偏移语义，以及 `ema`、`run_length` 所需的前序状态，归窗口函数。PG 19 的 `IGNORE NULLS` / `RESPECT NULLS` 只适用于 `lag`、`lead`、`first_value`、`last_value`、`nth_value`，普通聚合即使用 `OVER` 也不接受。[func-window.sgml:268–288](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/func/func-window.sgml#L268-L288) · [parse_func.c:530–536](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_func.c#L530-L536)

`bit_xor(h)` 可作无序校验，但同一哈希出现偶数次就抵消。即便同时保存行数，`{1,1}` 和 `{2,2}` 的计数都是 2，异或都是 0。需要表示重复次数的指纹项目应另定编码、合并与碰撞合同；精确 `count_distinct` 的内部哈希表仍逐键比较相等。[pg_aggregate.dat:550–551](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_aggregate.dat#L550-L551) · [int8.c:1242–1247](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/int8.c#L1242-L1247)

## 资料范围 {#sources}

- 本仓库的主稿、兼容页和[共同设计约定](/zh/spec/extension-design/)。
- 11 个已打包来源的安装 SQL、C 或 Rust 源码及原项目说明。另核对历史同名项目 `mikeizbicki/pg_agg`，它不计入这 11 包。
- 本页引用的 pgext 固定快照 `23340ed` 含 2,818 条数据记录。12 月 1 日的目录调查另记检索口径为 2,867 项，关键词初筛 143 项，约 90 项与聚合相关，读取了其中 20 个未打包项目的默认分支。这次整包迁移统计的分母固定为 11。[固定目录 CSV](https://github.com/pgsty/pgext/blob/23340ed9d2f92cf046e0c2427988a0c821437983/db/universe.csv)
- 内核行为引用 `REL_19_0`。2026-12-01 的上游调查另查 `master` 的固定提交 `cb94cb4`（20devel）和 PG 19 分支点 `9cfd19b`（2026-06-29）。PG 19.0 发布于 2026-11-19。[release-19.sgml:5–10](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/release-19.sgml#L5-L10)
- CommitFest 编号 41 至 63 共 23 期的完整列表，按标题筛选后打开约 40 个条目。站内搜索需要登录，没有使用。pgsql-hackers 存档用站内搜索，每个检索词只读了第一页 20 条。
- DuckDB 2.0、Snowflake 的文档和 Spark 的源码，用来核对 `max_by` 的 NULL 约定。
- 本页的设计期原型测量来自 PostgreSQL 18.7（Homebrew），Apple M5 Max，18 核，128 GB 内存，macOS 27.2。0.6.0 成品的基准和平台见实现仓库 `pg_agg/ACCEPTANCE.md`，其中窗口门槛使用 M1 和 M3 上的 PG 18.7。


## 用三条查询衡量 {#queries}

18.7 试验表 `txn(id,acct,merchant,ts,amount,note)` 有 1000 万行、10 万个账户（每个约 100 行）、1000 个商户（每个约 1 万行）。30% 备注为 NULL，同一账户内 ts 唯一。设置为 `shared_buffers = 4GB`、`work_mem = 256MB`、`jit = off`。每条查询用 `EXPLAIN (ANALYZE, TIMING OFF)` 跑 3 次取中位数。“串行”和“4 并行”表示 `max_parallel_workers_per_gather` 分别设为 0、4，实际计划列在表中。

第 0 环分别验收最近 10 行的中位数、最近 1000 行的中位数、最近 100 行的去重计数。每个场景使用同一实例、同一份数据、同一 PostgreSQL 后端，串行运行三对查询，顺序为「原生／扩展、扩展／原生、原生／扩展」。原生三次耗时的中位数除以扩展三次耗时的中位数，每个场景均须达到 **2 倍**。按平台逐项登记。保存源码提交、主机与负载、服务器版本与设置、两条 SQL、六份执行计划及各次耗时。跨轮基线仅供历史对照。

测量使用 2026-12-01 的约 700 行 C 原型，只有 `max_by(text, timestamptz)`、`median(float8)`、`count_distinct(bigint)` 三个具体入口。原型实现了合并与收发，分位和去重带逆转移。对照原生 SQL 的 10 万个分组、1000 个分组的并行合并及 20 万行滑动窗口，既有记录均无差异。它没有通用类型路径或状态预算，表中数字只描述该环境、查询和原型；正式实现须按[验收](#acceptance)重新核对。测量原件在 `~/tmp/ext-site/pg_agg-claude-20261201/`。

### 每个账户最后一笔交易的备注 {#q-last}

| 写法 | 串行 | 4 并行 | 计划 |
| --- | --- | --- | --- |
| `DISTINCT ON (acct) … ORDER BY acct, ts DESC` | 6.4 s | 2.4 s | 全表排序后去重 |
| `(array_agg(note ORDER BY ts DESC))[1]` | 6.7 s | 2.9 s | 全表排序后分组 |
| `row_number() OVER (…) = 1` | 4.8 s | 1.8 s | 全表排序后过窗口 |
| 与 `max(ts)` 的结果回连 | 4.3 s | 4.1 s | 扫描两次，时间并列时返回多行 |
| `to_jsonb(max(ROW(ts, note)))->>'f2'`（PG 18 起） | 4.9 s | 1.3 s | 哈希分组，可部分聚合 |
| 原型 `max_by(note, ts)` | 4.2 s | 0.8 s | 哈希分组，可部分聚合 |
| `LATERAL (… ORDER BY ts DESC LIMIT 1)`，有账户维表和 `(acct, ts)` 索引 | 0.4 s | 未测 | 每个账户一次索引探测 |

有合适的索引和维表时，原生的 `LATERAL … LIMIT 1` 只读 10 万行，任何聚合都比不过它。索引不是总有帮助：同一个索引存在时，规划器给 `DISTINCT ON` 选了索引扫描加增量排序，用了 12.5 秒，比没有索引时还慢。没有索引，或者同一趟扫描还要别的汇总列时，才轮到聚合。下表是同一条查询再取笔数和总额。

| `count(*), sum(amount)` 之外再取最后一笔备注 | 串行 | 4 并行 |
| --- | --- | --- |
| 不取，只算笔数和总额 | 3.1 s | 1.0 s |
| `(array_agg(note ORDER BY ts DESC))[1]` | 7.5 s | 3.2 s |
| `to_jsonb(max(ROW(ts, note)))->>'f2'` | 5.6 s | 1.6 s |
| 原型 `max_by(note, ts)` | 5.2 s | 1.0 s |

不计带索引的写法，原型相对各原生写法串行快 1.0 到 1.6 倍，并行快 1.6 到 5 倍。18.7 测试中的匿名字段直取和直接转具名复合类型均报错，表中实测采用 JSON 提取文本。内核还支持带列定义的有类型取值。例如先求 `max(ROW(ts,id,note)) AS r`，再用以下查询取出 `text` 备注。当时间与 id 可并列时，`max(record)` 还比较载荷，须与业务的并列约定核对。[rowtypes.sql:314–318](https://github.com/postgres/postgres/blob/REL_19_0/src/test/regress/sql/rowtypes.sql#L314-L318) · [rowtypes.out:854–863](https://github.com/postgres/postgres/blob/REL_19_0/src/test/regress/expected/rowtypes.out#L854-L863)

```sql
SELECT s.acct, u.note
FROM (SELECT acct, max(ROW(ts, id, note)) AS r FROM txn GROUP BY acct) AS s
CROSS JOIN LATERAL unnest(ARRAY[s.r]) AS u(ts timestamptz, id integer, note text);
```

### 逐行计算最近十笔交易的中位数 {#q-median}

内核不接受 `percentile_cont(0.5) WITHIN GROUP (ORDER BY amount) OVER (…)`。原生写法要么先用 `array_agg(amount) OVER w` 把每行的帧收成数组，再在外层对数组求分位，要么对每一行回查一次。

| 写法 | 行数与帧宽 | 耗时（串行） |
| --- | --- | --- |
| 两层：`array_agg OVER w`，外层 `unnest` 后 `percentile_cont` | 1000 万行，最近 10 行 | 26.6 s |
| 原型 `median(amount) OVER w` | 同上 | 6.6 s |
| 内核 `avg(amount) OVER w`，仅作参照 | 同上 | 9.8 s |
| `LATERAL` 按索引回查最近 10 行 | 100 万行，最近 10 行 | 13.3 s |
| 两层写法 | 100 万行，最近 1000 行 | 182.3 s |
| 原型 `median(amount) OVER w` | 同上 | 1.8 s |

帧宽 10 和 1000 的原型对照分别约差 4 倍和 100 倍。两层写法重建并排序帧，原型插入一个值、移走一个值。表中 `avg(float8)` 为内核对照，浮点 `sum` 和 `avg` 没有逆转移，帧头移动时可能重算或复用同帧结果。[合并与逆转移](#composability)

分组求中位数的结果随分组大小而变。

| `GROUP BY` 求中位数 | 串行 | 4 并行 |
| --- | --- | --- |
| 按商户（1000 组，每组约 1 万行）`percentile_cont` | 3.3 s | 3.0 s |
| 同上，原型 `median` | 1.2 s | 0.4 s |
| 按账户（10 万组，每组约 100 行）`percentile_cont` | 3.2 s | 3.3 s |
| 同上，原型 `median` | 5.2 s | 1.2 s |

小分组、串行时原型比内核慢。这时内核走排序加分组聚合，原型走哈希分组，而 10 万个分组的哈希聚合只算 `count(*)` 和 `sum` 就要 3.1 秒，见[上一节](#q-last)第二张表的第一行。

### 精确去重计数 {#q-distinct}

| 写法 | 串行 | 4 并行 |
| --- | --- | --- |
| 按账户数商户（10 万组），`count(DISTINCT merchant)` | 4.5 s | 4.5 s |
| 同上，先 `SELECT DISTINCT` 再 `count(*)` 的两层写法 | 6.5 s | 6.5 s |
| 同上，原型 `count_distinct` | 6.4 s | 2.0 s |
| 按商户数账户（1000 组），`count(DISTINCT acct)` | 5.4 s | 5.0 s |
| 同上，两层写法 | 4.3 s | 4.3 s |
| 同上，原型 | 3.0 s | 1.0 s |
| 全表 `count(DISTINCT acct)` | 1.4 s | 1.4 s |
| 同上，两层写法 | 2.4 s | 0.8 s |
| 同上，原型 | 1.0 s | 0.2 s |
| 逐行数最近 100 笔里的不同商户，两层写法 | 91.9 s | 未测 |
| 同上，原型 `count_distinct(merchant) OVER w` | 7.0 s | 未测 |

18.7 上小分组串行由内核更快，大分组原型快 1.4 到 1.8 倍。局部 `DISTINCT` 使本层不能拆分聚合，上表并行设置下原型比 `count(DISTINCT)` 快 2 到 6 倍。两层 `SELECT DISTINCT` 的扫描和去重仍可能并行。滑动帧的两层原生写法比原型慢 13 倍。[count_distinct 3.0.2](https://github.com/tvondra/count_distinct/blob/v3.0.2/README.md)

### 三组数字说明什么 {#q-summary}

- 提速集中在两处：滑动窗口（4 到 100 倍）和并行分组（1.6 到 8 倍）。
- 串行普通分组的原型与较好的原生写法大致持平，小分组还会更慢。各表仅用于选择正式实现的验收场景。
- 有合适索引的取最后一行，以及 PG 18 之后的 `max(record)`，是按键取值真正的原生对手。

## 历史兼容方案与现行接口 {#options}

历史方案 A 计划把 11 个来源的旧签名收进同一个扩展，另加规范名。原兼容清单列出 186 个用户可见的函数和聚合，其中 28 个窗口函数、86 个按位置聚合的重载、49 个数组标量函数。

当前采用方案 B，按查询能力分六环交付。首版 6 个名称、11 个签名，六环 60 个名称、83 个签名。下列 A 段展示旧提案中的调用，B 段展示本页的首版接口。

同一个任务，两种方案的写法如下。任务是每个账户的笔数、总额、最后一笔的备注、金额中位数和去过的商户数。

```sql
-- 方案 A：旧名并存
SELECT acct, count(*), sum(amount),
       agg.last(note ORDER BY ts, id)   AS last_note,  -- 跳过 NULL，取不到“最后一行”
       agg.quantile(amount, 0.5)        AS p50,        -- 离散口径，偶数样本取下中位
       agg.count_distinct(merchant)     AS merchants   -- 空组返回 NULL
FROM txn GROUP BY acct;

-- 方案 B：新接口
SELECT acct, count(*), sum(amount),
       agg.max_by(note, ROW(ts, id))    AS last_note,  -- 最后一行，备注为 NULL 就返回 NULL
       agg.median(amount)               AS p50,        -- 与 percentile_cont(0.5) 相同
       agg.count_distinct(merchant)     AS merchants   -- 空组返回 0，与 count(DISTINCT) 相同
FROM txn GROUP BY acct;
```

方案 A 的局部 `ORDER BY` 使这一聚合层不能用哈希分组或部分聚合，同层的 `count(*)`、`sum(amount)` 也失去这些路径。已有索引或有序路径可满足顺序要求，其他层和扫描仍可能并行。[prepagg.c:240–250](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/prep/prepagg.c#L240-L250) · [planner.c:4142–4166](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/plan/planner.c#L4142-L4166)

采用新接口有以下依据。

- 旧入口对同一数据有不同约定。`first` 跳过 NULL 载荷，`argmax` 保留 NULL 载荷、逐键优先选非 NULL，旧 `count_distinct` 对空状态返回 NULL。旧 `quantile` 与 `percentile_disc` 在已核对的有效固定 q 上同秩，对变动参数和 NaN 的行为仍有区别。
- 共存期间旧视图、物化视图仍依赖旧函数 OID。改写时需逐一重建有关定义并核对列类型，类型有变化时还要迁移下游依赖；单独安装新扩展不会改变已有绑定。[view.c:290–308](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/commands/view.c#L290-L308)
- 收能力不等于收签名。aggs_for_vecs 的 86 个重载从零设计是 12 个聚合名，三个来源的 49 个数组标量函数是 24 个 `array_` 函数。接过旧签名，就要对每个来源各自的口径负责。
- 每一环按适用情况单独验收合并、收发、逆转移、资源上限与结果差分。不能增量恢复的帧仍可重算。

## 语义：哪些意图需要单独入口 {#semantics}

### 最早一行的值与首个非空值 {#first-row}

```sql
CREATE TEMP TABLE txn_demo(acct text, id int, ts timestamptz, amount numeric, note text);
INSERT INTO txn_demo VALUES
  ('A', 1, '2026-11-03 09:00+00', 100, NULL),
  ('A', 2, '2026-11-03 09:00+00', 250, '退款'),   -- 与 id 1 同一时刻
  ('A', 3, '2026-11-03 10:00+00',  80, '补差'),
  ('A', 4, '2026-11-03 11:00+00',  40, NULL),
  ('A', 5, '2026-11-03 11:00+00',  60, '尾款'),   -- 与 id 4 同一时刻
  ('B', 6, '2026-11-03 08:00+00',  10, NULL);
```

| 意图 | 写法 | 账户 A | 账户 B |
| --- | --- | --- | --- |
| 最早一行的备注 | `agg.min_by(note, ROW(ts, id))` | NULL | NULL |
| 首个非空备注 | `agg.min_by(note, ROW(ts, id)) FILTER (WHERE note IS NOT NULL)` | 退款 | NULL |
| 最后一行的备注 | `agg.max_by(note, ROW(ts, id))` | 尾款 | NULL |
| 只按时间，不打破并列 | `agg.min_by(note, ts)` | NULL 或“退款” | NULL |

期望值用内核的 `(array_agg(note ORDER BY ts, id))[1]` 及其 `FILTER` 形式在 18.7 上核对过。第四行也实测了：同一组数据，按 id 升序喂给聚合得到 NULL，按 id 降序喂得到“退款”。

需要单独入口的只有“按键选行”。“非空”是一个过滤条件，`FILTER` 已经能表达。反过来不成立：入口若默认跳过 NULL 载荷，“最后一行的备注恰好为空”就写不出来了。所以 `max_by` 返回胜出行的值，值可以是 NULL。各系统在这一点上不一致。DuckDB 的 `arg_max` 跳过值为 NULL 的行，另设 `arg_max_null` 保留它。Snowflake 的 `MAX_BY` 和 Spark 的 `max_by` 只跳过键为 NULL 的行。本方案取后一种。[DuckDB 2.0 聚合函数](https://duckdb.org/docs/2.0/sql/functions/aggregates.html) · [Snowflake MAX_BY](https://docs.snowflake.com/en/sql-reference/functions/max_by) · [Spark 的实现](https://github.com/apache/spark/blob/master/sql/catalyst/src/main/scala/org/apache/spark/sql/catalyst/expressions/aggregate/MaxByAndMinBy.scala)

其余约定如下。

- 仅当键整体为 SQL NULL 时跳过该行。对复合键写 `k IS DISTINCT FROM NULL`，空组或全为整体 NULL 的键返回 NULL。
- `ROW(k1,k2)` 依 record 的规则逐列比较，含 NULL 字段的整行仍参与。默认 NULL 字段大于非 NULL；18.7 的 `max(ROW(k,v))` 可选到 k 为空的行。业务需要忽略空时间时才写 `FILTER`，迁移旧 argm 的逐列空值优先级见[旧扩展的去向](#legacy)。[rowtypes.c:952–1002](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/rowtypes.c#L952-L1002)
- **键并列时返回并列行之一**，不保证是哪一行，串行与并行可以不同。要结果可复现，就让键唯一。
- **不叫 `first` 和 `last`。** 这两个名字暗示有一个默认顺序。2022 年讨论 `ANY_VALUE` 时有人提议加 `first_value` 和 `last_value` 聚合，Tom Lane 的反问是按哪个顺序算第一个。[邮件](https://www.postgresql.org/message-id/3324132.1670263479@sss.pgh.pa.us)

给定 `(ts,id)` 在每个账户内唯一，且两个调用使用相同的字段排序与明确的 `ROWS` 帧，下例逐行填充最近的非空备注。若时间可空，先约定它的排序位置；这里同取升序 NULLS LAST，复合键整体始终存在。

```sql
SELECT last_value(note) IGNORE NULLS OVER w AS pg19_value,
       agg.max_by(note, ROW(ts,id)) FILTER (WHERE note IS NOT NULL) OVER w AS aggregate_value
FROM txn
WINDOW w AS (PARTITION BY acct ORDER BY ts NULLS LAST, id NULLS LAST
             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW);
```

PG 15–18 只能采用上例的聚合表达式，不能写 PG 19 的窗口空值语法。已有的 18.7 原型在 20 万行上逐行对照的是 `count(note)` 分岛再用 `first_value` 的原生写法。[func-window.sgml:245–278](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/func/func-window.sgml#L245-L278)

### 离散分位与插值中位数 {#quantiles}

偶数样本 {10, 20, 30, 40} 上，四种取法的结果如下，均在 18.7 实测。

| 取法 | q = 0.5 | q = 0.6 |
| --- | --- | --- |
| `percentile_disc`（n > 0）：第 `max(1,ceil(n·q))` 项 | 20 | 30 |
| `percentile_cont`：位置 `1 + q·(n−1)` 处线性插值 | 25 | 28 |
| quantile 扩展：第 `max(1, ceil(n·q))` 项 | 20 | 30 |
| lower_quantile 扩展：第 `1 + floor(q·(n−1))` 项 | 20 | 20 |

18.7 的历史脚本对 n = 1 至 60、q 从 0 到 1 步长 0.01 的 6060 个组合比对了取秩公式与内核结果，没有差异。旧扩展源码据首个参与行固定 q；旧 C 的 float8 比较器对 NaN 不提供 PG 的全序。lower_quantile 取内核插值区间的左端样本。[orderedsetaggs.c:470–485](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/orderedsetaggs.c#L470-L485) · [quantile · quantile.c:928–933](https://github.com/tvondra/quantile/blob/83ce53d3c985d82cf18795e5a4b4a15cb140f922/quantile.c#L928-L933) · [lower_quantile · lower_quantile.c:389–422](https://github.com/tvondra/lower_quantile/blob/0590189f9f3fa61189e625ea321243e3066e4792/lower_quantile.c#L389-L422)

带重复值的滑动帧上，两种口径逐行不同。下表是金额序列 10、10、20、40、40、NULL、70 按“最近 4 行”取帧的结果，由逐帧子查询在 18.7 上算出。

| 行 | 帧内的值 | 离散 0.5 分位 | 插值中位数 | 不同值个数 |
| --- | --- | --- | --- | --- |
| 3 | 10, 10, 20 | 10 | 10 | 2 |
| 4 | 10, 10, 20, 40 | 10 | 15 | 3 |
| 5 | 10, 20, 40, 40 | 20 | 30 | 3 |
| 6 | 20, 40, 40, NULL | 40 | 40 | 2 |
| 7 | 40, 40, NULL, 70 | 40 | 40 | 2 |

离散分位返回样本里实际存在的值；插值中位数可落在两个样本之间。`quantile_disc` 与 `quantile_cont` 分设入口，`median(x)` 等于 `quantile_cont(x,0.5)`。对本页的数值统计先按签名转换为 float8，interval 使用自己的重载。

lower_quantile 的四个旧重载以 `float8` 为样本，`q` 可为 `float8`、`numeric` 或其数组。固定有效 q 下，先排序非空样本，用 `1 + floor((n-1) * q::float8)::integer` 取值。数组 q 须逐项取值并按原顺序构造数组。[标量和数组的完整 SQL](/zh/spec/pg_agg/api/#mapping-ring0)

NULL 样本跳过，空组返回 NULL。普通聚合逐行读取的 `q` 必须在一个分组或当次窗口帧的参与行中恒定，合并时也检查。旧 quantile 仅在首个非空样本初始化 q。多个分位用数组一次请求，例如 `agg.quantile_cont(latency, ARRAY[0.5, 0.9, 0.99])`。

### 去重计数 {#distinct}

`agg.count_distinct(x)` 的结果等于 `count(DISTINCT x)`：跳过 NULL，空组返回 0，相等按类型的默认相等运算符判断。旧的 count_distinct 有三处与内核不同，都不继承：空组返回 NULL，只接受定长按值传递的类型，按字节比较所以 +0 和 −0 算两个值。[count_distinct 3.0.2 源码](https://github.com/tvondra/count_distinct/blob/v3.0.2/count_distinct.c)

接了 `OVER` 就是窗口去重，上一节表格最后一列即 `agg.count_distinct(amt) OVER (ORDER BY id ROWS BETWEEN 3 PRECEDING AND CURRENT ROW)` 的期望输出。

## 架构 {#architecture}

### SQL 对象 {#objects}

`CREATE EXTENSION pg_agg` 在 `agg` 中安装对象。第 0 环的 6 个名称、11 个签名逐项如下。[六环完整接口](/zh/spec/pg_agg/api/)

```sql
agg.max_by(value anyelement, key anycompatible) → anyelement
agg.min_by(value anyelement, key anycompatible) → anyelement

agg.quantile_disc(x anyelement, q float8)       → anyelement
agg.quantile_disc(x anynonarray, q float8[])    → anyarray
agg.quantile_cont(x float8, q float8)           → float8
agg.quantile_cont(x float8, q float8[])         → float8[]
agg.quantile_cont(x interval, q float8)         → interval
agg.quantile_cont(x interval, q float8[])       → interval[]
agg.median(x float8)                            → float8
agg.median(x interval)                          → interval

agg.count_distinct(x anyelement)                → bigint
```

`anyelement` 与 `anycompatible` 是两套互不牵连的多态族，值和键可以是不同类型，键可以传 `ROW(...)`，这一点在 18.7 上用 SQL 函数验证过。`quantile_cont` 和 `median` 有 float8 和 interval 两组重载，与内核的 `percentile_cont` 相同。整数和 numeric 列都解析到 float8 一组，超过 2^53 的整数和超过 15 位有效数字的 numeric 会丢精度。

扩展用 C 和 PGXS 构建，只依赖目标服务器已有组件。`pg_agg.control` 设 `schema = 'agg'`、`relocatable = false`、`trusted = true`，PG 15–19 均安装相同的公开对象。按 [trusted 安装约定](/zh/spec/extension-design/#installation)检查固定模式、对象归属和数据库 CREATE 权限。无需预加载、钩子或后台进程。

### 四种形态的可组合性 {#forms}

| 形态 | `GROUP BY` | 哈希分组与部分聚合 | `OVER` 帧 | `FILTER` |
| --- | --- | --- | --- | --- |
| 普通聚合 | 可以，分组调用只接受位置实参 | 分组键可哈希且整层允许时可哈希；部分聚合另需安全的合并与收发 | 可以；可用已声明的名字或混合传参；满足移动模式条件时可增量更新 | 可以 |
| 有序集聚合，如 `percentile_cont` | 可以 | 都不行，并连累同层其他聚合 | 报错 | 可以 |
| 窗口函数，如 `lag` | 不行 | 不适用 | 只能在这里用 | 报错 |
| 数组标量函数，如 `array_to_median` | 先 `array_agg` | 不适用 | 先 `array_agg OVER`，每行物化整帧 | 自己过滤数组 |

`REL_19_0` 拒绝有序集接 `OVER`、聚合窗口调用内的 `DISTINCT` 或局部 `ORDER BY`，也拒绝对专用窗口函数使用 `FILTER`。普通聚合的窗口顺序写在 `OVER` 中。第 0–4 环采用普通聚合，第 5 环 `array_` 标量复用同一套预算和算法。下表是 18.7 对一条特定查询的实际计划，`SAFE` 允许在 worker 执行，缺少合并函数会排除部分聚合，但其他查询仍可使用并行扫描。[parse_func.c:393–404](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_func.c#L393-L404) · [parse_func.c:903–951](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_func.c#L903-L951) · [prepagg.c:292–329](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/prep/prepagg.c#L292-L329)

把一条已经并行的分组查询加上不同的聚合，18.7 给出的计划如下。

| 在 `count(*), sum(amount) … GROUP BY merchant` 上再加 | 计划 |
| --- | --- |
| 不加 | 并行扫描，部分哈希聚合，汇总 |
| 没有 `PARALLEL` 标记的聚合 | 串行扫描，哈希聚合 |
| 标了 `PARALLEL SAFE` 但没有合并函数的聚合 | 串行扫描，哈希聚合 |
| `percentile_cont(0.5) WITHIN GROUP (…)` | 串行扫描，排序，分组聚合 |
| `count(DISTINCT acct)` | 串行扫描，排序，分组聚合 |
| 原型的 `median` 和 `count_distinct` | 与第一行相同 |

### 四类状态 {#states}

| 状态 | 用于 | 普通模式 | 移动窗口模式 | 随输入增长 |
| --- | --- | --- | --- | --- |
| 按键选行 | 第 0 环的二参 `max_by`、`min_by`，第 1 环的两个三参重载 | 二参只存胜出行的键与载荷。三参用有界堆，按实际输入逐步分配，至多保存 n 对键与载荷 | 二参首版按需重算。三参用堆时，移出已选行也可能需要重算 | 二参的条目数固定，三参至多 n 项，两者均按实际字节计费 |
| 值缓冲 | `quantile_disc`、`quantile_cont`、`median` | 追加写入，终结时选择或排序 | 有序多重集，按值插入和删除 | 每个非 NULL 样本一份，float8 为 8 字节 |
| 值集合 | `count_distinct`，第 1 环的 `set_agg`、`most_common` | 哈希与 B-tree 相等相容时用哈希，否则用有序树 | 键映射到出现次数，移出最后一次才删除 | 每个不同的值一份 |
| 累加器与桶数组 | 第 2 环的矩、加权均值、直方图，第 4 环的向量 | 若干和与计数；直方图按各维桶数建数组，向量按位置建状态 | 只在可精确恢复时登记逆转移 | 固定、随宽度或各维桶数的乘积增长 |

执行器先检查逆转移是否存在。若普通 final 可修改而移动 final 为 `READ_ONLY`，会优先选移动实现；其余情形才看帧头是否移动、参数或 `FILTER` 是否含易变函数或子计划。窗口选中的 final 必须 `READ_ONLY`，调用后状态还可继续转移。选择或排序在副本上做，或持续维护有序结构。固定帧头可增量加入，同行组的相同帧结果可复用；排除行、帧不重叠或逆转移返回 NULL 时可能重算。[nodeWindowAgg.c:3003–3033](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/executor/nodeWindowAgg.c#L3003-L3033) · [nodeWindowAgg.c:3101–3110](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/executor/nodeWindowAgg.c#L3101-L3110) · [nodeWindowAgg.c:734–772](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/executor/nodeWindowAgg.c#L734-L772) · [nodeWindowAgg.c:787–822](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/executor/nodeWindowAgg.c#L787-L822)

首版使用单行键值状态、值缓冲和值集合。第 1 环的 `max_by(v,k,n)` 和 `min_by(v,k,n)` 共用有界堆实现，比较方向相反。`most_common` 和 `set_agg` 复用值集合，`mad` 和截尾统计复用值缓冲。加权离散分位保存值和精确权重，`xirr` 按日期保存净额。

定长按值类型可专用实现，其余通过类型缓存取得比较、相等及可用的哈希支持函数。`money` 有默认 B-tree 类但无默认哈希类，不能因缺哈希而拒绝它。泛型状态的实际字节按载荷、键及内存结构记账。[pg_opclass.dat:166–175](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_opclass.dat#L166-L175) · [typcache.c:753–793](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/cache/typcache.c#L753-L793)

### 合并与逆转移 {#composability}

| 聚合 | 两个部分状态能否合并 | 移出一行后能否恢复 |
| --- | --- | --- |
| 第 0 环，二参 `max_by`、`min_by` | 在两条候选行中保留键较优的一行 | 移出胜出行时缺少下一候选，移动帧按需重算 |
| 第 1 环，三参 `max_by`、`min_by` | 严格全序下，每个部分保留同一方向的前 n 行，合并候选后再按该方向取前 n | 堆只保留入选行，移出入选行时缺少堆外候选，按需重算 |
| `quantile_*`、`median` | 能。两个缓冲拼接 | 能。从多重集里删去一个值是精确的 |
| `count_distinct` | 能。两个集合求并 | 能，前提是记录每个值的出现次数，减到零才删键 |

18.7 的三个例子分别检验次序、合并的信息量和逆转移。

- 同样两行按升序、降序喂给“保留第一个值”的转移，分别得到 a、b。未指定顺序时可设计任意合法串接；PG 16 起内核 `array_agg`、`string_agg` 就可合并。要求全局有序时，普通拼接缺少排序键与全局次序，聚合内 `ORDER BY` 会阻止本层部分聚合。[pg_aggregate.dat:563–590](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_aggregate.dat#L563-L590) · [prepagg.c:240–250](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/prep/prepagg.c#L240-L250)
- {1, 2, 3} 的中位数是 2，{4, 5, 100, 101} 的中位数是 52.5，中位数再取中位数是 27.25，七项合并后是 4。按频数的 Top-K 也可能漏掉在各分片均未入选的总冠军；第 1 环的两个重载按明确全序键取前 K 行，可合并局部前 K。键并列时按[接口并列约定](/zh/spec/pg_agg/api/#rule-order)验收。
- 给浮点求和配减法作逆转移，在 1e20、1、1 三行的“最近两行”测试中第三行得到 1，正确值为 2。内核浮点 `sum/avg` 没有登记这条逆转移；若干整数和 numeric 版本有移动实现。浮点加权均值和高阶矩只在能证明精确恢复时才可登记逆转移，否则用整帧重算。[pg_aggregate.dat:16–46](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_aggregate.dat#L16-L46) · [pg_aggregate.dat:56–90](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_aggregate.dat#L56-L90)

二参 `max_by` 和 `min_by` 的移动模式有一种做法：帧只从头部移出、从尾部移入时，可以用单调队列保留候选行。它依赖移出顺序，列为后续优化，不在首版。

并行方面的登记如下。

- `internal` 合并函数使用非 STRICT 定义，处理两侧 NULL 并在目标聚合上下文持有状态。多态返回依赖输入类型的 final 可用 `FINALFUNC_EXTRA` 取得类型，附加的占位实参为 NULL，因此 final 必须非 STRICT。收发显式编码版本、类型、维度、长度和内容，拷贝前展开或解引用外部 Datum。匿名 record 的 `record_recv` 在已知可解析的 typmod 时可用，跨进程要能注册和解析相同 TupleDesc；不得直接复制后端地址。规划器对 `array_agg` 的收发特判不会自动保护本库。以匿名、具名和嵌套复合键完成并行往返验收。[prepagg.c:314–330](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/prep/prepagg.c#L314-L330) · [parse_agg.c:2174–2209](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_agg.c#L2174-L2209) · [rowtypes.c:498–511](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/adt/rowtypes.c#L498-L511) · [parallel.c:254–269](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/access/transam/parallel.c#L254-L269) · [xaggr.sgml:347–374](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/xaggr.sgml#L347-L374)
- `PARALLEL SAFE` 单独审查 worker 执行，包括自定义类型的比较、哈希和收发回调；不能从无副作用或内核也用多态直接推出。若任意回调无法证明可安全在 worker 调用，须限制支持路径或采用保守并行标志。部分聚合、逆转移及确定的结果次序再分别验证。[parallel.sgml:538–558](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/parallel.sgml#L538-L558)
- 19 分支的解析器禁止显式 SQL 调用参数或返回值为 `internal` 的函数，执行器可调用这些支持函数。NULL 状态通过公开聚合覆盖。[19 分支解析修复](https://github.com/postgres/postgres/commit/21a00de43b3) · [空状态合并修复](https://github.com/postgres/postgres/commit/21d8cfb18f4) · [parse_func.c:695–719](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_func.c#L695-L719)

### 内存边界 {#memory}

分位状态随有效样本数增长，去重状态随不同值数量增长。HashAgg 启动分区落盘后，遇到新组的元组可写临时文件，已经在内存中的组仍会继续增长。单个状态或全查询的实际内存都可能超过 `work_mem × hash_mem_multiplier`。[nodeAgg.c:197–226](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/executor/nodeAgg.c#L197-L226) · [config.sgml:2009–2035](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/config.sgml#L2009-L2035)

每条语句执行时取得预算，worker 使用该执行对应的配置；每个状态在首次建立时固定本次额度。规范值见[接口参数](/zh/spec/pg_agg/api/#settings)。

- `agg.max_state_mem` 默认 `'256MB'`（`GUC_UNIT_KB` 初值 262144），登记为 `PGC_SUSET`。超级用户或持该参数 `SET` 权限的角色可调高、调低。未加载模块时普通会话的 `SET` 可先留下占位值；加载时按真实权限和单位重验，未获准的值会发出 WARNING，保留有效旧值或采用默认值。[guc.c:3497–3521](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/misc/guc.c#L3497-L3521) · [guc.c:4894–4916](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/misc/guc.c#L4894-L4916)
- `ALTER ROLE … SET` 有两道检查。普通角色能改自己的默认设置。非超级用户要改其他普通角色，在 PG 15 需 `CREATEROLE`，PG 16–19 还须持目标角色的 `ADMIN OPTION`；修改超级用户目标须为超级用户。第二道检查执行者能否设置该参数，`SUSET` 要求超级用户或该参数 `SET`。授权管理员可替没有参数权限的目标角色设置登录默认值；给目标角色本身授 `SET` 也会允许它向上调。登录按已核准的角色设置载入。[PG 15 角色检查](https://github.com/postgres/postgres/blob/REL_15_0/src/backend/commands/user.c#L854-L866) · [PG 16 角色检查](https://github.com/postgres/postgres/blob/REL_16_0/src/backend/commands/user.c#L1028-L1048) · [guc.c:6621–6651](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/utils/misc/guc.c#L6621-L6651) · [PG 19 登录设置](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/catalog/pg_db_role_setting.c#L259-L265)
- 计入本次状态同时持有的键值、计数、分配容量及扩容、合并、序列化、反序列化、终结所需的副本。申请前检查，单块仍须满足 `MaxAllocSize`。超预算返回 `54000`。参考写法可选择外部排序，受 `temp_file_limit` 与可用磁盘约束，临时文件超限为 `53400`。18.7 测得 `work_mem = 4MB`、1000 万行时 `percentile_cont(0.5)` 写约 230 MB 临时文件、3.1 秒完成；无预算原型约 80 MB 内存、0.7 秒完成。[memutils.h:24–49](https://github.com/postgres/postgres/blob/REL_19_0/src/include/utils/memutils.h#L24-L49) · [fd.c:2271–2278](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/storage/file/fd.c#L2271-L2278)
- 每个同时活动的聚合实例、分组、窗口状态和 worker 分别计费，leader 还可能持有汇总状态。32 个 `array_` 标量也逐次计费，统一登记 `STABLE STRICT`，使带常量的预备语句在执行时重新准入。只有开销随配置变化的纯函数可另作 `IMMUTABLE` 设计；本页所有数组入口均采用每次执行的硬预算。[xfunc.sgml:1678–1692](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/xfunc.sgml#L1678-L1692) · [clauses.c:5415–5427](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/util/clauses.c#L5415-L5427)
- 普通状态可能随样本或不同值数量增长的聚合（包括第 1 环随运行期 n 扩大的有界堆）声明 `SSPACE = -1`。PG 19 据此排除连接前聚合，不排除通常的部分聚合；正数是规划开销估计。`MSSPACE` 没有这层连接前聚合含义。PG 15–18 读取有符号值，成本估算只采用正值；18.7 的建桩实测接受 −1。[create_aggregate.sgml:383–398](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/ref/create_aggregate.sgml#L383-L398) · [initsplan.c:717–740](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/plan/initsplan.c#L717-L740) · [prepagg.c:625–633](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/prep/prepagg.c#L625-L633)

### 承诺与优化分开评审 {#promises}

| 类别 | 内容 | 评审时问什么 |
| --- | --- | --- |
| 对数据负责的承诺 | 每个聚合对应的参考 SQL、NULL 与空组规则、键并列时的不确定性、`q` 的取值范围、类型映射、不做近似、超限时报错 | 这条规则改了以后，已有查询的结果会不会变。1.0 之后只增不改 |
| 可单独优化的路径 | 状态布局、类型专用路径、合并与收发、逆转移、规划器支持函数 | 整数计数与离散秩精确；并列值按允许集合验，浮点用统计量的容差或类别，XIRR 另验根选择。每条路径独立验证 |

每项优化都要有一条关闭路径用来对照。并行对照 `max_parallel_workers_per_gather = 0`。逆转移对照逐帧子查询。专用类型路径对照通用路径。优化的测试只比较这两条路径，不重新论证语义。

## 内核分工与上游进展 {#kernel}

| 能力 | 所引版本或调查状态 | 来源 | 对本扩展的含义 |
| --- | --- | --- | --- |
| 五个导航窗口函数的 `IGNORE NULLS` / `RESPECT NULLS` | PG 19.0 已发布，作用于 `lag`、`lead`、`first_value`、`last_value`、`nth_value`。2026-11-06 修正错误结果及循环 | [func-window.sgml:268–288](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/func/func-window.sgml#L268-L288) · [修复](https://github.com/postgres/postgres/commit/24f39139668a1e73d9175f9dee16b0f8c61b95c7) · [循环修复](https://github.com/postgres/postgres/commit/50f4c42722492e7db792dc5afd0e02d70061b175) | PG 15–18 的空值语法不回填 |
| 普通聚合的 `IGNORE NULLS` / `RESPECT NULLS` | 作为分组聚合或窗口聚合都报 `aggregate functions do not accept RESPECT/IGNORE NULLS` | [parse_func.c:530–536](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/parse_func.c#L530-L536) | 用 `FILTER` 明确过滤哪些输入 |
| `nth_value … FROM LAST` | PG 19.0 只实现默认从头计数 | [func-window.sgml:279–288](https://github.com/postgres/postgres/blob/REL_19_0/doc/src/sgml/func/func-window.sgml#L279-L288) · [gram.y:16668–16674](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/parser/gram.y#L16668-L16674) | 需要从另一端计数时反转排序并重新核对帧，或使用专用窗口入口 |
| 有序集聚合接 `OVER`，核心 `median()` | 未找到 2023 年以来的补丁或提案 | 检索范围见下 | `quantile_*` 和 `median` 长期保留 |
| 窗口聚合里的 `DISTINCT` | PG 19.0 拒绝。#6667 在 PG20-3 列为 Needs review，2026-06-28 邮件附 v3。讨论的是整分区和只增长的帧，真正滑动、带排除的帧尚未覆盖 | [CommitFest #6667](https://commitfest.postgresql.org/patch/6667/) · [作者邮件及 v3 附件](https://www.postgresql.org/message-id/CABXr29EwORuhHY9KhzWW1HsRG98j2rJ6AbOO_TKnkz91imvGiw%40mail.gmail.com) | 用逐帧去重作 PG 15–19 的差分参照 |
| 带局部 `ORDER BY`、`DISTINCT` 或有序集的分组层 | PG 19 的规划器不为这一层选择哈希分组或部分聚合 | [prepagg.c:240–250](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/prep/prepagg.c#L240-L250) · [planner.c:4142–4166](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/plan/planner.c#L4142-L4166) | 并行扫描和使用已有顺序仍可行 |
| `max_by`、`min_by`、`arg_max` 或 `first`、`last` 聚合 | 未找到 2023 年以来的补丁或提案 | 检索范围见下 | 长期保留 |
| `ANY_VALUE` | 已发布，PG 16.0 | [提交 2ddab01](https://github.com/postgres/postgres/commit/2ddab010c2777c6a965cea82dc1b809ddc33ecc1) | 不提供 `anyold` 的替代品 |
| record 的 `min`、`max` | PG 18.0 已发布，匿名 ROW 的结果可通过列定义表还原字段 | [提交 a0f1fce](https://github.com/postgres/postgres/commit/a0f1fce80c0373c16b22a1bdc9b0b61958fc9b6a) · [rowtypes.out:854–863](https://github.com/postgres/postgres/blob/REL_19_0/src/test/regress/expected/rowtypes.out#L854-L863) | 载荷也参与 record 排序，见[实测与有类型改写](#q-last) |
| 连接前聚合（eager aggregation） | PG 19.0 已发布。还需开启相应规划选项、满足查询结构限制，全部聚合可部分聚合、可序列化，且普通状态未标为可能无界 | [initsplan.c:641–695](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/plan/initsplan.c#L641-L695) · [initsplan.c:717–740](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/plan/initsplan.c#L717-L740) | 二参取胜出行可有候选计划；`SSPACE = -1` 排除无界状态 |
| `CREATE AGGREGATE … SUPPORT` | PG 19.0 可用规划器支持函数简化符合条件的 `Aggref`，替代表达式须保持类型、排序、过滤和结果合同 | [clauses.c:4773–4799](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/optimizer/util/clauses.c#L4773-L4799) · [supportnodes.h:73–97](https://github.com/postgres/postgres/blob/REL_19_0/src/include/nodes/supportnodes.h#L73-L97) | 首版使用直接实现，后续单独验收规划器改写 |
| `PRODUCT()` 聚合 | 待审补丁，目标 PG 20，在 PG20-4 里是 Needs review，已有提交者认领 | [CommitFest #6925](https://commitfest.postgresql.org/patch/6925/) | 第 2 环不含 `product`，等内核的结论 |
| 行模式识别、`QUALIFY` | 2026-12-01 调查中的待审补丁 | [#4460](https://commitfest.postgresql.org/patch/4460/) · [#6954](https://commitfest.postgresql.org/patch/6954/) | 属于 SQL 查询和窗口子句 |
| 偏度、峰度、加权平均、按下标的数组聚合 | 未找到补丁或提案 | 检索范围见下 | 按[全景规划](#rings)排期，不因内核动向调整 |

2026-12-01 的调查检查了 `cb94cb4` 上自 PG 19 分支点以来触及聚合、窗口和有序集的提交，并按标题筛查 CommitFest 41–63。邮件搜索覆盖 `max_by/min_by`、`percentile_cont OVER`、`median`、去重、偏度、带权与数组聚合等关键词，各读第一页。表中“未找到”限于该快照、检索词与可见邮件。[PG20-4](https://commitfest.postgresql.org/63/) · [PG20-3](https://commitfest.postgresql.org/62/) · [Roadmap](https://www.postgresql.org/developer/roadmap/)

**三类归属。**

- **保留的查询能力。** PG 19 的目录中没有 `max_by`、`min_by`、普通聚合形式的分位与中位数，或能直接用 `OVER` 的去重计数。上游调查只报告检索时点找到的补丁。
- **旧版本。** PG 15–18 上需要专用窗口行为时保留原窗口扩展。普通聚合可在限定条件下借助 `FILTER … OVER` 处理非空输入。
- **交给内核。** 窗口空值处理、`ANY_VALUE`、`PRODUCT()`，以及按偏移取行的窗口函数。

内核今后若有等价形式，已有 `agg.` 入口按原合同保留，并在文档列出原生改写。支持函数只用于确实等价的计划。删除须经主版本升级并至少提前一版预告。持久化定义使用限定名；未限定名称须同时考察可见 schema 的先后与实参类型。[名称解析规则](/zh/spec/pg_agg/api/#rule-naming)

## 旧扩展的去向 {#legacy}

第 4、5 环与固定旧包逐值比对。`aggs_for_vecs` 1.4.1 的 `hist_2d`、`hist_md` 把第一坐标置于内层连续位置，保留旧布局需交换对应轴并按需裁去越界桶。`aggs_for_arrays` 的二维数组入口有自己的布局，不能套用同一换轴规则。示例的实际桶格、旧 `vec_agg_mean(integer[])` 的声明类型与元素输出见 `pg_agg/ACCEPTANCE.md`。

前 11 行是已打包来源。**整包**要求所有公开签名、返回类型、空值、错误与结果都可迁移；**条件**表示在列明条件下有整包迁移方向；**缺**表示仍有入口、数据语义或兼容证据缺口。下表按“首版 → 六环”计数。最后 7 个来源未打包，另计。

| 来源与对照版本 | 已核对的公开形态 | 首版 → 六环，以及去向 |
| --- | --- | --- |
| first_last_agg 0.1.4，43 行 C，最近发布 2014 | 2 个严格选值聚合；标签版与 Pigsty 的 PG 16+ DEB 安装 SQL 不同 | 条件 → 条件。第 0 环按明确键和载荷过滤改写，须保留原排序与并列约定 |
| argm 1.1.1，585 行，最近发布 2021 | 3 个聚合，含逐列比较的可变参数键 | 条件 → 条件。第 0 环须逐列编码 NULL 优先级；`anyold` 的 PG 15 后备式见下 |
| quantile 1.1.8，1130 行 | 8 个聚合 | 条件 → 条件。第 0 环支持固定有效 q，旧 NaN 比较、变动 q 另核 |
| lower_quantile 1.0.3，603 行 | 同一 `float8` 样本类型，标量和数组 q 共 4 个签名 | 缺 → 缺。提供固定有效 q 的逐项 SQL；旧错误和 NaN 没有全包等价承诺 |
| count_distinct 3.0.2，870 行 | 4 个聚合，标量或数组元素分别计数或产出数组 | 缺 → 条件。计数在第 0 环，`set_agg` 在第 1 环。空组和位表示需显式处理 |
| financial 1.0.1，273 行，最近发布 2015 | 2 个 XIRR 重载 | 缺 → 条件。第 3 环按日求解，需接受时区、日内合并、初猜与选根规则 |
| aggs_for_vecs 1.4.1，4793 行，2026-02 发布 | 86 个聚合，另有逐元素标量操作 | 缺 → 缺。第 4 环仅收聚合，三个 `numeric[]` 统计路径返回类型改变 |
| aggs_for_arrays 1.3.3，2538 行 | 17 个标量函数 | 缺 → 条件。第 5 环有计算方向，须核对数组维数、空数组、计数类型及并列众数 |
| weighted_statistics 1.0.0，1222 行，仓库无许可证文件 | 7 个公开统计函数 | 缺 → 缺。第 2、5 环提供通用加权算法，旧分位会插值，稀疏零及 Harrell–Davis 仍需原包 |
| pg_statkit 1.1.0，Rust | 包内 25 个统计函数及 1 个版本查询 | 缺 → 缺。第 5 环有描述统计，旧四分位算法、效应量和版本查询另计 |
| extra_window_functions 2.0，934 行，2026-07 发布 | 28 个窗口签名 | 缺 → 缺。第 1 环帧内众数覆盖部分用途；平票时旧帧 `1,2,2,1` 得 2，新规则得 1。偏移与其他窗口语义保留旧包 |
| trimmed_aggregates 2.0.0-dev，2829 行，BSD-2-Clause | 32 个聚合（8 个名字，4 种类型），都带合并函数 | 第 1 环，`trimmed_avg` 和四个截尾方差 |
| first_last 0.1.1，纯 SQL，PGXN，2017 | 单值及头尾 n 项共四个聚合 | 单值首尾在第 0 环已有二参接口。头尾 n 项均在第 1 环：旧 first 对应三参 `min_by`，旧 last 对应三参 `max_by` 后反转数组，以保留原尾段顺序 |
| median（za-arthur/pg_median），462 行，2020，无许可证文件 | 1 个聚合，带合并与序列化 | 第 0 环提供中位数；旧整数 1、2 返回 1，新值 1.5，偶数文本旧版报错 |
| pg_median_utils，原调查登记发行号 0.0.7，482 行，MIT，2023 | 固定快照 control/SQL 为 0.0.1，5 个窗口函数 | 仅固定奇数 n≥3 时，以完整且无 NULL 的显式 ROWS 帧改写 `rolling_median`。滤波与插补保留 |
| weighted_mean 1.0.1（Kozea），103 行，2015 | 1 个聚合，只支持 numeric | 第 2 环，`weighted_avg` |
| weighted_stats，577 行，2016 | META 标 1.0.0，control 为 0.2.0；2 个名称、6 个签名 | 第 2 环提供浮点方向。numeric/float4/float8 的精度、返回类型和样本校正分别核对 |
| pg_running_stats 1.0，327 行，MIT，2025 | 2 个聚合，一次给出均值、方差、偏度、峰度 | 第 2 环 |

行数是 `.c` 与 `.h` 文件的总行数。母稿的来源取发布标签，新找到的取默认分支的最新提交。[pgext 目录快照](https://github.com/pgsty/pgext/blob/23340ed9d2f92cf046e0c2427988a0c821437983/db/universe.csv) · [trimmed_aggregates](https://github.com/tvondra/trimmed_aggregates/tree/bc8c1918f5d21885378cabbd070cb1b8eea02e5f) · [pg_median_utils](https://github.com/greenape/pg_median_utils/tree/f457fe5eb85376fb81f5c8e0ccdab517bcc5012f) · [pg_running_stats](https://github.com/chanukyasds/pg_running_stats/tree/20d42698a0c7b594d930a55bfe81ed5c7163a058) · [weighted_mean](https://github.com/Kozea/weighted_mean/tree/4bf67038b72acadf5e83e7d58f9fff26ce202eb9) · [weighted_stats](https://github.com/davidfetter/weighted_stats/tree/66944d38189e8efcc80c4d0a314665c95a29c1c7) · [pg_median](https://github.com/za-arthur/pg_median/tree/0a43525499153317020d8cd71f8c3258c2f34fc5) · [first_last](https://pgxn.org/dist/first_last/)

按整包计，首版 0 整包、3 条件、8 缺；六环 0 整包、6 条件、5 缺。上述 11 个已打包来源各至少一项有去向。下表列第 0 环涉及的五个来源，完整输入条件与可执行 SQL 见[旧函数对照](/zh/spec/pg_agg/api/#mapping)。

| 旧调用 | 新写法 | 结果会变的地方 |
| --- | --- | --- |
| `first(v ORDER BY ts)` | `agg.min_by(v, ts) FILTER (WHERE v IS DISTINCT FROM NULL)` | 适用于非空 ts 和相同并列规则。保留 NULL 键及混向排序时应按完整原 ORDER BY 取首行 |
| `last(v ORDER BY ts)` | `agg.max_by(v, ts) FILTER (WHERE v IS DISTINCT FROM NULL)` | 原排序反向求首行时，还须反转 NULLS FIRST/LAST |
| `argmax(v,k1,k2)`、`argmin` | 最大键写 `ROW(k1 IS DISTINCT FROM NULL,k1,k2 IS DISTINCT FROM NULL,k2)`，最小键将每个布尔标志取反 | 保留含 NULL 字段的候选，逐字段优先选非 NULL。并列保留哪一行仍须约定 |
| `anyold(v)` | PG 16+ 用 `any_value(v)`；PG 15 每组 `(SELECT v FROM g WHERE v IS DISTINCT FROM NULL LIMIT 1)` | 两式均可取任一非空值，空组为 NULL |
| `quantile(x,q)` | `agg.quantile_disc(x,q)` | 限固定有效 q、可比样本。旧版仅在首个非空样本读 q |
| `lower_quantile(x,q)`，含数组 q | 对排序的非空样本逐个取 `1 + floor((N-1)*q::float8)`，结果按 q 的次序排列 | 完整标量及数组 SQL、旧空组和有效域见[接口对照](/zh/spec/pg_agg/api/#mapping-ring0) |
| `count_distinct(x)` | `NULLIF(agg.count_distinct(x), 0)` 可保留旧空状态的 NULL | 原始位去重与逻辑相等仍不同，例如 ±0 |
| `array_agg_distinct(x)` | 第 0 环用 `array_agg(DISTINCT x ORDER BY x) FILTER (WHERE x IS DISTINCT FROM NULL)`，按原元素类型 `coalesce` 为空数组。第 1 环用 `set_agg` | 新数组有序，空输入默认 NULL；旧数组保留各位表示 |
| `count_distinct_elements(a)`、`array_agg_distinct_elements(a)` | 按原组 `LEFT JOIN LATERAL unnest(a) … ON true` 后分别作上述计数或数组 | 须保留原分组；计数旧空状态为 NULL，数组为有类型的空数组 |

并行能力按实际安装物判断。历史清点的无标记候选为六个来源、涉及 102 个聚合及 17 个数组标量，不能一概套到发行包。first_last_agg 0.1.4 的发布 SQL 没有 combine；Pigsty 的 DEB 所取 `d63ea3b` 在 PG 16+ 登记 `COMBINEFUNC` 和 `PARALLEL SAFE`。保留聚合内排序仍会排除本层部分聚合。给其他版本增加标记前应分别审查回调和合并行为。[first_last_agg · first_last_agg.sql:1–21](https://github.com/wulczer/first_last_agg/blob/7c72797c4031197f166801b8cd3222a75782d964/sql/first_last_agg.sql#L1-L21) · [first_last_agg-deb · first_last_agg.sql:24–46](https://github.com/wulczer/first_last_agg/blob/d63ea3b0c8568e0547d76350e374f1ecd854f595/sql/first_last_agg.sql#L24-L46)

## 名称与包 {#naming}

历史项目 `mikeizbicki/pg_agg` 有自己的 `pg_agg.control`，安装 SQL 只创建 `plpython3u`，仓库未见许可证。2026-12-01 的快照将它登记为未打包，当日查 PGXN 旧名与 apt 的结果只记录原调查范围。新 SQL 扩展名已独立确定。[pg_agg · pg_agg.control:1–2](https://github.com/mikeizbicki/pg_agg/blob/c64ecaee6441b73b7e2ed3bbb7c56b868a789e72/pg_agg.control#L1-L2) · [pg_agg · pg_agg--1.0.sql:1–3](https://github.com/mikeizbicki/pg_agg/blob/c64ecaee6441b73b7e2ed3bbb7c56b868a789e72/pg_agg--1.0.sql#L1-L3)

本项目采用 **`pg_agg`** 作为 SQL 扩展和 control 文件基名，安装命令为 `CREATE EXTENSION pg_agg`，schema 固定为 **`agg`**。PGSTY 发行此名称下的实现，安装前应区分第三方同名项目；两者不能共享同一份 control 文件。`pg_extension.extname` 在库内唯一，函数与聚合按 schema、名称及输入类型确定身份。[pg_extension.h:59–64](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_extension.h#L59-L64) · [pg_proc.h:145](https://github.com/postgres/postgres/blob/REL_19_0/src/include/catalog/pg_proc.h#L145)

目录关系先按已交付接口登记 `see_also`。当前六环的完整旧包替代数仍为 0；是否标 `superseded_by` 需另有整包、持久依赖与版本差分证据。

## 验收 {#acceptance}

2026-12-02 的 PG 18.7 桩记录的是恢复短名前的解析结果。四家共 159 个签名，其中本扩展 83 个。326 种搜索路径 × 3,381 种调用写法得到 1,102,206 次解析，同一写法成功绑定不同对象的次数为 0。一维直方图的 `integer` 桶数命中，`bigint` 得 `42883`；`array_histogram` 的乱序命名参数命中。`median(x=>1)` 分组解析得 `0A000`，加 `OVER ()` 后成功。桩体返回 NULL。六环成品已按下表通过本地验收，逐环的代码提交、参考实现、平台和实测值见 `pg_agg/ACCEPTANCE.md`。原始 `~/tmp/ext-site/review-collection-convergence-codex-20261202/resolution.log` 第 1–12 行。[具体调用](/zh/spec/pg_agg/api/#verified)

| 项目 | 做法与通过条件 |
| --- | --- |
| 结果 | 用固定种子涵盖重复、SQL NULL、部分字段为空的 record、非 1 下界、NaN、±0、无穷和空组。计数和离散秩精确；并列按允许集合、浮点按统计量容差或特殊值类别、XIRR 按指定初猜与根核对。[参考式](/zh/spec/pg_agg/api/#rule-reference) |
| 串行与并行 | 对比相同输入、0 和 4 个 worker，记录实际启动数及 Partial/Finalize 两段。计数、加权离散秩与数组顺序按合同验收，浮点按尺度与容差。覆盖只并行扫描、禁部分聚合、支持函数不安全、跨进程 record 键及跨 worker 变化的 q |
| 滑动帧 | 与逐帧子查询比对，覆盖 ROWS、RANGE、GROUPS、EXCLUDE、同位行、空帧、全 NULL；检查固定帧头终结后继续转移，以及只在当前帧上校验参数 |
| 内存与权限 | 默认 `'256MB'`。分别让转移、合并、反序列化、终结副本和数组标量触顶，核对 `54000`。覆盖多组、worker、占位符、角色默认与参数 SET 两道授权，以及预备语句重用前降低会话限额。取消后连接可用，重试无残留状态 |
| 版本与接口 | 第 0 环 6 名 11 签名，第 1 环交付两个取前 n 行的三参重载，六环共 60 名 83 签名。18.7 新桩的解析记录覆盖六环。成品在 PG 15–19 按交付环核对安装、升级与 `pg_upgrade` 后的对象和行为，直方图另验两种方向的 NaN 桶计数及异常结果 |
| 性能 | 首版按[三条查询](#queries)测二参按键取值的分组、分位与去重的滑动帧和并行分组，发布数据、硬件和原生基线。其余场景检查有无数量级退化。第 1 环另以 `ORDER BY … ASC/DESC LIMIT n` 对照两个三参重载，验收结果顺序、部分合并及堆的预算 |
| 改写表 | 将已交付入口与固定上游版本按不同 schema 共存检查。逐行核对返回类型、空组、次序、错误与持久依赖。按完整包计数；只有能力去向的条目继续保留旧包 |
| 各环的闸门 | 按[六环清单](#rings)核对该环验收依据，证据随版本记入 `pg_agg/ACCEPTANCE.md` |

## 历史主稿与现行合同 {#differences}

主稿记录旧兼容方案；本页给出当前实现合同。固定模式、trusted 安装、聚合上下文、显式空状态处理、精确结果和超预算报错均进入本方案。XIRR 的初猜与收敛条件已写入[接口设计](/zh/spec/pg_agg/api/#xirr)。

| 事项 | 历史主稿 | 本页现行合同 | 验收或依据 |
| --- | --- | --- | --- |
| 范围 | 11 个来源分三期，保留旧签名 | 11/11 至少一项能力有去向。整包 / 条件 / 缺在首发为 0/3/8，六环为 0/6/5。另 7 个未打包来源单列 | 逐包核对签名、返回类型、错误与重写条件。[迁移表](#legacy) |
| 旧签名 | 设兼容入口 | 采用新接口并逐签名给出改写。规范名可与旧名相同，如 `count_distinct` | 不同 schema 下核对 OID 与返回值，包括依赖旧视图的查询 |
| `first`、`last` | 聚合内 `ORDER BY` | `min_by`、`max_by`，需要时附载荷过滤 | 按同一排序、NULL 与并列规则核对结果，局部排序对本层计划的影响见[计划对照](#forms) |
| `quantile` | 与中位数并列保留旧名 | 有效固定 q 用 `quantile_disc`，旧 NaN 排序和变化 q 单列 | 历史 6060 个组合核对的是取秩公式；另以原扩展安装 SQL 及 C 核对迁移域 |
| `lower_quantile` | P0 独立入口 | 按原有左端点规则分别给标量和数组 q 的 SQL | 对含重复 q、numeric q 和空组核对，旧异常域仍需原包 |
| `count_distinct` 空组 | 旧包为 NULL | `agg.count_distinct` 为 0 | 同时检查空状态、±0 与元素展开后仍须保留的组 |
| 窗口函数 | 28 个重载分期 | 只收普通聚合可表达的用途；不回填 PG 19 空值语法 | 五个导航函数及专用窗口行为单列 |
| 向量、数组、加权、效应量 | P1、P2，按来源保留原函数 | 加权在第 2 环，按位置聚合在第 4 环，24 个数组标量名在第 5 环；效应量归旧包 | 按[交付清单](#rings)逐族核对输入、返回与旧算法 |
| 状态预算 | 沿用建态时的 `work_mem` | 独立 `agg.max_state_mem`，默认 `'256MB'`，`PGC_SUSET` 可授 `SET` | 转移、合并、临时副本与数组入口逐状态验 `54000`；`work_mem` 无查询总限保证 |
| 滑窗优化 | 高阶矩和加权均值逐个验证逆转移 | 浮点求和类不登记逆转移 | [反例](#composability)已经给出 |

## 最强的反对理由与改判条件 {#objections}

- 串行分组可能比原生慢，且有索引时按键取值可以用 `LATERAL … LIMIT 1`。正式实现的价值用滑动帧与并行分组的目标工作负载衡量。
- 60 个名称中有 24 个是第 5 环的数组标量。其性能应与逐行展开数组的原生写法单独比较，三个历史聚合原型的数字不能代用。
- 旧包仍要服务依赖旧签名、持久定义或旧数值语义的应用。首版发布 `pg_agg` 后，整包可替代数仍为 0/11。
- 没有修改 SQL 或重建依赖权限的应用需继续使用旧包，直至有相应迁移安排。
- **`max_by` 保留 NULL 载荷，与 DuckDB 的默认相反。** 从 DuckDB 过来的用户会得到不同的结果，而且不报错。

影响实施先后的证据如下。

- 若某个滑动帧场景的正式配对测量低于 2 倍，保留失败记录，在同平台低负载条件下独立复测该场景，登记负载和两轮结果。复测达到门槛可关闭该项；仍低于 2 倍则维持阻塞，重新评估第 0 环的实现成本。
- 若已发布的 PostgreSQL 新版本提供相应窗口聚合，以同一输入、帧和资源条件重新比较并登记适用版本。
- 第 4、5 环以实际向量和数组查询及各自原生基线验收。`test/form_bench.py` 单独检查 `vec_avg`、`vec_sum`、`array_avg`、`array_median`。其原生耗时除以扩展耗时若小于 0.1，即判为数量级退化。已排定的功能与包迁移等级见[全景规划](#rings)。
- 对无法改查询的现有应用，记录其依赖的旧 OID、调用和返回类型，作为继续保留旧包的依据。

## 事实、建议与假设 {#epistemics}

发布版源码、固定来源、12 月 1 日的 18.7 原型与 12 月 2 日新桩的解析结果各有独立证据。

- 规划器对带 `ORDER BY`、`DISTINCT`、`WITHIN GROUP` 的聚合不做哈希分组和部分聚合。解析器拒绝有序集接 `OVER`、窗口内的 `DISTINCT` 和窗口内的聚合 `ORDER BY`。
- 内核已发布能力按 `REL_19_0` 或首发提交定位。CommitFest 条目属于所引日期的开发进展。
- 固定有效 q 的离散秩公式与内核一致；lower_quantile 按插值位置左端取值。两种旧实现的 float8 比较器另有 NaN 边界。
- 已按发布 SQL 核对旧聚合的合并函数、并行标记、逆转移，并区分 first_last_agg 标签与 Pigsty 的 DEB。pg_statkit 的迁移口径取自 1.1.0 包 SQL 和 Rust 实现。
- 新找到的 7 个未打包来源各自定义了哪些聚合。trimmed_aggregates 的 32 个聚合都带合并函数和并行标记。
- PG 18 起可用 `max(record)`。18.7 的直取与转型试验报错；带列定义的 `unnest(ARRAY[r])` 可提取有类型字段，[见示例](#q-last)。
- [18.7 原型测量](#queries)记录三个具体入口在所列数据集上的耗时和逐值对照。[新桩](#acceptance)记录 83 个聚合项目签名的解析目标；六环成品另验预算、算法、计划和性能，各版本使用自己的测试数据。
- 无序串接缺少全局排序信息，只合并局部中位数会丢信息，浮点求和不能简单减去移出值。按键前 K 在严格全序下可合并。

以下为六环实现采用的合同。

- SQL 扩展 `pg_agg`，固定 schema `agg`，第 0 环 6 名 11 签名，六环 60 名 83 签名。
- 按胜出行保留 NULL 载荷；q 在参与行之间变化报错；空组唯有去重计数为 0。数组标量由第 5 环交付。[接口规则](/zh/spec/pg_agg/api/)
- 四类状态及其移动窗口模式的结构。
- 每状态 `agg.max_state_mem` 默认 `'256MB'`，`PGC_SUSET` 可授 `SET`；可能无界的普通聚合状态使用 `SSPACE = -1`。
- `array_` 标量统一按执行时预算准入，32 个签名均为 `STABLE STRICT`。并行安全按回调和实现核对。

复核成品或移至新平台时，按以下条件解释测量。

- 通用类型路径需要在相同负载上重新计时，包括函数管理器调用比较与哈希支持函数后的开销。
- PG 15–17、19 和 Linux 的查询计划与耗时分别记录，不能用 18.7 macOS 原型数字推算。
- 滑动帧上的分位和去重是真实需求。目前有三条间接证据：题目给出的场景，同类系统都提供这些函数，目录里有两个各自独立实现的 median 扩展，其中 pg_median_utils 专做滚动中位数。
- 超过精确二进制表示范围的 `numeric` 会在转成 `float8` 时丢精度。验收采用相同转换后的 `percentile_cont`，记录极端数值与舍入误差。
- 标量时间键及 `ROW(ts,id)` 的成本分别用 `test/bench.py comparisons` 测量，需保留计划和输入分布。
- 第 0 环五个开放多态签名标为 `PARALLEL UNSAFE`，六个确定类型的签名标为 `PARALLEL SAFE`。`test/parallel.py` 在实参类型已知的测试聚合上验证具名及嵌套匿名 record 在 worker 与 leader 间传递。判断公开接口是否并行须检查它自己的实际计划。[合并与逆转移](#composability)

## 版本维护时的复核项 {#open}

| 实现验收项 | 如何核对 |
| --- | --- |
| 通用实现的性能 | 在与 18.7 原型相同的数据和计划条件下重测[三条查询](#queries)，登记各大版本与平台的结果 |
| 选值与并列 | 按已定规则覆盖胜出的 NULL 载荷、空键、混合 NULL 字段、重复排序键和非确定性排序规则 |
| 复合键成本 | 比较 `ROW(ts,id)` 通用路径与具体类型路径，验收同一排序结果和跨 worker 的状态传递 |
| 状态预算的实现 | 用默认及缩小的限额分别触发 `54000`，核对角色设置、参数授权、复用计划与多个状态的同时占用 |
| 安装和依赖 | 在支持的各大版本验 `pg_agg.control`、固定 `agg`、角色权限，以及与各旧扩展不同 schema 共存 |
| 支持函数及并行 | 按具体包版本核对 `SAFE`、combine、internal 收发和逆转移，记录可重现的实际计划 |
| 数值与数组边界 | 按[接口验收项](/zh/spec/pg_agg/api/#open)核对多根、NaN、舍入门槛与数组形状 |
| 旧包迁移 | 依[逐包去向](#legacy)进行各环差分，单列依赖原错误、类型、旧函数 OID 或专用窗口的应用 |
