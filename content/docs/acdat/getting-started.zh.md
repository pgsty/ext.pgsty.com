---
title: "安装与第一次匹配"
description: "用两条规则建一个字典，检查一行文本是否命中。扫描多语言文本时，建议选 UTF8 数据库。"
weight: 10
---

用两条规则建一个字典，检查一行文本是否命中。扫描多语言文本时，建议选 UTF8 数据库。

## 安装扩展文件 {#install}

```bash
pig repo add pgsql -u
pig ext add acdat
```

发布版 CI 覆盖 PG14–18。Pigsty 的 PG15–19 软件包按系统和架构列在[下载页](/zh/download/)。从源码编译时，指定目标实例对应的 `pg_config`。

```bash
git clone --branch v0.1.1 --depth 1 https://github.com/pgsty/acdat.git
cd acdat
make PG_CONFIG=pg_config
sudo make install PG_CONFIG=pg_config
```

## 建字典并扫描 {#first-scan}

```sql
CREATE EXTENSION IF NOT EXISTS acdat;
SELECT acdat.contains('catalog entry', acdat.compile(ARRAY['cat','dog'])) AS found;
SELECT pattern_id, start_byte, byte_length
FROM acdat.matches('a cat', acdat.compile(ARRAY['cat','dog']));
```

第一条查询返回真；第二条命中规则 1，从第 3 个字节开始，长度为 3。未指定 ID 时使用数组中的顺序。由超级用户安装扩展，调用时写全 `acdat` 模式名。

## 复用字典 {#next}

将编译结果保存到表中，或[发布托管字典](/zh/docs/acdat/usage/dictionaries/)。发布版另附[可执行演示](https://github.com/pgsty/acdat/blob/v0.1.1/examples/demo.sql)。
