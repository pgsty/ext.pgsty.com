---
title: "Go 与 PostgreSQL 性能对照"
description: "在同一台 Apple M5 Max 上比较真实语料的匹配、替换、内存占用与执行计划。"
weight: 10
icon: fa-solid fa-gauge-high
source_link: "https://github.com/pgsty/acdat/blob/v0.1.1/docs/PERFORMANCE.md"
---

适用版本：acdat 0.1.1。[查看 v0.1.1 标签中的原文](https://github.com/pgsty/acdat/blob/v0.1.1/docs/PERFORMANCE.md)。

测试日期为 2026-08-24（Asia/Shanghai）。

本报告记录本地工程基准，结论适用于文中列出的环境和负载。

## 测试结论 {#executive-summary}

匹配核心本身很快，主要开销取决于查询或程序如何执行。

- 一次性流式处理文件时，原版 Go 专用程序最快。
- 用历史语料中的 1,030 万条短文本做替换，PostgreSQL 单后端耗时约为 Go 专用程序的 1.8 倍。
- 在 PostgreSQL 内部，替换计算原本耗时 2.007 秒，启用 4 个并行工作进程后降至 0.510 秒，8 个降至 0.291 秒。
- 上述并行计时不含客户端传输、持久化写入或 WAL。
- 每行 1 KiB 或 64 KiB 时，单个 PostgreSQL 后端调用 `contains` 的持续吞吐量约为 0.91 GiB/s，约为独立核心在对应根节点失配测试中的 94%。
- 每行约 33 字节时，执行器逐行处理与函数调用使单后端吞吐量降到约 0.52 GiB/s。
- 对于含 1,114 条模式的真实词典，C 扩展缓存下来的运行时结构约占 227 KiB，Go 参考实现保留的自动机堆内存约为 3.56 MiB。
- SQL 显式指定行顺序后，Go 与 PostgreSQL 对整个语料的替换结果逐字节一致。

流式批处理文件优先选 Go。候选行已经在库内、单行较长或能利用并行查询时，用扩展直接在 PostgreSQL 内执行规则更合适。

## 测试版本 {#tested-revisions}

| 组件 | 版本 |
|---|---|
| Go 原始参考实现（`origin/master`） | `4fe39443915cd1879ef07474f10f87dc0694a0f4` |
| PostgreSQL 扩展（`main`） | `0d8a7c422639bf20c2550a976d845afd40389728` |
| 扩展版本 | `0.1.1` |

已安装的 `acdat.dylib` 与从上述 `main` 提交构建的产物逐字节一致。

## 测试主机 {#test-host}

| 项目 | 值 |
|---|---|
| 系统 | Apple M5 Max, arm64 |
| CPU | 18 个物理核 |
| 内存 | 128 GiB |
| OS | macOS 26.5.2，构建号 25F84 |
| Go | go1.27.0 darwin/arm64 |
| C 编译器 | Apple clang 21.0.0 |
| PostgreSQL | 18.6（Homebrew） |

macOS 未报告温控或性能警告。这是一台多人共用的开发机，测试期间未隔离其他负载，平均负载约为 3–5。各项取中位数以减小短时调度波动的影响。

测试使用独立的 PostgreSQL 实例，设置如下。

- `shared_buffers = 2GB`
- `jit = off`
- 测试时设置 `autovacuum = off`。
- 为缩短准备时间，设置 `fsync = off`、`synchronous_commit = off` 和 `full_page_writes = off`。
- 测量固定 4 个及 8 个工作进程的计划时，在表上显式设置 `parallel_workers`，并将并行启动开销和元组传输开销设为零。

扫描查询是只读的，关闭持久化对其 CPU 开销没有影响。编译并存储的计时则不能当作持久提交的耗时。

## 测试方法与计时口径 {#methodology-and-interpretation}

- 主要扫描结果均在热缓存下测得。
- Go 的分阶段计时各运行五次，取中位数。
- PostgreSQL 真实语料测试运行三次，取中位数。
- 独立 C 基准矩阵中的每种组合运行三次，取中位数。
- PostgreSQL 的 10 万条模式编译及短行测试各运行五次。
- 文中“4 个工作进程”和“8 个工作进程”均指 `Gather` 启动的工作进程数。主进程也可参与，估算自动机内存的上限时需分别预留 5 份或 9 份进程私有副本。
- PostgreSQL 的 `contains`、`matches` 和 `replace` 测试只返回一行聚合结果。计时包括表扫描、执行器、函数调用、每个参与进程首次物化自动机及构造结果的开销，不含向客户端传输每条处理后的记录。
- Go 将结果写入文件系统页缓存，未调用 `fsync`。
- 历史语料的吞吐量按源文件大小 306.928 MiB 除以实际耗时计算。

例如，并行 `replace` 的聚合计算耗时 0.291 秒，只衡量库内计算；持久化导出或更新 322 MB 数据还需单独计时。

## 历史真实语料 {#historical-real-corpus}

原仓库提供了当年比赛所用的词典和输入语料。

| 项目 | 值 |
|---|---:|
| 词典规则数 | 1,114 |
| 词典字节数 | 27,659 |
| 输入行数 | 10,318,163 |
| 输入字节数 | 321,837,358 (306.928 MiB) |
| 输出字节数 | 322,091,448 (307.170 MiB) |
| 最长模式 | 40 个 UTF-8 字节，14 个字符 |
| 至少命中一条模式的行数 | 581,162 (5.632%) |
| 计入重叠的匹配数 | 601,838 |

内容指纹如下。

| 文件或产物 | SHA-256 或 MD5 |
|---|---|
| `dict.txt` 的 SHA-256 | `73f1003f290206cc15bf5aba8d6024835ec9d320dc3f5d4deb1f913216402249` |
| `video_title.txt` 的 SHA-256 | `8665b95ca1b435a107285ac947667e8010b7efee8220b73e5acd6795da0be7fc` |
| 预期替换结果的 MD5 | `5d76461b53079d20c08eb0b33c46b7cd` |

解包前还对照 Git blob ID 核验了仓库中的四个大数据分片和词典归档。

## 正确性验证 {#correctness-results}

语料结果、SQL 行为和扩展测试均通过验证。

1. Go 参考实现输出 10,318,163 行、322,091,448 字节，MD5 与历史预期值一致。
2. PostgreSQL 编译了相同的 1,114 条模式及其 ID、优先级和字面替换值。
3. 采用 `leftmost_longest` 替换策略后，PostgreSQL 输出的行数、字节数、MD5 均与 Go 一致。
4. `make core-test` 通过。
5. `make installcheck` 中的 `acdat_basic` 和 `acdat_errors` 均通过。
6. `make cache-smoke-test` 通过了 10 万条模式的大自动机缓存检查。

源文件使用 CRLF 换行。装载到 PostgreSQL 时保留每个文本值末尾的回车符，同时记录原始行号。最终校验查询使用 `ORDER BY line_no`。堆表扫描的返回顺序并无保证，早期一次 MD5 差异即来自行序，替换内容本身一致。

## Go 各阶段耗时 {#go-stage-breakdown}

原版 Go 实现专为这组负载编写，按 rune 匹配，写死三类替换，使用固定大小的小型匹配缓冲区和带缓冲的流式 I/O。

测试程序按 `lib.Run` 的执行流程加计时，各阶段的中位数如下。

| 阶段 | 中位数 | 占完整计时运行的比例 | 说明 |
|---|---:|---:|---|
| 解析词典并构建自动机 | 1.401 ms | 0.12% | 1,114 条规则 |
| 读取、查找、替换，丢弃输出 | 1.070 s | 92.44% | 含输入读取 |
| 增加输出缓冲写入后的耗时差 | 约 82.6 ms | 7.14% | 写出结果和丢弃结果两种计时中位数之差 |
| 测试框架、GC 和关闭文件等剩余开销 | 约 3.5 ms | 0.30% | 测量开销 |
| 完整计时运行 | 1.157 s | 100% | 使用 I/O 缓存，未调用 `fsync` |
| 按需进行流式 MD5 校验 | 0.388 s | 单独计时 | 重新读取 322 MB 的结果 |

在热缓存中单纯复制 321.8 MB 输入耗时 63.8 ms。Go 运行时间的大头是匹配和替换，缓存中的文件搬运开销较小。

未加计时点的 Go 程序独立执行五次，单次运行中位数为 1.11 秒。

- 每秒 930 万行。
- 276.5 MiB/s。
- 进程峰值 RSS 约 10.5–11.4 MiB。
- 输出的 MD5 与预期完全一致。

仓库内置的 `Benchmark(10)` 不适合作为主要内存指标。它设置 `GOGC=off`，在同一进程中反复重建自动机，校验结果时还通过 `ioutil.ReadFile` 一次读入全部 322 MB 输出。这种测法的 RSS 约为 384 MiB，正常单次流式运行约为 11 MiB。

## PostgreSQL 处理真实语料的表现 {#postgresql-real-corpus-performance}

### 词典构建与自动机生命周期 {#dictionary-build-and-machine-lifecycle}

| 阶段 | 中位数或大小 |
|---|---:|
| 聚合编译并返回自动机大小 | 1.162 ms |
| 编译并通过 CTAS/TOAST 存储 | 3.095 ms |
| 已存储的编译产物 | 275,618 字节（269.2 KiB） |
| 物化后缓存的运行时结构 | 232,630 字节（227.2 KiB） |
| 状态数 / DAT 槽位数 | 10,840 / 10,984 |
| 替换文本总量 | 11,182 字节 |

与扫描 1,030 万行相比，构建词典的开销可以忽略。

### 各查询操作的端到端耗时 {#end-to-end-query-operators}

| 负载 | 单后端 | 4 个工作进程 | 8 个工作进程 | 结果 |
|---|---:|---:|---:|---:|
| 只扫描表并聚合 | 0.244 s | 0.069 s | 0.045 s | 文本共 311,519,195 字节，不计行末 LF |
| `contains` | 1.522 s / 201.7 MiB/s | 0.398 s / 771.7 MiB/s | 0.228 s / 1.31 GiB/s | 581,162 行命中 |
| `replace(leftmost_longest)` | 2.007 s / 153.0 MiB/s | 0.510 s / 602.1 MiB/s | 0.291 s / 1.03 GiB/s | 输出共 322,091,448 字节，含 LF |
| `matches(all_overlapping)` | 3.678 s / 83.4 MiB/s | 0.816 s / 376.3 MiB/s | 0.476 s / 645.1 MiB/s | 601,838 次匹配 |

相对于单后端，并行加速比如下。

| 负载 | 4 个工作进程 | 8 个工作进程 |
|---|---:|---:|
| `contains` | 3.83x | 6.67x |
| `replace` | 3.94x | 6.89x |
| `matches` | 4.51x | 7.73x |

### 扣除基线后的分阶段估算 {#baseline-subtracted-stage-view}

从总耗时中减去纯扫描的中位数 0.244 秒，可粗略估算单后端的时间花在哪里。这是对查询耗时做差，未经 C 层性能剖析器直接采样。

| 负载 | 总耗时 | 纯扫描占比 | 函数、执行器及构造结果的额外耗时 |
|---|---:|---:|---:|
| `contains` | 1.522 s | 0.244 s (16.0%) | 1.278 s (84.0%) |
| `replace` | 2.007 s | 0.244 s (12.1%) | 1.763 s (87.9%) |
| `matches` | 3.678 s | 0.244 s (6.6%) | 3.435 s (93.4%) |

这组短行语料的瓶颈在逐行进入函数、匹配、生成替换结果、构造匹配元组及执行集合返回函数（SRF）。表访问只占较小一部分。

## Go 与 PostgreSQL 直接对照 {#direct-go-versus-postgresql-comparison}

| 对比项 | Go 参考实现 | PostgreSQL 扩展 | 结果解读 |
|---|---:|---:|---|
| 真实词典构建 | 1.401 ms | 1.162 ms，连同存储为 3.095 ms | 两者开销均可忽略 |
| 常驻自动机堆内存 | 3.56 MiB | 缓存的运行时结构为 227 KiB | C 运行时占用约为 Go 的 1/16 |
| 专用程序一次完成替换 | 1.11 s | 2.007 秒，单后端库内计算 | 对这组短行，PostgreSQL 耗时约为 Go 的 1.81 倍 |
| 4 个工作进程在库内替换 | 不适用 | 0.510 s | 按实际经过时间，计算速度约为单次 Go 程序的 2.18 倍，未计传输和存储 |
| 8 个工作进程在库内替换 | 不适用 | 0.291 s | 计算速度约为单次 Go 程序的 3.81 倍，未计传输和存储 |
| 经 `psql` 返回完整有序结果 | 流式写出文件耗时 1.11 秒 | 4.05 s | PostgreSQL 的耗时主要来自客户端缓冲和有序行传输 |

通过 `psql` 取回结果耗时 4.05 秒，此流程用于校验正确性。`psql`/libpq 缓冲了普通 `SELECT` 返回的庞大结果集，客户端 RSS 达到约 673 MiB。生产导出应使用流式 `COPY`；若下一步仍在库内处理或物化，就让数据留在服务端。

二者承担的工作也不同。Go 程序专用于竞赛数据替换，扩展还要校验可移植产物、支持 text 和 bytea、保留 ID 和优先级、返回字节和字符坐标、处理多种匹配策略、限制输出，并经过 PostgreSQL 执行器。

## 内存占用 {#memory-behavior}

### Go {#go}

- 常驻自动机数组合计 3,731,840 字节。
- GC 后测得自动机堆内存增量为 3,735,792 字节（3.56 MiB）。
- 单次运行的进程峰值 RSS 约为 11 MiB。
- I/O 采用流式处理，正常替换过程无需在内存中保留 322 MB 的完整输入或输出。
- 历史版本的正确性校验辅助函数会一次性读取文件，估算生产内存时应将其排除。

### PostgreSQL 扩展 {#postgresql-extension}

`acdat_prepare_runtime` 执行后，格式主版本 1 的缓存会释放已物化的 `output_link` 数组，只保留四个槽位数组、根转移表、终止项和替换数据。在本次 arm64 构建中，运行时数据量按下式计算。

```text
缓存的运行时结构（字节） = 120
               + 4 * slot_count * 4
               + 256 * 4
               + pattern_count * 40
               + replacement_bytes
```

实测或依公式计算得到的稳态缓存占用如下。

| 词典构成 | 已存储的编译产物 | 每进程运行时缓存 | 9 个进程的内存预算（8 个工作进程加主进程） |
|---|---:|---:|---:|
| 历史词典，1,114 条规则 | 269.2 KiB | 227.2 KiB | 约 2.0 MiB |
| 生成的 10 万条共享前缀规则 | 5.936 MiB | 5.512 MiB | 约 49.6 MiB |
| 合成的 10 万条随机 ASCII 规则 | 28.961 MiB | 23.933 MiB | 约 215.4 MiB |

这些值仅覆盖稳态自动机缓存。后端首次使用时还需取回并展开 TOAST 产物，申请校验临时空间，之后才释放展开的副本。`matches` 和 `replace` 还需为当前行及其匹配数或输出大小分配结果内存。

历史源文件为 306.9 MiB，装入普通 PostgreSQL 堆表后约 622 MiB，未建索引就有约 2 倍的存储或缓存占用。这部分源自表的存储形式，与自动机内存分开计算。

## 10 万条模式的独立核心测试矩阵 {#100k-pattern-standalone-core-matrix}

运行命令

```bash
BENCH_REPEATS=3 BENCH_INPUT_MIB=16 make bench-matrix
```

所有组合均使用已物化的运行时结构，对应 PostgreSQL 的缓存扫描路径。

| 10 万条模式的负载 | 文件或产物 | 运行时占用 | 构建耗时 | 物化耗时 | 扫描吞吐量 |
|---|---:|---:|---:|---:|---:|
| ASCII，无命中 | 28.961 MiB | 23.933 MiB | 98.584 ms | 7.989 ms | 72.57 MiB/s |
| 仅访问根节点，无命中 | 27.054 MiB | 22.407 MiB | 65.295 ms | 7.632 ms | 965.43 MiB/s |
| ASCII，密集命中 | 28.961 MiB | 23.933 MiB | 96.183 ms | 8.092 ms | 361.60 MiB/s |
| UTF-8 字节，无命中 | 28.673 MiB | 23.703 MiB | 92.937 ms | 8.915 ms | 971.11 MiB/s |

不同负载的结果相差很大。根节点直接失配能省去多数状态遍历，普通 ASCII 失配则要反复沿失配指针跳转，访问的工作集也大得多。仅凭词条数量无法预测吞吐量。

## 在 PostgreSQL 中使用 10 万条模式 {#100k-patterns-inside-postgresql}

PostgreSQL 编译测试使用形如 `pattern-NNNNNNNN` 的模式。它们共享很长的前缀，生成的自动机远小于独立测试中的随机词典，比较构建时间与产物大小时应考虑这一差异。

| 项目 | 结果 |
|---|---:|
| 模式数 | 100,000 |
| 状态数 / 槽位数 | 111,127 / 111,191 |
| 聚合编译 | 36.910 ms |
| 编译并通过 CTAS/TOAST 存储 | 69.161 ms |
| 已存储的编译产物 | 6,224,012 字节（5.936 MiB） |
| 缓存的运行时结构 | 5,780,200 字节（5.512 MiB） |
| 对生成的短行调用 100 万次，均在根节点失配 | 129.011 ms |

### 行宽对吞吐量的影响 {#row-width-sensitivity}

三组测试使用同一台含 10 万条模式的自动机，各自扫描约 256–314 MiB 在根节点失配的文本。

| 行宽与行数 | 单后端 | 4 个工作进程 | 8 个工作进程 |
|---|---:|---:|---:|
| 每行约 33 字节，共 1,000 万行 | 600.624 ms / 522 MiB/s | 140.086 ms / 2.19 GiB/s | 104.017 ms / 2.94 GiB/s |
| 每行 1 KiB，共 262,144 行 | 281.564 ms / 909 MiB/s | 73.290 ms / 3.41 GiB/s | 49.947 ms / 5.01 GiB/s |
| 每行 64 KiB，共 4,096 行 | 280.353 ms / 913 MiB/s | 70.504 ms / 3.55 GiB/s | 48.777 ms / 5.13 GiB/s |

在 1 KiB 和 64 KiB 行上，单后端吞吐量约为独立核心根节点失配基线（965 MiB/s）的 94%，33 字节行上约为 54%。可见开销集中在 PostgreSQL 的逐行调用边界；每次调用处理的有效数据足够多时，扫描速度便接近独立核心。

扫描 1,000 万条短行时，4 个工作进程的加速比为 4.29 倍，高于需求文档提出的 2.5 倍目标；8 个进程为 5.77 倍。100 万行的测试加速比相对较低，因为单后端本来就只需约 58 ms，并行启动及各进程准备自动机的时间占比过高。

## 并行 `matches` 的执行计划陷阱 {#parallel-matches-planning-trap}

下列直接连接两张表的写法结果正确，但在本次测试中产生了低效的并行计划。

```sql
SELECT count(*)
FROM bench_doc AS d
CROSS JOIN bench_machine AS m
CROSS JOIN LATERAL acdat.matches(
  d.line, m.machine, 'all_overlapping'
) AS h;
```

使用 8 个工作进程时，PostgreSQL 把仅含一行的自动机表放进扫描文档的循环。`EXPLAIN (ANALYZE, BUFFERS)` 给出的结果如下。

- `bench_machine` 被扫描 10,318,163 次。
- 仅此扫描就产生超过 1,030 万次缓冲区命中。
- 总耗时为 10.43 秒。

把自动机改为不相关的标量子查询，让 InitPlan 只取一次，便可避免重复扫描。

```sql
SELECT count(*)
FROM bench_doc AS d
CROSS JOIN LATERAL acdat.matches(
  d.line,
  (SELECT machine FROM bench_machine),
  'all_overlapping'
) AS h;
```

修改后，8 个工作进程的耗时降至 0.476 秒，快约 22 倍，仍返回相同的 601,838 次匹配。每条查询应只发布或选取一次自动机；扫描大表前应查看并行执行计划。可使用 `MATERIALIZED` 或等效的 InitPlan，避免连接重排把自动机放进文档循环。

## 按场景选择执行方式 {#scenario-guidance}

| 场景 | 建议做法 | 原因 |
|---|---|---|
| 一次性文件替换 | 使用原版 Go 工具或专用流式程序 | 延迟最低，RSS 约 11 MiB |
| 数据已在 PostgreSQL，只需判断有无匹配 | `acdat.contains` | 省去构造匹配元组和输出文本的开销 |
| 库内脱敏或规范化 | 先筛候选行，再调用 `acdat.replace` | 数据留在库内，容易并行处理 |
| 提取实体或 IOC | 调用 `acdat.matches`，用显式 InitPlan 取得自动机 | 可返回 ID 和位置，需要检查执行计划 |
| 宽文档或日志内容 | PostgreSQL 扩展 | 单后端可达独立核心约 94% 的吞吐量 |
| 数百万条极短的行 | 先过滤候选行，扫描规模足够大时再启用并行 | 执行器的逐行开销占主导 |
| 导出完整结果集 | 使用流式 `COPY` 或在应用端流式消费 | 避免客户端为普通 `SELECT` 缓冲整个结果集 |
| 10 万条以上模式且有多个工作进程 | 按单份运行时大小乘以参与进程数预留内存 | 每个工作进程各自物化一份自动机 |

## 局限与待验证事项 {#limitations-and-remaining-validation}

以下指标仍需另行测量。

- 文件系统冷缓存或 TOAST 冷缓存下的延迟。
- 持久化 `INSERT`、`UPDATE`、命中表物化以及 WAL 和复制开销。
- 混合负载下并发客户端的吞吐量与延迟。
- 构建大词典期间整个后端进程的峰值 RSS。
- Linux amd64 或 arm64 的性能。
- 当代大型真实中日韩、URL、IOC 或二进制签名字典上的表现。
- 在完全相同的词典上与正则交替、`LIKE ANY`、`pg_trgm` 或其他 AC 实现的对比。
- 软件包测试环境或生产主机上的性能。

历史语料能精确核对 Go 兼容性，还有稳定的完整输出校验和，但 1,114 条规则离扩展的 10 万条目标尚远。合成矩阵覆盖规模和执行形态，仍需用当代真实词典做基准测试。

## 复核命令 {#verification-commands}

核心与扩展检查如下。

```bash
make core-test
make installcheck
make cache-smoke-test
BENCH_REPEATS=3 BENCH_INPUT_MIB=16 make bench-matrix
```

以下是在 PostgreSQL 中对真实语料执行的代表性查询。

```sql
SELECT count(*) FILTER (WHERE acdat.contains(d.line, m.machine))
FROM bench_doc AS d
CROSS JOIN bench_machine AS m;

SELECT sum(octet_length(
  acdat.replace(d.line, m.machine, 'leftmost_longest')
) + 1)
FROM bench_doc AS d
CROSS JOIN bench_machine AS m;

SELECT count(*)
FROM bench_doc AS d
CROSS JOIN LATERAL acdat.matches(
  d.line,
  (SELECT machine FROM bench_machine),
  'all_overlapping'
) AS h;
```

## 结论与适用场景 {#final-assessment}

ACDAT 0.1.1 作为库内精确字面规则引擎，本次测试得出以下结果。

- 完整历史语料的处理结果与 Go 原版一致。
- 构建耗时短，自动机体积小。
- 缓存的 C 运行时结构比 Go 参考实现紧凑得多。
- 单后端处理短行替换时，经过 PostgreSQL 调用边界的额外开销清晰可见。
- 宽行上的吞吐量接近独立扫描核心。
- 负载足够大时，4 个和 8 个工作进程均能有效加速扫描。
- 执行计划、结果传输及每个工作进程单独占用的内存，都与匹配算法本身同等重要。

一次性流式文件任务适合使用 Go。当数据和后续处理都在 PostgreSQL 内时，使用扩展，并在 SQL 计划中只编译或选取一次自动机，供整个扫描复用。
