---
title: "安装与启动 pgs3"
description: "在 Linux 上安装与 PG 主版本匹配的构建。常驻服务可跟随数据库自动启动；临时演示可在当前库手动拉起 worker。"
weight: 20
---

在 Linux 上安装与 PG 主版本匹配的构建。常驻服务可跟随数据库自动启动；临时演示可在当前库手动拉起 worker。

## 安装软件包 {#packages}

```bash
pig repo add pgsql -u
pig ext add pgs3
```

发布验收覆盖 PG17、18、19，PG16 属尽力支持。Pigsty 提供 PG17–19 的包，具体平台见[下载矩阵](/zh/download/#pgs3)。用 PG17.12 或 PG18.7 头文件编译的二进制要求相应主版本至少达到这个小版本。

## 从发布标签构建 {#source}

```bash
git clone --branch v0.1.2 --depth 1 https://github.com/pgsty/pgs3.git
cd pgs3
make image PG_MAJOR=17
```

生成的镜像名为 `pgs3-test:pg17`。原生构建需要 Rust ≥1.99.1、PG 开发头文件和 cargo-pgrx 0.20.1。`make package PG_MAJOR=17` 会生成共享库、control 文件、安装 SQL 和两份升级脚本，按目标实例目录安装。

## 随实例自动启动 {#automatic}

```conf
shared_preload_libraries = 'pgs3'
pgs3.enabled = on
pgs3.target_database = 'postgres'
pgs3.listen_addr = '127.0.0.1'
```

保留已有预加载库并追加 pgs3。在目标库安装扩展，再开放流量。静态 launcher 在实例启动时注册；分两步部署时可先关闭自动启动、安装 SQL，再启用并重启。max_worker_processes 还要计入其他扩展。

## 手动启动 {#manual}

```sql
CREATE EXTENSION IF NOT EXISTS pgs3;
SELECT pgs3.start();
```

动态 launcher 连接当前数据库，实例重启后需重新启动。该路径可在预加载列表为空时使用。同一端点只运行一个池，启动后检查[就绪状态](/zh/docs/pgs3/getting-started/#start)。

## 升级 {#upgrade}

```sql
ALTER EXTENSION pgs3 UPDATE TO '0.1.2';
SELECT pgs3.extension_version();
```

摘流量，安装匹配的库和 SQL 文件，重启实例后在每个已用库执行升级。目录版本 0.1.0 与 0.1.1 均有升级路径。恢复流量前验证签名请求和租户隔离。
