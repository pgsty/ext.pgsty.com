# pg_hash 独立深度审查

请在 `/Users/vonng/myext` 审查 `pg_hash`，亲自构建、运行 SQL、测量并交付中文审查报告。判断已落盘的位型能否稳定重算、平台和版本之间是否一致，以及各类输入规模下的 CPU 与内存成本。请对代码和需求作出自己的判断。历史 `ACCEPTANCE.md` 用来寻找接口承诺、旧结果和已知例外，报告中的本轮测试必须有本轮输出。

## 审查对象与环境

当前基线为 0.1.0，固定模式 `hash`，25 个名称、57 个签名，CRC 目录含 112 个模型。专项合同是 `ext.pgsty.com/content/spec/pg_hash/design.zh.md`。展开 `pg_hash/sql/pg_hash--0.1.0.sql` 的 text/bytea、种子及历史签名，核对 `vendor/`、`test/sources.lock` 与 `test/migration.tsv`。同级文档仓库为 `ext.pgsty.com`。先读工作区与目标仓库的 `AGENTS.md`、共同合同 `ext.pgsty.com/content/spec/extension-design.zh.md`、目标仓库的 control、安装 SQL、`ACCEPTANCE.md`，以及 `ext.pgsty.com/content/docs/pg_hash/` 的中英文手册。由目录、SQL 和源码分别列出接口，再逐项对齐。发现版本变化时记录本次实际版本、差异和适用规格。

本地可用 M1（macOS arm64，亦可运行 Linux arm64 容器）与 `ssh m3`（原生 Linux x86_64）。记录两台机器实际硬件、系统、编译器、`pg_config`、服务端版本和镜像摘要。记录实现仓与规格仓的提交及工作树差异，标明实际编译内容。工作树有未提交实现时，在临时副本保留其内容，给需要克隆提交的矩阵驱动提供相同快照。所有建库、加载扩展及大版本升级使用本轮独占的临时集群、数据目录、套接字和端口。为测试保留兄弟仓库的相对布局，各主机使用自己的临时目录。把审查产生的改动限于临时副本与证据目录。

## 验证内容

1. **指纹与位序。** 对 xxHash/XXH3、Murmur2/3、FNV-1/1a、FarmHash Fingerprint64、SipHash-2-4、Adler-32、SHA-1、HMAC 和 jump consistent hash 分别使用固定的公开向量或独立实现。覆盖空、NULL、全部单字节、算法块宽前后、长值和 TOAST。核对 32 位零扩展、64 位有符号显示、XXH3-128 高字后跟低字且各自大端、Murmur x64-128 两个字的小端布局。用 `int8send` 或原始 `bytea` 留存期望与实际十六进制。检查 32 位种子的合法域、64 位全位型、缺省值/显式 NULL、SipHash 恰好 16 字节密钥，以及错误 SQLSTATE。
2. **CRC、摘要与路由。** 依 `tools/gen_crc.py` 和锁定的 RevEng 原件独立生成 112 行目录，核对标准名、别名、宽度、反射、初值和输出。对每种模型计算 `123456789` 的 `check_value`，再用独立工具对其他二进制输入验证。逐 PG 大版本比对可用的内核 CRC。对 SHA-1/HMAC 固定标准向量与 PostgreSQL provider，验证支持算法、空/长密钥、不可用 provider 的错误传播。验证 `hash.jump_consistent` 的桶号范围、相邻桶数的迁移和边界，用固定 key 集与参考实现精确比对。
3. **历史存量。** 用固定的 hashlib 和 pg_xxhash 旧实现，与 `#migration` 的 19 和 10 条 SQL **逐条**同库比较。覆盖返回类型、符号扩展、128 位布局、int8 高低字、缺省/显式 NULL 与 IV、坏算法的错误和数据库编码。用旧实现先生成物理存储值与依赖视图，再由新接口重算。核对 UTF8/LATIN1 中 text 的数据库字节与显式定编码 bytea 的跨库稳定性。把输出值可迁移和仍依赖旧扩展 OID 的对象分别列全。
4. **持久性与架构。** 用 `test/reference_vectors.py`、`test/hashlib_regression.py`、`test/provider.sh`、`test/cross_arch.sh` 定位并核查对照来源。比较 M1、M3 的逐值输出摘要，有差异定位到具体算法、输入及编译路径。登记 SIMD 路径与字节序。大端历史值按实测架构单列。检查持久列/索引/视图的 `pg_dump`/restore 和 PG 15→19 带数据 `pg_upgrade`，0.1.0 没有前一发布版本的扩展升级脚本。核对原始许可证、冻结源码摘要、生成表可重建性及 provider 资源释放。
5. **性能。** 以 `test/bench.py` 的输入规模与会话设置核查短输入每次调用成本、中长输入 MiB/s、长 `bytea` 与 TOAST 的影响。挑代表性的 xxHash、CRC、Murmur、SHA/HMAC 分别对比等价原生或固定上游，在两台原生主机各做重复测量。区分 SQL 调用、解 TOAST、provider 初始化和算法本身的成本。模拟 x86 的历史数据单列。此版未规定统一吞吐或倍率门槛。

