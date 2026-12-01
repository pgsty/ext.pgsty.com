---
title: "快速上手 pgs3"
linkTitle: "快速上手"
description: "三分钟安装并启动 pgs3 本地 S3 端点，用 mc（MinIO 客户端）跑通建桶、上传、覆盖、删除与历史版本找回。"
weight: 10
icon: fa-solid fa-rocket
aliases:
  - /zh/docs/pgs3/installation/
---

## 1. 安装 pgs3 {#packages}

在 PostgreSQL 15–19 中，Pigsty 为 PG17（17.12 起）、PG18（18.7 起）和 PG19 提供 pgs3 0.1.2 的 Linux 软件包。在目标数据库执行 `SHOW server_version;`，再用 `-v` 选择对应大版本。[各发行版与架构的可用软件包](/zh/download/#pgs3)

```bash
pig repo add pgsql -u
pig ext add pgs3 -v 19
```

PG16 仅提供尽力支持的源码构建选项。HTTP 工作进程需要 PG17 或更高版本才能以 `NOLOGIN` 服务角色连接数据库。[源码与 Docker 构建](/zh/docs/pgs3/operations/#source)

## 2. 启用扩展并启动本地服务 {#start}

<a id="manual"></a>
<a id="automatic"></a>

以管理员身份连接数据库，创建一个无特权租户角色并绑定 S3 密钥，然后调用 `pgs3.start()` 拉起本地 HTTP 服务：

```sql
CREATE EXTENSION IF NOT EXISTS pgs3;

CREATE ROLE pgs3_demo NOLOGIN NOINHERIT
    NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;

SELECT pgs3.create_credential('PGS3DEMOKEY01', 'change-me-in-production-secret', 'pgs3_demo');
SELECT pgs3.start();
```

查询正在监听的 HTTP 工作进程数量。默认启动四个进程，共用一个地址和端口。

```sql
SELECT listen_addr, port, count(*) AS http_workers
FROM pgs3.worker_state
WHERE worker_kind = 'http' AND status = 'running'
GROUP BY listen_addr, port;
```

```text
 listen_addr | port | http_workers
-------------+------+--------------
 127.0.0.1   | 9000 |            4
```

`pgs3.start()` 针对当前数据库启动动态工作池，无需修改 `postgresql.conf`。生产环境随实例自启请配置[常驻自动启动](/zh/docs/pgs3/operations/#automatic)。

## 3. 用 mc 读写并找回历史版本 {#mc}

使用 MinIO 客户端 `mc`（部分 Linux 发行版或 Pigsty 软件包中为 `mcli`）接入本地端点，务必加上 `--api S3v4 --path on` 开启路径式寻址：

1. 注册别名并建桶：

   ```bash
   mc alias set pgs3 http://127.0.0.1:9000 PGS3DEMOKEY01 change-me-in-production-secret --api S3v4 --path on
   mc mb pgs3/demo
   ```

2. 上传文件并读取验证：

   ```bash
   printf 'v1: hello pgs3\n' > hello.txt
   mc cp hello.txt pgs3/demo/notes/hello.txt
   mc cat pgs3/demo/notes/hello.txt
   ```

   ```text
   v1: hello pgs3
   ```

3. 覆盖写入再执行普通删除——`pgs3` 永久开启版本控制，普通删除只会写入删除标记，不会丢失历史版本：

   ```bash
   printf 'v2: updated\n' > hello.txt
   mc cp hello.txt pgs3/demo/notes/hello.txt
   mc rm pgs3/demo/notes/hello.txt
   mc ls --versions pgs3/demo/notes/hello.txt
   ```

   列表从新到旧依次显示删除标记、12 字节的覆盖版本和最初上传的 15 字节版本。

4. 用 15 字节那条 `PUT` 记录的版本号读回原文。示例中的版本号是 `1`。同一数据库内的对象共用版本号序列，实际使用时取列表中显示的值。

   ```bash
   mc cat --version-id 1 pgs3/demo/notes/hello.txt
   ```

   ```text
   v1: hello pgs3
   ```
{.steps}

## 4. 清理演示环境 {#cleanup}

<a id="upgrade"></a>

测试结束后停止工作池并移除临时别名：

```bash
psql -c 'SELECT pgs3.stop()'
mc alias rm pgs3
rm -f hello.txt
```

## 下一步 {#next}

- [客户端接入指南](/zh/docs/pgs3/clients/) — 查看 `mc`、`rclone`、Python（`boto3`）、DuckDB（`httpfs`）和 `s3fs` 的完整用法。
- [SQL、版本控制与多租户](/zh/docs/pgs3/workflows/) — 学习同事务写入、SQL 恢复旧版本、桶分叉以及多租户隔离。
- [部署与运维](/zh/docs/pgs3/operations/) — 常驻自动启动、Nginx TLS 代理、主备路由、备份升级与源码构建。
- [性能参考与边界](/zh/docs/pgs3/performance/) — 与同机 MinIO 的实测对比图表及容量边界。
