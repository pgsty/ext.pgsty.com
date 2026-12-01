---
title: "部署与运维"
linkTitle: "部署与运维"
description: "配置 pgs3 随 PostgreSQL 常驻自启、通过 Nginx 终结 TLS、路由主备流量、执行物理备份恢复与升级，以及源码和容器构建方法。"
weight: 40
icon: fa-solid fa-screwdriver-wrench
---

每个 `pgs3` 端点服务一个 Linux PostgreSQL 数据库，并在本地 `SO_REUSEPORT` 端口上提供纯 HTTP 服务。请把它当作数据库内置服务来运维：在反向代理层终结 TLS，为工作进程和 WAL 留足余量，并用 PostgreSQL 物理备份恢复对象数据。

吞吐对比图表与容量边界请查阅[性能参考与边界](/zh/docs/pgs3/performance/)。

## 1. 生产常驻启动 {#automatic}

<a id="preflight"></a>

要让 HTTP 工作进程随 PostgreSQL 启动，在 `shared_preload_libraries` 中注册启动器。更改配置前，先以超级用户连接目标实例，执行 `LOAD 'pgs3';`，确认当前服务端能够加载已安装的扩展库。

1. 在 `postgresql.conf` 中添加配置（如已有其他预加载库请追加）：

   ```conf
   shared_preload_libraries = 'pgs3'
   pgs3.enabled = on
   pgs3.target_database = 'appdb'
   pgs3.listen_addr = '127.0.0.1'
   pgs3.port = 9000
   pgs3.workers = 4
   max_worker_processes = 16
   ```

2. 合理预留 `max_worker_processes`：至少覆盖 launcher（1）、GC（1）、`pgs3.workers`、并行查询工作进程以及其他预加载扩展。
3. 在 `pgs3.target_database` 中执行 `CREATE EXTENSION IF NOT EXISTS pgs3;`（若分两步初始化，可先保持 `pgs3.enabled = off` 装好扩展，再改为 `on` 并重启）。
4. 重启 PostgreSQL，待工作池进入 `running` 状态后再放开外部流量：

   ```sql
   SELECT worker_kind, desired, status, count(*)
   FROM pgs3.worker_state
   GROUP BY 1, 2, 3
   ORDER BY 1, 2, 3;
   ```
{.steps}

## 2. 使用 Nginx 终结 TLS {#proxy}

`pgs3` 本身不处理 TLS。建议让 `pgs3.listen_addr` 仅监听回环地址 `127.0.0.1`，由 Nginx 对外提供 HTTPS。

确保 SigV4 签名通过反代必须满足三条规则：
- 完整透传原始 `Host` 头（包含非默认端口，即 `$http_host`）。
- `proxy_pass` 末尾**不要带 URI 路径或斜杠**，避免 Nginx 改写或规范化已签名的原始路径。
- 关闭请求与响应缓冲，防止大文件上传和范围下载在代理层堆积超时。

```nginx
upstream pgs3_backend {
    server 127.0.0.1:9000;
    keepalive 64;
}

server {
    listen 443 ssl;
    server_name s3.example.internal;

    ssl_certificate     /etc/nginx/tls/s3.crt;
    ssl_certificate_key /etc/nginx/tls/s3.key;

    # 按实测内存与 WAL 预算限制单次上传体积
    client_max_body_size 100m;
    client_body_timeout 300s;

    location / {
        # proxy_pass 不加路径后缀，原样保留签名 URI
        proxy_pass http://pgs3_backend;
        proxy_http_version 1.1;
        proxy_set_header Host $http_host;
        proxy_set_header Connection "";
        proxy_request_buffering off;
        proxy_buffering off;
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
    }
}
```

## 3. 主备路由与高可用 {#routing}

<a id="standby"></a>

- **所有写请求和强一致读后写流量必须路由到主库**：热备库会直接以 `503 ServiceUnavailable` 拒绝写入。
- **备库读取属于最终一致**：受流复制延迟影响，备库可能读到旧版本，恢复冲突也可能取消长读取。备库处于只读恢复状态时，依赖写表的请求指标不会落盘。
- **健康探针**：综合检查 `SELECT NOT pg_is_in_recovery()`、`pgs3.worker_state` 中期望 HTTP 工作进程是否处于 `running`，以及一次真实的签名读（如 `HeadBucket`）。
- **安全重试**：对版本敏感的写操作在超时重试前，先确认上次请求是否已提交，或使用 `If-None-Match: *` / `If-Match: "<etag>"` 条件保护。主备切换时先隔离旧主库再恢复写入。

## 4. 备份、PITR 与恢复验真 {#backup}

使用 PostgreSQL **物理基础备份**（包含所有表空间）配合 **WAL 归档 / PITR**，可将业务表、对象载荷、历史版本和访问凭据恢复到完全一致的时间点。

> [!CAUTION]
> SigV4 验签要求在 `pgs3.credential` 中保存可还原的密钥，因此物理备份和 WAL 归档必须加密并严格控制访问权限。`pg_dump` 逻辑导出和逻辑复制均不支持完整恢复 `pgs3` 对象状态。

备份恢复完成后，先保持对外断流，完成以下验真清单再放开流量：

