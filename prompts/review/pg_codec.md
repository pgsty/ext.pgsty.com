# pg_codec 独立深度审查

请在 `/Users/vonng/myext` 审查 `pg_codec`，亲自构建、运行 SQL、测量并交付中文审查报告。判断每一种表示能否按合同读回，严格与宽松模式的界线是否稳定，以及会影响已存编码或已发短码的差异。请对代码和需求作出自己的判断。历史 `ACCEPTANCE.md` 用来寻找接口承诺、旧结果和已知例外，报告中的本轮测试必须有本轮输出。

## 审查对象与环境

当前基线为 0.1.0，固定模式 `codec`，11 个公开名称与签名。专项合同是 `ext.pgsty.com/content/spec/pg_codec/design.zh.md`。逐项核对 `pg_codec/sql/pg_codec--0.1.0.sql`、`src/bytes.c`、`vendor/`、`test/catalog.expected`。同级文档仓库为 `ext.pgsty.com`。先读工作区与目标仓库的 `AGENTS.md`、共同合同 `ext.pgsty.com/content/spec/extension-design.zh.md`、目标仓库的 control、安装 SQL、`ACCEPTANCE.md`，以及 `ext.pgsty.com/content/docs/pg_codec/` 的中英文手册。由目录、SQL 和源码分别列出接口，再逐项对齐。发现版本变化时记录本次实际版本、差异和适用规格。

本地可用 M1（macOS arm64，亦可运行 Linux arm64 容器）与 `ssh m3`（原生 Linux x86_64）。记录两台机器实际硬件、系统、编译器、`pg_config`、服务端版本和镜像摘要。记录实现仓与规格仓的提交及工作树差异，标明实际编译内容。工作树有未提交实现时，在临时副本保留其内容，给需要克隆提交的矩阵驱动提供相同快照。所有建库、加载扩展及大版本升级使用本轮独占的临时集群、数据目录、套接字和端口。为测试保留兄弟仓库的相对布局，各主机使用自己的临时目录。把审查产生的改动限于临时副本与证据目录。

## 验证内容

1. **字节表示。** 将 `encode`、`decode`、`is_valid` 逐一交叉八种格式 `hex`、`base64`、`base64url`、`base32`、`base32hex`、`base58`、`component`、`form`。用公开向量、Python 标准库及本 PG 版本实际支持的 `pg_catalog.encode` 建独立基线。验证空值/空串、前导零、所有字节、分组方向、自定义分隔符、大小写、末组填充位、填充缺失或过多、Base58 三套预置与自定义字母表。固定 base64 的 55/56/57 字节 MIME 折行边界。对照宽松解码与用同组选项重编码后的逐字节规范形。区分坏串返回 false、解码错误和不适用的修饰项。
2. **整数、UUID、Sqids。** 覆盖 `int_encode/int_decode` 的 bigint 两端、越界、负号、补位和自定义进制。四种 UUID 格式分别查末位或首位补零、22/26 位固定宽度和 128 位边界，跨语言比较。对 `sqids_encode/sqids_decode` 固定官方实现或规范版本、默认 blocklist、字母表、最短长度及数字次序。检验非规范可解短码、NULL、空数组、维数、2^53 与 bigint 上界，区分 JS 参考实现和 SQL 的范围。对已经发出的 Hashids 链接给出真实的迁移结论。
3. **字符集与排序。** 覆盖 `percent_encode/percent_decode` 的 UTF-8 文本与 `encode/decode` 的原始字节，逐项检验空格、裸 `+`、斜线、`~`、`*`、`%00`、非 UTF-8 字节与目标字符集不可表示字符。用 `test/charsets.sh` 在 UTF8、LATIN1、SQL_ASCII 数据库实际执行，分别记录 `22021` 和 `22P05`。在业务列指定 `CREATE COLLATION codec_ci (provider=icu, locale='und-u-ks-level2', deterministic=false)` 创建的排序规则，证明列比较把 `AB`、`ab` 判等而严格 hex 只接受 `ab`。
4. **源码和存量。** 核查长度与溢出、`MaxAllocSize`、取消、长值、字母表重复、谓词的 SQLSTATE、内存释放。按 `test/legacy_sql.sh` 和验收账本逐一核对 pg_base58、base36、base62、url_encode、pg_hashids 的固定来源、支持域、目录类型及持久 OID。对旧 `url_decode('a%00b')` 同时记录服务端 `textsend` 与客户端显示；新文本入口应报 `22021`，新字节入口返回 `610062`。用真实值与依赖视图或表达式索引验证备份恢复和 PG 15→19 带数据升级。0.1.0 没有前一发布版本的扩展升级脚本。
5. **性能。** 从 `test/bench.sql` 的固定输入起步，独立测 hex、Base64、Base32hex、百分号编解码及 strict 校验。Base58 单独按输入长度递增测吞吐与耗时增长，另测小整数、UUID、Sqids 的每次调用延迟。对能等价表达的格式与本版 PG 原生函数作同一后端对照，客户端基准独立列出。记录批次数、输出长度、长值/TOAST、后端峰值 RSS 与慢端边界。此版未规定统一性能阈值。

