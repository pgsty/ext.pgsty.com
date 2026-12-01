---
title: "pgs3"
linkTitle: "pgs3"
description: "让 PostgreSQL 直接提供带版本控制的 S3 对象存储接口，所有桶、对象与历史版本都存放在数据库表内。当业务行数据与租户文件需要同一份事务、备份与时间点恢复时，可以用它替代独立对象存储。"
weight: 20
icon: fa-solid fa-box-archive
sidebar_root_for: self
---

`pgs3` 把一个兼容 S3 协议的 HTTP 服务直接嵌入 PostgreSQL 后台工作进程。外部 S3 客户端（`mc`、`rclone`、`boto3`、DuckDB、`s3fs`）通过 SigV4 路径式 HTTP 读写对象，而数据库内的 SQL 会话可以在普通事务里直接操作同一批桶和对象。

> [!NOTE]
> `pgs3` 目前处于早期 alpha 阶段（`v0.1.2`，Linux 平台 PostgreSQL 17–19 通过发布验收）。小对象极限吞吐与 10 万对象桶分叉耗时仍在持续优化，部署前请先对照[性能参考与边界](/zh/docs/pgs3/performance/)评估业务规模。

## 为什么把对象存进 PostgreSQL {#why}

同时维护 PostgreSQL 和独立对象存储时，状态被拆成两份：数据库事务回滚容易留下孤儿文件，数据库和对象存储的备份时间点对不上，多租户权限也要维护两套。`pgs3` 把这些边界收拢到同一个数据库里：

- **同一事务边界**：业务元数据与对象载荷在同一个 SQL 事务内提交或回滚，不存在“库里有记录、文件找不到”的不一致状态。
- **统一备份与 PITR**：只需对 PostgreSQL 做物理基础备份与 WAL 归档，就能把业务表、对象内容、历史版本和访问凭据恢复到完全一致的时间点。
- **原生多租户隔离**：每个 S3 Access Key 绑定一个 PostgreSQL `NOLOGIN` 角色，桶和对象的可见性直接由行级安全策略（RLS）保障。
- **永久版本控制与秒级桶分叉**：覆盖写入自动追加新版本，普通删除写入删除标记，调用 `pgs3.fork_bucket()` 即可共享底层 SHA-256 物理块，快速分叉出一个独立的桶副本。

## 什么时候适合用 pgs3 {#choose}

| 场景 | 建议 | 原因 |
| --- | --- | --- |
| 业务附件、票据、配置产物、AI Agent 工件，需要与关系表保持一致性 | 使用 `pgs3` | 同事务写入、统一 PITR、无需额外维护对象存储集群 |
| 多租户 SaaS 文件空间，或需要低成本快照分支的实验与评测环境 | 使用 `pgs3` | 原生 RLS 隔离，支持写时共享物理块的 `pgs3.fork_bucket()` |
| TB/PB 级音视频冷归档、公网高并发静态分发、或需要桶策略/ACL/生命周期规则 | 使用独立对象存储（如 [Silo](https://silo.pgsty.com/)） | 独立对象存储没有 WAL 写放大、TOAST 开销以及完整 GET 缓冲限制 |

## 工作原理 {#how-it-works}

```mermaid
flowchart LR
    C["S3 客户端 (mc / rclone / SDK)"] -->|SigV4 路径式 HTTP| W["pgs3 HTTP 工作进程"]
    W -->|"SET LOCAL ROLE (RLS)"| SQL["pgs3 SQL 语义接口"]
    APP["SQL 会话 / 业务代码"] -->|同事务直调| SQL
    SQL --> META["pgs3.bucket 与 pgs3.object"]
    SQL --> BLOB["pgs3.blob (SHA-256 去重)"]
    BLOB -->|"<= 64 KiB"| INLINE["内联 bytea 存储"]
    BLOB -->|"> 64 KiB"| CHUNK["分块 / 分段区段存储"]
```

1. **HTTP 工作进程处理协议层**：后台工作进程监听同一个 `SO_REUSEPORT` 端口（默认 `127.0.0.1:9000`），校验 SigV4 签名，并将 Access Key 映射为对应的 PostgreSQL 租户角色。
2. **SQL 层统一执行语义**：工作进程在短事务内执行 `SET LOCAL ROLE`，再调用 `pgs3.*` SQL 函数。权限、并发锁、版本控制和条件校验只有一套实现，HTTP 与 SQL 完全一致。
3. **物理内容按 SHA-256 全局去重**：每个对象版本指向一份规范内容块。小对象直接内联存储（`pgs3.inline_threshold`，默认 64 KiB），大对象按 4 MiB 分块流式落盘（`pgs3.chunk_size`），避免长时间持有数据库事务。
{.steps}
