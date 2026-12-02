---
title: "opencc 规格"
linkTitle: "opencc"
description: "opencc 0.1.0（pg_opencc）的系统架构、静态词典嵌入、异常隔离边界、36 条地区路由与字形检测算法、IMMUTABLE 依赖追踪以及首版实测性能。"
weight: 30
icon: "fa-solid fa-language"
source_link: "https://github.com/pgsty/pg_opencc/tree/v0.1.0"
spec_status: released
---

适用版本：opencc 0.1.0（仓库 `pgsty/pg_opencc`，内置 OpenCC `1.4.2`）。原始源码与构建定义见 [v0.1.0 标签树](https://github.com/pgsty/pg_opencc/tree/v0.1.0)。

## 定位与核心契约 {#scope}

| 项目 | 规格 |
| --- | --- |
| 软件包与仓库 | `pg_opencc`（[pgsty/pg_opencc](https://github.com/pgsty/pg_opencc)） |
| SQL 扩展名与模式 | `opencc`，固定模式 `opencc`，`trusted = true` |
| 支持的 PostgreSQL | CI 覆盖 PG14–18；Pigsty 软件包覆盖 PG15–19 |
| 编码要求 | 仅支持 `UTF8` 数据库（非 UTF8 抛 `ERRCODE_FEATURE_NOT_SUPPORTED`） |
| 上游引擎 | OpenCC `ver.1.4.2`（commit `025f371dc76b598d77384fbdab90c937471844d8`） |
| 许可证 | 扩展本体 Apache-2.0；内置组件归属见 [NOTICE](https://github.com/pgsty/pg_opencc/blob/v0.1.0/NOTICE) |

所有内置转换、地区路由、字形检测与诊断函数在同一扩展版本下均为 `IMMUTABLE STRICT PARALLEL SAFE`：相同输入在任何操作系统与 CPU 架构上返回逐字节一致的输出，可安全用于表达式索引、存储生成列（PG18 需显式写 `STORED`）和 `CHECK` 约束。未来若引入用户自定义词典或运行时可变配置，须定义为 `STABLE` 并使用独立函数名。

## 分层架构与异常隔离 {#architecture}

代码按 C/C++ 边界严格拆为两层，防止 C++ 异常与 PostgreSQL `longjmp` 错误处理互相穿越：

```mermaid
flowchart LR
    SQL["PostgreSQL SQL / fmgr"] --> PG["src/opencc_pg.c (C / 参数校验 / palloc / ereport)"]
    PG -->|纯 C ABI & 错误码| CORE["src/opencc_core.cpp (C++ / OCPG_GUARD 捕获异常)"]
    CORE --> ENGINE["静态 libopencc.a + libmarisa.a"]
    ENGINE --> RES["EmbeddedResourceProvider (内存只读数组)"]
```

- **`src/opencc_pg.c`（PostgreSQL 接口层）**：负责编码检查、参数解析、错误码转 `ereport()`、`palloc` 返回值构造以及集合返回函数（SFRM_Materialize）。通过 `PG_FINALLY` 确保释放引擎分配的 `ocpg_table`，不在多次引擎调用间保留引擎内部指针。
- **`src/opencc_core.cpp`（OpenCC 封装层）**：唯一包含 OpenCC 头文件的翻译单元，严禁调用 `palloc`、`ereport` 或 `elog`。所有导出函数经 `OCPG_GUARD` 统一捕获 `std::bad_alloc`、`opencc::Exception`（不继承自 `std::exception`）、`std::exception` 及 `...`，映射为 `OCPG_OK`（`0`）、`OCPG_ERROR`（`-1`）、`OCPG_NOMEM`（`-2`）、`OCPG_UNSUPPORTED`（`-3`），错误文本写入模块私有缓冲区供 `ocpg_last_error()` 读取。
- **单进程引擎单例与缓冲回收**：`Engine` 单例在首次调用时堆分配且随进程常驻（避免进程退出期 C++ 静态析构顺序风险）；转换结果复用引擎内部 `std::string` 缓冲，调用方拷贝出 PostgreSQL `text` 后，若缓冲容量超过 1 MiB 则由 `ocpg_trim()` 立即释放。

## 静态构建与词典嵌入 {#packaging}

`vendor/opencc` 收录经 `tools/vendor-opencc.sh` 裁剪、未经修改的 OpenCC 1.4.2 源码（tarball SHA-256 `8e5f5cf7fe195bd9b9be851adc9738c1ef7dc5c24441dd5878a56db4087a9a70`，移除绑定、测试与 Jieba 插件）。`make` 构建流程如下：

1. 使用 CMake（`BUILD_SHARED_LIBS=OFF`、`CMAKE_POSITION_INDEPENDENT_CODE=ON`、隐藏符号可见性、`CMAKE_DISABLE_FIND_PACKAGE_Git=TRUE`）构建静态库 `libopencc.a`、`libmarisa.a`，并在构建机上编译全套 `.ocd2` 二进制词典。
2. 运行 `tools/embed_resources.py`，扫描 16 份配置 JSON 引用的全部 22 份 `.ocd2` 词典（合计约 1.2 MB），生成只读 C 字节数组文件 `build/opencc_resources.c`，按资源名排序计算统一 SHA-256 摘要（`ocpg_resource_digest`，经 `opencc.version()` 暴露）。
3. 链接生成 `opencc.so`：运行时由 `EmbeddedResourceProvider` 仅从内存表提供资源，拒绝回落到文件系统；Linux 平台通过 `-Wl,--exclude-libs,ALL` 与 `src/exports.map` 仅导出 PostgreSQL 所需的入口符号，彻底屏蔽 OpenCC 与 C++ 内部符号。

## 配置、路由与字形检测算法 {#algorithms}

### 16 套配置与内联封装

16 个内置配置注册在 `ocpg_configs[]`（见[参考手册](/zh/docs/opencc/reference/#configs)），其中 12 套 `stable`、2 套 `developing`（`s2hkp`/`hk2sp`）、2 套 `experimental`（`t2jp`/`jp2t`）。所有快捷 SQL 函数（如 `opencc.tw2sp(text)`）均采用单表达式 SQL 函数 `RETURN opencc.convert(input, 'tw2sp')`，PostgreSQL 优化器会自动内联，使 `opencc.tw2sp(col)` 与 `opencc.convert(col, 'tw2sp')` 命中同一个表达式索引。

### 36 条地区路由

`opencc.localize(input, target, source)` 覆盖 6 个标签（`zh-Hans`、`zh-Hant`、`zh-CN`、`zh-TW`、`zh-HK`、`ja`，不区分大小写且 `_` 等价于 `-`），静态映射表 `routes[]` 定义了全部 36 组有序配置链（最多 2 跳）：

- 仅涉及字形标签（`zh-Hans`/`zh-Hant`）时只做字形转换；涉及地区标签（`zh-CN`/`zh-TW`/`zh-HK`）时尽可能选用含词组的配置（如 `zh-CN → zh-TW` 走 `s2twp`，`zh-TW → zh-CN` 走 `tw2sp`）。
- 缺乏直达配置的对（如 `zh-TW → zh-HK`、`zh-CN → ja`）经 OpenCC 标准繁体两跳衔接（`{tw2t, t2hk}`、`{s2t, t2jp}`），路由成熟度取链中最低级别。
- `source => 'auto'` 依赖 `detect()` 判定源脚本（`japanese` → `ja`，目标为简体时 `traditional`/`mixed` → `zh-Hant`，其余默认 `zh-Hans`），无法区分港台词汇，因此港台转大陆词组时须显式指定 `source`。

### 字形检测启发式规则

`ocpg_script_stats()` 首次调用时从内嵌词典构建只读码点表 `ScriptTable`：
- 从 `STCharacters.ocd2` 提取非恒等单码点键标记为简体专属位（`1`），从 `TSCharacters.ocd2` 提取非恒等单码点键标记为繁体专属位（`2`）。
- 剔除 `TWVariants.ocd2` 与 `HKVariants.ocd2` 目标值中仅标为 `1` 的地区异体字；同时出现在两边的共享字（`3`）不计入任何一方。
- 扫描输入统计 CJK 汉字（`han`）、平假名/片假名（`U+3040..U+30FF`，`kana`）以及简繁专属字计数，`classify()` 按以下顺序判定：
  1. `han + kana == 0` → `none`
  2. `kana * 10 >= han + kana`（假名占比 ≥ 10%）→ `japanese`
  3. `simplified + traditional == 0` → `neutral`
  4. `simplified * 5 >= (simplified + traditional) * 4`（≥ 80%）→ `simplified`
  5. `traditional * 5 >= (simplified + traditional) * 4`（≥ 80%）→ `traditional`
  6. 其余情况 → `mixed`

## 诊断、预加载与依赖追踪 {#operations}

- **诊断函数**：`opencc.explain()` 调用 `Converter::Inspect()` 并在存在归一化前处理流水线时取最终主阶段；`opencc.ambiguities()` 调用 `ConvertWithAmbiguities()` 与 `GetAllConversions()`，将字节偏移换算为 1 起算的 UTF-8 字符偏移与长度返回；`opencc.candidates()` 直接调用 `GetAllConversions()`。
- **启动预加载（`opencc.preload`）**：在 `_PG_init()` 注册为 `PGC_SIGHUP` + `GUC_LIST_INPUT` 字符串参数（默认空串），支持逗号分隔的配置名或 `all`。加载动态库时立即初始化所列配置；配合 `shared_preload_libraries = 'opencc'` 启动 postmaster 后，所有子后端进程通过写时复制共享已构建的词典内存页。
- **升级依赖盘点（`opencc.dependents()`）**：查询 `pg_depend` 找出依赖 `opencc` 模式下函数的所有非扩展内部对象（表达式索引、存储生成列、`CHECK` 约束、物化视图；兼容 PG14 `deptype = 'a'` 与 PG15+ `pg_attrdef` `deptype = 'n'`），并按对象类型生成可直接执行的 `REINDEX INDEX CONCURRENTLY`、`UPDATE ... SET col = DEFAULT`、`DROP/ADD NOT VALID + VALIDATE CONSTRAINT` 或 `REFRESH MATERIALIZED VIEW` 语句。

## 首版实测性能与内存 {#measurements}

以下为 `v0.1.0` 发布标签记录的 macOS arm64 实测数据（来源：[v0.1.0 README](https://github.com/pgsty/pg_opencc/blob/v0.1.0/README.md#behavior-to-know)）：

```echarts {height="300px"}
backgroundColor: transparent
tooltip:
  trigger: axis
  axisPointer:
    type: shadow
grid:
  left: 16
  right: 24
  top: 32
  bottom: 16
  containLabel: true
xAxis:
  type: category
  data: ["t2s", "s2t", "s2twp"]
yAxis:
  type: value
  name: "MB (RSS 增量)"
series:
  - name: "单后端常驻内存增量"
    type: bar
    barMaxWidth: 44
    itemStyle:
      color: "#3b82f6"
      borderRadius: [4, 4, 0, 0]
    label:
      show: true
      position: top
      formatter: "{c} MB"
    data: [6, 28, 42]
```

| 指标 | `t2s` | `s2t` | `s2twp` | 说明 |
| --- | ---: | ---: | ---: | --- |
| 单后端首次加载 RSS 增量 | 约 6 MB | 约 28 MB | 约 42 MB | 简转繁大词表占主要体积，高并发建议用 `opencc.preload` 共享 |
| 10.8 MiB 文本转换耗时 | — | 0.11 s | 0.22 s | 分别约 98 MiB/s 与 49 MiB/s |
| 20 万行短文本转换耗时 | — | 0.14 s | 0.32 s | 含 PostgreSQL 逐行执行器开销 |
| 后端首次调用冷启动 | 2–21 ms | 2–21 ms | 2–21 ms | 仅首调构造转换器，后续复用进程缓存 |

## 验收与回归测试 {#verification}

`make installcheck` 运行 5 套回归测试，并在 GitHub Actions CI 中覆盖 PostgreSQL 14–18：

- `opencc_convert`：全部 16 套配置封装与 `convert()` 一致性、上下文分词、CJK 兼容汉字规范化（`U+F9F4 → 林`）、大文本、表达式索引命中与并行安全属性检查。
- `opencc_localize`：36 条地区路由表、大小写与下划线标签兼容、显式源地区 vs `auto` 检测、`detect()` 与 `script_stats()` 及 `CHECK` 约束验证。
- `opencc_inspect`：`ambiguities()`、`candidates()`、`explain()` 分段拼接一致性与未知配置报错提示。
- `opencc_ops`：`version()` 摘要校验、惰性加载状态、`dependents()` 生成语句实跑验证（含 PG14 生成列依赖修正 [b7831dc](https://github.com/pgsty/pg_opencc/commit/b7831dc)）及非超级用户可执行性。
- `opencc_upstream`：由 `tools/gen_upstream_test.py` 从 OpenCC 1.4.2 官方测试集生成的 556 个黄金用例。
