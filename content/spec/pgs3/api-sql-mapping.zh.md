---
title: "S3 API 与 SQL 语义映射"
description: "对照每个 S3 操作的 SQL 入口、事务边界、锁和错误返回。"
weight: 50
icon: fa-solid fa-right-left
source_link: "https://github.com/pgsty/pgs3/blob/v0.1.2/docs/api-sql-mapping.md"
---

适用版本：pgs3 0.1.2。[查看 v0.1.2 标签中的原文](https://github.com/pgsty/pgs3/blob/v0.1.2/docs/api-sql-mapping.md)。文中的运行清单路径用于定位原始验收记录。发布标签收录了复核后的汇总，原始运行产物另行保存。

## 范围与映射原则 {#status-and-rule}

HTTP 层将协议请求转换成 SQL 调用。加锁、条件判断、版本、引用计数和租户语义都由 SQL 实现，不应在 Rust 中另写一套。下表区分了源码已实现的行为与用真实客户端验证过的行为，实测依据另行列出。

截至 2026-08-31，核验结果如下。

- 桶、对象、列表、版本和分段上传所需的 SQL 函数及 HTTP 路由分别实现在 `sql/bootstrap.sql` 和 `src/s3/` 中。
- `pgs3.sha256`、流式摘要辅助函数、`pgs3.start` 和 `pgs3.stop` 均为 pgrx 的 Rust 函数；动态 `start()` 针对调用方的当前数据库。
- 以软件包安装的 PG17、PG18 均通过 HTTP 冒烟测试，覆盖请求头及查询参数 SigV4、完整哈希和无符号载荷、两种必需的 aws-chunked 模式、S3 XML、RLS 角色切换与指标。
- PG17 完整矩阵通过了 AWS CLI `s3api` 和 `s3`、100 MiB 分段上传、rclone、boto3、DuckDB 及真正的 s3fs FUSE 挂载。两版客户端运行记录为 `clients-pg17-72577`（`artifacts/acceptance/20260831T064443Z-clients-pg17-72577/manifest.json`）和 `clients-pg18-71442`（`artifacts/acceptance/20260831T064421Z-clients-pg18-71442/manifest.json`）。
- 选定的 195 项 Ceph 用例覆盖桶、对象、列举、版本、分段上传和校验和，全部通过，失败、错误和跳过均为零。见 `ceph-s3-tests-pg17-74469`（`artifacts/acceptance/20260831T064550Z-ceph-s3-tests-pg17-74469/manifest.json`）。
- 七个固定异常样本覆盖请求头、XML、请求体及分块编解码。测试通过，postmaster 和 HTTP 工作进程的身份保持稳定。
- 最终 PG18 镜像通过已打包扩展的 SQL 语义、冒烟、并发及 HTTP 运行时验收。

## 路由选择 {#route-selection}

路径式路由依次根据 HTTP 方法、查询参数和请求头判定操作。`?delete`、`?uploads`、`?uploadId`、`?partNumber`、`?versions`、`?location`、`?versioning` 等参数按**是否存在**判断，空值也算存在。通过 `x-amz-copy-source` 区分 CopyObject 与 PutObject。

桶名、键、令牌、版本、ETag、元数据和 XML 文本均不得拼接到 SQL。完成身份验证并执行 `SET LOCAL ROLE` 后，在有界事务内使用参数化 SPI 调用。

## 桶 API {#bucket-apis}

| S3 操作 | HTTP 判定条件 | SQL 语义调用 | 实现状态与实测依据 | 尚待完成或范围边界 |
| --- | --- | --- | --- | --- |
| ListBuckets | `GET /` | `pgs3.list_buckets()` | SQL、HTTP、双租户冒烟、必需客户端及选定 Ceph 用例均通过。 | 本期不提供从桶策略或 ACL 推导的所有者字段。 |
| CreateBucket | `PUT /{bucket}`，无对象键或复制请求头 | `pgs3.create_bucket(name, config)` | 无效名称、us-east-1 下同一所有者重复创建的幂等性、跨所有者重名以及 50 路同名并发均通过。 | 第一阶段仅支持所配置的区域。 |
| DeleteBucket | `DELETE /{bucket}`，无对象键 | `pgs3.delete_bucket(name)` | 空桶、非空桶及桶不存在的行为通过客户端和 Ceph 测试。按 D023，若桶中只有待完成上传则原子中止上传并删桶。 | 目录桶行为超出范围。 |
| HeadBucket | `HEAD /{bucket}` | `pgs3.head_bucket(name)` | 成功、桶不存在及跨租户不可见的用例均通过。 | 不提供虚拟主机式路由。 |
| GetBucketLocation | `GET /{bucket}?location` | `pgs3.get_bucket_location(name)` | AWS `s3api` 通过；us-east-1 返回与 AWS 兼容的空位置约束。 | 尚未定义非默认区域的配置方式。 |
| GetBucketVersioning | `GET /{bucket}?versioning` | `pgs3.get_bucket_versioning(name)` | AWS `s3api` 与版本管理测试均通过，版本管理始终为 `Enabled`。 | 不支持暂停版本管理或切换到 null 版本。 |

桶操作通过映射的操作角色和 `pg_has_role(..., owner, 'USAGE')` 进行授权检查。目标位置或区域也参与 SigV4 凭证范围校验，其配置方式尚未定义。

## 对象 API {#object-apis}

| S3 操作 | HTTP 判定条件 | SQL 语义调用 | 实现状态与实测依据 | 尚待完成或范围边界 |
| --- | --- | --- | --- | --- |
| PutObject | `PUT /{bucket}/{key}`，无复制请求头和 uploadId | 符合直接写条件且不超过 `min(inline_threshold,64 KiB)` 时调用 `pgs3.put(...)`；其他情况先 `begin_upload`，各块由工作进程确认并独立提交，最后比对完整清单并发布。 | PG17/18 客户端与 PG17 Ceph 用例均验证直接和分阶段两条路径。阈值边界、上限以及跨 SIGHUP 的设置快照测试通过。最终以默认 4 MiB 分块测得 8 MiB PUT 为 167.894 MiB/s，达到指标。 | 不同大小的请求同时有多项错误时，返回顺序见 D026。小对象性能仍未达标。 |
| GetObject | `GET /{bucket}/{key}`，无 multipart 判定参数 | `pgs3.get(...)`；范围读取使用 `pgs3.head(...)` 加 `pgs3.get_range(...)`，或按区段读取 | 客户端、范围和日期条件、删除标记、崩溃恢复、备库读取及选定 Ceph 用例均通过。 | 完整 GET 仍会物化一份 SQL `bytea` 和一份 Rust `Vec`，尚需有界响应游标。本期不支持多范围读取。 |
| HeadObject | `HEAD /{bucket}/{key}` | `pgs3.head(...)` | 条件请求、零字节对象、删除标记响应头、客户端及选定 Ceph 用例均通过。 | 其他可选校验和算法见 D024。 |
| DeleteObject | `DELETE /{bucket}/{key}`，无 uploadId | `pgs3.delete(bucket, key, version_id)` | 删除当前版本、生成删除标记或显式指定版本的语义均通过 SQL、客户端和选定 Ceph 测试。 | 版本管理始终开启。 |
| DeleteObjects | `POST /{bucket}?delete` | 可指定版本的 `pgs3.delete_many(...)` | 有界批处理保持次序、具备幂等性并识别版本，通过 AWS CLI 及选定 Ceph 测试。 | 每批最多 1,000 项。 |
| CopyObject | `PUT /{dst_bucket}/{dst_key}` 并带 `x-amz-copy-source` | `pgs3.copy(...)` | 复用规范 blob。元数据指令、条件、版本、自复制规则及不泄露其他租户信息的行为通过选定 Ceph 测试。 | 本期不支持 UploadPartCopy。 |

### 现有对象 SQL 接口 {#present-object-sql-signatures}

源码中的主要调用签名如下。

```sql
pgs3.put(
    bucket text, key text, body bytea,
    content_type text default 'application/octet-stream',
    meta jsonb default '{}',
    if_none_match text default null,
    if_match text default null,
    checksum_sha256 bytea default null
) returns pgs3.object_info

pgs3.head(
    bucket text, key text, version_id bigint default null,
    if_match text default null, if_none_match text default null
) returns pgs3.object_info

pgs3.get(对象标识和 ETag 条件参数同上方的 pgs3.head)
    returns pgs3.object_data

pgs3.get_range(
    bucket text, key text, start bigint, end bigint default null,
    version_id bigint default null,
    if_match text default null, if_none_match text default null
) returns bytea

pgs3.delete(bucket text, key text, version_id bigint default null)
    returns pgs3.delete_result

pgs3.delete_many(bucket text, keys text[])
    returns setof pgs3.delete_result

pgs3.delete_many(bucket text, keys text[], version_ids bigint[])
    returns setof pgs3.delete_result

pgs3.copy(
    source_bucket text, source_key text,
    destination_bucket text, destination_key text,
    source_version_id bigint default null,
    content_type text default null, meta jsonb default null,
    if_none_match text default null, if_match text default null,
    source_if_match text default null
) returns pgs3.object_info
```

客户端传入的校验和只用于比对。`put` 先对收到的请求体计算 SHA-256，并在服务端计算单次上传的 MD5 ETag。

### 条件与范围请求 {#conditional-and-range-translation}

写入条件 `If-None-Match: *` 及目标对象的 `If-Match` 必须传入取得键锁的同一个语义函数。先单独执行 `head` 再 `put` 会产生竞争。HTTP 将 SQL 语义层的前置条件失败映射为 412。

HTTP 读取适配层解析通配符、实体标签列表与 HTTP 日期，按 RFC 规定依次应用 `If-Match`、`If-None-Match`、`If-Modified-Since`、`If-Unmodified-Since` 和 `If-Range`。原子写条件仍在持锁 SQL 变更中处理。这里已验证的是规定的 `If-None-Match: *` 和单个精确 `If-Match` 值，包括选定 Ceph 成功与失败用例。不应为固定测试集排除的非 AWS 通配符或任意标签变体增加无锁预读。

`get_range` 接受从零起算、两端均包含的范围，末端可为 NULL。HTTP 适配层解析一个 `bytes=` 范围，按对象大小换算后缀范围，返回 `Content-Range`、`Accept-Ranges` 和正确长度；不可能满足的范围返回 416。多范围行为须单独做兼容测试，不能意外创建大小不受控的 multipart 响应。

## 列表与版本 {#listing-and-versions}

| S3 操作 | HTTP 判定条件 | SQL 语义调用 | 实现状态与实测依据 | 尚待完成或范围边界 |
| --- | --- | --- | --- | --- |
| ListObjects V1 | `GET /{bucket}`，未指定 `list-type=2` 或其他子资源 | `pgs3.list_objects_v1(bucket,prefix,delimiter,marker,max_keys)` | AWS CLI、s3fs 和选定的 Ceph 排序、前缀、分隔符、编码及分页用例均通过。 | 不支持 Ceph 专有的 `allow-unordered`。 |
| ListObjectsV2 | `GET /{bucket}?list-type=2` | `pgs3.list_objects_v2(bucket,prefix,delimiter,start_after,continuation_token,max_keys)` | 客户端、崩溃与备库、Ceph 编码、分页、零条目页及百万键规模测试均通过。 | 续传令牌仍需增加真实性校验。 |
| ListObjectVersions | `GET /{bucket}?versions` | `pgs3.list_versions(bucket,prefix,delimiter,key_marker,version_id_marker,max_keys)` | 版本、删除标记、分页、特殊名称、复制及选定的 Ceph 并发测试均通过。 | 暂停版本管理超出范围。 |

`pgs3.list(...)` 是 V2 形式的公共底层接口。它用过程化索引跳转获取公共前缀，避免完整扫描再做 DISTINCT。返回的 `list_entry` 每行代表对象（设置 `key`）或公共前缀（设置 `common_prefix`），并携带下一次索引定位的令牌。

当前续传令牌是 base64 编码的 JSON，解析时核对桶、前缀和分隔符，但**不验证真实性**，因而定位状态不具备防篡改保证。D014 要求实现带版本且能检测篡改的令牌。遇到满页，适配层会在相同的桶和 RLS 边界内多探查一行，确认已无下一行便清除末尾令牌。显式 `max-keys=0` 返回空页，标记为未截断，也不带续传字段。

百万键 SQL 测试的两项延迟都达标。普通 LIST 为 2.358 ms，带分隔符的 LIST 为 9.487 ms，后者返回 1,000 个前缀、访问 5,139 个共享块。见 `scale-pg17-90791`（`artifacts/acceptance/20260831T065441Z-scale-pg17-90791/manifest.json`）。这些是单次 SQL 执行的结果，重复测量的分布及走 HTTP 路由的规模测试仍须另做。

## 版本相关的 SQL 专属操作 {#version-only-sql-operations}

即使第一阶段的 S3 接口没有独立的 HTTP 扩展路由，以下操作仍属于 SQL 接口。

| 操作 | SQL 调用 | 当前状态 | 说明与差距 |
| --- | --- | --- | --- |
| 恢复旧版本 | `pgs3.restore(bucket,key,version_id,if_match)` | 已实现并通过 SQL 测试 | 新建一个引用所选规范内容的最新版本，历史记录保持不变。HTTP restore 是 pgs3 的扩展路由，不承担 AWS 归档取回服务的语义。 |
| 桶分叉 | `pgs3.fork_bucket(source,destination,config)` | 已实现，10 万对象的内容共享及后续独立性通过，最终镜像耗时未达标 | 用物化 DML CTE 复制最新元数据和 blob ID，并批量更新引用计数，blob 的 fillfactor 为 80。最终镜像耗时 1944.071 ms。相同最终源码此前在另一镜像上测得 865.495 ms，说明存在波动和优化空间。 |

版本 ID 在 HTTP 中以十进制字符串传递，客户端应视为不透明值。普通 GET/LIST 隐藏最新版本为删除标记的对象。显式 GET/HEAD 删除标记版本时，返回与 S3 兼容的缺失或删除状态及 `x-amz-delete-marker` 和版本响应头。选定的 Ceph 删除标记用例已通过。

## 分段上传与暂存 {#multipart-and-pending-uploads}

| S3 操作 | HTTP 判定条件 | SQL 语义调用 | 实现状态与实测依据 | 尚待完成或范围边界 |
| --- | --- | --- | --- | --- |
| CreateMultipartUpload | `POST /{bucket}/{key}?uploads` | `pgs3.begin_upload(..., multipart => true, ...)` | 必需客户端及选定 Ceph 的创建、覆盖和校验和用例通过。 | 非 SHA 最终校验和的差距见 D024。 |
| UploadPart | `PUT ...?partNumber=N&uploadId=U` | 反复用独立事务调用 `pgs3.put_chunk(...)`，再调用 `pgs3.complete_part(...)`，读取请求体期间续租 | AWS CLI 将 100 MiB 分成 13 段上传，上传段替换、校验及选定 Ceph 用例均通过。 | 会验证传入的逐段校验和；非 SHA 摘要尚未保留供最终组合。 |
| CompleteMultipartUpload | `POST ...?uploadId=U` | `pgs3.complete_multipart_upload(...)` | 准确核对 13 段 ETag、下载内容、rclone，并通过选定的 SHA256 `COMPOSITE` Ceph 用例。 | 已消费的上传 ID 返回 `NoSuchUpload`，不保留供重复完成请求返回成功的回执。 |
| AbortMultipartUpload | `DELETE ...?uploadId=U` | `pgs3.abort_upload(...)` | 上传存在和不存在两种情况通过选定 Ceph 用例。 | 没有独立的目录桶语义。 |
| ListParts | `GET ...?uploadId=U` | `pgs3.list_parts(...)` 加 HTTP 分页 | PG17 和 PG18 客户端矩阵都通过了绑定目标的授权检查，以及 boto3 连续读取两页的测试。 | 尚无独立的备库 ListParts 运行测试。 |

底层生命周期也支持以流式方式处理非 multipart 的 PutObject。

```sql
pgs3.begin_upload(...) returns uuid
pgs3.renew_upload(upload_id) returns timestamptz
pgs3.put_chunk(upload_id, seq, data, part_number default 0,
               checksum_sha256 default null) returns bigint
pgs3.complete_upload(upload_id, parts default null, part_etags default null,
                     checksum_sha256 default null) returns pgs3.object_info
pgs3.abort_upload(upload_id) returns boolean
```

每次 `put_chunk` 必须由工作进程独立提交；放进同一个外层 SQL 事务会破坏崩溃隔离并重新引入长事务。只有最后的 `complete_upload` 才发布对象、切换最新版本并变更引用计数。`upload_id` 同时标识上传尝试及租约。每次持锁操作会将 `lease_expires_at` 延后五分钟，完成或中止时删除。HTTP 工作进程读请求体期间若未提交块，60 秒后便需续租，下次收到数据时调用绑定目标的 `renew_upload(bucket,key,upload_id,require_multipart)` 并提交；块提交会重置计时。续租返回绝对截止时间。尝试不存在、未授权、非 pending 或目标不一致时返回 `P3U01` / `NoSuchUpload`。

公开 SQL 接口在 PostgreSQL 或 Rust 摘要辅助函数内读取传入或存储的字节、计算哈希，保证服务端权威性。D027 只针对非 multipart HTTP PutObject 增加内部 `_worker_put_chunk(actor,...,body,server_sha256)` 与 `_worker_complete_upload(actor,...,server_sha256,server_md5,server_size, chunk_blob_ids,chunk_sizes)`。每块调用同时接收摘要及对应的 `bytea`，以受信工作进程的权限创建或复用规范 blob，并返回实际提交的 ID 和大小。完成时锁定上传，核对有序数组、序号连续及总长后，才可采用整对象摘要。函数撤销 PUBLIC，仅授予配置的服务角色，并校验会话身份以及对操作角色仅 SET 的成员资格。UploadPart 仍使用公开的 `put_chunk`，完成时照常回读。

固定 `Content-Length` 的数据以借用的分帧切片传给适配层；分阶段缓冲区随实际接收逐渐增长，每次 SPI 返回后复用整块内存。始终累计 SHA-256 和 ETag MD5；只有获准的请求头或尾部字段声明时才初始化 SHA-1、CRC32、CRC32C、CRC64NVME。AArch64 启用固定版本 SHA-2 的汇编后端。HTTP chunked 和 aws-chunked 仍保留各自持有的校验缓冲区。

软件包提供 Rust 实现的 `hash_upload_part` 和 `hash_blob_sequence`，发布区段元数据，无需复制最终载荷行。纯 SQL 回退路径的临时哈希输入仍限制为 128 MiB。打包版用 Rust 辅助函数完成了 100 MiB 客户端流程，ETag 与端到端内容均准确匹配。

multipart 协商的 SHA256 与整个规范内容的 SHA-256 用途不同。服务端校验已保存的各段 SHA256，将 `base64(SHA256(concat(raw_part_sha256)))-N` 以 `COMPOSITE` 类型发布。当前接受自动选择 CRC32 或 CRC64 系列，但不会回显或保存最终校验和；UploadPart 实际携带的校验和仍会验证。该暂定兼容策略与非 SHA 完整组合所需工作见 D024。

## 预签名 URL {#presigned-urls}

| S3 操作 | HTTP 形式 | SQL 映射 | 当前状态与证据 |
| --- | --- | --- | --- |
| 预签名 GET | `GET object`，通过 `X-Amz-*` 查询参数认证 | 与请求头签名 GET 相同的 `head/get/get_range` 调用 | 已实现，有效、过期及跨租户请求通过 PG17 冒烟测试。 |
| 预签名 PUT | `PUT object`，通过 `X-Amz-*` 查询参数认证 | 与请求头签名 PUT 相同的暂存或 `put` 语义 | 已实现，有效请求体及内容被修改后对象不可见的用例通过。 |

预签名改变的是认证方式，授权仍走相同路径。凭证必须启用，有效期、作用域及签名均须通过检查，随后应用映射角色的 RLS 和 GRANT 可见范围。通过验证的 URL 不能换用其他方法、路径或查询参数。

## 管理与维护 SQL {#administrative-and-maintenance-sql}

| 函数 | 当前状态与证据 | 预期权限与状态 |
| --- | --- | --- |
| `pgs3.extension_version()` | 0.1.1 新增的 SQL 函数 | PUBLIC 可以调用的 STABLE 目录查询，读取 `pg_extension.extversion`，反映数据库目录版本，与已加载动态库版本分开。 |
| `pgs3.start()` | 已有 Rust 函数，经过 PG17 HTTP 冒烟验证 | 仅供运维人员控制动态启动进程，针对当前库并等待启动完成。安装收尾 SQL 撤销 PUBLIC。 |
| `pgs3.stop()` | 已有 Rust 函数 | 仅供运维人员使用；在当前数据库发现启动进程及子进程，无需依赖当前后端的私有句柄。仍宜补充独立的跨会话生命周期验证。 |
| `pgs3.sha256(bytea)` | 已有 Rust 函数 | 用于服务端权威哈希的不可变函数；对完整 bytea 求哈希仍要一次性取得输入。 |
| `pgs3.gc_pending_uploads(max_age,limit)` | 已有 SQL 实现 | 显式撤销 PUBLIC。仅清理早于 `max_age` 且租约已过期的待完成行，通过 `FOR UPDATE SKIP LOCKED` 分批认领，并限制每批大小。 |
| `pgs3.gc_blobs(limit)` | 已有 SQL 实现 | 显式撤销 PUBLIC。用 SKIP LOCKED 分批删除零引用项；该项在此条记录中尚未经竞争测试。 |
| 凭证创建、轮换、角色变更、启用及删除 API | 已有 SQL 函数，HTTP 测试使用 `create_credential` | 仅运维人员可调用，已撤销 PUBLIC。函数返回布尔值，永不返回秘密密钥；必须妥善保护备份。 |
| `pgs3.stats` | 查询工作进程状态及有界操作计数器的 SQL 视图 | PG17 冒烟验证了请求数、错误、字节数、在途请求、累计延迟直方图、心跳及工作进程状态。备库不记录需要写表的请求指标。 |
| `_worker_set_actor`, `_worker_put_chunk`, `_worker_complete_upload` | 0.1.1 新增的 SQL 工作进程接口 | 已撤销 PUBLIC，只动态授予配置的受限服务角色。准确比对清单，可防止独立短事务替换某一块后仍使用旧的整对象摘要完成封存。 |

安装 DDL 显式撤销 PUBLIC 对以 `_` 开头的内部函数和两个 GC 函数的权限。表与序列也撤销 PUBLIC。租户语义 API 保留 PostgreSQL 默认的 EXECUTE PUBLIC，因此有 CONNECT 的角色可创建自己的桶，现有桶仍由成员关系和 RLS 隔离（D021）。需在已安装目录中核实全部授权，并分别将 `start`、`stop` 及凭证维护限制给运维人员。

## SQL 返回值与协议字段 {#sql-result-types-to-protocol-values}

| SQL 类型或字段 | S3 表示 |
| --- | --- |
| `bucket_info.name` | `<Name>` 或路由中的桶 |
| `bucket_info.created_at` | ISO-8601 格式的 `<CreationDate>` |
| `object_info.version_id bigint` | 十进制 `x-amz-version-id` / `<VersionId>` 字符串 |
| `object_info.etag` | 按协议要求为 HTTP `ETag` 和 XML `<ETag>` 加引号 |
| `object_info.sha256 bytea` | 内部或服务端校验和，只在对应 S3 校验头要求时编码 |
| `object_info.meta jsonb` | 经验证的 `x-amz-meta-*` 请求头，不暴露内部 JSON 字段 |
| `list_entry.key` | 经 XML 转义的键，支持 `encoding-type=url` 时可按需进行 URL 编码 |
| `list_entry.common_prefix` | XML 的 `<CommonPrefixes><Prefix>` 条目 |
| `delete_result` | DeleteObjects XML 中的 `<Deleted>` 或逐项 `<Error>` |
| `part_info.etag` | UploadPart/ListParts 中带引号的 ETag |

XML 转义和 URL 编码应分别处理，不能将原始键、错误信息或元数据直接插入 XML。

## 预期 SQLSTATE 到 S3 错误的映射 {#expected-sqlstate-to-s3-mapping}

HTTP 层按稳定的语义错误标识映射，不根据任意英文错误文本猜测。原规格记录的 SQLSTATE/DETAIL 如下。

| SQLSTATE | 语义 | HTTP / S3 映射 |
| --- | --- | --- |
| `P3B01` | 桶不存在或不可访问 | 404 `NoSuchBucket` |
| `P3K01` | 键、版本或作为源的标记不存在 | 404，由白名单内的 `pgs3.error` DETAIL 标识选择 `NoSuchKey` 或 `NoSuchVersion` |
| `P3C01` | ETag 或写入前置条件失败 | 412 `PreconditionFailed` |
| `P3N01` | 条件读取表明未修改 | 304，无 XML 响应体 |
| `P3R01` | 范围无效或无法满足 | 416 `InvalidRange` |
| `P3E01` | 桶名冲突 | 409，原设计按所有者可见性区分 `BucketAlreadyExists` / `BucketAlreadyOwnedByYou` |
| `P3F01` | 桶非空 | 409 `BucketNotEmpty` |
| `P3H01` | 服务端与客户端摘要不一致 | 400 `BadDigest` |
| `P3P01` | 上传段无效、顺序错误或过小 | 400，按白名单内的 DETAIL 标识选择 `InvalidPart`、`InvalidPartOrder` 或 `EntityTooSmall` |
| `P3U01` | 上传缺失或无效 | 404 `NoSuchUpload` |
| `P3S01` | 超出大小限制 | 400 `EntityTooLarge` |
| `42501` | PostgreSQL 权限或 RLS 拒绝 | 403 `AccessDenied`，不返回 SQL 细节 |
| `25006` | 只读事务或正在恢复 | 503 `ServiceUnavailable`，说明当前备库只读 |
| 超时或取消 | 语句、恢复或客户端超时 | 按原因返回受控的 503/500 类 S3 错误，禁止泄露查询文本 |
| 未预期的 `XX...` 或 panic | 损坏或内部故障 | 500 `InternalError`，记录请求 ID，详细信息脱敏 |

共享 SQLSTATE 现在同时携带白名单内的常量 `pgs3.error=<Code>` DETAIL 标识，即使 pgrx 粗分类变成 `XX000`，该标识仍可跨边界保留。新增错误也须遵循此约定，不能嵌入请求数据。错误响应体使用 S3 XML 的 `Code`、`Message`、`Resource` 和 `RequestId`；HEAD 或 304 等按协议无响应体的情形除外。

## 事务映射 {#transaction-mapping}

| 请求类别 | 数据库事务边界 |
| --- | --- |
| 桶元数据、HEAD、DELETE、复制、列表与版本操作 | 每请求一个事务，执行 `SET LOCAL ROLE` 并设置语句超时 |
| SQL 便捷接口 `put(bytea)` | 一个事务，适合请求体有界的情形及测试 |
| 符合上限的直接 PutObject | 认证后在数据库事务外缓冲并校验不超过 `min(inline_threshold,64 KiB)` 的载荷，再用一次原子 `pgs3.put` 事务发布 |
| 流式 PutObject | 先 `begin_upload`，每个经工作进程确认的整块独立提交。最后一个事务写入缓冲中的末块，锁定上传、准确核对有序 `(blob_id,size)` 清单，随后发布。公开 SQL 完成接口仍重新计算哈希 |
| 流式 UploadPart | 每块独立提交，段元数据另行完成 |
| CompleteMultipartUpload | 一个最终语义事务。Rust 摘要辅助函数按序读取区段计算哈希，SQL 回退路径有显式大小上限 |
| GET / 范围读取 | 一个读事务。完整 GET 物化一份 SQL `bytea` 和一份 Rust `Vec`，范围读限制所选切片的大小；仍需流式游标 |

块提交后若校验和、签名或请求体出错，只允许中止或遗留待完成记录，对象不能可见。GC 稍后回收遗留状态。工作进程复用 SPI 或连接状态前必须回滚失败的请求事务。

当请求体校验和目标访问同时有错时，两条 PutObject 路径的返回次序有意不同。直接 PUT 可能在首次查询桶、RLS 或键之前返回请求体或校验和错误；分阶段 PUT 可能先返回 `begin_upload` 的目标错误。两条路径都核验全部数据，并在原子 SQL 修改中决定可见性和条件，见 D026。

## 扩展版本迁移 {#extension-version-transition}

当前直接安装版本为 0.1.2。随包的 `pgs3--0.1.0--0.1.1.sql` 新增目录版本查询及工作进程封存接口，更新受影响的语义函数和辅助函数，重新授予凭证映射所需的 SET-only 成员资格，并为自定义受限服务角色授予必要的运行时 ACL。0.1.1 → 0.1.2 保留这些定义。`tests/upgrade/run.sh` 在一次性软件包镜像中临时装入经校验的固定 0.1.0 样本，创建内联、分块、multipart、复制、分叉、恢复、删除标记、待完成上传及跨租户数据，依次执行两次升级，最后与直接安装 0.1.2 的目录和行为对照。

## 每项映射的验收证据 {#completion-evidence-for-this-mapping}

上表中的每一项须在以下四个层次全部落实。

1. 已安装 SQL 函数的回归测试，覆盖错误和并发竞争路径。
2. HTTP 路由、SigV4 和 XML 集成测试。
3. 至少一种规定的真实客户端或 Ceph s3-tests 用例。
4. 本文同步记录实现状态，确认该项没有尚未解决的差距。

如果 HTTP 层自行拼出响应，跳过了规定的 SQL 操作，就没有达到 SQL 优先的设计要求。
