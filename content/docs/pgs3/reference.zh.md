---
title: "pgs3 参考手册"
linkTitle: "参考手册"
description: "pgs3 v0.1.2 完整权威速查：服务端 GUC 参数、S3 API 兼容子集、SQL 函数签名与 SQLSTATE 到 S3 错误码映射。"
weight: 60
icon: fa-solid fa-book-bookmark
aliases:
  - /zh/docs/pgs3/reference/configuration/
  - /zh/docs/pgs3/reference/s3-compatibility/
---

## 服务端配置参数（GUC） {#settings}

以下 9 个 `pgs3.*` 参数均注册为 `SIGHUP` 上下文，但部分参数仅影响后续请求或需重启生效，详见[重载与重启规则](#reload)。

| 参数名 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `pgs3.enabled` | boolean | `off` | 当 `pgs3` 加入 `shared_preload_libraries` 时，是否在实例启动时注册静态启动器。手动调用 `pgs3.start()` 不受此开关影响。 |
| `pgs3.workers` | integer（1–64） | `4` | 期望运行的 HTTP 后台工作进程数，每个进程占用一个 `max_worker_processes` 名额。 |
| `pgs3.listen_addr` | string（IP） | `127.0.0.1` | HTTP 工作进程监听的 IPv4/IPv6 地址。建议仅绑定回环地址，对外经由 TLS 反向代理暴露。 |
| `pgs3.port` | integer（1–65535） | `9000` | HTTP 工作进程共享的 `SO_REUSEPORT` TCP 端口。 |
| `pgs3.inline_threshold` | integer（字节，0–1 GiB） | `65536` | 新写入物理 blob 在 `pgs3.blob` 中内联存储的体积上限。单事务直接 PUT 另受 64 KiB 硬上限约束。 |
| `pgs3.chunk_size` | integer（字节，64 KiB–16 MiB） | `4194304` | 超过内联阈值的分阶段上传分块大小，在每个请求接入时固定快照。 |
| `pgs3.statement_timeout_ms` | integer（毫秒，1–3600000） | `30000` | 单次 SPI 语义事务的语句与锁超时，对后续新事务生效。 |
| `pgs3.target_database` | string | `postgres` | 预加载静态启动器连接的目标数据库；修改工作池所属数据库需要重启实例。 |
| `pgs3.server_role` | string | `pgs3_server` | HTTP 工作进程使用的受限服务身份。若自定义角色，须预先创建为 `NOLOGIN NOINHERIT`、无特权属性、无入向成员，且对租户角色仅持有 `SET` 成员资格。 |
{.fields meta="type default"}

### 查看当前生效配置 {#inspect}

```sql
SELECT name, setting, unit, context, source, pending_restart
FROM pg_settings
WHERE name LIKE 'pgs3.%'
ORDER BY name;
```

### 重载与重启规则 {#reload}

- **`SIGHUP` 热重载生效**：`pgs3.workers`、`pgs3.listen_addr`、`pgs3.port`、`pgs3.statement_timeout_ms`、`pgs3.inline_threshold`（仅新物理块）和 `pgs3.chunk_size`（仅新上传请求）。存量数据保持原有物理布局。修改监听地址或端口后请用真实签名请求复测，因为端口绑定失败时旧监听可能继续保留。
- **需要重启 PostgreSQL**：将 `pgs3` 加入 `shared_preload_libraries`、启动时未注册静态启动器而要把 `pgs3.enabled` 从 `off` 改为 `on`，或修改 `pgs3.target_database`。
- **修改服务角色**：重载切换 `pgs3.server_role` 需配套核查授权且未经发布验收，建议安排重启变更。

### 固定内部阈值 {#fixed}

以下数值在 `v0.1.2` 中固定实现，未暴露为注册 GUC：

- **上传租约**：5 分钟；**请求体空闲超时**：60 秒（后续收到数据进度时自动续租）。
- **未完成上传保留期**：24 小时；**GC 轮询周期**：每 60 秒一次，每批最多处理 1,000 行。
- **纯 SQL 哈希回退上限**：可选自定义变量 `pgs3.sql_hash_fallback_limit` 默认 `134217728` 字节（128 MiB）；标准软件包走内置 Rust 哈希辅助函数。

## S3 API 兼容矩阵 {#api}

| 分类 | 已支持接口 | 行为与边界说明 |
| --- | --- | --- |
| 桶管理 | `ListBuckets`、`CreateBucket`、`DeleteBucket`、`HeadBucket`、`GetBucketLocation`、`GetBucketVersioning` | 版本控制始终为 `Enabled`。`DeleteBucket` 要求桶内无任何对象或历史版本；仅残留未完成上传时会自动中止后删桶。 |
| 对象读写 | `PutObject`、`GetObject`、`HeadObject`、`CopyObject`、`DeleteObject`、`DeleteObjects` | 支持单区间 `Range`、`If-Match`/`If-None-Match`/日期条件、`x-amz-meta-*` 自定义元数据、按源 `versionId` 复制以及 SHA-256 / MD5 / 灵活校验和。批量删除每批最多 1,000 项。 |
| 列举与版本 | `ListObjects`（V1）、`ListObjectsV2`、`ListObjectVersions` | 支持 `prefix`、`delimiter`、`encoding-type=url`、`max-keys`（0–1000）、V1 marker 与 V2 continuation token。 |
| 分段上传 | `CreateMultipartUpload`、`UploadPart`、`ListParts`、`CompleteMultipartUpload`、`AbortMultipartUpload` | 除最后一段外每段至少 5 MiB。不支持 `UploadPartCopy` 和列举全部进行中分段上传（`ListMultipartUploads`）。 |
| 版本恢复 | `POST /{bucket}/{key}?restore&versionId={id}` | `pgs3` 扩展路由，用于将指定历史版本发布为新的最新版本（不承担 AWS 归档冷存恢复语义）。 |

### 签名与不支持项 {#signing}

- **认证与签名**：支持请求头 AWS SigV4（`FullHash`、`UNSIGNED-PAYLOAD`、`STREAMING-AWS4-HMAC-SHA256-PAYLOAD`、`STREAMING-UNSIGNED-PAYLOAD-TRAILER`）和查询参数预签名 GET/PUT URL（最长有效期 7 天，时钟容忍偏差 ±15 分钟）。
- **不在兼容范围内**：虚拟主机域名寻址、原生 TLS 终结、桶策略（Bucket Policy）、ACL、CORS、对象标签（Tagging）、生命周期/TTL 规则、对象锁定/保留、多区间 Range GET、`UploadPartCopy`、`ListMultipartUploads`。

## SQL 接口参考 {#sql}

租户类函数按当前调用角色身份与 RLS 策略执行；运维及凭据管理函数已从 `PUBLIC` 撤销执行权限。

### 桶与对象操作

| 名称 | 返回类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `pgs3.create_bucket(p_name text, p_config jsonb)` | `bucket_info` | `p_config = '{}'` | 以当前角色创建桶（同一所有者重复创建保持幂等）。 |
| `pgs3.list_buckets()` | `setof bucket_info` | — | 列出当前角色可见的所有桶。 |
| `pgs3.delete_bucket(p_name text)` | `boolean` | — | 删除空桶（自动中止桶内未完成上传）。 |
| `pgs3.put(p_bucket text, p_key text, p_body bytea, p_content_type text, p_meta jsonb, p_if_none_match text, p_if_match text, p_checksum_sha256 bytea)` | `object_info` | `'application/octet-stream', '{}', NULL, NULL, NULL` | 原子写入新对象版本；支持 ETag 前置条件与 SHA-256 校验。 |
| `pgs3.head(p_bucket text, p_key text, p_version_id bigint, p_if_match text, p_if_none_match text)` | `object_info` | `NULL, NULL, NULL` | 读取最新或指定版本的对象元数据。 |
| `pgs3.get(p_bucket text, p_key text, p_version_id bigint, p_if_match text, p_if_none_match text)` | `object_data` | `NULL, NULL, NULL` | 读取对象元数据及完整 `body bytea` 载荷。 |
| `pgs3.get_range(p_bucket text, p_key text, p_start bigint, p_end bigint, p_version_id bigint, p_if_match text, p_if_none_match text)` | `bytea` | `NULL, NULL, NULL, NULL` | 按从 0 起算、两端闭区间的字节范围读取对象切片。 |
| `pgs3.copy(p_source_bucket text, p_source_key text, p_destination_bucket text, p_destination_key text, p_source_version_id bigint, p_content_type text, p_meta jsonb, p_if_none_match text, p_if_match text, p_source_if_match text)` | `object_info` | 可选参数均为 `NULL` | 复制对象或指定历史版本，底层共享规范 SHA-256 块。 |
| `pgs3.delete(p_bucket text, p_key text, p_version_id bigint)` | `delete_result` | `p_version_id = NULL` | `p_version_id` 为空时写入删除标记，指定版本号时永久删除该版本。 |
| `pgs3.list(p_bucket text, p_prefix text, p_delimiter text, p_start_after text, p_continuation_token text, p_max_keys integer)` | `setof list_entry` | `'', NULL, NULL, NULL, 1000` | 按索引键序列举对象键和公共前缀。 |
| `pgs3.restore(p_bucket text, p_key text, p_version_id bigint, p_if_match text)` | `object_info` | `p_if_match = NULL` | 将历史版本载荷重新发布为新的最新版本，不修改历史记录。 |
| `pgs3.fork_bucket(p_source_bucket text, p_destination_bucket text, p_destination_config jsonb)` | `bigint` | `p_destination_config = NULL` | 创建共享源桶最新载荷的新桶，返回复制的最新条目数。 |
{.fields meta="type default"}

### 凭据与运行运维

| 名称 | 返回类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `pgs3.create_credential(p_access_key text, p_secret text, p_role_name name, p_enabled boolean)` | `boolean` | `p_enabled = true` | 仅运维人员。创建 S3 密钥对并绑定无特权租户角色。 |
| `pgs3.rotate_credential(p_access_key text, p_new_secret text)` | `boolean` | — | 仅运维人员。轮换已有密钥的签名 Secret。 |
| `pgs3.set_credential_role(p_access_key text, p_role_name name)` | `boolean` | — | 仅运维人员。将 Access Key 重新绑定到其他无特权租户角色。 |
| `pgs3.set_credential_enabled(p_access_key text, p_enabled boolean)` | `boolean` | — | 仅运维人员。暂停或重新启用某个 Access Key。 |
| `pgs3.delete_credential(p_access_key text)` | `boolean` | — | 仅运维人员。删除指定 Access Key。 |
| `pgs3.start()` | `boolean` | — | 仅运维人员。为当前数据库拉起动态工作池。 |
| `pgs3.stop()` | `boolean` | — | 仅运维人员。停止当前数据库的动态工作池。 |
| `pgs3.extension_version()` | `text` | — | 查询当前数据库已安装的 `pgs3` SQL 目录版本。 |
| `pgs3.worker_state` | table | — | 查看 launcher、GC 和 HTTP 工作进程的运行状态、监听地址和心跳。 |
| `pgs3.stats` | view | — | 查看聚合后的 HTTP 请求数、错误数、延迟分桶、传输字节及待清理积压。 |
| `pgs3.gc_pending_uploads(p_max_age interval, p_limit integer)` | `bigint` | — | 仅运维人员。分批清理超期且租约已失效的未完成上传记录。 |
| `pgs3.gc_blobs(p_limit integer)` | `bigint` | `1000` | 仅运维人员。分批回收零引用的孤立物理块。 |
{.fields meta="type default"}

## SQLSTATE 与 S3 错误码映射 {#errors}

| SQLSTATE | HTTP | S3 错误码 |
| --- | --- | --- |
| `P3B01` | 404 | `NoSuchBucket` |
| `P3K01` | 404 | `NoSuchKey` / `NoSuchVersion` |
| `P3U01` | 404 | `NoSuchUpload` |
| `P3C01` | 412 | `PreconditionFailed` |
| `P3N01` | 304 | `NotModified`（无 XML 响应体） |
| `P3R01` | 416 | `InvalidRange` |
| `P3E01` | 409 | `BucketAlreadyExists` |
| `P3F01` | 409 | `BucketNotEmpty` |
| `P3H01` | 400 | `BadDigest` |
| `P3P01` | 400 | `InvalidPart` / `InvalidPartOrder` / `EntityTooSmall` |
| `P3S01` | 400 | `EntityTooLarge` |
| `42501` | 403 | `AccessDenied` |
| `25006` | 503 | `ServiceUnavailable`（备库只读） |
| `57014` | 503 | `SlowDown`（语句超时） |
| `0A000` | 501 | `NotImplemented` |
| 其他 | 500 | `InternalError` |

当诊断 DETAIL 携带白名单内的 `pgs3.error=<错误码>` 时，服务端优先采用该细分错误码（如 `NoSuchVersion`、`InvalidBucketName`、`EntityTooSmall`）。`HEAD` 与 `304` 响应不附带 XML 错误体。完整的协议与 SQL 映射细则见[规格：S3 API 与 SQL 语义映射](/zh/spec/pgs3/api-sql-mapping/)。