## 正式验收与独立复核

先为本机建立一份本轮专用的输出目录。下文的 `run` 指这个绝对路径。

```sh
mkdir -p "$HOME/tmp/myext-review"
run=$(mktemp -d "$HOME/tmp/myext-review/pg_codec.XXXXXXXX")
```

1. 在临时检出的项目目录运行 `make check-meta`。按仓库对应平台的方式设置 `PG_CONFIG`，保存正式入口、子套件、退出码和原始日志。从干净检出运行 `CODEC_EVIDENCE="$run" make acceptance`。先把已校验的旧包及参考资料放到脚本读取的位置，记录 `test/acceptance.sh` / `test/pg_matrix.sh` 选择的阶段。用 `test/oracle.py` 与另外生成的固定输入交叉取值。保存最终端到端日志和旧包差分日志。
2. 目标为 PG 15–19。按仓库矩阵逐组合登记 EL 9/10、Debian 12/13、Ubuntu 22/24/26 两个架构的实际套件，并运行 M1 原生 Homebrew 路径。在 M3 原生执行 x86_64 的关键正确性及性能对照。表中分开写原生、模拟、仅平台回归、完整套件。依赖或旧包无法构建时，记录版本、命令与影响，继续其他独立检查。
3. 在每个 PG 大版本全新安装，从 `pg_extension` 成员及 `pg_proc` 核对模式、公开重载、返回值、形参、默认值、STRICT、易变性及并行标记，执行每个公开签名。检查文档示例能直接运行，验证 trusted 安装、独立业务角色 `USAGE` 与 `EXECUTE`、SQLSTATE、固定模式及持久依赖。在四扩展同装的私有库，从兄弟仓 `pg_codec` 对该库运行 `make collection-test`，保存限定调用结果。审阅 C 与 SQL 的边界、内存生命周期、长度计算、权限与错误恢复。在支持的私有构建上运行仓库已有的 ASan/UBSan 测试，记录检测器覆盖了哪些进程。
4. 使用固定版本的外部实现、公开向量、原生 SQL 或独立计算建立期望结果。对核心承诺至少做一项额外的可重复对照。列出输入种子、期望如何生成、比较规则与首个差异。核对 `META.json`、control、安装与升级文件、`NOTICE`、依赖许可证、`make dist` 产物和实际链接库。区分本地可构建、已验证的平台以及已有的公开发布或发行包。

## 交付

在 M1 的本轮目录中汇总两台主机的结果。交付 `REVIEW.md`、`coverage.tsv`、`bench.tsv`、实际执行脚本与原始日志。让另一位维护者从报告给出的提交、环境和命令可以重跑。

- `coverage.tsv` 每行对应一个公开签名或一条独立合同，包含规格锚点、输入和预期、测试入口、各平台实际结果、证据路径。另列平台与套件矩阵，逐项使用“通过、失败、未测、不适用”。给出未测原因和不适用依据。
- `bench.tsv` 包含场景、平台、输入字节或行数、基线与扩展 SQL、配置、重复次数、逐次耗时、中位数、吞吐或加速比、内存观测方式。保留原始计划和样本，说明计时包含的 SQL、I/O 与客户端开销。记录数字各自适用的工作负载。
- `REVIEW.md` 开头分别判断本地开发验收、发布就绪是通过、有条件通过还是阻塞，并写明依据。先从一个真实用户场景判断 API 的必要性、命名与默认行为。评估实现复杂度、可维护性和文档误用风险，结合证据给出取舍。每条发现都写明优先级（P0/P1/P2）、受影响用户、文件与行号、复核命令、期望与实际、修复建议及复验条件。逐项判断应改实现、规格、文档还是测试。最后给出功能覆盖数、关键性能结果、已验证的边界、剩余缺口和证据绝对路径。在聊天里也汇报结论、最重要的数据与未决项。
