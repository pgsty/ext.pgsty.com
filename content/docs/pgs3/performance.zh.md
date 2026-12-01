---
title: "性能参考与边界"
linkTitle: "性能参考"
description: "pgs3 v0.1.2 与同机 MinIO 的 PUT/GET 吞吐与延迟实测对比图表、百万键 LIST 与十万对象分叉测试结果，以及容量与协议边界。"
weight: 50
icon: fa-solid fa-gauge-high
aliases:
  - /zh/docs/pgs3/limits/
---

这组 HTTP 基准测于 2026 年 8 月 31 日，环境为 Apple M5 Max、Docker Desktop arm64、16 vCPU。PostgreSQL 17.10 使用 16 个 pgs3 HTTP 工作进程，`shared_buffers = 1GB`，开启 `fsync` 和 `synchronous_commit`，分块大小为默认的 4 MiB。同机运行单盘 MinIO（`RELEASE.2026-08-04`）作对照。11 种对象大小均完成测试，请求错误和完整性错误均为零。v0.1.2 标签收录了这次测量记录。

完整原始数据、环境参数与复核记录见规格：[性能测试结果](/zh/spec/pgs3/perf/)、[发布验收记录](/zh/spec/pgs3/acceptance/)。

## 1. PUT 吞吐对比：pgs3 vs MinIO {#put-curve}

<a id="performance"></a>

64 KiB 及以下走单事务直接 PUT 快路径，超过 64 KiB 后切入 4 MiB 分块流式暂存路径。

```echarts {height="350px"}
backgroundColor: transparent
tooltip:
  trigger: axis
  axisPointer:
    type: shadow
legend:
  top: 6
grid:
  left: 16
  right: 20
  top: 48
  bottom: 16
  containLabel: true
xAxis:
  type: category
  data: ["4 KiB", "16 KiB", "64 KiB", "256 KiB", "1 MiB", "4 MiB", "8 MiB", "16 MiB", "64 MiB"]
yAxis:
  type: value
  name: "MiB/s"
series:
  - name: "pgs3"
    type: bar
    barMaxWidth: 26
    itemStyle:
      color: "#3b82f6"
      borderRadius: [4, 4, 0, 0]
    data: [6.1, 38.2, 227.9, 258.4, 284.4, 258.4, 167.9, 170.3, 156.6]
  - name: "MinIO"
    type: bar
    barMaxWidth: 26
    itemStyle:
      color: "#94a3b8"
      borderRadius: [4, 4, 0, 0]
    data: [6.5, 26.6, 105.8, 415.4, 1054.9, 705.2, 393.3, 441.6, 324.0]
```

## 2. GET 吞吐对比：pgs3 vs MinIO {#get-curve}

`pgs3` 在中小对象区间（4 KiB – 4 MiB）表现最为突出，1 MiB 读取峰值达 **1.80 GiB/s**。超过 8 MiB 后，由于当前版本完整 GET 会在内存中物化一份 SQL `bytea` 和一份 Rust 缓冲区，超大单对象连续读取吞吐会明显回落。

```echarts {height="350px"}
backgroundColor: transparent
tooltip:
  trigger: axis
  axisPointer:
    type: shadow
legend:
  top: 6
grid:
  left: 16
  right: 20
  top: 48
  bottom: 16
  containLabel: true
xAxis:
  type: category
  data: ["4 KiB", "16 KiB", "64 KiB", "256 KiB", "1 MiB", "4 MiB", "8 MiB", "16 MiB", "64 MiB"]
yAxis:
  type: value
  name: "MiB/s"
series:
  - name: "pgs3"
    type: bar
    barMaxWidth: 26
    itemStyle:
      color: "#10b981"
      borderRadius: [4, 4, 0, 0]
    data: [15.9, 62.3, 384.7, 1257.4, 1802.9, 1476.4, 793.2, 506.3, 133.6]
  - name: "MinIO"
    type: bar
    barMaxWidth: 26
    itemStyle:
      color: "#94a3b8"
      borderRadius: [4, 4, 0, 0]
    data: [16.2, 40.3, 286.0, 1375.5, 2927.4, 4373.4, 4271.4, 3071.9, 1008.4]
```

## 3. 延迟与吞吐明细 {#table}

| 对象大小 | PUT p50 | PUT 次/秒 | PUT MiB/s | GET p50 | GET 次/秒 | GET MiB/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 KiB | 5.78 ms | 1,556 | 6.1 | 2.86 ms | 4,065 | 15.9 |
| 16 KiB | 4.66 ms | 2,444 | 38.2 | 3.34 ms | 3,990 | 62.3 |
| 64 KiB | 2.73 ms | 3,646 | 227.9 | 2.15 ms | 6,155 | 384.7 |
| 256 KiB | 8.56 ms | 1,034 | 258.4 | 2.81 ms | 5,030 | 1,257.4 |
| 1 MiB | 31.89 ms | 284 | 284.4 | 5.32 ms | 1,803 | 1,802.9 |
| 8 MiB | 47.40 ms | 21 | 167.9 | 39.47 ms | 99 | 793.2 |
| 64 MiB | 395.76 ms | 2.4 | 156.6 | 444.68 ms | 2.1 | 133.6 |

64 KiB 是直接 PUT 快路径的清晰拐点：64 KiB 写入 p50 仅 2.73 ms，而 65,537 字节进入分阶段上传后 p50 升至 8.16 ms。

## 4. 规模测试与发布验收门禁 {#gates}

| 测试项 | 目标 | 实测结果 | 状态 |
| --- | ---: | ---: | --- |
| 8 MiB PUT 吞吐（单连接） | ≥ 150 MiB/s | 167.9 MiB/s | 通过 |
| 100 万键 SQL `LIST`（普通） | < 5 ms | 2.36 ms | 通过 |
| 100 万键 SQL `LIST`（带 `/` 分隔符） | < 10 ms | 9.49 ms | 通过 |
| 小对象 GET（p50 / 次每秒） | < 0.5 ms / ≥ 30,000 | 3.34 ms / 3,990 | 未达标 |
| 小对象 PUT 吞吐（次每秒） | ≥ 5,000 | 1,556 | 未达标 |
| 10 万对象 `fork_bucket` | < 1,000 ms | 1,944 ms（154 MiB WAL） | 未达标 |

生产上线前，请在目标硬件、真实对象大小分布与持久化参数下复测容量。

## 5. 已知边界与限制 {#limits}

<a id="storage"></a>
<a id="compatibility"></a>

- **完整 GET 需内存物化**：不带范围头的 `GetObject` 会先构造 SQL `bytea` 与 Rust 缓冲区再写出。大文件局部读取请使用 Range GET，并在反向代理层设置远低于 5 GiB 协议解析上限的 `client_max_body_size`。
- **键长与分块上限**：对象键最长 1,024 UTF-8 字节且不得包含 NUL；单个签名 `aws-chunked` 数据块上限为 1 MiB。
- **单库单端点与连接模型**：每个 `pgs3` 工作池绑定一个 Linux 数据库（依赖 `SO_REUSEPORT`）；同一条 HTTP/1.1 长连接按顺序串行处理请求。
- **非快照分页**：`LIST` 沿索引键序分页，续传令牌维护游标位置，翻页期间不保证跨页快照隔离。
- **与业务查询共享资源**：HTTP 工作进程、TOAST 存储与写块同常规 SQL 共用 CPU、内存、磁盘 I/O 与 WAL 带宽。
- **协议边界**：桶策略、ACL、CORS、对象标签、生命周期/TTL、虚拟主机域名寻址及多区间 Range GET 不在[兼容子集](/zh/docs/pgs3/reference/#api)内。
