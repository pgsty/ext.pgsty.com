---
title: "pgs3 服务参数"
description: "库加载后可在 pg_settings 中查到以下九个 GUC。它们均为 SIGHUP 上下文，实际是否生效还取决于 launcher 能否在运行中切换资源。"
weight: 10
---

库加载后可在 pg_settings 中查到以下九个 GUC。它们均为 SIGHUP 上下文，实际是否生效还取决于 launcher 能否在运行中切换资源。

## 参数表 {#settings}

| 名称 | 类型 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `pgs3.enabled` | boolean | `off` | 随实例启动注册已预加载的静态 launcher；动态启动不看此开关。 |
| `pgs3.workers` | integer, 1–64 | `4` | 期望 HTTP worker 数，增加并发也增加 worker 槽位占用。 |
| `pgs3.listen_addr` | IP address | `127.0.0.1` | IPv4/IPv6 监听地址。通配地址覆盖所有接口，远程接入宜走 TLS 代理。 |
| `pgs3.port` | integer, 1–65535 | `9000` | HTTP worker 的 TCP 端口，更换后用签名请求验证。 |
| `pgs3.inline_threshold` | bytes, 0–1073741824 | `65536` | 新物理载荷的内联上限，直接 PUT 另受 64 KiB 硬上限约束。 |
| `pgs3.chunk_size` | bytes, 65536–16777216 | `4194304` | 新的分阶段 PUT 的分块大小，请求接入时固定。 |
| `pgs3.statement_timeout_ms` | ms, 1–3600000 | `30000` | SQL 语义事务与锁等待超时，对新事务生效；网络空闲超时单独计时。 |
| `pgs3.target_database` | database name | `postgres` | 静态 launcher 的目标数据库，切库须重启实例。 |
| `pgs3.server_role` | role name | `pgs3_server` | HTTP 服务身份。自定义角色须预建，NOLOGIN、NOINHERIT、无特权、无入向成员；对外仅可有 SET 成员资格，不得带 ADMIN 或 INHERIT。扩展安装或升级时授予必需权限。 |
{.fields meta="type default"}

## 检查当前值 {#inspect}

```sql
SELECT name, setting, unit, context, source, pending_restart
FROM pg_settings WHERE name LIKE 'pgs3.%' ORDER BY name;
```

## 重载与重启 {#reload}

重载后应通过实际请求核对 worker 数、监听地址端口和超时。绑定新地址失败时旧端口可能保留。大小参数只影响新请求或载荷，旧数据沿用原布局。角色切换须重建监听池并核查授权，发布验收尚未覆盖这条重载路径。目标库变更、增补未注册的静态 launcher 均需重启；单独打开 enabled 无法补注册。

## 固定参数与 SQL 后备路径 {#fixed}

上传租约为 5 分钟，正文空闲超时为 60 秒，到期心跳在下一次读取进展时续约。待清理数据保留 24 小时，GC 每分钟轮询，每批最多 1,000 行。这些是实现常量。仅 SQL 的哈希后备路径另外读取可选设置 `pgs3.sql_hash_fallback_limit`（默认 134217728 字节）；九个注册 GUC 中没有它。正式包使用扩展哈希函数。区域、HTTP 解析上限、指标桶和 GC 周期均无注册参数。
