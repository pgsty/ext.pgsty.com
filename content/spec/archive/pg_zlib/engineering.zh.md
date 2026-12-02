---
title: "pg_zlib 构建、资源预算与候选接口"
linkTitle: "构建与资源预算"
weight: 20
icon: "fa-solid fa-screwdriver-wrench"
description: "设计草案，未发布。整理 @Ron 的 compress 专稿中可用于 pg_zlib 的构建方案、编解码器内存约束、测量方法和待评估接口。"
draft: true
spec_status: archived
aliases:
  - /spec/pg_zlib/engineering/
---

> [!NOTE]
> 此稿已归档，保留当时的接口、候选方案及证据。当前范围、合同与验收记录见 [pg_compression 工程规格](/zh/spec/pg_compression/)。

## 系统库与静态构建 {#build}

P0 拟用 C 和 PGXS 构建，扩展显式链接五个系统库。gzip、zlib、raw deflate 共用 libz，另外四种方法各用一个库。PostgreSQL 可关闭 zlib，LZ4、zstd 也取决于内核构建选项。扩展显式声明链接依赖，加载器可复用进程中已加载的同一份共享库，包管理器也能推导运行时依赖。五个必需库缺一则构建失败，官方同一版本应公开同一套 SQL 能力。[PostgreSQL 构建选项](https://www.postgresql.org/docs/15/install-procedure.html) · [PGXS](https://www.postgresql.org/docs/15/extend-pgxs.html)

| 库 | 专稿建议的最低构建版本 | 需要探测的公开能力 |
| --- | --- | --- |
| zlib | 1.2.11 | `deflateInit2`／`inflateInit2` 三种封装、字典和分配回调。兼容 ABI 的替代库也要实测帧头、字节差分和原文互通。[手册](https://zlib.net/manual.html) |
| libbz2 | 1.0.6 | `BZ2_bzCompress`／`BZ2_bzDecompress` 流式接口、自定义分配器、从流末继续下一个流。[手册](https://sourceware.org/bzip2/manual/manual.html) |
| libzstd | 1.4.0 | 稳定的上下文参数、流式压缩／解压、字典、帧长度与 `ZSTD_d_windowLogMax`。仅静态或实验性导出的 API 不能充当系统共享库的必需符号。[1.4.0 公开头文件](https://github.com/meta/zstd/blob/v1.4.0/lib/zstd.h) |
| liblz4 | 1.8.0 | `LZ4F_getFrameInfo`、`LZ4F_decompress` 和分块编码。LZ4F 结构中 `contentSize = 0` 可表示未指定，读取时应区分长度字段是否存在。[1.8.0 帧 API](https://github.com/lz4/lz4/blob/v1.8.0/lib/lz4frame.h) |
| liblzma | 5.2 | 带 memlimit 的 `lzma_stream_decoder`、预估编码内存的 `lzma_easy_encoder_memusage`、单线程接口及 CRC64。[liblzma 容器 API](https://tukaani.org/xz/liblzma-api/container_8h.html) |

版本数字是验证下界，不代表这些旧版本均可直接分发。用 `pkg-config` 找头文件和库。没有相应 `.pc` 的系统（尤其是 libbz2）用编译、链接探针验证。记录编译头文件版本、实际加载库版本、ABI 和系统补丁。安装时缺必需符号或运行库低于已用 API 的下界应明确失败。发行版的兼容回移以探针和回归结果为准。动态库更新后更换后端进程再对照，避免新旧进程加载不同副本。

**`VENDOR=1` 是静态备选。** 适用于某平台缺可分发的系统库或离线交付。自行从可溯源版本编译 PIC 归档。Linux 用符号可见性、version script 和 `--exclude-libs`，macOS 用导出符号列表。保留 PG 模块魔数、需要的初始化钩子、SQL C 入口及对应的 `pg_finfo_*`。在 Linux 用 `readelf -d` 和 `nm -D --defined-only`，macOS 用 `otool -L` 和 `nm -gU` 核对依赖和导出。还要在已加载系统库的后端调用每种方法，确认实际调用的库版本，捕捉符号串用。

静态包随包提供各库原始许可证和版权归属、固定源版本与摘要、链接方式及 SBOM。打入包中的库由维护方跟踪安全更新、重新构建和分发。动态包优先使用发行版维护的 ABI 与补丁。zstd 可选宽松的 BSD 许可分支，其他库按实际选中的组件、版本和许可逐项登记。[Debian 内嵌代码副本政策](https://www.debian.org/doc/debian-policy/ch-source.html#embedded-code-copies) · [zstd 许可选项](https://github.com/meta/zstd/blob/v1.4.0/lib/zstd.h)

P1 分别探测系统的 libbrotlienc／libbrotlidec 和 libsnappy。libsnappy 的 C API 处理数据块，SQL 承诺的 framed 格式还需解析流标识、块长和 CRC-32C。应逐发行版核对包、C++ 运行时依赖、静态符号和许可。缺库时评估静态备选，无法保持同一格式和资源上限则暂缓该方法。[Brotli 库](https://github.com/google/brotli) · [Snappy C API](https://github.com/google/snappy/blob/main/snappy-c.h) · [Snappy framing](https://github.com/google/snappy/blob/main/framing_format.txt)

## 工作内存与错误清理 {#memory}

计量分为两项。解压输出按实际产出的明文字节跨帧累计，工作内存按编码器或解码器**同时存活**的分配计量。输入、PostgreSQL 进程基线、最终类型转换和总 RSS 另行记录。外层查询可同时处理多列或使用多个 worker。两项 GUC 均为每次调用的额度。[GUC 定义](/zh/spec/archive/pg_zlib/#limits)

1. **读取和预检。** 用带边界检查的 API 读取头，检查长度加法、乘法及 `VARHDRSZ` 后再换算为库的整数类型。能确定超限时在分配前拒绝。未知原长采用固定小块。对外部 TOAST 输入先查逻辑大小，能切片时有界读取，必须额外物化的副本先记入预算。禁止从未核验的原长直接申请整块输出。
2. **约束编解码器。** zstd 用 streaming API，按剩余工作内存下调 `ZSTD_d_windowLogMax` 并预留上下文、字典和缓冲。窗口上限只覆盖窗口这一项。xz 设置解码器 memlimit，编码前估算当前 preset 的工作内存。LZ4 只走 LZ4F、有界块和受限目标缓冲区。其余库也须在每次分配前记账，或用有依据的保守工作区上界先预留。库的回收回调可防泄漏，不能限制一次过大的分配。若某平台无法证明 P0 路径有界，停在构建或发布验收阶段。[zstd 参数手册](https://meta.github.io/zstd/doc/api_manual_latest.html) · [liblzma 内存约束](https://tukaani.org/xz/liblzma-api/container_8h.html)
3. **处理每一块。** 压缩和解压都限制每次交给库的输入量和输出容量，校验已消费字节、已产出字节和库返回的流末标志。无进展且输入耗尽时按截断处理，不能空转。输出恰为上限时仍需验证结束标记、校验和及剩余输入。多出一个明文字节就报 `54000`。处理帧头、空成员、跳过段、收尾和仅计数的路径也须检查中断。不从后端开启编解码线程。
4. **核算峰值。** 每次增长前计算旧块与新块可能同时存活时的峰值。避免先积攒一份完整输出再拷贝为 `bytea`。未知长度若无法保证峰值，可先受限计数、校验并丢弃输出，再按已验证长度分配最终值、第二遍写入。两遍均受同一额度、字典和取消规则约束，额外耗时进入基准。输出存储峰值目标为输出限额加一个已注明大小的固定缓冲，编解码器工作区峰值另须 ≤ `max_memory`。
5. **清理与复用。** 对 zlib、libbz2、liblzma、Brotli 等可用的公开分配回调，优先挂到单次调用的 PostgreSQL 内存上下文并核算大小。库自管堆内存时，在持有句柄前后安排好 `MemoryContext` reset 回调或等价清理，使正常、ERROR 和取消路径只释放一次。若逐行性能确需用 `fn_extra` 复用上下文，须在 `fn_mcxt` 注册销毁、逐次清空字典和流状态，重新应用并核算当前限额。取消后的上下文在下次调用前销毁或安全重置。

降低输出限额即可用普通测试数据复核边界。以下验收 SQL 供 DBA 在测试库运行。第一个查询应为 65536，第二个应报 `54000`，最后回滚。另用不带声明长度的流与多成员重复测试，以覆盖无法提前拒绝的路径。

```sql
BEGIN;
SET LOCAL zlib.max_output_size = '64kB';
SELECT octet_length(zlib.decompress(zlib.compress(repeat('a', 65536), 'gzip')));
SELECT octet_length(zlib.decompress(zlib.compress(repeat('a', 65537), 'gzip')));
ROLLBACK;
```

## 安装、平台与测量 {#release}

`pg_zlib.control` 的安装目标是固定 `schema = 'zlib'`、`relocatable = false`，通过验收才启用 `trusted = true`。trusted 允许有数据库 CREATE 权限的角色安装，安装脚本可由引导超级用户执行。PG 15 在固定的目标 schema 缺失时可按当前用户创建，因此仍要单独核查 schema 属主。部署可由 DBA 预建并持有 schema、仅授使用者 USAGE。安装或升级时核查属主、可写 ACL 和同名对象，拒绝接管非受信对象。审计脚本的名称解析，限定内建类型和调用，安装用 `CREATE`，不以 `OR REPLACE` 覆盖既有对象。C 函数保留受控属主。[PostgreSQL 扩展打包与安全](https://www.postgresql.org/docs/15/extend-extensions.html) · [PG 15 固定 schema 的创建路径](https://github.com/postgres/postgres/blob/REL_15_STABLE/src/backend/commands/extension.c)

验收应同时覆盖空库管理员安装、普通角色在安全 schema 安装、冲突 schema 拒绝、`ALTER EXTENSION pg_zlib SET SCHEMA` 被拒、普通角色加载库前后都不能抬高额度。每个正式版本提供对应的升级 SQL，按目标大版本预装二进制。以全新安装对照升级后的函数签名、默认值和属性。字典随用户表备份。0.x 允许调整 API，1.0 起既有签名只增不删。[迁移与目录核查](/zh/spec/archive/pg_zlib/compatibility/#migration)

| 维度 | 待执行的验收 |
| --- | --- |
| 平台 | 在 Pigsty 支持的 Linux 发行版 × x86_64／aarch64 上验证 PG 15、16、17、18、19，按发行版与 PG 实际支持组合登记。专稿点名 EL 8／9／10、Debian 12／13、Ubuntu 22.04／24.04。macOS 经 Homebrew tap，首先验证 arm64。Windows 在本轮范围之外。 |
| 资源与取消 | 留存输出和工作区分项的高水位、后端 RSS 增量与输入大小。分别测高放大、未知原长、多流、超窗、xz 高级别编码、工作内存恰足与低一档。记录实际样本大小和真实展开量。母稿“1 KB 展开到 1 GB”是放大场景的描述。用普通长任务测两会话取消和超时，在最慢目标机器上从信号发出或超时到期计至语句终止。 |
| 互通与性能 | 对固定种子的不可压缩字节、重复文本和短 JSON 各测默认值及边界，记录压缩比、冷热启动、单进程与并行扫描吞吐。SQL 与 CLI 互操作可通过客户端 `encode(data,'hex')`／`decode(hex,'hex')` 转存精确字节，避免带入文本 `COPY` 转义或二进制 `COPY` 行头。用同一输入、字典、选项、硬件与库构建比较旧扩展和直接调用的库。[主规格量化门槛](/zh/spec/archive/pg_zlib/#acceptance) |
| 成包体积 | 专稿提出动态模块小于 200 KB，五库静态构建约增加 0.87 MB，来源是专稿的 Ubuntu 24.04 x86_64 研究环境（zstd 1.5.7、LZ4 1.10.0、zlib 1.3.1、bzip2 1.0.8、xz 5.8.1）。本项目需对每种链接方式重新测量，注明是否 strip、是否带 P1 库。 |

## 候选接口与准入依据 {#candidates}

| 专稿或合集提出的接口 | 取舍与进入下一阶段的条件 |
| --- | --- |
| `compress_info(data)`、`compress_methods()` | 专稿希望报告原长、字典 ID、校验标志、运行库版本及链接方式。P0 保持 `detect`、`decompressed_size` 和六列的 `methods()` 契约。若另设诊断接口，字典 ID 应能完整表示无符号 32 位，区分未记录与 0。拼接帧也需有逐帧或全流定义。 |
| `zstd`／`unzstd`、`lz4`／`unlz4`、`xz`／`unxz`、`bunzip2` 等短名和 `method:level=…,long` | 保留需求来源，P0 只收显式 SQL 参数与既定兼容名。`long`、`checksum`、`extreme` 若进入以后版本，先给出帧互通、内存和确定性影响。P0 遇到规格串或 `workers` 选项报 `22023`。 |
| `zlib.zstd_train_dict(sample bytea, dict_size int DEFAULT 112640) RETURNS bytea` | P1 的训练聚合，取代专稿暂名 `zstd_dict`。调用如 `zlib.zstd_train_dict(sample, 112640 ORDER BY id)`，顺序键须能唯一排序。跳过 NULL 样本，全空组得 NULL，组内尺寸须一致。限制总样本数、总字节和训练工作区，测试同一有序样本能否重现，另取留出样本比较压缩比。训练状态不可任意合并。有界、可取消的单进程训练通过前，不登记可并行部分聚合。 |
| LZ4 外部字典、libdeflate gzip 引擎 | 先证明各平台有可用的稳定帧 API 和包，测与现有旧编码的字节差分、受限工作区和取消延迟。当前 zlib 与 raw deflate 的字典、zstd 使用已有字典均属 P0，无须等待训练功能。 |
| `zlib.compress_agg(chunk, method ORDER BY seq)` 与只读归档 | P2。按 SQL 聚合语法把排序键放在全部实参之后，固定组内方法与顺序。用于分块导出时约束最终字段大小。ZIP／tar 若列出条目，应限制条目数、累计展开量与单项大小，只返回行。 |
| pglz 及内核字典互通 | P2 先冻结四字节前缀、不可压缩值与跨版本测试向量。将来若 PostgreSQL 有可引用的字典接口，再按发布规范验证字典能否交换。当前没有 TOAST 存储兼容承诺。 |

专稿提出的编码生成列用法按主规格的易变性裁决处理。需要持久保存压缩结果时，在写入路径维护普通列。现有系统库和静态备选采用同一条 SQL 规则。[确定性与持久化](/zh/spec/archive/pg_zlib/#volatility) · [旧对象切换](/zh/spec/archive/pg_zlib/compatibility/#persisted-expressions)
