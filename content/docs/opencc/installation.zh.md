---
title: "安装 pg_opencc"
description: "先为目标 PG 主版本安装软件包，再在 UTF8 数据库启用 opencc。这是可信扩展，拥有该数据库 CREATE 权限的角色即可安装。"
weight: 10
---

先为目标 PG 主版本安装软件包，再在 UTF8 数据库启用 `opencc`。这是可信扩展，拥有该数据库 CREATE 权限的角色即可安装。

## 使用软件包 {#packages}

```bash
pig repo add pgsql -u
pig ext add opencc
```

CI 覆盖 PG14–18。[Pigsty 下载矩阵](/zh/download/#opencc)按平台列出 PG15–19 的包。以 PG18 为例，EL 包名为 `pg_opencc_18`，Debian 包名为 `postgresql-18-opencc`。

## 从源码构建 {#source}

准备服务端开发头文件、CMake 3.12 及以上、支持 C++17 的编译器、Python 3 和 Make。让 PG_CONFIG 指向目标版本的 PGDG 安装。

```bash
sudo dnf install postgresql18-devel cmake gcc-c++ make python3
export PG_CONFIG=/usr/pgsql-18/bin/pg_config
```

```bash
sudo apt install postgresql-server-dev-18 cmake g++ make python3
export PG_CONFIG=/usr/lib/postgresql/18/bin/pg_config
```

```bash
git clone --branch v0.1.0 --depth 1 https://github.com/pgsty/pg_opencc.git
cd pg_opencc
make PG_CONFIG="$PG_CONFIG"
sudo make install PG_CONFIG="$PG_CONFIG"
```

构建时静态链接 OpenCC 和 marisa，将词典、配置及摘要嵌入扩展库。运行时可直接从内存读取。若目标 PG 启用了 JIT 而构建机缺少 clang，可加 `with_llvm=no`。

## 启用并验证 {#enable}

```sql
SHOW server_encoding;
CREATE EXTENSION IF NOT EXISTS opencc;
SELECT * FROM opencc.version();
```

非 UTF8 库中执行文本转换会收到 `opencc requires a UTF8 database`。模式名固定为 `opencc`。
