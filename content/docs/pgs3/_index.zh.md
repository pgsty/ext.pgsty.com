---
title: "pgs3"
description: "pgs3 为 PostgreSQL 提供 S3 接口，对象内容和版本都随数据库保存。应用行与租户对象需要一同备份、恢复到同一时间点时，可以考虑这种部署。"
weight: 20
---

pgs3 为 PostgreSQL 提供 S3 接口，对象内容和版本都随数据库保存。应用行与租户对象需要一同备份、恢复到同一时间点时，可以考虑这种部署。

> [!WARNING]
> pgs3 处于早期 alpha。小对象读写和 10 万对象桶 Fork 未达到发布验收目标。部署前请核对[实测限制](/zh/docs/pgs3/limits/)。

## 选择接口 {#capabilities}

| 任务 | 入口 |
| --- | --- |
| 建桶、上传、列举、复制与历史版本读取 | [S3 API](/zh/docs/pgs3/reference/s3-compatibility/) |
| 恢复历史版本、分叉整个桶 | [SQL](/zh/docs/pgs3/usage/sql/) |
| 凭据映射与租户隔离 | [租户管理](/zh/docs/pgs3/usage/tenants/) |

## 第一个对象 {#start}

worker 接收签名请求，SQL 决定权限、版本与可见性。用[快速上手](/zh/docs/pgs3/getting-started/)在回环地址写入第一个对象，容量评估见[架构](/zh/docs/pgs3/architecture/)。
