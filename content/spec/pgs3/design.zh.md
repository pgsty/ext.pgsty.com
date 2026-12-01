---
title: "系统设计"
description: "从后台进程与请求生命周期理解 pgs3 的存储、并发、身份验证和故障边界。"
weight: 10
icon: fa-solid fa-diagram-project
source_link: "https://github.com/pgsty/pgs3/blob/v0.1.2/docs/design.md"
---

适用版本：pgs3 0.1.2。[查看 v0.1.2 标签中的原文](https://github.com/pgsty/pgs3/blob/v0.1.2/docs/design.md)。

## 文档范围与实现状态 {#document-status}

本文记录最终设计目标。部署前，应对照当前发布包的 SQL、Rust 实现、软件包和测试产物逐项确认。功能验收大多已通过；性能指标 12、13、16 未通过，第 14 项已在默认 4 MiB 分块的最终测试中通过。实现差距见[已知限制](/zh/docs/pgs3/limits/)，设计取舍和冲突见[架构决策记录](/zh/spec/pgs3/decisions/)。

## 设计目标 {#purpose}

pgs3 让一个 PostgreSQL 数据库直接提供路径式 S3 HTTP 端点。目标负载是智能体频繁覆盖、按前缀列举的大量小对象，需要永久版本历史，并利用 PostgreSQL 原生的事务和租户隔离。服务由数据库进程承载，无需配套守护进程。多 GiB 数据流的带宽优化和完整复刻 Amazon S3 都超出本期范围。

第一阶段的约定如下。

- 支持 PostgreSQL 17、18、19，PG16 尽力支持。
- 每项对象及上传操作都能从 SQL 调用。
- HTTP 工作进程池由 postmaster 管理。
- 支持通过请求头或查询参数进行 SigV4 身份验证，涵盖规定的流式签名模式。
- 支持永久版本、删除标记、内容哈希与去重、分段上传、复制对象和桶分叉。
- 以映射的 PostgreSQL 角色结合 RLS 隔离租户。
- 按项目规格完成 API、客户端、健壮性和性能验收矩阵。

## 总体架构 {#architecture}

请求只经过以下几层。

```text
S3 客户端
   │ HTTP + SigV4
   ▼
启动进程 → N 个 HTTP 后台工作进程（SO_REUSEPORT）
                │ 身份验证、解析、流式传输、协议转换
                │ 仅在各工作进程的主线程调用 SPI
                ▼
       pgs3 SQL 语义函数
                │ 锁、RLS、版本、引用计数、NOTIFY
                ▼
 桶、对象、blob、数据块、待完成上传的表
```

系统无需额外服务进程、文件系统对象库或第二套策略引擎。SQL 函数承担核心语义；即使关闭 HTTP，也必须能在 psql 中独立使用和测试。

### 扩展与进程的生命周期 {#extension-and-process-lifecycle}

`CREATE EXTENSION pgs3` 在当前数据库中安装 `pgs3` 模式和 SQL API。当前目录版本为 0.1.2，软件包带有完成 0.1.0 → 0.1.1 → 0.1.2 升级的两份脚本。升级测试从固定的 0.1.0 安装样本开始，并校验其摘要。`pgs3.extension_version()` 读取 `pg_extension.extversion`，即使新动态库已就位，只要尚未执行 `ALTER EXTENSION`，返回值仍反映数据库的实际目录版本。启动方式有两种。

- 预加载启动：将 `pgs3` 加入 `shared_preload_libraries`，设置 `pgs3.enabled=on` 并配置 [`pgs3.target_database`](/zh/docs/pgs3/reference/configuration/#settings)。数据库启动后，由启动进程创建工作池。
- 手动启动：`SELECT pgs3.start()` 为调用方当前数据库创建动态工作进程，`SELECT pgs3.stop()` 结束这个池。

每个 HTTP 工作进程都是 PostgreSQL 后台进程，以专用的非超级用户服务角色连接目标库。各进程使用 `SO_REUSEPORT` 绑定同一地址与端口，一个端点只服务一个数据库。

I/O 使用非阻塞事件循环。对 PostgreSQL 而言，所有操作都在单线程内执行。Rust 异步任务可处理连接，运行在其他操作系统线程上的任务不能调用 SPI 或 PostgreSQL 内部 API。套接字就绪、SIGTERM、SIGHUP 和 postmaster 退出由 PostgreSQL latch 统一处理。请求中的 panic 或解析错误应限制在该请求内。

边界明确的 HTTP/1.1 连接可依次处理成功的请求，同一连接因此始终由一个工作进程处理。遇到 HTTP/1.0、显式 `Connection: close`、错误、帧边界有歧义、请求尚有未读数据，或缓冲区出现合并的流水线请求数据时，发送有界响应后即关闭连接；不把流水线中的后续字节当作第二个请求。

### SQL 语义层 {#sql-semantic-layer}

以下行为由 SQL 层统一实现。

- 桶的所有权、存在性、是否为空及其配置。
- 对象上的所有条件检查、同键操作的串行化和最新版本的切换。
- 单调递增的版本 ID 与删除标记。
- 服务端计算哈希和 ETag，管理 blob、块引用及去重。
- 待完成上传与分段上传的状态转换。
- 复制、恢复、桶分叉、按前缀列举和列举版本。
- 在 `SET LOCAL ROLE` 与 RLS 约束下，按权限访问可见数据。
- 事务提交时通过 `pg_notify('pgs3', '{"op":...}')` 唤醒监听者，仅透露操作类别；租户细节仍受 RLS 保护。
- 向 HTTP 适配层返回稳定、可识别的预期错误。

HTTP 层应把前置条件交给持有写锁的 SQL 函数验证，避免在适配层先检查、再写入造成竞争。

## 请求生命周期 {#request-lifecycle}

### 身份验证 {#authentication}

1. 在分配大块内存前检查请求头、URI、查询参数、请求体的大小及超时限制。
2. 解析路径式路由，保留参与签名的原始字节。
3. 使用服务角色查询访问密钥，禁止记录密钥明文。
4. 重建并校验 SigV4 规范请求、签名范围、时间戳和签名。
5. 预签名请求还需验证有效期及签名所要求的请求头。
6. 开启语义事务，通过 `SET LOCAL ROLE` 切换到映射的 PostgreSQL 角色。
7. 执行一次 SQL 语义操作，或按规定顺序执行一组有界的上传事务。
8. 提交事务，编码 S3 响应，更新标签组合数有上限的统计，释放请求占用的全部内存。

载荷声明支持精确 SHA-256、`UNSIGNED-PAYLOAD`、`STREAMING-AWS4-HMAC-SHA256-PAYLOAD` 和 `STREAMING-UNSIGNED-PAYLOAD-TRAILER`。签名流必须逐块校验签名链；尾部字段模式必须验证声明的可选校验和。读完整个请求体之前，不能依据客户端提供的校验头决定复用哪份内容。

### 常规元数据请求与读取 {#ordinary-metadata-and-read-requests}

每个请求使用一个有界 SQL 事务，并设置 `statement_timeout = pgs3.statement_timeout_ms`。最终设计要求 GET 查到元数据后使用有界缓冲区流式传输。当前完整 GET 仍会物化一份 SQL `bytea` 和一份 Rust `Vec`，见已知限制。范围和条件判断必须先于响应头；客户端断开不能留下事务或上传租约。

### PutObject 与 UploadPart {#putobject-and-uploadpart}

符合条件的定长 PutObject 若不超过 `min(pgs3.inline_threshold, 64 KiB)`，可以走 D026 的直接写入路径。请求开始时即固定上限，最多缓冲并校验这些字节，随后只调用一次原子的 `pgs3.put`；读取请求体期间不持有数据库事务。长度未知或过大的请求体、`Expect: 100-continue`、HTTP 分块传输及 aws-chunked 均走分阶段路径。直接 PUT 在访问目标前校验请求体，因此校验和错误与目标不存在或不可访问的返回顺序可能与分阶段 PUT 不同，授权与可见性保持一致。

大请求不能在整个网络传输期间持有事务。每个已接受的请求建立一条待完成上传记录，并在开始时固定 [`pgs3.chunk_size`](/zh/docs/pgs3/reference/configuration/#settings)。

1. `begin_upload` 创建上传标识，记录摘要状态、已声明的约束、所有者、过期时间和目标元数据。
2. 分块调用各自使用独立事务持久化完整数据块，并向工作进程返回每块规范数据的 `(blob_id,size)`。
3. 服务端完成所有哈希计算，验证 HTTP、SigV4 和校验字段的分帧。
4. 对非 multipart 的 HTTP PutObject，缓冲中的最后一块与完成操作共用最后一个短事务。仅供工作进程使用的函数锁定上传，核对序号连续、总长正确、有序块清单完全相符，复查客户端和 SigV4 约束，随后原子发布，无需重读载荷。
5. 失败时尽量调用 `abort_upload`；被遗弃的状态交给垃圾回收。

对象 API 看不到待完成上传的任何字节。postmaster 崩溃可能留下待回收的行，但不会露出只发布了一半的对象。

这条封存路径仅对受限 HTTP 工作进程开放。专用辅助函数已撤销 PUBLIC 权限；只有 `session_user` 是配置的受限服务角色，且对该租户仅有 SET 成员资格时，才绑定操作身份。公开的 `pgs3.put_chunk` 和 `pgs3.complete_upload` 仍在服务端回读并计算哈希，普通 SQL 调用方不能提交可信摘要。multipart 的 UploadPart 及完成操作也保留各自的权威回读路径。

始终计算 SHA-256 和用于 ETag 的 MD5。仅当请求头或已声明的尾部字段要求时，才初始化 SHA-1、CRC32、CRC32C 或 CRC64NVME 状态。锁定版本的 SHA-2 crate 在 AArch64 上启用汇编后端。固定 `Content-Length` 的数据可直接借用套接字输入切片。分阶段路径从空 `Vec` 开始，按收到的字节增长，SPI 返回后清空并复用整块缓冲区。

### 完成分段上传 {#multipart-completion}

创建上传时返回不透明的上传 ID。各段可以独立替换，各有大小及二进制 MD5。完成时校验所列各段均存在、序号严格递增、非末段符合 S3 大小要求，并核对指定的 ETag。最终 multipart ETag 根据各段 MD5 的二进制值计算，不能拼接十六进制文本计算。

当前零拷贝设计以已存储的规范源 blob 构造不可变的 `blob_extent` 清单，同时按顺序读取内容以计算权威的整对象 SHA-256。发布仅改元数据和引用计数，无需转移或改写源 chunk 或 TOAST 载荷行。详见[决策 D010](/zh/spec/pgs3/decisions/#d010--zero-copy-multipart-needs-extents)。

## 存储路径 {#storage-paths}

### 对象元数据与版本 {#object-metadata-and-versions}

每个桶包含不可变内部 ID、S3 名称、所有者角色、创建时间及 JSON 配置。对象历史以 `(bucket_id, key, version_id)` 为键。对象键使用 `COLLATE "C"` 排序，必须是数据库编码的合法文本，最长为 S3 规定的 1,024 字节。

同一键上的成功变更按顺序执行。PUT 新建数据版本，普通 DELETE 新建删除标记，restore 新建引用旧内容的版本。一个键的历史中恰有一行是最新版本。若最新版本是删除标记，常规 GET、HEAD 和 LIST 均看不到对象，列举版本时则可见该标记。

### 内联数据与 blob {#inline-and-blob-data}

默认阈值为 64 KiB。D009 解决了逐对象行内存储与全局去重的冲突：每个带内容的对象都指向一个共享的规范 blob。小的物理 blob 只在 `blob.inline` 保留一份，较大的物理 blob 使用分区存储的数据块。`object.inline` 仅用于目录兼容，约束为 NULL。

大的物理内容默认按 4 MiB 分块。块数据设置为 `STORAGE EXTERNAL`，避免压缩和 TOAST 展开产生意外开销；物理块表按 blob ID 做哈希分区。分区数由安装时的模式设计决定。

blob 的引用计数与引用本身在同一事务中变化。复制、恢复和大对象桶分叉仅增加引用，不复制内容字节。计数归零表示可进入 GC 候选，能否安全删除仍需检查。

## 并发模型 {#concurrency-model}

修改某个键时，根据不可变的桶 ID 和完整键取得事务级咨询锁。随后读取最新行，检查 `If-None-Match: *` 或 `If-Match`，从序列分配版本 ID，更新原最新行，插入新行，调整引用并发出 NOTIFY。这些变化在事务提交时一同可见。

唯一索引保证每个键最多有一行最新历史记录，且最多有一个最新非删除对象。这是最后一道约束，仍必须按正确顺序加锁和检查条件。涉及多个键时按字节序取得锁。哈希冲突可能降低并发度，不会让本应失败的操作成功。

## 对象列举 {#listing}

普通列表均通过最新对象的 `(bucket_id, key COLLATE "C")` 索引读取，`prefix` 转换为索引上下界。带分隔符的列表反复定位索引：输出对象或公共前缀，求该公共前缀在 Unicode 字典序中的正确后继，再从那里继续。禁止扫描全部匹配键再做 `DISTINCT` 去重。

V1 marker 与 V2 续传状态均保留字节序。设计要求 V2 令牌不透明、带版本、可检测篡改，且绑定桶及列举参数。当前实现的校验范围见[决策 D014](/zh/spec/pgs3/decisions/#d014--delimiter-listing-algorithm)。对象和公共前缀均占用 `max-keys` 名额。SQL 测试须使用百万键规模，以分辨真正的跳跃扫描和结果相同的全扫描。

## RLS 与角色模型 {#rls-and-role-model}

`pgs3.credential` 将访问密钥映射为可还原的秘密密钥和 PG 角色。只有服务角色可读取秘密密钥。验签后事务执行 `SET LOCAL ROLE`。表撤销 PUBLIC 权限，采用默认拒绝的 RLS，结合桶所有者或成员身份以及显式授权判断访问权限。

安装和升级 SQL 动态解析自定义 [`pgs3.server_role`](/zh/docs/pgs3/reference/configuration/#settings)，仅授予必要的 CONNECT、模式、表及辅助函数权限。该角色须为 NOLOGIN、NOINHERIT，无特权、无入向成员，对租户角色只能持有 SET 权限。启动进程协调工作池时会复查角色属性、成员关系和授权；一旦发现偏离即停止现有 HTTP 监听并阻止替补进程启动。

必须使用 SECURITY DEFINER 的辅助函数应固定安全的搜索路径并撤销 PUBLIC 调用权限。服务角色不能借此绕过租户数据隔离。权限策略完全依赖 PostgreSQL 的角色成员关系与授权。

初版租户语义函数保留 EXECUTE PUBLIC，能连接数据库的角色可创建自己的桶。底层表、辅助函数、GC 及工作进程控制均受限。若部署要求显式准入，应从 PUBLIC 撤销租户 API 的 EXECUTE，并授予指定应用角色，详见 D021。

## 事件与可观测性 {#events-and-observability}

成功变更会调用内部辅助函数 `_notify_change`。通知在事务提交时投递，回滚不产生通知。全局 `pgs3` 频道仅发送形如 `{"op":"put"}` 的操作类别 JSON。PostgreSQL 的 LISTEN/NOTIFY 频道没有 ACL 或 RLS 隔离，通知不得包含桶、键、版本、ETag、大小、操作角色、访问密钥或请求标识。

通知只用于唤醒监听者。租户应以自己的 RLS 角色，通过 SQL 语义接口或版本列表查询可见细节。凭证映射的角色宜设为 NOLOGIN，避免 S3 凭证本身赋予数据库会话。任何可连接数据库的角色仍能观察整体通知时序。第一阶段记录这一侧信道，不承诺租户私有或持久化的通知。

`pgs3.stats` 面向 pg_exporter，按操作提供请求数、错误数、延迟直方图、字节数、在途请求和工作进程状态。禁止以桶、键或访问密钥作为指标标签。关键的工作进程、GC、异常认证及备库事件以脱敏形式写入 PostgreSQL 日志。

## 备库行为 {#standby-behavior}

热备上的工作进程接受已认证的读请求，仅执行只读 SQL。写请求返回 S3 XML `ServiceUnavailable`，明确提示端点只读。备库统计使用共享内存或日志，不能写表。WAL 回放延迟会导致读到旧数据，恢复冲突也可能取消查询；客户端和负载均衡器需安全重试。

## 故障边界 {#failure-boundaries}

- 畸形请求的影响应止于该请求或连接。
- 工作进程崩溃不应要求重启 postmaster。启动进程记录事件，按退避策略重启该工作进程。
- 通过父进程死亡信号或 latch 立即检测 postmaster 退出。
- SIGTERM 必须在五秒验收窗口内完成。
- 待完成上传的写入记录 WAL，可恢复，也可回收。
- 对象仅在发布时可见，GC 可以重复执行。
- 数据库错误转换为稳定的 S3 XML，不泄露 SQL 内部细节。

## 第一阶段的范围边界 {#explicit-non-goals}

第一阶段不实现桶策略或 ACL、生命周期或 TTL 规则、以逻辑复制作为受支持的传输手段、TLS、虚拟主机式寻址、自定义 rmgr 或直接磁盘存储、跨对象 HTTP 事务、全文或向量搜索，以及一个端点跨多个数据库。

## 完成设计所需的证据 {#evidence-required-before-complete}

只有当前产物能证明以下各项时，才能认定目标设计已全部实现。

- SQL 测试覆盖全部已映射的语义函数，以及并发竞争和引用计数的全部不变量。
- AWS CLI（`s3` 和 `s3api`）、rclone、boto3、s3fs、DuckDB httpfs 均通过验收。
- 100 MiB 分段上传通过，S3 ETag 和 rclone 校验通过。
- 至少 150 项 Ceph s3-tests 用例公布通过、失败及跳过矩阵，每项失败或跳过说明原因，范围内的核心 API 全部通过。
- 并发、去重与 GC、崩溃、分叉、租户、模糊测试、备库、关停及 SIGHUP 按规定的规模和重复次数通过。
- PostgreSQL 17、18、19 的软件包均可构建。
- 性能报告给出完整矩阵中的实测 p50、吞吐量、列表和分叉结果，与同机 MinIO 对照，且所有固定阈值均达标。

功能、客户端、Ceph 和可靠性已有实测证据，完整性能矩阵也已公布，部分固定阈值仍未通过。本文用于追溯设计与验收的对应关系。
