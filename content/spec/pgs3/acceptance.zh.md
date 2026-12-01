---
title: "发布验收记录"
description: "按 PostgreSQL 版本、客户端和工作负载列出验收结果、证据及尚存限制。"
weight: 60
icon: fa-solid fa-clipboard-check
source_link: "https://github.com/pgsty/pgs3/blob/v0.1.2/docs/acceptance.md"
---

适用版本：pgs3 0.1.2。[查看 v0.1.2 标签中的原文](https://github.com/pgsty/pgs3/blob/v0.1.2/docs/acceptance.md)。文中的运行清单路径用于定位原始验收记录。发布标签收录了复核后的汇总，原始运行产物另行保存。

本记录用于评定 17 项编号验收要求。端到端要求必须提供完整链路上的实测证据。每次测量都应在 `artifacts/acceptance/<run-id>/` 中记录 Git 提交或工作区内容摘要、原始命令、客户端和服务端版本、原始输出及退出状态。本文收录经审阅的汇总，原始产物随发布记录另存。

状态有 `PASS`、`FAIL`、`BLOCKED`、`NOT RUN`。`PASS` 只证明清单所标识的代码树在规定规模上通过了测试；后续源码有变动时须重新验证。

## PostgreSQL 19 与 pgrx 0.20.1（2026-11-26） {#postgresql-19-and-pgrx-0201-2026-11-26}

0.1.2 在 PostgreSQL 17、18、19 上增加升级检查。`make upgrade-test-matrix` 将已有数据的 0.1.1 库升至 0.1.2，验证 PostgreSQL 可以从 0.1.0 串联执行两份升级脚本，再与全新安装的 0.1.2 比较目录和 SQL 行为。

PG19 兼容性测试在 Linux arm64 上进行，PostgreSQL 17.12、18.7、19.0 均通过软件包 SQL、HTTP 及客户端测试，并执行了 `0.1.0` → `0.1.1` 的扩展升级。PG19 覆盖 20 轮、每轮 50 路并发条件写，与全新安装的目录对照，以及 AWS CLI 分段上传、rclone、boto3、DuckDB 和真实 s3fs 挂载。见 SQL（`artifacts/acceptance/20261126T093539Z-sql-semantic-pg19-25171/manifest.json`）、升级（`artifacts/acceptance/20261126T093559Z-extension-upgrade-pg19-26477/manifest.json`）和客户端（`artifacts/acceptance/20261126T093442Z-clients-pg19-20771/manifest.json`）清单。PG19 还通过选定的全部 195 个 Ceph S3 用例，配置重载后工作进程遇到语句超时也能恢复。见 Ceph（`artifacts/acceptance/20261126T094417Z-ceph-s3-tests-pg19-20126/manifest.json`）与重载（`artifacts/acceptance/20261126T094048Z-reliability-reload-pg19-55050/manifest.json`）清单。

## 发布验收矩阵（2026-08-31） {#release-matrix-2026-08-31}

| # | 验收项 | 复测入口 | 当前状态 | 实测证据 |
| ---: | --- | --- | --- | --- |
| 1 | AWS CLI（`s3` 和 `s3api`）、rclone sync/check、boto3、通过 s3fs-fuse 运行 vim/grep/find，以及 DuckDB httpfs | `make client-test PG_MAJOR=17` | PASS | `clients-pg17-72577`（`artifacts/acceptance/20260831T064443Z-clients-pg17-72577/manifest.json`）中的所有客户端步骤均通过，包括读取两页 ListParts 和实际 FUSE 挂载。PG18 完整矩阵也通过，见 `clients-pg18-71442`（`artifacts/acceptance/20260831T064421Z-clients-pg18-71442/manifest.json`）。 |
| 2 | 用 AWS CLI 分段上传 100 MiB，核对 S3 multipart ETag 并用 rclone 校验 | `make client-test PG_MAJOR=17` | PASS | 13 段对象的 ETag 为 `cae9a4ed1e7ce2b3cd57e4d4e52555de-13`；上传与下载内容的 SHA-256 一致，`cmp` 校验一致。同一客户端清单中，rclone 报告一个文件匹配、零差异。 |
| 3 | 至少 150 个 Ceph s3-tests 用例，逐项记录通过、失败和跳过原因，范围内核心用例均须通过 | `make ceph-test PG_MAJOR=17` | PASS | 上游固定在提交 `5522d1c`。209 项候选中，按源码逐项审查排除 14 项，其余 195 项全部执行且通过，失败、错误、跳过、未运行均为零，见 `ceph-s3-tests-pg17-74469`（`artifacts/acceptance/20260831T064550Z-ceph-s3-tests-pg17-74469/manifest.json`）。 |
| 4 | 分别对 `If-None-Match: *` 和 `If-Match` 进行 20 轮、每轮 50 路并发，每轮恰好一次成功 | `make sql-test PG_MAJOR=17` | PASS | 最终镜像的 PG17、PG18 SQL 测试均通过，所有规定轮次都恰好一次成功，见 `PG17`（`artifacts/acceptance/20260831T065107Z-sql-semantic-pg17-83057/manifest.json`）和 `PG18`（`artifacts/acceptance/20260831T065126Z-sql-semantic-pg18-83550/manifest.json`）。 |
| 5 | 小对象和大对象分别重复上传相同内容 100 次，各自去重为一个 blob；删除并执行 GC 后，blob 和 chunk 均归零 | `make sql-test PG_MAJOR=17` | PASS | 同一组 PG17、PG18 SQL 清单覆盖每种表示的 100 次上传、复制和分叉引用计数、删除以及 GC 归零。 |
| 6 | 上传过程中 SIGKILL，恢复后已提交对象完好、部分对象不可见，GC 可清理暂存内容 | `make crash-test PG_MAJOR=17` | PASS | `reliability-all-pg17-80047`（`artifacts/acceptance/20260831T065006Z-reliability-all-pg17-80047/manifest.json`）核验了已提交内容的 SHA、部分对象不可见、暂存记录可恢复、GC 后行数精确还原以及对象可读。最终脱敏审计覆盖全部 107 个证据文件。 |
| 7 | 一秒内分叉 100,000 个对象，后续可独立修改，载荷零复制 | `make scale-test PG_MAJOR=17` | FAIL | 共享数据与引用计数对账、返回结果结构及后续独立写入均通过，最终镜像的分叉耗时为 1944.071 ms。见 `scale-pg17-90791`（`artifacts/acceptance/20260831T065441Z-scale-pg17-90791/manifest.json`）。 |
| 8 | 验证双租户在 LIST、HEAD、对象及预签名请求上的隔离，以及对错误签名、过期和请求体篡改的拒绝 | `make http-smoke PG_MAJOR=17` | PASS | 当前标准库和客户端测试覆盖请求头及预签名认证，验证跨租户 LIST/HEAD/GET/预签名均不可见，并正确拒绝错误签名、过期和被改动的请求体。固定 Ceph 矩阵补充验证了认证失败和跨租户 Copy。 |
| 9 | 遇到异常请求头、XML、请求体或分帧时，工作进程存活，PostgreSQL 不重启 | `make robustness-test PG_MAJOR=17 && make fuzz-test PG_MAJOR=17` | PASS | 七个固定样本在 `robustness-83397`（`artifacts/acceptance/20260831T065124Z-http-robustness-pg17-83397/manifest.json`）中全部通过。24 个确定性模糊测试样本运行后，postmaster、工作进程和容器身份均不变，签名探针仍成功，见 `fuzz-84795`（`artifacts/acceptance/20260831T065154Z-fuzz-malformed-pg17-84795/manifest.json`）。 |
| 10 | 热备提供 GET/LIST，对写入迅速返回明确的 S3 错误 | `make standby-test PG_MAJOR=17` | PASS | 可靠性测试验证了 GET 内容的 SHA、ListObjectsV2、HTTP 503/S3 `ServiceUnavailable` 与 `bytes_sent=0`，确认部分对象不可见且相关进程仍在运行。 |
| 11 | PostgreSQL 五秒内关停，SIGHUP 后新 GUC 生效 | `make lifecycle-test PG_MAJOR=17` | PASS | 目标库在 276 ms 内停止。重载后工作进程数量收敛、监听地址迁移、新端点 GET 成功；重载的 250 ms 超时使请求在 0.261 秒返回 `SlowDown`。 |
| 12 | ≤64 KiB 的 GET：p50 低于 0.5 ms，总吞吐至少每秒 30,000 次 | `make benchmark-test PG_MAJOR=17` | FAIL | 最终采用默认 4 MiB 分块测完整条曲线，最差 p50 为 3.341708 ms，小对象 GET 最低为每秒 3989.933 次。见 `benchmark-91774`（`artifacts/acceptance/20260831T065555Z-http-benchmark-acceptance-pg17-91774/manifest.json`）。 |
| 13 | ≤64 KiB 的 PUT：总吞吐至少每秒 5,000 次 | `make benchmark-test PG_MAJOR=17` | FAIL | 小对象 PUT 最低为每秒 1555.986 次，请求和完整性错误均为零。 |
| 14 | 8 MiB PUT：单个工作进程至少 150 MiB/s | `make benchmark-test PG_MAJOR=17` | PASS | 以默认 4 MiB 暂存块运行，单客户端一次只发一个请求，测得 167.894 MiB/s，p50 为 47.399667 ms。测试始终使用同一长连接，未逐请求记录工作进程 PID。 |
| 15 | 列出 1,000 项低于 5 ms；在百万键桶中按分隔符列出 1,000 个子前缀低于 10 ms | `make scale-test PG_MAJOR=17` | PASS | 最终镜像上普通 LIST 为 2.358 ms、访问 1,020 个共享块；带分隔符 LIST 为 9.487 ms、访问 5,139 个共享块。返回结果结构和 WAL 零写入均通过。 |
| 16 | 一秒内分叉 100,000 个对象 | `make scale-test PG_MAJOR=17` | FAIL | 最终镜像测得 1944.071 ms，正确性通过。相同最终源码在较早镜像上曾为 865.495 ms，反映出主机及 I/O 波动很大，最终验收仍未达标。 |
| 17 | 与同机 MinIO 对照 4 KiB 至 64 MiB 的 PUT/GET 曲线 | `make benchmark-test PG_MAJOR=17` | PASS | 两套系统均测完 11 种大小，保存完整原始样本，核对 GET 内容，错误为零。见 [性能测试结果](/zh/spec/pgs3/perf/) 和 `summary.json`（`artifacts/acceptance/20260831T065555Z-http-benchmark-acceptance-pg17-91774/benchmark/summary.json`）。 |

`make reliability-test PG_MAJOR=17` 运行崩溃、快速关停、重载与备库测试；`make lifecycle-test` 只运行快速关停和重载，也可用表中的独立目标运行单一场景。每次运行时测试均先执行离线可靠性检查。规模、健壮性、模糊及基准各有 Make 目标，产物按运行标识隔离保存。功能覆盖通过仍不能抵销性能未达标，发布矩阵尚有未通过项。

## 编号之外的发布要求 {#non-numbered-release-gates}

除编号矩阵外，硬性约束与交付要求还包括以下各项。

- 经审阅的 PG17 软件包镜像 `sha256:270f9b60c903bac41b8587d5e912525cc87aa8381e3c52ca5bcc1206d7da4eda` 和 PG18 镜像 `sha256:0bc9f5a9846b3c460ef5bdf15424701d9edf942badaec6ec00ad325b1ad6f636` 可安装并通过 SQL 与 HTTP 验收；PG16 尽力支持。
- 使用冻结样本的真实 `0.1.0 -> 0.1.1` 升级和直接安装 0.1.1 在 `PG17`（`artifacts/acceptance/20260831T063728Z-extension-upgrade-pg17-65725/manifest.json`）、`PG18`（`artifacts/acceptance/20260831T063921Z-extension-upgrade-pg18-67508/manifest.json`）上均通过，包括多种数据形态、RLS、引用计数和目录对照。
- 一条命令可运行全部必需测试，缺少工具或结果应返回失败。
- pgrx 软件包应包含 control 文件、生成的安装 SQL 与共享库。文档和升级迁移策略另随仓库或发布归档提供。
- `cargo fmt`、各功能组合的 `cargo check`、clippy 和 Rust 单元测试均通过。
- 任何测试都不能把客户端提供的校验和当作按内容地址查找的键。
- 客户端错误、指标标签和普通日志中不得出现原始密钥、签名、SQL 文本及跨租户标识。

## 证据的覆盖范围与时效 {#evidence-scope-and-freshness}

PG17 标准库 HTTP 探针针对实际装包后的服务，覆盖完整哈希请求头认证、`UNSIGNED-PAYLOAD` 预签名、`STREAMING-AWS4-HMAC-SHA256-PAYLOAD`、`STREAMING-UNSIGNED-PAYLOAD-TRAILER`、校验和或签名被修改，以及租户间不可见性。PG17 和 PG18 的客户端清单还分别实测 AWS CLI、rclone、boto3、ListParts 分页、s3fs 和 DuckDB。

较早的 `clients-pg17-20260831`（`artifacts/acceptance/clients-pg17-20260831/manifest.json`）因 Docker Hub 获取令牌超时而停止，未执行客户端。随后 `004926Z` 运行发现一次真实的分段上传 `SIGSEGV`。这些记录保留为缺陷历史。最新证据取 PG17 `064443Z` 与 PG18 `064421Z` 矩阵，100 MiB 用例及其余所有客户端均已通过，postmaster 全程未重启。

Ceph 的 14 项排除逐项确定：2 项 Ceph 专有无序列表、2 项依赖 ACL 的所有者列表、4 项非 AWS 的 PUT 条件变体、1 项与跨租户不披露策略冲突的 403 断言、1 项 us-east-1 测试数据不符，以及 4 项重复完成或重复段号用例。源码位置和逐项理由记录在 `suite-manifest.json`（`artifacts/acceptance/20260831T064550Z-ceph-s3-tests-pg17-74469/ceph/suite-manifest.json`）中。已选用例没有因失败、报错或跳过而改列排除项。

已验证 multipart 发布 SHA256 `COMPOSITE` 校验和。按 D024，为兼容必需客户端，也接受自动选择非 SHA 算法，并验证实际传入的逐段校验和；最终的非 SHA 组合校验和值尚不验证或存储。

每份清单均记明工作区 SHA-256 与镜像标识。2026-08-31 的扩展源码包含 D025 至 D029、长连接、经确认的分阶段 PUT、默认 4 MiB 分块、真实升级路径、GET/ListParts、动态停止及模糊测试后的健壮性改进，已打入 PG17 镜像 `270f9b60...` 及 PG18 镜像 `0bc9f5a9...`。上述 SQL、客户端、升级、Ceph、可靠性、健壮性、模糊、规模及基准测试均针对这些镜像。最终清单共享工作区摘要 `780ea7bb4c2a852c60bec9b22e637ec051ddd43ed0fa21015d0107b166fd09b9`。后来只改文档及清理测试脚本，未改变记录中的扩展二进制。

最终调优基准和 PG18 客户端矩阵使用同一份源码。曾试验序列 `CACHE 1024`，选定 Ceph 版本排序用例有一项失败（194/195），见 `ceph-53755`（`artifacts/acceptance/20260831T063034Z-ceph-s3-tests-pg17-53755/manifest.json`）。最终结构保留序列 `CACHE 1`，最终镜像的 Ceph 结果回到 195/195。早期测试工具及环境故障作为历史保留。

## 可执行的可靠性验收 {#executable-reliability-gates}

*本节来自[运维指南](https://github.com/pgsty/pgs3/blob/v0.1.2/docs/operations.md)。*

发布验收总入口如下。

```sh
make acceptance
```

`scripts/acceptance-all.sh` 在 PostgreSQL 17、18、19 上检查 Rust 构建、软件包、SQL、升级和客户端，在 PG17 上运行 Ceph、可靠性、健壮性、模糊、规模和性能测试。各个独立套件运行结束后汇总结果。

主机构建需要 Rust 1.99.1 或以上、`cargo-pgrx 0.20.1` 及每个目标大版本的服务端开发文件。Makefile 会在 Debian、PGDG RPM 和 Homebrew 布局中查找 `PG_CONFIG_17`、`PG_CONFIG_18` 和 `PG_CONFIG_19`。自定义安装可以将对应变量设为 `pg_config` 的完整路径。

s3fs 用例需要真实 FUSE 挂载。测试程序会在 Docker 引擎上的客户端容器内检查 `/dev/fuse`。若引擎无法传入设备，`PGS3_ALLOW_PRIVILEGED_FUSE=1` 可允许在一次性特权容器内创建该设备。

可靠性测试会破坏测试集群，只能使用一次性环境。程序为 Docker 网络、容器、命名卷加上运行标识，删除前再次核对标签，并设置 EXIT/INT/TERM 清理处理器。清理只针对本次资源，不执行全局 Docker prune。先运行离线检查。

```sh
make reliability-static PG_MAJOR=17
```

这条命令通过，表明 Bash/Python 语法、离线单测、清理保护和证据清单生成正常。实际 PostgreSQL 行为要靠运行时验收。默认重新构建当前工作区；只有指定镜像已经从待评估的同一工作区构建时，才可使用 `PGS3_SKIP_BUILD=1`。

```sh
make crash-test PG_MAJOR=17
make fast-stop-test PG_MAJOR=17
make reload-test PG_MAJOR=17
make standby-test PG_MAJOR=17
# 两种生命周期场景
make lifecycle-test PG_MAJOR=17
# 四项测试分别使用新建的临时集群
make reliability-test PG_MAJOR=17
# 复用与当前工作区一致的镜像，省去重新构建
make crash-test PG_MAJOR=18 PGS3_SKIP_BUILD=1
```

静态、崩溃、快速关停、重载和生命周期目标接受 `PG_MAJOR=17`、`PG_MAJOR=18` 和 `PG_MAJOR=19`。物理备库是固定的 PG17 验收项，因此 `standby-test` 和涵盖全部场景的 `reliability-test` 要求 `PG_MAJOR=17`。Make 目标会把 `PG_MAJOR` 与 `PGS3_SKIP_BUILD` 传给测试程序。指定复用的镜像不可用时标为 BLOCKED。

每次调用都会写出脱敏的 `artifacts/acceptance/<run-id>/manifest.json`，内含工作区摘要、命令、退出状态和逐步日志。运行前检查失败应非零退出，记录为 BLOCKED 或 FAIL。默认每次生成测试密钥，仅通过环境变量名传递，且提前向脱敏器登记，绝不打印授权头或签名。收集容器日志及清理结果后再扫描原始字节；证据目录中只要残留任一测试凭证即判 FAIL。

### 崩溃恢复与 GC 验收 {#crash-and-gc-gate}

用例先提交一个按块存储的对象并验证 SHA-256，随后缓慢上传另一个 64 MiB 的 PutObject。至少两个 1 MiB 上传块持久化后，在一次性容器内强制结束 PID 1 的 postmaster。崩溃恢复必须满足以下全部条件。

- 已提交对象的字节数和 SHA-256 保持不变。
- 通过 GET 和 ListObjectsV2 都看不到未上传完整的键。
- 恰好留下一条待完成上传及其块，等待 GC。
- 有界的暂存及 blob GC 执行后，`upload`、`upload_chunk`、`upload_part`、`blob`、`chunk` 和 `blob_extent` 的行数都恢复到崩溃前的值。
- GC 后已提交对象的内容仍逐字节一致。

生产环境的待完成上传保留期为 24 小时，租期五分钟，工作进程每分钟轮询。验收先确认崩溃留下的行确实处于 pending，再只对该行将 `updated_at` 回拨 25 小时、将 `lease_expires_at` 移到过去，调用有权限限制的语义 GC 函数，然后核对各表精确行数。这是在测试里人为满足两个独立的回收条件；不能据此认为真实保留期已经过去，也不应为加快测试而缩短生产保留期或租约安全余量。

### 快速关停与 SIGHUP 验收 {#fast-shutdown-and-sighup-gates}

保持一条分块 PutObject 正在传输，在一次性容器内通过 `docker exec` 执行下列命令。从宿主机计时直到目标容器退出，要求少于 5,000 ms、容器和 postmaster 均以零退出、新增一条快速关停请求日志和一条干净关停日志，且客户端被中断。

```sh
pg_ctl stop -D /var/lib/postgresql/data -m fast -t 5
```

容器的 PID 1 postmaster 退出后，Docker 会销毁其 PID 命名空间。Docker Engine 29.4.1 可能因此终止仍在等待的 `docker exec`，即使 PostgreSQL 已正常快速关闭也会返回 137。只有容器状态为 `exited|0|false`、耗时达标且两条新日志齐全时，测试才接受这种退出状态；0 也有效。外层保护使用 SIGTERM，自己的七秒超时明确返回 124，一律判为失败。

重载测试将工作进程从四个减至两个，更换地址和端口，并将 [`pgs3.statement_timeout_ms`](/zh/docs/pgs3/reference/configuration/#settings) 从 5,000 ms 调至 250 ms。要求多出的两个 PID 消失，所有期望运行的进程报告新监听地址，旧监听在容器网络命名空间内消失，新端口的签名 GET 成功。不能只测宿主机 TCP 握手，Docker 的发布端口可能先接受连接、再因容器监听消失而重置。然后对桶表持有 `ACCESS EXCLUSIVE`，新签名 LIST 必须在两秒内返回 S3 `SlowDown` / HTTP 503，借此确认运行时超时确实生效。仅查看 `pg_settings` 会漏掉问题。持锁会话有 30 秒安全上限，在请求断言结束后才显式取消，避免证据记录耗时让锁在探针到达前消失。

早期重载测试发现两个问题：请求服务仍使用旧的数据库超时，`pg_settings` 虽然已更新，与锁冲突的 LIST 却不受影响。经认可的 PG17 全场景记录中，请求在 0.258 秒后返回 HTTP 503/S3 `SlowDown`，同时证实工作池及监听收敛、新端点 GET 有效。证据见 `reliability-all-pg17-78975`（`artifacts/acceptance/20260831T040332Z-reliability-all-pg17-78975/manifest.json`）。必须保留持锁断言，以便将来一旦退化便判为产品失败。

### PostgreSQL 17 热备验收 {#postgresql-17-hot-standby-gate}

在隔离的 Docker 网络中用 `pg_basebackup -R` 建立物理备库。主库使用专用复制角色和仅对一次性网络临时生效的 trust 规则。验收要求 WAL 持续流复制、`pg_is_in_recovery()` 为真，备库有一个预加载启动进程和两个动态注册的 HTTP 子进程，GET 的 SHA 准确、ListObjectsV2 成功。尝试 PutObject 时应收到 HTTP 503/S3 `ServiceUnavailable` 并明确提示备库只读，被拒绝的键始终不可见，所有工作进程及 postmaster 均存活。该项固定使用 PG17，PG18 的单独打包验证不能替代 PG17 复制结果。

## 证据快照（2026-08-31） {#evidence-checkpoint-2026-08-31}

*本节来自[已知限制](https://github.com/pgsty/pgs3/blob/v0.1.2/docs/known-limitations.md)。*

固定性能指标仍有未通过项，当时尚未达到完整发布标准。以下软件包行为已有经复核的实测记录。

- 动态 `pgs3.start()` 能在当前数据库启动 HTTP/GC 工作池并处理实际流量。
- 请求头及预签名 SigV4、完整哈希和未签名载荷、`STREAMING-AWS4-HMAC-SHA256-PAYLOAD` 及 `STREAMING-UNSIGNED-PAYLOAD-TRAILER` 均通过验证，包括拒绝被篡改的数据。
- 两个非超级用户租户不能越过 RLS 边界 LIST、HEAD、GET 或使用预签名 URL。
- 完整 PG17 客户端矩阵通过 AWS CLI `s3api` 和 `s3`、rclone、boto3、DuckDB httpfs，以及显式启用的真实特权 s3fs FUSE 挂载，并在挂载上运行 vim/grep/find。
- AWS CLI 将 100 MiB 对象分 13 段上传成功，S3 ETag 准确，下载 SHA-256 一致，rclone 校验通过。
- 固定的 209 项 Ceph 候选中，按源码逐项核对排除 14 项，所选 195/195 项全部通过，无失败、错误或跳过。
- 已通过强制终止后的恢复与暂存 GC、快速关停、实际 SIGHUP 下工作进程/监听/超时收敛、PG17 热备的 GET/LIST 与提前拒绝写请求，以及固定的七项异常请求存活测试。
- 最终 PG17 和 PG18 软件包镜像通过各自的 SQL/HTTP 验收。

证据路径列于[发布验收记录](/zh/spec/pgs3/acceptance/)。当前功能的权威运行记录包括 `clients-pg17-72577`（`artifacts/acceptance/20260831T064443Z-clients-pg17-72577/manifest.json`）、`clients-pg18-71442`（`artifacts/acceptance/20260831T064421Z-clients-pg18-71442/manifest.json`）、`ceph-s3-tests-pg17-74469`（`artifacts/acceptance/20260831T064550Z-ceph-s3-tests-pg17-74469/manifest.json`）、`reliability-all-pg17-80047`（`artifacts/acceptance/20260831T065006Z-reliability-all-pg17-80047/manifest.json`）、`http-robustness-pg17-83397`（`artifacts/acceptance/20260831T065124Z-http-robustness-pg17-83397/manifest.json`）和 `fuzz-malformed-pg17-84795`（`artifacts/acceptance/20260831T065154Z-fuzz-malformed-pg17-84795/manifest.json`）。

以下项目尚未完成或未达标。

- HTTP 与 MinIO 的完整对照曲线无请求或完整性错误。第 14 项以 167.894 MiB/s 达标，第 12、13 项仍未通过：小对象 GET 最差 p50 为 3.341708 ms，最低每秒 3989.933 次；小对象 PUT 最低每秒 1555.986 次。
- 最终镜像的普通 LIST 和带分隔符 LIST 通过（2.358/9.487 ms），分叉耗时 1944.071 ms，未达标。另一早期镜像用相同最终源码曾测得 865.495 ms，可用于判断波动和优化空间，正式结果取最终镜像。
- 接受自动 CRC32 等非 SHA 的 multipart 算法选择，并核验客户端提供的逐段校验和；最终组合值尚未验证或保存。SHA256 `COMPOSITE` 已完整实现，见 D024。
- 七项异常请求样本的覆盖范围有限。另一套确定性测试包括 8 个核心与 16 个按种子产生的异常样本，每项均核对签名探针和进程身份，也已通过。两套测试都不代表穷尽协议输入。
- 续传令牌仍是未验证真实性的 base64 JSON；尽管解码后会核对请求字段，仍不能保证定位状态未被篡改。
- 需要写表的备库请求指标尚不可用。
- 真实的 0.1.0 → 0.1.1 升级 SQL、固定样本升级与全新安装的对照，均已在 PG17 和 PG18 最终镜像上通过。后续发布镜像仍须提供新的升级证据。

PG17 和 PG18 软件包的 SQL 测试覆盖目录及语义、20 轮 50 路条件写竞争、大小对象去重及 GC。PG16 仅有尽力支持的历史回归记录。每份清单都标识工作区摘要；源码变化后须重新运行。

## 何时可以移除一项限制 {#how-to-retire-a-limitation}

*本节来自[已知限制](https://github.com/pgsty/pgs3/blob/v0.1.2/docs/known-limitations.md)。*

实现对应功能，在相应规模上补回归或集成测试，并提供运维人员可执行的核验命令。若方案改变已接受的选择，先更新架构决策记录，再移除或缩小该限制条目。仅有代码路径不足以结项。