1. 确认 `pgs3.extension_version()` 与当前安装的动态库版本一致。
2. 检查未完成上传和引用计数，抽样校验内联与分块对象的内容哈希。
3. 执行一次端到端的签名读写测试，并复核跨租户隔离效果。
4. 禁用或轮换因 PITR 回档而“复活”的已吊销密钥。
{.steps}

## 5. 监控与排障 {#monitor}

<a id="changes"></a>
<a id="incidents"></a>

在数据库中直接查看工作进程状态和汇总指标：

```sql
SELECT worker_kind, desired, status, count(*)
FROM pgs3.worker_state
GROUP BY 1, 2, 3;

TABLE pgs3.stats;
```

重点关注期望与实际运行的工作进程数、错误数、延迟分桶、在途请求数、传输字节数、未完成上传滞留时长以及 GC 积压（计数器按周期刷新）。在数据库层同时监控死元组、`pgs3.chunk` 分区、TOAST 膨胀、检查点、WAL 速率与复制延迟；保持 `autovacuum` 开启，并在大批量导入或大桶分叉后执行 `ANALYZE`。

> [!NOTE]
> `LISTEN pgs3` 通知仅携带操作类型，不含对象载荷，也不提供持久化重放。需要可靠事件消费的业务请另行落表或接入消息队列。

### 变更配置

每次只改一项 GUC，执行 `SELECT pg_reload_conf()` 后核对 `pgs3.worker_state` 中的实际监听地址与进程代数，再发一次真实签名请求验证。端口绑定失败时旧监听可能仍在运行。调用 `pgs3.stop()` 或重启实例前请先摘除上游流量。配置重载与重启差异见[参考手册](/zh/docs/pgs3/reference/#reload)。

### 常见故障速查

| 现象 | 排查重点 |
| --- | --- |
| 加载 `pgs3.so` 时出现 `undefined symbol: heap_datum_check` | 服务端小版本低于编译该包时使用的头文件版本。使用 Pigsty 的 0.1.2 包时，请将 PG17 升到至少 17.12，或将 PG18 升到至少 18.7。 |
| TCP 能通，但 HTTP 返回 `403` / `500` | 检查 `pgs3.worker_state`、`pgs3.target_database`，核实 `pgs3.server_role` 属性和授权是否偏离（发现偏离时 launcher 会主动停止 HTTP 监听）。 |
| 经过 Nginx 后报 `SignatureDoesNotMatch` | 核对透传的 `Host`（含端口）、原始 URI（`proxy_pass` 不能带路径）、时钟偏差（≤ 15 分钟）、路径式寻址以及 `us-east-1` 区域。 |
| `pgs3.upload` 中挂起上传长期不消 | 检查 5 分钟租约与 24 小时保留期，再查看 `pgs3.worker_state` 中 GC 进程的 `heartbeat_at`。两轮清理之间，进程状态为 `idle`。 |
| 写请求返回 `503 ServiceUnavailable` | 请求落到了只读备库，检查代理路由是否指向主库。 |
| 请求返回 `503 SlowDown` | 语句触发了 `pgs3.statement_timeout_ms`，排查锁争用或磁盘检查点抖动。 |

## 6. 版本升级与回滚 {#upgrade}

`0.1.0` 和 `0.1.1` 均支持原地升级至 `0.1.2`：

1. 先做一次可验证的物理备份，并摘除 S3 外部流量。
2. 安装匹配当前 PostgreSQL 版本的最新 `pgs3` 软件包，重启 PostgreSQL 实例。
3. 在每个安装了 `pgs3` 的数据库中执行目录升级：

   ```sql
   ALTER EXTENSION pgs3 UPDATE TO '0.1.2';
   SELECT pgs3.extension_version();
   ```

4. 验证列举、读写与租户隔离正常后再恢复业务流量。如需回滚，请恢复第 1 步的物理备份。
{.steps}

## 7. 源码与容器构建 {#source}

如果目标系统暂无现成包，或想在本地容器里快速验证，可直接从发布标签构建：

```bash
git clone --branch v0.1.2 --depth 1 https://github.com/pgsty/pgs3.git
cd pgs3
make image PG_MAJOR=17
```

这会构建本地镜像 `pgs3-test:pg17`，可用以下命令拉起临时容器（55432 为数据库端口，9000 为 S3 端口）：

```bash
docker run -d --name pgs3-demo \
  -e POSTGRES_PASSWORD=postgres \
  -p 127.0.0.1:55432:5432 \
  -p 127.0.0.1:9000:9000 \
  pgs3-test:pg17 \
  postgres -c max_worker_processes=16 -c pgs3.listen_addr=0.0.0.0 -c pgs3.workers=2
```

源码构建要求 Rust ≥ 1.99.1。项目锁定了 `pgrx` 0.20.1，安装同版本的 `cargo-pgrx` 和目标 PostgreSQL 的服务端头文件。在 Linux 上执行 `make package PG_MAJOR=17`，按目标大版本调整参数，将生成的共享库、control 文件和 SQL 脚本安装到对应目录。使用 PG17.12 或 PG18.7 头文件编译的包，要求服务端小版本不低于对应版本。
