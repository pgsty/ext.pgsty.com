# pg_compression 独立深度审查

请在 `/Users/vonng/myext` 审查 `pg_compression`，亲自构建、运行 SQL、测量并交付中文审查报告。判断四种帧能否与外部系统可靠互读、字典与资源契约是否成立，以及在真实数据上何时值得在库内压缩。请对代码和需求作出自己的判断。历史 `ACCEPTANCE.md` 用来寻找接口承诺、旧结果和已知例外，报告中的本轮测试必须有本轮输出。

## 审查对象与环境

当前基线为 0.1.0，固定模式 `compression`，7 个名称、8 个签名。专项合同是 `ext.pgsty.com/content/spec/pg_compression/design.zh.md`。重点核对 `pg_compression/sql/pg_compression--0.1.0.sql`、`src/`、`test/public_names.txt` 和 `test/catalog.expected`。同级文档仓库为 `ext.pgsty.com`。先读工作区与目标仓库的 `AGENTS.md`、共同合同 `ext.pgsty.com/content/spec/extension-design.zh.md`、目标仓库的 control、安装 SQL、`ACCEPTANCE.md`，以及 `ext.pgsty.com/content/docs/pg_compression/` 的中英文手册。由目录、SQL 和源码分别列出接口，再逐项对齐。发现版本变化时记录本次实际版本、差异和适用规格。

本地可用 M1（macOS arm64，亦可运行 Linux arm64 容器）与 `ssh m3`（原生 Linux x86_64）。记录两台机器实际硬件、系统、编译器、`pg_config`、服务端版本和镜像摘要。记录实现仓与规格仓的提交及工作树差异，标明实际编译内容。工作树有未提交实现时，在临时副本保留其内容，给需要克隆提交的矩阵驱动提供相同快照。所有建库、加载扩展及大版本升级使用本轮独占的临时集群、数据目录、套接字和端口。为测试保留兄弟仓库的相对布局，各主机使用自己的临时目录。把审查产生的改动限于临时副本与证据目录。

## 验证内容

1. **帧与公开接口。** 覆盖 `formats`、`compress`、`decompress`、`detect`、`is_valid`、`zstd_dict_id` 和两个 `zstd_train_dict` 重载。逐格式验 gzip、zlib、zstd、LZ4 frame，各测默认和边界级别、显式 NULL、空明文、零字节帧输入、长值与 TOAST。用 gzip 工具、独立 zlib 接口、zstd、lz4 对同一批固定内容双向互读。正确性逐字节比还原的明文，另记帧类型、校验和、产物大小和库版本。区分 gzip 与 zlib wrapper，标明 raw DEFLATE 的支持边界。
2. **识别和校验。** 对照仅检测头部与完整解码的结果。验证同类成员拼接、合法空帧、可跳过帧、截断、坏校验和、成员间/后的杂字节。逐项记录 `22P03`、`22023`、`0A000`、谓词 false 的条件，查询取消与资源超限应传播。在 `test/sql/dictionaries.sql` 已有成对样例上，独立核对结构完整但缺字典的帧，以及同一帧删去最后一个数据字节的结果。验证 zlib FDICT 与 LZ4 外部字典的限制。
3. **字典与聚合。** 实测标准字典、原始字节字典的支持边界、缺失及错误 ID、同 ID 不同内容、不同 TOAST 值交替及同一 prepared statement 的缓存复用。固定训练库版本、样本顺序、容量，测两次同序训练、倒序、NULL、空组、样本不足和组内变更容量。记录字典 ID、产物大小及双向互读，核对训练聚合的顺序与并行属性。
4. **资源、权限及持久化。** 按 `#reference` 分开观察 `compression.max_output_size` 的实际累计明文，以及 `compression.max_work_mem` 的每次调用或每个训练状态的保守预留。覆盖跨成员累计、到界和越界、库窗口上界、授权设置、异常后同一会话成功重试。使用 `test/interop.py`、`test/memory.py` 与现有资源回归。重放旧 gzip、zstd 的持久值和差分，说明旧原始字典、首帧长度、索引/生成列的迁移条件。在含压缩值、字典、持久视图的真实临时库检验 `pg_dump`/restore 和 PG 15→19 `pg_upgrade`。0.1.0 没有前一发布版本的扩展升级脚本。
5. **性能。** 用 `test/benchmark.py` 测相同 20,000 条短值，以同一数据的原始字节为分母，同时报告压缩比、写/读延迟、吞吐和后端峰值 RSS。再比较较大单帧、高熵/可压缩数据、zstd 有无字典、同字典复用与交替、训练开销。用 `test/corpus_bench.py` 重放账本固定的 PostgreSQL 提交语料，核对输入摘要；分别记录逐行和整份语料的产物与表大小。预热与重复采取相同条件，说明何时 CPU、TOAST 或读取放大改变结论。此版未规定统一加速倍数。

