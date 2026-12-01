---
title: "快速上手 acdat"
linkTitle: "快速上手"
description: "安装 acdat，并在三分钟内用 PostgreSQL 搭起一套完整的评论敏感词审核与脱敏流水线。"
weight: 10
icon: fa-solid fa-rocket
---

## 1. 安装 acdat {#install}

### 通过 Pigsty 软件包安装

Pigsty 为 Linux 上的 PostgreSQL 15–19 提供 `acdat` 软件包。用 `-v` 选择目标实例的大版本，下例使用 PG19。[各发行版与架构的可用软件包](/zh/download/#acdat)

```bash
pig repo add pgsql -u
pig ext add acdat -v 19
```

### 或从发布标签源码编译

编译时用 `PG_CONFIG` 指定目标 PostgreSQL 实例对应的 `pg_config`。

```bash
git clone --branch v0.1.1 --depth 1 https://github.com/pgsty/acdat.git
cd acdat
make PG_CONFIG=pg_config
sudo make install PG_CONFIG=pg_config
```

## 2. 启用扩展 {#enable}

以超级用户连接到 UTF8 数据库并安装扩展。所有类型、函数与目录表都位于固定的 `acdat` 模式中：

```sql
CREATE EXTENSION IF NOT EXISTS acdat;
```

## 3. 搭建评论敏感词审核与脱敏流水线 {#first-scan}

把规则存进表里，一次编译成一个 `acdat.machine`。下面的三条查询复用同一份词典，分别筛选评论、定位命中词和替换敏感内容。每次扫描都同时匹配整组规则。

1. 创建规则表和待审核评论：

   ```sql
   CREATE TEMP TABLE moderation_rules (
       pattern_id  bigint PRIMARY KEY,
       pattern     text NOT NULL,
       replacement text NOT NULL,
       priority    integer NOT NULL DEFAULT 0,
       category    text NOT NULL
   );

   INSERT INTO moderation_rules (pattern_id, pattern, replacement, priority, category) VALUES
       (101, '内幕交易',   '[已屏蔽]',   10, 'compliance'),
       (102, '保本保收益', '[已屏蔽]',   10, 'compliance'),
       (103, '加微信',     '[联系方式]',  5, 'spam');

   CREATE TEMP TABLE comments (
       comment_id bigint PRIMARY KEY,
       body       text NOT NULL
   );

   INSERT INTO comments VALUES
       (1, '加微信私聊，教你保本保收益的方法'),
       (2, 'PostgreSQL 18 发布说明'),
       (3, '严禁任何形式的内幕交易');
   ```

2. 将规则表聚合编译成一份 `acdat.machine`：

   ```sql
   CREATE TEMP TABLE compiled_dict AS
   SELECT acdat.compile(pattern, pattern_id, replacement, priority) AS machine
   FROM moderation_rules;
   ```

3. 快速筛出命中了任意规则的评论（`acdat.contains` 遇到第一个命中即短路返回）：

   ```sql
   SELECT comment_id, body
   FROM comments
   WHERE acdat.contains(body, (SELECT machine FROM compiled_dict))
   ORDER BY comment_id;
   ```

   ```text
    comment_id |               body
   ------------+----------------------------------
             1 | 加微信私聊，教你保本保收益的方法
             3 | 严禁任何形式的内幕交易
   ```

4. 提取所有命中位置，并关联规则表拿到业务分类和原文片段：

   ```sql
   SELECT c.comment_id,
          h.pattern_id,
          r.category,
          h.start_char,
          h.char_length,
          substring(c.body FROM h.start_char FOR h.char_length) AS matched_text
   FROM comments AS c
   CROSS JOIN LATERAL acdat.matches(c.body, (SELECT machine FROM compiled_dict)) AS h
   JOIN moderation_rules AS r USING (pattern_id)
   ORDER BY c.comment_id, h.start_byte, h.pattern_id;
   ```

   ```text
    comment_id | pattern_id |  category  | start_char | char_length | matched_text
   ------------+------------+------------+------------+-------------+--------------
             1 |        103 | spam       |          1 |           3 | 加微信
             1 |        102 | compliance |          9 |           5 | 保本保收益
             3 |        101 | compliance |          8 |           4 | 内幕交易
   ```

5. 单趟完成全部敏感词脱敏改写：

   ```sql
   SELECT comment_id,
          acdat.replace(body, (SELECT machine FROM compiled_dict)) AS sanitized
   FROM comments
   ORDER BY comment_id;
   ```

   ```text
    comment_id |              sanitized
   ------------+--------------------------------------
             1 | [联系方式]私聊，教你[已屏蔽]的方法
             2 | PostgreSQL 18 发布说明
             3 | 严禁任何形式的[已屏蔽]
   ```
{.steps}

> [!TIP]
> 注意上面传递自动机时使用的标量子查询 `(SELECT machine FROM compiled_dict)`。这种不相关子查询会让 PostgreSQL 通过 `InitPlan` 只取一次自动机，避免并行扫描时每行重复读取自动机表。

如果是临时一次性的小检查，也可以直接传入数组编译：

```sql
SELECT acdat.contains('发现数据库死锁告警', acdat.compile(ARRAY['死锁', '超时'])) AS matched;
-- t
```

## 下一步 {#next}

- [实战案例与工作流](/zh/docs/acdat/examples/) — 查看重叠策略对比、安全日志 IOC 提取与反查、词典原子发布与回滚、二进制载荷匹配及跨库导出导入。
- [性能参考与调优](/zh/docs/acdat/performance/) — 查看实测吞吐对比图表、避开慢 22 倍的并行计划陷阱与内存估算。
- [运维手册](/zh/docs/acdat/operations/) — 了解最小权限分离、备份恢复策略与常见报错排查。
- 也可以直接在临时会话运行官方端到端演示脚本 [examples/demo.sql](https://github.com/pgsty/acdat/blob/v0.1.1/examples/demo.sql)（脚本结尾自动 `ROLLBACK`，不留脏数据）。
