---
title: "SQL、版本控制与多租户"
linkTitle: "SQL 与多租户"
description: "发挥 pgs3 相对传统对象存储的独特优势：在同一 SQL 事务中写入业务行与对象、一键恢复历史版本、零字节复制分叉整个桶，以及基于 PostgreSQL RLS 的原生多租户隔离。"
weight: 30
icon: fa-solid fa-users-gear
aliases:
  - /zh/docs/pgs3/usage/sql/
  - /zh/docs/pgs3/usage/tenants/
  - /zh/docs/pgs3/architecture/
---

对外部 S3 客户端而言，`pgs3` 是一个标准对象存储端点；而在数据库内部，同一批桶和对象可以直接通过 SQL 函数读写。这带来了独立对象存储难以实现的四项能力：跨表原子事务、无损版本恢复、零字节复制桶分叉，以及原生行级安全（RLS）多租户隔离。

## 存储布局与去重机制 {#storage}

<a id="request"></a>
<a id="concurrency"></a>

理解下面三条底层机制，就能准确预判 `pgs3` 各种操作的开销：

- **按 SHA-256 内容寻址去重（`pgs3.blob`）**：每个非删除对象版本都指向一份以 SHA-256 为主键的物理内容块。重复上传相同字节，或执行对象复制、版本恢复、桶分叉时，只增加引用计数，不复制物理载荷。
- **内联与分块两级存储**：不超过 `pgs3.inline_threshold`（默认 64 KiB）的小内容直接内联保存在 `pgs3.blob`；更大的内容按 4 MiB（`pgs3.chunk_size`）切分存入 16 个哈希分区表 `pgs3.chunk`；分段上传完成后通过有序的 `pgs3.blob_extent` 拼接，无需重新拷贝各段字节。
- **短事务并发控制**：同一个键的并发写入会串行持锁，确保 `If-None-Match` / `If-Match` 条件校验和版本发布具备原子性。流式上传按块分别在短事务中提交，在最终提交发布之前对其他读者完全不可见。

完整的架构设计、表结构与决策记录可查阅规格：[系统设计](/zh/spec/pgs3/design/)、[存储结构](/zh/spec/pgs3/schema/)、[架构决策记录](/zh/spec/pgs3/decisions/)。

## 1. 业务行与对象在同一事务中提交 {#transactional}

使用独立对象存储时，最常见的故障是“文件已经传上去了，数据库事务却回滚了”，留下大量孤儿对象。在 `pgs3` 里，业务记录和对象内容共享同一个 PostgreSQL 事务。

