---
title: "工作负载与兼容边界"
description: "选型前先核对单对象大小、峰值请求率和每桶对象数。已有实测对应特定硬件与数据集，可作为复测起点。"
weight: 70
---

选型前先核对单对象大小、峰值请求率和每桶对象数。已有实测对应特定硬件与数据集，可作为复测起点。

## 对象大小与内存 {#storage}

完整 GET 会在 SQL 和 Rust 侧物化载荷，Range GET 可限定返回区间。解析器的 5 GiB 上限不能用作内存预算，应在代理设置经过验证的小得多的上限。键最多 1,024 个编码字节，不能包含 NUL。单个签名 aws-chunked 数据块上限为 1 MiB。内联和分段内容可共享持久存储，峰值内存仍须实测。

## 验收中的性能边界 {#performance}

PG17 Docker Desktop 对象大小扫描中，小对象读写未达标。分叉 10 万个对象耗时 1944.071 毫秒，目标为 1 秒；8 MiB PUT 与 LIST 达标。应在部署硬件上按真实并发、对象分布和持久化设置复测。[环境、数据与完整曲线](/spec/pgs3/perf/)。

## 客户端与部署边界 {#compatibility}

一个 Linux 端点对应一个库，HTTP/1.1 长连接顺序处理。超出[接口表](/zh/docs/pgs3/reference/s3-compatibility/)的 S3 子资源、存储类别不在支持范围。热备读可能滞后，写入返回 503；列表跨页没有统一快照。采用物理恢复并验证恢复后的凭据，评估 worker 与业务 SQL 的内存、I/O、WAL 竞争。[运维指南](/zh/docs/pgs3/operations/) · [验收记录](/spec/pgs3/acceptance/)。