## 正式验收与独立复核

先为本机建立一份本轮专用的输出目录。下文的 `run` 指这个绝对路径。

```sh
mkdir -p "$HOME/tmp/myext-review"
run=$(mktemp -d "$HOME/tmp/myext-review/pg_hash.XXXXXXXX")
```

1. 在临时检出的项目目录运行 `make check-meta`。按仓库对应平台的方式设置 `PG_CONFIG`，保存正式入口、子套件、退出码和原始日志。运行 `HASH_EVIDENCE="$run" HASH_SOURCES="$run/sources" HASH_RESULTS="$run/results" make acceptance`。核对 `test/fetch_sources.sh` 的固定输入和 `test/pg_matrix.sh` 的有效镜像。保留 `members.tsv`、`values.tsv`、`reference.tsv` 和逐条迁移差分，记录实际走到的 SIMD / provider 分支。
2. 目标为 PG 15–19。按仓库矩阵逐组合登记 EL 9/10、Debian 12/13、Ubuntu 22/24/26 两个架构的实际套件，并运行 M1 原生 Homebrew 路径。在 M3 原生执行 x86_64 的关键正确性及性能对照。表中分开写原生、模拟、仅平台回归、完整套件。依赖或旧包无法构建时，记录版本、命令与影响，继续其他独立检查。
3. 在每个 PG 大版本全新安装，从 `pg_extension` 成员及 `pg_proc` 核对模式、公开重载、返回值、形参、默认值、STRICT、易变性及并行标记，执行每个公开签名。检查文档示例能直接运行，验证 trusted 安装、独立业务角色 `USAGE` 与 `EXECUTE`、SQLSTATE、固定模式及持久依赖。在四扩展同装的私有库，从兄弟仓 `pg_codec` 对该库运行 `make collection-test`，保存限定调用结果。审阅 C 与 SQL 的边界、内存生命周期、长度计算、权限与错误恢复。在支持的私有构建上运行仓库已有的 ASan/UBSan 测试，记录检测器覆盖了哪些进程。
4. 使用固定版本的外部实现、公开向量、原生 SQL 或独立计算建立期望结果。对核心承诺至少做一项额外的可重复对照。列出输入种子、期望如何生成、比较规则与首个差异。核对 `META.json`、control、安装与升级文件、`NOTICE`、依赖许可证、`make dist` 产物和实际链接库。区分本地可构建、已验证的平台以及已有的公开发布或发行包。

## 交付

在 M1 的本轮目录中汇总两台主机的结果。交付 `REVIEW.md`、`coverage.tsv`、`bench.tsv`、实际执行脚本与原始日志。让另一位维护者从报告给出的提交、环境和命令可以重跑。

- `coverage.tsv` 每行对应一个公开签名或一条独立合同，包含规格锚点、输入和预期、测试入口、各平台实际结果、证据路径。另列平台与套件矩阵，逐项使用“通过、失败、未测、不适用”。给出未测原因和不适用依据。
- `bench.tsv` 包含场景、平台、输入字节或行数、基线与扩展 SQL、配置、重复次数、逐次耗时、中位数、吞吐或加速比、内存观测方式。保留原始计划和样本，说明计时包含的 SQL、I/O 与客户端开销。记录数字各自适用的工作负载。
- `REVIEW.md` 开头分别判断本地开发验收、发布就绪是通过、有条件通过还是阻塞，并写明依据。先从一个真实用户场景判断 API 的必要性、命名与默认行为。评估实现复杂度、可维护性和文档误用风险，结合证据给出取舍。每条发现都写明优先级（P0/P1/P2）、受影响用户、文件与行号、复核命令、期望与实际、修复建议及复验条件。逐项判断应改实现、规格、文档还是测试。最后给出功能覆盖数、关键性能结果、已验证的边界、剩余缺口和证据绝对路径。在聊天里也汇报结论、最重要的数据与未决项。