假设已按[多租户与凭据管理](#tenants)创建了无特权租户角色 `tenant_app`：

```sql
CREATE TABLE app_reports (
    report_id   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title       text NOT NULL,
    bucket_name text NOT NULL,
    object_key  text NOT NULL,
    version_id  bigint NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now()
);
GRANT INSERT, SELECT ON app_reports TO tenant_app;

BEGIN;
SET LOCAL ROLE tenant_app;

SELECT pgs3.create_bucket('reports');

WITH uploaded AS (
    SELECT *
    FROM pgs3.put(
        'reports',
        '2026/q4-summary.json',
        convert_to('{"revenue":1280000,"currency":"USD"}', 'UTF8'),
        'application/json',
        '{"author":"billing"}'::jsonb
    )
)
INSERT INTO app_reports (title, bucket_name, object_key, version_id)
SELECT 'Q4 财务汇总', 'reports', u.key, u.version_id
FROM uploaded AS u
RETURNING report_id, bucket_name, object_key, version_id;

COMMIT;
```

```text
 report_id | bucket_name |      object_key      | version_id
-----------+-------------+----------------------+------------
         1 | reports     | 2026/q4-summary.json |          1
```

只要 `COMMIT` 前任一步骤报错回滚，`app_reports` 中的记录与 `pgs3` 里的对象会一起撤销。一旦提交成功，使用 `tenant_app` 凭据的任意 S3 客户端（如 `mc` 或 `rclone`）即可立即读到 `reports/2026/q4-summary.json`。

## 2. 版本控制与无损回滚 {#versioning}

<a id="example"></a>

每次覆盖写入都会生成一个单调递增的 `version_id`，每次普通删除都会插入删除标记。调用 `pgs3.restore()` 可以把任意历史版本重新发布为最新当前版本——它通过追加一条指向历史 SHA-256 块的新版本记录实现恢复，完整保留历史审计轨迹。

```sql
BEGIN;
SET LOCAL ROLE tenant_app;

-- 写入 v1，并在 psql 中记录版本号
SELECT (pgs3.put('reports', 'prompts/system.txt', convert_to('v1: strict mode', 'UTF8'))).version_id
    AS v1_id \gset

-- 覆盖写入有问题的 v2
SELECT (pgs3.put('reports', 'prompts/system.txt', convert_to('v2: broken prompt', 'UTF8'))).version_id;

-- 把 v1 恢复为最新当前版本（生成指向 v1 内容块的 v3）
SELECT version_id, size, etag
FROM pgs3.restore('reports', 'prompts/system.txt', :v1_id);

-- 验证当前读取结果已回到 v1
SELECT convert_from((pgs3.get('reports', 'prompts/system.txt')).body, 'UTF8') AS current_body;

COMMIT;
```

```text
 current_body
-----------------
 v1: strict mode
```

如果担心回滚前有其他并发写入，可以传入 `p_if_match => '<当前 ETag>'` 作为乐观锁条件。在 HTTP 侧，`pgs3` 也提供了扩展路由 `POST /{bucket}/{key}?restore&versionId={id}` 执行相同语义。

## 3. 零字节复制的桶分叉 {#fork}

`pgs3.fork_bucket()` 会创建一个全新的目标桶，把源桶中所有键的最新状态（含删除标记）复制过去。由于底层物理载荷通过引用计数共享，大对象的字节不会被重复拷贝，分叉之后两个桶的读写又完全独立。

这个能力非常适合 **AI Agent 实验分支**、**发布前预演快照** 或 **可复现的评测数据集克隆**：

```sql
BEGIN;
SET LOCAL ROLE tenant_app;

-- 将 reports 桶的最新状态分叉为一个独立的实验桶
SELECT pgs3.fork_bucket('reports', 'reports-exp-42') AS copied_entries;

-- 在实验桶中自由修改对象
SELECT pgs3.put('reports-exp-42', 'prompts/system.txt', convert_to('experiment prompt', 'UTF8'));

-- 验证源桶内容完全不受影响
SELECT 'source' AS side, convert_from((pgs3.get('reports', 'prompts/system.txt')).body, 'UTF8') AS body
UNION ALL
SELECT 'fork',   convert_from((pgs3.get('reports-exp-42', 'prompts/system.txt')).body, 'UTF8');

COMMIT;
```

```text
  side  |       body
--------+-------------------
 source | v1: strict mode
 fork   | experiment prompt
```

使用时注意两条边界：
- 目标桶必须尚不存在。
- 分叉虽然共享大对象物理字节，但仍会为每个最新对象插入元数据行、更新索引并产生对应规模的 WAL（详见[性能参考与边界](/zh/docs/pgs3/performance/)）。

## 4. 多租户隔离与凭据管理 {#tenants}

<a id="roles"></a>
<a id="keys"></a>
<a id="audit"></a>

### 租户隔离模型

`pgs3` 严格区分**运行服务身份**和**业务租户身份**：

1. **服务角色（`pgs3.server_role`，默认 `pgs3_server`）**：安装扩展时自动创建。HTTP 工作进程以这个受限的 `NOLOGIN NOINHERIT` 角色连接数据库，仅用于查询凭据并切换身份。
2. **租户角色**：由管理员创建的普通无特权 `NOLOGIN NOINHERIT` 角色（每个客户、业务线或 Agent 工作区一个）。调用 `pgs3.create_credential()` 绑定密钥时，`pgs3` 会自动向 `pgs3_server` 授予对该租户角色的仅 `SET` 成员资格。
3. **逐请求 RLS 隔离**：HTTP 工作进程验证 SigV4 签名通过后，在本次请求事务中执行 `SET LOCAL ROLE <租户>`。PostgreSQL 行级安全策略确保租户只能访问其拥有 `USAGE` 成员关系的桶和对象。

> [!CAUTION]
> 严禁把带有 `SUPERUSER`、`BYPASSRLS`、`CREATEROLE`、`CREATEDB` 或 `REPLICATION` 属性的角色绑定为 S3 凭据，`pgs3.create_credential()` 会直接拒绝特权角色。

### 创建两个互相隔离的租户

凭据管理函数已从 `PUBLIC` 撤销执行权限，须以数据库运维管理员身份执行：

```sql
-- 创建两个无特权的隔离租户角色
CREATE ROLE tenant_alice NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
CREATE ROLE tenant_bob   NOLOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;

-- 绑定各自独立的访问密钥（生产密钥请用 openssl rand -hex 32 生成）
SELECT pgs3.create_credential('AKIAALICE0000001', '<alice-secret>', 'tenant_alice');
SELECT pgs3.create_credential('AKIABOB000000001', '<bob-secret>',   'tenant_bob');
```

在 SQL 中验证租户隔离效果——`tenant_bob` 完全看不到 `tenant_alice` 的桶：

```sql
BEGIN;
SET LOCAL ROLE tenant_alice;
SELECT pgs3.create_bucket('alice-private');
SELECT pgs3.put('alice-private', 'secret.txt', convert_to('for alice only', 'UTF8'));
COMMIT;

BEGIN;
SET LOCAL ROLE tenant_bob;
SELECT * FROM pgs3.list_buckets();  -- 返回 0 行
COMMIT;
```

### 密钥轮换、吊销与审计

建议为每个客户端或服务单独签发一套密钥，方便单独轮换和吊销而不影响其他业务：

```sql
-- 原地轮换签名密钥（务必在加密通道或本机安全会话中执行）
SELECT pgs3.rotate_credential('AKIAALICE0000001', '<new-alice-secret>');

-- 临时禁用疑似泄露的密钥（立即拦截后续 S3 请求）
SELECT pgs3.set_credential_enabled('AKIAALICE0000001', false);

-- 将密钥重新绑定到新的无特权租户角色
SELECT pgs3.set_credential_role('AKIAALICE0000001', 'tenant_alice_v2');

-- 永久删除不再使用的密钥
SELECT pgs3.delete_credential('AKIAALICE0000001');

-- 审计非敏感凭据列（切勿向租户开放 pgs3.credential 表查询权限）
SELECT access_key, role_name, enabled, created_at
FROM pgs3.credential
ORDER BY access_key;
```

租户 SQL 接口默认对 `PUBLIC` 保留执行权限，以便拥有 `CONNECT` 权限的角色能够创建自己的桶（其他租户的桶由 RLS 隔离）。如果业务要求白名单控制建桶权限，可从 `PUBLIC` 撤销 `pgs3.create_bucket(text, jsonb)` 的执行权，再按需授予指定角色。

完整 SQL 函数签名见[参考手册](/zh/docs/pgs3/reference/#sql)。
