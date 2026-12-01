---
title: "存储结构"
description: "对象版本、内容、上传、凭证和观测数据的关系、约束、索引与访问权限。"
weight: 40
icon: fa-solid fa-database
source_link: "https://github.com/pgsty/pgs3/blob/v0.1.2/docs/schema.md"
---

适用版本：pgs3 0.1.2。[查看 v0.1.2 标签中的原文](https://github.com/pgsty/pgs3/blob/v0.1.2/docs/schema.md)。

## 适用范围与判定依据 {#status-and-authority}

本文描述 `sql/bootstrap.sql` 中的 SQL 结构，另列仍待实现的运行时与流式处理能力。判断具体构建的行为应查已安装的数据库目录。当前直接安装的版本为 0.1.2，两份随包升级脚本支持从 0.1.0 经 0.1.1 升至 0.1.2。2026-08-31 已在实际运行的 PostgreSQL 17 和 18 上用 `tests/sql/semantic.sql` 验证这里的存储语义；扩展软件包及 HTTP 接口另行验收。

各层之间的物理关系如下。

```text
bucket ──< object >── blob ──< chunk （16 个哈希分区）
   │                      └──< blob_extent >── 源 blob
   └──< upload ──< upload_chunk >──────────────┘
             └──< upload_part >────────────────┘

credential ── 将 access_key 映射到 PostgreSQL 角色名（无指向载荷的外键）
```

每个非删除版本引用一个规范 blob。小型物理 blob 唯一的数据副本放在 `blob.inline`，大型物理 blob 使用 `chunk`。流式及分段上传的逻辑 blob 则由一组有序区段组成，引用已有的规范源 blob。`object.inline` 只用于保持目录兼容，约束为 NULL。

## 整个模式的约定 {#schema-wide-conventions}

- 扩展对象位于 `pgs3` 模式。
- 键与桶名按显式指定的 `COLLATE "C"` 排序。
- 时间戳类型为 `timestamptz`，默认取 `clock_timestamp()`。
- SHA-256 用 32 字节的 `bytea` 保存。
- 存储的 ETag 是不含 HTTP 引号的小写十六进制串；分段上传可带 `-N` 后缀。
- 大小及引用计数使用有符号 `bigint`，并检查其非负。
- JSON 元数据和配置必须是 JSON 对象。
- `version_id` 使用序列分配的 `bigint`，允许出现空号。
- 初版通过 PostgreSQL 的 `name` 保存所有者、操作角色和凭证所映射的角色。角色重命名或删除会使记录失效，这是已知限制。后续目标是以稳定 OID 标识角色，并显示可读名称。

## 数据表 {#relations}

### `pgs3.bucket` {#pgs3bucket}

| 列名 | 类型 | 空值与默认值 | 含义 |
| --- | --- | --- | --- |
| `bucket_id` | `bigint` 标识列 | 主键 | 不可变的内部标识，用于连接和加锁。 |
| `name` | `text COLLATE "C"` | 非空、唯一 | 路径式 S3 桶名。语义层验证所支持的类 DNS 名称，长度为 3–63 字节。 |
| `owner` | `name` | 非空 | 初版按 PostgreSQL 角色名确定桶主及其成员的权限边界。 |
| `created_at` | `timestamptz` | 当前时间 | 创建时间。 |
| `config` | `jsonb` | `{}` | 可扩展的桶配置，必须是 JSON 对象。 |

通过 `pg_has_role(actor, owner, 'USAGE')` 检查桶所有权。初版未以 OID 外键关联 `pg_authid`，迁移前需在运维层处理角色重命名或删除。

### `pgs3.object` {#pgs3object}

| 列名 | 类型 | 空值与默认值 | 含义 |
| --- | --- | --- | --- |
| `bucket_id` | `bigint` | 外键指向桶，非空 | 所属桶。 |
| `key` | `text COLLATE "C"` | 非空 | 初版按编码后的字节数限制对象键，长度为 1–1,024 字节。 |
| `version_id` | `bigint` | 序列的下一个值 | 不透明的版本 ID，属于主键的一部分。 |
| `is_latest` | `boolean` | `true` | 每个键的历史记录中恰有一行是最新版本。 |
| `delete_marker` | `boolean` | `false` | 用于隐藏当前键的版本，本身不含数据。 |
| `size` | `bigint` | 非空 | 逻辑载荷字节数，删除标记为零。 |
| `etag` | `text` | 可为空 | 不带引号的 MD5 或 multipart ETag，删除标记为 NULL。 |
| `sha256` | `bytea` | 可为空 | 服务端计算的权威内容摘要，删除标记为 NULL。 |
| `content_type` | `text` | 可为空 | HTTP 媒体类型。 |
| `meta` | `jsonb` | `{}` | 用户或系统元数据，采用 JSON 对象。 |
| `inline` | `bytea` | 始终为 NULL | 为兼容最初的目录结构而保留的列，不存放规范载荷。 |
| `blob_id` | `bytea` | 外键指向 blob 的 SHA-256 | 非删除版本必须具备的规范内容引用。 |
| `created_at` | `timestamptz` | 当前时间 | 版本创建时间。 |
| `created_by` | `name` | 非空 | 初版记录的操作角色名。 |

主键为 `(bucket_id, key, version_id)`。

载荷约束要求删除标记没有哈希、ETag、请求体或 blob；有效数据版本必须有哈希和 ETag，满足 `inline IS NULL`，且 blob 引用非空并等于 `object.sha256`。这条目录约束防止后续写入路径重新按版本重复存储载荷。

现有索引如下。

- `object_latest_live_uniq (bucket_id, key) INCLUDE (version_id, size, etag, content_type, created_at) WHERE is_latest AND NOT delete_marker`：保证最新有效对象唯一，并覆盖常规列表查询。
- `object_latest_any_uniq (bucket_id, key) WHERE is_latest`：把删除标记也纳入每个键只有一个最新项的约束。
- `object_versions_idx (bucket_id, key, version_id DESC)`：查询历史版本。
- `object_blob_idx (blob_id) WHERE blob_id IS NOT NULL`：查找引用，供 GC 使用。

仅靠序列默认值不足以保证同一键的提交次序。按 D006，修改函数必须先取得 `_lock_key`，再分配版本号并发布。

### `pgs3.blob` {#pgs3blob}

| 列名 | 类型 | 空值与默认值 | 含义 |
| --- | --- | --- | --- |
| `sha256` | `bytea` | 主键 | 服务端计算的内容地址。 |
| `size` | `bigint` | 非空 | 完整逻辑载荷大小。 |
| `chunk_size` | `integer` | 非空 | 写入该 blob 时选定的块大小，当前默认为 4 MiB。 |
| `storage_kind` | `text` | 非空 | `inline`、`chunked` 或 `composite`。 |
| `inline` | `bytea`，采用 EXTERNAL 存储 | 可为空 | 小型物理 blob 唯一的规范载荷副本。 |
| `refcount` | `bigint` | `0` | 来自对象、待完成的块或上传段以及以此为源的区段的引用数。 |
| `created_at` | `timestamptz` | 当前时间 | 规范 blob 的创建时间。 |

约束检查键长为 32 字节、大小和计数非负、存储类型有效且与实际表示相符。`inline` 要求有非空 bytea 且长度等于 `size`；`chunked` 与 `composite` 要求内联数据为 NULL。对象表上的 INSERT、DELETE、UPDATE 使用语句级触发器，按 `blob_id` 聚合过渡表，所以批量分叉时每条语句只调整每个 blob 一次。行级触发器维护待完成块、上传段和源区段的引用。引用归零仅表示进入 GC 候选，删除仍须加行锁并检查外键。

### `pgs3.chunk` {#pgs3chunk}

| 列名 | 类型 | 空值与默认值 | 含义 |
| --- | --- | --- | --- |
| `blob_id` | `bytea` | 外键指向 blob，非空 | 物理 blob 标识，删除时级联。 |
| `seq` | `integer` | 非空，≥ 0 | 从零开始的块序号。 |
| `data` | `bytea` | 非空，`STORAGE EXTERNAL` | 大小有界的载荷字节。 |

主键为 `(blob_id, seq)`。父表按 `blob_id` 进行哈希分区，模数固定为 16，分区从 `chunk_p00` 到 `chunk_p15`。blob 行记录当时使用的块大小，读取旧数据时不得用当前 GUC 反推边界。

只有 `storage_kind='chunked'` 的物理 blob 在这里拥有数据行。现有约束不检查每块长度、序号连续性或 `sum(octet_length(data)) = blob.size`，这些属性由写入方和完整性测试验证。复合 blob 的最终标识不另占数据块行；它引用的物理源 blob 一旦超过内联阈值，仍使用这张分区表。

### `pgs3.blob_extent` {#pgs3blob_extent}

| 列名 | 类型 | 空值与默认值 | 含义 |
| --- | --- | --- | --- |
| `final_blob_id` | `bytea` | 外键指向 blob，级联删除 | 持有区段清单的逻辑复合 blob。 |
| `seq` | `integer` | 主键字段，≥ 0 | 按读出顺序排列的区段号。 |
| `logical_offset` | `bigint` | >= 0 | 区段在最终逻辑 blob 中的偏移，从零起算。 |
| `source_blob_id` | `bytea` | 外键指向 blob，限制删除 | 被本行引用而继续存活的规范源 blob。 |
| `source_offset` | `bigint` | `0`, >= 0 | 区段使用的第一个源字节偏移。 |
| `length` | `bigint` | >= 0 | 该区段贡献的逻辑字节数。 |

主键 `(final_blob_id, seq)` 和索引 `(source_blob_id)` 用于有序读取和生命周期检查。禁止自引用。发布时构造连续偏移，校验总长度和 SHA 后才插入对象；范围读只递归访问与请求相交的区段，并限制递归深度。区段为源 blob 增加一份引用。删除复合 blob 会级联删除其区段并释放源引用；源外键设为 `RESTRICT`，即使计数漂移也可防止误删。

### `pgs3.upload` {#pgs3upload}

| 列名 | 类型 | 空值与默认值 | 含义 |
| --- | --- | --- | --- |
| `upload_id` | `uuid` | `gen_random_uuid()`，主键 | 待完成或 multipart 上传尝试的不透明标识，也标识该租约。 |
| `bucket_id`, `key` | bigint / text，文本按 C 排序 | 非空 | 上传目标，键的检查规则同对象表。 |
| `multipart` | boolean | `false` | 区分是否采用 multipart 生命周期。 |
| `content_type`, `meta` | text / jsonb | NULL / `{}` | 发布时使用的元数据。 |
| `if_none_match`, `if_match` | text | 可为空 | 保留到原子发布时检查的写入条件。 |
| `expected_sha256` | `bytea` | 可为空，32 字节 | 仅用于对照客户端声明的摘要，不能用于决定去重。 |
| `initiated_by` | `name` | 非空 | 初版记录的操作角色名。 |
| `state` | `text` | `pending` | 当前只接受 `pending` 和 `completing`。 |
| `created_at`, `updated_at` | timestamptz | 当前时间 | 创建及最近一次暂存变更的时间。心跳不更新暂存变更时间。 |
| `lease_expires_at` | `timestamptz` | 当前时间加 5 分钟 | 上传仍然活跃的截止时间，在持有上传行锁期间续期。 |

`upload_pending_gc_idx(lease_expires_at,updated_at,upload_id) WHERE state='pending'` 为有界清理扫描提供索引。`upload_id` 本身就标识本次尝试，无需额外的租约所有者或令牌。`_upload_for_update` 在取行锁时续期，显式的 `renew_upload` 是读取请求体期间使用的短心跳。只有 `updated_at` 足够老且租约过期时才允许 GC，通过 `FOR UPDATE SKIP LOCKED` 认领。目前仍没有中止、错误或配置快照列。

### `pgs3.upload_chunk` {#pgs3upload_chunk}

| 列名 | 类型 | 空值与默认值 | 含义 |
| --- | --- | --- | --- |
| `upload_id` | `uuid` | 外键指向上传，级联删除 | 持有这条暂存记录的上传。 |
| `part_number` | `integer` | `0`, >= 0 | 普通 PUT 为 `0`，multipart 使用正数。 |
| `seq` | `integer` | 非空，≥ 0 | 上传段内的块序号。 |
| `blob_id` | `bytea` | 外键指向 blob，非空 | 本次独立提交的数据块所引用的规范物理 blob。 |
| `size` | `bigint` | 非负 | 被引用输入块的逻辑字节数。 |
| `created_at` | `timestamptz` | 当前时间 | 暂存时间。 |

主键为 `(upload_id, part_number, seq)`，`(blob_id)` 上建有索引。`put_chunk` 读取传入的 bytea，在服务端计算哈希，创建或复用规范物理 blob，最后只提交这条归属引用。上传表不另存载荷。`begin_part` 和 `abort_part` 锁定上传并清除重试段的全部旧行，避免残留较大的旧序号。级联删除上传会释放这些引用，但完成、中止及 GC 仍必须在同一上传行上串行化。

对非 multipart 的 HTTP PutObject，受限函数 `_worker_put_chunk` 同时接收工作进程确认的逐块 SHA-256 与对应的 `bytea`，建立或复用规范 blob，并返回该行实际提交的 `(blob_id,size)`。工作进程按准确顺序记录这些值。`_worker_complete_upload` 锁定上传，在采用工作进程计算的整对象 SHA-256/MD5 前核对 `upload_chunk` 中的有序 blob ID、大小、序号连续性和总长。公开的 `put_chunk`、`complete_upload` 和 multipart 的传段及完成路径仍由服务端计算哈希或回读内容。任意 SQL 调用方传入的摘要不具备这种效力。

### `pgs3.upload_part` {#pgs3upload_part}

| 列名 | 类型 | 空值与默认值 | 含义 |
| --- | --- | --- | --- |
| `upload_id` | `uuid` | 外键指向上传，级联删除 | 所属的分段上传。 |
| `part_number` | `integer` | 正数，主键字段 | S3 分段编号。 |
| `size` | `bigint` | 非负 | 该段字节数。 |
| `etag` | `text` | 32 个小写十六进制字符 | 该段的 MD5，没有引号。 |
| `sha256` | `bytea` | 恰好 32 字节 | 服务端计算的分段摘要。 |
| `blob_id` | `bytea` | 外键指向 blob，等于 SHA-256 | 这段数据的规范物理或逻辑 blob，最终完成或中止前由此行持有。 |
| `completed_at` | `timestamptz` | 当前时间 | 最近一次替换该段完成的时间。 |

主键为 `(upload_id, part_number)`，再次上传同一段号会替换该逻辑段。完成时检查暂存序号连续，按顺序对全部字节求哈希，创建或复用引用这些数据的区段 blob，在同一事务内插入持有记录并删除暂存引用。段 blob 的区段继续引用物理数据源。接受替换段的请求体之前，通过 `begin_part` 显式划分新一轮上传。

### `pgs3.credential` {#pgs3credential}

| 列名 | 类型 | 空值与默认值 | 含义 |
| --- | --- | --- | --- |
| `access_key` | `text` | 主键，不能为空串 | SigV4 访问密钥查找键。 |
| `secret` | `text` | 不能为空串 | 可还原、用于签名验证的秘密密钥。 |
| `role_name` | `name` | 非空 | 身份验证后切换到的 PG 角色。 |
| `enabled` | `boolean` | `true` | 吊销凭证的开关。 |
| `created_at` | `timestamptz` | 当前时间 | 创建时间。 |

表对 PUBLIC 的所有权限均已显式撤销。身份验证发生在选定租户之前，因此这里不设租户 RLS，SELECT 仅授予专用服务角色。租户 API、统计、错误和日志都不得返回秘密密钥。初版仍有角色改名或删除后记录失效的限制。创建凭证和修改映射角色的函数拒绝特权目标角色，授予配置的受限服务角色 `SET TRUE, INHERIT FALSE` 的成员资格。标识符用 `%I` 格式化，服务角色缺失或拥有特权则拒绝执行。

建议将凭证映射的目标角色设为 `NOLOGIN`。访问密钥在 S3 边界验证，工作进程只通过受限授权的 `SET ROLE` 切换身份。若映射角色能单独登录，就可绕开 S3 协议直接建立数据库会话，扩大暴露面。这是部署约定，尚未写成目录 CHECK：PostgreSQL 角色属性在扩展表之外，日后仍可变更。

## API 复合类型 {#composite-api-types}

源码定义下列类型。

- `bucket_info`：名称、所有者、创建时间、配置。
- `object_info`：桶、键、版本、是否最新、是否为标记、大小、ETag、SHA、内容类型、元数据、创建时间、操作角色。
- `object_data`：包含 `object_info` 和一个 `bytea` 请求体。
- `delete_result`：键、版本、标记、是否已删除。
- `list_entry`：对象或公共前缀字段，以及续传令牌。
- `version_entry`：版本或删除标记的字段，以及下一页标记。
- `part_info`：段号、大小、ETag、SHA-256 和完成时间。

`object_data.body bytea` 为 SQL 测试提供便利，但会拼装成一个 varlena，无法承担任意大小对象的 HTTP 读取。除这个便捷函数外，工作进程还需要缓冲有界的分块游标或流式 SQL 接口，且两条路径的语义必须一致。

## RLS 与授权 {#rls-and-privilege-shape}

源码在 bucket、object、blob、chunk、blob_extent、upload、upload_chunk 和 upload_part 上启用 RLS，未设置 FORCE。策略依据桶角色的成员关系。

- bucket、object、upload 和暂存子表使用租户级 USING/WITH CHECK。
- 当可访问的对象直接引用 blob/chunk，或通过一层区段引用它们时，允许 SELECT。语义读取通过 SECURITY DEFINER 函数支持多层区段。
- 可访问对象引用区段所属的最终 blob 时，允许 SELECT 对应的 blob_extent。
- credential 没有 RLS，以显式撤销和授予权限保护。

表所有者和 SECURITY DEFINER 函数可绕过普通 RLS。负责维持不变量的 API 由扩展所有者持有，固定 `search_path`，从 `SET LOCAL ROLE` 或会话状态取得操作角色并再次检查成员关系。PUBLIC 有模式 USAGE 以调用获准的 API，不能获得辅助函数或表权限。只有授权最小化且所有 SECURITY DEFINER 入口执行一致检查时，才能对非所有者保持默认拒绝。最终授权目录和双租户测试都是必要证据。初版租户语义函数保留 EXECUTE PUBLIC，因此能连接数据库的角色可创建自己的桶；安装收尾 SQL 会单独撤销 PUBLIC 对 `pgs3.start()` 和 `stop()` 的权限。

服务角色的例外有明确边界。安装和升级 SQL 会动态授予配置的 [`pgs3.server_role`](/zh/docs/pgs3/reference/configuration/#settings) 必要的 CONNECT、模式 USAGE、凭证 SELECT，以及工作进程状态、指标、身份绑定和封存上传辅助函数的 EXECUTE。角色必须 NOLOGIN、NOINHERIT、无特权及入向成员，对租户只能持有 SET 成员资格。启动进程协调时检查角色属性和必要 ACL；发现偏离即停止现有 HTTP 监听，在条件恢复前不启动替补。

## 不变量与负责落实的层次 {#invariants-and-who-enforces-them}

| 不变量 | 目录约束 | 仍需语义层或测试保证 |
| --- | --- | --- |
| 计入删除标记后，最新版本唯一 | 部分唯一索引 | 持锁切换最新版本，测试回滚与竞争 |
| 最新有效对象唯一 | 必须存在的部分唯一索引 | 同上 |
| 同一键的版本 ID 唯一 | 主键和全局序列 | 先加锁再分配版本号，保证提交顺序单调 |
| 删除标记无载荷 | CHECK | S3 删除和版本响应语义 |
| 每个有效版本引用规范 blob，object.inline 为 NULL | CHECK + FK | 服务端计算 SHA 与 ETag，并测试并发去重 |
| 小型或分块物理 blob 与逻辑复合 blob 各自的存储形式 | blob 的 CHECK 约束 | 块和区段完整性、阈值测试 |
| 哈希长 32 字节，对象和段的 blob ID 均等于 SHA | CHECK | 服务端必须以全部输入字节计算哈希 |
| ETag 文本格式 | CHECK | 准确的 MD5 与 multipart 算法 |
| blob 引用计数非负 | CHECK 加对象、暂存及区段触发器 | 对账与并发 GC 压力测试 |
| 块顺序与总长 | 仅主键 | 序号连续性、总长及哈希校验 |
| 普通 PUT 由工作进程确认的块清单 | 受限服务身份、上传行锁及上传块主键 | 核对有序 blob ID 和大小数组、连续序号、总长、整对象及客户端摘要 |
| 区段顺序与总长 | 主键及非负约束 | 发布、读取、哈希校验 |
| 暂存内容对外不可见 | object 到 upload 没有外键 | 语义函数与崩溃测试 |
| 租户隔离 | 启用 RLS、配置策略及权限 | 审计 SECURITY DEFINER 入口并执行 HTTP 双租户测试 |

## 仍待完成的存储与运行时工作 {#remaining-storageruntime-work}

### 流式计算摘要 {#streaming-digest-helpers}

区段发布无需复制存储数据，但标准 PostgreSQL 没有面向游标的增量 SHA-256/MD5 聚合。SQL 回退路径只能临时拼装大小有上限的请求体，由 `pgs3.sql_hash_fallback_limit` 控制（默认 128 MiB），超限以 SQLSTATE `0A000` 拒绝完成。D010 中的打包 Rust 实现提供 `hash_upload_part(uuid,integer)` 与 `hash_blob_sequence(bytea[])`，使用有界游标、支持嵌套区段、遍历所有字节并恰好返回一行。另按 D027，只有受限的非 multipart HTTP 工作进程确认清单与实际提交完全相符，才省去完成时的重读。便捷接口 `get()` 和 `object_data` 同样受完整 varlena 的限制；HTTP 需要范围或分块游标，避免拼装单个 `bytea`。

### 物理完整性与对账 {#physical-integrityreconciliation}

发布时校验序号连续性、逻辑大小和最终哈希。PG17/18 语义测试覆盖有代表性的内联、分块和区段路径。生产运维仍需要开销有界的对账报告和修复 API，以发现计数漂移、直接 SQL 写入造成的畸形块或区段及哈希不一致。正常运行的正确性不能依赖事后修复。

### 稳定的角色标识与持久化的 blob 布局 {#stable-roles-and-recorded-blob-layout}

后续应以 OID 替代或补充角色名，并定义转储恢复和删除角色后的行为。上传租约、心跳及尝试标识已显式化，可与并发 GC 安全协作，但五分钟租期仍是固定 SQL 协议常量。每个物理 blob 记录自己的块大小和存储类型，重载配置不会改变已有字节的解释方式。`begin_part` 是目前显式开始新一轮分段重试的边界。

### 持久化事件与审计 {#durable-eventaudit-state}

规定的 `pg_notify` 事件随事务提交，但不持久化，也不能回放。PostgreSQL 频道没有独立 ACL 或 RLS，唯一的内部发送函数只向频道 `pgs3` 发送 `{"op":<operation>}`。禁止包含桶、键、版本、ETag、大小、操作角色、访问密钥及请求标识。PUBLIC 无权执行该函数，静态与 SQL 权限回归检查确保只保留这一个不透露细节的发送入口。

租户消费者收到信号后，用映射角色通过 RLS 保护的 SQL API 查询详情。能连库的任何角色仍可观察操作时间和类别，通知也可能合并或在断线后丢失。第一阶段不要求持久化的 outbox。日后若添加，不能让备库每次读取都产生写入，也不能暗中改变既有 NOTIFY 约定。

## 迁移规则 {#migration-rules}

- 0.1.0 → 0.1.1 新增 `pgs3.extension_version()`。0.1.2 更新目录版本并保留现有全部 SQL 对象。升级测试将固定 0.1.0 样本升级得到的数据库与全新安装的 0.1.2 对照。
- 使用版本化扩展升级脚本，禁止手工修改已安装目录。
- 新增约束时先标为 `NOT VALID`，完成一致性审计后再验证，最后让写入逻辑依赖它。
- 重新划分 chunk 分区或改变规范内联布局时，需要在线或离线数据迁移方案，并准备哈希校验和回滚方案。
- 升级前后保留版本 ID 和内容哈希。
- 打包前，使用内联、分块、multipart、复制、分叉、恢复、删除标记、待完成上传及跨租户样本测试升级。
