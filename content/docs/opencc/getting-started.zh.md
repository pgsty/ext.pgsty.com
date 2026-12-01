---
title: "快速上手 opencc"
linkTitle: "快速上手"
description: "在 UTF8 数据库中安装并启用 opencc，三分钟跑通简繁字形、词汇与多地区本地化转换。"
weight: 10
icon: fa-solid fa-rocket
aliases:
  - /zh/docs/opencc/installation/
---

## 1. 安装 opencc {#packages}

### 通过 Pigsty 软件包安装

Pigsty 为 Linux 上的 PostgreSQL 15–19 提供 `opencc` 软件包。以 PG19 为例，RPM 包名为 `pg_opencc_19`，Debian/Ubuntu 包名为 `postgresql-19-opencc`。`pig ext add` 和 `CREATE EXTENSION` 都使用扩展名 `opencc`。[各发行版与架构的可用软件包](/zh/download/#opencc)

```bash
pig repo add pgsql -u
pig ext add opencc -v 19
```

### 或使用 PGXS 源码编译 {#source}

从发布标签编译需要 PostgreSQL 服务端头文件、CMake ≥ 3.12、C++17 编译器、Python 3 和 Make。

```bash
# RHEL / Rocky / AlmaLinux（以 PG18 为例）
sudo dnf install postgresql18-devel cmake gcc-c++ make python3
export PG_CONFIG=/usr/pgsql-18/bin/pg_config
```

```bash
# Debian / Ubuntu（以 PG18 为例）
sudo apt install postgresql-server-dev-18 cmake g++ make python3
export PG_CONFIG=/usr/lib/postgresql/18/bin/pg_config
```

克隆发布标签并编译安装（若启用了 JIT 但未安装 `clang`，附加 `with_llvm=no`）：

```bash
git clone --branch v0.1.0 --depth 1 https://github.com/pgsty/pg_opencc.git
cd pg_opencc
make PG_CONFIG="$PG_CONFIG"
sudo make install PG_CONFIG="$PG_CONFIG"
```

CMake 会静态构建 OpenCC 与 `marisa` 词典库并直接嵌入扩展动态库，运行时无需任何外部文件。

## 2. 在 UTF8 数据库中启用 {#enable}

`opencc` 是**受信任扩展（trusted）**，拥有当前数据库 `CREATE` 权限的普通角色即可安装，无需超级用户。SQL 模式固定为 `opencc`。

```sql
SHOW server_encoding;
CREATE EXTENSION IF NOT EXISTS opencc;
SELECT * FROM opencc.version();
```

```text
 server_encoding
-----------------
 UTF8

 extension | opencc |                           dictionary
-----------+--------+-----------------------------------------------------------------
 0.1.0     | 1.4.2  | sha256:...
```

> [!NOTE]
> 在非 UTF8 编码的数据库上调用转换函数会报错：`opencc requires a UTF8 database`。

## 3. 执行第一批转换 {#first-try}

1. **上下文分词转换** — `s2twp` 会按词组识别硬件术语 `内存条`，而不会破坏诗句 `海内存知己`：

   ```sql
   SELECT opencc.s2twp('海内存知己') AS poem,
          opencc.s2twp('安装内存条') AS hardware;
   ```

   ```text
       poem    |    hardware
   ------------+----------------
    海內存知己 | 安裝記憶體模組
   ```

2. **对比纯字形与地区用词** — 所有快捷函数（如 `opencc.s2t`、`opencc.s2twp`、`opencc.tw2sp`）均等价于 `opencc.convert(input, '<配置名>')`：

   ```sql
   SELECT opencc.s2t('鼠标里面的硅二极管坏了，导致光标分辨率降低。')   AS s2t,
          opencc.s2twp('鼠标里面的硅二极管坏了，导致光标分辨率降低。') AS s2twp;
   ```

   ```text
                        s2t                      |                    s2twp
   ----------------------------------------------+----------------------------------------------
    鼠標裏面的硅二極管壞了，導致光標分辨率降低。 | 滑鼠裡面的矽二極體壞了，導致游標解析度降低。
   ```

3. **使用 `opencc.localize()` 一键输出多地区版本**：

   ```sql
   SELECT r AS target,
          opencc.localize('克里斯托弗·诺兰的电影，安装内存条', r, 'zh-CN') AS output
   FROM unnest(ARRAY['zh-Hant', 'zh-TW', 'zh-HK']) AS r;
   ```

   ```text
    target  |                output
   ---------+---------------------------------------
    zh-Hant | 克里斯托弗·諾蘭的電影，安裝內存條
    zh-TW   | 克里斯多福·諾蘭的電影，安裝記憶體模組
    zh-HK   | 基斯杜化·路蘭的電影，安裝記憶體模組
   ```

4. **查看全部内置配置与路由**：

   ```sql
   SELECT name, source, target, phrases, maturity FROM opencc.configs ORDER BY name;
   ```
{.steps}

非中文字符、Emoji、空字符串及 `NULL` 均原样透传。

## 下一步 {#next}

- [实战指南与运维](/zh/docs/opencc/guide/) — 学习跨简繁统一搜索索引、多地区路由、入库字形质检、歧义校对、预加载与安全升级。
- [SQL 参考手册](/zh/docs/opencc/reference/) — 查阅全部 16 套配置、函数签名与 `opencc.preload`。