## 正式验收与独立复核

先为本机建立一份本轮专用的输出目录。下文的 `run` 指这个绝对路径。

```sh
mkdir -p "$HOME/tmp/myext-review"
run=$(mktemp -d "$HOME/tmp/myext-review/pg_compression.XXXXXXXX")
```

1. 在临时检出的项目目录运行 `make check-meta`。按仓库对应平台的方式设置 `PG_CONFIG`，保存正式入口、子套件、退出码和原始日志。运行 `PC_EVIDENCE="$run/results" PC_UPSTREAM="$run/upstream" make acceptance`（`run` 为本机新建的证据目录）。有固定语料的 Git 对象时同时传 `PC_CORPUS_GIT`，否则按账本取得并校验冻结语料后补跑。检查 `test/linked.py` 和 `otool -L` / `ldd`，登记 zlib、libzstd、liblz4 实际运行版本。
2. 目标为 PG 15–19。按仓库矩阵逐组合登记 EL 9/10、Debian 12/13、Ubuntu 22/24/26 两个架构的实际套件，并运行 M1 原生 Homebrew 路径。在 M3 原生执行 x86_64 的关键正确性及性能对照。表中分开写原生、模拟、仅平台回归、完整套件。依赖或旧包无法构建时，记录版本、命令与影响，继续其他独立检查。
3. 在每个 PG 大版本全新安装，从 `pg_extension` 成员及 `pg_proc` 核对模式、公开重载、返回值、形参、默认值、STRICT、易变性及并行标记，执行每个公开签名。检查文档示例能直接运行，验证 trusted 安装、独立业务角色 `USAGE` 与 `EXECUTE`、SQLSTATE、固定模式及持久依赖。在四扩展同装的私有库，从兄弟仓 `pg_codec` 对该库运行 `make collection-test`，保存限定调用结果。审阅 C 与 SQL 的边界、内存生命周期、长度计算、权限与错误恢复。在支持的私有构建上运行仓库已有的 ASan/UBSan 测试，记录检测器覆盖了哪些进程。
4. 使用固定版本的外部实现、公开向量、原生 SQL 或独立计算建立期望结果。对核心承诺至少做一项额外的可重复对照。列出输入种子、期望如何生成、比较规则与首个差异。核对 `META.json`、control、安装与升级文件、`NOTICE`、依赖许可证、`make dist` 产物和实际链接库。区分本地可构建、已验证的平台以及已有的公开发布或发行包。

## 交付

在 M1 的本轮目录中汇总两台主机的结果。交付 `REVIEW.md`、`coverage.tsv`、`bench.tsv`、实际执行脚本与原始日志。让另一位维护者从报告给出的提交、环境和命令可以重跑。

- `coverage.tsv` 每行对应一个公开签名或一条独立合同，包含规格锚点、输入和预期、测试入口、各平台实际结果、证据路径。另列平台与套件矩阵，逐项使用“通过、失败、未测、不适用”。给出未测原因和不适用依据。
- `bench.tsv` 包含场景、平台、输入字节或行数、基线与扩展 SQL、配置、重复次数、逐次耗时、中位数、吞吐或加速比、内存观测方式。保留原始计划和样本，说明计时包含的 SQL、I/O 与客户端开销。记录数字各自适用的工作负载。
- `REVIEW.md` 开头分别判断本地开发验收、发布就绪是通过、有条件通过还是阻塞，并写明依据。先从一个真实用户场景判断 API 的必要性、命名与默认行为。评估实现复杂度、可维护性和文档误用风险，结合证据给出取舍。每条发现都写明优先级（P0/P1/P2）、受影响用户、文件与行号、复核命令、期望与实际、修复建议及复验条件。逐项判断应改实现、规格、文档还是测试。最后给出功能覆盖数、关键性能结果、已验证的边界、剩余缺口和证据绝对路径。在聊天里也汇报结论、最重要的数据与未决项。
